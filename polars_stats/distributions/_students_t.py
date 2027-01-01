from __future__ import annotations

import math
from typing import TYPE_CHECKING, ClassVar

import polars as pl

from polars_stats.distributions._base import (
    UNDEFINED_MOMENT,
    ContinuousDistribution,
    as_float64,
    coerce_float,
    register_plugin,
    scalar_float,
    scalar_kwargs,
)
from polars_stats.distributions._fit import fit_sample, fixed_float

if TYPE_CHECKING:
    from polars_stats._typing import DistributionName, FixedFloat, IntoExprColumn, IntoFloatExpr

_MEAN_DEFINED_ABOVE = 1
"""The largest `dof` with no mean."""

_VARIANCE_FINITE_ABOVE = 2
"""The largest `dof` whose variance diverges."""


class StudentsT(ContinuousDistribution):
    """Student's t distribution with ``dof`` degrees of freedom, location ``loc`` and scale ``scale``.

    Equivalent to ``scipy.stats.t(df=dof, loc=loc, scale=scale)``, with the standard ``loc=0.0``, ``scale=1.0`` as
    defaults: ``StudentsT(dof=5.0)``. ``statrs`` names the degrees of freedom ``freedom``. The ``dof -> inf`` limit is
    ``Normal(mu=loc, sigma=scale)``, which ``dof`` itself excludes.

    Arguments:
        dof: Degrees of freedom, with ``dof > 0`` and not necessarily an integer. Either a Python ``float`` or an
            ``IntoExprColumn`` (``pl.Expr``, ``pl.Series`` or column name ``str``) carrying one ``dof`` per row.
        loc: Location parameter, the median and the mode. Same accepted types as ``dof``.
        scale: Scale parameter, with ``scale > 0``. Same accepted types as ``dof``.

    ``mean()`` is **null** for ``dof <= 1``, where it has no value (as for ``Cauchy``, which is ``StudentsT(1.0)``).
    ``variance()`` and ``std()`` are **null** there too, and **``+inf``** for ``1 < dof <= 2``, where the integral
    diverges. scipy returns ``nan`` where these are null.

    An invalid parameterisation (``dof <= 0``, ``scale <= 0`` or a non-finite parameter, ``dof = inf`` included) is
    not checked at construction; it raises ``InvalidOperation`` (a ``ComputeError``) when any method is evaluated. A
    null parameter nulls every method.
    """

    _dof: pl.Expr
    _loc: pl.Expr
    _scale: pl.Expr
    _distribution_name: ClassVar[DistributionName] = "studentst"

    def __init__(
        self,
        dof: IntoFloatExpr,
        loc: IntoFloatExpr = 0.0,
        scale: IntoFloatExpr = 1.0,
    ) -> None:
        self._dof = coerce_float(dof, name="dof")
        self._loc = coerce_float(loc, name="loc")
        self._scale = coerce_float(scale, name="scale")
        self._scalar_kwargs = scalar_kwargs(dof=scalar_float(dof), loc=scalar_float(loc), scale=scalar_float(scale))

    @classmethod
    def fit(
        cls,
        value: IntoExprColumn,
        *,
        dof: FixedFloat | None = None,
        loc: FixedFloat | None = None,
        strict: bool = False,
        diagnostics: bool = False,
    ) -> pl.Expr:
        """Maximum-likelihood estimate per group, as a struct.

        The likelihood has no global maximum: for a small enough ``dof``, it grows without bound as ``scale`` goes to
        ``0`` around one value. The estimate is the best local maximum among all those with ``dof >= 1`` and the first
        one below.

        Arguments:
            value: A numeric column. Nulls are dropped, and an infinite value raises ``ComputeError``. A ``NaN`` makes
                the estimates ``NaN``.
            dof: The degrees of freedom, if they are known: at least ``1``, or any positive number beside a fixed
                ``loc``. The estimate is then the global maximum.
            loc: The location, if it is known. It can be fixed only together with ``dof``.
            strict: Whether to raise ``ComputeError`` on a group with no estimate, instead of giving null fields. Such a
                group has no local maximum, or none as likely as the limit ``dof = inf``. The second is common on data
                that looks normal: use ``Normal.fit`` there. A group that is empty, has two values, or repeats one value
                in more than half of its rows has no estimate either. With ``dof`` fixed, a group has none only where
                one value (or ``loc``, if it is fixed) makes up at least ``dof / (dof + 1)`` of it.
            diagnostics: Whether to add ``n_obs``, the non-null count, and ``log_likelihood`` at the estimate.

        Examples:
            >>> import polars as pl
            >>> import polars_stats as ps
            >>> df = pl.DataFrame(
            ...     {
            ...         "sensor": ["a"] * 5 + ["b"] * 5,
            ...         "reading": [1.0, 2.0, 1.5, 9.0, 1.2, 10.0, 12.0, 11.0, 60.0, 10.5],
            ...     }
            ... )
            >>> df.group_by("sensor", maintain_order=True).agg(ps.StudentsT.fit("reading")).unnest("reading")
            shape: (2, 4)
            ┌────────┬──────────┬───────────┬──────────┐
            │ sensor ┆ dof      ┆ loc       ┆ scale    │
            │ ---    ┆ ---      ┆ ---       ┆ ---      │
            │ str    ┆ f64      ┆ f64       ┆ f64      │
            ╞════════╪══════════╪═══════════╪══════════╡
            │ a      ┆ 0.733906 ┆ 1.312464  ┆ 0.321317 │
            │ b      ┆ 0.538226 ┆ 10.643648 ┆ 0.52266  │
            └────────┴──────────┴───────────┴──────────┘
        """
        dof = fixed_float(dof, name="dof", rule="positive")
        loc = fixed_float(loc, name="loc", rule="finite")
        if loc is not None and dof is None:
            msg = f"{cls.__name__}.fit: loc can be fixed only together with dof"
            raise ValueError(msg)
        if dof is not None and dof < 1 and loc is None:
            msg = f"{cls.__name__}.fit: dof must be at least 1 unless loc is fixed too, got {dof}"
            raise ValueError(msg)
        return fit_sample(cls, value, fixed=(dof, loc, None), strict=strict, diagnostics=diagnostics)

    @property
    def _param_exprs(self) -> tuple[pl.Expr, ...]:
        return (self._dof, self._loc, self._scale)

    def _support(self) -> tuple[float, float]:
        return (-math.inf, math.inf)

    @property
    def _validated_params(self) -> pl.Expr:
        return self._validated("scale", self._scale)

    def mean(self) -> pl.Expr:
        """Expected value, ``loc`` for ``dof > 1``, else **null**."""
        return self._moment(pl.when(self._dof > _MEAN_DEFINED_ABOVE).then(self._loc).otherwise(UNDEFINED_MOMENT))

    def variance(self) -> pl.Expr:
        """Variance, ``scale**2 * dof / (dof - 2)`` for ``dof > 2``, ``+inf`` for ``1 < dof <= 2``, else **null**."""
        dof = as_float64(self._dof)
        return self._moment(self._spread_by_dof(as_float64(self._scale) ** 2 * (dof / (dof - 2))))

    def std(self) -> pl.Expr:
        """Standard deviation, ``scale * sqrt(dof / (dof - 2))``, and ``+inf`` or **null** where ``variance`` is.

        Not ``variance().sqrt()``: squaring and unsquaring the scale saturates about 300 decades earlier.
        """
        dof = as_float64(self._dof)
        return self._moment(self._spread_by_dof(as_float64(self._scale) * (dof / (dof - 2)).sqrt()))

    def median(self) -> pl.Expr:
        """Median, ``loc``."""
        return self._moment(self._loc)

    def entropy(self) -> pl.Expr:
        """Differential entropy, ``log(scale)`` plus the standard t's, which depends on ``dof`` alone.

        The standard entropy is ``(dof + 1) / 2 * (digamma((dof + 1) / 2) - digamma(dof / 2)) +
        log(sqrt(dof) * B(dof / 2, 1 / 2))``.
        """
        standard = register_plugin(self._distribution_name, "entropy", (self._dof,))
        return self._moment(as_float64(self._scale).log() + standard)

    def _spread_by_dof(self, finite: pl.Expr) -> pl.Expr:
        """`finite` past the variance's divergence, `+inf` up to it, and null where the mean has no value."""
        return (
            pl.when(self._dof > _VARIANCE_FINITE_ABOVE)
            .then(finite)
            .when(self._dof > _MEAN_DEFINED_ABOVE)
            .then(pl.lit(math.inf))
            .otherwise(UNDEFINED_MOMENT)
        )
