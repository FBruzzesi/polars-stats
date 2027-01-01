from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import ContinuousDistribution, coerce_float, scalar_float, scalar_kwargs
from polars_stats.distributions._fit import (
    checked_float64,
    digamma_equation,
    fit_struct,
    fixed_estimate,
    fixed_float,
    gamma_equations,
    log_gap,
    refuse_all_fixed,
)

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, Estimates, FixedFloat, IntoExprColumn, IntoFloatExpr
    from polars_stats.distributions._fit import LikelihoodEquations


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

    def __init__(self, shape: IntoFloatExpr, scale: IntoFloatExpr) -> None:
        self._shape = coerce_float(shape, name="shape")
        self._scale = coerce_float(scale, name="scale")
        self._scalar_kwargs = scalar_kwargs(shape=scalar_float(shape), scale=scalar_float(scale))

    @classmethod
    def fit(
        cls,
        value: IntoExprColumn,
        *,
        shape: FixedFloat | None = None,
        scale: FixedFloat | None = None,
        strict: bool = False,
        diagnostics: bool = False,
    ) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        The estimate of ``Gamma`` on ``1 / x``, whose ``rate`` is the ``scale``.

        Arguments:
            value: A numeric column. Nulls are dropped, and a negative or infinite value raises ``ComputeError``. A
                ``NaN`` makes the estimates ``NaN``.
            shape: The shape, if it is known. ``scale`` is then ``shape / mean(1 / x)``.
            scale: The scale, if it is known. ``shape`` then solves ``digamma(shape) = log(scale) - mean(log(x))``.
            strict: Whether a group with no estimate, such as one that is empty, holds a ``0`` or is constant with no
                parameter given, raises ``ComputeError`` instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame(
            ...     {"sensor": ["a", "a", "a", "b", "b", "b"], "reading": [1.0, 2.0, 4.0, 10.0, 20.0, 80.0]}
            ... )
            >>> df.group_by("sensor", maintain_order=True).agg(ps.InverseGamma.fit("reading")).unnest("reading")
            shape: (2, 3)
            ┌────────┬──────────┬───────────┐
            │ sensor ┆ shape    ┆ scale     │
            │ ---    ┆ ---      ┆ ---       │
            │ str    ┆ f64      ┆ f64       │
            ╞════════╪══════════╪═══════════╡
            │ a      ┆ 3.401201 ┆ 5.83063   │
            │ b      ┆ 1.755476 ┆ 32.408788 │
            └────────┴──────────┴───────────┘
        """
        shape = fixed_float(shape, name="shape", rule="positive")
        scale = fixed_float(scale, name="scale", rule="positive")
        refuse_all_fixed(cls, shape, scale)
        x = checked_float64(value)
        # Not `1.0 / x`: with a scalar on the left, some polars versions ignore the filter of `x` in `agg`.
        reciprocal = x.pow(-1.0)
        mean = reciprocal.drop_nulls().mean()
        estimates: Estimates | LikelihoodEquations
        usable = None
        if shape is not None:
            estimates = {"shape": fixed_estimate(shape), "scale": (shape / mean, "positive")}
        elif scale is not None:
            estimates = digamma_equation("scale", scale, digamma=x.log().drop_nulls().mean() * -1.0 + math.log(scale))
        else:
            # Not from `reciprocal`, whose rounding costs digits on nearly constant data.
            deviation = (x - 1.0 / mean) / x * -1.0
            estimates = gamma_equations("shape", "scale", mean=mean, gap=log_gap(deviation, reciprocal / mean))
            usable = x.min() < x.max()
        return fit_struct(
            cls,
            x,
            estimates,
            support="non-negative and finite",
            outside_support=x < 0,
            usable=usable,
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._shape, self._scale)

    def _support(self) -> tuple[float, float]:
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
