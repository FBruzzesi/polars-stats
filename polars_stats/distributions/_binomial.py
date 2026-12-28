from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

import polars as pl

from polars_stats.distributions._base import (
    _MAX_WIRE_INT,
    DiscreteDistribution,
    _checked_int,
    as_float64,
    coerce_count,
    coerce_float,
    scalar_float,
    scalar_int,
    scalar_kwargs,
)
from polars_stats.distributions._fit import checked_float64, fit_struct

if TYPE_CHECKING:
    from polars_stats._typing import DistributionName, IntoExprColumn, IntoFloatExpr, IntoIntExpr, NumpyInteger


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
    def fit(cls, value: IntoExprColumn, n: int | NumpyInteger, *, strict: bool = False) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct: ``p`` is ``mean / n``, and ``n`` is returned as given.

        Arguments:
            value: A numeric column. Nulls are dropped, and a value that is not an integer in ``[0, n]`` raises
                ``ComputeError``. A ``NaN`` makes ``p`` ``NaN``.
            n: Number of trials, one Python or numpy integer in ``[0, 2**63 - 1]``.
            strict: Whether to raise ``ComputeError`` on a group with no estimate (empty, or any at ``n = 0``) instead
                of giving null fields.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"batch": ["a", "a", "a", "b", "b", "b"], "passed": [7, 9, 8, 4, 6, 5]})
            >>> df.group_by("batch", maintain_order=True).agg(ps.Binomial.fit("passed", n=10)).unnest("passed")
            shape: (2, 3)
            ┌───────┬─────┬─────┐
            │ batch ┆ n   ┆ p   │
            │ ---   ┆ --- ┆ --- │
            │ str   ┆ u64 ┆ f64 │
            ╞═══════╪═════╪═════╡
            │ a     ┆ 10  ┆ 0.8 │
            │ b     ┆ 10  ┆ 0.5 │
            └───────┴─────┴─────┘
        """
        if not 0 <= (trials := _checked_int(n, name="n")) <= _MAX_WIRE_INT:
            msg = f"n must be in [0, 2**63), got {trials}"
            raise ValueError(msg)
        x = checked_float64(value)
        # Polars computes `mean / n` as `mean * (1 / n)`, which is below 1 where every count is 49 of 49. The clip is
        # for a sum of large counts, which can round above `len * n`.
        # `len`, not `count`: up to polars 1.30, `count` includes the nulls of a column filtered on an aggregate.
        counts = x.drop_nulls()
        p = (counts.sum() / (counts.len() * float(trials))).clip(upper_bound=1.0)
        return fit_struct(
            cls.__name__,
            x,
            {"n": (pl.lit(trials, dtype=pl.UInt64()), None), "p": (p, "probability")},
            support=f"an integer in [0, {trials}]",
            outside_support=(x < 0) | (x > float(trials)) | (x != x.floor()),
            strict=strict,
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
