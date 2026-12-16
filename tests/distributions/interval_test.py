"""`interval(confidence)`: its coverage, domain and edges, and the near-one regime where scipy's upper bound is `inf`.

The invalid-parameter, null-parameter and dtype contracts run through `validation_test.py`'s probes.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import polars as pl
import pytest
from scipy.stats import norm as scipy_norm

from polars_stats import Normal
from tests._polars_compat import assert_series_equal, collect_on
from tests._registry import DRIVER_REGIMES

if TYPE_CHECKING:
    from polars_stats._typing import IntoExprColumn
    from tests._polars_compat import Engine
    from tests._registry import DistSpec, Regime


_INVALID_CONFIDENCES = (-0.5, -1e-300, 1 + 2**-52, 95.0, math.inf, math.nan)


def _bounds(spec: DistSpec, regime: Regime, confidences: list[float | None]) -> tuple[list[float], list[float]]:
    """Both bounds of `spec.example` in `regime`, at each of `confidences`."""
    frame = pl.DataFrame({"c": confidences}, schema={"c": pl.Float64})
    got = frame.select(*spec.build(regime).interval(pl.col("c")))
    return got["interval_lower"].to_list(), got["interval_upper"].to_list()


def test_interval_is_two_named_float64_expressions() -> None:
    lower, upper = Normal().interval(0.95)
    got = pl.DataFrame({"x": [0.0, 5.0]}).with_columns(lower, upper, inside=pl.col("x").is_between(lower, upper))

    assert got.schema["interval_lower"] == pl.Float64
    assert got.schema["interval_upper"] == pl.Float64
    assert got["inside"].to_list() == [True, False]


def test_the_interval_covers_at_least_its_confidence(spec: DistSpec) -> None:
    """Exactly `confidence` for a continuous distribution; a discrete one has only its support points to stop at."""
    dist = spec.build("scalar")
    frame = pl.DataFrame({"c": [0.0, 0.05, 0.5, 0.9, 0.95, 0.99]}).with_columns(*dist.interval("c"))
    below_lower = pl.col("interval_lower") - (0 if spec.continuous else 1)
    coverage = frame.select(r=dist.cdf("interval_upper") - dist.cdf(below_lower))["r"]

    if spec.continuous:
        assert_series_equal(coverage, frame["c"], rel_tol=0.0, abs_tol=1e-9, check_names=False)
    else:
        assert (coverage >= frame["c"] - 1e-12).all(), f"{spec.name} covers {coverage.to_list()}"


@pytest.mark.parametrize("confidence", _INVALID_CONFIDENCES)
def test_an_invalid_number_confidence_raises_at_the_call(confidence: float) -> None:
    with pytest.raises(ValueError, match=r"confidence must be in \[0, 1\], got"):
        Normal().interval(confidence)


@pytest.mark.parametrize("engine", ["in-memory", "streaming"])
@pytest.mark.parametrize("sigma", [1.0, "sigma"], ids=["scalar", "column"])
@pytest.mark.parametrize("confidence", _INVALID_CONFIDENCES)
def test_an_invalid_confidence_row_raises_beside_a_null_parameter(
    confidence: float, sigma: float | str, engine: Engine
) -> None:
    """`confidence` itself is judged: the tail of `-0.5` is `0.75` and that of `-1e-300` rounds to `0.5`, both valid."""
    frame = pl.DataFrame({"sigma": [1.0, None], "c": [0.95, confidence]})

    for bound in Normal(sigma=sigma).interval("c"):
        with pytest.raises(pl.exceptions.ComputeError, match=r"confidence must be in \[0, 1\], got"):
            collect_on(frame.lazy().select(bound), engine)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_a_null_confidence_nulls_both_bounds(spec: DistSpec, regime: Regime) -> None:
    lower, upper = _bounds(spec, regime, [0.95, None])

    assert None not in (lower[0], upper[0]), f"{spec.name} nulled the valid row"
    assert lower[1] is None, f"{spec.name} lower bound answered {lower[1]}"
    assert upper[1] is None, f"{spec.name} upper bound answered {upper[1]}"


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_full_confidence_is_the_support(spec: DistSpec, regime: Regime) -> None:
    lower, upper = _bounds(spec, regime, [1.0])

    assert (lower[0], upper[0]) == spec.bounds


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_zero_confidence_is_the_median_from_both_sides(spec: DistSpec, regime: Regime) -> None:
    """A closed-form `median()` can be an ulp off the inverse, and `DiscreteUniform`'s can miss the support."""
    dist = spec.build(regime)
    lower, upper = _bounds(spec, regime, [0.0, -0.0])
    ppf_half, isf_half, median = (
        pl.DataFrame({"_": [0]}).select(ppf=dist.ppf(0.5), isf=dist.isf(0.5), median=dist.median()).row(0)
    )

    assert lower == [ppf_half, ppf_half]
    assert upper == [isf_half, isf_half]
    if spec.name != "discreteuniform":
        assert lower[0] == pytest.approx(median, rel=1e-12, abs=0.0)
        assert upper[0] == pytest.approx(median, rel=1e-12, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_a_near_one_confidence_is_solved_on_its_tail(spec: DistSpec, regime: Regime) -> None:
    """`(1 + c) / 2` rounds to `1` here, so an upper bound of `ppf((1 + c) / 2)` is the support's."""
    tail = 2**-54
    dist = spec.build(regime)
    lower, upper = _bounds(spec, regime, [1 - 2 * tail])
    ppf_tail, isf_tail = pl.DataFrame({"_": [0]}).select(ppf=dist.ppf(tail), isf=dist.isf(tail)).row(0)

    assert (lower[0], upper[0]) == (ppf_tail, isf_tail)


def test_the_upper_bound_stays_finite_where_scipy_answers_inf() -> None:
    confidence = 1 - 2**-53
    upper = pl.select(Normal().interval(confidence)[1]).item()

    assert upper == pytest.approx(8.292361075813595, rel=1e-12, abs=0.0)
    assert scipy_norm(0, 1).interval(confidence)[1] == math.inf


@pytest.mark.parametrize("confidence", [0.95, 0.9, 0.0, 1.0])
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_every_spelling_of_a_constant_confidence_computes_the_same_bits(
    spec: DistSpec, regime: Regime, confidence: float
) -> None:
    frame = pl.DataFrame({"c": [confidence] * 3})
    dist = spec.build(regime)
    spellings: list[float | IntoExprColumn] = [confidence, pl.lit(confidence), "c"]
    answers = [frame.with_columns(*dist.interval(spelling)) for spelling in spellings]

    for answer in answers[1:]:
        for name in ("interval_lower", "interval_upper"):
            assert_series_equal(answer[name], answers[0][name], check_exact=True)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_a_decimal_confidence_computes_as_its_float64_cast(spec: DistSpec, regime: Regime) -> None:
    """Decimal arithmetic would keep the scale: `(1 - 0.95) / 2` is `0.02` at `Decimal(10, 2)`, not `0.025`."""
    floats = pl.DataFrame({"c": [0.95, 0.5]})
    decimals = floats.with_columns(pl.col("c").cast(pl.Decimal(10, 2)))
    dist = spec.build(regime)

    assert_series_equal(
        decimals.select(*dist.interval("c")).to_struct(),
        floats.select(*dist.interval("c")).to_struct(),
        check_exact=True,
    )


def test_a_number_confidence_runs_per_partition_with_column_parameters() -> None:
    """polars < 1.34 panics in a partition on a plugin call whose inputs are all length 1."""
    frame = pl.DataFrame({"g": [1, 1, 2], "mu": [0.0, 1.0, 2.0], "sigma": [1.0, 2.0, 3.0]})
    bounds = Normal(mu="mu", sigma="sigma").interval(0.95)

    assert frame.select(*(bound.over("g") for bound in bounds)).rows() == frame.select(*bounds).rows()


@pytest.mark.parametrize("engine", ["in-memory", "streaming"])
@pytest.mark.parametrize("sigma", [-1.0, "sigma"], ids=["scalar", "column"])
def test_an_invalid_parameter_raises_beside_a_null_confidence(sigma: float | str, engine: Engine) -> None:
    """A `when` mask on `confidence` would hide the invalid row from the inverses under the streaming engine."""
    frame = pl.DataFrame({"sigma": [1.0, -1.0], "c": [0.95, None]})

    with pytest.raises(pl.exceptions.ComputeError, match="sigma must be"):
        collect_on(frame.lazy().select(*Normal(sigma=sigma).interval("c")), engine)


@pytest.mark.parametrize("engine", ["in-memory", "streaming"])
def test_a_null_parameter_row_nulls_only_that_row_across_chunks(spec: DistSpec, engine: Engine) -> None:
    """`pl.len()` beside the call keeps the in-memory engine from splitting the frame into one call per chunk."""
    null_free = pl.DataFrame(
        {
            **{p.column: [p.cast(v)] * 4 for p, v in spec.pairs()},
            "c": [0.5, 0.9, 0.95, 0.99],
        },
        schema={**{p.column: p.dtype for p in spec.parameters}, "c": pl.Float64},
    )
    slot = spec.parameters[-1].column
    null_row = null_free[2:3].with_columns(pl.lit(None, dtype=null_free.schema[slot]).alias(slot))
    pieces = [null_free[:2], null_row, null_free[3:]]
    chunked = pl.concat(pieces, rechunk=False)
    assert chunked[slot].n_chunks() == len(pieces)  # guard against a silent rechunk
    dist = spec.build("name")

    got = collect_on(chunked.lazy().select(*dist.interval("c"), pl.len()), engine).drop("len")
    expected = null_free.select(*dist.interval("c"))

    assert got.row(2) == (None, None)
    assert_series_equal(got.to_struct()[[0, 1, 3]], expected.to_struct()[[0, 1, 3]], check_exact=True)
