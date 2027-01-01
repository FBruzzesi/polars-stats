"""`fit`: which groups get an estimate, which are null, and which raise.

`tests/scipy_parity/fit_test.py` pins the estimates themselves. Structs are read with `unnest`: before polars 1.20, a
lazy `agg` followed by a field read fails for any struct.
"""

from __future__ import annotations

import itertools
import math
import sys
from dataclasses import replace
from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

import numpy as np
import polars as pl
import pytest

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
    Gumbel,
    InverseGamma,
    NegativeBinomial,
    Normal,
    Pareto,
    StudentsT,
    Triangular,
    Uniform,
    Weibull,
)
from polars_stats.distributions._fit import beta_equations, checked_float64, fit_struct
from tests._polars_compat import EMPTY_GROUPS_KEEP_THE_STRUCT, ENGINES, Engine, assert_series_equal, collect_on
from tests._registry import ALL_SPECS, FIT_SPECS, DistSpec, FitCase, log_density

if TYPE_CHECKING:
    from collections.abc import Sequence
    from typing import TypeAlias

    from numpy.typing import NDArray

    from tests._registry import Fit

    Trial: TypeAlias = tuple[float | None, int | None]
    """The `(x, n)` of one row."""

    Estimate: TypeAlias = tuple[int | None, float | None]
    """The `(n, p)` of one group."""

_NAN = float("nan")


def _fixed_parameters(fit: Fit) -> dict[str, Any]:
    """The parameters that are given to `fit` instead of being estimated."""
    keywords = fit.keywords if isinstance(fit, partial) else {}
    return {name: pl.select(value).item() for name, value in keywords.items() if name != "diagnostics"}


_FITS: dict[str, tuple[DistSpec, FitCase]] = {
    "-".join((spec.name, *_fixed_parameters(case.fit))): (spec, case) for spec, case in FIT_SPECS
}
_BINOMIAL_SPEC, _BINOMIAL_CASE = _FITS["binomial-n"]
_FITS["binomial-expression-n"] = (_BINOMIAL_SPEC, replace(_BINOMIAL_CASE, fit=partial(Binomial.fit, n=pl.lit(10))))
_PLAIN_FITS = dict(_FITS)
_DIAGNOSTIC_FIELDS = ("n_obs", "log_likelihood")

_FITS.update(
    {
        f"{name}-diagnostics": (spec, replace(case, fit=partial(case.fit, diagnostics=True), diagnostics=True))
        for name, (spec, case) in _PLAIN_FITS.items()
    }
)
_FLOAT_FITS = {name: (spec, case) for name, (spec, case) in _FITS.items() if case.dtype == pl.Float64()}
every_fit = pytest.mark.parametrize(("spec", "case"), _FITS.values(), ids=_FITS)
every_plain_fit = pytest.mark.parametrize(("spec", "case"), _PLAIN_FITS.values(), ids=_PLAIN_FITS)
every_float_fit = pytest.mark.parametrize(("spec", "case"), _FLOAT_FITS.values(), ids=_FLOAT_FITS)
either_strict = pytest.mark.parametrize("strict", [False, True], ids=["null", "strict"])
either_engine = pytest.mark.parametrize("engine", ENGINES)
agg_or_over = pytest.mark.parametrize("window", [False, True], ids=["agg", "over"])


def _frame(case: FitCase, **groups: Sequence[float | None]) -> pl.DataFrame:
    """One row per value, the groups interleaved so that no context can rely on them being contiguous."""
    rows = [(i, name, value) for name, values in groups.items() for i, value in enumerate(values)]
    rows.sort(key=lambda row: row[0])
    data = {"g": [name for _, name, _ in rows], "x": [value for _, _, value in rows]}
    return pl.DataFrame(data, schema={"g": pl.String(), "x": case.dtype})


def _estimates_by_group(frame: pl.DataFrame, expr: pl.Expr, engine: Engine = "in-memory") -> dict[str, tuple[Any, ...]]:
    fitted = collect_on(frame.lazy().group_by("g").agg(expr.alias("fit")), engine).unnest("fit")
    return {name: tuple(params) for name, *params in fitted.rows()}


def _estimate(case: FitCase, values: Sequence[float | None], *, strict: bool = False) -> tuple[Any, ...]:
    return _frame(case, a=values).select(case.fit("x", strict=strict).alias("fit")).unnest("fit").row(0)


def _approx(row: Sequence[float | None], *, rel: float) -> list[Any]:
    """`pytest.approx` of a row that can hold nulls."""
    return [None if value is None else pytest.approx(value, rel=rel, abs=0.0, nan_ok=True) for value in row]


def _field_names(spec: DistSpec, case: FitCase) -> list[str]:
    parameters = [param.name for param in spec.parameters]
    return [*parameters, *_DIAGNOSTIC_FIELDS] if case.diagnostics else parameters


def _no_estimate_row(spec: DistSpec, case: FitCase, values: Sequence[float | None] = ()) -> tuple[int | None, ...]:
    """The row of a sample with no estimate: null parameters, and a null log-likelihood beside its size."""
    nulls = (None,) * len(spec.parameters)
    size = sum(value is not None for value in values)
    return (*nulls, size, None) if case.diagnostics else nulls


@every_fit
def test_the_result_is_a_struct_of_the_parameters_then_the_diagnostics(spec: DistSpec, case: FitCase) -> None:
    frame = _frame(case, a=case.sample)
    for expr in (case.fit("x"), case.fit(pl.col("x")), case.fit(pl.col("x") * 1), case.fit(frame["x"])):
        got = frame.select(expr)
        assert got.columns == ["x"]
        assert got.height == 1
        assert got.schema == frame.lazy().select(expr).collect_schema()
        schema = got.unnest("x").schema
        assert list(schema) == _field_names(spec, case)
        assert [schema[name] for name in _DIAGNOSTIC_FIELDS if name in schema] in ([], [pl.UInt32, pl.Float64])


@every_fit
def test_several_columns_give_one_struct_each(spec: DistSpec, case: FitCase) -> None:  # noqa: ARG001
    x = pl.col("x")
    frame = _frame(case, a=case.sample).with_columns(
        y=pl.when(x < max(case.sample)).then(x), z=pl.when(x > min(case.sample)).then(x)
    )
    got = frame.select(case.fit(pl.col("x", "y", "z")))
    assert got.columns == ["x", "y", "z"]
    expected = {name: frame.select(case.fit(name)).unnest(name).row(0) for name in got.columns}
    assert len(set(expected.values())) > 1
    for name, row in expected.items():
        assert list(got.select(name).unnest(name).row(0)) == _approx(row, rel=case.rel)
    assert frame.select(case.fit(pl.nth(1))).columns == ["x"]


@every_fit
@either_engine
def test_an_ungrouped_fit_broadcasts_beside_a_column(spec: DistSpec, case: FitCase, engine: Engine) -> None:  # noqa: ARG001
    frame = _frame(case, a=case.sample)
    expected = [pytest.approx(_estimate(case, case.sample), rel=case.rel, abs=0.0)] * frame.height
    expr = case.fit("x").alias("fit")
    assert frame.with_columns(expr).select("fit").unnest("fit").rows() == expected
    assert collect_on(frame.lazy().select("x", expr), engine).select("fit").unnest("fit").rows() == expected


@every_fit
@either_engine
@either_strict
def test_every_context_gives_the_same_estimate(spec: DistSpec, case: FitCase, engine: Engine, *, strict: bool) -> None:  # noqa: ARG001
    below_max = tuple(value for value in case.sample if value < max(case.sample))
    groups = {"a": case.sample, "b": below_max, "c": (*case.sample, *case.sample)}
    frame = _frame(case, **groups)
    expr = case.fit("x", strict=strict)
    expected = {name: pytest.approx(_estimate(case, values), rel=case.rel, abs=0.0) for name, values in groups.items()}

    assert _estimates_by_group(frame, expr, engine) == expected
    over = collect_on(frame.lazy().select("g", expr.over("g").alias("fit")), engine).unnest("fit")
    assert over["g"].to_list() == frame["g"].to_list()
    for name, *params in over.rows():
        assert tuple(params) == expected[name]


@every_fit
@either_engine
def test_a_group_with_no_estimate_is_null_and_leaves_the_others_alone(
    spec: DistSpec, case: FitCase, engine: Engine
) -> None:
    good = _estimate(case, case.sample)
    for unusable in (*case.no_estimate, (None, None)):
        nulls = _no_estimate_row(spec, case, unusable)
        assert _estimate(case, unusable) == nulls
        frame = _frame(case, good=case.sample, bad=unusable)
        assert _estimates_by_group(frame, case.fit("x"), engine) == {
            "good": pytest.approx(good, rel=case.rel, abs=0.0),
            "bad": nulls,
        }
        assert frame.group_by("g").agg(case.fit("x").alias("fit"))["fit"].null_count() == 0


@every_fit
@either_engine
def test_strict_raises_on_a_group_with_no_estimate_through_every_field(
    spec: DistSpec, case: FitCase, engine: Engine
) -> None:
    fields = [case.fit("x", strict=True).struct.field(name) for name in _field_names(spec, case)]
    for unusable in (*case.no_estimate, (None, None)):
        query = _frame(case, good=case.sample, bad=unusable).lazy()
        for expr in (case.fit("x", strict=True), *fields):
            with pytest.raises(pl.exceptions.ComputeError, match=f"{spec.cls.__name__}.fit: .*no .*estimate"):
                collect_on(query.group_by("g").agg(expr.alias("fit")), engine)
            with pytest.raises(pl.exceptions.ComputeError, match=f"{spec.cls.__name__}.fit: .*no .*estimate"):
                collect_on(query.select(expr.over("g").alias("fit")), engine)


@every_fit
@either_engine
def test_a_frame_with_no_rows(spec: DistSpec, case: FitCase, engine: Engine) -> None:
    empty = _frame(case).lazy()
    for strict in (False, True):
        assert collect_on(empty.group_by("g").agg(case.fit("x", strict=strict)), engine).height == 0
        assert collect_on(empty.select(case.fit("x", strict=strict).over("g")), engine).height == 0
    assert collect_on(empty.select(case.fit("x")), engine).unnest("x").rows() == [_no_estimate_row(spec, case)]
    with pytest.raises(pl.exceptions.ComputeError, match="no maximum-likelihood estimate"):
        collect_on(empty.select(case.fit("x", strict=True)), engine)


