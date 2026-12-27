from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl
from polars.plugins import register_plugin_function

from polars_stats.distributions._base import _LIB, as_expr

if TYPE_CHECKING:
    from collections.abc import Mapping
    from typing import TypedDict

    from polars_stats._typing import IntoExprColumn, ParameterRule

    class ParameterKwargs(TypedDict):
        name: str
        rule: ParameterRule | None

    class FitKwargs(TypedDict):
        """What crosses to the `fit_struct` plugin: the Rust `FitKwargs`, field for field."""

        distribution: str
        support: str
        strict: bool
        parameters: list[ParameterKwargs]


def checked_float64(value: IntoExprColumn) -> pl.Expr:
    """`value` as `Float64`, raising `ComputeError` on a non-numeric dtype, which a polars cast would reinterpret."""
    return register_plugin_function(
        plugin_path=_LIB, function_name="checked_f64", args=(as_expr(value),), is_elementwise=True
    )


def checked_int64(value: IntoExprColumn) -> pl.Expr:
    """`value` as `Int64`, raising `ComputeError` on a non-integer dtype and on a value that does not fit."""
    return register_plugin_function(
        plugin_path=_LIB, function_name="checked_i64", args=(as_expr(value),), is_elementwise=True
    )


def deviations(x: pl.Expr, center: pl.Expr) -> pl.Expr:
    """`x - center` without the nulls. Take a `std` of this: `x.std()` loses digits where the mean dwarfs the spread."""
    # Cast: before polars 1.30 arithmetic with an aggregate has no dtype in an empty `group_by`.
    return (x - center).cast(pl.Float64()).drop_nulls()


def log_ratio(x: pl.Expr, base: pl.Expr) -> pl.Expr:
    """`ln(x / base)` for a `base <= x`, without the digits that `x / base` and `ln(x) - ln(base)` lose near `base`."""
    excess = ((x - base) / base).cast(pl.Float64())  # Cast as in `deviations`.
    return pl.when(excess.is_finite()).then(excess.log1p()).otherwise(x.log() - base.log())


def fit_struct(  # noqa: PLR0913
    distribution: str,
    x: pl.Expr,
    parameters: Mapping[str, tuple[pl.Expr, ParameterRule | None]],
    *,
    support: str,
    outside_support: pl.Expr | None = None,
    usable: pl.Expr | None = None,
    strict: bool,
) -> pl.Expr:
    """The result of a `fit`: one struct of `parameters` per group, named after `x`, or `fit` where it has no name yet.

    Arguments:
        distribution: The class name, for the messages.
        x: The sample, through `checked_float64` or `checked_int64`, nulls included.
        parameters: One value per group for each constructor parameter, and the rule the constructor applies to it.
            Without a rule the value is returned as given, also beside a `NaN`.
        support: Read as "every value must be {support}".
        outside_support: Whether each value of `x` is outside the support. An infinity always is.
        usable: What a group needs besides estimates that pass their rules.
        strict: Whether a group with no estimate raises.
    """
    invalid = x.is_infinite()
    if outside_support is not None:
        invalid = (invalid | outside_support) & x.is_not_nan()
    kwargs: FitKwargs = {
        "distribution": distribution,
        "support": support,
        "strict": strict,
        "parameters": [{"name": name, "rule": rule} for name, (_, rule) in parameters.items()],
    }
    result = register_plugin_function(
        plugin_path=_LIB,
        function_name="fit_struct",
        args=(
            invalid.any(),
            x.is_nan().any(),
            pl.lit(value=True) if usable is None else usable,
            *(value for value, _ in parameters.values()),
        ),
        kwargs=dict(kwargs),
        is_elementwise=True,
    )
    name = x.meta.output_name(raise_if_undetermined=False)
    return result.alias("fit" if name is None else name)
