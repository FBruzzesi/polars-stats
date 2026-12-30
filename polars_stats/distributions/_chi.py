from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import ContinuousDistribution, coerce_float, scalar_float, scalar_kwargs
from polars_stats.distributions._fit import checked_float64, chi_squared_equations, fit_struct

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, IntoExprColumn, IntoFloatExpr


class Chi(ContinuousDistribution):
    """Chi distribution with ``dof`` degrees of freedom, on the support ``x >= 0``.

    Equivalent to ``scipy.stats.chi(df=dof)``. ``X = sqrt(Y)`` for ``Y`` a ``ChiSquared(dof)`` variate, so
    ``Chi(dof).cdf(x)`` is ``ChiSquared(dof).cdf(x**2)``. ``Chi(1)`` is the half-normal, ``Chi(2)`` the Rayleigh and
    ``Chi(3)`` the Maxwell-Boltzmann distribution.

    Arguments:
        dof: Degrees of freedom, with ``dof > 0`` and not necessarily an integer. Either a Python ``float`` or an
            ``IntoExprColumn`` (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one ``dof`` per row.

    A seeded ``sample`` draws the square roots of the same seed's ``ChiSquared(dof).sample`` wherever those are normal
    ``float64`` values: within an ulp or two for ``dof >= 2``, and further apart as ``dof`` shrinks below ``2``, where
    ``ChiSquared``'s draw underflows to ``0`` long before this one does.

    An invalid ``dof`` (``dof <= 0`` or a non-finite value) is not checked at construction; it raises
    ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Below the support ``pdf`` and ``cdf``
    are ``0`` and ``sf`` is ``1``. A null ``dof`` nulls every method, on the support and below it.
    """

    _dof: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "chi"

    def __init__(self, dof: IntoFloatExpr) -> None:
        self._dof = coerce_float(dof, name="dof")
        self._scalar_kwargs = scalar_kwargs(dof=scalar_float(dof))

    @classmethod
    def fit(cls, value: IntoExprColumn, *, strict: bool = False, diagnostics: bool = False) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        The estimate of ``ChiSquared`` on ``x**2``: ``dof`` solves ``digamma(dof / 2) = mean(log(x**2 / 2))``. One value
        is enough for an estimate.

        Arguments:
            value: A numeric column. Nulls are dropped, and a negative or infinite value raises ``ComputeError``. A
                ``NaN`` makes the estimate ``NaN``.
            strict: Whether a group with no estimate (empty or holding a ``0``) raises ``ComputeError``
                instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame(
            ...     {"sensor": ["a", "a", "a", "b", "b", "b"], "reading": [1.0, 2.0, 4.0, 10.0, 20.0, 80.0]}
            ... )
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Chi.fit("reading")).unnest("reading")
            shape: (2, 2)
            ┌────────┬────────────┐
            │ sensor ┆ dof        │
            │ ---    ┆ ---        │
            │ str    ┆ f64        │
            ╞════════╪════════════╡
            │ a      ┆ 4.959375   │
            │ b      ┆ 635.960158 │
            └────────┴────────────┘
        """
        x = checked_float64(value)
        return fit_struct(
            cls,
            x,
            chi_squared_equations(mean_log=2.0 * x.log().drop_nulls().mean()),
            support="non-negative and finite",
            outside_support=x < 0,
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._dof,)

    def _support(self) -> tuple[float, float]:
        return (0.0, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("dof", self._dof)

    def mean(self) -> pl.Expr:
        """Expected value, ``sqrt(2) * Gamma((dof + 1) / 2) / Gamma(dof / 2)``."""
        return self._param_plugin("mean")

    def variance(self) -> pl.Expr:
        """Variance, ``dof - mean**2``."""
        return self._param_plugin("variance")

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``log Gamma(dof / 2) + (dof - log 2 - (dof - 1) * digamma(dof / 2)) / 2``."""
        return self._param_plugin("entropy")
