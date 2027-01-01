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
    Cauchy,
    Chi,
    ChiSquared,
    DiscreteUniform,
    Exponential,
    Gamma,
    Geometric,
    Gumbel,
    InverseGamma,
    Laplace,
    LogNormal,
    NegativeBinomial,
    Normal,
    Pareto,
    Poisson,
    StudentsT,
    Triangular,
    Uniform,
    Weibull,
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


def _weibull_scale(x: NDArray[Any], shape: float) -> float:
    """scipy has no closed form here, and its optimiser stops about `1e-6` away."""
    return math.pow(math.fsum(x**shape) / len(x), 1 / shape)


_FIXED_CLOSED_FORMS: dict[str, tuple[Fit, Any, Callable[[NDArray[Any]], tuple[float, ...]]]] = {
    "normal-mu": (partial(Normal.fit, mu=2.5), stats.norm(3.0, 2.0), lambda x: stats.norm.fit(x, floc=2.5)),
    "normal-sigma": (partial(Normal.fit, sigma=1.5), stats.norm(3.0, 2.0), lambda x: stats.norm.fit(x, fscale=1.5)),
    "lognormal-mu": (
        partial(LogNormal.fit, mu=1.5),
        stats.lognorm(s=0.7, scale=5.0),
        lambda x: (1.5, stats.norm.fit(np.log(x), floc=1.5)[1]),
    ),
    "lognormal-sigma": (
        partial(LogNormal.fit, sigma=0.5),
        stats.lognorm(s=0.7, scale=5.0),
        lambda x: (math.log(stats.lognorm.fit(x, f0=0.5, floc=0)[2]), 0.5),
    ),
    "laplace-loc": (partial(Laplace.fit, loc=2.5), stats.laplace(3.0, 2.0), lambda x: stats.laplace.fit(x, floc=2.5)),
    "laplace-scale": (
        partial(Laplace.fit, scale=1.5),
        stats.laplace(3.0, 2.0),
        lambda x: stats.laplace.fit(x, fscale=1.5),
    ),
    "pareto-scale": (
        partial(Pareto.fit, scale=2.5),
        stats.pareto(b=2.5, scale=3.0),
        lambda x: (2.5, stats.pareto.fit(x, floc=0, fscale=2.5)[0]),
    ),
    "pareto-shape": (
        partial(Pareto.fit, shape=2.0),
        stats.pareto(b=2.5, scale=3.0),
        lambda x: (stats.pareto.fit(x, f0=2.0, floc=0)[2], 2.0),
    ),
    "uniform-min": (partial(Uniform.fit, min=-2.0), stats.uniform(-1.0, 5.0), lambda x: (-2.0, x.max())),
    "uniform-max": (partial(Uniform.fit, max=5.0), stats.uniform(-1.0, 5.0), lambda x: (x.min(), 5.0)),
    "gamma-shape": (
        partial(Gamma.fit, shape=2.0),
        stats.gamma(2.5, scale=0.5),
        lambda x: (2.0, 1 / stats.gamma.fit(x, f0=2.0, floc=0)[2]),
    ),
    "inversegamma-shape": (
        partial(InverseGamma.fit, shape=2.0),
        stats.invgamma(2.5, scale=4.0),
        lambda x: (2.0, 1 / stats.gamma.fit(1 / x, f0=2.0, floc=0)[2]),
    ),
    "weibull-shape": (
        partial(Weibull.fit, shape=1.2),
        stats.weibull_min(1.5, scale=4.0),
        lambda x: (1.2, _weibull_scale(x, 1.2)),
    ),
    "gumbel-scale": (
        partial(Gumbel.fit, scale=1.5),
        stats.gumbel_r(3.0, 2.0),
        lambda x: stats.gumbel_r.fit(x, fscale=1.5),
    ),
    "negativebinomial-r": (
        partial(NegativeBinomial.fit, r=2.5),
        stats.nbinom(3, 0.2),
        lambda x: (2.5, 2.5 / (2.5 + math.fsum(x) / len(x))),
    ),
    "discreteuniform-min": (partial(DiscreteUniform.fit, min=-3), stats.randint(0, 9), lambda x: (-3, x.max())),
    "discreteuniform-max": (partial(DiscreteUniform.fit, max=12), stats.randint(0, 9), lambda x: (x.min(), 12)),
}


@pytest.mark.parametrize("size", [1, 5, 200])
@pytest.mark.parametrize("name", _FIXED_CLOSED_FORMS)
def test_a_closed_form_beside_a_fixed_parameter_matches_scipy(name: str, size: int) -> None:
    fit, source, oracle = _FIXED_CLOSED_FORMS[name]
    x = source.rvs(size=size, random_state=size)
    assert _fit(fit("x"), x) == pytest.approx(oracle(x), rel=1e-12, abs=0.0)


