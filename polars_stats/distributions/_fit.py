from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl
from polars.plugins import register_plugin_function

from polars_stats.distributions._base import _LIB

if TYPE_CHECKING:
    from collections.abc import Mapping

    from polars_stats._typing import ParameterRule


def checked_float64(value: pl.Expr) -> pl.Expr:
    """`value` as `Float64`, raising `ComputeError` on a non-numeric dtype, which a polars cast would reinterpret."""
    return register_plugin_function(plugin_path=_LIB, function_name="checked_f64", args=(value,), is_elementwise=True)


def deviations(x: pl.Expr, center: pl.Expr) -> pl.Expr:
    """`x - center` without the nulls.

    Its `std` is the one to use: `x.std()` loses digits where the mean is much larger than the spread, and can leave
    constant data a tiny positive spread.

    The cast matters only in an empty `group_by` before polars 1.30, where the difference has no dtype.
    """
    return (x - center).cast(pl.Float64()).drop_nulls()


def fit_struct(  # noqa: PLR0913
    distribution: str,
    x: pl.Expr,
    parameters: Mapping[str, tuple[pl.Expr, ParameterRule | None]],
    *,
    support: str,
    outside: pl.Expr | None = None,
    usable: pl.Expr | None = None,
    strict: bool,
) -> pl.Expr:
    """The result of a `fit`: one struct of `parameters` per group, named after `x`, or `fit` where it has no name yet.

    Row-level tests read `x` with its nulls: before polars 1.30, `drop_nulls()` loses the dtype in an empty `group_by`,
    and a comparison on the result raises.

    Arguments:
        distribution: The class name, for the messages.
        x: The sample behind its dtype gate.
        parameters: Each constructor parameter, one value per group, and the rule the constructor applies to it. `None`
            marks one that the caller supplied: it is returned as given, also beside a `NaN`.
        support: The support, read as "every value must be {support}".
        outside: Whether each value of `x` is outside the support. An infinity always is.
        usable: What a group needs besides estimates that pass their rules.
        strict: Whether a group with no estimate raises.
    """
    infinite = x.is_infinite()
    invalid = infinite if outside is None else (infinite | outside) & x.is_not_nan()
    result = register_plugin_function(
        plugin_path=_LIB,
        function_name="fit_struct",
        args=(
            invalid.any(),
            x.is_nan().any(),
            pl.lit(value=True) if usable is None else usable,
            *(parameter for parameter, _ in parameters.values()),
        ),
        kwargs={
            "distribution": distribution,
            "support": support,
            "strict": strict,
            "parameters": [(name, rule) for name, (_, rule) in parameters.items()],
        },
        is_elementwise=True,
    )
    name = x.meta.output_name(raise_if_undetermined=False)
    return result.alias("fit" if name is None else name)
