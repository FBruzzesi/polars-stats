from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

import polars as pl

from polars_stats.distributions._base import (
    ContinuousDistribution,
    as_float64,
    coerce_float,
    scalar_float,
    scalar_kwargs,
)
from polars_stats.distributions._fit import (
    beta_equations,
    beta_shape_equation,
    checked_float64,
    fit_struct,
    fixed_float,
    log_gap,
    refuse_all_fixed,
)

if TYPE_CHECKING:
    from polars_stats._typing import DistributionName, FixedFloat, IntoExprColumn, IntoFloatExpr


_COMPLEMENT_FROM_MEAN = 0.75
"""From this mean on, `fit` takes its deviations from `1 - x`, which holds the digits of a sample next to `1`.

Above `0.5`, because `1 - x` rounds for an `x` below that.
"""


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

    def __init__(self, a: IntoFloatExpr, b: IntoFloatExpr) -> None:
        self._a = coerce_float(a, name="a")
        self._b = coerce_float(b, name="b")
        self._scalar_kwargs = scalar_kwargs(a=scalar_float(a), b=scalar_float(b))

    @classmethod
    def fit(
        cls,
        value: IntoExprColumn,
        *,
        a: FixedFloat | None = None,
        b: FixedFloat | None = None,
        strict: bool = False,
        diagnostics: bool = False,
    ) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        ``a`` and ``b`` solve ``digamma(a) - digamma(a + b) = mean(log(x))`` and
        ``digamma(b) - digamma(a + b) = mean(log(1 - x))``.

        Arguments:
            value: A numeric column. Nulls are dropped, and a value outside ``[0, 1]`` raises ``ComputeError``. A
                ``NaN`` makes the estimates ``NaN``.
            a: The first shape, if it is known. At ``a=1`` a ``0`` in the sample is valid.
            b: The second shape, if it is known. At ``b=1`` a ``1`` in the sample is valid.
            strict: Whether a group with no estimate, such as one that is empty, holds a ``0`` (unless ``a=1``) or a
                ``1`` (unless ``b=1``), or is constant with no parameter given, raises ``ComputeError`` instead of
                giving null fields.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame(
            ...     {"sensor": ["a", "a", "a", "b", "b", "b"], "reading": [0.1, 0.2, 0.4, 0.5, 0.75, 0.9]}
            ... )
            >>> df.group_by("sensor", maintain_order=True).agg(ps.Beta.fit("reading")).unnest("reading")
            shape: (2, 3)
            ┌────────┬──────────┬──────────┐
            │ sensor ┆ a        ┆ b        │
            │ ---    ┆ ---      ┆ ---      │
            │ str    ┆ f64      ┆ f64      │
            ╞════════╪══════════╪══════════╡
            │ a      ┆ 2.661057 ┆ 8.73394  │
            │ b      ┆ 5.066092 ┆ 1.998827 │
            └────────┴──────────┴──────────┘
        """
        a = fixed_float(a, name="a", rule="positive")
        b = fixed_float(b, name="b", rule="positive")
        refuse_all_fixed(cls, a, b)
        x = checked_float64(value)
        # Beside a fixed shape other than 1, the density at its end of the support is 0 or infinite.
        if b is not None:
            estimates = beta_shape_equation("b", b, mean_log=x.log().drop_nulls().mean())
            usable = None if b == 1 else x.max() < 1
        elif a is not None:
            # Not `(1 - x).log()`, because `1 - x` rounds next to 0.
            estimates = beta_shape_equation("a", a, mean_log=(x * -1.0).log1p().drop_nulls().mean())
            usable = None if a == 1 else x.min() > 0
        else:
            # Not `1.0 - x`: with a scalar on the left, some polars versions ignore the filter of `x` in `agg`.
            complement = x * -1.0 + 1.0
            mean, complement_mean = x.drop_nulls().mean(), complement.drop_nulls().mean()
            mirrored_deviation = (complement - complement_mean) * -1.0
            deviation = pl.when(mean < _COMPLEMENT_FROM_MEAN).then(x - mean).otherwise(mirrored_deviation)
            gap = log_gap(deviation / mean, x / mean)
            # Not `-deviation`, which raises in an empty `group_by`.
            complement_gap = log_gap(deviation * -1.0 / complement_mean, complement / complement_mean)
            estimates = beta_equations(
                mean=mean, complement_mean=complement_mean, gap=gap, complement_gap=complement_gap
            )
            usable = x.min() < x.max()
        return fit_struct(
            cls,
            x,
            estimates,
            support="in [0, 1]",
            outside_support=(x < 0) | (x > 1),
            usable=usable,
            strict=strict,
            diagnostics=diagnostics,
        )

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

        Divided factor by factor: ``a * b`` and ``(a + b)^2`` leave the ``f64`` range long before their ratio does.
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
        root_total = total.sqrt()
        return self._moment((a.sqrt() / root_total) * (b.sqrt() / root_total) / (total + 1).sqrt())

    def entropy(self) -> pl.Expr:
        """Differential entropy in nats, ``ln B(a, b) - (a - 1) psi(a) - (b - 1) psi(b) + (a + b - 2) psi(a + b)``.

        Log-Beta and digamma have no elementary closed form, so ``beta_entropy`` evaluates it in Rust.
        """
        return self._param_plugin("entropy")
