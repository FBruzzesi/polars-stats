from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import ContinuousDistribution, coerce_float, scalar_float, scalar_kwargs
from polars_stats.distributions._fit import checked_float64, fit_struct, gamma_equations, log_gap

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, IntoExprColumn, IntoFloatExpr


class Gamma(ContinuousDistribution):
    """Gamma distribution with shape ``shape`` and rate ``rate``, on the support ``x >= 0``.

    Equivalent to ``scipy.stats.gamma(a=shape, scale=1 / rate)``. It takes the ``statrs`` ``rate``, as
    ``Exponential`` does, so ``Gamma(shape=1.0, rate=r)`` is ``Exponential(rate=r)``.

    Arguments:
        shape: Shape parameter ``alpha``, with ``shape > 0``. Either a Python ``float`` or an ``IntoExprColumn``
            (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one shape per row.
        rate: Rate parameter ``beta``, with ``rate > 0``. Same accepted types as ``shape``.

    An invalid parameterisation (``shape <= 0``, ``rate <= 0`` or a non-finite parameter) is not checked at
    construction; it raises ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Below the support
    ``pdf`` and ``cdf`` are ``0`` and ``sf`` is ``1``. A null parameter nulls every method, on the support and below it.
    """

    _shape: pl.Expr
    _rate: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "gamma"

    def __init__(self, shape: IntoFloatExpr, rate: IntoFloatExpr) -> None:
        self._shape = coerce_float(shape, name="shape")
        self._rate = coerce_float(rate, name="rate")
        self._scalar_kwargs = scalar_kwargs(shape=scalar_float(shape), rate=scalar_float(rate))

    @classmethod
    def fit(cls, value: IntoExprColumn, *, strict: bool = False, diagnostics: bool = False) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        ``shape`` solves ``log(shape) - digamma(shape) = log(mean(x)) - mean(log(x))``, and ``rate`` is
        ``shape / mean(x)``.

        Arguments:
            value: A numeric column. Nulls are dropped, and a negative or infinite value raises ``ComputeError``. A
                ``NaN`` makes the estimates ``NaN``.
            strict: Whether a group with no estimate (empty, constant or holding a ``0``) raises ``ComputeError``
                instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame(
            ...     {"sensor": ["a", "a", "a", "b", "b", "b"], "reading": [1.0, 2.0, 4.0, 10.0, 20.0, 80.0]}
            ... )
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Gamma.fit("reading")).unnest("reading")
            shape: (2, 3)
            ┌────────┬──────────┬──────────┐
            │ sensor ┆ shape    ┆ rate     │
            │ ---    ┆ ---      ┆ ---      │
            │ str    ┆ f64      ┆ f64      │
            ╞════════╪══════════╪══════════╡
            │ a      ┆ 3.401201 ┆ 1.457657 │
            │ b      ┆ 1.477573 ┆ 0.040297 │
            └────────┴──────────┴──────────┘
        """
        x = checked_float64(value)
        mean = x.drop_nulls().mean()
        gap = log_gap((x - mean) / mean, x / mean)
        return fit_struct(
            cls,
            x,
            gamma_equations("shape", "rate", mean=mean, gap=gap),
            support="non-negative and finite",
            outside_support=x < 0,
            usable=x.min() < x.max(),
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._shape, self._rate)

    def _support(self) -> tuple[float, float]:
        return (0.0, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("params", self._rate)

    def mean(self) -> pl.Expr:
        """Expected value, ``shape / rate``."""
        return self._param_plugin("mean")

    def variance(self) -> pl.Expr:
        """Variance, ``shape / rate**2``.

        Squared from ``std()``: ``rate**2`` alone over- and underflows where the variance does not.
        """
        return self._param_plugin("variance")

    def std(self) -> pl.Expr:
        """Standard deviation, ``sqrt(shape) / rate``.

        Not ``variance().sqrt()``, which saturates about 300 decades earlier.
        """
        return self._param_plugin("std")

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``shape - log(rate) + log Gamma(shape) + (1 - shape) * digamma(shape)``.

        Digamma has no Polars expression, so ``gamma_entropy`` evaluates it in Rust.
        """
        return self._param_plugin("entropy")
