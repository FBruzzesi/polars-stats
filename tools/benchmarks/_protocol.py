"""The publication protocol and summary that `publish.py` applies and the `report.py` notebook displays.

Needs polars only, so the notebook can import it without the compiled extension or scipy.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl

if TYPE_CHECKING:
    from collections.abc import Sequence

LOAD_RISE_LIMIT = 1.0
"""A cell whose 1-minute load rose by more than this while it ran is re-run, not quoted."""

MIN_CPU_RATIO = 0.9
"""A cell whose challenger was on a CPU for less than this share of its timed wall time was contended.

`scipy` and `scipy_roundtrip` compute on one thread, so uncontended they read 0.99 to 1.0, and about
0.45 with the cores oversubscribed twice over. `scipy_map_batches` reads near 2 because polars' own
threads run beside it, which makes it the least sensitive. Unlike the load average, this sees a short cell.
"""

STABILITY_TOLERANCE = 0.10
"""A cell measured in several runs is quoted only if its speedups agree within this fraction."""

WHOLE_SPEEDUP = 10.0
"""From here up a speedup prints as a whole number, below it with two significant figures."""

METHOD_FAMILIES = (
    ("pdf", "pmf", "log_pdf", "log_pmf", "cdf", "log_cdf", "sf", "log_sf"),
    ("ppf", "isf"),
    ("sample", "samples"),
    ("mean", "variance", "std", "entropy"),
)
"""Report labels grouped by method family, in display order: one summary row per family."""

DENSITY_LABELS = {"pdf": "pdf/pmf", "pmf": "pdf/pmf", "log_pdf": "log_pdf/log_pmf", "log_pmf": "log_pdf/log_pmf"}
"""Labels the two density families share one summary entry under."""


def format_speedup(speedup: float, unit: str = "x") -> str:
    """`speedup` as the README and the notebook print it, e.g. `12x` or `3.4x`."""
    return f"{speedup:.0f}{unit}" if speedup >= WHOLE_SPEEDUP else f"{speedup:.2g}{unit}"


def family_speedups(cells: pl.DataFrame, *, by: Sequence[str] = ()) -> pl.DataFrame:
    """The median and geometric-mean speedup per method family and row count, as the README and notebook show them.

    `cells` holds quotable cells only, with `method` (the report label), `rows`, `speedup` and every column in
    `by`. One row per `by` value, family and row count, sorted that way; `methods` lists the labels the family
    holds across every row count, so a method that was never measured is not implied.
    """
    display_order = [method for methods in METHOD_FAMILIES for method in methods]
    family_of = {method: index for index, methods in enumerate(METHOD_FAMILIES) for method in methods}
    ranked = cells.sort(pl.col("method").replace_strict(display_order, range(len(display_order)))).with_columns(
        family=pl.col("method").replace_strict(family_of, return_dtype=pl.Int64)
    )
    methods = ranked.group_by(*by, "family", maintain_order=True).agg(
        methods=pl.col("method").replace(DENSITY_LABELS).unique(maintain_order=True).str.join(", ")
    )
    return (
        ranked.group_by(*by, "family", "rows")
        .agg(median=pl.col("speedup").median(), geometric_mean=pl.col("speedup").log().mean().exp())
        .join(methods, on=[*by, "family"])
        .sort(*by, "family", "rows")
    )