@every_fit
@either_engine
def test_a_column_with_no_dtype_has_no_estimate(spec: DistSpec, case: FitCase, engine: Engine) -> None:
    frame = pl.LazyFrame({"g": [0, 0], "x": [None, None]})
    nulls = _no_estimate_row(spec, case)
    assert collect_on(frame.select(case.fit("x")), engine).unnest("x").rows() == [nulls]
    if case is _FITS["binomial-expression-n-diagnostics"][1] and not EMPTY_GROUPS_KEEP_THE_STRUCT:
        return
    assert collect_on(frame.group_by("g").agg(case.fit("x")), engine).unnest("x").rows() == [(0, *nulls)]


@every_fit
@either_engine
@agg_or_over
def test_a_filtered_sample(spec: DistSpec, case: FitCase, engine: Engine, *, window: bool) -> None:
    """Some polars versions ignore the filter in `agg` where a scalar is on the left of the column."""
    leaked = case.outside[0] if case.outside else max(case.sample) + 1
    kept = _frame(case, a=case.sample, b=case.sample).with_columns(keep=pl.lit(value=True))
    dropped = _frame(case, a=(leaked,), b=(leaked, leaked), emptied=(leaked,)).with_columns(keep=pl.lit(value=False))
    frame = pl.concat([dropped, kept, dropped])
    fit = case.fit(pl.col("x").filter("keep")).alias("fit")
    query = frame.lazy().select("g", fit.over("g")) if window else frame.lazy().group_by("g").agg(fit)
    estimate = pytest.approx(_estimate(case, case.sample), rel=case.rel, abs=0.0)
    expected = {"a": estimate, "b": estimate, "emptied": _no_estimate_row(spec, case)}
    got = collect_on(query, engine).unnest("fit")
    assert set(got["g"]) == set(expected)
    for name, *params in got.rows():
        assert tuple(params) == expected[name]


@every_fit
def test_nulls_are_dropped(spec: DistSpec, case: FitCase) -> None:  # noqa: ARG001
    with_nulls = [None, *(value for x in case.sample for value in (x, None))]
    assert _estimate(case, with_nulls) == pytest.approx(_estimate(case, case.sample), rel=case.rel, abs=0.0)


@every_fit
@either_engine
@agg_or_over
def test_nulls_are_dropped_after_a_filter_on_an_aggregate(
    spec: DistSpec, case: FitCase, engine: Engine, *, window: bool
) -> None:
    """Up to polars 1.30, `count()` includes the nulls of a column filtered this way."""
    frame = pl.concat(
        [
            _frame(case, a=case.sample, b=case.sample).with_columns(run=pl.lit(1)),
            _frame(case, a=(*case.sample, None), b=(None, *case.sample, None), empty=(None,)).with_columns(
                run=pl.lit(2)
            ),
        ]
    )
    fit = case.fit(pl.col("x").filter(pl.col("run") == pl.col("run").max())).alias("fit")
    query = frame.lazy().select("g", fit.over("g")) if window else frame.lazy().group_by("g").agg(fit)
    estimate = pytest.approx(_estimate(case, case.sample), rel=case.rel, abs=0.0)
    expected = {"a": estimate, "b": estimate, "empty": _no_estimate_row(spec, case)}
    got = collect_on(query, engine).unnest("fit")
    assert set(got["g"]) == set(expected)
    for name, *params in got.rows():
        assert tuple(params) == expected[name]


@every_float_fit
@either_strict
@either_engine
def test_a_nan_makes_every_estimate_nan(spec: DistSpec, case: FitCase, engine: Engine, *, strict: bool) -> None:
    good = _estimate(case, case.sample)
    frame = _frame(case, good=case.sample, bad=(*case.sample, _NAN), alone=(_NAN,))
    got = _estimates_by_group(frame, case.fit("x", strict=strict), engine)

    assert got["good"] == pytest.approx(good, rel=case.rel, abs=0.0)
    for name, size in (("bad", len(case.sample) + 1), ("alone", 1)):
        fields = dict(zip(_field_names(spec, case), got[name], strict=True))
        assert fields.pop("n_obs", size) == size
        for parameter, value in _fixed_parameters(case.fit).items():
            assert fields.pop(parameter) == value
        assert all(math.isnan(value) for value in fields.values())


@every_float_fit
@either_strict
def test_a_value_outside_the_support_raises_through_every_field(spec: DistSpec, case: FitCase, *, strict: bool) -> None:
    expr = case.fit("x", strict=strict)
    fields = [expr.struct.field(name) for name in _field_names(spec, case)]
    for value in (*case.outside, math.inf, -math.inf):
        for bad in ((value,), (*case.sample, value), (value, _NAN)):
            frame = _frame(case, good=case.sample, bad=bad)
            for part in (expr, *fields):
                with pytest.raises(pl.exceptions.ComputeError, match=f"{spec.cls.__name__}.fit: every value must be"):
                    frame.group_by("g").agg(part.alias("fit"))
                with pytest.raises(pl.exceptions.ComputeError, match=f"{spec.cls.__name__}.fit: every value must be"):
                    frame.select(part.over("g").alias("fit"))


@every_float_fit
@pytest.mark.parametrize("dtype", [pl.Int64(), pl.UInt32(), pl.Decimal(10, 2), pl.Float32()], ids=str)
def test_a_numeric_column_is_read_as_float64(spec: DistSpec, case: FitCase, dtype: pl.DataType) -> None:
    """Values that every dtype holds exactly. The only integers in the support of `Beta` have no estimate."""
    values = [1.0, 2.0, 4.0]
    if spec.cls is Bernoulli:
        values = [1.0, 1.0, 1.0]
    elif spec.cls is Beta:
        values = [0.0, 1.0, 1.0] if dtype.is_integer() else [0.25, 0.5, 0.75]
    sample = pl.DataFrame({"x": values})
    got = sample.select(pl.col("x").cast(dtype)).select(case.fit("x")).unnest("x").row(0)
    expected = sample.select(case.fit("x")).unnest("x").row(0)
    assert list(got) == _approx(expected, rel=case.rel)


@every_fit
@pytest.mark.parametrize("values", [[True, False], ["1", "2"], [date(2020, 1, 1)]], ids=["Boolean", "String", "Date"])
def test_a_non_numeric_column_raises(spec: DistSpec, case: FitCase, values: list[object]) -> None:  # noqa: ARG001
    with pytest.raises(pl.exceptions.ComputeError, match=r"'x' must be an? (numeric|integer) column"):
        pl.DataFrame({"x": values}).select(case.fit("x"))


def test_the_sample_does_not_share_the_memory_of_the_column() -> None:
    """Some polars versions compute `x - mean` in place, which would overwrite the column of the user."""
    frame = pl.DataFrame({"x": [1.0, 2.0, 4.0]})
    column, sample = frame["x"], frame.select(checked_float64("x"))["x"]
    assert sample.equals(column)
    assert not np.shares_memory(sample.to_numpy(), column.to_numpy())


@every_fit
def test_a_fit_leaves_its_input_alone(spec: DistSpec, case: FitCase) -> None:  # noqa: ARG001
    sample = case.sample * 50  # Polars computes in place on long columns only.
    frame = _frame(case, a=sample)
    frame.select(case.fit("x"))
    assert frame.equals(_frame(case, a=sample))


@every_fit
def test_the_estimate_builds_its_own_distribution(spec: DistSpec, case: FitCase) -> None:
    """Every group that has an answer is a valid parameterisation, and one with none scores as null."""
    groups = {"good": case.sample, **{f"bad{i}": bad for i, bad in enumerate(case.no_estimate)}}
    fitted = _frame(case, **groups).group_by("g").agg(case.fit("x").alias("fit")).unnest("fit")
    dist = spec.cls(**{param.name: param.name for param in spec.parameters})
    medians = dict(fitted.select("g", median=dist.median()).rows())
    assert [name for name, median in medians.items() if median is not None] == ["good"]


@every_plain_fit
def test_diagnostics_leave_the_parameters_alone(spec: DistSpec, case: FitCase) -> None:  # noqa: ARG001
    """Not bit for bit: on some polars versions, two calls of one `fit` can differ in the last digit of a mean."""
    groups = {"good": case.sample, **{f"bad{i}": bad for i, bad in enumerate(case.no_estimate)}}
    frame = _frame(case, **groups)
    plain = _estimates_by_group(frame, case.fit("x"))
    with_diagnostics = _estimates_by_group(frame, case.fit("x", diagnostics=True))
    for name, parameters in plain.items():
        assert list(with_diagnostics[name][: len(parameters)]) == _approx(parameters, rel=case.rel)


@every_plain_fit
def test_no_diagnostics_is_the_default(spec: DistSpec, case: FitCase) -> None:  # noqa: ARG001
    assert case.fit("x").meta.eq(case.fit("x", diagnostics=False))
    assert not case.fit("x").meta.eq(case.fit("x", diagnostics=True))


class _ChildOfNormal(Normal): ...


class _ChildOfGumbel(Gumbel): ...


@pytest.mark.parametrize(
    ("child", "parent"), [(_ChildOfNormal, Normal), (_ChildOfGumbel, Gumbel)], ids=["statistics", "whole-sample"]
)
def test_a_subclass_gives_the_diagnostics_of_its_parent(
    child: type[Normal | Gumbel], parent: type[Normal | Gumbel]
) -> None:
    x = [0.3, 1.7, -0.4, 2.2]
    expected = _fit_row(partial(parent.fit, diagnostics=True), x)
    assert list(_fit_row(partial(child.fit, diagnostics=True), x)) == _approx(expected, rel=1e-14)


@every_plain_fit
def test_the_log_likelihood_is_the_sum_of_the_log_densities_at_the_estimate(spec: DistSpec, case: FitCase) -> None:
    """Also on nearly constant values, where rounding could put one outside the support of its own estimate."""
    near = max(case.sample)
    nearly_constant = (near, math.nextafter(near, 0.0), near * (1 - 1e-15), near * (1 - 1e-9))
    for sample in (case.sample, nearly_constant) if spec.continuous else (case.sample,):
        *parameters, n_obs, log_likelihood = (
            _frame(case, a=sample).select(case.fit("x", diagnostics=True)).item().values()
        )
        assert n_obs == len(sample)
        if None in parameters:
            assert sample is nearly_constant
            assert log_likelihood is None
            continue
        densities = _frame(case, a=sample).select(log_density(spec.cls(*parameters), pl.col("x")))["x"]
        assert math.isfinite(log_likelihood)
        assert log_likelihood == pytest.approx(math.fsum(densities), rel=1e-14, abs=0.0)


# Facts of one distribution.


