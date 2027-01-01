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
    deviations,
    fit_struct,
    fixed_float,
    fixed_or_estimated,
    refuse_all_fixed,
)

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, FixedFloat, IntoExprColumn, IntoFloatExpr

_LOG_TWO_E = 1.0 + math.log(2.0)
"""`ln(2 e)`, summed with `log(scale)`: the product `2 e scale` overflows above `scale ~ 3.3e307`, where the entropy is
still only 709.8."""


class Laplace(ContinuousDistribution):
    """Laplace (double exponential) distribution with location ``loc`` and scale ``scale``.

    Equivalent to ``scipy.stats.laplace(loc=loc, scale=scale)``.

    Arguments:
        loc: Location parameter, the mean, median and mode. Either a Python ``float`` or an ``IntoExprColumn``
            (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one location per row.
        scale: Scale parameter, with ``scale > 0``. Same accepted types as ``loc``.

    An invalid scale (``scale <= 0`` or a non-finite parameter) is not checked at construction; it raises
    ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Null parameters propagate to null.
    """

    _loc: pl.Expr
    _scale: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "laplace"

    def __init__(self, loc: IntoFloatExpr = 0.0, scale: IntoFloatExpr = 1.0) -> None:
        self._loc = coerce_float(loc, name="loc")
        self._scale = coerce_float(scale, name="scale")
        self._scalar_kwargs = scalar_kwargs(loc=scalar_float(loc), scale=scalar_float(scale))

    @classmethod
    def fit(
        cls,
        value: IntoExprColumn,
        *,
        loc: FixedFloat | None = None,
        scale: FixedFloat | None = None,
        strict: bool = False,
        diagnostics: bool = False,
    ) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        ``loc`` is the median, ``scale`` the mean absolute deviation from it.

        Arguments:
            value: A numeric column. Nulls are dropped, and an infinity raises ``ComputeError``. A ``NaN`` makes the
                estimates ``NaN``.
            loc: The location, if it is known. ``scale`` is then the mean absolute deviation from it.
            scale: The scale, if it is known.
            strict: Whether a group with no estimate, such as an empty one or a constant one with no parameter given,
                raises ``ComputeError`` instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"sensor": ["a", "a", "a", "b", "b", "b"], "error": [-1.0, 0.5, 1.0, 2.0, 3.0, 7.0]})
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Laplace.fit("error")).unnest("error")
            shape: (2, 3)
            ┌────────┬─────┬──────────┐
            │ sensor ┆ loc ┆ scale    │
            │ ---    ┆ --- ┆ ---      │
            │ str    ┆ f64 ┆ f64      │
            ╞════════╪═════╪══════════╡
            │ a      ┆ 0.5 ┆ 0.666667 │
            │ b      ┆ 3.0 ┆ 1.666667 │
            └────────┴─────┴──────────┘
        """
        loc = fixed_float(loc, name="loc", rule="finite")
        scale = fixed_float(scale, name="scale", rule="positive")
        refuse_all_fixed(cls, loc, scale)
        x = checked_float64(value)
        location = fixed_or_estimated(loc, x.median(), "finite")
        spread = deviations(x, location.value).abs().mean()
        return fit_struct(
            cls,
            x,
            {"loc": location, "scale": fixed_or_estimated(scale, spread, "positive")},
            support="finite",
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._loc, self._scale)

    def _support(self) -> tuple[float, float]:
        return (-math.inf, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("scale", self._scale)

    def mean(self) -> pl.Expr:
        """Expected value, ``loc``."""
        return self._moment(self._loc)

    def variance(self) -> pl.Expr:
        """Variance, ``2 * scale ** 2``."""
        return self._moment(as_float64(self._scale) ** 2 * 2.0)

    def std(self) -> pl.Expr:
        """Standard deviation, ``sqrt(2) * scale``.

        Not ``variance().sqrt()``: squaring and unsquaring ``scale`` saturates across roughly 300 decades.
        """
        return self._moment(as_float64(self._scale) * math.sqrt(2.0))

    def median(self) -> pl.Expr:
        """Median, ``loc``."""
        return self._moment(self._loc)

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``log(2 * e * scale)``."""
        return self._moment(_LOG_TWO_E + as_float64(self._scale).log())
