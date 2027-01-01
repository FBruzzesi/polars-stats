from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import (
    EULER_GAMMA,
    ContinuousDistribution,
    as_float64,
    coerce_float,
    scalar_float,
    scalar_kwargs,
)
from polars_stats.distributions._fit import (
    checked_float64,
    fit_sample,
    fit_struct,
    fixed_estimate,
    fixed_float,
    refuse_all_fixed,
)

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, FixedFloat, IntoExprColumn, IntoFloatExpr


class Gumbel(ContinuousDistribution):
    """Gumbel (maximum extreme value, type I) distribution with location ``loc`` and scale ``scale``.

    Equivalent to ``scipy.stats.gumbel_r(loc=loc, scale=scale)``. ``scipy.stats.gumbel_l(loc, scale)``, the minimum
    variant, is ``-X`` for ``X ~ Gumbel(loc=-loc, scale=scale)``.

    Arguments:
        loc: Location parameter, the mode. Either a Python ``float`` or an ``IntoExprColumn`` (``pl.Expr``,
            ``pl.Series`` or column name ``str``) carrying one location per row.
        scale: Scale parameter, with ``scale > 0``. Same accepted types as ``loc``.

    An invalid scale (``scale <= 0`` or a non-finite parameter) is not checked at construction; it raises
    ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Null parameters propagate to null.
    """

    _loc: pl.Expr
    _scale: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "gumbel"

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

        ``scale`` solves ``scale = mean(x) - sum(x * w) / sum(w)`` for ``w = exp(-x / scale)``, and ``loc`` is
        ``-scale * log(mean(w))``.

        Arguments:
            value: A numeric column. Nulls are dropped, and an infinite value raises ``ComputeError``. A ``NaN`` makes
                the estimates ``NaN``.
            loc: The location, if it is known. ``scale`` then solves ``scale = mean(d * (1 - exp(-d / scale)))`` for
                ``d = x - loc``.
            scale: The scale, if it is known. ``loc`` is then ``-scale * log(mean(exp(-x / scale)))``.
            strict: Whether a group with no estimate (empty, constant with no parameter given, or with every value
                equal to ``loc``) raises ``ComputeError`` instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"sensor": ["a"] * 3 + ["b"] * 3, "reading": [1.0, 2.0, 4.0, 10.0, 20.0, 80.0]})
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Gumbel.fit("reading")).unnest("reading")
            shape: (2, 3)
            ┌────────┬───────────┬───────────┐
            │ sensor ┆ loc       ┆ scale     │
            │ ---    ┆ ---       ┆ ---       │
            │ str    ┆ f64       ┆ f64       │
            ╞════════╪═══════════╪═══════════╡
            │ a      ┆ 1.741099  ┆ 0.978183  │
            │ b      ┆ 22.578963 ┆ 21.325125 │
            └────────┴───────────┴───────────┘
        """
        loc = fixed_float(loc, name="loc", rule="finite")
        scale = fixed_float(scale, name="scale", rule="positive")
        refuse_all_fixed(cls, loc, scale)
        if scale is None:
            return fit_sample(cls, value, fixed=(loc, None), strict=strict, diagnostics=diagnostics)
        x = checked_float64(value)
        smallest = x.min()
        # Relative to the smallest value, because `exp(-x / scale)` can leave `Float64`.
        estimated_loc = smallest - ((x - smallest) / -scale).exp().drop_nulls().mean().log() * scale
        return fit_struct(
            cls,
            x,
            {"loc": (estimated_loc, "finite"), "scale": fixed_estimate(scale)},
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
        """Expected value, ``loc + euler_gamma * scale``."""
        return self._moment(as_float64(self._loc) + as_float64(self._scale) * EULER_GAMMA)

    def variance(self) -> pl.Expr:
        """Variance, ``pi ** 2 / 6 * scale ** 2``."""
        return self._moment(as_float64(self._scale) ** 2 * (math.pi**2 / 6.0))

    def std(self) -> pl.Expr:
        """Standard deviation, ``pi / sqrt(6) * scale``.

        Not ``variance().sqrt()``: squaring and unsquaring ``scale`` saturates across roughly 300 decades.
        """
        return self._moment(as_float64(self._scale) * (math.pi / math.sqrt(6.0)))

    def median(self) -> pl.Expr:
        """Median, ``loc - scale * log(log(2))``."""
        return self._moment(as_float64(self._loc) - as_float64(self._scale) * math.log(math.log(2.0)))

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``log(scale) + euler_gamma + 1``."""
        return self._moment(as_float64(self._scale).log() + (EULER_GAMMA + 1.0))