@either_engine
def test_many_groups_keep_their_own_estimates(engine: Engine) -> None:
    """Enough groups for an engine to split them between calls of the plugin."""
    groups = 20_000
    frame = pl.DataFrame({"g": range(groups)}).with_columns(x=pl.concat_list("g", pl.col("g") + 2)).explode("x")
    query = frame.lazy().group_by("g").agg(Normal.fit("x")).sort("g")
    got = collect_on(query, engine).unnest("x")
    assert got["mu"].to_list() == [g + 1.0 for g in range(groups)]
    assert got["sigma"].unique().to_list() == [1.0]


def test_a_probability_of_zero_is_an_estimate() -> None:
    frame = pl.DataFrame({"x": [0, 0]})
    assert frame.select(Bernoulli.fit("x")).unnest("x").row(0) == (0.0,)
    assert frame.select(Binomial.fit("x", 10)).unnest("x").row(0) == (10, 0.0)


def test_binomial_n() -> None:
    frame = pl.DataFrame({"x": [0, 4]})
    assert frame.select(Binomial.fit("x", n=np.int64(10))).unnest("x").row(0) == (10, 0.2)
    assert frame.select(Binomial.fit("x", 10)).unnest("x").schema["n"] == pl.UInt64
    assert frame.head(1).select(Binomial.fit("x", 0)).unnest("x").row(0) == (None, None)
    with pytest.raises(pl.exceptions.ComputeError, match="no maximum-likelihood estimate"):
        frame.head(1).select(Binomial.fit("x", 0, strict=True))

    with pytest.raises(pl.exceptions.ComputeError, match=r"integer in \[0, 3\]"):
        frame.select(Binomial.fit("x", 3))
    for n, message in ((-1, "n must be a non-negative integer, got -1"), (2**63, "n must be at most")):
        with pytest.raises(ValueError, match=message):
            Binomial.fit("x", n)
    for wrong in (10.0, True, None):
        with pytest.raises(TypeError, match="n should be an int or IntoExprColumn"):
            Binomial.fit("x", wrong)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]


def test_binomial_p_never_rounds_above_one() -> None:
    """The sum of these equal counts rounds to one ulp above their number times `n`."""
    count = 3_148_202_240_006_066_053
    frame = pl.DataFrame({"x": [count] * 3735})
    for n in (count, "x"):
        assert frame.select(Binomial.fit("x", n)).unnest("x").row(0) == (count, 1.0)


@either_engine
def test_binomial_p_is_one_where_every_trial_succeeds(engine: Engine) -> None:
    """`mean / 49` under `agg` is `49 * (1 / 49)`, one ulp below 1. Two groups, since one group divides exactly."""
    frame = pl.LazyFrame({"g": [0, 0, 1, 1], "x": [49] * 4})
    for n in (49, "x"):
        expr = Binomial.fit("x", n).alias("fit")
        for query in (frame.group_by("g").agg(expr), frame.select("g", expr.over("g"))):
            assert collect_on(query, engine).unnest("fit")["p"].unique().to_list() == [1.0]


def _trials_frame(**groups: Sequence[Trial]) -> pl.DataFrame:
    """One row per `(x, n)`, the groups interleaved as in `_frame`."""
    rows = [(i, name, x, n) for name, pairs in groups.items() for i, (x, n) in enumerate(pairs)]
    rows.sort(key=lambda row: row[0])
    schema = {"g": pl.String(), "x": pl.Float64(), "n": pl.Int64()}
    return pl.DataFrame([row[1:] for row in rows], schema=schema, orient="row")


def _fit_per_group(frame: pl.DataFrame, expr: pl.Expr, engine: Engine, *, window: bool) -> pl.DataFrame:
    query = frame.lazy()
    fit = expr.alias("fit")
    return collect_on(query.select("g", fit.over("g")) if window else query.group_by("g").agg(fit), engine)


@either_engine
@agg_or_over
def test_binomial_reads_n_per_group(engine: Engine, *, window: bool) -> None:
    groups: dict[str, tuple[list[Trial], Estimate]] = {
        "two rows": ([(7, 10), (9, 10)], (10, 0.8)),
        "one row": ([(2, 4)], (4, 0.5)),
        "null n": ([(1, None), (2, 3)], (3, 2 / 3)),
        "null x beside another n": ([(None, 5), (2, 4)], (4, 0.5)),
        "null n beside a value outside every support": ([(math.inf, None), (-1, None), (1, 2)], (2, 0.5)),
        "nan": ([(_NAN, 4), (1, 4)], (4, _NAN)),
        "no trials": ([(0, 0)], (None, None)),
        "no complete row": ([(None, 5), (2, None)], (None, None)),
    }
    frame = _trials_frame(**{name: pairs for name, (pairs, _) in groups.items()})
    got = _fit_per_group(frame, Binomial.fit("x", "n"), engine, window=window).unnest("fit")
    assert set(got["g"]) == set(groups)
    for name, n, p in got.rows():
        _, (expected_n, expected_p) = groups[name]
        assert n == expected_n, name
        assert p == (None if expected_p is None else pytest.approx(expected_p, rel=1e-15, abs=0.0, nan_ok=True)), name


@either_engine
@agg_or_over
def test_binomial_n_per_group_gives_the_result_of_one_call_per_group(engine: Engine, *, window: bool) -> None:
    rng = np.random.default_rng(0)
    trials = {f"{i}": int(n) for i, n in enumerate(rng.integers(1, 1000, size=50))}
    frame = _trials_frame(
        **{g: [(int(x), n) for x in rng.integers(0, n + 1, rng.integers(1, 40))] for g, n in trials.items()}
    )
    got = _fit_per_group(frame, Binomial.fit("x", "n"), engine, window=window).unnest("fit")
    expected = {
        g: frame.filter(pl.col("g") == g).select(Binomial.fit("x", n)).unnest("x").row(0) for g, n in trials.items()
    }
    assert set(got["g"]) == set(expected)
    for g, *estimate in got.rows():
        assert tuple(estimate) == expected[g]


@pytest.mark.parametrize("dtype", [pl.Int8(), pl.Int64(), pl.UInt8(), pl.UInt64()], ids=str)
def test_binomial_n_is_a_uint64_field_for_every_spelling(dtype: pl.DataType) -> None:
    frame = pl.DataFrame({"x": [7, 9], "n": [10, 10]}, schema_overrides={"n": dtype})
    for n in ("n", pl.col("n"), pl.col("n").max(), frame["n"]):
        got = frame.select(Binomial.fit("x", n))
        assert got.schema == frame.lazy().select(Binomial.fit("x", n)).collect_schema()
        assert got.unnest("x").schema == {"n": pl.UInt64(), "p": pl.Float64()}
        assert got.unnest("x").row(0) == (10, 0.8)


def test_binomial_n_keeps_every_digit() -> None:
    n = 2**64 - 1
    frame = pl.DataFrame({"x": [0], "n": [n]}, schema_overrides={"n": pl.UInt64()})
    assert frame.select(Binomial.fit("x", "n")).unnest("x").row(0) == (n, 0.0)


@pytest.mark.parametrize(
    ("bad", "dtype", "message"),
    [
        ([(1, 3), (2, 4)], pl.Int64(), "Binomial.fit: n must be constant within a group"),
        ([(1, 2**60), (2, 2**60 + 1)], pl.Int64(), "Binomial.fit: n must be constant within a group"),
        ([(0, -1)], pl.Int64(), "n must be a non-negative integer"),
        ([(None, -1)], pl.Int64(), "n must be a non-negative integer"),
        ([(5, 4)], pl.Int64(), r"Binomial.fit: every value must be an integer in \[0, n\]"),
        ([(1, 1)], pl.Float64(), "n must be an integer column"),
        ([(1, 1)], pl.String(), "n must be an integer column"),
        ([(1, 1)], pl.Boolean(), "n must be an integer column"),
    ],
    ids=["varying", "varying-past-2**53", "negative", "negative-beside-null", "above", "Float64", "String", "Boolean"],
)
@either_strict
@either_engine
@agg_or_over
def test_binomial_raises_on_a_bad_n_through_every_field(
    bad: list[Trial],
    dtype: pl.DataType,
    message: str,
    engine: Engine,
    *,
    strict: bool,
    window: bool,
) -> None:
    frame = _trials_frame(good=[(7, 10), (9, 10)], bad=bad).with_columns(pl.col("n").cast(dtype))
    fit = Binomial.fit("x", "n", strict=strict)
    for part in (fit, fit.struct.field("n"), fit.struct.field("p")):
        with pytest.raises(pl.exceptions.ComputeError, match=message):
            _fit_per_group(frame, part, engine, window=window)


@either_engine
def test_binomial_raises_on_a_negative_n_beside_a_null_without_groups(engine: Engine) -> None:
    """The streaming engine does not evaluate a `when` arm on the rows that its predicate drops."""
    query = _trials_frame(a=[(None, -1), (1, 5)]).lazy()
    fit = Binomial.fit("x", "n").alias("fit")
    for ungrouped in (query.select(fit), query.with_columns(fit)):
        with pytest.raises(pl.exceptions.ComputeError, match="n must be a non-negative integer"):
            collect_on(ungrouped, engine)


@either_engine
@agg_or_over
def test_binomial_strict_raises_on_a_group_with_no_trials(engine: Engine, *, window: bool) -> None:
    frame = _trials_frame(good=[(7, 10), (9, 10)], bad=[(0, 0)])
    with pytest.raises(pl.exceptions.ComputeError, match="no maximum-likelihood estimate"):
        _fit_per_group(frame, Binomial.fit("x", "n", strict=True), engine, window=window)


@either_engine
@either_strict
def test_binomial_n_on_a_frame_with_no_rows(engine: Engine, *, strict: bool) -> None:
    fit = Binomial.fit("x", "n", strict=strict)
    for window in (False, True):
        assert _fit_per_group(_trials_frame(), fit, engine, window=window).height == 0
    query = _trials_frame().lazy().select(fit)
    if strict:
        with pytest.raises(pl.exceptions.ComputeError, match="no maximum-likelihood estimate"):
            collect_on(query, engine)
    else:
        assert collect_on(query, engine).unnest("x").rows() == [(None, None)]


