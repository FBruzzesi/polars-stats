from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

import polars as pl

from polars_stats.distributions._base import (
    DiscreteDistribution,
    as_expr,
    as_float64,
    coerce_count,
    coerce_float,
    scalar_float,
    scalar_int,
    scalar_kwargs,
)
from polars_stats.distributions._fit import checked_float64, checked_uint64, constant_n, fit_struct

if TYPE_CHECKING:
    from polars_stats._typing import DistributionName, IntoExprColumn, IntoFloatExpr, IntoIntExpr


class Binomial(DiscreteDistribution):
    """Binomial distribution: number of successes in ``n`` trials, each with success probability ``p``.

    Equivalent to ``scipy.stats.binom(n, p)``. The argument order differs from ``statrs``
    (``Binomial(p, n)``); this class follows scipy's ``(n, p)``.

    Arguments:
        n: Number of trials, an integer ``>= 0``. Either a Python ``int`` (at most ``2**63 - 1``) or an
            ``IntoExprColumn`` (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one count per
            row. A column must have an integer dtype, of any width up to ``UInt64``, and may hold any count
            the dtype can; cast a float one yourself (``pl.col("n").cast(pl.Int64)``).
        p: Success probability in ``[0, 1]``. Either a Python ``float`` or an ``IntoExprColumn``.

    Parameters are validated at evaluation, where a negative ``n`` column, a non-integer ``n`` dtype or a
    ``p`` outside ``[0, 1]`` raises ``InvalidOperation`` (a ``ComputeError``). A scalar ``n`` is the one
    exception: it is coerced to a ``UInt64`` literal and passed to the fast paths as a kwarg, neither of
    which can carry an out-of-range count, so it raises ``ValueError`` at construction. Construction
    otherwise rejects only wrong *types* (``TypeError``). Null parameters propagate to null, a
    ``Null``-dtype ``n`` column included; the dtype rule is judged first, so a *float* ``n`` column
    raises even when every value in it is null.
    """

    _n: pl.Expr
    _p: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "binomial"

    def __init__(self, n: IntoIntExpr, p: IntoFloatExpr) -> None:
        self._n = coerce_count(n, name="n")
        self._p = coerce_float(p, name="p")
        self._scalar_kwargs = scalar_kwargs(n=scalar_int(n), p=scalar_float(p))

    @classmethod
    def fit(cls, value: IntoExprColumn, n: IntoIntExpr, *, strict: bool = False, diagnostics: bool = False) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct: ``p`` is ``mean / n``, and ``n`` is returned as given.

        A row where ``value`` or ``n`` is null is dropped. To fit a part of the rows, filter both.

        Arguments:
            value: A numeric column. A value that is not an integer in ``[0, n]`` raises ``ComputeError``. A ``NaN``
                makes ``p`` ``NaN``.
            n: Number of trials: an integer in ``[0, 2**63 - 1]``, or an ``IntoExprColumn`` of integer dtype. A column
                that is negative or varies within a group raises ``ComputeError``. A ``pl.Series`` works under
                ``select`` only.
            strict: Whether to raise ``ComputeError`` on a group with no estimate (empty, or any at ``n = 0``) instead
                of giving null fields.
            diagnostics: Whether to add ``n_obs``, the count of rows kept, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"batch": ["a", "a", "b", "b"], "size": [10, 10, 4, 4], "passed": [7, 9, 1, 3]})
            >>> df.group_by("batch", maintain_order=True).agg(ps.Binomial.fit("passed", n="size")).unnest("passed")
            shape: (2, 3)
            ┌───────┬─────┬─────┐
            │ batch ┆ n   ┆ p   │
            │ ---   ┆ --- ┆ --- │
            │ str   ┆ u64 ┆ f64 │
            ╞═══════╪═════╪═════╡
            │ a     ┆ 10  ┆ 0.8 │
            │ b     ┆ 4   ┆ 0.5 │
            └───────┴─────┴─────┘
        """
        n_expr = coerce_count(n, name="n")
        row_n: float | pl.Expr
        group_n: float | pl.Expr
        if (fixed_n := scalar_int(n)) is not None:
            x = checked_float64(value)
            n_label, row_n, group_n = str(fixed_n), float(fixed_n), float(fixed_n)
        else:
            sample = as_expr(value)
            # The check is in the predicate, which reads every row: the streaming engine skips dropped rows in `then`.
            is_complete = sample.is_not_null() & checked_uint64(n_expr).is_not_null()
            # Up to polars 1.31, an aggregate of a `when` over a filtered column mixes up the groups without a
            # `drop_nulls` between them. The check goes around it, because its empty result can lose the dtype.
            x = checked_float64(pl.when(is_complete).then(sample).drop_nulls())
            trials = checked_uint64(pl.when(is_complete).then(n_expr).drop_nulls())
            n_label, row_n, group_n = "n", trials.cast(pl.Float64()), trials.max().cast(pl.Float64())
            n_expr = constant_n(trials)
        successes = x.drop_nulls()
        # Not `mean / n`: polars multiplies by `1 / n`, which gives less than 1 for 49 successes of 49.
        # `len`, not `count`: up to polars 1.30, `count` includes the nulls of a column filtered on an aggregate.
        p = successes.sum() / (successes.len() * group_n)
        p = p.clip(upper_bound=1.0)  # A sum of large counts can round above `len * n`.
        return fit_struct(
            cls,
            x,
            {"n": (n_expr, None), "p": (p, "probability")},
            support=f"an integer in [0, {n_label}]",
            # `abs`, not `x < 0`: up to polars 1.30, a literal beside an empty column gives a comparison with no dtype.
            outside_support=(x.abs().floor() != x) | (x > row_n),
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._n, self._p)

    def _support(self) -> tuple[float, pl.Expr]:
        return (0.0, self._n)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("params", self._p)

    def mean(self) -> pl.Expr:
        """Expected value, ``n * p``."""
        return self._moment(as_float64(self._n) * as_float64(self._p))

    def variance(self) -> pl.Expr:
        """Variance, ``n * p * (1 - p)``."""
        p = as_float64(self._p)
        return self._moment(as_float64(self._n) * p * (1 - p))

    def entropy(self) -> pl.Expr:
        """Shannon entropy in nats, the support sum ``-sum_k pmf(k) log pmf(k)``.

        ``0`` at the degenerate endpoints ``p in {0, 1}``. There is no closed form, so ``binomial_entropy`` evaluates
        it in Rust.
        """
        return self._param_plugin("entropy")
