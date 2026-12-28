from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl
from polars.plugins import register_plugin_function

from polars_stats.distributions._base import _LIB, as_expr

if TYPE_CHECKING:
    from typing import TypedDict

    from polars_stats._typing import Estimates, FitFunction, IntoExprColumn, ParameterRule

    class ParameterKwargs(TypedDict):
        name: str
        rule: ParameterRule | None

    class FitKwargs(TypedDict):
        """What crosses to the `fit_struct` plugin: the Rust `FitKwargs`, field for field."""

        distribution: str
        support: str
        strict: bool
        parameters: list[ParameterKwargs]


def _row_plugin(function_name: FitFunction, value: IntoExprColumn) -> pl.Expr:
    return register_plugin_function(
        plugin_path=_LIB, function_name=function_name, args=(as_expr(value),), is_elementwise=True
    )


def checked_float64(value: IntoExprColumn) -> pl.Expr:
    """`value` as `Float64`, raising `ComputeError` on a non-numeric dtype, which a polars cast would reinterpret."""
    return _row_plugin("checked_f64", value)


def checked_int64(value: IntoExprColumn) -> pl.Expr:
    """`value` as `Int64`, raising `ComputeError` on a non-integer dtype and on a value that does not fit."""
    return _row_plugin("checked_i64", value)


def deviations(x: pl.Expr, center: pl.Expr) -> pl.Expr:
    """`x - center`, without the nulls. Unlike `x.std()`, its `std` keeps digits where the mean dwarfs the spread."""
    # Cast: before polars 1.30 arithmetic with an aggregate has no dtype in an empty `group_by`.
    return (x - center).cast(pl.Float64()).drop_nulls()


def log_ratio(x: pl.Expr, base: pl.Expr) -> pl.Expr:
    """`ln(x / base)` for `base <= x`, without the nulls. `x / base` and `ln(x) - ln(base)` lose digits near `base`."""
    excess = ((x - base) / base).cast(pl.Float64())  # Cast as in `deviations`.
    return pl.when(excess.is_finite()).then(excess.log1p()).otherwise(x.log() - base.log()).drop_nulls()


def fit_struct(  # noqa: PLR0913
    distribution: str,
    x: pl.Expr,
    parameters: Estimates,
    *,
    support: str,
    outside_support: pl.Expr | None = None,
    usable: pl.Expr | None = None,
    strict: bool,
) -> pl.Expr:
    """The result of a `fit`: one struct of `parameters` per group, named after `x`.

    Arguments:
        distribution: The class name, for the messages.
        x: The sample, through `checked_float64` or `checked_int64`, nulls included.
        parameters: The estimate of each constructor parameter.
        support: Read as "every value must be {support}".
        outside_support: Whether each value of `x` is outside the support. An infinity always is.
        usable: What a group needs besides estimates that pass their rules.
        strict: Whether a group with no estimate raises.
    """
    is_outside = x.is_infinite()
    if outside_support is not None:
        is_outside = (is_outside | outside_support) & x.is_not_nan()
    kwargs: FitKwargs = {
        "distribution": distribution,
        "support": support,
        "strict": strict,
        "parameters": [{"name": name, "rule": rule} for name, (_, rule) in parameters.items()],
    }
    return register_plugin_function(
        plugin_path=_LIB,
        function_name="fit_struct",
        args=(
            is_outside.any(),
            x.is_nan().any(),
            pl.lit(value=True) if usable is None else usable,
            *(estimate for estimate, _ in parameters.values()),
        ),
        kwargs=dict(kwargs),
        is_elementwise=True,
        # Before polars 1.18, `with_columns` broadcasts the struct of an ungrouped `fit` only with this flag.
        returns_scalar=True,
    )
