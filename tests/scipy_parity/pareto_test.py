from __future__ import annotations

from typing import Literal

import numpy as np
import polars as pl
import pytest
from scipy.stats import pareto as scipy_pareto

from polars_stats import Pareto
from tests.scipy_parity._harness import Case, assert_case_matches_scipy

# `shape` crosses both divergence thresholds, so the `+inf` moments are compared against scipy's own.
_PARAMS = [(1.0, 1.0), (1.5, 3.0), (0.5, 0.75), (2.0, 2.0), (100.0, 10.0)]
# Endpoints excluded: `ppf(0) = scale` and `ppf(1) = +inf` are asserted in `inverse_test.py`.
_QUANTILES = [0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99]

# Elementary closed forms, so every case holds the harness default `1e-12`.
_CASES: list[Case[Pareto]] = [
    Case("pdf", "value", lambda p, x: p.pdf(x), "pdf"),
    Case("log_pdf", "value", lambda p, x: p.log_pdf(x), "logpdf"),
    Case("cdf", "value", lambda p, x: p.cdf(x), "cdf"),
    Case("log_cdf", "value", lambda p, x: p.log_cdf(x), "logcdf"),
    Case("sf", "value", lambda p, x: p.sf(x), "sf"),
    Case("log_sf", "value", lambda p, x: p.log_sf(x), "logsf"),
    Case("ppf", "quantile", lambda p, x: p.ppf(x), "ppf"),
    Case("isf", "quantile", lambda p, x: p.isf(x), "isf"),
    Case("interval_lower", "confidence", lambda p, x: p.interval(x)[0], "ppf"),
    Case("interval_upper", "confidence", lambda p, x: p.interval(x)[1], "isf"),
    Case("mean", "scalar", lambda p, _: p.mean(), "mean"),
    Case("variance", "scalar", lambda p, _: p.variance(), "var"),
    Case("std", "scalar", lambda p, _: p.std(), "std"),
    Case("median", "scalar", lambda p, _: p.median(), "median"),
    Case("entropy", "scalar", lambda p, _: p.entropy(), "entropy"),
    Case("support_lower", "scalar", lambda p, _: p.support()[0], lambda f: f.support()[0], 0.0),
    Case("support_upper", "scalar", lambda p, _: p.support()[1], lambda f: f.support()[1], 0.0),
]


def _value_grid(scale: float) -> list[float]:
    """Below the support, on its edge, and out to `20 scale`.

    The nearest point above `scale` stays at `1.001 scale`: closer in, scipy's `1 - x ** -b` has lost the
    digits `precision_test.py` pins against the closed form.
    """
    return [scale * k for k in (0.5, 1.0, 1.001, 1.1, 1.5, 2.0, 5.0, 20.0)]


@pytest.mark.parametrize(("scale", "shape"), _PARAMS, ids=[f"scale={scale},shape={shape}" for scale, shape in _PARAMS])
@pytest.mark.parametrize("case", _CASES, ids=lambda c: c.name)
def test_method_matches_scipy(case: Case[Pareto], scale: float, shape: float) -> None:
    """Every closed-form method matches `scipy.stats.pareto(b=shape, scale=scale)` across the parameter grid.

    Method-specific behaviour (null propagation, out-of-range quantiles, the support edge) is asserted
    in the shared contract files.
    """
    assert_case_matches_scipy(
        case,
        dist=Pareto(scale=scale, shape=shape),
        scipy_frozen=scipy_pareto(b=shape, scale=scale),
        value_grid=_value_grid(scale),
        quantiles=_QUANTILES,
    )


def test_support_follows_a_scale_column() -> None:
    """With a `scale` column, each row's lower bound is its own `scale`, as scipy's array-valued `support()` gives."""
    scales = [0.5, 1.0, 2.5, 1e-3, 1e10]
    got = pl.DataFrame({"scale": scales}).select(*Pareto(scale="scale", shape=2.0).support())
    lower, upper = scipy_pareto(b=2.0, scale=scales).support()
    assert got["support_lower"].to_list() == np.asarray(lower).tolist()
    assert got["support_upper"].to_list() == np.asarray(upper).tolist()


# A subnormal `scale` under a normal answer: at `shape = 1e-3`, `t ~ 1435` and `q^(-1 / shape)` alone
# overflows; at `shape = 1` the answer sits near the bottom of the normal range, where a subnormal intermediate would
# cost digits. Oracled by a 60-digit `mpmath` evaluation of `scale q^(-1 / shape)`: scipy returns `inf` at
# `shape = 1e-3`. At `t ~ 1435` the rounding of `t` reaches the answer scaled by `t`, hence `1e-12`; elsewhere
# `t <= 60`, hence `1e-14`.
_SUBNORMAL_SCALE_CASES = [
    (5e-324, 1e-3, "isf", 0.238115, 8.0729099592511492e299, 1e-12),
    (5e-324, 1e-3, "ppf", 0.761885, 8.0729099592520902e299, 1e-12),
    (1e-320, 1.0, "isf", 4.248354255291589e-18, 2.3538264633584518e-303, 1e-14),
    (5e-324, 1.0, "isf", 8.75651076269652e-27, 5.6422661860476228e-298, 1e-14),
]


@pytest.mark.parametrize(("scale", "shape", "method", "q", "expected", "rel"), _SUBNORMAL_SCALE_CASES, ids=str)
def test_inverses_hold_under_a_subnormal_scale(
    scale: float, shape: float, method: Literal["ppf", "isf"], q: float, expected: float, rel: float
) -> None:
    """`ppf` and `isf` stay finite and keep their digits wherever `scale q^(-1 / shape)` is a normal `f64`."""
    dist = Pareto(scale=scale, shape=shape)
    got = pl.DataFrame({"q": [q]}).select(r=getattr(dist, method)(pl.col("q")))["r"].item()
    assert got == pytest.approx(expected, rel=rel, abs=0.0)
