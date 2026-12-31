from __future__ import annotations

import math
from typing import TYPE_CHECKING, NamedTuple

import polars as pl
from polars.plugins import register_plugin_function

from polars_stats.distributions._base import _LIB, _POLARS_VERSION, as_expr

if TYPE_CHECKING:
    from typing import TypeAlias, TypedDict

    from polars_stats._typing import (
        DistributionName,
        EquationFamily,
        Estimates,
        FitFunction,
        IntoExprColumn,
        ParameterRule,
    )
    from polars_stats.distributions._base import _UnivariateDistribution
    from polars_stats.distributions._cauchy import Cauchy
    from polars_stats.distributions._gumbel import Gumbel
    from polars_stats.distributions._negative_binomial import NegativeBinomial
    from polars_stats.distributions._students_t import StudentsT
    from polars_stats.distributions._triangular import Triangular
    from polars_stats.distributions._weibull import Weibull

    SampleFitted: TypeAlias = Cauchy | Gumbel | NegativeBinomial | StudentsT | Triangular | Weibull
    """The distributions that `fit_sample` fits: the Rust `SampleFamily`."""

    class ParameterKwargs(TypedDict):
        name: str
        rule: ParameterRule | None

    class FitKwargs(TypedDict):
        """What crosses to the `fit_struct` plugin: the Rust `FitKwargs`, field for field."""

        distribution: str
        support: str
        strict: bool
        equations: EquationFamily | None
        parameters: list[ParameterKwargs]

    class FitSampleKwargs(TypedDict):
        """What crosses to the `fit_sample` plugin: the Rust `FitSampleKwargs`, field for field."""

        distribution: DistributionName
        strict: bool


_CAN_AGGREGATE_LISTS = _POLARS_VERSION >= (1, 36)
"""Whether polars accepts an aggregation of `implode()`."""


def _row_plugin(function_name: FitFunction, *args: pl.Expr) -> pl.Expr:
    return register_plugin_function(plugin_path=_LIB, function_name=function_name, args=args, is_elementwise=True)


def checked_float64(value: IntoExprColumn) -> pl.Expr:
    """`value` as `Float64`, raising `ComputeError` on a non-numeric dtype, which a polars cast would reinterpret."""
    return _row_plugin("checked_f64", as_expr(value))


def checked_int64(value: IntoExprColumn) -> pl.Expr:
    """`value` as `Int64`, raising `ComputeError` on a non-integer dtype and on a value that does not fit."""
    return _row_plugin("checked_i64", as_expr(value))


def checked_uint64(n: pl.Expr) -> pl.Expr:
    """The `n` of `Binomial` as `UInt64`, raising `ComputeError` on a non-integer dtype or a negative value."""
    return _row_plugin("checked_u64", n)


def constant_n(n: pl.Expr) -> pl.Expr:
    """The `n` of each group, raising `ComputeError` where it varies."""
    return _row_plugin("constant_n", n.min(), n.max())


def deviations(x: pl.Expr, center: pl.Expr) -> pl.Expr:
    """`x - center`, without the nulls. Unlike `x.std()`, its `std` keeps digits where the mean dwarfs the spread."""
    # Cast: before polars 1.30 arithmetic with an aggregate has no dtype in an empty `group_by`.
    return (x - center).cast(pl.Float64()).drop_nulls()


def log_ratio(x: pl.Expr, base: pl.Expr) -> pl.Expr:
    """`ln(x / base)` for `base <= x`, without the nulls. `x / base` and `ln(x) - ln(base)` lose digits near `base`."""
    excess = ((x - base) / base).cast(pl.Float64())  # Cast as in `deviations`.
    return pl.when(excess.is_finite()).then(excess.log1p()).otherwise(x.log() - base.log()).drop_nulls()


def log_gap(deviation: pl.Expr, ratio: pl.Expr) -> pl.Expr:
    """`ln(mean(y)) - mean(ln(y))`, from `ratio = y / mean(y)` and `deviation = ratio - 1`.

    Do not take `deviation` from the rounded `ratio`: nearly constant data would lose its digits.
    """
    return _row_plugin("log_gap_term", deviation, ratio).drop_nulls().mean()


class LikelihoodEquations(NamedTuple):
    """Equations that `fit_struct` solves for the positive `parameters`, given one value per group of each statistic."""

    family: EquationFamily
    parameters: tuple[str, ...]
    """In the order in which the family's Rust solve returns them."""
    statistics: tuple[pl.Expr, ...]
    """In the order in which the family's Rust solve reads them."""


def gamma_equations(shape: str, rate: str, *, mean: pl.Expr, gap: pl.Expr) -> LikelihoodEquations:
    """For the parameters named `shape` and `rate`, from the mean and the `log_gap` of a gamma sample."""
    return LikelihoodEquations("gamma", (shape, rate), (mean, gap))


