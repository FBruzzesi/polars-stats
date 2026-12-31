from __future__ import annotations

import inspect
import operator
from abc import ABC, abstractmethod
from functools import reduce
from numbers import Integral, Real
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Literal, overload

import polars as pl
from polars.exceptions import PolarsError
from polars.plugins import register_plugin_function

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    from typing_extensions import TypeIs

    from polars_stats._typing import (
        DistributionName,
        IntoExprColumn,
        IntoFloatExpr,
        IntoIntExpr,
        NumpyInteger,
        ParamFunction,
        PluginFunction,
        PolarsDataType,
        SamplerFunction,
        ValidatorFunction,
        ValueFunction,
    )

_POLARS_VERSION = tuple(int(part) for part in pl.__version__.split(".", 2)[:2])

_LITERAL_LEN_IN_AGG = _POLARS_VERSION >= (1, 35)
"""Whether `pl.lit(...).len()` survives inside `over` / `group_by().agg()`."""

_LIB = Path(__file__).parents[1]
"""The `polars_stats` package directory, where `maturin develop` places the plugin library."""

ONE_TWELFTH = 1 / 12
"""Multiplied by rather than divided against: polars spells `column / 12` as a division on some engine and row-count
combinations and as a reciprocal multiply on others, which would make a `variance` depend on the frame's height."""

EULER_GAMMA = 0.5772156649015329
"""The Euler-Mascheroni constant, `-digamma(1)`."""

STANDARD_NORMAL_ENTROPY = 1.4189385332046727
"""`log(2 * pi * e) / 2`. Added to `log(sigma)`, since `sigma ** 2` can overflow or underflow."""

UNDEFINED_MOMENT = pl.lit(None, dtype=pl.Float64)
"""A moment with no value. Typed, so the output schema stays `Float64` rather than `Null`, and so a `when` branch
returning it never folds into `_moment`'s untyped `otherwise`, which would let polars drop the validating gate."""


def as_float64(param: pl.Expr) -> pl.Expr:
    """`param` as `Float64`, for a moment formula's arithmetic.

    On an integer column polars arithmetic wraps silently, and on a `Decimal` one it keeps the scale or has no kernel.
    The constructor does not cast, so the plugins' dtype gate still sees the column's own dtype.
    """
    return param.cast(pl.Float64())


_ROW_INDEX_NAME = "__polars_stats_row_index__"
ROW_INDEX_EXPR = pl.int_range(0, pl.len(), dtype=pl.UInt64).alias(_ROW_INDEX_NAME)
"""Per-row position `0..len`, the per-row sub-seed of the constant-parameter samplers.

`pl.len()` is the frame length under `select` / `with_columns` and the partition length under `over` /
`group_by`. Only the `*_scalar` samplers use it as is; the per-row samplers take `row_index_expr`.
"""


def _frame_free_length(param: pl.Expr) -> int | None:
    """The parameter's length if it can be evaluated without a frame, else `None`."""
    try:
        return pl.select(param).height
    except PolarsError:
        return None


def row_index_expr(params: Iterable[pl.Expr]) -> pl.Expr:
    """`ROW_INDEX_EXPR` sized by the call's row count instead of the frame height.

    A parameter longer than the frame sets the row count. A `pl.len()`-sized index would then be
    length 1, polars would broadcast it, and every row would seed from position 0. The plugin cannot
    repair that: the streaming engine splits such a call into one-row morsels.

    Length-1 parameters never set the row count, as in `align_inputs`. Each parameter's `.len()` is
    mentioned once: polars evaluates a repeated subexpression once per mention. Below polars 1.35 a
    literal's length cannot be asked for inside a partition context, so the frame-free lengths are
    resolved here by `pl.select` and only the frame-dependent ones are left to `.len()`.
    """
    sized = (param for param in params if not param.meta.is_column())
    spans: list[int | pl.Expr]
    if _LITERAL_LEN_IN_AGG:
        spans = [param.len().replace(1, 0) for param in sized]
    else:
        spans, fixed = [], 0
        for param in sized:
            if (length := _frame_free_length(param)) is None:
                spans.append(param.len().replace(1, 0))
            else:
                fixed = max(fixed, 0 if length == 1 else length)
        if fixed:
            spans.insert(0, fixed)

    if not spans:
        return ROW_INDEX_EXPR
    return pl.int_range(0, pl.max_horizontal(pl.len(), *spans), dtype=pl.UInt64).alias(_ROW_INDEX_NAME)


def _python_number(value: object) -> int | float | None:
    """`value` as the equal `int` or `float` if it is a real number, numpy's included, else `None`; a `bool` is not."""
    # Exact types: `isinstance` would let `np.float64`, a `float` subclass, through unconverted.
    if type(value) is int or type(value) is float:
        return value
    if isinstance(value, bool):
        return None
    if isinstance(value, Integral):
        # numpy registers `timedelta64` as an `Integral`, but gives it no `__index__`.
        return operator.index(value) if hasattr(value, "__index__") else None
    return float(value) if isinstance(value, Real) else None


