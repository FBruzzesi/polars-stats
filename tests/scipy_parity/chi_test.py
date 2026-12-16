from __future__ import annotations

from typing import Literal

import polars as pl
import pytest
from scipy.stats import chi as scipy_chi

from polars_stats import Chi
from tests._polars_compat import assert_series_equal
from tests.scipy_parity._harness import Case, assert_case_matches_scipy

# `dof` spans the density regimes at the origin (diverging below `1`, the half-normal's `sqrt(2 / pi)` at it, `0`
# above it) and the Rayleigh at `2`. `_LARGE_DOFS` puts the incomplete gamma past its Stirling switch at shape `10`
# (`dof = 20`) and its Temme switch at `100`, and the moments past their series switches at `dof = 30`.
_DOFS = [0.5, 1.0, 2.0, 3.0, 10.0]
_LARGE_DOFS = [100.0, 1e3, 1e6]
_QUANTILES = [1e-10, 0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99, 1 - 1e-10]
# At `dof = 1e6` scipy's `ppf(1e-10)` and `isf(1 - 1e-10)` are `2.1e-14` relative off an mpmath root, `2.1e-11`
# absolute.
_LARGE_DOF_QUANTILES = _QUANTILES[1:-1]

_CASES: list[Case[Chi]] = [
    Case("pdf", "value", lambda d, x: d.pdf(x), "pdf"),
    Case("log_pdf", "value", lambda d, x: d.log_pdf(x), "logpdf"),
    Case("cdf", "value", lambda d, x: d.cdf(x), "cdf"),
    Case("log_cdf", "value", lambda d, x: d.log_cdf(x), "logcdf"),
    Case("sf", "value", lambda d, x: d.sf(x), "sf"),
    Case("log_sf", "value", lambda d, x: d.log_sf(x), "logsf"),
    Case("ppf", "quantile", lambda d, x: d.ppf(x), "ppf"),
    Case("isf", "quantile", lambda d, x: d.isf(x), "isf"),
    Case("interval_lower", "confidence", lambda d, x: d.interval(x)[0], "ppf"),
    Case("interval_upper", "confidence", lambda d, x: d.interval(x)[1], "isf"),
    Case("mean", "scalar", lambda d, _: d.mean(), "mean"),
    Case("variance", "scalar", lambda d, _: d.variance(), "var"),
    Case("std", "scalar", lambda d, _: d.std(), "std"),
    Case("median", "scalar", lambda d, _: d.median(), "median"),
    Case("entropy", "scalar", lambda d, _: d.entropy(), "entropy"),
    Case("support_lower", "scalar", lambda d, _: d.support()[0], lambda f: f.support()[0], 0.0),
    Case("support_upper", "scalar", lambda d, _: d.support()[1], lambda f: f.support()[1], 0.0),
]

# scipy's `var` is `dof - mean ** 2`, which cancels: `6.1e-12` absolute off an mpmath value at `dof = 100`, `7.6e-10`
# at `1e3`, `1.1e-5` relative at `1e10`, and its `std` with it. Its `mean` is `1.2e-11` off at `dof = 1e3`. Those
# three are pinned against mpmath in `precision_test.py` instead. At `dof = 1e6` its `logpdf` subtracts
# `ln Gamma(dof / 2)` from terms of order `dof ln dof` and is `1.2e-9` absolute off, and its `pdf` with it.
_SCIPY_CANCELS_AT_LARGE_DOF = frozenset({"mean", "variance", "std"})
_SCIPY_CANCELS_AT_DOF_1E6 = _SCIPY_CANCELS_AT_LARGE_DOF | {"pdf", "log_pdf"}
_LARGE_DOF_CASES = [
    pytest.param(case, dof, id=f"{case.name}-dof={dof}")
    for dof in _LARGE_DOFS
    for case in _CASES
    if case.name not in (_SCIPY_CANCELS_AT_DOF_1E6 if dof == _LARGE_DOFS[-1] else _SCIPY_CANCELS_AT_LARGE_DOF)
]

_PROBABILITIES = (0.001, 0.05, 0.3, 0.5, 0.7, 0.95, 0.999)
"""The cdf levels the value grid sits at, so every method stays `O(10)` at every `dof`."""


def _value_grid(dof: float) -> list[float]:
    """Below the support, then the points at `_PROBABILITIES` and one at `sf = 2e-9`.

    `0` itself is `support_test.py`'s.
    """
    frozen = scipy_chi(dof)
    return [-1.0, *(float(x) for x in frozen.ppf(_PROBABILITIES)), float(frozen.isf(2.0e-9))]


def _assert_matches(case: Case[Chi], dof: float, quantiles: list[float]) -> None:
    assert_case_matches_scipy(
        case, dist=Chi(dof=dof), scipy_frozen=scipy_chi(dof), value_grid=_value_grid(dof), quantiles=quantiles
    )


@pytest.mark.parametrize("dof", _DOFS, ids=lambda dof: f"dof={dof}")
@pytest.mark.parametrize("case", _CASES, ids=lambda c: c.name)
def test_method_matches_scipy(case: Case[Chi], dof: float) -> None:
    """Every method matches `scipy.stats.chi(dof)` across the parameter grid.

    Method-specific behaviour (null propagation, out-of-range quantiles, the support edge) is asserted
    in the shared contract files.
    """
    _assert_matches(case, dof, _QUANTILES)


@pytest.mark.parametrize(("case", "dof"), _LARGE_DOF_CASES)
def test_method_matches_scipy_at_a_large_dof(case: Case[Chi], dof: float) -> None:
    """Every method scipy itself holds at a large `dof` matches it there."""
    _assert_matches(case, dof, _LARGE_DOF_QUANTILES)


_INVERSE_DOFS = [0.1, 1.0, 4.0, 200.0]
_INVERSE_QUANTILES = [1e-7, 1e-6, 1e-5, 0.9999, 1 - 1e-7]


@pytest.mark.parametrize("dof", _INVERSE_DOFS, ids=lambda dof: f"dof={dof}")
@pytest.mark.parametrize("method", ["ppf", "isf"])
def test_inverses_match_scipy_in_both_tails(dof: float, method: Literal["ppf", "isf"]) -> None:
    """`ppf` and `isf` hold `1e-12` relative at every quantile of the sweep.

    Relative, not the harness's absolute tolerance: at `dof = 0.1` the quantiles reach `1e-70`.
    """
    frame = pl.DataFrame({"q": _INVERSE_QUANTILES})
    got = frame.select(r=getattr(Chi(dof=dof), method)(pl.col("q")))["r"]
    expected = pl.Series(values=getattr(scipy_chi(dof), method)(_INVERSE_QUANTILES))
    assert_series_equal(got, expected, rel_tol=1e-12, abs_tol=0.0, check_names=False)
