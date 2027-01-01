from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import (
    UNDEFINED_MOMENT,
    ContinuousDistribution,
    as_float64,
    coerce_float,
    scalar_float,
    scalar_kwargs,
)
from polars_stats.distributions._fit import fit_sample, fixed_float

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, FixedFloat, IntoExprColumn, IntoFloatExpr

_LOG_FOUR_PI = math.log(4 * math.pi)
"""Added to `log(scale)` rather than multiplied into it: `log(4 pi scale)` overflows above `scale ~ 1.43e307`, where
the true entropy is only 709.8."""


class Cauchy(ContinuousDistribution):
    """Cauchy distribution with location ``loc`` and scale ``scale``.

    Equivalent to ``scipy.stats.cauchy(loc=loc, scale=scale)``.

    Arguments:
        loc: Location parameter, the median and the mode. Either a Python ``float`` or an ``IntoExprColumn``
            (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one location per row.
        scale: Scale parameter, the half-width at half-maximum, with ``scale > 0``. Same accepted types as ``loc``.

    Cauchy has no moments of any order, so ``mean()``, ``variance()`` and ``std()`` are **null** where scipy
    returns ``nan``. All three still validate: an invalid ``scale`` raises rather than nulling.

    An invalid scale (``scale <= 0`` or a non-finite parameter) is not checked at construction; it raises
    ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Null parameters propagate to null.
    """

    _loc: pl.Expr
    _scale: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "cauchy"

    def __init__(self, loc: IntoFloatExpr, scale: IntoFloatExpr) -> None:
        self._loc = coerce_float(loc, name="loc")
        self._scale = coerce_float(scale, name="scale")
        self._scalar_kwargs = scalar_kwargs(loc=scalar_float(loc), scale=scalar_float(scale))

    @classmethod
    def fit(
        cls,
        value: IntoExprColumn,
        *,
        loc: FixedFloat | None = None,
        strict: bool = False,
        diagnostics: bool = False,
    ) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        Arguments:
            value: A numeric column. Nulls are dropped, and an infinite value raises ``ComputeError``. A ``NaN`` makes
                the estimates ``NaN``.
            loc: The location, if it is known.
            strict: Whether to raise ``ComputeError`` on a group with no estimate, instead of giving null fields. Such a
                group is empty, or one value makes up at least half of it, as in any group of one or two values. Beside
                a fixed ``loc``, only the values equal to it count.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame(
            ...     {"sensor": ["a"] * 4 + ["b"] * 4, "reading": [1.0, 2.0, 4.0, 3.0, 10.0, 20.0, 80.0, 15.0]}
            ... )
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Cauchy.fit("reading")).unnest("reading")
            shape: (2, 3)
            ┌────────┬───────────┬──────────┐
            │ sensor ┆ loc       ┆ scale    │
            │ ---    ┆ ---       ┆ ---      │
            │ str    ┆ f64       ┆ f64      │
            ╞════════╪═══════════╪══════════╡
            │ a      ┆ 2.5       ┆ 0.866025 │
            │ b      ┆ 15.384615 ┆ 4.985185 │
            └────────┴───────────┴──────────┘
        """
        loc = fixed_float(loc, name="loc", rule="finite")
        return fit_sample(cls, value, fixed=(loc, None), strict=strict, diagnostics=diagnostics)

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._loc, self._scale)

    def _support(self) -> tuple[float, float]:
        return (-math.inf, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("scale", self._scale)

    def mean(self) -> pl.Expr:
        """Undefined, so **null** on every valid row; an invalid ``scale`` still raises."""
        return self._moment(UNDEFINED_MOMENT)

    def variance(self) -> pl.Expr:
        """Undefined, so **null** on every valid row; an invalid ``scale`` still raises."""
        return self._moment(UNDEFINED_MOMENT)

    def median(self) -> pl.Expr:
        """Median, ``loc``."""
        return self._moment(self._loc)

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``log(4 * pi * scale)``."""
        return self._moment(_LOG_FOUR_PI + as_float64(self._scale).log())