def _coerce(
    value: IntoFloatExpr,
    *,
    name: str,
    scalar_label: str,
    to_scalar: Callable[[object], float | None],
    dtype: PolarsDataType | None = None,
) -> pl.Expr:
    """Coerce a scalar or `IntoExprColumn` input into a `pl.Expr`.

    A `pl.Expr` passes through, a `str` becomes `pl.col(name)`, a `pl.Series` becomes `pl.lit(series)`,
    and a scalar becomes `pl.lit(to_scalar(value), dtype)`, or raises `TypeError` where that is `None`.

    A constant stays length 1: row alignment belongs to the plugin (`align_inputs`), so an expression
    built only from constants is a scalar column with polars' own semantics (height 1 under `select`,
    broadcast per partition under `over`, a scalar per group under `group_by().agg()`).
    """
    if isinstance(value, pl.Expr):
        return value
    if isinstance(value, str):
        return pl.col(value)
    if isinstance(value, pl.Series):
        return pl.lit(value)
    if (scalar := to_scalar(value)) is not None:
        return pl.lit(scalar, dtype=dtype)
    msg = f"{name} should be {scalar_label} or IntoExprColumn (pl.Expr, str, pl.Series), found {type(value)}"
    raise TypeError(msg)


def coerce_float(value: IntoFloatExpr, *, name: str) -> pl.Expr:
    """Coerce a float parameter (`mu`, `sigma`, `p`, ...).

    An `int` is read as the equal `float`, so `Normal(0, 1)` is `Normal(0.0, 1.0)`; a `bool` raises `TypeError`.
    """
    return _coerce(value, name=name, scalar_label="a number (int or float)", to_scalar=scalar_float, dtype=pl.Float64())


_MAX_WIRE_INT = 2**63 - 1
"""Largest integer that reaches a plugin: kwargs cross FFI as pickle, whose integers are `i64`."""


def coerce_count(value: IntoIntExpr, *, name: str) -> pl.Expr:
    """Coerce a count parameter into a `UInt64` literal or a column the plugin widens to `UInt64`.

    The one parameter whose *value* is judged at construction: a Python `int` outside
    `[0, _MAX_WIRE_INT]` raises `ValueError`, since neither the `UInt64` literal nor the kwargs wire can
    carry it. A column keeps its dtype until Rust widens it.
    """
    if (trials := scalar_int(value)) is not None:
        if trials < 0:
            msg = f"{name} must be a non-negative integer, got {trials}"
            raise ValueError(msg)
        if trials > _MAX_WIRE_INT:
            msg = f"{name} must be at most {_MAX_WIRE_INT} as a Python int, got {trials}: pass a column instead"
            raise ValueError(msg)
    return _coerce(value, name=name, scalar_label="an int", to_scalar=scalar_int, dtype=pl.UInt64())


def coerce_int(value: IntoIntExpr, *, name: str) -> pl.Expr:
    """Coerce a signed integer parameter into an `Int64` literal or a column the plugin widens to `Int64`.

    A Python `int` outside `Int64` raises `ValueError` at construction, as `coerce_count` does.
    """
    if (bound := scalar_int(value)) is not None and not -(2**63) <= bound <= _MAX_WIRE_INT:
        msg = f"{name} must be in [{-(2**63)}, {_MAX_WIRE_INT}] as a Python int, got {bound}: pass a column instead"
        raise ValueError(msg)
    return _coerce(value, name=name, scalar_label="an int", to_scalar=scalar_int, dtype=pl.Int64())


def scalar_float(value: object) -> float | None:
    """`value` as a `float` if it is a real number, else `None`."""
    return None if (scalar := _python_number(value)) is None else float(scalar)


def scalar_int(value: object) -> int | None:
    """`value` as an `int` if it is an integer, else `None`."""
    return scalar if isinstance(scalar := _python_number(value), int) else None


def scalar_kwargs(**params: float | None) -> dict[str, float | int] | None:
    """The constant-parameter kwargs when every parameter is a scalar, else `None`.

    Each keyword has gone through `scalar_float` / `scalar_int`, so `None` marks a column-valued
    parameter, and one column collapses the whole bundle to `None`.
    """
    return (
        None if any(value is None for value in params.values()) else {k: v for k, v in params.items() if v is not None}
    )


def as_expr(value: IntoFloatExpr) -> pl.Expr:
    """Coerce a value-keyed method input (`value` / `quantile`)."""
    return _coerce(value, name="value", scalar_label="a number (int or float)", to_scalar=_python_number)


def _checked_int(value: object, *, name: str, expected: str = "an int") -> int:
    if (number := scalar_int(value)) is not None:
        return number
    msg = f"{name} should be {expected}, found {type(value)}"
    raise TypeError(msg)


def _checked_seed(seed: object) -> int | None:
    """A sampler `seed` the kwargs wire can carry, or `None` for OS entropy."""
    if seed is None:
        return None
    if not 0 <= (seed := _checked_int(seed, name="seed", expected="an int or None")) <= _MAX_WIRE_INT:
        msg = f"seed must be in [0, 2**63), got {seed}"
        raise ValueError(msg)
    return seed


