from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import (
    ONE_TWELFTH,
    ContinuousDistribution,
    coerce_float,
    scalar_float,
    scalar_kwargs,
)
from polars_stats.distributions._fit import (
    checked_float64,
    fit_struct,
    fixed_float,
    fixed_or_estimated,
    refuse_all_fixed,
)

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, FixedFloat, IntoExprColumn, IntoFloatExpr

_ROOT_ONE_TWELFTH = math.sqrt(ONE_TWELFTH)
"""`1 / sqrt(12)`, multiplied by for the reason `ONE_TWELFTH` is."""


class Uniform(ContinuousDistribution):
    """Continuous uniform distribution over ``[min, max]``.

    Equivalent to ``scipy.stats.uniform(loc=min, scale=max - min)``.

    Following scipy, the density, cdf and the other closed forms treat the support as the closed interval ``[min, max]``
    (so ``pdf(max) == 1 / (max - min)``); the ``sample`` plugin draws on the half-open ``[min, max)``.

    Arguments:
        min: Lower bound. Either a Python ``float`` or an ``IntoExprColumn`` (``pl.Expr``,
            ``pl.Series`` or column name ``str``) carrying one bound per row.
        max: Upper bound, with ``max > min``. Same accepted types as ``min``.

    An invalid parameterisation (``max <= min``, a non-finite bound, or a width ``max - min`` overflowing
    ``float64``) is not checked at construction; it raises ``InvalidOperation`` (a ``ComputeError``) when any
    method is evaluated. A null bound nulls every method, on the support and off it.
    """

    _min: pl.Expr
    _max: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "uniform"

    def __init__(self, min: IntoFloatExpr, max: IntoFloatExpr) -> None:  # noqa: A002
        self._min = coerce_float(min, name="min")
        self._max = coerce_float(max, name="max")
        self._scalar_kwargs = scalar_kwargs(min=scalar_float(min), max=scalar_float(max))

    @classmethod
    def fit(
        cls,
        value: IntoExprColumn,
        *,
        min: FixedFloat | None = None,  # noqa: A002
        max: FixedFloat | None = None,  # noqa: A002
        strict: bool = False,
        diagnostics: bool = False,
    ) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct. A bound that is not given is that of the sample.

        Arguments:
            value: A numeric column. Nulls are dropped, and an infinity raises ``ComputeError``. A ``NaN`` makes the
                estimates ``NaN``.
            min: The lower bound, if it is known. A value below it raises ``ComputeError``.
            max: The upper bound, if it is known. A value above it raises ``ComputeError``.
            strict: Whether to raise ``ComputeError`` on a group with no estimate, such as an empty one or one where
                every value equals one bound, instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"line": ["a", "a", "a", "b", "b", "b"], "delay": [0.5, 2.5, 1.0, 3.0, 4.5, 3.5]})
            >>> df.group_by("line", maintain_order=True).agg(ps.Uniform.fit("delay")).unnest("delay")
            shape: (2, 3)
            ┌──────┬─────┬─────┐
            │ line ┆ min ┆ max │
            │ ---  ┆ --- ┆ --- │
            │ str  ┆ f64 ┆ f64 │
            ╞══════╪═════╪═════╡
            │ a    ┆ 0.5 ┆ 2.5 │
            │ b    ┆ 3.0 ┆ 4.5 │
            └──────┴─────┴─────┘
        """
        fixed_min = fixed_float(min, name="min", rule="finite")
        fixed_max = fixed_float(max, name="max", rule="finite")
        refuse_all_fixed(cls, fixed_min, fixed_max)
        x = checked_float64(value)
        low, high = fixed_or_estimated(fixed_min, x.min(), "finite"), fixed_or_estimated(fixed_max, x.max(), "finite")
        support, outside_support = "finite", None
        if fixed_min is not None:
            support, outside_support = f"finite and at least {fixed_min}", x < fixed_min
        elif fixed_max is not None:
            support, outside_support = f"finite and at most {fixed_max}", x > fixed_max
        return fit_struct(
            cls,
            x,
            {"min": low, "max": high},
            support=support,
            outside_support=outside_support,
            usable=(high.value - low.value).is_between(0, math.inf, closed="none"),
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._min, self._max)

    def _support(self) -> tuple[pl.Expr, pl.Expr]:
        return (self._min, self._max)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("range", self._max - self._min)

    @property
    def range(self) -> pl.Expr:
        """Width of the support, ``max - min``, validated in Rust; the moments derive from it."""
        return self._validated_params

    def mean(self) -> pl.Expr:
        """Expected value, ``(min + max) / 2``."""
        return self._min + self.range / 2

    def variance(self) -> pl.Expr:
        """Variance, ``(max - min)^2 / 12``."""
        return self.range**2 * ONE_TWELFTH

    def std(self) -> pl.Expr:
        """Standard deviation, ``(max - min) / sqrt(12)``.

        Not ``variance().sqrt()``: squaring and unsquaring the span saturates about 300 decades earlier.
        """
        return self.range * _ROOT_ONE_TWELFTH

    def median(self) -> pl.Expr:
        """Median, ``(min + max) / 2``."""
        return self._min + self.range / 2

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``log(max - min)``."""
        return self.range.log()
