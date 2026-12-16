from __future__ import annotations

from typing import Literal

import polars as pl
import pytest
from scipy.stats import weibull_min as scipy_weibull_min

from polars_stats import Weibull
from tests.scipy_parity._harness import Case, assert_case_matches_scipy

# `shape` spans the three density regimes: diverging at `0` below `1`, the exponential at `1`, and a
# mode inside the support above it.
_PARAMS = [(1.0, 1.0), (0.5, 2.0), (1.5, 0.5), (3.0, 1.0), (10.0, 100.0)]
# Endpoints excluded: `ppf(0) = 0` and `ppf(1) = +inf` are asserted in `inverse_test.py`.
_QUANTILES = [0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99]

# The value-keyed methods, `median` and `entropy` are elementary closed forms and hold the harness
# default `1e-12`. `mean`, `variance` and `std` go through the gamma function on both sides, which
# statrs' Lanczos approximation carries to ~`5e-15` relative; `1e-10` is the special-function claim.
_GAMMA_TOL = 1e-10
_CASES: list[Case[Weibull]] = [
    Case("pdf", "value", lambda w, x: w.pdf(x), "pdf"),
    Case("log_pdf", "value", lambda w, x: w.log_pdf(x), "logpdf"),
    Case("cdf", "value", lambda w, x: w.cdf(x), "cdf"),
    Case("log_cdf", "value", lambda w, x: w.log_cdf(x), "logcdf"),
    Case("sf", "value", lambda w, x: w.sf(x), "sf"),
    Case("log_sf", "value", lambda w, x: w.log_sf(x), "logsf"),
    Case("ppf", "quantile", lambda w, x: w.ppf(x), "ppf"),
    Case("isf", "quantile", lambda w, x: w.isf(x), "isf"),
    Case("interval_lower", "confidence", lambda w, x: w.interval(x)[0], "ppf"),
    Case("interval_upper", "confidence", lambda w, x: w.interval(x)[1], "isf"),
    Case("mean", "scalar", lambda w, _: w.mean(), "mean", tol=_GAMMA_TOL),
    Case("variance", "scalar", lambda w, _: w.variance(), "var", tol=_GAMMA_TOL),
    Case("std", "scalar", lambda w, _: w.std(), "std", tol=_GAMMA_TOL),
    Case("median", "scalar", lambda w, _: w.median(), "median"),
    Case("entropy", "scalar", lambda w, _: w.entropy(), "entropy"),
    Case("support_lower", "scalar", lambda w, _: w.support()[0], lambda f: f.support()[0], 0.0),
    Case("support_upper", "scalar", lambda w, _: w.support()[1], lambda f: f.support()[1], 0.0),
]


_POWERS = (0.01, 0.1, 0.5, 1.0, 2.0, 5.0, 20.0)
"""`(x / scale) ** shape`, from `cdf ~ 0.01` out to `sf = e ** -20`."""


def _value_grid(shape: float, scale: float) -> list[float]:
    """Below the support, then points at fixed powers so every method stays `O(10)` at every shape.

    A grid in multiples of `scale` would put `log_sf` at `-(5 ** 10)` for `shape = 10`, where the
    harness's absolute `1e-12` sits below one ulp. `0` itself is `support_test.py`'s.
    """
    return [-0.5 * scale, *(scale * t ** (1.0 / shape) for t in _POWERS)]


@pytest.mark.parametrize(("shape", "scale"), _PARAMS, ids=[f"shape={shape},scale={scale}" for shape, scale in _PARAMS])
@pytest.mark.parametrize("case", _CASES, ids=lambda c: c.name)
def test_method_matches_scipy(case: Case[Weibull], shape: float, scale: float) -> None:
    """Every method matches `scipy.stats.weibull_min(c=shape, scale=scale)` across the parameter grid.

    Method-specific behaviour (null propagation, out-of-range quantiles, the support edge) is asserted
    in the shared contract files.
    """
    assert_case_matches_scipy(
        case,
        dist=Weibull(shape=shape, scale=scale),
        scipy_frozen=scipy_weibull_min(c=shape, scale=scale),
        value_grid=_value_grid(shape, scale),
        quantiles=_QUANTILES,
    )


