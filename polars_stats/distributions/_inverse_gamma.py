from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import ContinuousDistribution, coerce_float, scalar_float, scalar_kwargs

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, IntoExprColumn


class InverseGamma(ContinuousDistribution):
    """Inverse gamma distribution with shape ``shape`` and scale ``scale``, on the support ``x > 0``.

    Equivalent to ``scipy.stats.invgamma(a=shape, scale=scale)``. ``X = scale / Y`` for ``Y`` a ``Gamma(shape, 1)``
    variate, so ``InverseGamma(shape, scale).cdf(x)`` is ``Gamma(shape, 1).sf(scale / x)``.

    Arguments:
        shape: Shape parameter ``alpha``, with ``shape > 0``. Either a Python ``float`` or an ``IntoExprColumn``
            (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one shape per row.
        scale: Scale parameter ``beta``, with ``scale > 0``. Same accepted types as ``shape``.

    ``mean()`` is **``+inf``** for ``shape <= 1`` and ``variance()`` / ``std()`` for ``shape <= 2``, where the
    integral diverges, as in scipy. ``sample`` draws ``+inf`` only where the draw itself exceeds ``float64``, which a
    small ``shape`` makes common: about half the draws at ``shape = 1e-3`` and ``scale = 1``.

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

    def _support(self) -> tuple[float | pl.Expr, float | pl.Expr]:
        return (0.0, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("params", self._scale)

    def mean(self) -> pl.Expr:
        """Expected value, ``scale / (shape - 1)`` for ``shape > 1``, else ``+inf``."""
        return self._param_plugin("mean")

    def variance(self) -> pl.Expr:
        """Variance, ``scale**2 / ((shape - 1)**2 * (shape - 2))`` for ``shape > 2``, else ``+inf``.

        Formed as ``spread * (spread / (shape - 2))`` with ``spread = scale / (shape - 1)``: ``spread**2`` alone over-
        and underflows where the variance does not.
        """
        return self._param_plugin("variance")

    def std(self) -> pl.Expr:
        """Standard deviation, ``scale / ((shape - 1) * sqrt(shape - 2))`` for ``shape > 2``, else ``+inf``.

        Not ``variance().sqrt()``, which saturates about 300 decades earlier.
        """
        return self._param_plugin("std")

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``shape + log(scale) + log Gamma(shape) - (1 + shape) * digamma(shape)``.

        Digamma has no Polars expression, so ``inversegamma_entropy`` evaluates it in Rust.
        """
        return self._param_plugin("entropy")
