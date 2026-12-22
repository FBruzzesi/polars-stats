"""Algebraic identities: one distribution reducing to another, and a distribution's own symmetry.

None of these is a numeric-parity claim, so scipy is not the oracle: the *other side of the identity*
is. They are per distribution by nature and would be sentinels eight rows out of nine in the registry,
so they live here rather than as fields.

Its neighbour is [`precision_test.py`](precision_test.py), which owns the numerical-regime facts with
no oracle at all.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import polars as pl
import pytest
from hypothesis import given
from hypothesis import strategies as st

from polars_stats import (
    Bernoulli,
    Beta,
    Binomial,
    Cauchy,
    Chi,
    ChiSquared,
    Exponential,
    Gamma,
    Geometric,
    Gumbel,
    InverseGamma,
    Laplace,
    NegativeBinomial,
    Normal,
    Pareto,
    Poisson,
    StudentsT,
    Triangular,
    Uniform,
    Weibull,
)
from tests._polars_compat import assert_series_equal
from tests._registry import MOMENTS, point_column

if TYPE_CHECKING:
    from tests._registry import Method, Moment

_NEG_INF = float("-inf")

# --------------------------------------------------------------------------------------------------
# Beta(1, 1) is Uniform(0, 1).
# --------------------------------------------------------------------------------------------------

_UNIT_XS = [-0.5, 0.0, 0.25, 0.5, 0.75, 1.0, 1.5]  # interior, both boundaries, and both sides outside
_UNIT_QS = [0.0, 0.1, 0.5, 0.9, 1.0]

_UNIT_BETA = Beta(a=1.0, b=1.0)
_UNIT_UNIFORM = Uniform(min=0.0, max=1.0)


@pytest.mark.parametrize("method", ["pdf", "log_pdf", "cdf", "log_cdf", "sf", "log_sf"])
def test_beta_one_one_value_keyed_methods_match_the_unit_uniform(method: Method) -> None:
    df = pl.DataFrame({"x": _UNIT_XS})
    via_beta = df.select(r=getattr(_UNIT_BETA, method)(pl.col("x")))["r"]
    via_uniform = df.select(r=getattr(_UNIT_UNIFORM, method)(pl.col("x")))["r"]
    assert_series_equal(via_beta, via_uniform, rel_tol=0.0, abs_tol=1e-12)


@pytest.mark.parametrize("method", ["ppf", "isf"])
def test_beta_one_one_quantile_methods_match_the_unit_uniform(method: Method) -> None:
    # The Beta inverse is a numerical solve, so agreement is to an ulp or two rather than exact.
    df = pl.DataFrame({"q": _UNIT_QS})
    via_beta = df.select(r=getattr(_UNIT_BETA, method)(pl.col("q")))["r"]
    via_uniform = df.select(r=getattr(_UNIT_UNIFORM, method)(pl.col("q")))["r"]
    assert_series_equal(via_beta, via_uniform, rel_tol=0.0, abs_tol=1e-15)


@pytest.mark.parametrize("moment", ["mean", "variance", "std", "median", "entropy"])
def test_beta_one_one_moments_match_the_unit_uniform(moment: Moment, single_row_frame: pl.DataFrame) -> None:
    via_beta = single_row_frame.select(r=getattr(_UNIT_BETA, moment)()).item(0, "r")
    via_uniform = single_row_frame.select(r=getattr(_UNIT_UNIFORM, moment)()).item(0, "r")
    assert via_beta == pytest.approx(via_uniform, abs=1e-9)


# --------------------------------------------------------------------------------------------------
# Beta(a, b) reflects into Beta(b, a): `F_{a,b}(x) = 1 - F_{b,a}(1 - x)`.
# --------------------------------------------------------------------------------------------------

_BETA_SHAPES = [(2.0, 3.0), (0.5, 0.5), (1.0, 1.0), (5.0, 1.0), (2.0, 8.0)]
_BETA_GRID = [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]


@pytest.mark.parametrize(("a", "b"), _BETA_SHAPES, ids=[f"a={a},b={b}" for a, b in _BETA_SHAPES])
def test_beta_cdf_has_the_reflection_symmetry(a: float, b: float) -> None:
    """`X ~ Beta(a, b)` implies `1 - X ~ Beta(b, a)`."""
    df = pl.DataFrame({"x": _BETA_GRID})
    lhs = df.select(r=Beta(a=a, b=b).cdf(pl.col("x")))["r"]
    rhs = df.select(r=1 - Beta(a=b, b=a).cdf(1 - pl.col("x")))["r"]
    assert_series_equal(lhs, rhs, rel_tol=0.0, abs_tol=1e-12)


_BETA_INVERSE_SHAPES = [(0.5, 2.0), (2.0, 3.0), (5.0, 1.0), (30.0, 200.0), (1e3, 1e6)]
_BETA_INVERSE_QS = [1e-10, 0.01, 0.3, 0.5, 0.9, 0.999]


@pytest.mark.parametrize(("a", "b"), _BETA_INVERSE_SHAPES, ids=[f"a={a},b={b}" for a, b in _BETA_INVERSE_SHAPES])
def test_beta_ppf_has_the_reflection_symmetry(a: float, b: float) -> None:
    """`Beta(a, b).ppf(q) = 1 - Beta(b, a).isf(q)`, absolutely: `1 - isf` cancels where the quantile is tiny."""
    df = pl.DataFrame({"q": _BETA_INVERSE_QS})
    lhs = df.select(r=Beta(a=a, b=b).ppf(pl.col("q")))["r"]
    rhs = df.select(r=1 - Beta(a=b, b=a).isf(pl.col("q")))["r"]
    assert_series_equal(lhs, rhs, rel_tol=0.0, abs_tol=1e-15)


# --------------------------------------------------------------------------------------------------
# Binomial(n=1, p) is Bernoulli(p).
# --------------------------------------------------------------------------------------------------

_PROBS = [0.0, 0.2, 0.5, 0.8, 1.0]
_BERNOULLI_GRID = [-1.0, 0.0, 0.5, 1.0, 2.0]
_BERNOULLI_QUANTILES = [0.1, 0.25, 0.5, 0.75, 0.9]


@pytest.mark.parametrize("p", _PROBS)
@pytest.mark.parametrize("method", ["pmf", "log_pmf", "cdf", "log_cdf", "sf", "log_sf"])
def test_single_trial_binomial_value_keyed_methods_match_bernoulli(p: float, method: Method) -> None:
    df = pl.DataFrame({"x": _BERNOULLI_GRID})
    binom = df.select(r=getattr(Binomial(1, p), method)(pl.col("x")))["r"]
    bern = df.select(r=getattr(Bernoulli(p), method)(pl.col("x")))["r"]
    assert_series_equal(binom, bern, check_names=False)


@pytest.mark.parametrize("p", _PROBS)
@pytest.mark.parametrize("moment", ["mean", "variance", "std", "entropy"])
def test_single_trial_binomial_moments_match_bernoulli(
    p: float, moment: Moment, single_row_frame: pl.DataFrame
) -> None:
    binom = single_row_frame.select(r=getattr(Binomial(1, p), moment)()).item(0, "r")
    bern = single_row_frame.select(r=getattr(Bernoulli(p), moment)()).item(0, "r")
    assert binom == pytest.approx(bern)


@pytest.mark.parametrize("p", [0.2, 0.5, 0.8])
@pytest.mark.parametrize("q", _BERNOULLI_QUANTILES)
def test_single_trial_binomial_ppf_matches_bernoulli(p: float, q: float, single_row_frame: pl.DataFrame) -> None:
    binom = single_row_frame.select(r=Binomial(1, p).ppf(q)).item(0, "r")
    bern = single_row_frame.select(r=Bernoulli(p).ppf(q)).item(0, "r")
    assert binom == bern


# --------------------------------------------------------------------------------------------------
# The exponential is memoryless, and the normal density is symmetric about its mean.
# --------------------------------------------------------------------------------------------------


@given(
    rate=st.floats(min_value=1e-2, max_value=5.0),
    s=st.floats(min_value=0.0, max_value=15.0),
    t=st.floats(min_value=0.0, max_value=15.0),
)
def test_the_exponential_is_memoryless(rate: float, s: float, t: float) -> None:
    """The exponential's defining property: `P(X > s + t | X > s) = P(X > t)`.

    `P(X > s + t | X > s) = sf(s + t) / sf(s)`, which must equal `sf(t)` for every `s, t >= 0`. The
    parameter and offset ranges are bounded so `rate * (s + t)` stays well clear of float underflow,
    keeping both survival values strictly positive (no `0 / 0`).
    """
    dist = Exponential(rate=rate)
    df = pl.DataFrame({"_": [0]})

    conditional = df.select(r=dist.sf(s + t) / dist.sf(s))["r"]
    marginal = df.select(r=dist.sf(t))["r"]

    assert_series_equal(conditional, marginal, rel_tol=1e-9, abs_tol=1e-15, check_names=False)


def test_the_normal_density_is_symmetric_about_its_mean() -> None:
    """`pdf(mu - d) == pdf(mu + d)` exactly, which the parity grid implies only within its tolerance."""
    mean, std = 2.0, 1.5
    df = pl.DataFrame({"d": [0.5, 1.0, 4.0]})
    dist = Normal(mu=mean, sigma=std)
    left = df.select(r=dist.pdf(mean - pl.col("d")))["r"]
    right = df.select(r=dist.pdf(mean + pl.col("d")))["r"]
    assert_series_equal(left, right)


# --------------------------------------------------------------------------------------------------
# Pareto(scale, shape) is Exponential(shape) on the log scale: `ln(X / scale) ~ Exponential(shape)`.
# --------------------------------------------------------------------------------------------------

_PARETO_PARAMS = [(1.0, 1.0), (1.5, 3.0), (0.5, 0.75), (100.0, 10.0)]
_PARETO_IDS = [f"scale={scale},shape={shape}" for scale, shape in _PARETO_PARAMS]
_LOG_RATIOS = [0.0, 0.01, 0.4, 1.0, 2.5, 7.0]
"""`t = ln(x / scale)`, from the support edge out to `sf = e^(-7 shape)`."""
_PARETO_QUANTILES = [0.0, 1e-12, 0.1, 0.5, 0.9, 1 - 1e-12]


@pytest.mark.parametrize(("scale", "shape"), _PARETO_PARAMS, ids=_PARETO_IDS)
@pytest.mark.parametrize("method", ["cdf", "log_cdf", "sf", "log_sf"])
def test_pareto_cumulative_methods_are_the_exponential_on_the_log_ratio(
    scale: float, shape: float, method: Method
) -> None:
    """`F(scale e^t) = F_Exp(t)`: two spellings of one variate, agreeing to a few ulps of `t`."""
    frame = pl.DataFrame({"t": _LOG_RATIOS})
    via_pareto = frame.select(r=getattr(Pareto(scale=scale, shape=shape), method)(scale * pl.col("t").exp()))["r"]
    via_exponential = frame.select(r=getattr(Exponential(rate=shape), method)(pl.col("t")))["r"]
    assert_series_equal(via_pareto, via_exponential, rel_tol=1e-13, abs_tol=0.0)


@pytest.mark.parametrize(("scale", "shape"), _PARETO_PARAMS, ids=_PARETO_IDS)
def test_pareto_density_is_the_exponential_density_over_x(scale: float, shape: float) -> None:
    """The change of variables `x = scale e^t` carries the Jacobian `1 / x`: `pdf(x) x = pdf_Exp(t)`."""
    frame = pl.DataFrame({"t": _LOG_RATIOS}).with_columns(x=scale * pl.col("t").exp())
    pareto, exponential = Pareto(scale=scale, shape=shape), Exponential(rate=shape)
    got = frame.select(pdf=pareto.pdf("x") * pl.col("x"), log_pdf=pareto.log_pdf("x") + pl.col("x").log())
    want = frame.select(pdf=exponential.pdf("t"), log_pdf=exponential.log_pdf("t"))
    assert_series_equal(got["pdf"], want["pdf"], rel_tol=1e-13, abs_tol=0.0)
    assert_series_equal(got["log_pdf"], want["log_pdf"], rel_tol=1e-13, abs_tol=1e-13)


@pytest.mark.parametrize(("scale", "shape"), _PARETO_PARAMS, ids=_PARETO_IDS)
@pytest.mark.parametrize("method", ["ppf", "isf"])
def test_pareto_inverses_exponentiate_the_exponential_inverses(scale: float, shape: float, method: Method) -> None:
    """`ppf(q) = scale exp(ppf_Exp(q))`, the closed endpoints included (`e^0 = 1`, `e^inf = inf`)."""
    frame = pl.DataFrame({"q": _PARETO_QUANTILES})
    via_pareto = frame.select(r=getattr(Pareto(scale=scale, shape=shape), method)(pl.col("q")))["r"]
    via_exponential = frame.select(r=scale * getattr(Exponential(rate=shape), method)(pl.col("q")).exp())["r"]
    assert_series_equal(via_pareto, via_exponential, rel_tol=1e-13, abs_tol=0.0)


# --------------------------------------------------------------------------------------------------
# Weibull(shape, scale) is Exponential(1) on the power scale: `(X / scale) ** shape ~ Exponential(1)`,
# and at `shape = 1` it is Exponential(1 / scale) outright.
# --------------------------------------------------------------------------------------------------

_WEIBULL_PARAMS = [(1.0, 1.0), (0.5, 2.0), (3.0, 0.5), (10.0, 100.0)]
_WEIBULL_IDS = [f"shape={shape},scale={scale}" for shape, scale in _WEIBULL_PARAMS]
_POWERS = [0.0, 0.01, 0.4, 1.0, 2.5, 7.0]
"""`t = (x / scale) ** shape`, from the support edge out to `sf = e ** -7`."""
_WEIBULL_QUANTILES = [0.0, 1e-12, 0.1, 0.5, 0.9, 1 - 1e-12]
_WEIBULL_SCALES = [0.25, 1.0, 3.0]


@pytest.mark.parametrize(("shape", "scale"), _WEIBULL_PARAMS, ids=_WEIBULL_IDS)
@pytest.mark.parametrize("method", ["cdf", "log_cdf", "sf", "log_sf"])
def test_weibull_cumulative_methods_are_the_unit_exponential_on_the_power(
    shape: float, scale: float, method: Method
) -> None:
    """`F(scale t ** (1 / shape)) = F_Exp(1)(t)`: two spellings of one variate, agreeing to a few ulps of `t`."""
    frame = pl.DataFrame({"t": _POWERS})
    weibull_expr = getattr(Weibull(shape=shape, scale=scale), method)(scale * pl.col("t") ** (1.0 / shape))
    via_weibull = frame.select(r=weibull_expr)["r"]
    via_exponential = frame.select(r=getattr(Exponential(rate=1.0), method)(pl.col("t")))["r"]
    assert_series_equal(via_weibull, via_exponential, rel_tol=1e-13, abs_tol=0.0)


@pytest.mark.parametrize(("shape", "scale"), _WEIBULL_PARAMS, ids=_WEIBULL_IDS)
@pytest.mark.parametrize("method", ["ppf", "isf"])
def test_weibull_inverses_are_the_root_of_the_unit_exponential_inverses(
    shape: float, scale: float, method: Method
) -> None:
    """`ppf(q) = scale ppf_Exp(1)(q) ** (1 / shape)`, the closed endpoints included (`0 ** a = 0`, `inf ** a = inf`)."""
    frame = pl.DataFrame({"q": _WEIBULL_QUANTILES})
    via_weibull = frame.select(r=getattr(Weibull(shape=shape, scale=scale), method)(pl.col("q")))["r"]
    exponential = getattr(Exponential(rate=1.0), method)(pl.col("q"))
    via_exponential = frame.select(r=scale * exponential ** (1.0 / shape))["r"]
    assert_series_equal(via_weibull, via_exponential, rel_tol=1e-13, abs_tol=0.0)


@pytest.mark.parametrize("scale", _WEIBULL_SCALES, ids=lambda s: f"scale={s}")
@pytest.mark.parametrize("method", ["pdf", "log_pdf", "cdf", "log_cdf", "sf", "log_sf"])
def test_unit_shape_weibull_value_keyed_methods_match_the_exponential(scale: float, method: Method) -> None:
    """`Weibull(1, scale)` is `Exponential(1 / scale)`, the support edge `0` and a point below it included."""
    frame = pl.DataFrame({"x": [-1.0, 0.0, 0.1 * scale, scale, 5.0 * scale, 40.0 * scale]})
    via_weibull = frame.select(r=getattr(Weibull(shape=1.0, scale=scale), method)(pl.col("x")))["r"]
    via_exponential = frame.select(r=getattr(Exponential(rate=1.0 / scale), method)(pl.col("x")))["r"]
    assert_series_equal(via_weibull, via_exponential, rel_tol=1e-13, abs_tol=0.0)


@pytest.mark.parametrize("scale", _WEIBULL_SCALES, ids=lambda s: f"scale={s}")
@pytest.mark.parametrize("moment", ["mean", "variance", "std", "median", "entropy"])
def test_unit_shape_weibull_moments_match_the_exponential(scale: float, moment: Moment) -> None:
    """The gamma-function moments at `shape = 1` are `Gamma(2) = 1` and `Gamma(3) - 1 = 1`: the exponential's."""
    via_weibull = pl.select(r=getattr(Weibull(shape=1.0, scale=scale), moment)())["r"]
    via_exponential = pl.select(r=getattr(Exponential(rate=1.0 / scale), moment)())["r"]
    assert_series_equal(via_weibull, via_exponential, rel_tol=1e-13, abs_tol=0.0)