def _gamma(x: NDArray[Any]) -> tuple[float, float]:
    a, _, scale = stats.gamma.fit(x, floc=0)
    return a, 1 / scale


def _weibull(x: NDArray[Any]) -> tuple[float, float]:
    c, _, scale = stats.weibull_min.fit(x, floc=0)
    return c, scale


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
    "gumbel": _Solved(Gumbel.fit, stats.gumbel_r(3.0, 2.0), stats.gumbel_r.fit, 1e-12),
    "gamma-rate": _Solved(
        partial(Gamma.fit, rate=1.5),
        stats.gamma(2.5, scale=0.5),
        lambda x: (stats.gamma.fit(x, floc=0, fscale=1 / 1.5)[0], 1.5),
        1e-9,
    ),
    "inversegamma-scale": _Solved(
        partial(InverseGamma.fit, scale=1.5),
        stats.invgamma(2.5, scale=4.0),
        lambda x: (stats.gamma.fit(1 / x, floc=0, fscale=1 / 1.5)[0], 1.5),
        1e-9,
    ),
    "beta-a": _Solved(
        partial(Beta.fit, a=1.5), stats.beta(2.0, 3.0), lambda x: stats.beta.fit(x, f0=1.5, floc=0, fscale=1)[:2], 1e-9
    ),
    "beta-b": _Solved(
        partial(Beta.fit, b=1.5), stats.beta(2.0, 3.0), lambda x: stats.beta.fit(x, f1=1.5, floc=0, fscale=1)[:2], 1e-9
    ),
    "gumbel-loc": _Solved(
        partial(Gumbel.fit, loc=2.5),
        stats.gumbel_r(3.0, 2.0),
        lambda x: stats.gumbel_r.fit(x, floc=2.5),
        1e-9,
    ),
    # `fmin`'s default tolerance.
    "weibull-scale": _Solved(
        partial(Weibull.fit, scale=3.0),
        stats.weibull_min(1.5, scale=4.0),
        lambda x: stats.weibull_min.fit(x, floc=0, fscale=3.0)[::2],
        1e-4,
    ),
    "cauchy-loc": _Solved(
        partial(Cauchy.fit, loc=2.5), stats.cauchy(3.0, 2.0), lambda x: stats.cauchy.fit(x, floc=2.5), 1e-4
    ),
    "studentst-dof": _Solved(
        partial(StudentsT.fit, dof=4.0), stats.t(3.0, 3.0, 2.0), lambda x: stats.t.fit(x, f0=4.0), 1e-4
    ),
    "studentst-dof-loc": _Solved(
        partial(StudentsT.fit, dof=4.0, loc=2.5),
        stats.t(3.0, 3.0, 2.0),
        lambda x: stats.t.fit(x, f0=4.0, floc=2.5),
        1e-4,
    ),
    "weibull": _Solved(Weibull.fit, stats.weibull_min(1.5, scale=4.0), _weibull, 1e-4),
}


@pytest.mark.parametrize("size", _SIZES)
@pytest.mark.parametrize("name", _SOLVED)
def test_a_solved_fit_matches_scipy(name: str, size: int) -> None:
    case = _SOLVED[name]
    x = case.source.rvs(size=size, random_state=size)
    assert _fit(case.fit("x"), x) == pytest.approx(case.oracle(x), rel=case.rel, abs=0.0)


@pytest.mark.parametrize("size", [5, 200])
def test_a_cauchy_fit_matches_scipy(size: int) -> None:
    """Two values have no estimate here. The tolerance is that of `fmin`, which scipy's generic `fit` stops at."""
    x = stats.cauchy(3.0, 2.0).rvs(size=size, random_state=size)
    assert _fit(Cauchy.fit("x"), x) == pytest.approx(stats.cauchy.fit(x), rel=1e-4, abs=0.0)


@pytest.mark.parametrize("size", [20, 200])
@pytest.mark.parametrize("dof", [1.5, 3.0])
def test_a_students_t_fit_is_as_likely_as_the_one_of_scipy(dof: float, size: int) -> None:
    x = stats.t(dof, 3.0, 2.0).rvs(size=size, random_state=size)
    best = np.sum(stats.t(*_fit(StudentsT.fit("x"), x)).logpdf(x))
    assert best >= np.sum(stats.t(*stats.t.fit(x)).logpdf(x)) - 1e-9


