from __future__ import annotations

import math
import sys
from typing import TYPE_CHECKING

import numpy as np
import polars as pl
import pytest
from polars.testing import assert_series_equal
from scipy.stats import binom as scipy_binom

from polars_stats import Beta, Binomial
from tests.scipy_parity._harness import SUPPORT_CASES, Case, assert_case_matches_scipy

if TYPE_CHECKING:
    from tests._registry import Method, Moment

# Parameter and evaluation grids for the parity sweep. Owned by this test category and independent.
_NS = [1, 5, 10]
_PROBS = [0.0, 0.25, 0.5, 0.75, 1.0]
# Interior quantiles only: scipy's discrete ppf/isf return the below-support sentinel -1 at the
# exact endpoints q in {0, 1}, which this support-clamped ppf does not reproduce.
_QUANTILES = [0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95]
# Spans below the support, several integer points, a non-integer, the upper bound, and above it.
_VALUE_GRID = [-1.0, 0.0, 1.0, 2.5, 3.0, 5.0, 10.0, 11.0]


_CASES: list[Case[Binomial]] = [
    Case("pmf", "value", lambda b, c: b.pmf(c), "pmf"),
    Case("log_pmf", "value", lambda b, c: b.log_pmf(c), "logpmf"),
    Case("cdf", "value", lambda b, c: b.cdf(c), "cdf"),
    Case("log_cdf", "value", lambda b, c: b.log_cdf(c), "logcdf"),
    Case("sf", "value", lambda b, c: b.sf(c), "sf"),
    Case("log_sf", "value", lambda b, c: b.log_sf(c), "logsf"),
    Case("ppf", "quantile", lambda b, c: b.ppf(c), "ppf"),
    Case("isf", "quantile", lambda b, c: b.isf(c), "isf"),
    Case("interval_lower", "confidence", lambda b, c: b.interval(c)[0], "ppf"),
    Case("interval_upper", "confidence", lambda b, c: b.interval(c)[1], "isf"),
    Case("mean", "scalar", lambda b, _: b.mean(), "mean"),
    Case("variance", "scalar", lambda b, _: b.variance(), "var"),
    Case("std", "scalar", lambda b, _: b.std(), "std"),
    Case("median", "scalar", lambda b, _: b.median(), "median"),
    Case("entropy", "scalar", lambda b, _: b.entropy(), "entropy"),
    *SUPPORT_CASES,
]


@pytest.mark.parametrize("p", _PROBS, ids=[f"p={p}" for p in _PROBS])
@pytest.mark.parametrize("n", _NS, ids=[f"n={n}" for n in _NS])
@pytest.mark.parametrize("case", _CASES, ids=lambda c: c.name)
def test_method_matches_scipy(case: Case[Binomial], n: int, p: float) -> None:
    """Every closed-form method matches `scipy.stats.binom(n, p)` across `_NS` x `_PROBS`.

    Table-driven: adding a method is one row in `_CASES`. `ppf`/`isf` use interior quantiles only,
    since scipy's discrete inverse returns the below-support sentinel -1 at `q` in `{0, 1}`, which the
    support-clamped `ppf` here does not reproduce. Method-specific behaviour (support handling, null
    propagation) is asserted in the per-method test files.
    """
    assert_case_matches_scipy(
        case,
        dist=Binomial(n, p),
        scipy_frozen=scipy_binom(n, p),
        value_grid=_VALUE_GRID,
        quantiles=_QUANTILES,
    )


def test_support_follows_a_trial_count_column() -> None:
    """With an `n` column, each row's upper bound is its own `n`, as scipy's array-valued `support()` gives."""
    ns = [0, 1, 7, 1000]
    got = pl.DataFrame({"n": ns}).select(*Binomial("n", 0.3).support())
    lower, upper = scipy_binom(ns, 0.3).support()
    assert got["support_lower"].to_list() == np.asarray(lower).tolist()
    assert got["support_upper"].to_list() == np.asarray(upper).tolist()


# Regressions from `make audit`, in a regime `_QUANTILES` / `_VALUE_GRID` above never reach.

