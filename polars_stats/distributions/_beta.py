from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import (
    ContinuousDistribution,
    as_float64,
    coerce_float,
    scalar_float,
    scalar_kwargs,
)

if TYPE_CHECKING:
    import polars as pl

    from polars_stats._typing import DistributionName, IntoExprColumn


class Beta(ContinuousDistribution):
    """Beta distribution on ``[0, 1]`` with shape parameters ``a`` (alpha) and ``b`` (beta).

    Equivalent to ``scipy.stats.beta(a, b)``. The parameter names follow scipy; ``statrs`` calls
    them ``shape_a`` / ``shape_b``.

    Arguments:
        a: First shape parameter (alpha), with ``a > 0``. Either a Python ``float`` or an ``IntoExprColumn``
            (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one shape per row.
        b: Second shape parameter (beta), with ``b > 0``. Same accepted types as ``a``.

    An invalid shape (``a <= 0``, ``b <= 0``, or a non-finite parameter) is not checked at construction; it
    raises ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Null parameters propagate
    to null.

    The support is ``[0, 1]``: ``pdf`` is ``0`` outside it, and when a shape is ``< 1`` the density
    diverges (``inf`` or large finite values) at the corresponding boundary.
    """

    _a: pl.Expr
    _b: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "beta"

    def __init__(self, a: float | IntoExprColumn, b: float | IntoExprColumn) -> None:
        self._a = coerce_float(a, name="a")
        self._b = coerce_float(b, name="b")
        self._scalar_kwargs = scalar_kwargs(a=scalar_float(a), b=scalar_float(b))

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._a, self._b)

    def _support(self) -> tuple[float, float]:
        return (0.0, 1.0)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("params", self._b)

    def mean(self) -> pl.Expr:
        """Expected value, ``a / (a + b)``."""
        a, b = as_float64(self._a), as_float64(self._b)
        return self._moment(a / (a + b))

    def variance(self) -> pl.Expr:
        """Variance, ``a * b / ((a + b)^2 * (a + b + 1))``.

        Read as the product of the shares ``a / (a + b)`` and ``b / (a + b)`` over ``a + b + 1``: ``a * b`` and
        ``(a + b)^2`` leave the ``f64`` range long before their ratio does.
        """
        a, b = as_float64(self._a), as_float64(self._b)
        total = a + b
        return self._moment((a / total) * (b / total) / (total + 1))

    def std(self) -> pl.Expr:
        """Standard deviation, ``sqrt(a * b / (a + b + 1)) / (a + b)``.

        Not ``variance().sqrt()``: the variance underflows to ``0`` where its root is still representable.
        """
        a, b = as_float64(self._a), as_float64(self._b)
        total = a + b
        root = total.sqrt()
        return self._moment((a.sqrt() / root) * (b.sqrt() / root) / (total + 1).sqrt())

    def entropy(self) -> pl.Expr:
        """Differential entropy in nats, ``ln B(a, b) - (a - 1) psi(a) - (b - 1) psi(b) + (a + b - 2) psi(a + b)``.

        Log-Beta and digamma have no elementary closed form, so ``beta_entropy`` evaluates it in Rust.
        """
        return self._param_plugin("entropy")
