"""`std()` holds wherever the standard deviation is representable, not only wherever the variance is.

The base-class `std()` is `variance().sqrt()`, which squares a scale parameter and unsquares it; squaring
saturates ~300 decades before the answer does, so every distribution whose variance is a squared scale
overrides it. Oracled by closed forms: `scipy.stats` composes the same way and returns `inf` too.

`Beta` and `LogNormal` are here for `variance()` as well: their factors leave the range before their product does.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, NamedTuple

import polars as pl
import pytest

from polars_stats import (
    ChiSquared,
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
    StudentsT,
    Triangular,
    Uniform,
    Weibull,
)
from tests._registry import DRIVER_REGIMES, SPECS_BY_NAME

if TYPE_CHECKING:
    from polars_stats.distributions._base import _UnivariateDistribution
    from tests._registry import Regime

# One parameter per decade band that the squaring round trip destroys: `x ** 2` overflows above
# ~1.34e154 and underflows below ~1.49e-162, while `x` itself is representable to 1.8e308 / 5e-324.
_EXTREME_SCALES = [1e-300, 1e-200, 1e-170, 1e170, 1e200, 1e300]


@pytest.mark.parametrize("sigma", _EXTREME_SCALES, ids=lambda s: f"sigma={s:.0e}")
def test_normal_std_is_sigma_at_any_representable_scale(sigma: float) -> None:
    """`Normal(mu, sigma).std()` is `sigma` exactly: there is nothing to compute."""
    got = pl.DataFrame({"z": [0.0]}).select(r=Normal(mu=0.0, sigma=sigma).std())["r"].item()
    assert got == sigma


@pytest.mark.parametrize("rate", _EXTREME_SCALES, ids=lambda r: f"rate={r:.0e}")
def test_exponential_std_is_the_reciprocal_rate(rate: float) -> None:
    """`Exponential(rate).std()` is `1 / rate`, the same expression as its `mean`."""
    got = pl.DataFrame({"z": [0.0]}).select(r=Exponential(rate=rate).std())["r"].item()
    assert got == pytest.approx(1.0 / rate, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("span", _EXTREME_SCALES, ids=lambda s: f"span={s:.0e}")
def test_uniform_std_is_the_span_over_root_twelve(span: float) -> None:
    """`Uniform(0, span).std()` is `span / sqrt(12)` across the full representable range."""
    got = pl.DataFrame({"z": [0.0]}).select(r=Uniform(min=0.0, max=span).std())["r"].item()
    assert got == pytest.approx(span / math.sqrt(12.0), rel=1e-15, abs=0.0)


@pytest.mark.parametrize("spread", _EXTREME_SCALES, ids=lambda s: f"spread={s:.0e}")
def test_pareto_std_is_the_spread_times_the_root_shape_ratio(spread: float) -> None:
    """`Pareto(scale, 3).std()` is `scale / 2 * sqrt(3)`, finite wherever `scale / (shape - 1)` is."""
    got = pl.DataFrame({"z": [0.0]}).select(r=Pareto(scale=2.0 * spread, shape=3.0).std())["r"].item()
    assert got == pytest.approx(spread * math.sqrt(3.0), rel=1e-15, abs=0.0)


@pytest.mark.parametrize("spread", _EXTREME_SCALES, ids=lambda s: f"spread={s:.0e}")
def test_inverse_gamma_std_is_half_the_scale_at_shape_three(spread: float) -> None:
    """`InverseGamma(3, scale).std()` is `scale / 2`, finite wherever `scale / (shape - 1)` is."""
    got = pl.DataFrame({"z": [0.0]}).select(r=InverseGamma(shape=3.0, scale=2.0 * spread).std())["r"].item()
    assert got == pytest.approx(spread, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("rate", _EXTREME_SCALES, ids=lambda r: f"rate={r:.0e}")
def test_gamma_std_is_the_root_shape_over_the_rate(rate: float) -> None:
    """`Gamma(4, rate).std()` is `2 / rate`, finite wherever `1 / rate` is; `variance` is its square."""
    got = pl.DataFrame({"z": [0.0]}).select(r=Gamma(shape=4.0, rate=rate).std())["r"].item()
    assert got == pytest.approx(2.0 / rate, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("dof", [1e-300, 4.0, 1e300, 1.7e308], ids=lambda dof: f"dof={dof:.0e}")
def test_chisquared_std_is_the_root_of_twice_dof(dof: float) -> None:
    """`ChiSquared(dof).std()` is `sqrt(2 dof)`, finite up to the largest `dof`; `variance` is `inf` from `9e307`."""
    got = pl.DataFrame({"z": [0.0]}).select(r=ChiSquared(dof=dof).std())["r"].item()
    assert got == pytest.approx(math.sqrt(2.0) * math.sqrt(dof), rel=1e-15, abs=0.0)


@pytest.mark.parametrize("scale", [1e-300, 1.0, 1e200, 1e300], ids=lambda scale: f"scale={scale:.0e}")
def test_students_t_std_is_the_scale_times_a_root(scale: float) -> None:
    """`StudentsT(5, 0, scale).std()` is `scale sqrt(5 / 3)`: finite where `variance` overflows, nonzero where it
    underflows.
    """
    got = pl.DataFrame({"z": [0.0]}).select(r=StudentsT(dof=5.0, scale=scale).std())["r"].item()
    assert got == pytest.approx(scale * math.sqrt(5.0 / 3.0), rel=1e-15, abs=0.0)


@pytest.mark.parametrize("scale", _EXTREME_SCALES, ids=lambda scale: f"scale={scale:.0e}")
def test_laplace_std_is_the_scale_times_root_two(scale: float) -> None:
    """`Laplace(loc, scale).std()` is `scale sqrt(2)`, finite and nonzero wherever `scale` is."""
    got = pl.DataFrame({"z": [0.0]}).select(r=Laplace(scale=scale).std())["r"].item()
    assert got == pytest.approx(scale * math.sqrt(2.0), rel=1e-15, abs=0.0)


@pytest.mark.parametrize("scale", _EXTREME_SCALES, ids=lambda scale: f"scale={scale:.0e}")
def test_gumbel_std_is_the_scale_times_pi_over_root_six(scale: float) -> None:
    """`Gumbel(loc, scale).std()` is `scale pi / sqrt(6)`, finite and nonzero wherever `scale` is."""
    got = pl.DataFrame({"z": [0.0]}).select(r=Gumbel(scale=scale).std())["r"].item()
    assert got == pytest.approx(scale * math.pi / math.sqrt(6.0), rel=1e-15, abs=0.0)


def test_triangular_mean_and_std_stay_finite_across_a_width_near_the_float_ceiling() -> None:
    """`Triangular(-8e307, 9e307, 9e307)` has a finite width `1.7e308` but `width + (mode - min)` overflows, and
    `Triangular(-1e307, 0, 1e307)` a variance `1.7e612` past `float64` but a finite `std`. The mean is read as `mode +
    ((max - mode) - (mode - min)) / 3`, the std as `width sqrt(1 - below above / width**2) / sqrt(18)` over the spans
    `below = mode - min` and `above = max - mode`."""
    frame = pl.DataFrame({"z": [0.0]})
    got = frame.select(
        mean=Triangular(min=-8e307, mode=9e307, max=9e307).mean(),
        std=Triangular(min=-1e307, mode=0.0, max=1e307).std(),
        variance=Triangular(min=-1e307, mode=0.0, max=1e307).variance(),
    ).row(0, named=True)
    assert got["mean"] == pytest.approx(10e307 / 3.0, rel=1e-15, abs=0.0)
    assert got["std"] == pytest.approx(2e307 * math.sqrt(0.75 / 18.0), rel=1e-15, abs=0.0)
    assert got["variance"] == math.inf


_RAYLEIGH_UNIT_STD = math.sqrt(1.0 - math.pi / 4.0)
"""`sqrt(Gamma(2) - Gamma(1.5) ** 2)`, the standard deviation of `Weibull(2, 1)`."""


@pytest.mark.parametrize("scale", [*_EXTREME_SCALES, 2.0], ids=lambda s: f"scale={s:.0e}")
def test_weibull_std_is_the_scale_times_the_unit_root(scale: float) -> None:
    """`Weibull(2, scale).std()` is `scale sqrt(1 - pi / 4)`, finite wherever `scale` is.

    At `1e-14` rather than the elementary `1e-15` of its neighbours: the root goes through statrs'
    log-gamma, which holds `~4e-15` absolute near `1` and `2`.
    """
    got = pl.select(s=Weibull(shape=2.0, scale=scale).std())["s"].item()
    assert got == pytest.approx(scale * _RAYLEIGH_UNIT_STD, rel=1e-14, abs=0.0)


# `p` is a probability, so only the underflow half of `_EXTREME_SCALES` is reachable here: `p ** 2`
# underflows below ~1.49e-162 while `sqrt(1 - p) / p` stays finite down to ~5.6e-309, where `1 / p`
# itself overflows.
_EXTREME_PROBABILITIES = [s for s in _EXTREME_SCALES if s < 1.0]


@pytest.mark.parametrize("p", _EXTREME_PROBABILITIES, ids=lambda p: f"p={p:.0e}")
def test_geometric_std_is_sqrt_one_minus_p_over_p(p: float) -> None:
    """`Geometric(p).std()` is `sqrt(1 - p) / p` where the squared-variance route returns `inf`."""
    got = pl.DataFrame({"z": [0.0]}).select(r=Geometric(p=p).std())["r"].item()
    assert math.isfinite(got)
    assert got == pytest.approx(math.sqrt(1 - p) / p, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("p", _EXTREME_PROBABILITIES, ids=lambda p: f"p={p:.0e}")
def test_negative_binomial_std_is_sqrt_r_one_minus_p_over_p(p: float) -> None:
    """`NegativeBinomial(4, p).std()` is `2 sqrt(1 - p) / p` where the squared-variance route returns `inf`."""
    got = pl.DataFrame({"z": [0.0]}).select(r=NegativeBinomial(r=4.0, p=p).std())["r"].item()
    assert math.isfinite(got)
    assert got == pytest.approx(2.0 * math.sqrt(1 - p) / p, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("sigma", [1.0, 18.0, 20.0, 26.0], ids=lambda s: f"sigma={s}")
def test_lognormal_std_outlives_its_variance(sigma: float) -> None:
    """`LogNormal.std()` stays finite past `sigma ~ 18.8`, where the variance genuinely overflows.

    Unlike the three above, `inf` really is the right answer for `variance()` here, which is why the
    fix had to be a separate expression rather than a rearrangement of the same one.
    """
    frame = pl.DataFrame({"z": [0.0]})
    got = frame.select(r=LogNormal(mu=0.0, sigma=sigma).std())["r"].item()
    expected = math.exp(0.5 * math.log(math.expm1(sigma**2)) + sigma**2 / 2)
    assert math.isfinite(got)
    assert got == pytest.approx(expected, rel=1e-13, abs=0.0)


class _Spread(NamedTuple):
    params: tuple[float, float]
    variance: float
    std: float


# `mpmath` at 60 digits. A `0.0` variance is one that underflows.
_BETA_EXTREME_SHAPES = [
    _Spread((1e-300, 1e-300), 0.25, 0.5),
    _Spread((1e-160, 1e-165), 9.9998000029999602e-6, 0.0031622460377080023),
    _Spread((1e103, 1e103), 1.25e-104, 1.1180339887498948e-52),
    _Spread((1e200, 1e200), 1.25e-201, 3.5355339059327377e-101),
    _Spread((1e150, 2.0), 2e-300, 1.4142135623730951e-150),
    _Spread((1e200, 2.0), 0.0, 1.4142135623730951e-200),
    _Spread((1e-300, 1e100), 0.0, 1e-250),
    _Spread((1e100, 1e-300), 0.0, 1e-250),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize("expected", _BETA_EXTREME_SHAPES, ids=str)
def test_beta_spread_survives_a_product_or_square_of_shapes_leaving_float64(regime: Regime, expected: _Spread) -> None:
    """Neither `a * b` nor `(a + b) ** 2` is formed, and `std` outlives a variance below `float64`."""
    dist = SPECS_BY_NAME["beta"].build(regime, params=expected.params)
    got = pl.DataFrame({"z": [0.0] * 4}).select(variance=dist.variance(), std=dist.std())
    assert got["variance"][0] == pytest.approx(expected.variance, rel=1e-14, abs=0.0)
    assert got["std"][0] == pytest.approx(expected.std, rel=1e-14, abs=0.0)


# `mpmath` at 700 digits.
_LOGNORMAL_EXTREME_PARAMS = [
    _Spread((-800.0, 27.0), 2.1388659648995391e-62, 1.4624862272512309e-31),
    _Spread((700.0, 1e-200), 1.0286666608519891e208, 1.0142320547350045e104),
    _Spread((0.0, 1e-200), 0.0, 1e-200),
    _Spread((-360.0, 27.0), math.inf, 1.7974789879582895e160),
    _Spread((-1700.0, 40.0), 1.3838965267367375e-87, 3.720075976020836e-44),
    _Spread((1422.0, 1e-310), math.inf, 3.6876803268755739e307),
    _Spread((0.0, 0.99e-8), 9.801e-17, 9.9e-9),
    _Spread((0.0, 1.01e-8), 1.0201e-16, 1.01e-8),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize("expected", _LOGNORMAL_EXTREME_PARAMS, ids=str)
def test_lognormal_spread_survives_a_factor_leaving_float64(regime: Regime, expected: _Spread) -> None:
    """`exp(sigma ** 2) - 1` and `exp(2 mu + sigma ** 2)` over- and underflow against each other.

    The last two rows sit either side of the small-`sigma` form. The `1e-12` is the ulps of an exponent near `1700`.
    """
    dist = SPECS_BY_NAME["lognormal"].build(regime, params=expected.params)
    got = pl.DataFrame({"z": [0.0] * 4}).select(variance=dist.variance(), std=dist.std())
    assert got["variance"][0] == pytest.approx(expected.variance, rel=1e-12, abs=0.0)
    assert got["std"][0] == pytest.approx(expected.std, rel=1e-12, abs=0.0)


@pytest.mark.parametrize("sigma", [1e-150, 1e-100, 1e-9, 1e-5, 1e-3])
def test_lognormal_variance_keeps_its_digits_at_a_small_sigma(sigma: float) -> None:
    """The exponential of a log would lose digits as `|ln(variance)|` grows, `2.4e-14` at `sigma = 1e-150`."""
    got = pl.DataFrame({"z": [0.0]}).select(r=LogNormal(mu=0.0, sigma=sigma).variance())["r"].item()
    assert got == pytest.approx(math.expm1(sigma**2) * math.exp(sigma**2), rel=1e-14, abs=0.0)


@pytest.mark.parametrize(
    ("dist", "expected"),
    [
        (Normal(mu=0.0, sigma=2.0), 2.0),
        (Exponential(rate=4.0), 0.25),
        (Uniform(min=-3.0, max=7.0), 10.0 / math.sqrt(12.0)),
        (Geometric(p=0.25), math.sqrt(0.75) / 0.25),
        (Pareto(scale=2.0, shape=3.0), math.sqrt(3.0)),
        (NegativeBinomial(r=4.0, p=0.25), 2.0 * math.sqrt(0.75) / 0.25),
        (Triangular(min=-1.0, mode=0.0, max=3.0), math.sqrt(13.0 / 18.0)),
        (InverseGamma(shape=4.0, scale=3.0), 1.0 / math.sqrt(2.0)),
    ],
    ids=["normal", "exponential", "uniform", "geometric", "pareto", "negativebinomial", "triangular", "inversegamma"],
)
def test_std_squared_still_agrees_with_variance_in_the_ordinary_range(
    dist: _UnivariateDistribution, expected: float
) -> None:
    """The overrides must not drift from `variance()` where both are representable."""
    frame = pl.DataFrame({"z": [0.0]})
    got = frame.select(s=dist.std(), v=dist.variance())
    assert got["s"].item() == pytest.approx(expected, rel=1e-15, abs=0.0)
    assert got["s"].item() ** 2 == pytest.approx(got["v"].item(), rel=1e-14, abs=0.0)
