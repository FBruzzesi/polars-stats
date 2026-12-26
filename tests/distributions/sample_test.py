"""`sample`: one draw per row, and what the draw is contracted to be.

`tests/property/sample_test.py` owns reproducibility, the constant-vs-per-row bit equality and the
null-row layering under `hypothesis`. This file owns the claims a fixed frame states better: the
output's shape and dtype, that different seeds and no seed differ, that rows do not alias, that draws
land inside the support, and that the empirical mean tracks the distribution's own.

Invalid and null parameters are `validation_test.py`'s; broadcasting and partition contexts are
`broadcast_test.py`'s.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np
import polars as pl
import pytest
from polars.testing import assert_series_equal, assert_series_not_equal
from scipy.stats import beta as scipy_beta

from polars_stats import (
    Bernoulli,
    Chi,
    DiscreteUniform,
    Geometric,
    Gumbel,
    InverseGamma,
    Laplace,
    NegativeBinomial,
    Poisson,
    StudentsT,
    Triangular,
    Uniform,
)
from tests._registry import DRIVER_REGIMES, SPECS_BY_NAME, min_max, moment_is_undefined

if TYPE_CHECKING:
    from polars_stats._typing import SamplerFunction
    from tests._registry import DistSpec, Regime

_SEED = 42
_CLT_ROWS = 20_000
_CLT_SIGMAS = 6.0
"""How many standard errors of slack the mean check allows.

Six standard errors is far outside what any parameter mistake lands in, and the seed is fixed, so the
check is deterministic rather than flaky-at-a-known-rate.
"""

_PER_GROUP, _GROUPS = 200, 20

_GROUP_SCALE = 0.5 + pl.col("g").cast(pl.Float64) / (2.0 * (_GROUPS - 1))
"""Per-group multiplier in `[0.5, 1.0]`, applied to every parameter at once.