# --------------------------------------------------------------------------------------------------
# Gamma(1, rate) is Exponential(rate), and Gamma(n, rate) at an integer shape is the sum of `n` of them:
# its survival function is the Poisson sum `e ** -t sum_{k < n} t ** k / k!` at `t = rate x`.
# --------------------------------------------------------------------------------------------------

_GAMMA_RATES = [0.25, 1.0, 3.0]


@pytest.mark.parametrize("rate", _GAMMA_RATES, ids=lambda r: f"rate={r}")
@pytest.mark.parametrize("method", ["pdf", "log_pdf", "cdf", "log_cdf", "sf", "log_sf", "ppf", "isf"])
def test_unit_shape_gamma_value_keyed_methods_match_the_exponential(rate: float, method: Method) -> None:
    """`Gamma(1, rate)` is `Exponential(rate)`, the support edge, a point below it and the deep `log_sf` included.

    `1e-13` rather than bit equality: the gamma's density and tails are the `exp` of a log and the exponential's
    closed forms are not, so the two differ by a few ulps of the log, `4e-14` relative at `t = 400`.
    """
    column = point_column(method)
    if column == "q":
        points = [0.0, 1e-12, 0.1, 0.5, 0.9, 1 - 1e-12, 1.0]
    else:
        points = [t / rate for t in (-1.0, 0.0, 1e-9, 0.3, 2.0, 40.0, 400.0)]
    frame = pl.DataFrame({column: points})
    via_gamma = frame.select(r=getattr(Gamma(shape=1.0, rate=rate), method)(pl.col(column)))["r"]
    via_exponential = frame.select(r=getattr(Exponential(rate=rate), method)(pl.col(column)))["r"]
    assert_series_equal(via_gamma, via_exponential, rel_tol=1e-13, abs_tol=0.0)