# (n, p, k) where the linear tail underflows, so `cdf().log()` / `sf().log()` are `-inf`.
_DEEP_TAIL_CASES = [(100000, 0.001, 5000), (1000, 0.5, 50), (1000, 0.5, 950), (50, 1e-8, 10), (1000, 0.999, 900)]


@pytest.mark.parametrize(("n", "p", "k"), _DEEP_TAIL_CASES, ids=str)
def test_log_tails_are_the_beta_tails_at_p(n: int, p: float, k: int) -> None:
    """Bit for bit: `P(X > k) = I_p(k + 1, n - k)` is `Beta(k + 1, n - k).cdf(p)`, and `P(X <= k)` its `sf`.

    scipy's `binom.logcdf` / `logsf` are the naive log of the linear value and are `-inf` at every row here.
    """
    got = pl.DataFrame({"k": [float(k)]}).select(
        lc=Binomial(n, p).log_cdf(pl.col("k")), ls=Binomial(n, p).log_sf(pl.col("k"))
    )
    beta = Beta(a=float(k + 1), b=float(n - k))
    reference = pl.DataFrame({"p": [p]}).select(lc=beta.log_sf(pl.col("p")), ls=beta.log_cdf(pl.col("p")))
    assert all(math.isfinite(value) for value in got.row(0))
    assert got.row(0) == reference.row(0)


def test_log_sf_far_past_the_mean_matches_the_oracle() -> None:
    """`Binomial(100000, 0.001).log_sf(5000)`, against a 50-digit mpmath value; the linear sf is `0.0`."""
    got = pl.DataFrame({"k": [5000.0]}).select(r=Binomial(100000, 0.001).log_sf(pl.col("k")))["r"].item()
    assert got == pytest.approx(-14791.394818813615, rel=1e-14)


@pytest.mark.parametrize(("n", "p"), [(1000, 0.5), (5000, 0.001), (50, 1e-8), (1000, 0.999), (10, 0.5)])
@pytest.mark.parametrize("q", [1e-16, 1e-13, 1e-12, 1e-11, 1e-8, 0.5])
def test_ppf_resolves_quantiles_below_the_step_tolerance(n: int, p: float, q: float) -> None:
    """`ppf` matches scipy for a quantile far below the cdf step tolerance.

    The step slack absorbing the cdf's last-ULP error was *absolute* (`1e-12`), so it exceeded every
    quantile below it and `cdf(0) + tol >= q` held immediately: the search collapsed to `0` for all
    `q <= 1e-12` (`Binomial(1000, 0.5).ppf(1e-16)` returned `0` against scipy's `371`). Making the
    slack relative to `q` keeps its purpose and restores the whole lower tail.
    """
    got = pl.DataFrame({"q": [q]}).select(r=Binomial(n, p).ppf(pl.col("q")))["r"].item()
    assert got == float(scipy_binom.ppf(q, n, p))


@pytest.mark.parametrize(("n", "p"), [(1000, 0.5), (5000, 0.001), (50, 1e-8), (1000, 0.999), (10, 0.0), (10, 1.0)])
def test_ppf_at_one_returns_the_support_maximum(n: int, p: float) -> None:
    """`ppf(1)` is `n`, the documented support bound.

    `cdf(k)` reaches `1.0` well below `n` once the upper tail underflows, so a search stopped at the
    first such `k` (`Binomial(5000, 0.001).ppf(1.0)` returned `27`). scipy agrees on `n` here; only
    `q = 0`, where scipy returns its below-support sentinel `-1`, is deliberately not reproduced.
    """
    got = pl.DataFrame({"q": [1.0]}).select(r=Binomial(n, p).ppf(pl.col("q")))["r"].item()
    assert got == float(n) == float(scipy_binom.ppf(1.0, n, p))


_LARGE_COUNT_QUANTILES = [1e-9, 1e-4, 0.025, 0.3, 0.5, 0.7, 0.975, 1 - 1e-4, 1 - 1e-9]