def _checked_size(size: object) -> int:
    """A positive draw count. No maximum: only the plugin knows the row count, so it refuses what it cannot allocate."""
    if (size := _checked_int(size, name="size")) <= 0:
        msg = f"size must be a positive integer, got {size}"
        raise ValueError(msg)
    return size


def register_plugin(
    distribution: DistributionName,
    function: PluginFunction,
    args: IntoExprColumn | Iterable[IntoExprColumn],
    *,
    kwargs: Mapping[str, float | int | None] | None = None,
    scalar: bool = False,
) -> pl.Expr:
    """Register the Rust plugin `<distribution>_<function>`, or its `_scalar` twin when `scalar` is set.

    `is_elementwise=True` is fixed: every distribution plugin is per-row by contract, and an aggregating
    one would break `over` / `group_by`. `kwargs` carries only what cannot be column-valued: a sampler
    `seed`, a draw count `size`, and the constant parameters of a `_scalar` twin.
    """
    return register_plugin_function(
        plugin_path=_LIB,
        function_name=f"{distribution}_{function}_scalar" if scalar else f"{distribution}_{function}",
        args=args,
        kwargs=None if kwargs is None else dict(kwargs),
        is_elementwise=True,
    )


def _pair_or_struct(
    method: Literal["interval", "support"], lower: pl.Expr, upper: pl.Expr, *, as_struct: bool
) -> tuple[pl.Expr, pl.Expr] | pl.Expr:
    """The pair `<method>_lower`, `<method>_upper`, or one struct `method`, null where the bounds are null."""
    if as_struct:
        return register_plugin_function(
            plugin_path=_LIB, function_name="bounds_struct", args=(lower, upper), is_elementwise=True
        ).alias(method)
    return lower.alias(f"{method}_lower"), upper.alias(f"{method}_upper")