@pytest.mark.parametrize("rate", _GAMMA_RATES, ids=lambda r: f"rate={r}")
@pytest.mark.parametrize("method", ["mean", "variance", "std", "median", "entropy"])
def test_unit_shape_gamma_moments_match_the_exponential(rate: float, method: Moment) -> None:
    """At `shape = 1` the moments are `1 / rate`, `1 / rate ** 2`, `ln 2 / rate` and `1 - ln(rate)`."""
    via_gamma = pl.select(r=getattr(Gamma(shape=1.0, rate=rate), method)())["r"]
    via_exponential = pl.select(r=getattr(Exponential(rate=rate), method)())["r"]
    assert_series_equal(via_gamma, via_exponential, rel_tol=1e-13, abs_tol=0.0)


@pytest.mark.parametrize("shape", [2, 3, 7, 20], ids=lambda n: f"shape={n}")
def test_integer_shape_gamma_log_sf_is_the_poisson_sum(shape: int) -> None:
    """`ln Q(n, t) = -t + ln sum_{k < n} t ** k / k!` exactly, out to `t = 1e4` where `sf` is `e ** -9870`.

    The finite sum checks the continued fraction's log well past where any linear oracle has underflowed.
    Only from `t = n` up, where `Q` is the small tail: below it `-t` and the log of the sum cancel in the oracle.
    """
    ts = [float(shape), 2.0 * shape, 30.0 * shape, 700.0, 1e4]
    expected = [-t + math.log(math.fsum(t**k / math.factorial(k) for k in range(shape))) for t in ts]
    got = pl.DataFrame({"x": [t / 2.0 for t in ts]}).select(r=Gamma(shape=float(shape), rate=2.0).log_sf(pl.col("x")))
    assert_series_equal(got["r"], pl.Series(values=expected), rel_tol=1e-13, abs_tol=0.0, check_names=False)


# --------------------------------------------------------------------------------------------------
# ChiSquared(dof) is Gamma(dof / 2, 1 / 2), and ChiSquared(2)'s survival function is `exp(-x / 2)`.
# --------------------------------------------------------------------------------------------------

# Across the gamma's Stirling (`dof = 20`) and Temme (`dof = 200`) switches.
_CHISQUARED_DOFS = [0.3, 1.0, 2.0, 7.0, 20.0, 250.0]
_CHISQUARED_VALUE_KEYED: list[Method] = ["pdf", "log_pdf", "cdf", "log_cdf", "sf", "log_sf", "ppf", "isf"]


@pytest.mark.parametrize("dof", _CHISQUARED_DOFS, ids=lambda dof: f"dof={dof}")
@pytest.mark.parametrize("method", _CHISQUARED_VALUE_KEYED)
def test_chisquared_value_keyed_methods_are_the_gamma_at_half_dof_and_rate(dof: float, method: Method) -> None:
    """Bit for bit, with `dof` a constant and a column: both run `gamma.rs`'s `ScaledGamma` at `(dof / 2, 1 / 2)`."""
    column = point_column(method)
    quantiles = [0.0, 1e-300, 1e-6, 0.3, 0.5, 0.99, 1.0]
    points = quantiles if column == "q" else [-1.0, 0.0, 1e-300, 0.1, dof, 5.0 * dof, 1e4]
    frame = pl.DataFrame({column: points, "dof": [dof] * len(points)})
    for chisquared, gamma in [
        (ChiSquared(dof=dof), Gamma(shape=dof / 2.0, rate=0.5)),
        (ChiSquared(dof="dof"), Gamma(shape=pl.col("dof") / 2.0, rate=0.5)),
    ]:
        via_chisquared = frame.select(r=getattr(chisquared, method)(pl.col(column)))["r"]
        via_gamma = frame.select(r=getattr(gamma, method)(pl.col(column)))["r"]
        assert_series_equal(via_chisquared, via_gamma, rel_tol=0.0, abs_tol=0.0)


@pytest.mark.parametrize("dof", _CHISQUARED_DOFS, ids=lambda dof: f"dof={dof}")
@pytest.mark.parametrize("method", MOMENTS)
def test_chisquared_moments_are_the_gamma_at_half_dof_and_rate(dof: float, method: Moment) -> None:
    """Bit for bit but `variance`, with `dof` a constant and a column; the exact `2 dof` is not `Gamma`'s `std ** 2`."""
    frame = pl.DataFrame({"dof": [dof]})
    rel_tol = 1e-15 if method == "variance" else 0.0
    for chisquared, gamma in [
        (ChiSquared(dof=dof), Gamma(shape=dof / 2.0, rate=0.5)),
        (ChiSquared(dof="dof"), Gamma(shape=pl.col("dof") / 2.0, rate=0.5)),
    ]:
        via_chisquared = frame.select(r=getattr(chisquared, method)())["r"]
        via_gamma = frame.select(r=getattr(gamma, method)())["r"]
        assert_series_equal(via_chisquared, via_gamma, rel_tol=rel_tol, abs_tol=0.0)


@pytest.mark.parametrize("dtype", [pl.Int8(), pl.Int64()], ids=str)
def test_chisquared_variance_of_an_integer_dof_column_is_float(dtype: pl.DataType) -> None:
    """`2 dof` in `Float64`, so a narrow integer `dof` does not wrap."""
    frame = pl.DataFrame({"dof": pl.Series([3, 100], dtype=dtype)})
    got = frame.select(r=ChiSquared(dof="dof").variance())["r"]
    assert_series_equal(got, pl.Series("r", [6.0, 200.0]), rel_tol=0.0, abs_tol=0.0)


def test_chisquared_seeded_samples_are_the_gamma_at_half_dof_and_rate() -> None:
    """statrs' chi-squared draws through its `Gamma(dof / 2, 1 / 2)`, so a seed gives the same draws."""
    frame = pl.DataFrame({"dof": [0.3, 1.0, 7.0, 250.0] * 25})
    got = frame.select(
        chisquared=ChiSquared(dof="dof").sample(seed=7),
        gamma=Gamma(shape=pl.col("dof") / 2.0, rate=0.5).sample(seed=7),
        chisquared_scalar=ChiSquared(dof=7.0).samples(3, seed=7),
        gamma_scalar=Gamma(shape=3.5, rate=0.5).samples(3, seed=7),
    )
    assert_series_equal(got["chisquared"], got["gamma"], rel_tol=0.0, abs_tol=0.0, check_names=False)
    assert_series_equal(got["chisquared_scalar"], got["gamma_scalar"], rel_tol=0.0, abs_tol=0.0, check_names=False)


