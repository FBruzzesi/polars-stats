from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

import polars as pl

from polars_stats.distributions._base import DiscreteDistribution, coerce_float, scalar_float, scalar_kwargs
from polars_stats.distributions._fit import checked_float64, fit_struct

if TYPE_CHECKING:
    from polars_stats._typing import DistributionName, IntoExprColumn, IntoFloatExpr


class Bernoulli(DiscreteDistribution):
    """Bernoulli distribution with success probability ``p``.

    Equivalent to ``scipy.stats.bernoulli(p)``.

    Arguments:
        p: Success probability, with ``0 <= p <= 1``. Either a Python ``float`` or an ``IntoExprColumn``
            (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one probability per row.

    An invalid ``p`` (``p < 0``, ``p > 1`` or ``NaN``) is not checked at construction; it raises
    ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. A null ``p`` nulls every method,
    on the support and off it.
    """

    _p: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "bernoulli"

    def __init__(self, p: IntoFloatExpr) -> None:
        self._p = coerce_float(p, name="p")
        self._scalar_kwargs = scalar_kwargs(p=scalar_float(p))

    @classmethod
    def fit(cls, value: IntoExprColumn, *, strict: bool = False, diagnostics: bool = False) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct: ``p`` is the mean.

        Arguments:
            value: A numeric column; cast a ``Boolean`` one first. Nulls are dropped, and a value other than ``0``
                and ``1`` raises ``ComputeError``. A ``NaN`` makes the estimates ``NaN``.
            strict: Whether to raise ``ComputeError`` on an empty group instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame(
            ...     {"sensor": ["a", "a", "a", "a", "b", "b", "b", "b"], "failed": [0, 1, 0, 0, 1, 1, 0, 1]}
            ... )
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Bernoulli.fit("failed")).unnest("failed")
            shape: (2, 2)
            ┌────────┬──────┐
            │ sensor ┆ p    │
            │ ---    ┆ ---  │
            │ str    ┆ f64  │
            ╞════════╪══════╡
            │ a      ┆ 0.25 │
            │ b      ┆ 0.75 │
            └────────┴──────┘
        """
        x = checked_float64(value)
        return fit_struct(
            cls,
            x,
            {"p": (x.drop_nulls().mean(), "probability")},
            support="0 or 1",
            outside_support=(x != 0) & (x != 1),
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._p,)

    def _support(self) -> tuple[float, float]:
        return (0.0, 1.0)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("proba", self._p)

    @property
    def _raw_p(self) -> pl.Expr:
        """``p`` as ``Float64`` without the validating round trip, so a moment can name it repeatedly."""
        return self._p.cast(pl.Float64())

    def mean(self) -> pl.Expr:
        """Expected value, ``p``."""
        return self._validated_params

    def variance(self) -> pl.Expr:
        """Variance, ``p * (1 - p)``."""
        p = self._raw_p
        return self._moment(p * (1 - p))

    def entropy(self) -> pl.Expr:
        """Shannon entropy, ``-p * log(p) - (1 - p) * log1p(-p)``, with ``0 * log 0 = 0`` at ``p in {0, 1}``.

        ``log1p(-p)`` rather than ``log(1 - p)``, which collapses to ``0.0`` below ``p ~ 1.1e-16``.
        """
        p = self._raw_p
        shannon = pl.when((p == 0) | (p == 1)).then(0.0).otherwise(-p * p.log() - (1 - p) * (-p).log1p())
        return self._moment(shannon)
