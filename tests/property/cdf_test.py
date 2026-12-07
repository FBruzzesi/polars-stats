from __future__ import annotations

import math
from typing import TYPE_CHECKING

import polars as pl
import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from polars_stats import InverseGamma
from tests._polars_compat import assert_series_equal, linear_space
from tests._registry import ALL_SPECS, CONTINUOUS_SPECS

if TYPE_CHECKING:
    from collections.abc import Iterable

    from tests._registry import DistSpec

_GRID_SIZE = 64
# cdf/ppf on the normal go through `erf`/`erfc` and a closed-form `inverse_cdf`, so the round-trip
# recovers `q` only to ~1e-9. 1e-6 is the padded bound covering every distribution uniformly.
_ROUNDTRIP_TOL = 1e-6
# Float-noise slack on strict monotonicity: a genuine cdf decrease must still fail.
_MONOTONE_SLACK = 1e-12
# A relative error `eps` in the quantile moves `ln cdf` by up to `t eps` at `t = scale / x`, about `1e4 eps` deep in
# the tail at the largest drawn shape.
_INVERSE_GAMMA_ROUNDTRIP_REL_TOL = 1e-10


def _eval(expr: pl.Expr, xs: Iterable[float]) -> pl.Series:
    return pl.DataFrame({"x": xs}).select(r=expr)["r"]


@pytest.mark.parametrize("spec", ALL_SPECS, ids=lambda s: s.name)
@given(data=st.data())
def test_cdf_bounded_and_monotone(spec: DistSpec, data: st.DataObject) -> None:
    """`0 <= cdf(x) <= 1` and `cdf` is non-decreasing in `x`, across the parameter space.

    A trailing `NaN` evaluation point must propagate as `NaN` (scipy semantics) rather than collapse
    into a bounds branch; the finite-grid assertions exclude it.
    """
    params = data.draw(spec.param_strategy)
    dist = spec.build("scalar", params)
    lo, hi = spec.eval_range(params)
    xs = linear_space(lo, hi, _GRID_SIZE)

    cdf = _eval(dist.cdf(pl.col("x")), [*xs, float("nan")])

    assert math.isnan(cdf.item(_GRID_SIZE))
    cdf = cdf.head(_GRID_SIZE)
    assert not cdf.is_nan().any()
    assert cdf.is_between(0.0, 1.0).all()
    # Allow only float noise against strict monotonicity, not a real decrease.
    assert cdf.diff().ge(-_MONOTONE_SLACK).all()


@pytest.mark.parametrize("spec", CONTINUOUS_SPECS, ids=lambda s: s.name)
@given(q=st.floats(min_value=1e-3, max_value=1.0 - 1e-3), data=st.data())
def test_cdf_ppf_round_trip(spec: DistSpec, q: float, data: st.DataObject) -> None:
    """`cdf(ppf(q)) ~= q` for `q` in the open unit interval (continuous distributions)."""
    params = data.draw(spec.param_strategy)
    dist = spec.build("scalar", params)

    recovered = _eval(dist.cdf(dist.ppf(pl.col("x"))), [q])
    assert_series_equal(recovered, pl.Series([q]), rel_tol=0.0, abs_tol=_ROUNDTRIP_TOL, check_names=False)


@given(
    log_shape=st.floats(min_value=-3.0, max_value=4.0),
    log_scale=st.floats(min_value=-3.0, max_value=3.0),
    q=st.floats(min_value=1e-300, max_value=1.0 - 1e-3),
)
def test_inverse_gamma_tails_round_trip_across_its_shape_regimes(log_shape: float, log_scale: float, q: float) -> None:
    """`cdf(ppf(q)) = q`, `sf(isf(q)) = q` and `cdf + sf = 1` for `shape` log-uniform on `[1e-3, 1e4]`, across the
    gamma's switches at `shape = 1`, Stirling's `10` and Temme's `100`, which the registry's `[3, 30]` never reaches.

    A quantile past `float64` (`isf` below `sf(f64::MAX)`, half the mass at `shape = 1e-3`) has no point to read back.
    """
    dist = InverseGamma(shape=10.0**log_shape, scale=10.0**log_scale)
    lower, upper = pl.select(lower=dist.ppf(q), upper=dist.isf(q)).row(0)
    assume(0.0 < lower < math.inf and 0.0 < upper < math.inf)

    got = pl.DataFrame({"x": [lower, upper]}).select(cdf=dist.cdf(pl.col("x")), sf=dist.sf(pl.col("x")))
    cdf, sf = got["cdf"], got["sf"]
    assert cdf[0] == pytest.approx(q, rel=_INVERSE_GAMMA_ROUNDTRIP_REL_TOL, abs=0.0)
    assert sf[1] == pytest.approx(q, rel=_INVERSE_GAMMA_ROUNDTRIP_REL_TOL, abs=0.0)
    assert_series_equal(cdf + sf, pl.Series([1.0, 1.0]), rel_tol=1e-15, abs_tol=0.0, check_names=False)