def test_two_degree_chisquared_log_sf_is_the_exact_exponential_tail() -> None:
    """`ChiSquared(2).log_sf(x)` is `-x / 2` exactly, an oracle that holds where scipy's `logsf` has saturated."""
    xs = [1e-300, 1e-8, 0.5, 3.0, 80.0, 1500.0, 1e5, 1e300]
    got = pl.DataFrame({"x": xs}).select(r=ChiSquared(dof=2.0).log_sf(pl.col("x")))["r"]
    assert_series_equal(got, pl.Series("r", [-x / 2.0 for x in xs]), rel_tol=1e-13, abs_tol=0.0)


# --------------------------------------------------------------------------------------------------
# InverseGamma(shape, scale) is `scale / Y` for `Y ~ Gamma(shape, 1)`: its tails are the gamma's at `t = scale / x`
# with the two swapped, its inverses are `scale` over the gamma's opposite inverse, and at `shape = 1` its cdf is
# `exp(-scale / x)`.
# --------------------------------------------------------------------------------------------------

# Across the gamma's Stirling (`shape = 10`) and Temme (`shape = 100`) switches.
_INVERSE_GAMMA_SHAPES = [0.3, 1.0, 2.5, 20.0, 250.0]
_INVERSE_GAMMA_SCALE = 3.0
_SWAPPED_GAMMA_TAIL: dict[Method, Method] = {"cdf": "sf", "log_cdf": "log_sf", "sf": "cdf", "log_sf": "log_cdf"}


@pytest.mark.parametrize("shape", _INVERSE_GAMMA_SHAPES, ids=lambda shape: f"shape={shape}")
@pytest.mark.parametrize("method", list(_SWAPPED_GAMMA_TAIL))
def test_inverse_gamma_tails_are_the_gamma_tails_at_scale_over_x(shape: float, method: Method) -> None:
    """Bit for bit: both run `IncompleteGamma::tails` at the same `t`, formed here in Python so no polars kernel
    rounds it differently.
    """
    xs = [1e-3, 0.05, 0.5, _INVERSE_GAMMA_SCALE / shape, 7.0, 1e3, 1e250]
    frame = pl.DataFrame({"x": xs, "t": [_INVERSE_GAMMA_SCALE / x for x in xs]})
    got = frame.select(
        inverse=getattr(InverseGamma(shape=shape, scale=_INVERSE_GAMMA_SCALE), method)(pl.col("x")),
        gamma=getattr(Gamma(shape=shape, rate=1.0), _SWAPPED_GAMMA_TAIL[method])(pl.col("t")),
    )
    assert_series_equal(got["inverse"], got["gamma"], rel_tol=0.0, abs_tol=0.0, check_names=False)


@pytest.mark.parametrize("shape", _INVERSE_GAMMA_SHAPES, ids=lambda shape: f"shape={shape}")
@pytest.mark.parametrize(("method", "gamma_method"), [("ppf", "isf"), ("isf", "ppf")])
def test_inverse_gamma_inverses_are_scale_over_the_gamma_inverses(
    shape: float, method: Method, gamma_method: Method
) -> None:
    """To a few ulps: `scale exp(-u / 2) exp(-u / 2)` against `scale / (exp(u / 2) exp(u / 2))` at the same `u`."""
    frame = pl.DataFrame({"q": [0.0, 1e-300, 1e-6, 0.3, 0.5, 0.99, 1.0]})
    got = frame.select(
        inverse=getattr(InverseGamma(shape=shape, scale=_INVERSE_GAMMA_SCALE), method)(pl.col("q")),
        gamma=_INVERSE_GAMMA_SCALE / getattr(Gamma(shape=shape, rate=1.0), gamma_method)(pl.col("q")),
    )
    assert_series_equal(got["inverse"], got["gamma"], rel_tol=1e-15, abs_tol=0.0, check_names=False)


def test_unit_shape_inverse_gamma_tails_are_the_exact_exponential() -> None:
    """`InverseGamma(1, scale)` has `cdf = exp(-scale / x)`, so `log_cdf` is `-scale / x` itself and `sf` is
    `-expm1(-scale / x)`: exact oracles, out to where `cdf` has underflowed and `sf` is `3e-300`.

    `1e-13`, not `1e-15`: the gamma's lower tail is `exp` of a log near `ln t = -690` at `x = 1e300`, whose rounding
    is `3.5e-14` there, bit for bit what `Gamma(1, 1).log_sf` returns at the same `t`.
    """
    xs = [1e-3, 0.01, 0.5, 3.0, 80.0, 1e5, 1e300]
    ts = [_INVERSE_GAMMA_SCALE / x for x in xs]
    got = pl.DataFrame({"x": xs}).select(
        cdf=InverseGamma(shape=1.0, scale=_INVERSE_GAMMA_SCALE).cdf(pl.col("x")),
        log_cdf=InverseGamma(shape=1.0, scale=_INVERSE_GAMMA_SCALE).log_cdf(pl.col("x")),
        sf=InverseGamma(shape=1.0, scale=_INVERSE_GAMMA_SCALE).sf(pl.col("x")),
    )
    assert_series_equal(got["cdf"], pl.Series("cdf", [math.exp(-t) for t in ts]), rel_tol=1e-13, abs_tol=0.0)
    assert_series_equal(got["log_cdf"], pl.Series("log_cdf", [-t for t in ts]), rel_tol=1e-13, abs_tol=0.0)
    assert_series_equal(got["sf"], pl.Series("sf", [-math.expm1(-t) for t in ts]), rel_tol=1e-13, abs_tol=0.0)


# --------------------------------------------------------------------------------------------------
# Chi(dof) is `sqrt(Y)` for `Y ~ ChiSquared(dof)`: its tails at `x` are the chi-squared's at `x**2`, its inverses are
# the roots of the chi-squared's, and so are its seeded draws. `Chi(2)` is the Rayleigh and `Chi(1)` the half-normal.
# --------------------------------------------------------------------------------------------------

# Across the gamma's Stirling (`dof = 20`) and Temme (`dof = 200`) switches.
_CHI_DOFS = [0.6, 1.0, 3.0, 45.0, 500.0]
# Dyadic, so every square is exact in `float64`.
_CHI_EXACT_SQUARES = [0.0, 2.0**-300, 0.0625, 0.5, 1.25, 3.0, 7.5, 22.0, 2.0**300]


@pytest.mark.parametrize("dof", _CHI_DOFS, ids=lambda dof: f"dof={dof}")
@pytest.mark.parametrize("method", ["cdf", "log_cdf", "sf", "log_sf"])
def test_chi_tails_are_the_chi_squared_tails_at_x_squared(dof: float, method: Method) -> None:
    """Bit for bit: both run `IncompleteGamma::tails` at `t = x**2 / 2`, and every `x` here has an exact square."""
    frame = pl.DataFrame({"x": _CHI_EXACT_SQUARES, "y": [x * x for x in _CHI_EXACT_SQUARES]})
    got = frame.select(
        chi=getattr(Chi(dof=dof), method)(pl.col("x")), chisquared=getattr(ChiSquared(dof=dof), method)(pl.col("y"))
    )
    assert_series_equal(got["chi"], got["chisquared"], rel_tol=0.0, abs_tol=0.0, check_names=False)


@pytest.mark.parametrize("dof", _CHI_DOFS, ids=lambda dof: f"dof={dof}")
@pytest.mark.parametrize("method", ["ppf", "isf"])
def test_chi_inverses_are_the_roots_of_the_chi_squared_inverses(dof: float, method: Method) -> None:
    """To a few ulps: `(sqrt(2) exp(u / 2)) ** 2` against `(exp(u / 2) / (1 / 2)) exp(u / 2)` at the same `u`."""
    frame = pl.DataFrame({"q": [0.0, 1e-300, 1e-6, 0.3, 0.5, 0.99, 1.0]})
    got = frame.select(
        chi=getattr(Chi(dof=dof), method)(pl.col("q")) ** 2,
        chisquared=getattr(ChiSquared(dof=dof), method)(pl.col("q")),
    )
    assert_series_equal(got["chi"], got["chisquared"], rel_tol=1e-15, abs_tol=0.0, check_names=False)