def test_a_students_t_fit_below_one_degree_of_freedom_matches_scipy() -> None:
    """Both stop at the same local maximum. The tolerance is that of `fmin`."""
    x = stats.t(0.5).rvs(size=50, random_state=0)
    dof, loc, scale = _fit(StudentsT.fit("x"), x)
    assert dof < 1
    assert (dof, loc, scale) == pytest.approx(stats.t.fit(x), rel=1e-3, abs=1e-3)


@pytest.mark.parametrize("size", [10, 200])
def test_a_triangular_fit_is_as_likely_as_any_of_scipy(size: int) -> None:
    """Not the parameters: scipy's answer follows the shape that its optimiser starts from."""
    x = stats.triang(0.3, 1.0, 4.0).rvs(size=size, random_state=size)
    low, mode, high = _fit(Triangular.fit("x"), x)
    best = np.sum(stats.triang((mode - low) / (high - low), low, high - low).logpdf(x))
    for start in (0.01, 0.5, 1.0):
        assert best >= np.sum(stats.triang(*stats.triang.fit(x, start)).logpdf(x)) - 1e-9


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
    """The likelihood is too flat at its maximum to resolve the last digits, so the formula pins those."""
    case = _DISCRETE[name]
    x = case.source.rvs(size=200, random_state=0)
    estimate = _fit(case.fit("x"), x)[-1]
    assert estimate == pytest.approx(case.estimate(math.fsum(x) / len(x)), rel=1e-15, abs=0.0)
    best = math.fsum(case.logpmf(x, estimate))
    for factor in (1 - 1e-3, 1 + 1e-3):
        assert math.fsum(case.logpmf(x, estimate * factor)) < best


def test_a_binomial_fit_with_an_n_per_group_maximises_the_scipy_likelihood() -> None:
    samples = {n: stats.binom(n, 0.3).rvs(size=50, random_state=n) for n in (5, 12, 40)}
    frame = pl.concat([pl.DataFrame({"n": n, "x": x}) for n, x in samples.items()])
    fitted = frame.group_by(batch="n").agg(Binomial.fit("x", "n").alias("fit")).unnest("fit")
    assert fitted.height == len(samples)
    for batch, n, p in fitted.rows():
        assert n == batch
        best = np.sum(stats.binom.logpmf(samples[batch], n, p))
        for factor in (1 - 1e-3, 1 + 1e-3):
            assert np.sum(stats.binom.logpmf(samples[batch], n, p * factor)) < best


def test_a_negative_binomial_fit_is_the_most_likely() -> None:
    """scipy's `fit` function keeps `n` an integer, so its answer is a lower bound."""
    x = stats.nbinom(3, 0.2).rvs(size=200, random_state=0)
    r, p = _fit(NegativeBinomial.fit("x"), x)
    best = np.sum(stats.nbinom.logpmf(x, r, p))
    scipy_fit: Any = stats.fit(stats.nbinom, x, {"n": (1, 20), "p": (0.01, 0.99)})
    assert best >= np.sum(stats.nbinom.logpmf(x, *scipy_fit.params))
    for factor in (1 - 1e-2, 1 + 1e-2):
        assert np.sum(stats.nbinom.logpmf(x, r * factor, p)) < best
        assert np.sum(stats.nbinom.logpmf(x, r, p * factor)) < best


def test_discrete_uniform_is_the_range_of_the_sample() -> None:
    x = np.random.default_rng(0).integers(-20, 30, size=50)
    assert _fit(DiscreteUniform.fit("x"), x) == (x.min(), x.max())


@pytest.mark.parametrize(
    ("fit", "source", "log_density"),
    [
        (Normal.fit, stats.norm(3.0, 2.0), stats.norm.logpdf),
        (Gamma.fit, stats.gamma(2.5, scale=0.5), lambda x, shape, rate: stats.gamma.logpdf(x, shape, scale=1 / rate)),
        (StudentsT.fit, stats.t(3.0, 3.0, 2.0), stats.t.logpdf),
        (partial(Binomial.fit, n=10), stats.binom(10, 0.3), stats.binom.logpmf),
    ],
    ids=["normal", "gamma", "studentst", "binomial"],
)
def test_the_diagnostics_match_scipy(
    fit: Fit,
    source: Any,  # noqa: ANN401
    log_density: Callable[..., NDArray[Any]],
) -> None:
    x = source.rvs(size=200, random_state=0)
    *parameters, n_obs, log_likelihood = _fit(fit("x", diagnostics=True), x)
    assert n_obs == len(x)
    assert log_likelihood == pytest.approx(math.fsum(log_density(x, *parameters)), rel=1e-12, abs=0.0)
