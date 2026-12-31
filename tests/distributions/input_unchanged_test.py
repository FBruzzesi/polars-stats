"""A query on a method leaves its input frame, and the other expressions beside it, as they were.

Older supported polars computes `method - column` in the buffer the plugin returned, which overwrites an input column if
the plugin shares its buffer. The latest polars does not, so these tests can only fail on the older versions.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl
import pytest

from polars_stats import ChiSquared
from tests._registry import all_value_keyed, implemented_moments

if TYPE_CHECKING:
    from tests._registry import DistSpec

_ROWS = 200  # Polars computes in place on long columns only.


def _parameter_frame(spec: DistSpec, *, null_row: bool) -> pl.DataFrame:
    """`spec.example` on every row, with the first parameter null on row `0` if `null_row`, beside a column `other`.

    `other` is the evaluation point, the quantile and the confidence as well as the operand, so it lies in `[0, 1]`.
    """
    columns: dict[str, list[float | None]] = {
        param.column: [param.cast(value)] * _ROWS for param, value in spec.pairs()
    }
    if null_row:
        columns[spec.parameters[0].column][0] = None
    dtypes = {param.column: param.dtype for param in spec.parameters}
    return pl.DataFrame({**columns, "other": [0.3] * _ROWS}, schema_overrides=dtypes)


def _arithmetic_on_methods(spec: DistSpec) -> dict[str, pl.Expr]:
    """Arithmetic between two columns, at least one of them the output of a method. A literal never overwrites."""
    dist = spec.build("name")
    other = pl.col("other")
    outputs: dict[str, pl.Expr] = {moment: getattr(dist, moment)() for moment in implemented_moments(spec.name)}
    outputs |= {method: getattr(dist, method)(other) for method in all_value_keyed(dist)}
    queries: dict[str, pl.Expr] = {}
    for method, bounds, bounds_struct in (
        ("support", dist.support(), dist.support(as_struct=True)),
        ("interval", dist.interval(other), dist.interval(other, as_struct=True)),
    ):
        lower, upper = (bounds_struct.struct.field(name) for name in ("lower", "upper"))
        outputs |= {f"{method}()[0]": bounds[0], f"{method}()[1]": bounds[1]}
        outputs |= {f"{method}.lower": lower, f"{method}.upper": upper}
        queries[f"{method}.upper - {method}.lower"] = upper - lower
    for name, output in outputs.items():
        queries[f"{name} - other"] = output - other
        queries[f"other - {name}"] = other - output
    return queries


@pytest.mark.parametrize("null_row", [False, True])
def test_arithmetic_on_a_method_leaves_the_frame_alone(spec: DistSpec, *, null_row: bool) -> None:
    untouched = _parameter_frame(spec, null_row=null_row)
    overwriting_queries = []
    for name, query in _arithmetic_on_methods(spec).items():
        frame = _parameter_frame(spec, null_row=null_row)
        frame.lazy().select(query).collect()
        if not frame.equals(untouched):
            overwriting_queries.append(name)
    assert overwriting_queries == []


def test_arithmetic_on_a_method_leaves_the_expressions_beside_it_alone() -> None:
    """Eager, because a lazy query keeps the `mean()` it shares with `variance()`, and then nothing is overwritten."""
    frame = pl.DataFrame({"dof": [2.0] * _ROWS, "other": [1.0] * _ROWS})
    dist = ChiSquared(dof="dof")
    got = frame.select(difference=dist.mean() - pl.col("other"), parameter=pl.col("dof") * 1, variance=dist.variance())
    assert got.rows() == [(1.0, 2.0, 4.0)] * _ROWS