def test_two_degree_chi_is_the_rayleigh() -> None:
    """`Chi(2)` has `sf = exp(-x**2 / 2)` and density `x exp(-x**2 / 2)`, so `log_sf` is `-x**2 / 2` itself:
    exact oracles at a dyadic `x`, out past where `sf` underflows, through `x = 2 ** 512` and `1.25 * 2 ** 512`,
    where `x ** 2` overflows but `x ** 2 / 2` does not, to `1.5 * 2 ** 512`, where it does.

    `1e-13`, not `1e-15`: the gamma's lower tail is `exp` of a log near `ln t = -417` at `x = 2 ** -300`, whose
    rounding is `1.6e-14` there, bit for bit what `ChiSquared(2).cdf` returns at `x ** 2`.
    """
    xs = [*_CHI_EXACT_SQUARES[1:-1], 40.0, 2.0**100, 2.0**512, 1.25 * 2.0**512, 1.5 * 2.0**512]
    halves = [x * (x / 2.0) for x in xs]
    rayleigh = Chi(dof=2.0)
    got = pl.DataFrame({"x": xs}).select(
        cdf=rayleigh.cdf(pl.col("x")),
        sf=rayleigh.sf(pl.col("x")),
        log_sf=rayleigh.log_sf(pl.col("x")),
        log_pdf=rayleigh.log_pdf(pl.col("x")),
    )
    assert_series_equal(got["cdf"], pl.Series("cdf", [-math.expm1(-h) for h in halves]), rel_tol=1e-13, abs_tol=0.0)
    assert_series_equal(got["sf"], pl.Series("sf", [math.exp(-h) for h in halves]), rel_tol=1e-13, abs_tol=0.0)
    assert_series_equal(got["log_sf"], pl.Series("log_sf", [-h for h in halves]), rel_tol=1e-13, abs_tol=0.0)
    log_density = [math.log(x) - h for x, h in zip(xs, halves, strict=True)]
    assert_series_equal(got["log_pdf"], pl.Series("log_pdf", log_density), rel_tol=1e-13, abs_tol=0.0)


def test_one_degree_chi_is_the_half_normal() -> None:
    """`Chi(1)` has `cdf = erf(x / sqrt(2))`, `sf = erfc(x / sqrt(2))` and density `sqrt(2 / pi) exp(-x**2 / 2)`."""
    xs = [1e-8, 0.0625, 0.5, 1.25, 3.0, 6.0]
    half_normal = Chi(dof=1.0)
    got = pl.DataFrame({"x": xs}).select(
        pdf=half_normal.pdf(pl.col("x")), cdf=half_normal.cdf(pl.col("x")), sf=half_normal.sf(pl.col("x"))
    )
    density = [math.sqrt(2.0 / math.pi) * math.exp(-x * x / 2.0) for x in xs]
    assert_series_equal(got["pdf"], pl.Series("pdf", density), rel_tol=1e-14, abs_tol=0.0)
    erf = [math.erf(x / math.sqrt(2.0)) for x in xs]
    erfc = [math.erfc(x / math.sqrt(2.0)) for x in xs]
    assert_series_equal(got["cdf"], pl.Series("cdf", erf), rel_tol=1e-14, abs_tol=0.0)
    assert_series_equal(got["sf"], pl.Series("sf", erfc), rel_tol=1e-14, abs_tol=0.0)


@pytest.mark.parametrize(
    ("dof", "rel_tol"),
    [(3.0, 1e-15), (2.0, 1e-15), (math.nextafter(2.0, 0.0), 1e-14), (0.5, 1e-14)],
    ids=["dof=3", "dof=2", "below-2", "dof=0.5"],
)
def test_chi_seeded_samples_are_the_roots_of_the_chi_squared_samples(dof: float, rel_tol: float) -> None:
    """A seed draws the square roots of the same seed's `ChiSquared(dof)` draws, on both sides of the boost below
    `dof = 2`: the random stream is read call for call, and only the roundings differ.

    Below the boost statrs forms `U ** (2 / dof)` with `powf` and this sampler `exp(ln(U) / dof)`, each relatively
    off by about `|ln(U ** (2 / dof))|` ulps: `3.7e-15` worst over `200_000` draws at `dof = 0.5` and `2.1e-15` an ulp
    below `2`, against `5.8e-16` at `dof = 2` and `3`.
    """
    got = pl.DataFrame({"i": range(10_000)}).select(
        chi=Chi(dof=dof).sample(seed=42) ** 2, chisquared=ChiSquared(dof=dof).sample(seed=42)
    )
    assert_series_equal(got["chi"], got["chisquared"], rel_tol=rel_tol, abs_tol=0.0, check_names=False)


# --------------------------------------------------------------------------------------------------
# Poisson(rate) at `k` is Gamma(k + 1, 1) at `rate` with the tails swapped: `P(X <= k)` is the gamma's upper tail and
# `P(X > k)` its lower one. The mass is the gamma's density.
# --------------------------------------------------------------------------------------------------

_POISSON_RATES = [0.3, 4.5, 150.0]
_POISSON_KS = [0.0, 3.0, 99.0, 100.0, 1000.0]  # straddling the incomplete gamma's switch to Temme at shape 100
_POISSON_TAILS_AS_GAMMA: list[tuple[Method, Method]] = [
    ("cdf", "sf"),
    ("log_cdf", "log_sf"),
    ("sf", "cdf"),
    ("log_sf", "log_cdf"),
]


def _gamma_at_rate(method: Method, rate: float) -> pl.Series:
    """`method` of `Gamma(k + 1, 1)` at `rate`, one row per `k` in `_POISSON_KS`."""
    frame = pl.DataFrame({"shape": [k + 1.0 for k in _POISSON_KS]})
    return frame.select(r=getattr(Gamma(shape=pl.col("shape"), rate=1.0), method)(rate))["r"]


@pytest.mark.parametrize("rate", _POISSON_RATES, ids=lambda rate: f"rate={rate}")
@pytest.mark.parametrize(("method", "gamma_method"), _POISSON_TAILS_AS_GAMMA, ids=str)
def test_poisson_tails_are_the_gamma_tails_at_shape_k_plus_one(
    rate: float, method: Method, gamma_method: Method
) -> None:
    """Bit for bit: both read one incomplete gamma at `t = rate`, so a swapped tail would be off by its complement."""
    via_poisson = pl.DataFrame({"k": _POISSON_KS}).select(r=getattr(Poisson(rate), method)(pl.col("k")))["r"]
    assert_series_equal(via_poisson, _gamma_at_rate(gamma_method, rate), rel_tol=0.0, abs_tol=0.0, check_names=False)


@pytest.mark.parametrize("rate", _POISSON_RATES, ids=lambda rate: f"rate={rate}")
def test_poisson_log_pmf_is_the_gamma_log_density_at_shape_k_plus_one(rate: float) -> None:
    """`rate ** k e ** -rate / k!` is the `Gamma(k + 1, 1)` density at `rate`.

    `1e-13` rather than bit equality: the mass is the prefactor at shape `k`, the density the one at `k + 1` less
    `ln((k + 1) / rate)`, so the two spellings round differently.
    """
    via_poisson = pl.DataFrame({"k": _POISSON_KS}).select(r=Poisson(rate).log_pmf(pl.col("k")))["r"]
    assert_series_equal(via_poisson, _gamma_at_rate("log_pdf", rate), rel_tol=1e-13, abs_tol=0.0, check_names=False)


# --------------------------------------------------------------------------------------------------
# Geometric at `p = 1`: the whole mass on `k = 1`, and the branch ordering that keeps `NaN` out of it.
#
# At `p = 1` the shared entry `log1p(-p)` is `-inf`, so `floor(value) * log1p(-p)` is `NaN` for every
# `value` in `[0, 1)` and `-inf` above it. Each of `_cdf`, `_log_cdf`, `_sf` and `_log_sf` answers its
# below-support constant *before* forming that product, and each inverse short-circuits on `p == 1`
# before dividing `-inf` by `-inf`. Nothing else pins that ordering: the scipy parity grid excludes
# `p = 1` (scipy's generic discrete `ppf`, `isf`, `median` and `entropy` do not answer there) and the
# registry's own strategy tops out below it, so a reordered branch would leak `NaN` and still ship green.
# --------------------------------------------------------------------------------------------------

# One row per (method, value) with the exact answer of the `p = 1` point mass. Keyed by method name
# and reached with `getattr`, as the rest of this file does: a lambda per row would only respell the
# key it is already filed under.
_MASS_POINT_CASES: dict[Method, list[tuple[float, float]]] = {
    "pmf": [(-1.0, 0.0), (0.0, 0.0), (0.5, 0.0), (1.0, 1.0), (2.0, 0.0), (10.0, 0.0)],
    "log_pmf": [(-1.0, _NEG_INF), (0.0, _NEG_INF), (0.5, _NEG_INF), (1.0, 0.0), (2.0, _NEG_INF)],
    "cdf": [(-1.0, 0.0), (0.0, 0.0), (0.5, 0.0), (1.0, 1.0), (2.0, 1.0), (1e6, 1.0)],
    "log_cdf": [(-1.0, _NEG_INF), (0.0, _NEG_INF), (0.5, _NEG_INF), (1.0, 0.0), (2.0, 0.0), (1e6, 0.0)],
    "sf": [(-1.0, 1.0), (0.0, 1.0), (0.5, 1.0), (1.0, 0.0), (2.0, 0.0), (1e6, 0.0)],
    "log_sf": [(-1.0, 0.0), (0.0, 0.0), (0.5, 0.0), (1.0, _NEG_INF), (2.0, _NEG_INF), (1e6, _NEG_INF)],
}


