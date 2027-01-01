from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

from polars_stats.distributions._base import DiscreteDistribution, coerce_float, scalar_float, scalar_kwargs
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


class NegativeBinomial(DiscreteDistribution):
    """Negative binomial distribution: the number of failures before the ``r``-th success.

    Each trial succeeds with probability ``p``. Equivalent to ``scipy.stats.nbinom(n=r, p=p)``; ``statrs`` also names
    the first parameter ``r``. The support is the non-negative integers, counting failures from ``0``, unlike
    ``Geometric``, which counts trials from ``1``: ``NegativeBinomial(1, p)`` at ``k`` is ``Geometric(p)`` at
    ``k + 1``. ``r`` need not be an integer, which is the Polya extension used for overdispersed counts.

    Arguments:
        r: Number of successes, with ``r > 0`` and not necessarily an integer. Either a Python ``float`` or an
            ``IntoExprColumn`` (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one value per row.
        p: Success probability of each trial, with ``0 < p <= 1``. Same accepted types as ``r``.

    An invalid parameterisation (``r <= 0``, a ``p`` outside ``(0, 1]`` or a non-finite parameter) is not checked at
    construction; it raises ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. Below the support
    ``pmf`` and ``cdf`` are ``0`` and ``sf`` is ``1``; ``pmf`` is ``0`` at a non-integral point. A null parameter nulls
    every method, on the support and off it. Samples are ``UInt64`` counts, so ``sample`` and ``samples`` refuse a
    mean ``r (1 - p) / p`` above ``1.844e19``, and raise if a draw's Gamma rate passes it. ``entropy`` has no closed
    form and raises ``NotImplementedError``.
    """

    _r: pl.Expr
    _p: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "negativebinomial"

    def __init__(self, r: IntoFloatExpr, p: IntoFloatExpr) -> None:
        self._r = coerce_float(r, name="r")
        self._p = coerce_float(p, name="p")
        self._scalar_kwargs = scalar_kwargs(r=scalar_float(r), p=scalar_float(p))

    @classmethod
    def fit(
        cls,
        value: IntoExprColumn,
        *,
        r: FixedFloat | None = None,
        p: FixedFloat | None = None,
        strict: bool = False,
        diagnostics: bool = False,
    ) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        ``p`` is ``r / (r + mean(x))``, and an ``r`` that is not given is solved numerically.

        Arguments:
            value: A numeric column. Nulls are dropped, and a value that is not an integer ``>= 0`` raises
                ``ComputeError``. A ``NaN`` makes the estimates ``NaN``.
            r: The number of successes, if it is known. Every group with a value then has an estimate.
            p: The probability of success, if it is known. A group of zeros then has no estimate, nor has any group at
                ``p=1``.
            strict: Whether to raise ``ComputeError`` on a group with no estimate, instead of giving null fields. With
                no parameter given, such a group is empty, or its variance (dividing by its size) is at most its mean.
                There the likelihood rises towards its limit, ``Poisson``.
            diagnostics: Whether to add ``n_obs``, the count of rows kept, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame({"sensor": ["a"] * 3 + ["b"] * 3, "alarms": [0, 1, 9, 3, 0, 14]})
            >>> df.group_by("sensor", maintain_order=True).agg(ps.NegativeBinomial.fit("alarms")).unnest("alarms")
            shape: (2, 3)
            ┌────────┬──────────┬──────────┐
            │ sensor ┆ r        ┆ p        │
            │ ---    ┆ ---      ┆ ---      │
            │ str    ┆ f64      ┆ f64      │
            ╞════════╪══════════╪══════════╡
            │ a      ┆ 0.514635 ┆ 0.133742 │
            │ b      ┆ 0.536961 ┆ 0.086556 │
            └────────┴──────────┴──────────┘
        """
        r = fixed_float(r, name="r", rule="positive")
        p = fixed_float(p, name="p", rule="positive_probability")
        refuse_all_fixed(cls, r, p)
        if r is None:
            return fit_sample(cls, value, fixed=(None, p), strict=strict, diagnostics=diagnostics)
        x = checked_float64(value)
        return fit_struct(
            cls,
            x,
            {"r": fixed_estimate(r), "p": (r / (x.drop_nulls().mean() + r), "positive_probability")},
            support="an integer >= 0",
            outside_support=x.abs().floor() != x,
            strict=strict,
            diagnostics=diagnostics,
        )

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._r, self._p)

    def _support(self) -> tuple[float, float]:
        return (0.0, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("params", self._p)

    def mean(self) -> pl.Expr:
        """Expected value, ``r * (1 - p) / p``."""
        return self._param_plugin("mean")

    def variance(self) -> pl.Expr:
        """Variance, ``r * (1 - p) / p**2``."""
        return self._param_plugin("variance")

    def std(self) -> pl.Expr:
        """Standard deviation, ``sqrt(r * (1 - p)) / p``.

        Not ``variance().sqrt()``: squaring ``p`` overflows about 150 decades earlier.
        """
        return self._param_plugin("std")

    def entropy(self) -> pl.Expr:
        """Shannon entropy: not implemented.

        It has no closed form, and the support sum costs ``O(sd)`` terms per row, ``1e6`` at ``p = 1e-6``.

        Raises:
            NotImplementedError: Always.
        """
        msg = "NegativeBinomial.entropy has no closed form and is not implemented"
        raise NotImplementedError(msg)