@either_engine
@agg_or_over
def test_binomial_with_a_filter_on_both_inputs(engine: Engine, *, window: bool) -> None:
    """Up to polars 1.31, an aggregate of a `when` over a filtered column mixes up the groups. Hence the many groups."""
    expected = {f"{n}": (n, 1 / n) for n in range(2, 30)}
    kept = {name: [(0, n), (2, n), (None, n + 1)] for name, (n, _) in expected.items()}
    leaked = {name: [(50, 3), (-1, 5)] for name in (*kept, "emptied")}
    frame = pl.concat(
        [
            _trials_frame(**leaked).with_columns(keep=pl.lit(value=False)),
            _trials_frame(**kept, nan=[(_NAN, 7)]).with_columns(keep=pl.lit(value=True)),
            _trials_frame(**leaked).with_columns(keep=pl.lit(value=False)),
        ]
    )
    fit = Binomial.fit(pl.col("x").filter("keep"), pl.col("n").filter("keep"))
    got = _fit_per_group(frame, fit, engine, window=window).unnest("fit")
    assert dict(got.filter(pl.col("p").is_not_nan()).select("g", pl.struct("n", "p")).rows()) == {
        name: {"n": n, "p": p} for name, (n, p) in expected.items()
    }
    assert set(got.filter(pl.col("p").is_nan())["g"]) == {"nan"}
    assert set(got.filter(pl.col("p").is_null()).rows()) == {("emptied", None, None)}

    one_above_n = frame.with_columns(x=pl.when(pl.col("g") == "9", pl.col("x") > 1).then(10.0).otherwise("x"))
    with pytest.raises(pl.exceptions.ComputeError, match="every value must be"):
        _fit_per_group(one_above_n, fit, engine, window=window)


@pytest.mark.parametrize(
    ("fit", "value", "expected"),
    [
        (ChiSquared.fit, 3.0, 3.946740703565799),
        (ChiSquared.fit, 1e-300, 0.0028948007503366302),
        (Chi.fit, 3.0, 9.981581666870564),
    ],
    ids=["ChiSquared", "ChiSquared-tiny", "Chi"],
)
def test_one_value_determines_the_degrees_of_freedom(fit: Fit, value: float, expected: float) -> None:
    """Oracled by a 40-digit `mpmath` solve."""
    dof = pl.DataFrame({"x": [value]}).select(fit("x", strict=True)).unnest("x").item()
    assert dof == pytest.approx(expected, rel=1e-13, abs=0.0)