@pytest.mark.parametrize(("method", "cases"), _MASS_POINT_CASES.items())
def test_degenerate_geometric_value_keyed_method(
    method: Method, cases: list[tuple[float, float]], single_row_frame: pl.DataFrame
) -> None:
    """Exact, and never `NaN`: `0 * -inf` must not reach the result on either side of the support."""
    for value, expected in cases:
        got = single_row_frame.select(r=getattr(Geometric(p=1.0), method)(pl.lit(value)))["r"].item()
        assert not math.isnan(got), f"{method}({value}) -> NaN"
        assert got == expected, f"{method}({value}) -> {got}, want {expected}"


@pytest.mark.parametrize(("method", "cases"), _MASS_POINT_CASES.items())
def test_degenerate_geometric_value_keyed_method_from_a_column(
    method: Method, cases: list[tuple[float, float]]
) -> None:
    """The per-row path answers identically: `p = 1` is a value, not a constant-folding artefact."""
    frame = pl.DataFrame({"p": [1.0] * len(cases), "v": [v for v, _ in cases]})
    got = frame.select(r=getattr(Geometric(p=pl.col("p")), method)(pl.col("v")))["r"].to_list()
    assert got == [e for _, e in cases]


_DEGENERATE_QUANTILES = [0.0, 1e-300, 0.25, 0.5, 0.75, 1.0]


@pytest.mark.parametrize("quantile", _DEGENERATE_QUANTILES)
def test_degenerate_geometric_inverses_collapse_to_the_mass_point(
    quantile: float, single_row_frame: pl.DataFrame
) -> None:
    """Every quantile inverts to `k = 1`, including the endpoints where the ratio would be `NaN`."""
    frame = single_row_frame.select(ppf=Geometric(p=1.0).ppf(quantile), isf=Geometric(p=1.0).isf(quantile))
    assert frame.item(0, "ppf") == 1.0
    assert frame.item(0, "isf") == 1.0


@pytest.mark.parametrize("method", ["ppf", "isf"])
def test_degenerate_geometric_inverses_collapse_to_the_mass_point_from_a_column(method: Method) -> None:
    """The per-row path short-circuits on `p == 1` too: `p = 1` is a value, not a constant-folding artefact."""
    frame = pl.DataFrame({"p": [1.0] * len(_DEGENERATE_QUANTILES), "q": _DEGENERATE_QUANTILES})
    got = frame.select(r=getattr(Geometric(p=pl.col("p")), method)(pl.col("q")))["r"].to_list()
    assert got == [1.0] * len(_DEGENERATE_QUANTILES)


def test_degenerate_geometric_moments(single_row_frame: pl.DataFrame) -> None:
    """A point mass at `k = 1`: mean `1`, no spread, and entropy `0` by the `0 log 0 = 0` convention."""
    g = Geometric(p=1.0)
    got = single_row_frame.select(
        mean=g.mean(), variance=g.variance(), std=g.std(), median=g.median(), entropy=g.entropy()
    )
    assert got.item(0, "mean") == 1.0
    assert got.item(0, "variance") == 0.0
    assert got.item(0, "std") == 0.0
    assert got.item(0, "median") == 1.0
    assert got.item(0, "entropy") == 0.0


def test_degenerate_geometric_sample_is_always_the_mass_point() -> None:
    """Every trial succeeds, so every draw is `1`."""
    frame = pl.DataFrame({"_": range(64)})
    drawn = frame.select(r=Geometric(p=1.0).sample(seed=7))["r"]
    assert drawn.dtype == pl.UInt64
    assert drawn.unique().to_list() == [1]


@pytest.mark.parametrize("method", ["ppf", "isf"])
def test_degenerate_negative_binomial_inverses_collapse_to_the_mass_point(method: Method) -> None:
    """At `p = 1` every quantile is `0`, from a constant `p` and from a column of them."""
    frame = pl.DataFrame({"p": [1.0] * len(_DEGENERATE_QUANTILES), "q": _DEGENERATE_QUANTILES})
    for dist in (NegativeBinomial(r=2.5, p=1.0), NegativeBinomial(r=2.5, p=pl.col("p"))):
        got = frame.select(r=getattr(dist, method)(pl.col("q")))["r"].to_list()
        assert got == [0.0] * len(_DEGENERATE_QUANTILES)


def test_degenerate_negative_binomial_draws_are_the_mass_point() -> None:
    """At `p = 1` no trial fails, so every draw is `0`, from a constant `p` and from a column of them."""
    frame = pl.DataFrame({"p": [1.0] * 64})
    for dist in (NegativeBinomial(r=2.5, p=1.0), NegativeBinomial(r=2.5, p=pl.col("p"))):
        drawn = frame.select(one=dist.sample(seed=7), many=dist.samples(3, seed=7))
        assert drawn["one"].dtype == pl.UInt64
        assert drawn["one"].unique().to_list() == [0]
        assert drawn["many"].explode().unique().to_list() == [0]


# --------------------------------------------------------------------------------------------------
# NegativeBinomial(r, p) at `k` is the incomplete beta `I_p(r, k + 1)`: `Beta(r, k + 1)` at `p`, and for an integer `r`
# the binomial tail `P(Binomial(r + k, p) >= r)`. At `r = 1` it is `Geometric(p)` read at `k + 1`.
# --------------------------------------------------------------------------------------------------

_NB_POINTS = [0.0, 1.0, 4.0, 37.0, 400.0]


def _negative_binomial_at_points(r: float, p: float, method: Method) -> pl.Series:
    return pl.DataFrame({"k": _NB_POINTS}).select(r=getattr(NegativeBinomial(r=r, p=p), method)(pl.col("k")))["r"]


@pytest.mark.parametrize("p", [1e-6, 0.3, 0.9, 1.0 - 1e-12])
@pytest.mark.parametrize("r", [1e-3, 2.5, 40.0])
@pytest.mark.parametrize("method", ["log_cdf", "log_sf"])
def test_negative_binomial_log_tails_are_the_beta_tails_at_p(r: float, p: float, method: Method) -> None:
    """Bit for bit: one incomplete beta, called with the same shapes at the same `(p, 1 - p)`."""
    frame = pl.DataFrame({"b": [k + 1.0 for k in _NB_POINTS]})
    via_beta = frame.select(r=getattr(Beta(a=r, b=pl.col("b")), method)(p))["r"]
    assert_series_equal(
        _negative_binomial_at_points(r, p, method), via_beta, rel_tol=0.0, abs_tol=0.0, check_names=False
    )


@pytest.mark.parametrize("p", [1e-6, 0.3, 0.9])
@pytest.mark.parametrize("r", [1, 3, 25])
def test_negative_binomial_cdf_is_the_binomial_tail_at_integer_r(r: int, p: float) -> None:
    """`P(NB <= k) = P(Binomial(r + k, p) >= r)`: the `r`-th success comes within `r + k` trials.

    Bit for bit on both scales, where both read `I_p(r, k + 1)`.
    """
    frame = pl.DataFrame({"n": [r + int(k) for k in _NB_POINTS]})
    binomial = Binomial(n=pl.col("n"), p=p)
    via_binomial = frame.select(ls=binomial.log_sf(r - 1), sf=binomial.sf(r - 1))
    log_cdf = _negative_binomial_at_points(float(r), p, "log_cdf")
    assert_series_equal(log_cdf, via_binomial["ls"], rel_tol=0.0, abs_tol=0.0, check_names=False)
    cdf = _negative_binomial_at_points(float(r), p, "cdf")
    assert_series_equal(cdf, via_binomial["sf"], rel_tol=0.0, abs_tol=0.0, check_names=False)


@pytest.mark.parametrize("p", [1e-6, 0.3, 0.9, 1.0])
@pytest.mark.parametrize("method", ["pmf", "log_pmf", "cdf", "log_cdf", "sf", "log_sf"])
def test_single_success_negative_binomial_is_the_geometric_shifted_by_one(method: Method, p: float) -> None:
    """`NegativeBinomial(1, p)` counts failures from `0`, `Geometric(p)` trials from `1`.

    `1e-14` rather than bit equality: the geometric is a closed form, the negative binomial the incomplete beta.
    """
    geometric = pl.DataFrame({"k": [k + 1.0 for k in _NB_POINTS]}).select(
        r=getattr(Geometric(p=p), method)(pl.col("k"))
    )
    assert_series_equal(
        _negative_binomial_at_points(1.0, p, method), geometric["r"], rel_tol=1e-14, abs_tol=1e-300, check_names=False
    )