class _UnivariateDistribution(ABC):
    """A univariate probability distribution whose methods return polars expressions.

    Parameters may be Python scalars or `pl.Expr`, so one instance can describe a different
    distribution per row (`Normal(mu=pl.col("mu"), sigma=1.0)`). The interface mirrors
    `scipy.stats.rv_continuous` / `rv_discrete`.

    A public value-keyed method only coerces its argument; the `_x` hook it calls answers every row,
    null and `NaN` rows included. Every hook defaults to the Rust plugin `<name>_<method>`, so a
    subclass declares only its parameters, its validator, its support bounds and its closed-form moments.
    """

    _distribution_name: ClassVar[DistributionName]
    """Prefix of the distribution's Rust plugins: every one it calls is `<name>_<function>`."""

    _scalar_kwargs: dict[str, float | int] | None
    """Constant parameters for the `_scalar` fast paths, `None` when any parameter is column-valued.

    Set by each subclass at construction via `scalar_kwargs`, in `_param_exprs` order. Also the
    routing switch of every plugin call and the naming switch of the samplers: with no input column to
    inherit a name from, `sample` / `samples` are named after themselves.
    """

    @property
    @abstractmethod
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        """The coerced parameters in plugin-input order.

        The order is the contract: the Rust side reads the inputs positionally, and the output is
        named after the first expression (polars root-name semantics, pinned by `tests/distributions/naming_test.py`).
        """

    @property
    @abstractmethod
    def _validated_params(self) -> pl.Expr:
        """The validating plugin call that `_moment` gates on.

        A Rust plugin expr that raises on an invalid parameterisation and is null when any parameter
        is null; every validator returns non-null only when all its parameters are. Built with
        `_validated` (a reused quantity) or `_param_plugin` (the plugin's own output).
        """

    def __repr__(self) -> str:
        """One line shaped like the constructor call, e.g. `Normal(mu=0.0, sigma=col("s"))`.

        Constant parameters render from `_scalar_kwargs`, so the values stay exact. Column-valued ones
        render as `str` of their `_param_exprs` entry under the `__init__` parameter names.
        """
        cls = type(self)
        if (scalars := self._scalar_kwargs) is not None:
            params = ", ".join(f"{name}={value}" for name, value in scalars.items())
        else:
            _self, *names = inspect.signature(cls.__init__).parameters
            params = ", ".join(f"{name}={expr!s}" for name, expr in zip(names, self._param_exprs, strict=True))
        return f"{cls.__name__}({params})"

    def sample(self, seed: int | NumpyInteger | None = None) -> pl.Expr:
        """Draw one random variate per row.

        Output length follows the surrounding context (frame length under `select` / `with_columns`,
        partition length under `over` / `group_by`). Each row's draw derives from a sub-seed mixed from
        `seed` and the row's position, so the result is independent of chunking and thread scheduling.
        A context with no rows, `pl.select(...)` included, draws nothing.

        The position is the row's index, counted from zero, in the frame the sampler runs on. A filter
        before the sampler renumbers the rows it keeps, so they draw new values; a filter after it
        leaves every surviving row's draw unchanged. Under `over` / `group_by`, positions restart at
        zero in each group, so groups with the same parameters draw the same values: sample over the
        whole frame when each group needs its own draws.

        A row with an invalid parameter raises; a row with a null parameter yields null. The output is
        named `"sample"` when every parameter is constant; otherwise it follows the first parameter
        expression (polars root-name semantics, so `.name.*` modifiers keep working).

        Examples:
            Two sensors with the same parameters draw independently over the whole frame, and
            identically per sensor:

            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"sensor": ["a", "a", "b", "b"], "mu": [0.0, 10.0, 0.0, 10.0]})
            >>> draw = ps.Normal(mu="mu", sigma=1.0).sample(seed=7)
            >>> df.with_columns(whole_frame=draw, per_sensor=draw.over("sensor"))
            shape: (4, 4)
            ┌────────┬──────┬─────────────┬────────────┐
            │ sensor ┆ mu   ┆ whole_frame ┆ per_sensor │
            │ ---    ┆ ---  ┆ ---         ┆ ---        │
            │ str    ┆ f64  ┆ f64         ┆ f64        │
            ╞════════╪══════╪═════════════╪════════════╡
            │ a      ┆ 0.0  ┆ -0.433693   ┆ -0.433693  │
            │ a      ┆ 10.0 ┆ 10.62946    ┆ 10.62946   │
            │ b      ┆ 0.0  ┆ 0.0622      ┆ -0.433693  │
            │ b      ┆ 10.0 ┆ 11.078379   ┆ 10.62946   │
            └────────┴──────┴─────────────┴────────────┘
        """
        return self._draw("sample", seed=_checked_seed(seed))

    def samples(self, size: int | NumpyInteger, seed: int | NumpyInteger | None = None) -> pl.Expr:
        """Draw `size` random variates per row, as `Array(inner=<element dtype>, shape=size)`.

        Each row's draws are consecutive values from one per-row stream keyed by `seed` and the row's
        position, so `samples(size=1)` matches `sample` for the same seed and growing `size` extends
        each row's array without changing the existing draws. A null-parameter row yields a null array
        (outer validity), an invalid parameterisation raises. Output length and name follow `sample`; the name
        is `"samples"`.

        Positions follow `sample` too: a filter before the sampler renumbers the rows it keeps, and
        under `over` / `group_by` positions restart at zero in each group, so groups with the same
        parameters draw the same arrays.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"sensor": ["a", "a", "b", "b"], "mu": [0.0, 10.0, 0.0, 10.0]})
            >>> draws = ps.Normal(mu="mu", sigma=1.0).samples(2, seed=7)
            >>> df.with_columns(whole_frame=draws, per_sensor=draws.over("sensor"))
            shape: (4, 4)
            ┌────────┬──────┬────────────────────────┬────────────────────────┐
            │ sensor ┆ mu   ┆ whole_frame            ┆ per_sensor             │
            │ ---    ┆ ---  ┆ ---                    ┆ ---                    │
            │ str    ┆ f64  ┆ array[f64, 2]          ┆ array[f64, 2]          │
            ╞════════╪══════╪════════════════════════╪════════════════════════╡
            │ a      ┆ 0.0  ┆ [-0.433693, -0.386766] ┆ [-0.433693, -0.386766] │
            │ a      ┆ 10.0 ┆ [10.62946, 11.949499]  ┆ [10.62946, 11.949499]  │
            │ b      ┆ 0.0  ┆ [0.0622, -2.070752]    ┆ [-0.433693, -0.386766] │
            │ b      ┆ 10.0 ┆ [11.078379, 9.72781]   ┆ [10.62946, 11.949499]  │
            └────────┴──────┴────────────────────────┴────────────────────────┘
        """
        return self._draw("samples", size=_checked_size(size), seed=_checked_seed(seed))

    def sample_series(self, size: int | NumpyInteger, seed: int | NumpyInteger | None = None) -> pl.Series:
        """Draw `size` random variates, eagerly, as a `pl.Series` named `"sample"`.

        Bit-identical to `sample(seed)` evaluated on a `size`-row frame, values, name and dtype
        included, so the draws do not depend on chunking or threads. `size = 0` returns an empty Series
        of the sampler's dtype; `seed=None` draws from OS entropy.

        Parameters must be constant: a column-valued one, `pl.lit(...)` included, raises `TypeError`,
        since it needs a frame to evaluate against; draw with `df.select(dist.sample(...))` instead.
        """
        if self._scalar_kwargs is None:
            msg = (
                f"sample_series needs constant parameters, got {self!r}; "
                "for column-valued ones draw over a frame with `df.select(dist.sample(...))`"
            )
            raise TypeError(msg)
        if (size := _checked_int(size, name="size")) < 0:
            msg = f"size must be a non-negative integer, got {size}"
            raise ValueError(msg)
        expr = self._draw("sample", seed=_checked_seed(seed))
        return pl.select(pl.repeat(None, n=size, dtype=pl.Null())).select(expr).to_series()

    def _draw(self, function: SamplerFunction, **kwargs: int | None) -> pl.Expr:
        """Route a sampler: constant parameters ride in kwargs of the `_scalar` twin, columns cross FFI per row.

        Both twins seed by position and share one `draw`, so their output is bit-identical (pinned by
        `tests/property/sample_test.py`).
        """
        if self._scalar_kwargs is not None:
            return register_plugin(
                self._distribution_name,
                function,
                (ROW_INDEX_EXPR,),
                kwargs={**kwargs, **self._scalar_kwargs},
                scalar=True,
            ).alias(function)
        params = self._param_exprs
        return register_plugin(self._distribution_name, function, (*params, row_index_expr(params)), kwargs=kwargs)

    def _value_plugin(self, function: ValueFunction, value: pl.Expr) -> pl.Expr:
        """The value-keyed plugin `<name>_<function>(value, *params)`, or its `_scalar` twin.

        Parameters are validated inside the plugin, so every value-keyed method reports an invalid
        parameterisation and propagates nulls per row. The twin validates once and takes only `value`
        across FFI; both call one Rust body, so they are bit-identical.
        """
        if self._scalar_kwargs is not None:
            return register_plugin(self._distribution_name, function, (value,), kwargs=self._scalar_kwargs, scalar=True)
        return register_plugin(self._distribution_name, function, (value, *self._param_exprs))

    @property
    def _param_lits(self) -> list[pl.Expr]:
        """The constant parameters as length-1 literals, in `_param_exprs` order, so a plugin runs once."""
        assert self._scalar_kwargs is not None  # noqa: S101  # guarded by every caller
        return [pl.lit(value) for value in self._scalar_kwargs.values()]

    def _param_plugin(self, function: ParamFunction) -> pl.Expr:
        """The parameter-keyed plugin `<name>_<function>(*params)`: a validator, or a moment with no closed form.

        Column parameters run it per row; constant parameters run it once on length-1 literals, so
        the result is a scalar column. There is no `_scalar` twin.
        """
        args = self._param_exprs if self._scalar_kwargs is None else self._param_lits
        return register_plugin(self._distribution_name, function, args)

    def _validated(self, function: ValidatorFunction, quantity: pl.Expr) -> pl.Expr:
        """`quantity` behind the validating plugin `<name>_<function>`.

        With column parameters the plugin runs per row and its own output is returned. With constant
        parameters it runs once on length-1 literals and `quantity` (the same value recomputed in
        polars, e.g. `self._sigma`) is returned behind that gate, so the expression stays a scalar
        column. Both paths raise on the same parameters; they agree bit for bit except where polars
        folds the literal arithmetic with a different kernel than the length-n column.
        """
        if self._scalar_kwargs is None:
            return self._param_plugin(function)
        return pl.when(self._param_plugin(function).is_not_null()).then(quantity)

    def _moment(self, formula: pl.Expr | float) -> pl.Expr:
        """`formula` gated on `_validated_params`, so it raises on an invalid parameterisation and nulls on a null one.

        `formula` reads the ungated parameter exprs, through `as_float64` wherever it does arithmetic: the
        gate is the one validator mention, so a moment that names a parameter several times still crosses FFI once.
        """
        return pl.when(self._validated_params.is_not_null()).then(formula)

    def cdf(self, value: IntoFloatExpr) -> pl.Expr:
        """Cumulative distribution function, `P(X <= value)`. Nulls and NaNs in `value` are propagated."""
        return self._cdf(as_expr(value))

    def _cdf(self, value: pl.Expr) -> pl.Expr:
        return self._value_plugin("cdf", value)

    def log_cdf(self, value: IntoFloatExpr) -> pl.Expr:
        """Natural logarithm of the cdf. Nulls and NaNs in `value` are propagated."""
        return self._log_cdf(as_expr(value))

    def _log_cdf(self, value: pl.Expr) -> pl.Expr:
        """`<name>_ln_cdf`, a stable form; a distribution without one overrides with `self._cdf(value).log()`."""
        return self._value_plugin("ln_cdf", value)

    def sf(self, value: IntoFloatExpr) -> pl.Expr:
        """Survival function, `P(X > value) = 1 - cdf(value)`. Nulls and NaNs in `value` are propagated."""
        return self._sf(as_expr(value))

    def _sf(self, value: pl.Expr) -> pl.Expr:
        return self._value_plugin("sf", value)

    def log_sf(self, value: IntoFloatExpr) -> pl.Expr:
        """Natural logarithm of the survival function. Nulls and NaNs in `value` are propagated."""
        return self._log_sf(as_expr(value))

    def _log_sf(self, value: pl.Expr) -> pl.Expr:
        return self._value_plugin("ln_sf", value)

    def log_likelihood(self, value: IntoFloatExpr) -> pl.Expr:
        """Sum of `log_pdf` or `log_pmf` over a sample: one value per group in `agg` and `over`.

        Null values are dropped and a `NaN` gives `NaN`. A value outside the support gives `-inf`, one with an infinite
        density gives `inf`, and the two together give `NaN`.

        Null for a sample with no values, and where a value has a null parameter, as in a group that `fit` has no
        estimate for.

        To leave values out, filter the frame, not `value` alone: a single value left beside a column of parameters
        can be scored once per row.

        Examples:
            Score each sensor against a baseline that was not fitted on this sample:

            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"sensor": ["a"] * 4 + ["b"], "x": [0.2, 0.5, 1.1, 4.0, 3.0]})
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Gamma(shape=2.0, rate=1.0).log_likelihood("x"))
            shape: (2, 2)
            ┌────────┬───────────┐
            │ sensor ┆ x         │
            │ ---    ┆ ---       │
            │ str    ┆ f64       │
            ╞════════╪═══════════╡
            │ a      ┆ -6.620981 │
            │ b      ┆ -1.901388 │
            └────────┴───────────┘

            At its own estimate, `fit` returns the same sum with `diagnostics=True`. Compare two distributions by AIC,
            `2 * k - 2 * log_likelihood` for `k` fitted parameters: lower is better. Sensor `b` has one value, so `fit`
            has no estimate and its AIC is null.

            >>> df.group_by("sensor", maintain_order=True).agg(
            ...     gamma=2 * 2 - 2 * ps.Gamma.fit("x", diagnostics=True).struct.field("log_likelihood"),
            ...     normal=2 * 2 - 2 * ps.Normal.fit("x", diagnostics=True).struct.field("log_likelihood"),
            ... )
            shape: (2, 3)
            ┌────────┬───────────┬──────────┐
            │ sensor ┆ gamma     ┆ normal   │
            │ ---    ┆ ---       ┆ ---      │
            │ str    ┆ f64       ┆ f64      │
            ╞════════╪═══════════╪══════════╡
            │ a      ┆ 14.972507 ┆ 18.63503 │
            │ b      ┆ null      ┆ null     │
            └────────┴───────────┴──────────┘
        """
        value = as_expr(value)
        has_value = value.is_not_null()
        # `all_horizontal` would merge the columns of a multi-column `value`, and older polars panics on a condition
        # over constant parameters alone: fold from `has_value`.
        is_scored = reduce(operator.and_, (param.is_not_null() for param in self._param_exprs), has_value)
        lacks_parameter = has_value & ~is_scored
        # Not read off the log densities: polars can run their plugin once per mention.
        is_complete = (lacks_parameter.sum() == 0) & (is_scored.sum() > 0)
        return pl.when(is_complete).then(self._log_density(value).sum())

    @abstractmethod
    def _log_density(self, value: pl.Expr) -> pl.Expr:
        """`_log_pdf` or `_log_pmf`."""

    def ppf(self, quantile: IntoFloatExpr) -> pl.Expr:
        """Percent point function (inverse cdf).

        A `quantile` outside `[0, 1]` yields **null**. Nulls are propagated and a `NaN` quantile yields
        `NaN`, matching scipy.
        """
        return self._ppf(as_expr(quantile))

    def _ppf(self, quantile: pl.Expr) -> pl.Expr:
        return self._value_plugin("ppf", quantile)

    def isf(self, quantile: IntoFloatExpr) -> pl.Expr:
        """Inverse survival function, the value `x` with `sf(x) == quantile`.

        Same domain contract as `ppf`, with the endpoints reversed: `quantile` outside `[0, 1]` yields
        null, nulls propagate, `NaN` yields `NaN`.
        """
        return self._isf(as_expr(quantile))

    def _isf(self, quantile: pl.Expr) -> pl.Expr:
        """`<name>_isf`, solved against `quantile` itself: `ppf(1 - quantile)` quantises a small quantile first."""
        return self._value_plugin("isf", quantile)

    @overload
    def interval(self, confidence: IntoFloatExpr, *, as_struct: Literal[False] = False) -> tuple[pl.Expr, pl.Expr]: ...

    @overload
    def interval(self, confidence: IntoFloatExpr, *, as_struct: Literal[True]) -> pl.Expr: ...

    @overload
    def interval(self, confidence: IntoFloatExpr, *, as_struct: bool) -> tuple[pl.Expr, pl.Expr] | pl.Expr: ...

    def interval(self, confidence: IntoFloatExpr, *, as_struct: bool = False) -> tuple[pl.Expr, pl.Expr] | pl.Expr:
        """Equal-tailed interval, as two expressions named `interval_lower` and `interval_upper`.

        With `as_struct=True`, one struct expression named `interval`, with fields `lower` and `upper`.

        The bounds are `ppf(tail)` and `isf(tail)`, with `tail = (1 - confidence) / 2`. They hold `confidence` of
        the mass, or more for a discrete distribution, whose bounds are support points.

        `interval(1)` equals `support()`, though a point mass such as `Geometric(1.0)` can give its one point.
        `interval(0)` is `(ppf(0.5), isf(0.5))`, and rounding can leave `lower` just above `upper`.

        A `confidence` outside `[0, 1]` or `NaN` raises: `ValueError` at the call for a number, `ComputeError` at
        evaluation for a column. A null nulls both bounds on its row, or the whole struct.

        Examples:
            The same reading, judged at two levels:

            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"reading": [9.0, 14.5, 14.5], "confidence": [0.5, 0.95, 0.99]})
            >>> lower, upper = ps.Normal(mu=10.0, sigma=2.0).interval("confidence")
            >>> df.with_columns(lower, upper, inside=pl.col("reading").is_between(lower, upper))
            shape: (3, 5)
            ┌─────────┬────────────┬────────────────┬────────────────┬────────┐
            │ reading ┆ confidence ┆ interval_lower ┆ interval_upper ┆ inside │
            │ ---     ┆ ---        ┆ ---            ┆ ---            ┆ ---    │
            │ f64     ┆ f64        ┆ f64            ┆ f64            ┆ bool   │
            ╞═════════╪════════════╪════════════════╪════════════════╪════════╡
            │ 9.0     ┆ 0.5        ┆ 8.65102        ┆ 11.34898       ┆ true   │
            │ 14.5    ┆ 0.95       ┆ 6.080072       ┆ 13.919928      ┆ false  │
            │ 14.5    ┆ 0.99       ┆ 4.848341       ┆ 15.151659      ┆ true   │
            └─────────┴────────────┴────────────────┴────────────────┴────────┘

            Two levels side by side:

            >>> norm = ps.Normal(mu=10.0, sigma=2.0)
            >>> pl.select(ci50=norm.interval(0.5, as_struct=True), ci95=norm.interval(0.95, as_struct=True))
            shape: (1, 2)
            ┌────────────────────┬──────────────────────┐
            │ ci50               ┆ ci95                 │
            │ ---                ┆ ---                  │
            │ struct[2]          ┆ struct[2]            │
            ╞════════════════════╪══════════════════════╡
            │ {8.65102,11.34898} ┆ {6.080072,13.919928} │
            └────────────────────┴──────────────────────┘
        """
        if (level := _python_number(confidence)) is not None:
            if not 0 <= level <= 1:
                msg = f"confidence must be in [0, 1], got {level}"
                raise ValueError(msg)
            tail = pl.lit((1 - level) / 2)
        else:
            tail = register_plugin_function(
                plugin_path=_LIB,
                function_name="interval_tail",
                args=(coerce_float(confidence, name="confidence"),),
                is_elementwise=True,
            )
        return _pair_or_struct("interval", self._ppf(tail), self._isf(tail), as_struct=as_struct)

    @abstractmethod
    def mean(self) -> pl.Expr:
        """Expected value `E[X]`."""

    @abstractmethod
    def variance(self) -> pl.Expr:
        """Variance `Var[X] = E[(X - E[X])^2]`."""

    def std(self) -> pl.Expr:
        """Standard deviation, `sqrt(variance)`."""
        return self.variance().sqrt()

    def median(self) -> pl.Expr:
        """Median, `ppf(0.5)`."""
        return self._ppf(as_expr(0.5))

    @abstractmethod
    def entropy(self) -> pl.Expr:
        """Differential or Shannon entropy, in nats."""

    @overload
    def support(self, *, as_struct: Literal[False] = False) -> tuple[pl.Expr, pl.Expr]: ...

    @overload
    def support(self, *, as_struct: Literal[True]) -> pl.Expr: ...

    @overload
    def support(self, *, as_struct: bool) -> tuple[pl.Expr, pl.Expr] | pl.Expr: ...

    def support(self, *, as_struct: bool = False) -> tuple[pl.Expr, pl.Expr] | pl.Expr:
        """Bounds of the support, as two `Float64` expressions named `support_lower` and `support_upper`.

        With `as_struct=True`, one struct expression named `support`, with fields `lower` and `upper`.

        An unbounded side is `-inf` / `inf`, and an integer bound rounds above `2**53`. An invalid parameterisation
        raises; a null parameter nulls both bounds on its row, or the whole struct. Constant parameters give length-1
        expressions.

        Whether an endpoint belongs to the support is left to `is_between(..., closed=...)`: `Gamma`'s density at `0`
        is finite only for `shape >= 1`.

        `clip` casts the bounds to the column's dtype and no integer holds `inf`, so cast an integer column to `Float64`
        first. It leaves a row with null bounds unclipped.

        Examples:
            Keep each reading that lies inside its own row's range:

            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"x": [0.5, 3.0, 9.0], "lo": [0.0, 1.0, 2.0], "hi": [1.0, 2.0, 10.0]})
            >>> df.filter(pl.col("x").is_between(*ps.Uniform(min="lo", max="hi").support()))
            shape: (2, 3)
            ┌─────┬─────┬──────┐
            │ x   ┆ lo  ┆ hi   │
            │ --- ┆ --- ┆ ---  │
            │ f64 ┆ f64 ┆ f64  │
            ╞═════╪═════╪══════╡
            │ 0.5 ┆ 0.0 ┆ 1.0  │
            │ 9.0 ┆ 2.0 ┆ 10.0 │
            └─────┴─────┴──────┘
        """
        lower, upper = self._support()
        return _pair_or_struct(
            "support",
            self._moment(lower).cast(pl.Float64),
            self._moment(upper).cast(pl.Float64),
            as_struct=as_struct,
        )

    @abstractmethod
    def _support(self) -> tuple[float | pl.Expr, float | pl.Expr]:
        """`(lower, upper)` as constants or raw parameter exprs; `support` gates, casts and names them."""


