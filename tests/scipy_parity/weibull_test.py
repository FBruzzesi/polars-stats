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
    Case("mean", "scalar", lambda w, _: w.mean(), "mean", tol=_GAMMA_TOL),
    Case("variance", "scalar", lambda w, _: w.variance(), "var", tol=_GAMMA_TOL),
    Case("std", "scalar", lambda w, _: w.std(), "std", tol=_GAMMA_TOL),
    Case("median", "scalar", lambda w, _: w.median(), "median"),
    Case("entropy", "scalar", lambda w, _: w.entropy(), "entropy"),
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


# `scale exp(t)` where the product formed in halves, `(scale exp(t / 2)) exp(t / 2)`, fails under a subnormal `scale`:
# past `t ~ 1419.6`, where `exp(t / 2)` overflows though the answer is finite, and where `scale exp(t / 2)` is subnormal
# and the answer is not, so the second factor scales up a truncated product. Oracled by a 60-digit `mpmath` evaluation
# of `scale (-ln q)^(1 / shape)` and the moments' `Gamma` forms; scipy forms the same product. Where `t ~ 1454`, `t` is
# itself rounded upstream and `exp` scales that rounding by `t`, hence `1e-12`; elsewhere `t` is at most `60`, hence
# `1e-14`.
_SCALE_EXP_CASES = [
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
    # `ln(E) / shape`, so the rounding of `ln(E)` reaches the answer scaled by `1 / shape`.
    (1e-3, 1e300, "ppf", 0.22047873038769053, 2.1412636992206788e-304, 1e-12),
    (1e-3, 1e300, "isf", 0.7795212696123095, 2.1412636992203727e-304, 1e-12),
]


@pytest.mark.parametrize(("shape", "scale", "method", "q", "expected", "rel"), _SCALE_EXP_CASES, ids=str)
def test_scale_times_exponent_holds_under_an_extreme_scale(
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
