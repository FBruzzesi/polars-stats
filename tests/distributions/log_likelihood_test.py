"""`log_likelihood`: the sum of the log densities per group, and null where a plain `.sum()` would give `0.0`."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import polars as pl
import pytest
from scipy import stats

from polars_stats import Binomial, Gamma, Normal, StudentsT
from tests._polars_compat import ENGINES, Engine, collect_on
from tests._registry import log_density

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence
    from typing import TypeAlias

    from polars_stats.distributions._base import _UnivariateDistribution
    from tests._registry import DistSpec, Regime

    Row: TypeAlias = tuple[float | None, bool]
    """The value of one row, and whether its first parameter is present."""

_NAN = float("nan")
_QUANTILES = (0.1, 0.35, 0.5, 0.8, 0.95)

either_engine = pytest.mark.parametrize("engine", ENGINES)
agg_or_over = pytest.mark.parametrize("window", [False, True], ids=["agg", "over"])
constant_or_column = pytest.mark.parametrize("regime", ["scalar", "name"])


def _sample(spec: DistSpec) -> list[float]:
    """Points inside the support of `spec.example`."""
    return pl.DataFrame({"q": _QUANTILES}).select(spec.build("scalar").ppf("q").cast(pl.Float64))["q"].to_list()


def _frame(spec: DistSpec, groups: Mapping[str, Sequence[Row]]) -> pl.DataFrame:
    """One row per value beside the `example` parameters, the groups interleaved so that none is contiguous."""
    rows = [(i, name, *row) for name, values in groups.items() for i, row in enumerate(values)]
    rows.sort(key=lambda row: row[0])
    schema = {"g": pl.String(), "x": pl.Float64(), "has_param": pl.Boolean()}
    first, *others = (pl.lit(value, dtype=param.dtype).alias(param.column) for param, value in spec.pairs())
    return pl.DataFrame([row[1:] for row in rows], schema=schema, orient="row").with_columns(
        pl.when("has_param").then(first).alias(spec.parameters[0].column), *others
    )


def _rows(values: Sequence[float | None]) -> list[Row]:
    return [(value, True) for value in values]


def _per_group(frame: pl.DataFrame, expr: pl.Expr, engine: Engine, *, window: bool) -> dict[str, float | None]:
    query, score = frame.lazy(), expr.alias("score")
    query = query.select("g", score.over("g")).unique() if window else query.group_by("g").agg(score)
    got = collect_on(query, engine)
    assert got.schema["score"] == pl.Float64
    assert got["g"].n_unique() == got.height == frame["g"].n_unique()
    return dict(got.rows())


def _sum_of_log_densities(dist: _UnivariateDistribution, values: Sequence[float]) -> float:
    return math.fsum(pl.DataFrame({"x": values}).select(log_density(dist, pl.col("x")))["x"])


@either_engine
@agg_or_over
@constant_or_column
def test_the_sum_of_the_log_densities(spec: DistSpec, regime: Regime, engine: Engine, *, window: bool) -> None:
    sample = _sample(spec)
    groups = {
        "all": _rows(sample),
        "one": _rows(sample[:1]),
        "null values": _rows([None, *sample, None]),
        "only null values": _rows([None, None]),
    }
    dist = spec.build("scalar")
    total = pytest.approx(_sum_of_log_densities(dist, sample), rel=1e-14, abs=0.0)
    one = pytest.approx(_sum_of_log_densities(dist, sample[:1]), rel=1e-14, abs=0.0)
    frame, expr = _frame(spec, groups), spec.build(regime).log_likelihood("x")

    expected = {"all": total, "one": one, "null values": total, "only null values": None}
    assert _per_group(frame, expr, engine, window=window) == expected
    for name, want in expected.items():
        assert collect_on(frame.lazy().filter(pl.col("g") == name).select(expr), engine).rows() == [(want,)]


@either_engine
@agg_or_over
def test_a_null_parameter_nulls_its_group_unless_its_value_is_null(
    spec: DistSpec, engine: Engine, *, window: bool
) -> None:
    sample = _sample(spec)
    groups: dict[str, list[Row]] = {
        "no parameter": [(value, False) for value in sample],
        "one null parameter": [*_rows(sample), (sample[0], False)],
        "null beside a null value": [*_rows(sample), (None, False)],
        "nothing": [(None, False)],
    }
    total = _sum_of_log_densities(spec.build("scalar"), sample)
    assert _per_group(_frame(spec, groups), spec.build("name").log_likelihood("x"), engine, window=window) == {
        "no parameter": None,
        "one null parameter": None,
        "null beside a null value": pytest.approx(total, rel=1e-14, abs=0.0),
        "nothing": None,
    }


@pytest.mark.parametrize(
    ("dist", "expected"),
    [
        (Normal(0.5, 2.0), stats.norm(0.5, 2.0).logpdf),
        (Gamma(2.5, 0.5), stats.gamma(2.5, scale=2.0).logpdf),
        (StudentsT(3.5, 1.0, 2.0), stats.t(3.5, 1.0, 2.0).logpdf),
        (Binomial(10, 0.3), stats.binom(10, 0.3).logpmf),
    ],
    ids=["normal", "gamma", "studentst", "binomial"],
)
def test_scipy_parity(dist: _UnivariateDistribution, expected: Callable[[list[float]], Iterable[float]]) -> None:
    sample = [1.0, 2.0, 2.0, 5.0, 9.0]
    got = pl.DataFrame({"x": sample}).select(dist.log_likelihood("x")).item()
    assert got == pytest.approx(math.fsum(expected(sample)), rel=1e-12, abs=0.0)


@either_engine
def test_one_value_scored_against_a_column_of_parameters(spec: DistSpec, engine: Engine) -> None:
    point = spec.on_support_point
    frame = _frame(spec, {"good": _rows([None] * 3), "bad": [(None, True), (None, False)]})
    expr = spec.build("name").log_likelihood(point)
    total = pytest.approx(_sum_of_log_densities(spec.build("scalar"), [point] * 3), rel=1e-14, abs=0.0)

    for name, want in (("good", total), ("bad", None)):
        assert collect_on(frame.lazy().filter(pl.col("g") == name).select(expr), engine).rows() == [(want,)]
    for window in (False, True):
        assert _per_group(frame, expr, engine, window=window) == {"good": total, "bad": None}


@either_engine
@agg_or_over
def test_an_aggregate_as_the_parameter(engine: Engine, *, window: bool) -> None:
    """Some polars versions give the rows of one group the value of another, under `over`."""
    frame = pl.DataFrame({"g": ["a", "b", "a", "c"], "x": [1.0, 1.0, 2.0, 3.0], "mu": [0.0, 1.0, 5.0, None]})
    query, expr = frame.lazy(), Normal(pl.col("mu").first(), 1.0).log_likelihood("x")
    query = query.select("g", expr.over("g")) if window else query.group_by("g", maintain_order=True).agg(expr)
    a, b = pytest.approx(-4.337877066409345, rel=1e-14), pytest.approx(-0.9189385332046727, rel=1e-14)
    assert collect_on(query, engine).rows() == [("a", a), ("b", b), *([("a", a)] if window else []), ("c", None)]


@either_engine
def test_a_group_with_no_estimate_scores_null(spec: DistSpec, engine: Engine) -> None:
    case = spec.fit
    groups = {"good": case.sample, **{f"bad{i}": bad for i, bad in enumerate(case.no_estimate)}, "empty": (None,)}
    rows = [(name, value) for name, values in groups.items() for value in values]
    frame = pl.DataFrame(rows, schema={"g": pl.String(), "x": case.dtype}, orient="row")
    fitted = frame.with_columns(case.fit("x").over("g").alias("fit")).unnest("fit")
    dist = spec.cls(**{param.name: param.name for param in spec.parameters})
    for window in (False, True):
        got = _per_group(fitted, dist.log_likelihood("x"), engine, window=window)
        assert [name for name, score in got.items() if score is not None] == ["good"]


@either_engine
@agg_or_over
@constant_or_column
def test_a_nan_value_gives_nan(spec: DistSpec, regime: Regime, engine: Engine, *, window: bool) -> None:
    sample = _sample(spec)
    frame = _frame(spec, {"good": _rows(sample), "bad": _rows([*sample, _NAN])})
    got = _per_group(frame, spec.build(regime).log_likelihood("x"), engine, window=window)
    total = _sum_of_log_densities(spec.build("scalar"), sample)
    assert got == {"good": pytest.approx(total, rel=1e-14, abs=0.0), "bad": pytest.approx(_NAN, nan_ok=True)}


@either_engine
def test_an_invalid_parameter_raises(spec: DistSpec, engine: Engine) -> None:
    """The invalid row holds a null value, which the sum drops but the check does not."""
    invalid = [(case.params, case.match) for case in spec.invalid]
    for i, param in enumerate(spec.parameters):
        if not param.integer:
            invalid.append(((*spec.example[:i], _NAN, *spec.example[i + 1 :]), f"{param.name} must be"))

    good = _frame(spec, {"a": _rows(_sample(spec)), "b": _rows([None])})
    for params, match in invalid:
        spelled = [pl.lit(v, dtype=p.dtype).alias(p.column) for p, v in spec.pairs(params)]
        frame = pl.concat([good.filter(pl.col("g") == "a"), good.filter(pl.col("g") == "b").with_columns(spelled)])
        for expr in (spec.build("name").log_likelihood("x"), spec.build("scalar", params).log_likelihood("x")):
            query = frame.lazy()
            for scored in (query.select(expr), query.group_by("g").agg(expr), query.select(expr.over("g"))):
                with pytest.raises(pl.exceptions.ComputeError, match=match):
                    collect_on(scored, engine)


def test_a_value_outside_the_support_gives_minus_infinity(spec: DistSpec) -> None:
    if not spec.off_support_points:
        pytest.skip("the support is the whole line")
    for point in spec.off_support_points:
        frame = _frame(spec, {"a": _rows([*_sample(spec), point])})
        for regime in ("scalar", "name"):
            assert frame.select(spec.build(regime).log_likelihood("x")).item() == -math.inf


@pytest.mark.parametrize(("other", "expected"), [(1.0, math.inf), (-1.0, _NAN)], ids=["inside", "outside"])
def test_an_infinite_density(other: float, expected: float) -> None:
    got = pl.DataFrame({"x": [0.0, other]}).select(Gamma(0.5, 1.0).log_likelihood("x")).item()
    assert got == pytest.approx(expected, nan_ok=True)


@either_engine
@constant_or_column
def test_a_frame_with_no_rows(spec: DistSpec, regime: Regime, engine: Engine) -> None:
    empty, expr = _frame(spec, {}).lazy(), spec.build(regime).log_likelihood("x")
    assert collect_on(empty.select(expr), engine).rows() == [(None,)]
    assert collect_on(empty.group_by("g").agg(expr), engine).height == 0
    assert collect_on(empty.select(expr.over("g")), engine).height == 0


@constant_or_column
def test_each_value_column_keeps_its_name_and_its_own_nulls(spec: DistSpec, regime: Regime) -> None:
    sample = _sample(spec)
    frame = _frame(spec, {"a": _rows([None, *sample])}).with_columns(y=pl.lit(sample[0]))
    dist = spec.build(regime)
    assert frame.select(dist.log_likelihood("x")).columns == ["x"]
    both = frame.select(dist.log_likelihood(pl.col("x", "y")))
    assert both.columns == ["x", "y"]
    alone = frame.select(dist.log_likelihood("x"), dist.log_likelihood("y"))
    assert None not in alone.row(0)
    assert both.row(0) == pytest.approx(alone.row(0), rel=1e-14, abs=0.0)


@either_engine
@agg_or_over
@constant_or_column
@pytest.mark.parametrize("keep", [pl.col("keep"), pl.col("run") > pl.col("run").min()], ids=["column", "aggregate"])
def test_a_filtered_value(keep: pl.Expr, regime: Regime, engine: Engine, *, window: bool) -> None:
    """Some polars versions read the wrong rows of a filtered column, or count its nulls."""
    groups, constant = 200, Normal(0.0, 1.0)
    dist = constant if regime == "scalar" else Normal(pl.col("mu").filter(keep), 1.0)
    frame = pl.DataFrame({"row": range(4 * groups)}).with_columns(g=pl.col("row") % groups, run=pl.col("row") // groups)
    frame = frame.with_columns(
        x=pl.when((pl.col("run") != 1) | (pl.col("g") % 2 == 0)).then(pl.col("row") / groups),
        keep=pl.col("run") > 0,
        mu=pl.when(pl.col("run") > 0).then(0.0),
    )
    kept = frame.filter(pl.col("keep"), pl.col("x").is_not_null()).group_by("g").agg("x")
    expected = {g: pytest.approx(_sum_of_log_densities(constant, x), rel=1e-14, abs=0.0) for g, x in kept.rows()}
    assert _per_group(frame, dist.log_likelihood(pl.col("x").filter(keep)), engine, window=window) == expected


def test_the_estimate_of_fit_maximises_it() -> None:
    frame = pl.DataFrame({"x": [0.4, 1.7, 2.2, 3.1, 0.9, 5.6]})
    shape, rate = frame.select(Gamma.fit("x")).unnest("x").row(0)
    best = frame.select(Gamma(shape, rate).log_likelihood("x")).item()
    for step in (-1e-3, 1e-3):
        for moved in (Gamma(shape + step, rate), Gamma(shape, rate + step)):
            assert frame.select(moved.log_likelihood("x")).item() < best