@pytest.mark.parametrize("fit", [Gamma.fit, ChiSquared.fit, Beta.fit], ids=["Gamma", "ChiSquared", "Beta"])
def test_many_groups_give_the_estimates_of_few(fit: Fit) -> None:
    """Past 1024 groups the equations are solved in parallel."""
    x = np.random.default_rng(0).uniform(size=9000)
    x[0] = 0.0
    frame = pl.DataFrame({"g": np.arange(9000) // 3, "x": x})
    expr = fit("x").alias("fit")
    many = frame.group_by("g", maintain_order=True).agg(expr)
    few = [part.group_by("g", maintain_order=True).agg(expr) for part in frame.iter_slices(1500)]
    assert_series_equal(many["fit"], pl.concat(few)["fit"], check_exact=True)
    assert set(many["fit"][0].values()) == {None}


@either_strict
@pytest.mark.parametrize(
    "x",
    [[5.0, 6.0], [27.13550324531869, 27.13550324531869, 27.135503245318684, 27.135503245318695]],
    ids=["apart", "adjacent"],
)
def test_beta_names_the_support_where_every_value_is_above_it(x: list[float], *, strict: bool) -> None:
    """A solve that raised on the statistics of such a sample would hide this message."""
    with pytest.raises(pl.exceptions.ComputeError, match=r"Beta.fit: every value must be in \[0, 1\]"):
        pl.DataFrame({"x": x}).select(Beta.fit("x", strict=strict))


@either_engine
@pytest.mark.parametrize(
    ("fit", "value", "size"),
    [
        (Gamma.fit, 1.3964440549519452, 100_003),
        (InverseGamma.fit, 9.136280215049446, 3),
        (Beta.fit, 0.7, 7),
    ],
    ids=["Gamma", "InverseGamma", "Beta"],
)
def test_constant_data_whose_mean_rounds_has_no_estimate(fit: Fit, value: float, size: int, engine: Engine) -> None:
    """The mean of these copies is an ulp off on one engine or both, which leaves a positive spread."""
    frame = pl.LazyFrame({"g": 0, "x": [value] * size})
    got = collect_on(frame.group_by("g").agg(fit("x").alias("fit")), engine).unnest("fit")
    assert got.row(0) == (0, None, None)


@pytest.mark.parametrize("fit", [Gamma.fit, InverseGamma.fit, Beta.fit], ids=["Gamma", "InverseGamma", "Beta"])
def test_nearly_constant_data_reads_its_deviations_once(fit: Fit) -> None:
    """Two reads of one streaming mean can differ in the last digit, which a shape of `1e8` turns into `1e-8`. It
    depends on the sample and on the run, hence the many columns.
    """
    samples = 0.3 * np.random.default_rng(0).gamma(1e8, 1e-8, size=(1000, 200))
    query = pl.LazyFrame(samples).select(fit(pl.all()))
    expected, got = (collect_on(query, engine) for engine in ("in-memory", "streaming"))
    for name in expected.columns:
        assert got[name].item() == pytest.approx(expected[name].item(), rel=1e-12, abs=0.0)


@pytest.mark.parametrize("unit", [1e-200, 1e200])
@pytest.mark.parametrize("fit", [Gamma.fit, Weibull.fit], ids=["Gamma", "Weibull"])
def test_the_shape_does_not_depend_on_the_unit(fit: Fit, unit: float) -> None:
    frame = pl.DataFrame({"x": [1.5, 0.25, 3.0, 2.0]}).with_columns(scaled=pl.col("x") * unit)
    shape, scaled = (frame.select(fit(name)).unnest(name)["shape"].item() for name in ("x", "scaled"))
    assert scaled == pytest.approx(shape, rel=1e-13, abs=0.0)


@pytest.mark.parametrize(
    ("fit", "x"),
    [
        (Gamma.fit, [1e-200, 1e300]),
        (Gamma.fit, [1.7e308, 1.0e308]),
        (InverseGamma.fit, [5e-324, 1.0]),
        (Chi.fit, [1e200, 1e300]),
        (Beta.fit, [1e-320, 2e-320]),
    ],
    ids=[
        "gamma-ratio-underflows",
        "gamma-mean-overflows",
        "inversegamma-reciprocal-overflows",
        "chi-dof-overflows",
        "beta-b-overflows",
    ],
)
def test_a_solve_whose_steps_leave_float64_gives_null(fit: Fit, x: list[float]) -> None:
    fitted = pl.DataFrame({"x": x}).select(fit("x")).unnest("x")
    assert set(fitted.row(0)) == {None}


def test_statistics_of_no_sample_raise_instead_of_giving_null() -> None:
    """The one way to a solve that does not converge: an input whose reads differ, so that the statistics disagree."""
    equations = beta_equations(
        mean=pl.lit(0.45), complement_mean=pl.lit(0.86), gap=pl.lit(-1.16), complement_gap=pl.lit(0.61)
    )
    fit = fit_struct(Beta, pl.lit(0.5), equations, support="in [0, 1]", strict=False, diagnostics=False)
    with pytest.raises(pl.exceptions.ComputeError, match=r"Beta.fit: .*did not converge.*unseeded random input"):
        pl.select(fit)


def _fit_row(fit: Fit, x: Sequence[float]) -> tuple[Any, ...]:
    return pl.DataFrame({"x": x}, schema={"x": pl.Float64()}).select(fit("x")).unnest("x").row(0)


def test_weibull_is_gumbel_on_the_negated_logarithms() -> None:
    x = [1.5, 0.25, 3.0, 2.0, 0.75]
    loc, scale = _fit_row(Gumbel.fit, [-math.log(value) for value in x])
    assert _fit_row(Weibull.fit, x) == pytest.approx((1 / scale, math.exp(-loc)), rel=1e-13, abs=0.0)


def test_cauchy_needs_every_value_to_be_rarer_than_half() -> None:
    others = [k / 10 for k in range(1, 52)]
    assert None not in _fit_row(Cauchy.fit, [0.0] * 50 + others)
    assert _fit_row(Cauchy.fit, [0.0] * 50 + others[:50]) == (None, None)


@pytest.mark.parametrize("distance", [1e6, 1e8])
def test_cauchy_on_two_distant_halves_is_centred_between_them(distance: float) -> None:
    """By symmetry. The likelihood is nearly flat along an arc from one half to the other."""
    loc, scale = _fit_row(Cauchy.fit, [0.0, 1.0, distance, distance + 1])
    assert loc == pytest.approx((distance + 1) / 2, rel=1e-8, abs=0.0)
    assert scale == pytest.approx(distance / 2, rel=1e-8, abs=0.0)


def test_students_t_on_two_distant_halves_has_no_estimate() -> None:
    x = [0.1, -1.0, -2.7, 10000001.2, 10000002.1, 9999999.4]
    assert _fit_row(StudentsT.fit, x) == (None, None, None)


@pytest.mark.parametrize("fit", [Cauchy.fit, StudentsT.fit])
def test_a_spread_past_float64_gives_null(fit: Fit) -> None:
    assert set(_fit_row(fit, [-1.1e308, -1e308, 1e308, 1.1e308])) == {None}


@pytest.mark.parametrize("outlier", [1e30, 1e129])
def test_cauchy_does_not_move_with_a_distant_outlier(outlier: float) -> None:
    x = [1.0, 2.0, 3.0, 4.5, 7.0]
    near = _fit_row(Cauchy.fit, [*x, 1e20])
    assert _fit_row(Cauchy.fit, [*x, outlier]) == pytest.approx(near, rel=1e-12, abs=0.0)
    assert _fit_row(StudentsT.fit, [*x, outlier])[0] is None


def test_negative_binomial_does_not_read_rounding_as_variance() -> None:
    """The sum of these values leaves the exact integers, and their mean rounds."""
    assert _fit_row(NegativeBinomial.fit, [1e300] * 7) == (None, None)
    assert _fit_row(NegativeBinomial.fit, [1e19, 1e19 + 2048, 1e19 + 4096]) == (None, None)


def test_students_t_accepts_a_value_that_is_half_of_the_group() -> None:
    x = [0.0] * 5 + [1.0, 1.1, 0.9, 1.2, 4.0]
    assert None not in _fit_row(StudentsT.fit, x)
    assert _fit_row(StudentsT.fit, [*x, 0.0]) == (None, None, None)


@pytest.mark.parametrize(
    "x",
    [[-13.0, 0.2, 0.5, 135.1], [-2.6, -0.6, -0.2, 0.0, 1.2]],
    ids=["unbounded-below-one", "worse-local-maximum"],
)
def test_students_t_has_no_estimate_where_the_normal_limit_is_the_best(x: list[float]) -> None:
    """The first sample has no local maximum. The second has one near `dof = 1.3`, less likely than the normal limit."""
    assert _fit_row(StudentsT.fit, x) == (None, None, None)


def test_students_t_does_not_raise_where_an_outlier_leaves_a_flat_likelihood() -> None:
    """At `dof = 4` the outlier alone nearly solves the equation for `scale`, so the last Newton steps are rounding."""
    assert _fit_row(StudentsT.fit, [-6.7, -0.2, -24.6, 1391509014.3, -1.1]) == (None, None, None)


@pytest.mark.parametrize(
    "x",
    [
        [0.0, 0.1 + 0.2 - 0.3, 0.3 - 0.2 - 0.1, 1.1e-16, 1.0, 2.0, 3.0, 4.0, 40.0],
        [0.0, 2.0**-53, -3.5, -4.0],
        [4.999999999999999, 5.000000000000003, 10.009217977137775, 11.096090392027133],
    ],
    ids=["nine", "half", "away-from-zero"],
)
def test_students_t_does_not_raise_on_values_that_differ_by_rounding(x: list[float]) -> None:
    """Next to the other values they are a tie, around which the likelihood has no bound."""
    assert _fit_row(StudentsT.fit, x) == (None, None, None)


@pytest.mark.parametrize(
    ("fit", "x"),
    [(Cauchy.fit, [0.0, 0.5, 0.75, 4.0, 5.0]), (StudentsT.fit, [-2.0, -0.25, 0.0, 0.75, 9.0])],
    ids=["Cauchy", "StudentsT"],
)
def test_a_location_and_scale_move_with_the_sample(fit: Fit, x: list[float]) -> None:
    """The values are exact after the shift, and `loc` is compared on the scale of the spread."""
    *dof, loc, scale = _fit_row(fit, x)
    assert scale is not None
    shifted = _fit_row(fit, [value + 1e6 for value in x])
    assert shifted[-2] == pytest.approx(loc + 1e6, rel=0.0, abs=1e-9)
    assert (*shifted[:-2], shifted[-1]) == pytest.approx((*dof, scale), rel=1e-12, abs=0.0)
    for unit in (1e-200, 1e200):
        scaled = _fit_row(fit, [value * unit for value in x])
        assert scaled == pytest.approx((*dof, loc * unit, scale * unit), rel=1e-12, abs=0.0)


def _best_mode(x: Sequence[float]) -> float:
    """The lowest of the most likely modes, by solving for both ends at each of them.

    At the best ends `a` and `b`, the derivative of each side's sum is `n / (b - a)`. Replacing the two ends in turn by
    their solution at the last width never lowers the likelihood.
    """
    values = np.sort(np.asarray(x, dtype=float))
    size, low, high = len(values), values[0], values[-1]

    def reach(distances: NDArray[np.float64], to_mode: float, pull: float) -> float:
        if not len(distances):
            return 0.0
        lo, hi = 1e-12, len(distances) / pull
        for _ in range(100):
            middle = math.sqrt(lo * hi)
            derivative = np.sum(1 / (middle + distances) - 1 / (middle + to_mode))
            lo, hi = (middle, hi) if derivative > pull else (lo, middle)
        return lo

    def likelihood(mode: float) -> float:
        left, right = values[values < mode] - low, high - values[values > mode]
        width, below, above = high - low, 0.0, 0.0
        for _ in range(300):
            below, above = reach(left, mode - low, size / width), reach(right, high - mode, size / width)
            previous, width = width, high - low + below + above
            if abs(width - previous) < 1e-12 * width:
                break
        sides = np.log((left + below) / (mode - low + below)).sum() if len(left) else 0.0
        sides += np.log((right + above) / (high - mode + above)).sum() if len(right) else 0.0
        return float(sides - size * math.log(width))

    modes = np.unique(values)
    scores = [likelihood(mode) for mode in modes]
    return next(float(mode) for mode, score in zip(modes, scores, strict=True) if score > max(scores) - 1e-9)


@pytest.mark.parametrize("seed", range(6))
def test_triangular_mode_is_the_best_of_every_mode(seed: int) -> None:
    rng = np.random.default_rng(seed)
    for size in (3, 5, 12, 40):
        for x in (rng.uniform(size=size), rng.normal(size=size).round(1), rng.triangular(0, 0.2, 1, size=size)):
            if x.min() < x.max():
                assert _fit_row(Triangular.fit, x.tolist())[1] == _best_mode(x.tolist())


@pytest.mark.parametrize(
    ("x", "expected"),
    [([0.0, 1.0], (0.0, 0.0, 1.5)), ([-1.0, 0.0], (-1.0, -1.0, 0.5))],
    ids=["above-zero", "below-zero"],
)
def test_triangular_on_two_values_takes_the_lower_one_as_its_mode(
    x: list[float], expected: tuple[float, float, float]
) -> None:
    assert _fit_row(Triangular.fit, x) == pytest.approx(expected, rel=1e-14, abs=0.0)


@pytest.mark.parametrize(
    "half", [[0.5, 2.0], [0.25, 0.75, 3.0], [0.1, 0.4, 0.5, 1.5], [0.1, 0.2, 0.9, 1.0, 1.1]], ids=len
)
def test_triangular_takes_the_lower_of_two_modes_that_tie(half: list[float]) -> None:
    """The mirror image of each mode is as likely, and rounding alone would decide."""
    x = [*half, *(-value for value in half)]
    low, mode, high = _fit_row(Triangular.fit, x)
    assert mode == _best_mode(x) < 0
    mirrored = _fit_row(Triangular.fit, [-value for value in x])
    assert mirrored == (low, mode, high)


def test_triangular_takes_the_lower_mode_of_a_large_symmetric_sample() -> None:
    """On this one, the rounding of a plain sum of logarithms is larger than the tolerance of a tie."""
    half = np.random.default_rng(9).uniform(size=5_000)
    assert _fit_row(Triangular.fit, [*half, *-half])[1] < 0


@pytest.mark.parametrize(
    ("x", "expected"),
    [
        ([0.0, 5e-324, 1.0], (0.0, 0.0, 4 / 3)),
        ([0.0, 1e-200, 1e200], (0.0, 0.0, 4e200 / 3)),
        ([-1e200, -1e-200, 0.0], (-4e200 / 3, -1e-200, 0.0)),
    ],
    ids=["subnormal", "small", "negative"],
)
def test_triangular_takes_a_value_too_close_to_an_end_as_that_end(
    x: list[float], expected: tuple[float, float, float]
) -> None:
    assert _fit_row(Triangular.fit, x) == pytest.approx(expected, rel=1e-14, abs=0.0)


def test_triangular_keeps_every_value_inside_an_end_that_rounds_onto_the_sample() -> None:
    step = math.ulp(1.0)
    for steps in itertools.combinations_with_replacement(range(4), 4):
        x = [1.0 + k * step for k in steps]
        log_likelihood = _fit_row(partial(Triangular.fit, diagnostics=True), x)[-1]
        assert log_likelihood is None if len(set(steps)) == 1 else math.isfinite(log_likelihood), steps


def test_triangular_accepts_ties_at_both_ends() -> None:
    low, mode, high = _fit_row(Triangular.fit, [0.0, 0.0, 1.0, 2.0, 2.0])
    assert low == mode == 0.0
    assert pl.select(Triangular(low, mode, high).pdf(1.0)).item() > 0


def test_discrete_uniform_answers_int64_and_accepts_one_value() -> None:
    frame = pl.DataFrame({"x": [4]}, schema={"x": pl.Int8()})
    got = frame.select(DiscreteUniform.fit("x", strict=True)).unnest("x")
    assert got.row(0) == (4, 4)
    assert got.dtypes == [pl.Int64, pl.Int64]


@pytest.mark.parametrize(
    ("low", "high", "fits"),
    [
        (-1, 2**63 - 3, True),
        (-1, 2**63 - 2, False),
        (0, 2**63 - 2, True),
        (0, 2**63 - 1, False),
        (1, 2**63 - 1, True),
        (-(2**63), -2, True),
        (-(2**63), -1, False),
    ],
)
def test_discrete_uniform_answers_exactly_where_the_constructor_accepts(low: int, high: int, *, fits: bool) -> None:
    got = pl.DataFrame({"x": [low, high]}).select(DiscreteUniform.fit("x")).unnest("x")
    assert got.row(0) == ((low, high) if fits else (None, None))

    size = DiscreteUniform(min=low, max=high).support_size
    if fits:
        pl.select(size)
    else:
        with pytest.raises(pl.exceptions.ComputeError):
            pl.select(size)


@pytest.mark.parametrize("dtype", [pl.Float64(), pl.Float32(), pl.Decimal(10, 2)], ids=str)
def test_discrete_uniform_refuses_a_non_integer_dtype(dtype: pl.DataType) -> None:
    with pytest.raises(pl.exceptions.ComputeError, match="'x' must be an integer column"):
        pl.DataFrame({"x": [1, 2]}).select(pl.col("x").cast(dtype)).select(DiscreteUniform.fit("x"))


@either_engine
@either_strict
def test_discrete_uniform_refuses_a_value_outside_int64_through_every_field(engine: Engine, *, strict: bool) -> None:
    frame = pl.LazyFrame({"g": [0, 1], "x": [1, 2**63]}, schema={"g": pl.Int64(), "x": pl.UInt64()})
    expr = DiscreteUniform.fit("x", strict=strict)
    for part in (expr, expr.struct.field("min"), expr.struct.field("max")):
        for query in (frame.group_by("g").agg(part.alias("fit")), frame.select(part.over("g").alias("fit"))):
            with pytest.raises(pl.exceptions.ComputeError, match="'x' must hold integers that fit in i64"):
                collect_on(query, engine)


# Fixed parameters.

_EITHER_CAN_BE_FIXED = {
    spec.cls.__name__: (
        spec.cls,
        {name: value for case in spec.fixed_fits for name, value in _fixed_parameters(case.fit).items()},
    )
    for spec in ALL_SPECS
    if len(spec.parameters) == len(spec.fixed_fits) == 2  # noqa: PLR2004
}
"""The classes whose parameters can each be fixed, with a valid value for both."""


def _untyped_fit(cls: type[Any], **fixed: object) -> pl.Expr:
    """`cls.fit` with keywords that a type checker refuses."""
    expr: pl.Expr = cls.fit("x", **fixed)
    return expr


@pytest.mark.parametrize("name", _EITHER_CAN_BE_FIXED)
def test_fixing_every_parameter_raises(name: str) -> None:
    cls, values = _EITHER_CAN_BE_FIXED[name]
    with pytest.raises(ValueError, match=f"{name}.fit: every parameter is fixed"):
        _untyped_fit(cls, **values)
    assert _untyped_fit(cls, **dict.fromkeys(values)).meta.eq(_untyped_fit(cls))


_SAMPLE_ABOVE_ONE_DOF = (0.1, -0.2, 0.3, 6.0, 0.5, -2.0, 0.8, 1.0, -1.0, -0.6)
"""Whose free `StudentsT` fit has a `dof` that can be fixed alone."""

_FIXED_FITS = {
    name: (spec, case)
    for name, (spec, case) in _PLAIN_FITS.items()
    if _fixed_parameters(case.fit) and spec.cls is not Binomial
}
every_fixed_fit = pytest.mark.parametrize(("spec", "case"), _FIXED_FITS.values(), ids=_FIXED_FITS)


@every_fixed_fit
def test_a_fixed_parameter_comes_back_as_given(spec: DistSpec, case: FitCase) -> None:
    fields = dict(zip(_field_names(spec, case), _estimate(case, case.sample), strict=True))
    fixed = _fixed_parameters(case.fit)
    assert {name: fields[name] for name in fixed} == fixed


@every_fixed_fit
def test_a_fixed_value_that_is_not_a_number_raises(spec: DistSpec, case: FitCase) -> None:
    fixed = _fixed_parameters(case.fit)
    for name in fixed:
        for wrong in (True, "x", pl.col("x"), pl.Series([1.0]), 1 + 0j):
            with pytest.raises(TypeError, match=f"{name} should be an? .*, found"):
                _untyped_fit(spec.cls, **{**fixed, name: wrong})


def _is_valid(spec: DistSpec, **parameters: float) -> bool:
    """Whether the constructor accepts the parameters, which it can say only once polars evaluates it."""
    try:
        pl.select(spec.cls(**parameters).log_likelihood(0.5))
    except (pl.exceptions.ComputeError, ValueError):
        return False
    return True


@every_fixed_fit
def test_a_fixed_value_is_accepted_where_the_constructor_accepts_it(spec: DistSpec, case: FitCase) -> None:
    fixed = _fixed_parameters(case.fit)
    for param in (param for param in spec.parameters if param.name in fixed):
        others = {other.name: 1.0 for other in spec.parameters if other is not param}
        refused = (-(2**63) - 1, 2**63) if param.integer else (_NAN, math.inf, -math.inf)
        for value in refused if param.paired else (*refused, 0.0, -1.0, 2.0):
            keywords = {**fixed, param.name: value}
            if value not in refused and _is_valid(spec, **{**others, param.name: value}):
                _untyped_fit(spec.cls, **keywords)
            else:
                with pytest.raises(ValueError, match=f"{param.name} must be .*, got "):
                    _untyped_fit(spec.cls, **keywords)


def test_a_fixed_value_names_its_rule() -> None:
    with pytest.raises(ValueError, match=r"sigma must be finite and strictly positive, got -1\.0"):
        Normal.fit("x", sigma=-1)
    with pytest.raises(ValueError, match="mu must be finite, got inf"):
        Normal.fit("x", mu=math.inf)
    with pytest.raises(TypeError, match="min should be an int, found <class 'float'>"):
        _untyped_fit(DiscreteUniform, min=1.0)


@pytest.mark.parametrize("two", [2, 2.0, np.float32(2), np.int64(2)], ids=lambda two: type(two).__name__)
def test_a_fixed_value_can_be_any_real_number(two: float) -> None:
    got = pl.DataFrame({"x": [1.0]}).select(Normal.fit("x", mu=two)).unnest("x")
    assert got.row(0) == (2.0, 1.0)
    assert got.dtypes == [pl.Float64, pl.Float64]


def test_a_parameter_that_cannot_be_fixed_raises() -> None:
    for cls, name in (
        (Gamma, "scale"),
        (Exponential, "rate"),
        (Triangular, "mode"),
        (Cauchy, "scale"),
        (StudentsT, "scale"),
    ):
        with pytest.raises(TypeError, match=f"unexpected keyword argument '{name}'"):
            _untyped_fit(cls, **{name: 1.0})


def test_one_value_is_enough_beside_a_fixed_parameter() -> None:
    fit = partial(Normal.fit, mu=2.0)
    assert _fit_row(fit, [1.0]) == (2.0, 1.0)
    assert _fit_row(fit, [1.0, _NAN]) == (2.0, pytest.approx(_NAN, nan_ok=True))
    assert _fit_row(fit, [2.0]) == (None, None)
    assert _fit_row(partial(Normal.fit, sigma=3.0), [2.0, 2.0]) == (2.0, 3.0)
    assert _fit_row(partial(NegativeBinomial.fit, r=3.0), [0.0, 0.0]) == (3.0, 1.0)


@either_strict
@pytest.mark.parametrize(
    ("fit", "x", "support"),
    [
        (partial(Pareto.fit, scale=3.0), [2.0, 5.0], "finite and at least 3.0"),
        (partial(Uniform.fit, min=3.0), [2.0, 5.0], "finite and at least 3.0"),
        (partial(Uniform.fit, max=3.0), [2.0, 5.0], "finite and at most 3.0"),
        (partial(DiscreteUniform.fit, min=3), [2, 5], "an integer that fits in Int64 and is at least 3"),
        (partial(DiscreteUniform.fit, max=3), [2, 5], "an integer that fits in Int64 and is at most 3"),
    ],
    ids=["pareto-scale", "uniform-min", "uniform-max", "discreteuniform-min", "discreteuniform-max"],
)
def test_a_value_past_a_fixed_bound_raises_with_the_bound(
    fit: Fit, x: list[float], support: str, *, strict: bool
) -> None:
    frame = pl.DataFrame({"g": [0, 0], "x": x})
    expr = fit("x", strict=strict)
    with pytest.raises(pl.exceptions.ComputeError, match=f"every value must be {support}"):
        frame.group_by("g").agg(expr)
    with pytest.raises(pl.exceptions.ComputeError, match=f"every value must be {support}"):
        frame.select(expr.over("g"))


@pytest.mark.parametrize(
    ("fit", "x"),
    [(partial(Uniform.fit, min=-1.7e308), [1.7e308]), (partial(Uniform.fit, max=1.7e308), [-1.7e308])],
    ids=["min", "max"],
)
def test_a_width_past_float64_has_no_estimate_beside_a_fixed_bound(fit: Fit, x: list[float]) -> None:
    assert _fit_row(fit, x) == (None, None)


def test_a_zero_counts_where_the_fixed_shape_gives_it_a_density() -> None:
    x = [0.0, 1.0, 2.0]
    for cls in (Gamma, Weibull):
        assert _fit_row(partial(cls.fit, shape=1.0), x) == (1.0, 1.0)
        assert _fit_row(partial(cls.fit, shape=2.0), x) == (None, None)
        assert _fit_row(partial(cls.fit, shape=0.5), x) == (None, None)
        assert _fit_row(partial(cls.fit, shape=1.0), [0.0, 0.0]) == (None, None)


def test_a_discrete_uniform_with_a_fixed_bound_stays_int64() -> None:
    frame = pl.DataFrame({"x": [4, 2]})
    for expr, expected in (
        (DiscreteUniform.fit("x", min=-1), (-1, 4)),
        (DiscreteUniform.fit("x", max=np.int64(9)), (2, 9)),
        (DiscreteUniform.fit("x", min=2), (2, 4)),
    ):
        got = frame.select(expr).unnest("x")
        assert got.row(0) == expected
        assert got.dtypes == [pl.Int64, pl.Int64]


@every_fixed_fit
def test_fixing_a_parameter_at_its_estimate_gives_back_the_others(spec: DistSpec, case: FitCase) -> None:
    """The maximum over some parameters, with the others at the joint maximum, is the joint maximum."""
    sample = _SAMPLE_ABOVE_ONE_DOF if spec.cls is StudentsT else case.sample
    free = dict(zip(_field_names(spec, case), _estimate(spec.fit, sample), strict=True))
    cls: Any = spec.cls
    fit = partial(cls.fit, **{name: free[name] for name in _fixed_parameters(case.fit)})
    assert _estimate(replace(case, fit=fit), sample) == pytest.approx(tuple(free.values()), rel=1e-10, abs=0.0)


def test_a_shape_of_one_is_an_exponential() -> None:
    x = [1.5, 0.25, 3.0, 2.0, 0.0]
    (rate,) = _fit_row(Exponential.fit, x)
    assert _fit_row(partial(Gamma.fit, shape=1), x) == (1.0, rate)
    assert _fit_row(partial(Weibull.fit, shape=1), x) == pytest.approx((1.0, 1 / rate), rel=1e-15, abs=0.0)


@pytest.mark.parametrize(
    ("fit", "x", "expected"),
    [
        (partial(Weibull.fit, shape=2.0), [3e200, 4e200], (2.0, math.sqrt(12.5) * 1e200)),
        (partial(Weibull.fit, shape=200.0), [1e-200, 2e-200], (200.0, 2e-200 * 0.5 ** (1 / 200))),
        (partial(Gumbel.fit, scale=1.0), [-1e4, 1e4], (-1e4 + math.log(2), 1.0)),
        (partial(Gumbel.fit, scale=1.0), [1e4, 1e4], (1e4, 1.0)),
        (partial(Pareto.fit, scale=1e-300), [1e300, 1e300], (1e-300, 1 / (600 * math.log(10)))),
    ],
    ids=["weibull-large", "weibull-small", "gumbel-far-below-zero", "gumbel-constant", "pareto-ratio-past-float64"],
)
def test_a_closed_form_keeps_its_digits_at_extreme_scales(
    fit: Fit, x: list[float], expected: tuple[float, float]
) -> None:
    assert _fit_row(fit, x) == pytest.approx(expected, rel=1e-14, abs=0.0)


def test_weibull_counts_a_value_whose_ratio_to_the_largest_underflows() -> None:
    """At a small shape such a value still moves the scale. Oracled by `mpmath`."""
    got = _fit_row(partial(Weibull.fit, shape=2**-7), [1e-200, 1e200])
    assert got == pytest.approx((2**-7, 3.2346799904580487e161), rel=1e-13, abs=0.0)


_SPREAD = [(37 * i % 200 + 0.5) / 200 for i in range(200)]
"""Evenly spaced in `(0, 1)`, out of order."""
_POSITIVE = ([3.0], [1.5, 0.25, 3.0, 2.0, 7.0], [-math.log(u) for u in _SPREAD])
_UNIT = ([0.3], [0.5, 0.25, 0.75, 0.625, 0.9], _SPREAD)
_COUNTS = ([3.0], [1.0, 9.0, 0.0, 14.0, 5.0], [float(i * i % 23) for i in range(200)])
_REAL = (*_POSITIVE[:2], [math.tan(3 * (u - 0.5)) for u in _SPREAD])

_SOLVED: dict[str, tuple[Fit, Sequence[list[float]], tuple[float, ...]]] = {
    "gamma-rate": (
        partial(Gamma.fit, rate=2.0),
        _POSITIVE,
        (6.493076929661615, 3.9593556585234073, 1.5900043393160699),
    ),
    "inversegamma-scale": (
        partial(InverseGamma.fit, scale=2.0),
        _POSITIVE,
        (1.1128670557851075, 1.6184644089875717, 4.045190895321895),
    ),
    "weibull-scale": (
        partial(Weibull.fit, scale=2.0),
        _POSITIVE,
        (1.9889898738739042, 0.9801450510533053, 0.9108105492617359),
    ),
    "gumbel-loc": (
        partial(Gumbel.fit, loc=0.5),
        _POSITIVE,
        (1.8518841083792377, 1.8810287316190395, 0.6044604239709461),
    ),
    "beta-b": (partial(Beta.fit, b=3.0), _UNIT, (1.7457788507742822, 4.226849234016366, 2.2191791929370757)),
    "beta-a": (partial(Beta.fit, a=2.0), _UNIT, (5.151581906543891, 1.4012363808930373, 1.621320768038941)),
    "negativebinomial-p": (
        partial(NegativeBinomial.fit, p=0.25),
        (*_COUNTS, [1e6 + 1e3 * k for k in range(-4, 6)]),
        (1.4519011227735508, 1.6595319577438168, 2.5746341672412374, 333499.46926136664),
    ),
    "cauchy-loc": (partial(Cauchy.fit, loc=0.5), _REAL, (2.5, 1.5200544557553837, 1.026779319891662)),
    "studentst-dof-loc": (
        partial(StudentsT.fit, dof=4.0, loc=0.5),
        _REAL,
        (2.5, 2.385676417506954, 1.7174653434948388),
    ),
}


@pytest.mark.parametrize("name", _SOLVED)
def test_a_solve_beside_a_fixed_parameter_is_exact(name: str) -> None:
    """Oracled by 50-digit `mpmath` solves."""
    fit, samples, expected = _SOLVED[name]
    fixed = set(_fixed_parameters(fit).values())
    got = [value for x in samples for value in _fit_row(fit, x) if value not in fixed]
    assert got == pytest.approx(expected, rel=1e-13, abs=0.0)


def test_a_value_above_half_has_an_estimate_only_beside_a_fixed_dof() -> None:
    """The likelihood of this sample has a local maximum, so only the rule refuses it."""
    x = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -1.8, -2.0, -2.1, -4.3]
    assert _fit_row(StudentsT.fit, x) == (None, None, None)
    assert None not in _fit_row(partial(StudentsT.fit, dof=4.0), x)


@pytest.mark.parametrize(
    ("dof", "x", "expected"),
    [
        (4.0, _REAL[1], (2.213423910176166, 1.71981738987907)),
        (4.0, [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, -2.0, 3.0, 0.5], (0.14243815907585633, 0.6519635448767493)),
        (1e5, _REAL[1], (2.749977818286651, 2.30215423068278)),
    ],
    ids=["spread", "one-value-above-half", "next-to-normal"],
)
def test_a_students_t_at_a_fixed_dof_is_exact(dof: float, x: list[float], expected: tuple[float, float]) -> None:
    """Oracled by 50-digit `mpmath` solves."""
    assert _fit_row(partial(StudentsT.fit, dof=dof), x) == pytest.approx((dof, *expected), rel=1e-13, abs=0.0)


@pytest.mark.parametrize(
    ("other", "x", "expected"),
    [
        (1e-3, 7.112892178361986e-218, 1e-3),
        (1e10, 0.4999999999875, 1e10),
        (1e5, 0.9999900000999985, 9999999999.999453),
        (21.5, 1 - 2**-53, 1.936547839769313e17),
    ],
    ids=["small", "large", "larger-than-the-other", "next-to-one"],
)
def test_beta_solves_for_shapes_far_from_one(other: float, x: float, expected: float) -> None:
    """The last one equals the upper end of its bracket to rounding. Oracled by `mpmath`."""
    assert _fit_row(partial(Beta.fit, b=other), [x]) == pytest.approx((expected, other), rel=3e-14, abs=0.0)


def test_beta_solves_for_b_next_to_zero() -> None:
    """`1 - x` would lose the digits of `x`. Oracled by `mpmath`."""
    got = _fit_row(partial(Beta.fit, a=0.01), [1.000000000049e-12])
    assert got == pytest.approx((0.01, 1e10), rel=3e-14, abs=0.0)


def test_beta_with_a_shape_of_one_is_a_power() -> None:
    x = [0.5, 0.25, 0.75, 1.0]
    expected = -len(x) / math.fsum(map(math.log, x))
    assert _fit_row(partial(Beta.fit, b=1.0), x) == pytest.approx((expected, 1.0), rel=1e-14, abs=0.0)
    mirrored = [1 - value for value in x]
    assert _fit_row(partial(Beta.fit, a=1.0), mirrored) == pytest.approx((1.0, expected), rel=1e-14, abs=0.0)


def test_beta_counts_an_end_only_beside_a_shape_of_one() -> None:
    fit: Any = Beta.fit
    for end, free, fixed in ((1.0, "a", "b"), (0.0, "b", "a")):
        x = [end, 0.5]
        assert _fit_row(partial(fit, **{fixed: 1.0}), x) != (None, None)
        assert _fit_row(partial(fit, **{fixed: 1.0}), [end]) == (None, None)
        for shape in (0.5, 2.0):
            assert _fit_row(partial(fit, **{fixed: shape}), x) == (None, None)
        assert _fit_row(partial(fit, **{free: 1.0}), x) == (None, None)


def test_beta_swaps_its_shapes_on_the_complement() -> None:
    x = [0.5, 0.25, 0.75, 0.625]
    b, a = _fit_row(partial(Beta.fit, b=3.0), [1 - value for value in x])
    assert _fit_row(partial(Beta.fit, a=3.0), x) == pytest.approx((a, b), rel=1e-14, abs=0.0)


def test_inverse_gamma_is_gamma_on_the_reciprocals_beside_a_fixed_parameter() -> None:
    x = [0.5, 0.25, 4.0, 2.0]
    got = _fit_row(partial(InverseGamma.fit, scale=3.0), x)
    assert got == pytest.approx(_fit_row(partial(Gamma.fit, rate=3.0), [1 / value for value in x]), rel=1e-14, abs=0.0)


def test_weibull_is_gumbel_on_the_negated_logarithms_beside_a_fixed_parameter() -> None:
    x = [1.5, 0.25, 3.0, 2.0, 0.75]
    _, scale = _fit_row(partial(Gumbel.fit, loc=0.0), [-math.log(value / 3.0) for value in x])
    assert _fit_row(partial(Weibull.fit, scale=3.0), x) == pytest.approx((1 / scale, 3.0), rel=1e-14, abs=0.0)


def test_weibull_solves_where_the_ratio_to_the_scale_leaves_float64() -> None:
    """Oracled by `mpmath`."""
    got = _fit_row(partial(Weibull.fit, scale=1e-300), [1e300, 2e300])
    assert got == pytest.approx((0.0005835931221522893, 1e-300), rel=1e-14, abs=0.0)


@pytest.mark.parametrize("size", [3, 5, 200])
def test_one_degree_of_freedom_is_a_cauchy(size: int) -> None:
    x = [math.tan(3 * (u - 0.5)) + 0.25 for u in _SPREAD[:size]]
    at_the_origin: dict[str, Any] = {"loc": 0.0}
    for fixed in ({}, at_the_origin):
        cauchy = _fit_row(partial(Cauchy.fit, **fixed), x)
        got = _fit_row(partial(StudentsT.fit, dof=1.0, **fixed), x)
        assert got == pytest.approx((1.0, *cauchy), rel=1e-13, abs=0.0)


@pytest.mark.parametrize(("dof", "rel"), [(1e6, 1e-5), (1e10, 1e-9), (1e16, 1e-14), (1e300, 1e-14)])
def test_many_degrees_of_freedom_are_a_normal(dof: float, rel: float) -> None:
    x = _REAL[1]
    mu, sigma = _fit_row(Normal.fit, x)
    assert _fit_row(partial(StudentsT.fit, dof=dof), x) == pytest.approx((dof, mu, sigma), rel=rel, abs=0.0)
    _, scale = _fit_row(partial(Normal.fit, mu=0.5), x)
    got = _fit_row(partial(StudentsT.fit, dof=dof, loc=0.5), x)
    assert got == pytest.approx((dof, 0.5, scale), rel=rel, abs=0.0)


@pytest.mark.parametrize(
    ("fit", "dof"),
    [
        (partial(Cauchy.fit, loc=0.0), 1),
        (partial(StudentsT.fit, dof=1, loc=0.0), 1),
        (partial(StudentsT.fit, dof=3), 3),
        (partial(StudentsT.fit, dof=3, loc=0.0), 3),
        (partial(StudentsT.fit, dof=0.25, loc=0.0), 0.25),
    ],
    ids=["cauchy-loc", "studentst-1-loc", "studentst-3", "studentst-3-loc", "studentst-quarter-loc"],
)
def test_the_scale_collapses_from_the_share_of_one_value(fit: Fit, dof: float) -> None:
    """The limit is a share of `dof / (dof + 1)`."""
    size = 20
    limit = round(size * dof / (dof + 1))
    others = [(-1.0) ** k * (1.0 + 0.1 * k) for k in range(size)]
    at_the_limit = [0.0] * limit + others[: size - limit]
    below = [0.0] * (limit - 1) + others[: size - limit + 1]
    assert set(_fit_row(fit, at_the_limit)) == {None}
    *_, scale = _fit_row(fit, below)
    assert scale > 0


@pytest.mark.parametrize("gap", [1e-3, 1e-20, 1e-300])
def test_the_scale_is_exact_where_the_share_next_to_loc_is_at_the_limit(gap: float) -> None:
    """All that determines the scale is then how far each value is from its limit, near or far."""
    _, scale = _fit_row(partial(Cauchy.fit, loc=0.0), [gap, 1.0])
    assert scale == pytest.approx(math.sqrt(gap), rel=1e-13, abs=0.0)
    *_, scale = _fit_row(partial(StudentsT.fit, dof=3, loc=0.0), [gap, -gap, gap, 1.0])
    assert scale == pytest.approx(math.sqrt(gap * (gap + math.sqrt(gap**2 + 3)) / 3), rel=1e-13, abs=0.0)


@pytest.mark.parametrize(
    ("fit", "x"),
    [
        (partial(Beta.fit, b=1e300), [1 - 2**-53]),
        (partial(Gamma.fit, rate=1e308), [1e308]),
        (partial(NegativeBinomial.fit, p=1 - 2**-53), [1e300]),
        (partial(Gumbel.fit, loc=1e308), [-1e308, 0.0]),
        (partial(Cauchy.fit, loc=1e308), [-1e308, 0.0]),
    ],
    ids=["beta-b", "gamma-rate", "negativebinomial-p", "gumbel-loc", "cauchy-loc"],
)
def test_a_solve_that_leaves_float64_has_no_estimate(fit: Fit, x: list[float]) -> None:
    assert _fit_row(fit, x) == (None, None)


@pytest.mark.parametrize("fixed", [{"dof": 1.1}, {"dof": 1.1, "loc": 0.0}], ids=["dof", "dof-loc"])
def test_a_share_at_a_limit_that_rounds_has_no_estimate(fixed: dict[str, Any]) -> None:
    """55 of 105 values are `1.1 / 2.1` of them, but `1.1 * 50` rounds to more than 55."""
    x = [0.0] * 55 + [k / 7 for k in range(1, 51)]
    assert set(_fit_row(partial(StudentsT.fit, **fixed), x)) == {None}


@pytest.mark.parametrize("seed", range(3))
def test_many_degrees_of_freedom_settle_on_a_large_group_of_integers(seed: int) -> None:
    """Repeated values make the rounding of the sums grow with the group."""
    frame = pl.DataFrame({"x": np.random.default_rng(seed).poisson(3.0, 500_000).astype(float)})
    _, loc, scale = frame.select(StudentsT.fit("x", dof=1e7)).unnest("x").row(0)
    assert (loc, scale) == pytest.approx(frame.select(Normal.fit("x")).unnest("x").row(0), rel=1e-5, abs=0.0)


def test_many_degrees_of_freedom_resist_an_outlier_in_a_larger_group() -> None:
    """With fewer than 10 degrees of freedom per value, the weight of one value can still change a lot in a step."""
    x = np.append(np.random.default_rng(0).standard_normal(1_000_000), 1e5)
    dof, loc, scale = pl.DataFrame({"x": x}).select(StudentsT.fit("x", dof=1e5)).unnest("x").row(0)
    z = (x - loc) / scale
    weight = (dof + 1) / (dof + z**2)
    assert (weight * z).mean() == pytest.approx(0.0, abs=1e-12)
    assert (weight * z**2).mean() == pytest.approx(1.0, rel=1e-12, abs=0.0)


@pytest.mark.parametrize("dof", [1e-3, 1e-10, 1e-300, 5e-324])
def test_few_degrees_of_freedom_keep_the_digits_of_the_scale(dof: float) -> None:
    """Tends to the harmonic mean of the squares, from which it is at most `dof` away here."""
    x = [1.0, -2.0, 4.0]
    *_, scale = _fit_row(partial(StudentsT.fit, dof=dof, loc=0.0), x)
    assert scale == pytest.approx(math.sqrt(3 / (1 + 1 / 4 + 1 / 16)), rel=max(dof, 1e-14), abs=0.0)


def test_a_students_t_refuses_a_loc_alone_and_a_small_dof_alone() -> None:
    with pytest.raises(ValueError, match="loc can be fixed only together with dof"):
        StudentsT.fit("x", loc=0.0)
    with pytest.raises(ValueError, match="dof must be at least 1 unless loc is fixed"):
        StudentsT.fit("x", dof=0.5)
    StudentsT.fit("x", dof=0.5, loc=0.0)


def test_a_negative_binomial_without_failures_has_no_estimate() -> None:
    for x in ([1.0, 2.0], [0.0, 0.0]):
        assert _fit_row(partial(NegativeBinomial.fit, p=1.0), x) == (None, None)


# `diagnostics=True`.

_NORMAL_DIAGNOSTICS: dict[str, tuple[list[float | None], tuple[float | None, ...]]] = {
    "estimate": ([1.0, 2.0, 3.0, None], (2.0, math.sqrt(2 / 3), 3, -3.648617937451771)),
    "nan": ([1.0, _NAN], (_NAN, _NAN, 2, _NAN)),
    "no estimate": ([5.0, 5.0], (None, None, 2, None)),
    "only nulls": ([None, None], (None, None, 0, None)),
}


@either_engine
@agg_or_over
def test_diagnostics_of_a_normal(engine: Engine, *, window: bool) -> None:
    rows = [(name, value) for name, (values, _) in _NORMAL_DIAGNOSTICS.items() for value in values]
    frame = pl.DataFrame(rows, schema={"g": pl.String(), "x": pl.Float64()}, orient="row")
    expr = Normal.fit("x", diagnostics=True)
    got = _fit_per_group(frame, expr, engine, window=window).unnest("fit")
    assert got.schema == {
        "g": pl.String,
        "mu": pl.Float64,
        "sigma": pl.Float64,
        "n_obs": pl.UInt32,
        "log_likelihood": pl.Float64,
    }
    for name, *fields in got.rows():
        assert fields == _approx(_NORMAL_DIAGNOSTICS[name][1], rel=1e-15), name
    for name, (_, expected) in _NORMAL_DIAGNOSTICS.items():
        alone = collect_on(frame.lazy().filter(pl.col("g") == name).select(expr), engine).unnest("x")
        assert list(alone.row(0)) == _approx(expected, rel=1e-15), name


@either_engine
@agg_or_over
@pytest.mark.parametrize("cls", [Normal, Gamma, StudentsT])
def test_diagnostics_belong_to_their_group(
    cls: type[Normal | Gamma | StudentsT], engine: Engine, *, window: bool
) -> None:
    rng = np.random.default_rng(0)
    samples = {f"{i}": abs(rng.standard_t(3, size=i % 40 + 1) + i).tolist() for i in range(300)}
    rows = [(i, name, x) for name, values in samples.items() for i, x in enumerate(values)]
    frame = pl.DataFrame([row[1:] for row in sorted(rows)], schema={"g": pl.String(), "x": pl.Float64()}, orient="row")
    got = _fit_per_group(frame, cls.fit("x", diagnostics=True), engine, window=window).unnest("fit").unique()
    assert got.height == len(samples)
    for name, *parameters, n_obs, log_likelihood in got.rows():
        assert n_obs == len(samples[name])
        if None in parameters:
            assert log_likelihood is None
        else:
            log_densities = frame.filter(pl.col("g") == name).select(cls(*parameters).log_pdf("x"))["x"]
            assert log_likelihood == pytest.approx(math.fsum(log_densities), rel=1e-14, abs=0.0)


@either_engine
@agg_or_over
def test_binomial_diagnostics_read_the_rows_where_neither_is_null(engine: Engine, *, window: bool) -> None:
    kept = _trials_frame(a=[(1, 4), (None, 4), (2, None)], b=[(3, 5), (2, 5), (None, 6)], c=[(None, 5), (2, None)])
    expected = {"a": (4, 0.25, 1, math.log(4 * 0.25 * 0.75**3)), "b": (5, 0.5, 2, 2 * math.log(10 * 0.5**5))}
    dropped = _trials_frame(a=[(9, 3)], b=[(1, 1)])
    frame = pl.concat([kept.with_columns(keep=pl.lit(value=True)), dropped.with_columns(keep=pl.lit(value=False))])
    fit = Binomial.fit(pl.col("x").filter("keep"), pl.col("n").filter("keep"), diagnostics=True)
    got = {name: fields for name, *fields in _fit_per_group(frame, fit, engine, window=window).unnest("fit").rows()}
    assert got == {
        name: _approx(fields, rel=1e-14) for name, fields in {**expected, "c": (None, None, 0, None)}.items()
    }

    literal_n = frame.head(1).select(Binomial.fit("x", 4, diagnostics=True)).unnest("x").row(0)
    assert list(literal_n) == _approx(expected["a"], rel=1e-14)


def test_diagnostics_of_a_discrete_uniform_past_the_integers_of_float64() -> None:
    low = 2**62
    frame = pl.DataFrame({"x": [low, low + 1, low + 2]})
    got = frame.select(DiscreteUniform.fit("x", diagnostics=True)).unnest("x").row(0)
    assert got == (low, low + 2, 3, pytest.approx(-3 * math.log(3), rel=1e-15, abs=0.0))


@either_engine
def test_diagnostics_of_a_sample_scored_in_parallel(engine: Engine) -> None:
    """A large sample is split over the thread pool. Here it has nulls and starts past the first row."""
    sizes = [100, 50_000, 100]
    x = np.random.default_rng(0).normal(size=sum(sizes))
    frame = pl.DataFrame({"g": np.repeat(np.arange(len(sizes)), sizes), "x": x}).with_columns(
        pl.when(pl.int_range(pl.len()) % 7 != 0).then("x").alias("x")
    )
    got = collect_on(frame.lazy().group_by("g").agg(Normal.fit("x", diagnostics=True).alias("fit")), engine)
    assert got.height == len(sizes)
    for g, mu, sigma, n_obs, log_likelihood in got.unnest("fit").rows():
        densities = frame.filter(pl.col("g") == g).select(Normal(mu, sigma).log_pdf("x")).drop_nulls()["x"]
        assert n_obs == len(densities)
        assert log_likelihood == pytest.approx(math.fsum(densities), rel=1e-14, abs=0.0)


@either_engine
def test_ungrouped_diagnostics_in_with_columns_do_not_copy_the_sample_per_row(engine: Engine) -> None:
    one_copy_per_row = 8 * 10_000**2
    resource = pytest.importorskip("resource")
    bytes_per_unit = 1 if sys.platform == "darwin" else 1024
    frame = pl.DataFrame({"x": np.random.default_rng(0).normal(size=10_000)})
    before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    got = collect_on(frame.lazy().with_columns(Normal.fit("x", diagnostics=True).alias("fit")), engine)
    growth = (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - before) * bytes_per_unit
    assert got["fit"].struct.field("n_obs").unique().to_list() == [frame.height]
    assert growth < one_copy_per_row / 2