# An extreme `scale` under a normal answer, read as `scale exp(t)`: at `shape ~ 1e-3`, `t ~ 1435` and `exp(t)` alone
# overflows; at the larger shapes the answer sits near the bottom of the normal range, where a subnormal intermediate
# would cost digits. Oracled by a 60-digit `mpmath` evaluation of `scale (-ln q)^(1 / shape)` and the moments' `Gamma`
# forms: scipy returns `inf` or `0` at `shape ~ 1e-3`. At `t ~ 1435` the rounding of `t` reaches the answer scaled by
# `t`, hence `1e-12`; elsewhere `|t| <= 60`, hence `1e-14`.
_EXTREME_SCALE_CASES = [
    (1e-3, 5e-324, "isf", 0.0150009, 8.0607141261817301e299, 1e-12),
    (1e-3, 5e-324, "ppf", 0.9849991, 8.0607141261837277e299, 1e-12),
    (0.00329469, 5e-324, "mean", None, 8.077418859328813e299, 1e-12),
    (0.00369448, 5e-324, "std", None, 8.049572510372844e299, 1e-12),
    (0.125, 1e-320, "isf", 3.5073891964646352e-65, 2.3538264633584512e-303, 1e-14),
    (0.0625, 5e-324, "ppf", 1 - 2**-40, 6.02492846539555e-301, 1e-14),
    (0.05, 1e-320, "mean", None, 2.4328749231230245e-302, 1e-14),
    # The same `std` at `scale = 1` is `1.7e-14` off, so the scale's own share is bounded by `5e-14`.
    (0.08, 1e-320, "std", None, 3.9383831393642794e-308, 5e-14),
    # A large `scale` beside `t ~ -1390`, where `exp(t)` alone underflows to `0` though the answer is normal. `t` is
    # `ln(-ln q) / shape`, so the rounding of `ln(-ln q)` reaches the answer scaled by `1 / shape`.
    (1e-3, 1e300, "ppf", 0.22047873038769053, 2.1412636992206788e-304, 1e-12),
    (1e-3, 1e300, "isf", 0.7795212696123095, 2.1412636992203727e-304, 1e-12),
]


@pytest.mark.parametrize(("shape", "scale", "method", "q", "expected", "rel"), _EXTREME_SCALE_CASES, ids=str)
def test_quantiles_and_moments_hold_under_an_extreme_scale(
    shape: float,
    scale: float,
    method: Literal["ppf", "isf", "mean", "std"],
    q: float | None,
    expected: float,
    rel: float,
) -> None:
    """`ppf`, `isf`, `mean` and `std` stay finite and keep their digits wherever the answer is a normal `f64`."""
    dist = Weibull(shape=shape, scale=scale)
    expr = getattr(dist, method)() if q is None else getattr(dist, method)(pl.col("q"))
    got = pl.DataFrame({"q": [q]}).select(r=expr)["r"].item()
    assert got == pytest.approx(expected, rel=rel, abs=0.0)


# A tiny `shape` under a huge `scale`, at `x << scale`: `shape / scale` is subnormal or zero while the density is not,
# since `(x / scale) ** (shape - 1)` lifts it back. Oracled by an 80-digit `mpmath` evaluation. scipy agrees on the
# first two rows and returns `inf` at `x = 5e-324`. The second answer is subnormal, where `rel=1e-12` underflows to an
# exact match.
_SUBNORMAL_RATIO_PDF_CASES = [
    (1e-35, 1e300, 1e270, 3.678794411714423e-306),
    (1e-30, 1e308, 1e290, 3.68e-321),
    (1e-35, 1e300, 5e-324, 7.445962783853414e287),
    (1e-30, 1e308, 5e-324, 7.445962783853415e292),
]


@pytest.mark.parametrize(("shape", "scale", "x", "expected"), _SUBNORMAL_RATIO_PDF_CASES, ids=str)
def test_pdf_holds_where_shape_over_scale_is_subnormal(shape: float, scale: float, x: float, expected: float) -> None:
    """`pdf` keeps its digits wherever the density is an `f64`, whatever `shape / scale` is."""
    got = pl.DataFrame({"x": [x]}).select(r=Weibull(shape=shape, scale=scale).pdf(pl.col("x")))["r"].item()
    assert got == pytest.approx(expected, rel=1e-12, abs=0.0)
