from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import (
    EULER_GAMMA,
    ContinuousDistribution,
    as_float64,
    coerce_float,
    scalar_float,
    scalar_kwargs,
)
from polars_stats.distributions._fit import (
    checked_float64,
    fit_sample,
    fit_struct,
    fixed_estimate,
    fixed_float,
    refuse_all_fixed,
)

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, FixedFloat, IntoExprColumn, IntoFloatExpr


class Weibull(ContinuousDistribution):
    """Weibull distribution with shape ``shape`` and scale ``scale``, on the support ``x >= 0``.

    Equivalent to ``scipy.stats.weibull_min(c=shape, scale=scale)``: scipy's shape ``c`` is ``shape`` here.
    ``Weibull(shape=1.0, scale=s)`` is ``Exponential(rate=1 / s)``.

    Arguments:
        shape: Shape parameter ``k``, with ``shape > 0``. Either a Python ``float`` or an ``IntoExprColumn``
            (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one shape per row.
        scale: Scale parameter ``lambda``, with ``scale > 0``. Same accepted types as ``shape``.

    An invalid parameterisation (``shape <= 0``, ``scale <= 0`` or a non-finite parameter) is not checked at
    construction; it raises ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Below the support
    ``pdf`` and ``cdf`` are ``0`` and ``sf`` is ``1``. A null parameter nulls every method, on the support and below it.
    """

    _shape: pl.Expr
    _scale: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "weibull"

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

        With ``loc`` and ``scale`` the ``Gumbel`` estimate of ``-log(x)``, it is ``shape = 1 / scale`` and
        ``scale = exp(-loc)``.

        Arguments:
            value: A numeric column. Nulls are dropped, and a negative or infinite value raises ``ComputeError``. A
                ``NaN`` makes the estimates ``NaN``.
            shape: The shape, if it is known. ``scale`` is then ``mean(x ** shape) ** (1 / shape)``. At ``shape=1`` a
                ``0`` in the sample is valid, as in ``Exponential``.
            scale: The scale, if it is known. ``shape`` is then solved numerically.
            strict: Whether a group with no estimate, such as one that is empty, holds a ``0`` (unless ``shape=1``) or
                is constant with no parameter given, raises ``ComputeError`` instead of giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"sensor": ["a"] * 3 + ["b"] * 3, "reading": [1.0, 2.0, 4.0, 10.0, 20.0, 80.0]})
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Weibull.fit("reading")).unnest("reading")
            shape: (2, 3)
            ┌────────┬──────────┬──────────┐
            │ sensor ┆ shape    ┆ scale    │
            │ ---    ┆ ---      ┆ ---      │
            │ str    ┆ f64      ┆ f64      │
            ╞════════╪══════════╪══════════╡
            │ a      ┆ 2.012498 ┆ 2.649306 │
            │ b      ┆ 1.21717  ┆ 39.34195 │
            └────────┴──────────┴──────────┘
        """
        shape = fixed_float(shape, name="shape", rule="positive")
        scale = fixed_float(scale, name="scale", rule="positive")
        refuse_all_fixed(cls, shape, scale)
        if shape is None:
            return fit_sample(cls, value, fixed=(None, scale), strict=strict, diagnostics=diagnostics)
        x = checked_float64(value)
        largest = x.max()
        # Relative to the largest value. Above a shape of 1 a power can leave `Float64`, and below it the ratio can.
        relative = (x / largest).pow(shape) if shape >= 1 else x.pow(shape) / largest.pow(shape)
        estimated_scale = largest * relative.drop_nulls().mean().pow(1 / shape)
        return fit_struct(
            cls,
            x,
            {"shape": fixed_estimate(shape), "scale": (estimated_scale, "positive")},
            support="non-negative and finite",
            outside_support=x < 0,
            # At any other shape, the density at 0 is 0 or infinite.
            usable=None if shape == 1 else x.min() > 0,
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
        return self._validated("scale", self._scale)

    def mean(self) -> pl.Expr:
        """Expected value, ``scale * Gamma(1 + 1 / shape)``."""
        return self._param_plugin("mean")

    def variance(self) -> pl.Expr:
        """Variance, ``scale**2 * (Gamma(1 + 2 / shape) - Gamma(1 + 1 / shape)**2)``.

        Squared from ``std()``, which saturates about 300 decades later than the gamma function does.
        """
        return self._param_plugin("variance")

    def std(self) -> pl.Expr:
        """Standard deviation, ``scale * sqrt(Gamma(1 + 2 / shape) - Gamma(1 + 1 / shape)**2)``."""
        return self._param_plugin("std")

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``euler_gamma * (1 - 1 / shape) + log(scale / shape) + 1``.

        Summed as ``log(scale) - log(shape)``: the ratio over- and underflows where neither log does.
        """
        shape = as_float64(self._shape)
        return self._moment(EULER_GAMMA * (1 - 1 / shape) + as_float64(self._scale).log() - shape.log() + 1)
