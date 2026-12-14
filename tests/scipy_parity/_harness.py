from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Generic, Literal, TypeVar

import numpy as np
import polars as pl

from tests._polars_compat import assert_series_equal

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from numpy.typing import NDArray

# Default absolute tolerance for closed-form methods. `statrs` and the pure-polars closed forms agree
# with scipy to ~1e-13; 1e-12 is the padded bound. Methods routed through `erf`/`erfc` (e.g. the
# normal cdf/sf family) agree only to ~1e-10 and pass their own relaxed tolerance per `Case`.
DEFAULT_TOL = 1e-12

DistT = TypeVar("DistT")

Kind = Literal["value", "quantile", "confidence", "scalar"]
"""Selects the evaluation grid for a `Case`:

* `"value"` evaluates `pl_fn` over the distribution's `value_grid` (pdf/pmf, cdf, sf, and their logs);
* `"quantile"` evaluates over `quantiles` (ppf, isf);
* `"confidence"` evaluates over the shared `CONFIDENCES` (the two bounds of `interval`);
* `"scalar"` takes no input and compares a single number (mean, variance, std, median, entropy).
"""

CONFIDENCES = (0.5, 0.9, 0.95, 0.99)


# `Any`, not scipy-stubs' `rv_frozen`: the stubs type `interval` on a scalar confidence only.
def scipy_interval_lower(frozen: Any, confidences: Sequence[float]) -> NDArray[np.float64]:  # noqa: ANN401
    """scipy's lower bound, `ppf((1 - c) / 2)`: the quantity `interval(c)[0]` computes."""
    return np.asarray(frozen.interval(confidences)[0], dtype=np.float64)


def scipy_interval_upper(frozen: Any, confidences: Sequence[float]) -> NDArray[np.float64]:  # noqa: ANN401
    """`isf((1 - c) / 2)`, the quantity `interval(c)[1]` computes, rather than scipy's own `interval(c)[1]`.

    scipy's upper bound is `ppf((1 + c) / 2)`, a different rounding of the same quantile: an ulp of it is past the
    absolute tolerance wherever the quantile is steep.
    """
    return np.asarray(frozen.isf((1 - np.asarray(confidences)) / 2), dtype=np.float64)


@dataclass(frozen=True)
class Case(Generic[DistT]):
    """One polars-stats method paired with the `scipy.stats` attribute it must reproduce.

    Parametrising a parity test over a list of `Case` makes "add a method" one row rather than a new
    test. Per-distribution numeric grids stay in the test module; this type owns only the mapping from
    a method to its scipy oracle and the tolerance it must hold.

    Arguments:
        name: Method name, used only as the test id.
        kind: Which grid drives the comparison (see `Kind`).
        pl_fn: Builds the polars-stats expression from a distribution instance and an evaluation expr.
            For `kind="scalar"` the expr argument is unused (pass `pl.lit(0.0)`).
        scipy_attr: Attribute on the frozen scipy distribution producing the reference values, or a
            callable `(frozen, grid) -> values` when no single attribute computes the same quantity.
        tol: Absolute tolerance for the comparison; defaults to `DEFAULT_TOL`.
    """

    name: str
    kind: Kind
    pl_fn: Callable[[DistT, pl.Expr], pl.Expr]
    scipy_attr: str | Callable[[Any, Sequence[float]], Any]
    tol: float = DEFAULT_TOL


def assert_case_matches_scipy(
    case: Case[DistT],
    *,
    dist: DistT,
    scipy_frozen: object,
    value_grid: Sequence[float],
    quantiles: Sequence[float],
) -> None:
    """Assert one `Case` reproduces its scipy oracle across the grid selected by `case.kind`.

    `value_grid` / `quantiles` are owned by the calling test module because their support spans are
    distribution-specific.
    """
    if case.kind == "scalar":
        assert isinstance(case.scipy_attr, str)
        result = pl.DataFrame({"_": [0]}).select(r=case.pl_fn(dist, pl.lit(0.0)))["r"]
        expected = [getattr(scipy_frozen, case.scipy_attr)()]
    else:
        grids = {"value": value_grid, "quantile": quantiles, "confidence": CONFIDENCES}
        # scipy propagates a NaN evaluation point as NaN for every value-, quantile- and
        # confidence-keyed method; appending it here pins that contract for every method of every distribution.
        xs = [*grids[case.kind], float("nan")]
        result = pl.DataFrame({"x": xs}).select(r=case.pl_fn(dist, pl.col("x")))["r"]
        if callable(case.scipy_attr):
            expected = case.scipy_attr(scipy_frozen, xs)
        else:
            expected = getattr(scipy_frozen, case.scipy_attr)(xs)

    assert_series_equal(
        result, pl.Series(values=expected), rel_tol=0.0, abs_tol=case.tol, check_names=False, check_dtypes=False
    )
