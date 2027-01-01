from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import (
    ContinuousDistribution,
    as_float64,
    coerce_float,
    scalar_float,
    scalar_kwargs,
)
from polars_stats.distributions._fit import (
    checked_float64,
    fit_struct,
    fixed_float,
    fixed_or_estimated,
    log_ratio,
    refuse_all_fixed,
)

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, FixedFloat, IntoExprColumn, IntoFloatExpr


class Pareto(ContinuousDistribution):
    """Pareto (type I) distribution with scale ``scale`` and shape ``shape``, on the support ``x >= scale``.

    Equivalent to ``scipy.stats.pareto(b=shape, scale=scale)``: scipy's shape ``b`` is ``shape`` here, and the two
    arguments are in the opposite order, so pass both by keyword.

    Arguments:
        scale: Scale parameter ``x_m``, the lower bound of the support and the mode, with ``scale > 0``. Either a
            Python ``float`` or an ``IntoExprColumn`` (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one
            scale per row.
        shape: Shape parameter ``alpha``, the tail index (``sf(x) = (scale / x) ** shape``), with ``shape > 0``. Same
            accepted types as ``scale``.

    ``mean()`` is **``+inf``** for ``shape <= 1`` and ``variance()`` / ``std()`` for ``shape <= 2``, where the
    integral diverges, as in scipy.

    An invalid parameterisation (``scale <= 0``, ``shape <= 0`` or a non-finite parameter) is not checked at
    construction; it raises ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Below the support
    ``pdf`` and ``cdf`` are ``0`` and ``sf`` is ``1``. A null parameter nulls every method, on the support and below it.
    """

    _scale: pl.Expr
    _shape: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "pareto"

    def __init__(self, scale: IntoFloatExpr, shape: IntoFloatExpr) -> None:
        self._scale = coerce_float(scale, name="scale")
        self._shape = coerce_float(shape, name="shape")
        self._scalar_kwargs = scalar_kwargs(scale=scalar_float(scale), shape=scalar_float(shape))

    @classmethod
    def fit(
        cls,
        value: IntoExprColumn,
        *,
        scale: FixedFloat | None = None,
        shape: FixedFloat | None = None,
        strict: bool = False,
        diagnostics: bool = False,
    ) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        ``scale`` is the minimum, ``shape`` is ``1 / mean(ln(x / scale))``.

        Arguments:
            value: A numeric column. Nulls are dropped, and a value that is not positive and finite raises
                ``ComputeError``. A ``NaN`` makes the estimates ``NaN``.
            scale: The lower end of the support, if it is known. A value below it raises ``ComputeError``.
            shape: The tail exponent, if it is known.
            strict: Whether to raise ``ComputeError`` on a group with no estimate, such as an empty one or one where
                every value equals ``scale``, instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"city": ["a", "a", "a", "b", "b", "b"], "income": [1.0, 2.0, 4.0, 3.0, 3.5, 5.0]})
            >>> df.group_by("city", maintain_order=True).agg(ps.Pareto.fit("income")).unnest("income")
            shape: (2, 3)
            ┌──────┬───────┬──────────┐
            │ city ┆ scale ┆ shape    │
            │ ---  ┆ ---   ┆ ---      │
            │ str  ┆ f64   ┆ f64      │
            ╞══════╪═══════╪══════════╡
            │ a    ┆ 1.0   ┆ 1.442695 │
            │ b    ┆ 3.0   ┆ 4.511439 │
            └──────┴───────┴──────────┘
        """
        scale = fixed_float(scale, name="scale", rule="positive")
        shape = fixed_float(shape, name="shape", rule="positive")
        refuse_all_fixed(cls, scale, shape)
        x = checked_float64(value)
        smallest = x.min()
        estimated_shape = 1 / log_ratio(x, smallest if scale is None else scale).mean()
        return fit_struct(
            cls,
            x,
            {
                "scale": fixed_or_estimated(scale, smallest, "positive"),
                "shape": fixed_or_estimated(shape, estimated_shape, "positive"),
            },
            support="positive and finite" if scale is None else f"finite and at least {scale}",
            outside_support=x <= 0 if scale is None else x < scale,
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._scale, self._shape)

    def _support(self) -> tuple[pl.Expr, float]:
        return (self._scale, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("shape", self._shape)

    def mean(self) -> pl.Expr:
        """Expected value, ``shape * scale / (shape - 1)`` for ``shape > 1``, else ``+inf``."""
        return self._param_plugin("mean")

    def variance(self) -> pl.Expr:
        """Variance, ``scale**2 * shape / ((shape - 1)**2 * (shape - 2))`` for ``shape > 2``, else ``+inf``."""
        return self._param_plugin("variance")

    def std(self) -> pl.Expr:
        """Standard deviation, ``scale / (shape - 1) * sqrt(shape / (shape - 2))`` for ``shape > 2``, else ``+inf``.

        Not ``variance().sqrt()``: squaring and unsquaring the scale saturates about 300 decades earlier.
        """
        return self._param_plugin("std")

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``log(scale / shape) + 1 / shape + 1``.

        Summed as ``log(scale) - log(shape)``: the ratio over- and underflows where neither log does.
        """
        shape = as_float64(self._shape)
        return self._moment(as_float64(self._scale).log() - shape.log() + 1 / shape + 1)