@pytest.mark.parametrize("p", [1e-4, 0.3, 0.5, 0.999])
@pytest.mark.parametrize("n", [10**5, 10**7, 10**9])
@pytest.mark.parametrize("method", ["ppf", "isf"])
def test_quantiles_are_scipys_support_points_at_large_counts(method: Method, n: int, p: float) -> None:
    """Integer equality, where `_NS` stops at 10. Only the inverses: past `n ~ 1e5` scipy's own `cdf` and `sf` are
    further from the exact value than this library's, so those are pinned to mpmath in `precision_test.py`."""
    got = pl.DataFrame({"q": _LARGE_COUNT_QUANTILES}).select(r=getattr(Binomial(n, p), method)(pl.col("q")))["r"]
    assert got.to_list() == getattr(scipy_binom(n, p), method)(_LARGE_COUNT_QUANTILES).tolist()


_RESOLVED_COMPLEMENT = 1e-3
"""Below this tail mass a quantile near `1`, itself rounded to `1.1e-16` absolute, no longer carries the step to the
`1e-12` slack."""


@pytest.mark.parametrize(("n", "p"), [(10, 0.5), (1000, 0.3), (5000, 0.001), (1000, 0.999), (20000, 0.5)], ids=str)
def test_inverses_round_trip_every_support_point(n: int, p: float) -> None:
    """`ppf(cdf(k)) == k` and `isf(sf(k)) == k`, each where its input quantile still resolves the smaller tail:
    not near `1`, and not subnormal."""
    dist = Binomial(n, p)
    frame = (
        pl.DataFrame({"k": [float(k) for k in range(n)]})
        .with_columns(cdf=dist.cdf(pl.col("k")), sf=dist.sf(pl.col("k")))
        .with_columns(ppf=dist.ppf(pl.col("cdf")), isf=dist.isf(pl.col("sf")))
    )
    ppf_rows = frame.filter(pl.col("sf") > _RESOLVED_COMPLEMENT, pl.col("cdf") > sys.float_info.min)
    isf_rows = frame.filter(pl.col("cdf") > _RESOLVED_COMPLEMENT, pl.col("sf") > sys.float_info.min)
    assert ppf_rows.height > 0
    assert isf_rows.height > 0
    assert_series_equal(ppf_rows["ppf"], ppf_rows["k"], check_exact=True, check_names=False)
    assert_series_equal(isf_rows["isf"], isf_rows["k"], check_exact=True, check_names=False)


# NOTE: Deliberate divergences from scipy, recorded here rather than rediscovered as surprises.

_MOMENTS: tuple[Moment, ...] = ("mean", "variance", "std", "entropy")


def test_scipy_answers_a_float_n_with_nan() -> None:
    """scipy's half of the divergence: `n = 2.7` is not a binomial there either, it just says so with `nan`."""
    assert all(math.isnan(float(getattr(scipy_binom, name)(2.7, 0.5))) for name in ("mean", "var", "std", "entropy"))
    assert math.isnan(float(scipy_binom.pmf(2, 2.7, 0.5)))
    # scipy answers for a whole-numbered float, which the dtype check here refuses.
    assert scipy_binom.mean(2.0, 0.5) == 1.0


@pytest.mark.parametrize("n", [2.7, 2.0])
@pytest.mark.parametrize("method", ["pmf", "cdf", "sf", *_MOMENTS])
def test_float_n_raises_where_scipy_returns_nan(method: Method | Moment, n: float) -> None:
    """A float `n` column raises here, where a `nan` would flow on into whatever consumes it.

    The divergence is wider than the fractional case, since the check reads the dtype: `2.0` raises
    too. So `_NS` holds only integers, and a float `n` gets no parity assertion.
    """
    b = Binomial(n=pl.col("n"), p=pl.col("p"))
    expr = getattr(b, method)() if method in _MOMENTS else getattr(b, method)(pl.lit(2.0))
    with pytest.raises(pl.exceptions.ComputeError, match="n must be an integer column"):
        pl.DataFrame({"n": [n], "p": [0.5]}).select(r=expr)