One rule for all nine rows rather than a per-distribution perturbation: halving every parameter
together stays inside each domain (a scaled `p` stays in `[0, 1]`, a scaled scale stays positive,
and scaled bounds keep their ordering), so no row needs a special case.
"""


def _frame(rows: int) -> pl.DataFrame:
    return pl.DataFrame({"i": range(rows)})


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize("rows", [0, 1, 1_000])
def test_a_draw_is_full_length_and_the_recorded_dtype(spec: DistSpec, regime: Regime, rows: int) -> None:
    """Including the empty frame, where a length-1 broadcast would give one row instead of none."""
    out = _frame(rows).lazy().with_columns(z=spec.build(regime).sample(seed=_SEED))
    assert out.collect_schema()["z"] == spec.sample_dtype
    assert out.collect().height == rows


@pytest.mark.parametrize("size", [0, 1])
def test_sample_series_is_size_long_named_sample_and_the_recorded_dtype(spec: DistSpec, size: int) -> None:
    """`size = 0` returns an empty Series, as an empty frame draws nothing."""
    out = spec.build("scalar").sample_series(size, seed=_SEED)
    assert out.name == "sample"
    assert out.dtype == spec.sample_dtype
    assert out.len() == size


def test_sample_series_draws_each_position_rather_than_repeating_one_draw(spec: DistSpec) -> None:
    """A single draw repeated `size` times fails here.

    Every continuous draw is distinct, as in `test_rows_do_not_alias`; a discrete support repeats by
    construction, so there it takes two distinct values.
    """
    size = 1_000
    drawn = spec.build("scalar").sample_series(size, seed=_SEED)
    if spec.continuous:
        assert drawn.n_unique() == size
    else:
        assert drawn.n_unique() > 1


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_different_seeds_differ(spec: DistSpec, regime: Regime) -> None:
    frame = _frame(512)
    first = frame.select(z=spec.build(regime).sample(seed=123))["z"]
    second = frame.select(z=spec.build(regime).sample(seed=_SEED))["z"]
    assert_series_not_equal(first, second)


def test_an_unseeded_draw_varies(spec: DistSpec) -> None:
    """`seed=None` takes OS entropy, so two calls in one process must not agree."""
    frame = _frame(512)
    first = frame.select(z=spec.build("scalar").sample(seed=None))["z"]
    second = frame.select(z=spec.build("scalar").sample(seed=None))["z"]
    assert_series_not_equal(first, second)


def test_rows_do_not_alias(spec: DistSpec) -> None:
    """Each row derives its stream from `(seed, row index)`, so no two rows share a draw.

    Full uniqueness among `Float64` draws is the observable form of that guarantee, so this runs on
    the continuous rows only: a discrete support repeats by construction.
    """
    if not spec.continuous:
        pytest.skip(f"{spec.name} is discrete: its support repeats by construction")

    rows = 50_000
    drawn = _frame(rows).select(z=spec.build("scalar").sample(seed=_SEED))["z"]
    assert drawn.n_unique() == rows


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_draws_lie_inside_the_support(spec: DistSpec, regime: Regime) -> None:
    """Every draw is within `spec.bounds`, which is what a swapped or misread bound breaks."""
    lo, hi = spec.bounds
    low, high = min_max(_frame(4_000).select(z=spec.build(regime).sample(seed=_SEED))["z"])
    assert low >= lo, f"{spec.name} drew {low} below {lo}"
    assert high <= hi, f"{spec.name} drew {high} above {hi}"


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_the_sample_mean_tracks_the_distribution_mean(spec: DistSpec, regime: Regime) -> None:
    """The empirical mean sits within `_CLT_SIGMAS` standard errors of `mean()`.

    The one thing no parity comparison can see: `build_dist` handing statrs its parameters in the
    wrong order still matches scipy on every closed form, because the closed forms never go through
    it. The distribution's own `mean` and `std` are the oracle here, and they are independently
    checked against scipy by `tests/scipy_parity`.

    Nine of these replace nineteen per-distribution moment checks at 200,000 rows, which is a
    duplication cut rather than a speed one: those cost 0.07s of a 12s suite.

    A distribution with no mean has nothing to track;
    `test_a_cauchy_draw_tracks_loc_and_scale_through_its_quartiles` is its parameter-order check instead.
    """
    if moment_is_undefined(spec.name, "mean"):
        pytest.skip(f"{spec.name} has no mean for the draws to track")
    dist = spec.build(regime)
    frame = _frame(_CLT_ROWS)
    moments = frame.select(mean=dist.mean(), std=dist.std())
    expected, spread = moments["mean"][0], moments["std"][0]

    observed = frame.select(z=dist.sample(seed=_SEED))["z"].cast(pl.Float64).mean()
    assert isinstance(observed, float)

    tolerance = _CLT_SIGMAS * spread / math.sqrt(_CLT_ROWS)
    assert abs(observed - expected) <= tolerance, (
        f"{spec.name}: sample mean {observed} is more than {_CLT_SIGMAS} standard errors ({tolerance}) from {expected}"
    )


def test_group_by_draws_per_group(spec: DistSpec) -> None:
    """Every group sees the same row indices `0..n-1`, so constant parameters give identical groups.

    That is the observable form of the per-row seeding contract under an aggregation: a sampler
    seeded from a global position instead of a partition-local one would make the groups differ.
    """
    frame = pl.DataFrame({"g": np.repeat(np.arange(_GROUPS), _PER_GROUP)})
    agg = (
        frame.group_by("g", maintain_order=True)
        .agg(total=spec.build("scalar").sample(seed=_SEED).cast(pl.Float64).sum(), size=pl.len())
        .sort("g")
    )
    assert agg["size"].eq(_PER_GROUP).all()
    assert agg["total"].n_unique() == 1


def test_group_by_with_a_varying_parameter_draws_per_group(spec: DistSpec) -> None:
    """With a parameter that differs by group, the group totals must differ.

    Every group draws the same uniforms (same seed, same row indices `0..n-1`), so the totals can
    only differ through the parameter. A sampler that ignored its parameter column, or read it at a
    partition-local index that collapses to one value, totals identically and fails here. The
    constant-parameter half above cannot see that, since there the two reads are the same value.
    This is the claim the deleted `binomial/sample_test.py` carried.
    """
    frame = pl.DataFrame({"g": np.repeat(np.arange(_GROUPS), _PER_GROUP)}).with_columns(
        **{p.column: (pl.lit(v) * _GROUP_SCALE).cast(p.dtype) for p, v in spec.pairs()}
    )
    agg = (
        frame.group_by("g", maintain_order=True)
        .agg(total=spec.build("name").sample(seed=_SEED).cast(pl.Float64).sum())
        .sort("g")
    )
    assert agg["total"].n_unique() > 1, f"{spec.name}: every group totalled the same with per-group parameters"


def test_over_partitions_keeps_the_full_length(spec: DistSpec) -> None:
    """`over` scatters each partition's draws back to row order, keeping the frame's length.

    The *second* partition is the discriminating one. Every group is seeded from local row indices
    `0..n-1`, so group 1 must repeat group 0's draws exactly; a sampler seeded from the global
    position would give it a different stream. Group 0 cannot show that, since its local and global
    indices are the same either way, and comparing the expression against a second evaluation of
    itself would only pin determinism.
    """
    frame = pl.DataFrame({"g": np.repeat(np.arange(_GROUPS), _PER_GROUP)})
    dist = spec.build("scalar")

    scattered = frame.select(z=dist.sample(seed=_SEED).over("g"))["z"]
    assert scattered.len() == _GROUPS * _PER_GROUP

    unpartitioned = frame.head(_PER_GROUP).select(z=dist.sample(seed=_SEED))["z"]
    second_group = scattered.slice(_PER_GROUP, _PER_GROUP)
    assert_series_equal(second_group, unpartitioned)


# --------------------------------------------------------------------------------------------------
# Bespoke sampler facts: a boundary the general contract cannot state, and the saturation regimes.
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_a_cauchy_draw_tracks_loc_and_scale_through_its_quartiles(regime: Regime) -> None:
    """The quartiles sit at `loc -+ scale` and the median at `loc`, the parameter-order check the mean cannot make.

    The heavy tail disqualifies the mean: among these draws the farthest lies hundreds of scales out
    (asserted, as the witness that the tail is the Cauchy one), so the sample mean does not converge at
    any `n`. A sample quantile converges at the usual `1 / sqrt(n)`, with standard error
    `sqrt(q (1 - q)) / (pdf(x_q) sqrt(n))`: `pi scale / (2 sqrt n)` at the median and
    `sqrt(3) pi scale / (2 sqrt n)` at either quartile.
    """
    spec = SPECS_BY_NAME["cauchy"]
    loc, scale = spec.example
    drawn = _frame(_CLT_ROWS).select(z=spec.build(regime).sample(seed=_SEED))["z"]

    se_median = math.pi * scale / (2.0 * math.sqrt(_CLT_ROWS))
    se_quartile = math.sqrt(3.0) * se_median
    for q, want, se in ((0.25, loc - scale, se_quartile), (0.5, loc, se_median), (0.75, loc + scale, se_quartile)):
        got = drawn.quantile(q)
        assert isinstance(got, float)
        assert abs(got - want) <= _CLT_SIGMAS * se, f"quantile {q}: {got} is more than {_CLT_SIGMAS} SE from {want}"

    low, high = min_max(drawn)
    assert high - loc > 100.0 * scale
    assert loc - low > 100.0 * scale


def test_a_uniform_draw_stays_strictly_below_max_under_rounding() -> None:
    """Pins the half-open `[min, max)` clamp in `draw_half_open`, on both parameter routings.

    At this magnitude consecutive floats are `2.0` apart, so `min + (max - min) * u` rounds to
    exactly `max` for roughly half of all `u`; without the clamp this fails immediately.
    """
    mn, mx = 1e16, 1e16 + 2.0
    frame = _frame(2_000)
    fast = frame.select(u=Uniform(min=mn, max=mx).sample(seed=_SEED))
    per_row = frame.select(u=Uniform(min=pl.repeat(mn, pl.len()), max=pl.repeat(mx, pl.len())).sample(seed=_SEED))
    for got in (fast, per_row):
        assert got["u"].is_between(mn, mx, closed="left").all()


def test_a_one_point_discrete_uniform_always_draws_its_point() -> None:
    """`min == max` is a valid one-point mass, and the draw has nowhere else to go."""
    drawn = _frame(256).select(z=DiscreteUniform(min=4, max=4).sample(seed=_SEED))["z"]
    assert drawn.unique().to_list() == [4]


@pytest.mark.parametrize("p", [1e-3, 1e-6, 1e-9])
def test_a_geometric_draw_tracks_the_inverse_p_into_the_small_p_regime(p: float) -> None:
    """The regime where the trial count outgrows what a naive `floor(log(u) / log1p(-p))` resolves."""
    drawn = _frame(_CLT_ROWS).select(z=Geometric(p=p).sample(seed=_SEED))["z"]
    low, _high = min_max(drawn)
    assert low >= 1.0
    observed = drawn.cast(pl.Float64).mean()
    assert isinstance(observed, float)
    assert observed == pytest.approx(1.0 / p, rel=0.05)


def test_a_geometric_draw_saturates_where_the_trial_count_outgrows_uint64() -> None:
    """Below `p ~ 1 / u64::MAX` the true trial count is not representable, so the draw clamps.

    Clamping is the documented behaviour. What is pinned is that the clamp is *reached* rather than
    wrapping to a small count, and that it does not fire above the onset.
    """
    saturated = _frame(4_000).select(z=Geometric(p=1e-30).sample(seed=_SEED))["z"]
    assert saturated.unique().to_list() == [2**64 - 1]

    _low, high = min_max(_frame(4_000).select(z=Geometric(p=1e-3).sample(seed=_SEED))["z"])
    assert high < float(2**64 - 1)


@pytest.mark.parametrize("rate", [4.5, 1e6, 1e12, 1e16], ids=lambda rate: f"rate={rate:g}")
def test_a_poisson_draw_keeps_its_shape_at_a_large_rate(rate: float) -> None:
    """The draw keeps a Poisson's mean, variance and excess kurtosis `1 / rate` up to `rate = 1e16`.

    A rejection test on `k ln(rate) - ln(k!)` cancels at a large `rate` and accepts a logistic proposal with the same
    mean and variance, so only the fourth moment tells them apart. It is standardised by the known `rate`, so its
    allowance is the normal-theory standard error of `mean(z ** 4)`, `sqrt(96 / n)`.
    """
    drawn = _frame(_CLT_ROWS).select(z=Poisson(rate).sample(seed=_SEED))["z"].cast(pl.Float64)
    mean, variance = drawn.mean(), drawn.var()
    assert isinstance(mean, float)
    assert isinstance(variance, float)
    assert abs(mean - rate) <= _CLT_SIGMAS * math.sqrt(rate / _CLT_ROWS)
    assert variance == pytest.approx(rate, rel=_CLT_SIGMAS * math.sqrt(2.0 / _CLT_ROWS))
    fourth_moment = (((drawn - rate) / math.sqrt(rate)) ** 4).mean()
    assert isinstance(fourth_moment, float)
    assert abs(fourth_moment - 3.0 - 1.0 / rate) <= _CLT_SIGMAS * math.sqrt(96.0 / _CLT_ROWS)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_a_poisson_sample_refuses_a_rate_past_the_uint64_count(regime: Regime) -> None:
    """Past `rate = 1.844e19` a draw no longer fits a `UInt64`, so both samplers refuse it and nothing else does.

    `cdf` at the mean is only pinned near `1/2`: at `1e20` the shape `k + 1` rounds to `k`, so it answers for the point
    below, `1.3e-11` away.
    """
    dist = SPECS_BY_NAME["poisson"].build(regime, params=(1e20,))
    frame = _frame(4)
    with pytest.raises(pl.exceptions.ComputeError, match=r"rate must be at most 1\.844e19"):
        frame.select(dist.sample(seed=_SEED))
    with pytest.raises(pl.exceptions.ComputeError, match=r"rate must be at most 1\.844e19"):
        frame.select(dist.samples(size=2, seed=_SEED))
    cdf = frame.select(cdf=dist.cdf(1e20))["cdf"][0]
    assert cdf == pytest.approx(0.5, abs=1e-9)


# `(r, p)`: a skewed small `r`, a Polya `r`, and `r = 1e20` at a mean of `1e16`, where the Gamma stage is all but
# constant and the draw is a Poisson count at a rate near `1e16`.
_NEGATIVE_BINOMIAL_DRAWS = [(2.5, 0.3), (0.5, 0.01), (1e20, 1.0 - 1e-4)]


@pytest.mark.parametrize(("r", "p"), _NEGATIVE_BINOMIAL_DRAWS, ids=str)
def test_a_negative_binomial_draw_keeps_its_mean_and_variance(r: float, p: float) -> None:
    """The Gamma-Poisson mixture keeps `r (1 - p) / p` and `r (1 - p) / p**2`.

    The variance's allowance is the standard error of a sample variance, `sqrt((2 + excess kurtosis) / n)` relative,
    with the excess kurtosis `6 / r + p**2 / (r (1 - p))`.
    """
    q = 1.0 - p
    mean, variance = r * q / p, r * q / p**2
    excess = 6.0 / r + p**2 / (r * q)
    drawn = _frame(_CLT_ROWS).select(z=NegativeBinomial(r=r, p=p).sample(seed=_SEED))["z"].cast(pl.Float64)
    observed_mean, observed_variance = drawn.mean(), drawn.var()
    assert isinstance(observed_mean, float)
    assert isinstance(observed_variance, float)
    assert abs(observed_mean - mean) <= _CLT_SIGMAS * math.sqrt(variance / _CLT_ROWS)
    assert observed_variance == pytest.approx(variance, rel=_CLT_SIGMAS * math.sqrt((2.0 + excess) / _CLT_ROWS))


def test_a_negative_binomial_draw_keeps_its_shape_at_a_large_poisson_rate() -> None:
    """At `r = 1e20` and a mean of `1e16` the draw is a Poisson count at a rate near `1e16`, with excess kurtosis
    `~1e-16`, so the standardised fourth moment is `3`.

    statrs' own Poisson stage accepts a logistic proposal outright at such a rate, which keeps the mean and variance and
    moves only this moment. Allowance as `test_a_poisson_draw_keeps_its_shape_at_a_large_rate`.
    """
    r, p = 1e20, 1.0 - 1e-4
    mean, sd = r * (1.0 - p) / p, math.sqrt(r * (1.0 - p)) / p
    drawn = _frame(_CLT_ROWS).select(z=NegativeBinomial(r=r, p=p).sample(seed=_SEED))["z"].cast(pl.Float64)
    fourth_moment = (((drawn - mean) / sd) ** 4).mean()
    assert isinstance(fourth_moment, float)
    assert abs(fourth_moment - 3.0) <= _CLT_SIGMAS * math.sqrt(96.0 / _CLT_ROWS)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_a_negative_binomial_sample_refuses_a_mean_past_the_uint64_count(regime: Regime) -> None:
    """A mean `r (1 - p) / p` past `1.844e19` has no `UInt64` count: both samplers refuse it, and nothing else does."""
    dist = SPECS_BY_NAME["negativebinomial"].build(regime, params=(1e3, 1e-17))
    frame = _frame(4)
    for expr in (dist.sample(seed=_SEED), dist.samples(size=2, seed=_SEED)):
        with pytest.raises(pl.exceptions.ComputeError, match=r"mean r \(1 - p\) / p must be at most 1\.844e19"):
            frame.select(expr)
    assert frame.select(m=dist.cdf(0.0))["m"][0] == 0.0


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_a_negative_binomial_draw_past_the_uint64_count_raises_rather_than_saturating(regime: Regime) -> None:
    """At a small `r` the Gamma rate is heavy-tailed enough to pass `1.844e19` below a mean that is accepted.

    `r = 1e-3` at a mean of `1e17` puts `P(rate > 1.844e19)` at `r E1(0.18) ~ 1.3e-3`, about 26 of the draws here.
    """
    dist = SPECS_BY_NAME["negativebinomial"].build(regime, params=(1e-3, 1e-3 / (1e17 + 1e-3)))
    for expr in (dist.sample(seed=_SEED), dist.samples(size=2, seed=_SEED)):
        with pytest.raises(pl.exceptions.ComputeError, match=r"Gamma rate exceeded 1\.844e19"):
            _frame(_CLT_ROWS).select(expr)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_a_negative_binomial_draw_at_a_zero_gamma_rate_is_a_zero_count(regime: Regime) -> None:
    """At `r = 1e-3` about half the Gamma draws are exactly `0`, a rate `rand_distr::Poisson` refuses: each is a
    count of `0`, not an overflow, and the counts keep the mean `r (1 - p) / p`.
    """
    r, p = 1e-3, 0.5
    mean, variance = r * (1 - p) / p, r * (1 - p) / p**2
    dist = SPECS_BY_NAME["negativebinomial"].build(regime, params=(r, p))
    drawn = _frame(_CLT_ROWS).select(z=dist.sample(seed=_SEED))["z"]
    assert drawn.dtype == pl.UInt64
    observed = drawn.cast(pl.Float64).mean()
    assert isinstance(observed, float)
    assert abs(observed - mean) <= _CLT_SIGMAS * math.sqrt(variance / _CLT_ROWS)


def test_a_bernoulli_draw_at_an_extreme_p_is_deterministic() -> None:
    """`p = 0` never succeeds and `p = 1` always does, on the column routing as on the scalar one."""
    extreme = pl.DataFrame({"p": [0.0, 1.0, 0.0, 1.0]})
    got = extreme.select(z=Bernoulli(p=pl.col("p")).sample(seed=_SEED))["z"]
    assert got.to_list() == [False, True, False, True]


def test_a_multi_column_parameter_draws_one_column_each() -> None:
    """`pl.col("p1", "p2")` is one expression naming two columns; the sampler answers both.

    The output-name contract in `naming_test.py` is what makes this work, and this is where the
    result of it is observable.
    """
    frame = pl.DataFrame({"p1": [0.3, 0.6], "p2": [0.4, 0.9]})
    got = frame.with_columns(Bernoulli(p=pl.col("p1", "p2")).sample(seed=_SEED).name.suffix("_b"))
    assert got.schema == pl.Schema(frame.schema | {"p1_b": pl.Boolean(), "p2_b": pl.Boolean()})


def test_a_missing_column_name_is_reported_at_evaluation(spec: DistSpec) -> None:
    """Column resolution happens when the expression runs, not in `__init__`."""
    first = spec.parameters[0]
    kwargs: dict[str, object] = {p.name: p.cast(v) for p, v in spec.pairs()}
    kwargs[first.name] = "does_not_exist"
    dist = spec.cls(**kwargs)  # must not raise

    with pytest.raises(pl.exceptions.ColumnNotFoundError):
        _frame(4).select(z=dist.sample(seed=_SEED))


_STUDENTS_T_ROWS = 200_000


def test_a_students_t_draw_keeps_its_mean_variance_and_kurtosis() -> None:
    """At `dof = 10` the draw keeps the mean `loc`, the variance `scale**2 dof / (dof - 2)` and the excess kurtosis
    `6 / (dof - 4) = 1`.

    A normal draw of the same variance passes the first two, so the fourth moment is what pins the gamma stage. Its
    allowance is the standard error of `mean(z ** 4)`, `sqrt((E z**8 - 16) / n)` with `E z**8 = 1120` at `dof = 10`,
    which needs the `200_000` rows to fall below the excess it checks.
    """
    dof, loc, scale = 10.0, -1.25, 2.5
    sd = scale * math.sqrt(dof / (dof - 2.0))
    drawn = _frame(_STUDENTS_T_ROWS).select(z=StudentsT(dof=dof, loc=loc, scale=scale).sample(seed=_SEED))["z"]
    mean, variance = drawn.mean(), drawn.var()
    assert isinstance(mean, float)
    assert isinstance(variance, float)
    assert abs(mean - loc) <= _CLT_SIGMAS * sd / math.sqrt(_STUDENTS_T_ROWS)
    assert variance == pytest.approx(sd**2, rel=_CLT_SIGMAS * math.sqrt(3.0 / _STUDENTS_T_ROWS))
    fourth_moment = (((drawn - loc) / sd) ** 4).mean()
    assert isinstance(fourth_moment, float)
    assert abs(fourth_moment - 4.0) <= _CLT_SIGMAS * math.sqrt((1120.0 - 16.0) / _STUDENTS_T_ROWS)


_LAPLACE_ROWS = 200_000


def test_a_laplace_draw_keeps_its_mean_variance_and_kurtosis() -> None:
    """The draw keeps the mean `loc`, the variance `2 scale**2` and the excess kurtosis `3`.

    A normal draw of the same variance passes the first two and has excess kurtosis `0`, so the fourth moment is what
    pins the double-exponential tail. On the standardised draw `E z**4 = 6` and `E z**8 = 8! / 2**4 = 2520`, so the
    allowance is `sqrt((2520 - 36) / n)`, and the variance's is `sqrt((6 - 1) / n)` relative.
    """
    loc, scale = -1.25, 2.5
    sd = scale * math.sqrt(2.0)
    drawn = _frame(_LAPLACE_ROWS).select(z=Laplace(loc=loc, scale=scale).sample(seed=_SEED))["z"]
    mean, variance = drawn.mean(), drawn.var()
    assert isinstance(mean, float)
    assert isinstance(variance, float)
    assert abs(mean - loc) <= _CLT_SIGMAS * sd / math.sqrt(_LAPLACE_ROWS)
    assert variance == pytest.approx(sd**2, rel=_CLT_SIGMAS * math.sqrt(5.0 / _LAPLACE_ROWS))
    fourth_moment = (((drawn - loc) / sd) ** 4).mean()
    assert isinstance(fourth_moment, float)
    assert abs(fourth_moment - 6.0) <= _CLT_SIGMAS * math.sqrt((2520.0 - 36.0) / _LAPLACE_ROWS)


_GUMBEL_ROWS = 200_000
_GUMBEL_SKEWNESS = 1.1395470994046486
"""`12 sqrt(6) zeta(3) / pi**3`, the skewness at every parameterisation."""
_GUMBEL_SIXTH_MOMENT = 91.4142473461869
"""`E z**6` of the standardised variable, from the cumulants `kappa_n = (n - 1)! zeta(n)`."""


def test_a_gumbel_draw_keeps_its_mean_variance_and_skewness() -> None:
    """The draw keeps the mean `loc + euler_gamma scale`, the variance `pi**2 / 6 scale**2` and the skewness `1.1395`.

    A symmetric draw of the same mean and variance passes the first two and has skewness `0`, so the third moment is
    what pins the long right tail. On the standardised draw the allowance is `sqrt((E z**6 - E z**3 ** 2) / n)`, and
    the variance's is `sqrt((E z**4 - 1) / n) = sqrt(4.4 / n)` relative.
    """
    loc, scale = -1.25, 2.5
    mu = loc + np.euler_gamma * scale
    sd = scale * math.pi / math.sqrt(6.0)
    drawn = _frame(_GUMBEL_ROWS).select(z=Gumbel(loc=loc, scale=scale).sample(seed=_SEED))["z"]
    mean, variance = drawn.mean(), drawn.var()
    assert isinstance(mean, float)
    assert isinstance(variance, float)
    assert abs(mean - mu) <= _CLT_SIGMAS * sd / math.sqrt(_GUMBEL_ROWS)
    assert variance == pytest.approx(sd**2, rel=_CLT_SIGMAS * math.sqrt(4.4 / _GUMBEL_ROWS))
    third_moment = (((drawn - mu) / sd) ** 3).mean()
    assert isinstance(third_moment, float)
    allowance = _CLT_SIGMAS * math.sqrt((_GUMBEL_SIXTH_MOMENT - _GUMBEL_SKEWNESS**2) / _GUMBEL_ROWS)
    assert abs(third_moment - _GUMBEL_SKEWNESS) <= allowance


_TRIANGULAR_ROWS = 200_000
_TRIANGULAR_SKEWNESS = 2.0 * math.sqrt(2.0) / 5.0
"""The skewness of a triangular distribution with its mode on `min`."""
_TRIANGULAR_SIXTH_MOMENT = 62.0 / 7.0
"""`E z**6` of the standardised `Triangular(0, 0, 1)`."""


def test_a_triangular_draw_keeps_its_mean_variance_and_skewness() -> None:
    """With the mode on `min`, the draw keeps the mean `min + width / 3`, the variance `width**2 / 18` and the skewness
    `2 sqrt(2) / 5`.

    A draw mirrored about the mean keeps the first two and has skewness `-0.566`, so the third moment is what pins
    which end the mass leans on. On the standardised draw the allowance is `sqrt((E z**6 - E z**3 ** 2) / n)`, and the
    variance's is `sqrt((E z**4 - 1) / n) = sqrt(1.4 / n)` relative.
    """
    lo, width = -1.25, 2.5
    mu = lo + width / 3.0
    sd = width / math.sqrt(18.0)
    drawn = _frame(_TRIANGULAR_ROWS).select(z=Triangular(min=lo, mode=lo, max=lo + width).sample(seed=_SEED))["z"]
    mean, variance = drawn.mean(), drawn.var()
    assert isinstance(mean, float)
    assert isinstance(variance, float)
    assert abs(mean - mu) <= _CLT_SIGMAS * sd / math.sqrt(_TRIANGULAR_ROWS)
    assert variance == pytest.approx(sd**2, rel=_CLT_SIGMAS * math.sqrt(1.4 / _TRIANGULAR_ROWS))
    third_moment = (((drawn - mu) / sd) ** 3).mean()
    assert isinstance(third_moment, float)
    allowance = _CLT_SIGMAS * math.sqrt((_TRIANGULAR_SIXTH_MOMENT - _TRIANGULAR_SKEWNESS**2) / _TRIANGULAR_ROWS)
    assert abs(third_moment - _TRIANGULAR_SKEWNESS) <= allowance


_INVERSE_GAMMA_ROWS = 200_000


@pytest.mark.parametrize("shape", [2.0, 0.5], ids=lambda shape: f"shape={shape}")
def test_an_inverse_gamma_draw_is_the_reciprocal_of_a_gamma_draw(shape: float) -> None:
    """The reciprocal of the draw keeps `Gamma(shape, rate = scale)`'s mean `shape / scale`, variance
    `shape / scale**2` and skewness `2 / sqrt(shape)`, where the draw's own variance diverges. `shape = 0.5` is the
    boosted draw at `shape + 1`.

    A symmetric draw of the same mean and variance has skewness `0`, so the third moment is what pins the gamma stage.
    On the standardised gamma `E z**4 = 3 + 6 / shape` and `E z**6 = 120 / shape**2 + 130 / shape + 15`, from the
    cumulants `kappa_n = (n - 1)! / shape ** (n / 2 - 1)`.
    """
    scale = 0.5
    mu, sd, skewness = shape / scale, math.sqrt(shape) / scale, 2.0 / math.sqrt(shape)
    fourth, sixth = 3.0 + 6.0 / shape, 120.0 / shape**2 + 130.0 / shape + 15.0
    drawn = 1.0 / _frame(_INVERSE_GAMMA_ROWS).select(z=InverseGamma(shape=shape, scale=scale).sample(seed=_SEED))["z"]
    mean, variance = drawn.mean(), drawn.var()
    assert isinstance(mean, float)
    assert isinstance(variance, float)
    assert abs(mean - mu) <= _CLT_SIGMAS * sd / math.sqrt(_INVERSE_GAMMA_ROWS)
    assert variance == pytest.approx(sd**2, rel=_CLT_SIGMAS * math.sqrt((fourth - 1.0) / _INVERSE_GAMMA_ROWS))
    third_moment = (((drawn - mu) / sd) ** 3).mean()
    assert isinstance(third_moment, float)
    assert abs(third_moment - skewness) <= _CLT_SIGMAS * math.sqrt((sixth - skewness**2) / _INVERSE_GAMMA_ROWS)


@pytest.mark.parametrize(
    ("scale", "share"),
    [(1.0, 0.4920345608656249), (1e-300, 0.24660144040925228), (5e-324, 0.23371651060501004)],
)
def test_an_inverse_gamma_draw_is_infinite_where_it_leaves_float64(scale: float, share: float) -> None:
    """At `shape = 1e-3` the share of `+inf` draws is `sf(f64::MAX)`, the mass past `float64`, with none NaN.

    Under `scale = 1e-300` that is `0.247`, where a gamma draw that has underflowed to `0` would make it `0.492`.
    Under a subnormal `scale`, `scale / Y'` alone rounds to `0` before the `U^(-1 / shape)` factor lifts it.
    """
    dist = InverseGamma(shape=1e-3, scale=scale)
    drawn = _frame(_INVERSE_GAMMA_ROWS).select(z=dist.sample(seed=_SEED))["z"]
    infinite = drawn.is_infinite().mean()
    assert isinstance(infinite, float)
    assert drawn.is_nan().sum() == 0
    assert abs(infinite - share) <= _CLT_SIGMAS * math.sqrt(share * (1 - share) / _INVERSE_GAMMA_ROWS)


_CHI_ROWS = 200_000


def _chi_raw_moment(dof: float, order: int) -> float:
    """`E X ** order = 2 ** (order / 2) Gamma((dof + order) / 2) / Gamma(dof / 2)`."""
    return math.exp(order * math.log(2.0) / 2.0 + math.lgamma((dof + order) / 2.0) - math.lgamma(dof / 2.0))


def _chi_central_moment(dof: float, order: int) -> float:
    """`E (X - mean) ** order`, expanded over the raw moments."""
    mu = _chi_raw_moment(dof, 1)
    return sum(math.comb(order, n) * _chi_raw_moment(dof, n) * (-mu) ** (order - n) for n in range(order + 1))


@pytest.mark.parametrize("dof", [3.0, 0.5], ids=lambda dof: f"dof={dof}")
def test_a_chi_draw_keeps_its_mean_variance_and_kurtosis(dof: float) -> None:
    """The draw keeps the mean, the variance and the kurtosis `E z ** 4` of the standardised chi. `dof = 0.5` is the
    boosted draw, a gamma draw at `dof / 2 + 1` scaled by `U ** (1 / dof)`.

    The fourth moment is what pins the shape beyond the first two. Its allowance is the standard error of
    `mean(z ** 4)`, `sqrt((E z ** 8 - (E z ** 4) ** 2) / n)`, and the variance's is `sqrt((E z ** 4 - 1) / n)` relative.
    """
    mu = _chi_raw_moment(dof, 1)
    variance = _chi_central_moment(dof, 2)
    sd = math.sqrt(variance)
    fourth, eighth = _chi_central_moment(dof, 4) / variance**2, _chi_central_moment(dof, 8) / variance**4
    drawn = _frame(_CHI_ROWS).select(z=Chi(dof=dof).sample(seed=_SEED))["z"]
    mean, sample_variance = drawn.mean(), drawn.var()
    assert isinstance(mean, float)
    assert isinstance(sample_variance, float)
    assert abs(mean - mu) <= _CLT_SIGMAS * sd / math.sqrt(_CHI_ROWS)
    assert sample_variance == pytest.approx(variance, rel=_CLT_SIGMAS * math.sqrt((fourth - 1.0) / _CHI_ROWS))
    fourth_moment = (((drawn - mu) / sd) ** 4).mean()
    assert isinstance(fourth_moment, float)
    assert abs(fourth_moment - fourth) <= _CLT_SIGMAS * math.sqrt((eighth - fourth**2) / _CHI_ROWS)


_CHI_ZERO_SHARE = 0.47464344903406563
"""`cdf(2 ** -1075)` at `dof = 1e-3`, the mass that rounds to `0`: `t ** a / Gamma(a + 1)` at `t = 2 ** -2151` and
`a = 5e-4`, whose series' next term is `a t / (a + 1)`."""


