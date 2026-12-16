from __future__ import annotations

from typing import Literal

import polars as pl
import pytest
from scipy.stats import invgamma as scipy_invgamma

from polars_stats import InverseGamma
from tests._polars_compat import assert_series_equal
from tests.scipy_parity._harness import Case, assert_case_matches_scipy

# `shape` spans the moment regimes (no mean up to `1`, no variance up to `2`) and both sides of the incomplete gamma's
# Stirling prefactor at `shape = 10`.
_PARAMS = [(0.5, 1.0), (1.0, 2.0), (1.5, 0.5), (2.0, 1.0), (3.0, 3.0), (10.0, 5.0)]
# Past the incomplete gamma's Temme switch at `shape = 100`, with `scale = shape` so the bulk sits at `1`.
_LARGE_PARAMS = [(1e3, 1e3), (1e6, 1e6)]
# `[0.1, 0.9]`: past `ppf(0.9)` or `isf(0.1)` the heavy right tail puts the quantile at `1e4` and beyond under
# `shape = 0.5`, where the harness's absolute `1e-12` is below one ulp. `test_inverses_match_scipy_in_both_tails` takes
# both tails relatively.
_QUANTILES = [0.1, 0.25, 0.5, 0.75, 0.9]

# `pdf` is the `exp` of the log density, whose relative error is the log's absolute error, as `Gamma`'s.
_EXP_OF_LOG_DENSITY_TOL = 1e-11
# At `shape = 0.5`, `isf(0.005)` is `5.1e4`, where one ulp (`7.3e-12`) is past the default absolute tolerance.
# `test_inverses_match_scipy_in_both_tails` pins the same tails to `1e-12` relative.
_INTERVAL_UPPER_TOL = 1e-9

_CASES: list[Case[InverseGamma]] = [
    Case("pdf", "value", lambda g, x: g.pdf(x), "pdf", tol=_EXP_OF_LOG_DENSITY_TOL),
    Case("log_pdf", "value", lambda g, x: g.log_pdf(x), "logpdf"),
    Case("cdf", "value", lambda g, x: g.cdf(x), "cdf"),
    Case("log_cdf", "value", lambda g, x: g.log_cdf(x), "logcdf"),
    Case("sf", "value", lambda g, x: g.sf(x), "sf"),
    Case("log_sf", "value", lambda g, x: g.log_sf(x), "logsf"),
    Case("ppf", "quantile", lambda g, x: g.ppf(x), "ppf"),
    Case("isf", "quantile", lambda g, x: g.isf(x), "isf"),
    Case("interval_lower", "confidence", lambda g, x: g.interval(x)[0], "ppf"),
    Case("interval_upper", "confidence", lambda g, x: g.interval(x)[1], "isf", _INTERVAL_UPPER_TOL),
    Case("mean", "scalar", lambda g, _: g.mean(), "mean"),
    Case("variance", "scalar", lambda g, _: g.variance(), "var"),
    Case("std", "scalar", lambda g, _: g.std(), "std"),
    Case("median", "scalar", lambda g, _: g.median(), "median"),
    Case("entropy", "scalar", lambda g, _: g.entropy(), "entropy"),
    Case("support_lower", "scalar", lambda g, _: g.support()[0], lambda f: f.support()[0], 0.0),
    Case("support_upper", "scalar", lambda g, _: g.support()[1], lambda f: f.support()[1], 0.0),
]

# At `shape = 1e3` scipy's `pdf` is `1.2e-11` absolute off an mpmath oracle at the mode, and at `1e6` its `pdf`,
# `logpdf` and `logsf` are up to `1.9e-9`, `3.2e-10` and `3.9e-8` relative off on this grid: `-(a + 1) log(x) -
# gammaln(a)` cancels terms of order `a log a`. Those three are pinned against mpmath in `precision_test.py` instead,
# as are the inverses' tails at `1e6`.
_SCIPY_CANCELS_AT_LARGE_SHAPE = frozenset({"pdf", "log_pdf", "log_sf"})
_LARGE_SHAPE_CASES = [case for case in _CASES if case.name not in _SCIPY_CANCELS_AT_LARGE_SHAPE]

_PROBABILITIES = (0.001, 0.05, 0.3, 0.5, 0.7, 0.95, 0.999)
"""The cdf levels the value grid sits at, so every method stays `O(10)` at every shape."""


def _value_grid(shape: float, scale: float) -> list[float]:
    """Below the support, then the points at `_PROBABILITIES` and one at `sf = 2e-9`.

    `0` itself is `support_test.py`'s.
    """
    frozen = scipy_invgamma(a=shape, scale=scale)
    return [-scale, *(float(x) for x in frozen.ppf(_PROBABILITIES)), float(frozen.isf(2.0e-9))]


