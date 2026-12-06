from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

import polars as pl

from polars_stats.distributions._base import ContinuousDistribution, coerce_float, scalar_float, scalar_kwargs

if TYPE_CHECKING:
    from polars_stats._typing import DistributionName, IntoExprColumn

_MEAN_DIVERGES_AT = 1
_VARIANCE_DIVERGES_AT = 2
"""Largest `shape` at which the mean, respectively the variance, integral still diverges."""


class InverseGamma(ContinuousDistribution):
    """Inverse gamma distribution with shape ``shape`` and scale ``scale``, on the support ``x > 0``.

    Equivalent to ``scipy.stats.invgamma(a=shape, scale=scale)``. ``X = scale / Y`` for ``Y`` a ``Gamma(shape, 1)``
    variate, so ``InverseGamma(shape, scale).cdf(x)`` is ``Gamma(shape, 1).sf(scale / x)``.

    Arguments:
        shape: Shape parameter ``alpha``, with ``shape > 0``. Either a Python ``float`` or an ``IntoExprColumn``
            (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one shape per row.
        scale: Scale parameter ``beta``, with ``scale > 0``. Same accepted types as ``shape``.

    ``mean()`` is **``+inf``** for ``shape <= 1`` and ``variance()`` / ``std()`` for ``shape <= 2``, where the
    integral diverges, as in scipy. ``sample`` draws ``+inf`` where the gamma draw underflows to ``0``, which a
    small ``shape`` makes common. That cutoff does not move with ``scale``, so under a ``scale`` below about ``1e-15``
    some of those ``+inf`` draws stand for finite values.

    An invalid parameterisation (``shape <= 0``, ``scale <= 0`` or a non-finite parameter) is not checked at
    construction; it raises ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Below the support
    ``pdf`` and ``cdf`` are ``0`` and ``sf`` is ``1``. A null parameter nulls every method, on the support and below it.
    """

    _shape: pl.Expr
    _scale: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "inversegamma"

    def __init__(self, shape: float | IntoExprColumn, scale: float | IntoExprColumn) -> None:
        self._shape = coerce_float(shape, name="shape")
        self._scale = coerce_float(scale, name="scale")
        self._scalar_kwargs = scalar_kwargs(shape=scalar_float(shape), scale=scalar_float(scale))

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._shape, self._scale)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("scale", self._scale)

    def mean(self) -> pl.Expr:
        """Expected value, ``scale / (shape - 1)`` for ``shape > 1``, else ``+inf``."""
        finite = self._scale / (self._shape - 1)
        return self._moment(pl.when(self._shape > _MEAN_DIVERGES_AT).then(finite).otherwise(math.inf))

    def variance(self) -> pl.Expr:
        """Variance, ``scale**2 / ((shape - 1)**2 * (shape - 2))`` for ``shape > 2``, else ``+inf``.

        Formed as ``spread * (spread / (shape - 2))`` with ``spread = scale / (shape - 1)``: ``spread**2`` alone over-
        and underflows where the variance does not.
        """
        spread = self._scale / (self._shape - 1)
        finite = spread * (spread / (self._shape - 2))
        return self._moment(pl.when(self._shape > _VARIANCE_DIVERGES_AT).then(finite).otherwise(math.inf))

    def std(self) -> pl.Expr:
        """Standard deviation, ``scale / ((shape - 1) * sqrt(shape - 2))`` for ``shape > 2``, else ``+inf``.

        Not ``variance().sqrt()``, which saturates about 300 decades earlier.
        """
        finite = self._scale / (self._shape - 1) / (self._shape - 2).sqrt()
        return self._moment(pl.when(self._shape > _VARIANCE_DIVERGES_AT).then(finite).otherwise(math.inf))

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``shape + log(scale) + log Gamma(shape) - (1 + shape) * digamma(shape)``.

        Digamma has no Polars expression, so ``inversegamma_entropy`` evaluates it in Rust.
        """
        return self._param_plugin("entropy")
