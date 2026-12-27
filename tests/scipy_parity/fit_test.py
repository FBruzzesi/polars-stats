"""`fit` against scipy: its own `fit` where it has one, and its `logpmf` as the likelihood where it does not."""

from __future__ import annotations

import math
from functools import partial
from typing import TYPE_CHECKING, Any, NamedTuple

import numpy as np
import polars as pl
import pytest
from scipy import stats

from polars_stats import (
    Bernoulli,
    Beta,
    Binomial,
    Chi,
    ChiSquared,
    DiscreteUniform,
    Exponential,
    Gamma,
    Geometric,
    InverseGamma,
    Laplace,
    LogNormal,
    Normal,
    Pareto,
    Poisson,
    Uniform,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from numpy.typing import NDArray

    from tests._registry import Fit

_SIZES = (2, 5, 200)


def _fit(expr: pl.Expr, data: NDArray[Any]) -> tuple[Any, ...]:
    return pl.DataFrame({"x": data}).select(expr.alias("fit")).unnest("fit").row(0)


def _lognormal(x: NDArray[Any]) -> tuple[float, float]:
    s, _, scale = stats.lognorm.fit(x, floc=0)
    return math.log(scale), s


def _pareto(x: NDArray[Any]) -> tuple[float, float]:
    b, _, scale = stats.pareto.fit(x, floc=0)
    return scale, b


def _uniform(x: NDArray[Any]) -> tuple[float, float]:
    loc, scale = stats.uniform.fit(x)
    return loc, loc + scale


_CONTINUOUS: dict[str, tuple[Fit, Any, Callable[[NDArray[Any]], tuple[float, ...]]]] = {
    "normal": (Normal.fit, stats.norm(3.0, 2.0), stats.norm.fit),
    "lognormal": (LogNormal.fit, stats.lognorm(s=0.7, scale=5.0), _lognormal),
    "exponential": (Exponential.fit, stats.expon(scale=4.0), lambda x: (1 / stats.expon.fit(x, floc=0)[1],)),
    "uniform": (Uniform.fit, stats.uniform(-1.0, 5.0), _uniform),
    "laplace": (Laplace.fit, stats.laplace(3.0, 2.0), stats.laplace.fit),
    "pareto": (Pareto.fit, stats.pareto(b=2.5, scale=3.0), _pareto),
}
"""`fit`, the distribution its samples come from, and scipy's estimate in this library's parameters."""


@pytest.mark.parametrize("size", _SIZES)
@pytest.mark.parametrize("name", _CONTINUOUS)
def test_a_continuous_fit_matches_scipy(name: str, size: int) -> None:
    fit, source, oracle = _CONTINUOUS[name]
    x = source.rvs(size=size, random_state=size)
    assert _fit(fit("x"), x) == pytest.approx(oracle(x), rel=1e-12, abs=0.0)


def _gamma(x: NDArray[Any]) -> tuple[float, float]:
    a, _, scale = stats.gamma.fit(x, floc=0)
    return a, 1 / scale


class _Solved(NamedTuple):
    fit: Fit
    source: Any
    oracle: Callable[[NDArray[Any]], tuple[float, ...]]
    rel: float
    """What scipy's own stopping rule leaves."""


_SOLVED = {
    "gamma": _Solved(Gamma.fit, stats.gamma(2.5, scale=0.5), _gamma, 1e-12),
    # Not `invgamma.fit`, which stops about `1e-5` from the solution.
    "inversegamma": _Solved(InverseGamma.fit, stats.invgamma(2.5, scale=4.0), lambda x: _gamma(1 / x), 1e-12),
    "beta": _Solved(Beta.fit, stats.beta(2.0, 3.0), lambda x: stats.beta.fit(x, floc=0, fscale=1)[:2], 1e-9),
    "chisquared": _Solved(ChiSquared.fit, stats.chi2(4.0), lambda x: stats.chi2.fit(x, floc=0, fscale=1)[:1], 1e-4),
    "chi": _Solved(Chi.fit, stats.chi(4.0), lambda x: stats.chi.fit(x, floc=0, fscale=1)[:1], 1e-4),
}


@pytest.mark.parametrize("size", _SIZES)
@pytest.mark.parametrize("name", _SOLVED)
def test_a_solved_fit_matches_scipy(name: str, size: int) -> None:
    case = _SOLVED[name]
    x = case.source.rvs(size=size, random_state=size)
    assert _fit(case.fit("x"), x) == pytest.approx(case.oracle(x), rel=case.rel, abs=0.0)


def test_chi_is_chi_squared_on_the_squares() -> None:
    x = stats.chi(4.0).rvs(size=50, random_state=0)
    assert _fit(Chi.fit("x"), x) == pytest.approx(_fit(ChiSquared.fit("x"), x**2), rel=1e-13, abs=0.0)


class _Discrete(NamedTuple):
    fit: Fit
    source: Any
    logpmf: Callable[[NDArray[Any], float], NDArray[Any]]
    """The log-likelihood of each value at the estimated parameter."""
    estimate: Callable[[float], float]
    """The estimated parameter from the sample mean."""


_DISCRETE = {
    "bernoulli": _Discrete(Bernoulli.fit, stats.bernoulli(0.4), stats.bernoulli.logpmf, lambda mean: mean),
    "binomial": _Discrete(
        partial(Binomial.fit, n=10),
        stats.binom(10, 0.3),
        lambda x, p: stats.binom.logpmf(x, 10, p),
        lambda mean: mean / 10,
    ),
    "geometric": _Discrete(Geometric.fit, stats.geom(0.3), stats.geom.logpmf, lambda mean: 1 / mean),
    "poisson": _Discrete(Poisson.fit, stats.poisson(4.5), stats.poisson.logpmf, lambda mean: mean),
}


@pytest.mark.parametrize("name", _DISCRETE)
def test_a_discrete_fit_maximises_the_scipy_likelihood(name: str) -> None:
    """scipy's discrete distributions have no `fit`. The likelihood tells only that the formula is the right one: it is
    too flat at its maximum to resolve the last digits.
    """
    case = _DISCRETE[name]
    x = case.source.rvs(size=200, random_state=0)
    estimate = _fit(case.fit("x"), x)[-1]
    assert estimate == pytest.approx(case.estimate(math.fsum(x) / len(x)), rel=1e-15, abs=0.0)
    best = math.fsum(case.logpmf(x, estimate))
    for factor in (1 - 1e-3, 1 + 1e-3):
        assert math.fsum(case.logpmf(x, estimate * factor)) < best


def test_discrete_uniform_is_the_range_of_the_sample() -> None:
    x = np.random.default_rng(0).integers(-20, 30, size=50)
    assert _fit(DiscreteUniform.fit("x"), x) == (x.min(), x.max())