def test_a_chi_draw_is_zero_only_where_it_rounds_to_zero() -> None:
    """At `dof = 1e-3` the share of exactly-`0` draws is the mass below half the smallest subnormal, `0.475`, with none
    NaN. The root of statrs' boosted `ChiSquared` draw is `0` wherever `U ** (2 / dof)` underflows, `0.689`.
    """
    drawn = _frame(_CHI_ROWS).select(z=Chi(dof=1e-3).sample(seed=_SEED))["z"]
    zero = (drawn == 0.0).mean()
    assert isinstance(zero, float)
    assert drawn.is_nan().sum() == 0
    allowance = _CLT_SIGMAS * math.sqrt(_CHI_ZERO_SHARE * (1 - _CHI_ZERO_SHARE) / _CHI_ROWS)
    assert abs(zero - _CHI_ZERO_SHARE) <= allowance


_BETA_ROWS = 200_000


def _beta_draws(regime: Regime, a: float, b: float) -> dict[SamplerFunction, pl.Series]:
    """`_BETA_ROWS` draws through each of `sample` and `samples`."""
    dist = SPECS_BY_NAME["beta"].build(regime, params=(a, b))
    per_row = 100
    return {
        "sample": _frame(_BETA_ROWS).select(z=dist.sample(seed=_SEED))["z"],
        "samples": _frame(_BETA_ROWS // per_row).select(z=dist.samples(per_row, seed=_SEED))["z"].explode(),
    }


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("a", "b"),
    [(0.001, 0.001), (0.01, 0.0001), (0.0001, 0.05), (0.05, 0.0499), (0.05, 0.05)],
    ids=lambda v: f"{v:g}",
)
def test_a_beta_draw_keeps_its_distribution_at_tiny_shapes(regime: Regime, a: float, b: float) -> None:
    """The mean alone would not do: a coin flip between `0` and `1` has the same one.

    The unequal shapes catch a swap, and the last two rows sit either side of the switch of sampler at `a + b = 0.1`.
    """
    for path, drawn in _beta_draws(regime, a, b).items():
        assert drawn.is_nan().sum() == 0, path
        for x in (1e-10, 0.01, 0.5, 0.99):
            expected = float(scipy_beta.cdf(x, a, b))
            share = (drawn <= x).mean()
            assert isinstance(share, float)
            allowance = _CLT_SIGMAS * math.sqrt(expected * (1.0 - expected) / _BETA_ROWS)
            assert abs(share - expected) <= allowance, f"{path} at x={x}"


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("a", "b", "mean"), [(1e-310, 1e-310, 0.5), (3e-310, 1e-310, 0.75)], ids=str)
def test_a_beta_draw_at_a_subnormal_shape_is_a_weighted_coin_flip(
    regime: Regime, a: float, b: float, mean: float
) -> None:
    """`ln(U) / a` overflows for both gamma draws here, and the difference of the two would be NaN."""
    for path, drawn in _beta_draws(regime, a, b).items():
        got = drawn.mean()
        assert isinstance(got, float)
        assert abs(got - mean) <= _CLT_SIGMAS * math.sqrt(mean * (1.0 - mean) / _BETA_ROWS), path


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (0.03, 0.05, [1.2860606609807616e-05, 0.2559749296390096, 1.0, 0.9999998817926714, 2.705983684162032e-07]),
        (0.05, 0.03, [0.9999985057766785, 0.9996733426291872, 1.0, 1.0, 0.05767663365550756, 0.004450033636937772]),
    ],
    ids=["a<b", "a>b"],
)
def test_a_seeded_beta_draw_at_tiny_shapes_is_statrs_own(
    regime: Regime, a: float, b: float, expected: list[float]
) -> None:
    """Both samplers read the random stream in one order, so a seed keeps its draws across the switch."""
    dist = SPECS_BY_NAME["beta"].build(regime, params=(a, b))
    drawn = _frame(len(expected)).select(z=dist.sample(seed=_SEED))["z"]
    assert drawn.to_list() == pytest.approx(expected, rel=1e-12, abs=0.0)