# --------------------------------------------------------------------------------------------------
# StudentsT(1, loc, scale) is Cauchy(loc, scale); StudentsT is symmetric about `loc`; its far tail is
# `I_x(dof / 2, 1 / 2) / 2` at `x = dof / (dof + t^2)`; and as `dof -> inf` it is Normal(loc, scale).
# --------------------------------------------------------------------------------------------------

_T_LOC, _T_SCALE = -1.25, 2.5
_CAUCHY_XS = [-1e200, -1e6, -40.0, -3.0, -1.25, 0.5, 2.5, 1e3, 1e200]
_CAUCHY_QS = [0.0, 1e-12, 0.1, 0.3, 0.5, 0.6, 0.9, 1 - 1e-12, 1.0]


@pytest.mark.parametrize("method", ["pdf", "log_pdf", "cdf", "log_cdf", "sf", "log_sf", "ppf", "isf"])
def test_students_t_with_one_dof_is_the_cauchy(method: Method) -> None:
    """Every value-keyed method agrees with `Cauchy`'s closed forms out past `|t| = 1e154`, to `1e-13` relative.

    Not tighter: the t's tail is the `exp` of its log, which at `|t| = 4e199` is `-460` and carries that many ulps of
    its own rounding, `4.8e-14`. The inverses share `cauchy.rs`'s quantile, so they agree bit for bit.
    """
    points = _CAUCHY_QS if method in ("ppf", "isf") else _CAUCHY_XS
    frame = pl.DataFrame({"x": points})
    via_t = frame.select(r=getattr(StudentsT(dof=1.0, loc=_T_LOC, scale=_T_SCALE), method)(pl.col("x")))["r"]
    via_cauchy = frame.select(r=getattr(Cauchy(loc=_T_LOC, scale=_T_SCALE), method)(pl.col("x")))["r"]
    rel_tol = 0.0 if method in ("ppf", "isf") else 1e-13
    assert_series_equal(via_t, via_cauchy, rel_tol=rel_tol, abs_tol=0.0)


_SYMMETRY_DOFS = [0.5, 3.0, 4.5, 1e6]
# `1.5 +- d` is exact for each, so both sides read the same distance.
_SYMMETRY_DISTANCES = [0.0, 0.25, 1.0, 3.5, 1e3, 2.0**40]


@pytest.mark.parametrize("dof", _SYMMETRY_DOFS, ids=lambda dof: f"dof={dof}")
def test_students_t_tails_are_mirror_images_bit_for_bit(dof: float) -> None:
    """`cdf(loc - d) == sf(loc + d)` and the same for the logs, to the last bit: one body serves both tails."""
    dist = StudentsT(dof=dof, loc=1.5, scale=2.0)
    frame = pl.DataFrame({"d": _SYMMETRY_DISTANCES})
    got = frame.select(
        cdf=dist.cdf(1.5 - pl.col("d")),
        sf=dist.sf(1.5 + pl.col("d")),
        log_cdf=dist.log_cdf(1.5 - pl.col("d")),
        log_sf=dist.log_sf(1.5 + pl.col("d")),
    )
    assert_series_equal(got["cdf"], got["sf"], rel_tol=0.0, abs_tol=0.0, check_names=False)
    assert_series_equal(got["log_cdf"], got["log_sf"], rel_tol=0.0, abs_tol=0.0, check_names=False)


@pytest.mark.parametrize("dof", [*_SYMMETRY_DOFS, 1.0, 2.0, 4.0], ids=lambda dof: f"dof={dof}")
def test_students_t_isf_is_the_reflected_ppf(dof: float) -> None:
    """`isf(q) == 2 loc - ppf(q)`, bit for bit at `loc = 0`, where the reflection adds no rounding of its own."""
    dist = StudentsT(dof=dof, scale=2.0)
    got = pl.DataFrame({"q": [0.0, 1e-300, 1e-9, 0.2, 0.5, 0.7, 1 - 1e-9, 1.0]}).select(
        isf=dist.isf(pl.col("q")), ppf=dist.ppf(pl.col("q"))
    )
    assert_series_equal(got["isf"], -got["ppf"], rel_tol=0.0, abs_tol=0.0, check_names=False)


@pytest.mark.parametrize("dof", [0.5, 3.0, 4.5, 40.0], ids=lambda dof: f"dof={dof}")
def test_students_t_far_tail_is_half_the_incomplete_beta(dof: float) -> None:
    """`log_cdf(t) = ln(1/2) + Beta(dof / 2, 1 / 2).log_cdf(x)` below the center, one incomplete beta on both sides.

    `1e-14` relative rather than bit equality: `x = dof / (dof + t^2)` is formed in Python here and as `1 / (1 + r)`
    there, a few ulps apart. Not nearer the center than `t = -0.5`: there `x` rounds next to `1` here, which loses the
    complement `y` the t forms directly, `1.9e-12` at `t = -1e-3` and `dof = 40`.
    """
    ts = [-0.5, -2.0, -30.0, -1e4]
    via_t = pl.DataFrame({"t": ts}).select(r=StudentsT(dof=dof).log_cdf(pl.col("t")))["r"]
    xs = [dof / (dof + t * t) for t in ts]
    via_beta = pl.DataFrame({"x": xs}).select(r=math.log(0.5) + Beta(a=dof / 2, b=0.5).log_cdf(pl.col("x")))["r"]
    assert_series_equal(via_t, via_beta, rel_tol=1e-14, abs_tol=0.0, check_names=False)


@pytest.mark.parametrize("method", ["pdf", "log_pdf", "cdf", "sf", "ppf", "isf"])
def test_students_t_at_a_huge_dof_is_the_normal_in_the_bulk(method: Method) -> None:
    """At `dof = 1e15` the t is the normal to `O(1 / dof)` in the bulk, within the normal's own `erfc` error.

    Only the bulk: in the tails the t still decays as a power, which is the difference statrs' switch to the normal
    at `dof = 1e8` erases.
    """
    points = [0.05, 0.3, 0.5, 0.8, 0.95] if method in ("ppf", "isf") else [-6.0, -2.0, -1.25, 0.0, 3.0]
    frame = pl.DataFrame({"x": points})
    via_t = frame.select(r=getattr(StudentsT(dof=1e15, loc=_T_LOC, scale=_T_SCALE), method)(pl.col("x")))["r"]
    via_normal = frame.select(r=getattr(Normal(mu=_T_LOC, sigma=_T_SCALE), method)(pl.col("x")))["r"]
    assert_series_equal(via_t, via_normal, rel_tol=1e-9, abs_tol=0.0)


# --------------------------------------------------------------------------------------------------
# Laplace is symmetric about `loc`, and its tail is `exp(-z) / 2`, whose log needs no `exp` at all.
# --------------------------------------------------------------------------------------------------

_LAPLACE_LOC, _LAPLACE_SCALE = 1.5, 2.0
# `1.5 +- d` and `d / 2` are exact for each, so both sides read the same standardised point.
_LAPLACE_DISTANCES = [0.0, 0.25, 1.0, 3.5, 1e3, 2.0**40]


def test_laplace_tails_are_mirror_images_bit_for_bit() -> None:
    """`cdf(loc - d) == sf(loc + d)` and the same for the logs, to the last bit: one body serves both tails."""
    dist = Laplace(loc=_LAPLACE_LOC, scale=_LAPLACE_SCALE)
    frame = pl.DataFrame({"d": _LAPLACE_DISTANCES})
    got = frame.select(
        cdf=dist.cdf(_LAPLACE_LOC - pl.col("d")),
        sf=dist.sf(_LAPLACE_LOC + pl.col("d")),
        log_cdf=dist.log_cdf(_LAPLACE_LOC - pl.col("d")),
        log_sf=dist.log_sf(_LAPLACE_LOC + pl.col("d")),
    )
    assert_series_equal(got["cdf"], got["sf"], rel_tol=0.0, abs_tol=0.0, check_names=False)
    assert_series_equal(got["log_cdf"], got["log_sf"], rel_tol=0.0, abs_tol=0.0, check_names=False)


def test_laplace_log_sf_is_the_exponent_itself_bit_for_bit() -> None:
    """`log_sf = -z - ln 2` from the median outward, read off the exponent, so it stays finite past `z ~ 745` where
    the mass underflows."""
    dist = Laplace(loc=_LAPLACE_LOC, scale=_LAPLACE_SCALE)
    got = pl.DataFrame({"d": _LAPLACE_DISTANCES}).select(r=dist.log_sf(_LAPLACE_LOC + pl.col("d")))["r"]
    want = pl.Series([-(d / _LAPLACE_SCALE) - math.log(2.0) for d in _LAPLACE_DISTANCES])
    assert_series_equal(got, want, rel_tol=0.0, abs_tol=0.0, check_names=False)