class DiscreteDistribution(_UnivariateDistribution, ABC):
    """Abstract base class for discrete univariate distributions."""

    def pmf(self, value: IntoFloatExpr) -> pl.Expr:
        """Probability mass function, `P(X = value)`. Nulls and NaNs in `value` are propagated."""
        return self._pmf(as_expr(value))

    def _pmf(self, value: pl.Expr) -> pl.Expr:
        return self._value_plugin("pmf", value)

    def log_pmf(self, value: IntoFloatExpr) -> pl.Expr:
        """Natural logarithm of the pmf. Nulls and NaNs in `value` are propagated."""
        return self._log_pmf(as_expr(value))

    def _log_pmf(self, value: pl.Expr) -> pl.Expr:
        return self._value_plugin("ln_pmf", value)

    def _log_density(self, value: pl.Expr) -> pl.Expr:
        return self._log_pmf(value)


class ContinuousDistribution(_UnivariateDistribution, ABC):
    """Abstract base class for continuous univariate distributions."""

    # Not on `DiscreteDistribution`: `Binomial.fit` also takes `n`.
    @classmethod
    @abstractmethod
    def fit(cls, value: IntoExprColumn, *, strict: bool = False, diagnostics: bool = False) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct of the constructor's parameters.

        Arguments:
            value: A numeric column. Nulls are dropped.
            strict: Whether a group with no estimate raises ``ComputeError`` instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.
        """

    def pdf(self, value: IntoFloatExpr) -> pl.Expr:
        """Probability density function evaluated at `value`. Nulls and NaNs in `value` are propagated."""
        return self._pdf(as_expr(value))

    def _pdf(self, value: pl.Expr) -> pl.Expr:
        return self._value_plugin("pdf", value)

    def log_pdf(self, value: IntoFloatExpr) -> pl.Expr:
        """Natural logarithm of the pdf. Nulls and NaNs in `value` are propagated."""
        return self._log_pdf(as_expr(value))

    def _log_pdf(self, value: pl.Expr) -> pl.Expr:
        return self._value_plugin("ln_pdf", value)

    def _log_density(self, value: pl.Expr) -> pl.Expr:
        return self._log_pdf(value)


def is_discrete(obj: object, /) -> TypeIs[DiscreteDistribution]:
    """Whether ``obj`` is a discrete distribution.

    Narrowing guard: on the true branch a type checker sees ``obj`` as a
    ``DiscreteDistribution``, so ``pmf`` / ``log_pmf`` are reachable without a cast, and on the
    false branch it drops ``DiscreteDistribution`` from the type.

    Arguments:
        obj: Any object.

    Returns:
        ``True`` if ``obj`` is an instance of ``DiscreteDistribution``.

    Examples:
        >>> import polars_stats as ps
        >>> ps.is_discrete(ps.Binomial(10, 0.5))
        True
        >>> ps.is_discrete(ps.Normal())
        False

        Dispatching on the kind picks the density method that exists:

        >>> import polars as pl
        >>> def density(dist: ps.DiscreteDistribution | ps.ContinuousDistribution, value: str):
        ...     return dist.pmf(value) if ps.is_discrete(dist) else dist.pdf(value)
        >>> pl.DataFrame({"x": [0.0, 1.0]}).select(density(ps.Binomial(10, 0.5), "x"))
        shape: (2, 1)
        ┌──────────┐
        │ x        │
        │ ---      │
        │ f64      │
        ╞══════════╡
        │ 0.000977 │
        │ 0.009766 │
        └──────────┘
    """
    return isinstance(obj, DiscreteDistribution)


def is_continuous(obj: object, /) -> TypeIs[ContinuousDistribution]:
    """Whether ``obj`` is a continuous distribution.

    The counterpart of [`is_discrete`][polars_stats.is_discrete]: the two kinds are disjoint, so
    exactly one of the guards holds for any distribution in this package.

    Arguments:
        obj: Any object.

    Returns:
        ``True`` if ``obj`` is an instance of ``ContinuousDistribution``.

    Examples:
        >>> import polars_stats as ps
        >>> ps.is_continuous(ps.Normal())
        True
        >>> ps.is_continuous(ps.Binomial(10, 0.5))
        False

        The guard narrows, so ``pdf`` type checks inside the branch:

        >>> import polars as pl
        >>> dist = ps.Normal(mu=0.0, sigma=1.0)
        >>> if ps.is_continuous(dist):
        ...     print(round(pl.DataFrame({"x": [0.0]}).select(dist.pdf("x")).item(), 6))
        0.398942
    """
    return isinstance(obj, ContinuousDistribution)
