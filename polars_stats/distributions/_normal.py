from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import (
    STANDARD_NORMAL_ENTROPY,
    ContinuousDistribution,
    as_expr,
    as_float64,
    coerce_float,
    scalar_float,
    scalar_kwargs,
)
from polars_stats.distributions._fit import checked_float64, deviations, fit_struct

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, IntoExprColumn, IntoFloatExpr


class Normal(ContinuousDistribution):
    """Normal (Gaussian) distribution with location ``mu`` and scale ``sigma``.

    Equivalent to ``scipy.stats.norm(loc=mu, scale=sigma)``. The standard normal (``mu=0``, ``sigma=1``) is the
    default parameterisation.

    Arguments:
        mu: Location parameter. Either a Python ``float`` or an ``IntoExprColumn`` (``pl.Expr``, ``pl.Series`` or
            column name ``str``) carrying one location per row.
        sigma: Scale parameter, with ``sigma > 0``. Same accepted types as ``mu``.

    An invalid scale (``sigma <= 0`` or a non-finite parameter) is not checked at construction; it raises
    ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Null parameters propagate to null.
    """

    _mu: pl.Expr
    _sigma: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "normal"

    def __init__(
        self,
        mu: IntoFloatExpr = 0.0,
        sigma: IntoFloatExpr = 1.0,
    ) -> None:
        self._mu = coerce_float(mu, name="mu")
        self._sigma = coerce_float(sigma, name="sigma")
        self._scalar_kwargs = scalar_kwargs(mu=scalar_float(mu), sigma=scalar_float(sigma))

    @classmethod
    def fit(cls, value: IntoExprColumn, *, strict: bool = False) -> pl.Expr:
        """Maximum-likelihood estimate per group: a ``Struct`` of the constructor parameters.

        ``mu`` is the mean and ``sigma`` the standard deviation with ``ddof=0``.

        Arguments:
            value: One numeric column. Nulls are dropped, and an infinite value raises ``ComputeError``. A ``NaN`` makes
                the estimates of its group ``NaN``.
            strict: Whether a group with no estimate (empty or constant) raises ``ComputeError`` instead of answering
                null. Off by default, unlike ``cast(strict=...)``.
        """
        x = checked_float64(as_expr(value))
        mu = x.drop_nulls().mean()
        sigma = deviations(x, mu).std(ddof=0)
        return fit_struct(
            cls.__name__,
            x,
            {"mu": (mu, "finite"), "sigma": (sigma, "positive")},
            support="finite",
            strict=strict,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._mu, self._sigma)

    def _support(self) -> tuple[float, float]:
        return (-math.inf, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("sigma", self._sigma)

    def mean(self) -> pl.Expr:
        """Expected value, ``mu``."""
        return self._moment(self._mu)

    def variance(self) -> pl.Expr:
        """Variance, ``sigma ** 2``."""
        return self._moment(as_float64(self._sigma) ** 2)

    def std(self) -> pl.Expr:
        """Standard deviation, ``sigma``.

        Not ``variance().sqrt()``: squaring and unsquaring ``sigma`` saturates across roughly 300 decades.
        """
        return self._moment(self._sigma)

    def median(self) -> pl.Expr:
        """Median, ``mu``."""
        return self._moment(self._mu)

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``0.5 * log(2 * pi * e * sigma ** 2)``."""
        return self._moment(STANDARD_NORMAL_ENTROPY + as_float64(self._sigma).log())