def test_laplace_isf_is_the_reflected_ppf() -> None:
    """`isf(q) == 2 loc - ppf(q)`, bit for bit at `loc = 0`, where the reflection adds no rounding of its own."""
    dist = Laplace(scale=_LAPLACE_SCALE)
    got = pl.DataFrame({"q": [0.0, 1e-300, 1e-9, 0.2, 0.5, 0.7, 1 - 1e-9, 1.0]}).select(
        isf=dist.isf(pl.col("q")), ppf=dist.ppf(pl.col("q"))
    )
    assert_series_equal(got["isf"], -got["ppf"], rel_tol=0.0, abs_tol=0.0, check_names=False)


# --------------------------------------------------------------------------------------------------
# Gumbel(0, 1) is `-ln E` for `E ~ Exponential(1)`: its cdf is `exp(-exp(-x))`, and the survival side switches
# form twice in `w = exp(-x)`, at `w = ln 2` and at `w = 2^-52`.
# --------------------------------------------------------------------------------------------------

_GUMBEL_POINTS = [-700.0, -20.0, -3.0, -0.5, 0.0, 0.25, 1.0, 8.0, 30.0, 100.0, 700.0]
_GUMBEL_LN_2_SWITCH = -math.log(math.log(2.0))
_GUMBEL_EPSILON_SWITCH = 52.0 * math.log(2.0)
# Each switch, an ulp either side of it, and one part in `1e9` either side.
_GUMBEL_SWITCH_POINTS = [
    point
    for switch in (_GUMBEL_LN_2_SWITCH, _GUMBEL_EPSILON_SWITCH)
    for point in (
        switch * (1.0 - 1e-9),
        math.nextafter(switch, -math.inf),
        switch,
        math.nextafter(switch, math.inf),
        switch * (1.0 + 1e-9),
    )
]


def test_gumbel_cdf_is_the_unit_exponential_sf_at_exp_neg_x() -> None:
    """`Gumbel(0, 1).cdf(x) == Exponential(1).sf(exp(-x))` to an ulp."""
    got = pl.DataFrame({"x": _GUMBEL_POINTS}).select(
        gumbel=Gumbel().cdf(pl.col("x")), exponential=Exponential(rate=1.0).sf((-pl.col("x")).exp())
    )
    assert_series_equal(got["gumbel"], got["exponential"], rel_tol=1e-15, abs_tol=0.0, check_names=False)


def test_gumbel_log_cdf_is_minus_exp_neg_x_bit_for_bit() -> None:
    """`log_cdf = -exp(-x)` to the last bit, never the log of a cdf that has rounded to `1` or `0`."""
    got = pl.DataFrame({"x": [*_GUMBEL_POINTS, 800.0]}).select(
        r=Gumbel().log_cdf(pl.col("x")), want=-(-pl.col("x")).exp()
    )
    assert_series_equal(got["r"], got["want"], rel_tol=0.0, abs_tol=0.0, check_names=False)


@pytest.mark.parametrize("method", ["sf", "log_sf"])
def test_gumbel_survival_side_is_continuous_across_its_switches(method: Method) -> None:
    """`sf` and `log_sf` match Python's `-expm1(-w)` and its log (`log1p(-exp(-w))` above `w = ln 2`) to an ulp on
    both sides of each switch, so no branch leaves a step."""
    points = sorted([*_GUMBEL_POINTS, *_GUMBEL_SWITCH_POINTS])
    got = pl.DataFrame({"x": points}).select(r=getattr(Gumbel(), method)(pl.col("x")))["r"]
    if method == "sf":
        want = pl.Series([-math.expm1(-math.exp(-x)) for x in points])
    else:
        want = pl.Series(
            [
                math.log1p(-math.exp(-w)) if w >= math.log(2.0) else math.log(-math.expm1(-w))
                for w in (math.exp(-x) for x in points)
            ]
        )
    assert_series_equal(got, want, rel_tol=1e-15, abs_tol=0.0, check_names=False)


def test_gumbel_log_sf_reads_the_exponent_past_the_underflow() -> None:
    """`log_sf` and `log_pdf` are `-x` exactly where `exp(-x)` is subnormal (`720`, `740`) or `0` (`800`, `1e300`)."""
    points = [720.0, 740.0, 800.0, 1e300]
    got = pl.DataFrame({"x": points}).select(log_sf=Gumbel().log_sf(pl.col("x")), log_pdf=Gumbel().log_pdf(pl.col("x")))
    assert got["log_sf"].to_list() == [-x for x in points]
    assert got["log_pdf"].to_list() == [-x for x in points]


# --------------------------------------------------------------------------------------------------
# Triangular: a mode on an end is a Beta with one unit shape, and a centred mode makes the two pieces
# mirror images.
# --------------------------------------------------------------------------------------------------

# No `0.5`: there the log density of `Beta(1, 2)` is `3.3e-16` where the truth is `ln 1 = 0`.
_TRIANGULAR_XS = [-0.5, 0.0, 1e-300, 1e-10, 0.1, 0.25, 0.75, 0.9, 1.0 - 1e-10, 1.0, 1.5]
_TRIANGULAR_QS = [0.0, 1e-300, 1e-10, 0.1, 0.5, 0.9, 1.0 - 1e-10, 1.0]


@pytest.mark.parametrize(
    ("triangular", "beta"),
    [
        (Triangular(min=0.0, mode=0.0, max=1.0), Beta(a=1.0, b=2.0)),
        (Triangular(min=0.0, mode=1.0, max=1.0), Beta(a=2.0, b=1.0)),
    ],
    ids=["mode=min", "mode=max"],
)
@pytest.mark.parametrize("method", ["pdf", "log_pdf", "cdf", "log_cdf", "sf", "log_sf", "ppf", "isf"])
def test_triangular_with_its_mode_on_an_end_is_a_unit_shape_beta(
    triangular: Triangular, beta: Beta, method: Method
) -> None:
    """`Triangular(0, 0, 1)` is `Beta(1, 2)` and `Triangular(0, 1, 1)` is `Beta(2, 1)` on every value-keyed method,
    the density at the end the mode is on (`2`) included."""
    column = point_column(method)
    points = _TRIANGULAR_QS if column == "q" else _TRIANGULAR_XS
    got = pl.DataFrame({column: points}).select(
        triangular=getattr(triangular, method)(pl.col(column)), beta=getattr(beta, method)(pl.col(column))
    )
    assert_series_equal(got["triangular"], got["beta"], rel_tol=1e-12, abs_tol=0.0, check_names=False)


_TRIANGULAR_OFFSETS = [0.0, 2.0**-60, 0.25, 0.5, 1.5, 2.0 - 2.0**-50, 2.0, 3.0]
"""Distances from the mode of `Triangular(-1, 1, 3)`, dyadic so `1 - d` and `1 + d` are exact and both pieces read
one distance from their end."""


@pytest.mark.parametrize(("lower", "upper"), [("cdf", "sf"), ("log_cdf", "log_sf")])
def test_triangular_with_a_centred_mode_mirrors_its_tails_bit_for_bit(lower: Method, upper: Method) -> None:
    """`cdf(mode - d) == sf(mode + d)` to the last bit on `Triangular(-1, 1, 3)`, from the mode out past both ends."""
    dist = Triangular(min=-1.0, mode=1.0, max=3.0)
    got = pl.DataFrame({"d": _TRIANGULAR_OFFSETS}).select(
        lower=getattr(dist, lower)(1.0 - pl.col("d")), upper=getattr(dist, upper)(1.0 + pl.col("d"))
    )
    assert_series_equal(got["lower"], got["upper"], rel_tol=0.0, abs_tol=0.0, check_names=False)


def test_triangular_with_a_centred_mode_mirrors_its_quantiles() -> None:
    """`ppf(q) - mode == mode - isf(q)` on `Triangular(-1, 1, 3)` to an ulp: `isf` solves on `q` itself, read off
    `max`, so `q = 1e-300` lands `7.1e-151` inside each end rather than on it."""
    dist = Triangular(min=-1.0, mode=1.0, max=3.0)
    got = pl.DataFrame({"q": _TRIANGULAR_QS}).select(ppf=dist.ppf(pl.col("q")), isf=dist.isf(pl.col("q")))
    assert_series_equal(got["ppf"] - 1.0, 1.0 - got["isf"], rel_tol=1e-15, abs_tol=0.0, check_names=False)
