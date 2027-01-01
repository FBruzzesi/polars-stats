from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

import polars as pl

from polars_stats.distributions._base import (
    STANDARD_NORMAL_ENTROPY,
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
    fixed_literal,
    fixed_or_estimated,
    log_ratio,
    refuse_all_fixed,
    root_mean_square,
)

if TYPE_CHECKING:
    from polars_stats._typing import DistributionName, FixedFloat, IntoExprColumn, IntoFloatExpr


_ROOT_IS_SIGMA_BELOW = 1e-8
"""Below this `sqrt(1 - exp(-sigma ** 2))` is `sigma` to every digit, and `sigma ** 2` can underflow."""


class LogNormal(ContinuousDistribution):
    """Log-normal distribution: ``X`` such that ``ln(X)`` is ``Normal(mu, sigma)``.

    Equivalent to ``scipy.stats.lognorm(s=sigma, scale=exp(mu))`` (with ``loc=0``): scipy's shape ``s`` is
    ``sigma`` and its ``scale`` is ``exp(mu)``.

    The support is ``x > 0``; ``pdf`` and ``cdf`` are ``0`` and ``sf`` is ``1`` for ``x <= 0``, matching scipy.

    Arguments:
        mu: Location of the underlying normal (mean of ``ln(X)``). Either a Python ``float`` or an
            ``IntoExprColumn`` (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one value per row.
        sigma: Scale of the underlying normal (std-dev of ``ln(X)``), with ``sigma > 0``. Same accepted types as ``mu``.

    An invalid parameterisation (``sigma <= 0`` or a non-finite parameter) is not checked at construction;
    it raises ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Null parameters propagate
    to null.
    """

    _mu: pl.Expr
    _sigma: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "lognormal"

    def __init__(self, mu: IntoFloatExpr = 0.0, sigma: IntoFloatExpr = 1.0) -> None:
        self._mu = coerce_float(mu, name="mu")
        self._sigma = coerce_float(sigma, name="sigma")
        self._scalar_kwargs = scalar_kwargs(mu=scalar_float(mu), sigma=scalar_float(sigma))

    @classmethod
    def fit(
        cls,
        value: IntoExprColumn,
        *,
        mu: FixedFloat | None = None,
        sigma: FixedFloat | None = None,
        strict: bool = False,
        diagnostics: bool = False,
    ) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        ``mu`` and ``sigma`` are the mean and the ``ddof=0`` standard deviation of ``ln(x)``.

        Arguments:
            value: A numeric column. Nulls are dropped, and a negative or infinite value raises ``ComputeError``. A
                ``NaN`` makes the estimates ``NaN``.
            mu: The mean of ``ln(x)``, if it is known. ``sigma`` is then the root mean square deviation from it.
            sigma: The standard deviation of ``ln(x)``, if it is known.
            strict: Whether to raise ``ComputeError`` on a group with no estimate, such as an empty one, one that holds
                a ``0`` or one where every ``ln(x)`` equals ``mu``, instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame(
            ...     {"sensor": ["a", "a", "a", "b", "b", "b"], "reading": [1.0, 2.0, 4.0, 10.0, 20.0, 80.0]}
            ... )
            >>> df.group_by("sensor", maintain_order=True).agg(ps.LogNormal.fit("reading")).unnest("reading")
            shape: (2, 3)
            ┌────────┬──────────┬──────────┐
            │ sensor ┆ mu       ┆ sigma    │
            │ ---    ┆ ---      ┆ ---      │
            │ str    ┆ f64      ┆ f64      │
            ╞════════╪══════════╪══════════╡
            │ a      ┆ 0.693147 ┆ 0.565952 │
            │ b      ┆ 3.226781 ┆ 0.864506 │
            └────────┴──────────┴──────────┘
        """
        mu = fixed_float(mu, name="mu", rule="finite")
        sigma = fixed_float(sigma, name="sigma", rule="positive")
        refuse_all_fixed(cls, mu, sigma)
        x = checked_float64(value)
        center = x.log().drop_nulls().mean()
        if mu is None:
            spread = log_ratio(x, x.min()).std(ddof=0)
        else:
            spread = root_mean_square(deviations(x.log(), fixed_literal(mu)))
        return fit_struct(
            cls,
            x,
            {"mu": fixed_or_estimated(mu, center, "finite"), "sigma": fixed_or_estimated(sigma, spread, "positive")},
            support="non-negative and finite",
            outside_support=x < 0,
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._mu, self._sigma)

    def _support(self) -> tuple[float, float]:
        return (0.0, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("sigma", self._sigma)

    @property
    def _mu_f64(self) -> pl.Expr:
        return as_float64(self._mu)

    @property
    def _sigma_sq(self) -> pl.Expr:
        return as_float64(self._sigma) ** 2

    @property
    def _half_sigma_sq(self) -> pl.Expr:
        return self._sigma_sq / 2

    def mean(self) -> pl.Expr:
        """Expected value, ``exp(mu + sigma ** 2 / 2)``."""
        return self._moment((self._mu_f64 + self._half_sigma_sq).exp())

    @property
    def _std(self) -> pl.Expr:
        """``sqrt(1 - exp(-sigma ** 2)) * exp(mu + sigma ** 2)``, the exponential applied as four quarters.

        ``1 - exp(-t)`` is ``2 * tanh(t / 2) / (1 + tanh(t / 2))``, which does not cancel. The root is at most ``1``,
        and where it is tiny the exponential, or even its half, can overflow beside a finite product.
        """
        sigma = as_float64(self._sigma)
        tanh = self._half_sigma_sq.tanh()
        root = pl.when(sigma < _ROOT_IS_SIGMA_BELOW).then(sigma).otherwise((2 * tanh / (1 + tanh)).sqrt())
        quarter_exp = ((self._mu_f64 + self._sigma_sq) / 4).exp()
        return root * quarter_exp * quarter_exp * quarter_exp * quarter_exp

    def variance(self) -> pl.Expr:
        """Variance, ``(exp(sigma ** 2) - 1) * exp(2 * mu + sigma ** 2)``.

        Read as the square of `std`: those two factors can overflow and underflow against each other.
        """
        return self._moment(self._std**2)

    def std(self) -> pl.Expr:
        """Standard deviation, ``sqrt(exp(sigma ** 2) - 1) * exp(mu + sigma ** 2 / 2)``.

        Not ``variance().sqrt()``: at ``mu = 0`` the variance overflows from ``sigma ~ 18.8``, the standard deviation
        from ``sigma ~ 26.6``.
        """
        return self._moment(self._std)

    def median(self) -> pl.Expr:
        """Median, ``exp(mu)``."""
        return self._moment(self._mu_f64.exp())

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``mu + 0.5 * log(2 * pi * e * sigma ** 2)``."""
        return self._moment(self._mu_f64 + STANDARD_NORMAL_ENTROPY + as_float64(self._sigma).log())
