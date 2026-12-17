"""`as_struct=True` on `interval` and `support`: one struct holding the pair's bounds, null where the pair is null.

The pair is the oracle, so its own values stay pinned by `interval_test.py`, `support_test.py` and the parity suite.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, TypeAlias, get_args

import polars as pl
import pytest

from polars_stats import Normal
from tests._polars_compat import ENGINES, PARTITIONED_BROADCAST_AVAILABLE, collect_on
from tests._registry import DRIVER_REGIMES

if TYPE_CHECKING:
    from polars_stats._typing import IntoExprColumn
    from polars_stats.distributions._base import _UnivariateDistribution
    from tests._polars_compat import Engine
    from tests._registry import DistSpec, Regime

BoundsMethod: TypeAlias = Literal["interval", "support"]
BOUNDS_METHODS: tuple[BoundsMethod, ...] = get_args(BoundsMethod)


def _pair(
    dist: _UnivariateDistribution, method: BoundsMethod, confidence: float | IntoExprColumn = "c"
) -> tuple[pl.Expr, pl.Expr]:
    return dist.interval(confidence) if method == "interval" else dist.support()


def _struct(dist: _UnivariateDistribution, method: BoundsMethod, confidence: float | IntoExprColumn = "c") -> pl.Expr:
    return dist.interval(confidence, as_struct=True) if method == "interval" else dist.support(as_struct=True)


@pytest.mark.parametrize("method", BOUNDS_METHODS)
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_the_struct_holds_the_bounds_of_the_pair(spec: DistSpec, regime: Regime, method: BoundsMethod) -> None:
    """Constant parameters broadcast to the frame, and a null `confidence` nulls the struct rather than its fields."""
    frame = pl.DataFrame({"c": [0.0, 0.5, 0.95, 1.0, None]})
    dist = spec.build(regime)
    got = frame.with_columns(_struct(dist, method))

    assert got.schema[method] == pl.Struct({"lower": pl.Float64, "upper": pl.Float64})
    assert got[method].is_null().to_list() == [False] * 4 + [method == "interval"]
    assert got.unnest(method).rows() == frame.with_columns(*_pair(dist, method)).rows()


@pytest.mark.skipif(
    not PARTITIONED_BROADCAST_AVAILABLE,
    reason="polars < 1.34 mishandles a length-1 input inside over / group_by().agg()",
)
@pytest.mark.parametrize("method", BOUNDS_METHODS)
def test_a_constant_struct_broadcasts_per_partition(spec: DistSpec, method: BoundsMethod) -> None:
    frame = pl.DataFrame({"g": [1, 1, 2]})
    dist = spec.build("scalar")
    got = frame.select(_struct(dist, method, 0.95).over("g"))

    assert got.unnest(method).rows() == frame.with_columns(*_pair(dist, method, 0.95)).drop("g").rows()


@pytest.mark.parametrize("method", BOUNDS_METHODS)
def test_nulls_stay_on_their_rows_across_chunks(spec: DistSpec, method: BoundsMethod) -> None:
    """Older supported polars put the nulls of a `when(...).then(struct)` on the wrong rows of a chunked frame."""
    valid = pl.DataFrame([pl.Series(param.column, [value], dtype=param.dtype) for param, value in spec.pairs()])
    null = valid.clear(1)
    frame = pl.concat([null, valid, null], rechunk=False).with_columns(c=pl.lit(0.95))
    dist = spec.build("name")
    got = frame.select(_struct(dist, method))[method]

    assert got.is_null().to_list() == [True, False, True]
    assert got.struct.unnest().rows() == frame.select(*_pair(dist, method)).rows()


def test_two_confidence_levels_fit_in_one_call() -> None:
    frame = pl.DataFrame({"mu": [0.0, 1.0], "sigma": [1.0, 2.0]})
    dist = Normal(mu="mu", sigma="sigma")
    got = frame.select(ci50=dist.interval(0.5, as_struct=True), ci95=dist.interval(0.95, as_struct=True))

    for name, confidence in (("ci50", 0.5), ("ci95", 0.95)):
        assert got.select(name).unnest(name).rows() == frame.select(*dist.interval(confidence)).rows()


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("method", BOUNDS_METHODS)
def test_a_null_parameter_nulls_the_struct(method: BoundsMethod, engine: Engine) -> None:
    frame = pl.DataFrame({"mu": [0.0, None, 0.0], "sigma": [1.0, 1.0, None], "c": [0.95, 0.95, 0.95]})
    got = collect_on(frame.lazy().select(_struct(Normal(mu="mu", sigma="sigma"), method)), engine)

    assert got[method].is_null().to_list() == [False, True, True]
    assert got.unnest(method).rows()[1:] == [(None, None), (None, None)]


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("field", [None, "lower", "upper"])
@pytest.mark.parametrize("method", BOUNDS_METHODS)
def test_an_invalid_parameter_raises_through_the_struct_and_either_field(
    method: BoundsMethod, field: str | None, engine: Engine
) -> None:
    """The invalid `sigma` shares its row with a null `mu`, so a null mask that skipped the row would hide it."""
    frame = pl.DataFrame({"mu": [0.0, None], "sigma": [1.0, -1.0], "c": [0.95, 0.95]})
    bounds = _struct(Normal(mu="mu", sigma="sigma"), method)

    with pytest.raises(pl.exceptions.ComputeError, match="sigma must be"):
        collect_on(frame.lazy().select(bounds if field is None else bounds.struct.field(field)), engine)


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("field", [None, "lower", "upper"])
def test_an_invalid_confidence_raises_through_the_struct_and_either_field(field: str | None, engine: Engine) -> None:
    frame = pl.DataFrame({"mu": [0.0, None], "c": [0.95, 95.0]})
    bounds = Normal(mu="mu").interval("c", as_struct=True)

    with pytest.raises(pl.exceptions.ComputeError, match=r"confidence must be in \[0, 1\], got"):
        collect_on(frame.lazy().select(bounds if field is None else bounds.struct.field(field)), engine)
