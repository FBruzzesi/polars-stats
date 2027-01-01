from __future__ import annotations

import math
from typing import TYPE_CHECKING, NamedTuple

import polars as pl
from polars.plugins import register_plugin_function

from polars_stats.distributions._base import _LIB, _MAX_WIRE_INT, _POLARS_VERSION, as_expr, scalar_float, scalar_int

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from typing import Literal, TypeAlias, TypedDict

    from polars_stats._typing import (
        DistributionName,
        EquationFamily,
        Estimates,
        FitFunction,
        FixedFloat,
        FixedInt,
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
        fixed: float | None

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
        fixed: tuple[float | None, ...]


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


_RULES: dict[ParameterRule, tuple[Callable[[float], bool], str]] = {
    "finite": (math.isfinite, "finite"),
    "positive": (lambda x: 0.0 < x < math.inf, "finite and strictly positive"),
    "probability": (lambda x: 0.0 <= x <= 1.0, "in [0, 1]"),
    "positive_probability": (lambda x: 0.0 < x <= 1.0, "in (0, 1]"),
}
"""What each rule accepts, read as "must be {description}": the Rust `Rule::accepts` and `Rule::describe`."""


def fixed_float(value: FixedFloat | None, *, name: str, rule: ParameterRule) -> float | None:
    """The value of a fixed parameter, checked here because `fit_struct` answers null where a rule refuses one."""
    if value is None:
        return None
    if (number := scalar_float(value)) is None:
        msg = f"{name} should be a number (int or float), found {type(value)}"
        raise TypeError(msg)
    accepts, description = _RULES[rule]
    if not accepts(number):
        msg = f"{name} must be {description}, got {number}"
        raise ValueError(msg)
    return number


def fixed_int(value: FixedInt | None, *, name: str) -> int | None:
    """`fixed_float` for an `Int64` parameter."""
    if value is None:
        return None
    if (number := scalar_int(value)) is None:
        msg = f"{name} should be an int, found {type(value)}"
        raise TypeError(msg)
    if not -(2**63) <= number <= _MAX_WIRE_INT:
        msg = f"{name} must be in [{-(2**63)}, {_MAX_WIRE_INT}], got {number}"
        raise ValueError(msg)
    return number


class Estimate(NamedTuple):
    """One entry of `Estimates`."""

    value: pl.Expr
    rule: ParameterRule | None


def refuse_all_fixed(distribution: type[_UnivariateDistribution], *parameters: float | None) -> None:
    """Raise where the caller fixed every parameter of `distribution`."""
    if None not in parameters:
        msg = f"{distribution.__name__}.fit: every parameter is fixed, which leaves nothing to estimate"
        raise ValueError(msg)


def fixed_literal(fixed: float) -> pl.Expr:
    """A fixed parameter in the dtype of its field."""
    return pl.lit(fixed, dtype=pl.Int64() if isinstance(fixed, int) else pl.Float64())


def fixed_estimate(fixed: float) -> Estimate:
    """A fixed parameter. It has no rule, so `fit_struct` returns it as given."""
    return Estimate(fixed_literal(fixed), None)


def fixed_or_estimated(fixed: float | None, estimate: pl.Expr, rule: ParameterRule | None) -> Estimate:
    """`estimate` under its rule, unless the caller fixed the parameter."""
    return Estimate(estimate, rule) if fixed is None else fixed_estimate(fixed)


def root_mean_square(deviation: pl.Expr) -> pl.Expr:
    """The standard deviation around a fixed center, from its `deviations`."""
    return deviation.pow(2).mean().sqrt()


def deviations(x: pl.Expr, center: pl.Expr) -> pl.Expr:
    """`x - center`, without the nulls. Unlike `x.std()`, its `std` keeps digits where the mean dwarfs the spread."""
    # Cast: before polars 1.30 arithmetic with an aggregate has no dtype in an empty `group_by`.
    return (x - center).cast(pl.Float64()).drop_nulls()


def log_ratio(x: pl.Expr, base: pl.Expr | float) -> pl.Expr:
    """`ln(x / base)` for `base <= x`, without the nulls. `x / base` and `ln(x) - ln(base)` lose digits near `base`."""
    excess = ((x - base) / base).cast(pl.Float64())  # Cast as in `deviations`.
    # Not the `log()` of a literal: with several columns, the streaming engine of some polars versions raises on it.
    ln_base = base.log() if isinstance(base, pl.Expr) else math.log(base)
    return pl.when(excess.is_finite()).then(excess.log1p()).otherwise(x.log() - ln_base).drop_nulls()


def log_gap(deviation: pl.Expr, ratio: pl.Expr) -> pl.Expr:
    """`ln(mean(y)) - mean(ln(y))`, from `ratio = y / mean(y)` and `deviation = ratio - 1`.

    Do not take `deviation` from the rounded `ratio`: nearly constant data would lose its digits.
    """
    return _row_plugin("log_gap_term", deviation, ratio).drop_nulls().mean()


class LikelihoodEquations(NamedTuple):
    """Equations that `fit_struct` solves for the positive `parameters`, given one value per group of each statistic."""

    family: EquationFamily
    parameters: tuple[str, ...]
    """In the order of the constructor. The family's Rust solve returns the ones that are not `fixed`, in this order."""
    statistics: tuple[pl.Expr, ...]
    """In the order in which the family's Rust solve reads them."""
    fixed: Mapping[str, float] = {}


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


def digamma_equation(fixed_name: str, fixed: float, *, digamma: pl.Expr) -> LikelihoodEquations:
    """For the `shape` of a gamma family, from its digamma."""
    return LikelihoodEquations("digamma", ("shape", fixed_name), (digamma,), {fixed_name: fixed})


def beta_shape_equation(fixed_name: Literal["a", "b"], fixed: float, *, mean_log: pl.Expr) -> LikelihoodEquations:
    """For the other shape, from the mean logarithm of `x` at a fixed `b`, or of `1 - x` at a fixed `a`."""
    return LikelihoodEquations("beta_shape", ("a", "b"), (mean_log, fixed_literal(fixed)), {fixed_name: fixed})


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
        parameters = [
            {"name": name, "rule": None if name in estimates.fixed else "positive", "fixed": estimates.fixed.get(name)}
            for name in estimates.parameters
        ]
    else:
        family, inputs = None, tuple(estimate for estimate, _ in estimates.values())
        parameters = [{"name": name, "rule": rule, "fixed": None} for name, (_, rule) in estimates.items()]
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


def fit_sample(
    distribution: type[SampleFitted],
    value: IntoExprColumn,
    *,
    fixed: tuple[float | None, ...],
    strict: bool,
    diagnostics: bool,
) -> pl.Expr:
    """The result of a `fit` whose solve reads the whole sample at every step, with the contract of `fit_struct`.

    The Rust `SampleFamily` holds the support and the parameters of each class. `fixed` has one value per parameter of
    the constructor, in order, and `None` for the ones to estimate.
    """
    x = checked_float64(value)
    name = distribution._distribution_name  # noqa: SLF001
    kwargs: FitSampleKwargs = {"distribution": name, "strict": strict, "fixed": fixed}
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
