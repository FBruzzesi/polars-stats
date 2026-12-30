from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import (
    STANDARD_NORMAL_ENTROPY,
    ContinuousDistribution,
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
    def fit(cls, value: IntoExprColumn, *, strict: bool = False, diagnostics: bool = False) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        ``mu`` is the mean, ``sigma`` the ``ddof=0`` standard deviation.

        Arguments:
            value: A numeric column. Nulls are dropped, and an infinity raises ``ComputeError``. A ``NaN`` makes the
                estimates ``NaN``.
            strict: Whether to raise ``ComputeError`` on a group with no estimate, such as an empty or constant one,
                instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame(
            ...     {"sensor": ["a", "a", "a", "b", "b", "b"], "reading": [19.0, 21.0, 20.0, 4.0, 8.0, 6.0]}
            ... )
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Normal.fit("reading")).unnest("reading")
            shape: (2, 3)
            ┌────────┬──────┬──────────┐
            │ sensor ┆ mu   ┆ sigma    │
            │ ---    ┆ ---  ┆ ---      │
            │ str    ┆ f64  ┆ f64      │
            ╞════════╪══════╪══════════╡
            │ a      ┆ 20.0 ┆ 0.816497 │
            │ b      ┆ 6.0  ┆ 1.632993 │
            └────────┴──────┴──────────┘
        """
        x = checked_float64(value)
        mu = x.drop_nulls().mean()
        sigma = deviations(x, mu).std(ddof=0)
        return fit_struct(
            cls,
            x,
            {"mu": (mu, "finite"), "sigma": (sigma, "positive")},
            support="finite",
            # The root of the smallest normal float: below it the variance is subnormal and has lost digits.
            usable=sigma >= 2.0**-511,
            strict=strict,
            diagnostics=diagnostics,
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