def _assert_matches(case: Case[InverseGamma], shape: float, scale: float) -> None:
    assert_case_matches_scipy(
        case,
        dist=InverseGamma(shape=shape, scale=scale),
        scipy_frozen=scipy_invgamma(a=shape, scale=scale),
        value_grid=_value_grid(shape, scale),
        quantiles=_QUANTILES,
    )


@pytest.mark.parametrize(("shape", "scale"), _PARAMS, ids=[f"shape={shape},scale={scale}" for shape, scale in _PARAMS])
@pytest.mark.parametrize("case", _CASES, ids=lambda c: c.name)
def test_method_matches_scipy(case: Case[InverseGamma], shape: float, scale: float) -> None:
    """Every method matches `scipy.stats.invgamma(a=shape, scale=scale)` across the parameter grid.

    Method-specific behaviour (null propagation, out-of-range quantiles, the support edge) is asserted
    in the shared contract files.
    """
    _assert_matches(case, shape, scale)


@pytest.mark.parametrize(
    ("shape", "scale"), _LARGE_PARAMS, ids=[f"shape={shape},scale={scale}" for shape, scale in _LARGE_PARAMS]
)
@pytest.mark.parametrize("case", _LARGE_SHAPE_CASES, ids=lambda c: c.name)
def test_method_matches_scipy_at_a_large_shape(case: Case[InverseGamma], shape: float, scale: float) -> None:
    """Every method scipy itself holds at a large shape matches it there."""
    _assert_matches(case, shape, scale)


# Not `1e6`: there scipy's `gammaincinv` is up to `5.5e-10` relative off an mpmath oracle wherever the gamma's lower
# tail is small (`isf(1e-7)`, `ppf(1 - 1e-7)`), where this library holds `8e-16`.
_INVERSE_SHAPES = [0.05, 0.5, 2.0, 100.0]
_INVERSE_QUANTILES = [1e-7, 1e-5, 0.01, 0.5, 0.99, 0.9999, 1 - 1e-7]


@pytest.mark.parametrize("shape", _INVERSE_SHAPES, ids=lambda s: f"shape={s}")
@pytest.mark.parametrize("method", ["ppf", "isf"])
def test_inverses_match_scipy_in_both_tails(shape: float, method: Literal["ppf", "isf"]) -> None:
    """`ppf` and `isf` hold `1e-12` relative at every quantile of the sweep.

    Relative, not the harness's absolute tolerance: at `shape = 0.05` the quantiles span `1e-15` to `1e140`.
    """
    frame = pl.DataFrame({"q": _INVERSE_QUANTILES})
    got = frame.select(r=getattr(InverseGamma(shape=shape, scale=1.0), method)(pl.col("q")))["r"]
    expected = pl.Series(values=getattr(scipy_invgamma(a=shape), method)(_INVERSE_QUANTILES))
    assert_series_equal(got, expected, rel_tol=1e-12, abs_tol=0.0, check_names=False)


# A subnormal `scale` under a normal answer: at `shape = 1e-3` the standard quantile `y` is `exp(-1435)`, so `1 / y`
# alone overflows; at `shape = 0.05` the answer sits near the bottom of the normal range, where a subnormal
# intermediate would cost digits. Oracled by a 60-digit `mpmath` evaluation of `scale / y`: scipy returns `inf` at
# `shape = 1e-3`. At `ln y ~ -1435` the rounding of `ln y` reaches the answer scaled by `1435`, hence `1e-12`;
# elsewhere `|ln y| <= 60`, hence `1e-14`.
_SUBNORMAL_SCALE_CASES = [
    (1e-3, 5e-324, "ppf", 0.7617473483, 8.06057969092763e299, 1e-12),
    (1e-3, 5e-324, "isf", 0.2382526517, 8.0605796909266909e299, 1e-12),
    (0.05, 1e-320, "ppf", 0.87, 9.002661958748502e-303, 1e-14),
    (0.05, 1e-320, "isf", 0.13, 9.002661958748502e-303, 1e-14),
]


@pytest.mark.parametrize(("shape", "scale", "method", "q", "expected", "rel"), _SUBNORMAL_SCALE_CASES, ids=str)
def test_inverses_hold_under_a_subnormal_scale(
    shape: float, scale: float, method: Literal["ppf", "isf"], q: float, expected: float, rel: float
) -> None:
    """`ppf` and `isf` stay finite and keep their digits wherever `scale / y` is a normal `f64`."""
    dist = InverseGamma(shape=shape, scale=scale)
    got = pl.DataFrame({"q": [q]}).select(r=getattr(dist, method)(pl.col("q")))["r"].item()
    assert got == pytest.approx(expected, rel=rel, abs=0.0)
