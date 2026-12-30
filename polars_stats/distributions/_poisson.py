from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import DiscreteDistribution, coerce_float, scalar_float, scalar_kwargs
from polars_stats.distributions._fit import checked_float64, fit_struct

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, IntoExprColumn, IntoFloatExpr


class Poisson(DiscreteDistribution):
    """Poisson distribution: the number of events in a unit interval of a process with rate ``rate``.

    Equivalent to ``scipy.stats.poisson(mu=rate)``. The parameter is ``rate``, as in ``Exponential`` and ``Gamma``:
    ``Poisson(rate=r)`` counts the events whose gaps are ``Exponential(rate=r)``. The support is the non-negative
    integers.

    Arguments:
        rate: Rate parameter λ, the mean number of events, with ``rate > 0``. Either a Python ``float`` or an
            ``IntoExprColumn`` (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one rate per row.

    An invalid ``rate`` (``rate <= 0`` or a non-finite value) is not checked at construction; it raises
    ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Unlike scipy, ``rate = 0`` is invalid.
    Below the support ``pmf`` and ``cdf`` are ``0`` and ``sf`` is ``1``; ``pmf`` is ``0`` at a non-integral point.
    A null ``rate`` nulls every method, on the support and off it. Samples are ``UInt64`` counts, so ``sample`` and
    ``samples`` also refuse a ``rate`` above ``1.844e19``.
    """

    _rate: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "poisson"

    def __init__(self, rate: IntoFloatExpr) -> None:
        self._rate = coerce_float(rate, name="rate")
        self._scalar_kwargs = scalar_kwargs(rate=scalar_float(rate))

    @classmethod
    def fit(cls, value: IntoExprColumn, *, strict: bool = False, diagnostics: bool = False) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct: ``rate`` is the mean.

        Arguments:
            value: A numeric column. Nulls are dropped, and a value that is not an integer ``>= 0`` raises
                ``ComputeError``. A ``NaN`` makes the estimates ``NaN``.
            strict: Whether to raise ``ComputeError`` on a group with no estimate, such as an empty one or one of zeros,
                instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"sensor": ["a", "a", "a", "b", "b", "b"], "alarms": [0, 2, 1, 3, 5, 4]})
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Poisson.fit("alarms")).unnest("alarms")
            shape: (2, 2)
            ┌────────┬──────┐
            │ sensor ┆ rate │
            │ ---    ┆ ---  │
            │ str    ┆ f64  │
            ╞════════╪══════╡
            │ a      ┆ 1.0  │
            │ b      ┆ 4.0  │
            └────────┴──────┘
        """
        x = checked_float64(value)
        return fit_struct(
            cls,
            x,
            {"rate": (x.drop_nulls().mean(), "positive")},
            support="an integer >= 0",
            outside_support=(x < 0) | (x != x.floor()),
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._rate,)

    def _support(self) -> tuple[float, float]:
        return (0.0, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("rate", self._rate)

    def mean(self) -> pl.Expr:
        """Expected value, ``rate``."""
        return self._validated_params

    def variance(self) -> pl.Expr:
        """Variance, ``rate``."""
        return self._validated_params

    def entropy(self) -> pl.Expr:
        """Shannon entropy in nats, the support sum ``-sum_k pmf(k) log pmf(k)``.

        There is no closed form, so ``poisson_entropy`` evaluates it in Rust.
        """
        return self._param_plugin("entropy")
