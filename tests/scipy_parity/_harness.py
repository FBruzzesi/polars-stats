from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Generic, Literal, TypeVar

import polars as pl

from tests._polars_compat import assert_series_equal

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from polars_stats.distributions._base import _UnivariateDistribution

# Default absolute tolerance for closed-form methods. `statrs` and the pure-polars closed forms agree
# with scipy to ~1e-13; 1e-12 is the padded bound. Methods routed through `erf`/`erfc` (e.g. the
# normal cdf/sf family) agree only to ~1e-10 and pass their own relaxed tolerance per `Case`.
DEFAULT_TOL = 1e-12

DistT_contra = TypeVar("DistT_contra", bound="_UnivariateDistribution", contravariant=True)
"""Contravariant, so a `Case` written against the base class fits the case list of any distribution."""

Kind = Literal["value", "quantile", "confidence", "scalar"]
"""Selects the evaluation grid for a `Case`:

* `"value"` evaluates `pl_fn` over the distribution's `value_grid` (pdf/pmf, cdf, sf, and their logs);
* `"quantile"` evaluates over `quantiles` (ppf, isf);
* `"confidence"` evaluates over `_CONFIDENCES` (the bounds of `interval`), and scipy over their tails `(1 - c) / 2`;
* `"scalar"` takes no input and compares a single number (mean, variance, std, median, entropy).
"""

_CONFIDENCES = (0.5, 0.9, 0.95, 0.99)


@dataclass(frozen=True)
class Case(Generic[DistT_contra]):
    """One polars-stats method paired with the `scipy.stats` attribute it must reproduce.

    Parametrising a parity test over a list of `Case` makes "add a method" one row rather than a new
    test. Per-distribution numeric grids stay in the test module; this type owns only the mapping from
    a method to its scipy oracle and the tolerance it must hold.

    Arguments:
        name: Method name, used only as the test id.
        kind: Which grid drives the comparison (see `Kind`).
        pl_fn: Builds the polars-stats expression from a distribution instance and an evaluation expr.
            For `kind="scalar"` the expr argument is unused (pass `pl.lit(0.0)`).
        oracle: Method name on the frozen scipy distribution producing the reference values, or, for
            `kind="scalar"` only, a callable `frozen -> value`.
        tol: Absolute tolerance for the comparison; defaults to `DEFAULT_TOL`.
    """

    name: str
    kind: Kind
    pl_fn: Callable[[DistT_contra, pl.Expr], pl.Expr]
    oracle: str | Callable[[Any], float]
    tol: float = DEFAULT_TOL


SUPPORT_CASES: tuple[Case[_UnivariateDistribution], ...] = (
    Case("support_lower", "scalar", lambda dist, _: dist.support()[0], lambda frozen: frozen.support()[0], tol=0.0),
    Case("support_upper", "scalar", lambda dist, _: dist.support()[1], lambda frozen: frozen.support()[1], tol=0.0),
)
"""Both bounds of `support()`, exactly scipy's. `scipy` rounds `Uniform` and `Triangular`'s upper bound on some
parameters, so their grids hold only pairs where `min + (max - min)` is `max`."""


def assert_case_matches_scipy(
    case: Case[DistT_contra],
    *,
    dist: DistT_contra,
    scipy_frozen: object,
    value_grid: Sequence[float],
    quantiles: Sequence[float],
) -> None:
    """Assert one `Case` reproduces its scipy oracle across the grid selected by `case.kind`.

    `value_grid` / `quantiles` are owned by the calling test module because their support spans are
    distribution-specific.
    """
    oracle = case.oracle
    if case.kind == "scalar":
        result = pl.DataFrame({"_": [0]}).select(r=case.pl_fn(dist, pl.lit(0.0)))["r"]
        expected = [oracle(scipy_frozen) if callable(oracle) else getattr(scipy_frozen, oracle)()]
    else:
        assert isinstance(oracle, str), f"{case.name}: a callable oracle is scalar-only"
        if case.kind == "confidence":
            points = list(_CONFIDENCES)
            scipy_points = [(1 - c) / 2 for c in points]
        else:
            # scipy propagates a NaN evaluation point as NaN for every value- and quantile-keyed
            # method; appending it here pins that contract for every method of every distribution.
            points = scipy_points = [*(value_grid if case.kind == "value" else quantiles), float("nan")]
        result = pl.DataFrame({"x": points}).select(r=case.pl_fn(dist, pl.col("x")))["r"]
        expected = getattr(scipy_frozen, oracle)(scipy_points)

    assert_series_equal(
        result, pl.Series(values=expected), rel_tol=0.0, abs_tol=case.tol, check_names=False, check_dtypes=False
    )