def chi_squared_equations(*, mean_log: pl.Expr) -> LikelihoodEquations:
    """For `dof`, from the mean logarithm of a chi-squared sample."""
    return LikelihoodEquations("chi_squared", ("dof",), (mean_log - math.log(2.0),))


def beta_equations(
    *, mean: pl.Expr, complement_mean: pl.Expr, gap: pl.Expr, complement_gap: pl.Expr
) -> LikelihoodEquations:
    """For `a` and `b`, from the mean and the `log_gap` of `x` and of `1 - x` in a beta sample."""
    return LikelihoodEquations("beta", ("a", "b"), (mean, complement_mean, gap, complement_gap))


def _with_diagnostics(distribution: DistributionName, x: pl.Expr, fit: pl.Expr) -> pl.Expr:
    """The struct `fit` of the sample `x`, with `n_obs` and `log_likelihood` added.

    A plugin, because polars runs the fit again at each mention of it.
    """
    function_name = f"{distribution}_fit_diagnostics"
    if not _CAN_AGGREGATE_LISTS:
        return register_plugin_function(
            plugin_path=_LIB, function_name=function_name, args=(x, fit), is_elementwise=False, returns_scalar=True
        )
    # Neither `first()` changes a value. Without the inner one, polars calls the plugin once per group. Without the
    # outer one, an ungrouped `fit` in `with_columns` can copy the whole sample once per row.
    return register_plugin_function(
        plugin_path=_LIB,
        function_name=function_name,
        args=(x.implode().first(), fit),
        is_elementwise=True,
        returns_scalar=True,
    ).first()


def fit_struct(  # noqa: PLR0913
    distribution: type[_UnivariateDistribution],
    x: pl.Expr,
    estimates: Estimates | LikelihoodEquations,
    *,
    support: str,
    outside_support: pl.Expr | None = None,
    usable: pl.Expr | None = None,
    strict: bool,
    diagnostics: bool,
) -> pl.Expr:
    """The result of a `fit`: one struct of parameters per group, named after `x`.

    Arguments:
        distribution: The class, or a subclass of it. The messages show its name.
        x: The sample, through `checked_float64` or `checked_int64`. It may hold nulls.
        estimates: One per constructor parameter, or the equations to solve for them.
        support: Read as "every value must be {support}".
        outside_support: Whether each value of `x` is outside the support. An infinity always is.
        usable: What a group needs besides estimates that pass their rules.
        strict: Whether a group with no estimate raises.
        diagnostics: Whether `n_obs` and `log_likelihood` follow the parameters.
    """
    is_outside = x.is_infinite()
    if outside_support is not None:
        is_outside = (is_outside | outside_support) & x.is_not_nan()
    parameters: list[ParameterKwargs]
    if isinstance(estimates, LikelihoodEquations):
        family, inputs = estimates.family, estimates.statistics
        parameters = [{"name": name, "rule": "positive"} for name in estimates.parameters]
    else:
        family, inputs = None, tuple(estimate for estimate, _ in estimates.values())
        parameters = [{"name": name, "rule": rule} for name, (_, rule) in estimates.items()]
    kwargs: FitKwargs = {
        "distribution": distribution.__name__,
        "support": support,
        "strict": strict,
        "equations": family,
        "parameters": parameters,
    }
    fit = register_plugin_function(
        plugin_path=_LIB,
        function_name="fit_struct",
        args=(
            # Not `any()`: on a filtered column, polars then calls the plugin once per group.
            is_outside.sum() > 0,
            x.is_nan().sum() > 0,
            pl.lit(value=True) if usable is None else usable,
            *inputs,
        ),
        kwargs=dict(kwargs),
        is_elementwise=True,
        # Before polars 1.18, `with_columns` broadcasts the struct of an ungrouped `fit` only with this flag.
        returns_scalar=True,
    )
    return _with_diagnostics(distribution._distribution_name, x, fit) if diagnostics else fit  # noqa: SLF001


def fit_sample(distribution: type[SampleFitted], value: IntoExprColumn, *, strict: bool, diagnostics: bool) -> pl.Expr:
    """The result of a `fit` whose solve reads the whole sample at every step, with the contract of `fit_struct`.

    The Rust `SampleFamily` holds the support and the parameters of each class.
    """
    x = checked_float64(value)
    name = distribution._distribution_name  # noqa: SLF001
    kwargs: FitSampleKwargs = {"distribution": name, "strict": strict}
    fit = register_plugin_function(
        plugin_path=_LIB,
        function_name="fit_sample",
        # The literal is not read: without it, an `agg` with no groups raises under `strict` on the in-memory engine.
        args=(x, pl.lit(0)),
        kwargs=dict(kwargs),
        is_elementwise=False,
        returns_scalar=True,
    )
    return _with_diagnostics(name, x, fit) if diagnostics else fit
