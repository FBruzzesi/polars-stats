# /// script
# dependencies = [
#     "altair>=5.4",
#     "great-tables>=1.2",
#     "marimo",
#     "polars>=2.1",
# ]
# requires-python = ">=3.10"
# ///

from __future__ import annotations

import marimo

__generated_with = "0.26.0"
app = marimo.App(width="full", app_title="polars-stats benchmarks")


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # polars-stats vs scipy.stats

    Every number on this page is a **speedup**: the challenger's median time divided by `polars_stats`' median time,
    for the same method on the same inputs. Above **1×** polars-stats is faster; below 1× the challenger is.

    **Pick the challenger in the sidebar.** All three call scipy's frozen distribution API
    (`scipy.stats.norm(loc=..., scale=...)`); they differ in what else they pay for.

    * `scipy` (default) times scipy on NumPy arrays already in memory: the comparison if you hold arrays and never
      touch a DataFrame.
    * `scipy_roundtrip` times `to_numpy()` on the frame's columns, scipy, and the result put back as a column: the
      comparison if you call scipy from an eager Polars pipeline.
    * `scipy_map_batches` times scipy inside a lazy `map_batches` over the same columns: the comparison if you stay in
      a `LazyFrame` without a plugin.

    `scipy` is scipy at its cheapest, so it gives the smallest speedups. From a Polars pipeline, and above all from a
    `LazyFrame`, scipy also pays to get the data out and the result back in. That cost is fixed per call plus one copy
    of the data, so it shows most at small row counts and on cheap methods. Switch the challenger to see how much it
    adds.

    **Regimes are separate code paths.** In `column` every parameter is a column, so each row has its own
    distribution; in `scalar` the parameters are Python numbers; in `broadcast` they are length-1 expressions. Compare
    cells within one regime, never across regimes.
    """)


@app.cell(hide_code=True)
def _(
    GT,
    LOAD_RISE_LIMIT,
    MIN_CPU_RATIO,
    challenger,
    family_speedups,
    format_rows,
    format_speedup,
    mo,
    pl,
    regime_order,
    shown,
):
    _palette = ["#c2410c", "#fdba74", "#ffffff", "#93c5fd", "#1d4ed8"]
    _quotable = shown.filter(pl.col("matches") & ~pl.col("flagged"))
    if _quotable.is_empty():
        _summary_table = mo.callout("No quotable cell matches the filters.", kind="warn")
    else:
        _summary = family_speedups(_quotable, by=["regime"])
        _row_counts = sorted(_summary["rows"].unique())
        _columns = [f"{_stat}_{_count}" for _count in _row_counts for _stat in ("median", "geometric_mean")]
        # log10, so the palette is linear on a log scale and 0 (1x) sits at its white midpoint.
        _wide = (
            _summary.with_columns(pl.col("median", "geometric_mean").log10())
            .pivot(on="rows", index=["regime", "family", "methods"], values=["median", "geometric_mean"])
            .sort(pl.col("regime").replace_strict(regime_order, range(len(regime_order))), "family")
            .select("regime", "methods", *_columns)
        )
        # Symmetric and at least 100x either way: data_color greys out anything beyond its domain.
        _reach = max(
            2.0, _summary.select(pl.max_horizontal(pl.col("median", "geometric_mean").log10().abs().max())).item()
        )
        _summary_table = (
            GT(_wide, rowname_col="methods", groupname_col="regime")
            .tab_header(
                title=f"Speedup vs {challenger.value}",
                subtitle="median and geometric mean over each row's distributions and methods",
            )
            .tab_stubhead("methods")
            .fmt(lambda value: "-" if value is None else format_speedup(10**value, unit="×"), columns=_columns)
            .data_color(columns=_columns, palette=_palette, domain=[-_reach, _reach], na_color="#f3f4f6")
            .cols_label(**{_column: "median" if _column.startswith("median") else "geo-mean" for _column in _columns})
        )
        for _count in _row_counts:
            _summary_table = _summary_table.tab_spanner(
                f"{format_rows(_count)} rows", columns=[f"median_{_count}", f"geometric_mean_{_count}"]
            )
    mo.vstack(
        [
            mo.md("## Summary"),
            _summary_table,
            mo.md(
                "One row per method family, grouped by regime, and one pair of columns per row count: the shape of "
                "the README summary, which is the `column` group at 10k, 100k and 1M rows against `scipy`. The "
                "median is the middle speedup over every distribution and method in the row. The geometric mean "
                "averages on a log scale, so a 2× win and a 2× loss cancel out; when the two differ, a few cells "
                "far from the rest are pulling the geometric mean. The colour follows the grid's scale: blue where "
                "polars-stats is faster, orange where the challenger is, white at parity.\n\n"
                "Both leave out the cells marked `!` (failed correctness check) or `*` (the load rose by more than "
                f"{LOAD_RISE_LIMIT:g}, or the challenger was on a CPU for less than {MIN_CPU_RATIO:.0%} of its wall "
                "time), as the README does. The sidebar filters apply: pick several row counts to add columns, "
                "several regimes to add groups."
            ),
        ]
    )


@app.cell(hide_code=True)
def _(LOAD_RISE_LIMIT, MIN_CPU_RATIO, grid, mo, spread, table):
    mo.ui.tabs(
        {
            "Speedup grid": mo.vstack(
                [
                    mo.md(
                        "One panel per regime (down) and row count (across). Inside a panel each row is a "
                        "distribution and each column a method; `samples ×10` draws 10 values per row. The number "
                        "is the speedup and the colour encodes it on a log scale centred on 1×: blue where "
                        "polars-stats is faster, orange where the challenger is, white at parity, saturating at "
                        "100× either way. Hover a cell for both median times.\n\n"
                        "`!` marks a failed correctness check: a challenger's output disagreed with polars_stats "
                        "beyond the harness's tolerance. Samplers are checked on output shape only, since two "
                        "random streams cannot agree on values. `*` marks a cell measured under contention: the "
                        f"1-minute load rose by more than {LOAD_RISE_LIMIT:g} while it ran, or the challenger was on "
                        f"a CPU for less than {MIN_CPU_RATIO:.0%} of its wall time. Neither kind is quotable; "
                        "re-run it."
                    ),
                    grid,
                ]
            ),
            "Spread": mo.vstack(
                [
                    mo.md(
                        "One tick per distribution for each method, so the horizontal spread shows how much the "
                        "speedup depends on the distribution. Tight ticks mean the method's speedup holds across "
                        "distributions; a wide spread means a single summary number hides large differences, and "
                        "the grid is the better guide. The dashed line is parity (1×). With several row counts "
                        "selected, each distribution contributes one tick per row count."
                    ),
                    spread,
                ]
            ),
            "Table": mo.vstack(
                [
                    mo.md(
                        "The grid's numbers as a table: one row per distribution, regime and row count, one column "
                        "per method. Sort a column to rank the distributions for that method, or copy exact values."
                    ),
                    table,
                ]
            ),
        }
    )


@app.cell(hide_code=True)
def _(environments, mo, pl):
    _fields = [
        "schema",
        "python",
        "platform",
        "polars",
        "scipy",
        "numpy",
        "polars_stats",
        "build",
        "cpu",
        "cores",
        "ram_bytes",
        "threads",
        "git_sha",
        "git_dirty",
        "extension_md5",
    ]
    _distinct_environments = (
        environments.group_by(_fields, maintain_order=True)
        .agg(parts=pl.col("part").unique().sort().str.join(", "), files=pl.len())
        .with_columns(ram_gib=(pl.col("ram_bytes") / 2**30).round(1))
        .drop("ram_bytes")
    )
    _environment_table = _distinct_environments.transpose(
        include_header=True,
        header_name="field",
        column_names=[f"environment {i + 1}" for i in range(_distinct_environments.height)],
    )
    _count = _distinct_environments.height
    _title = f"Provenance: {_count} environment{'s (mixed: check before comparing)' if _count > 1 else ''}"
    mo.accordion(
        {
            _title: mo.vstack(
                [
                    mo.md(
                        "The machine, library versions, build and commit the run was measured with. A number "
                        "belongs to this environment only."
                    ),
                    mo.ui.table(
                        _environment_table.with_columns(pl.all().cast(pl.String)),
                        selection=None,
                        page_size=20,
                    ),
                ]
            )
        }
    )


@app.cell(hide_code=True)
def _():
    import json
    from pathlib import Path

    import altair as alt
    import marimo as mo
    import polars as pl
    from _protocol import LOAD_RISE_LIMIT, MIN_CPU_RATIO, family_speedups, format_speedup
    from great_tables import GT

    return (
        GT,
        LOAD_RISE_LIMIT,
        MIN_CPU_RATIO,
        Path,
        alt,
        family_speedups,
        format_speedup,
        json,
        mo,
        pl,
    )


@app.cell(hide_code=True)
def _(mo):
    RESULTS = mo.notebook_dir() / "results"
    REFERENCE_CONTENDER = "polars_stats"
    DEFAULT_CHALLENGER = "scipy"
    REGIMES = ("column", "scalar", "broadcast")
    METHOD_ORDER = (
        "sample",
        "samples",
        "density",
        "log_density",
        "cdf",
        "log_cdf",
        "sf",
        "log_sf",
        "ppf",
        "isf",
        "mean",
        "variance",
        "std",
        "entropy",
    )
    # The harness resolves `density` per family; one column per token keeps the grid dense.
    LABEL_TO_METHOD = {
        "pdf": "density",
        "pmf": "density",
        "log_pdf": "log_density",
        "log_pmf": "log_density",
    }
    MILLION = 1_000_000
    return (
        DEFAULT_CHALLENGER,
        LABEL_TO_METHOD,
        METHOD_ORDER,
        MILLION,
        REFERENCE_CONTENDER,
        REGIMES,
        RESULTS,
    )


@app.cell(hide_code=True)
def _(RESULTS, mo):
    _runs = sorted(
        {p.relative_to(RESULTS).parts[0] for p in RESULTS.rglob("*.json") if p.parent != RESULTS}, reverse=True
    )
    mo.stop(
        not _runs,
        mo.callout(
            mo.md(
                "No run found under `tools/benchmarks/results/<run>/`. Write one with "
                "`--format json --output-dir tools/benchmarks/results/<run>`."
            ),
            kind="warn",
        ),
    )
    run = mo.ui.dropdown(_runs, value=_runs[0], label="Run")
    return (run,)


@app.cell(hide_code=True)
def _(
    LABEL_TO_METHOD,
    METHOD_ORDER,
    Path,
    REFERENCE_CONTENDER,
    REGIMES,
    RESULTS,
    json,
    pl,
    run,
):
    def load_run(run_dir: Path) -> tuple[pl.DataFrame, pl.DataFrame]:
        """One row per cell and one row per report file.

        Each cell carries `<contender>_ms` (p50) and `<contender>_cpu` (CPU over wall time, null before schema 7).
        """
        records, envs = [], []
        for path in sorted(run_dir.rglob("*.json")):
            report = json.loads(path.read_text(encoding="utf-8"))
            part = str(path.parent.relative_to(run_dir))
            envs.append(
                {
                    "part": part,
                    "file": path.name,
                    "schema": report["schema"],
                    **report["environment"],
                }
            )
            for result in report["results"]:
                record = {
                    "distribution": report["distribution"],
                    "regime": result["regime"],
                    "method": result["method"],
                    "n_samples": result["n_samples"],
                    "rows": result["rows"],
                    "matches": result["matches"],
                    "load_rise": result["load_1m_after"] - result["load_1m_before"],
                    "part": part,
                }
                for contender, measurement in result["measurements"].items():
                    record[f"{contender}_ms"] = measurement["p50_ms"]
                    record[f"{contender}_cpu"] = measurement.get("cpu_ratio")
                records.append(record)
        token = pl.col("method").replace(LABEL_TO_METHOD)
        frame = pl.DataFrame(records, infer_schema_length=None).with_columns(
            label=pl.when(pl.col("n_samples").is_null())
            .then(token)
            .otherwise(pl.format("{} ×{}", token, pl.col("n_samples"))),
            method_rank=token.replace_strict(
                METHOD_ORDER,
                range(len(METHOD_ORDER)),
                default=len(METHOD_ORDER),
            ),
        )
        return frame, pl.DataFrame(envs, infer_schema_length=None)

    cells, environments = load_run(RESULTS / run.value)
    label_order = (
        cells.select("label", "method_rank", "n_samples").unique().sort("method_rank", "n_samples")["label"].to_list()
    )
    distribution_order = sorted(cells["distribution"].unique())
    regime_order = [r for r in REGIMES if r in set(cells["regime"])]
    row_order = sorted(cells["rows"].unique())
    measured_challengers = [
        c.removesuffix("_ms") for c in cells.columns if c.endswith("_ms") and c != f"{REFERENCE_CONTENDER}_ms"
    ]
    return (
        cells,
        distribution_order,
        environments,
        label_order,
        measured_challengers,
        regime_order,
        row_order,
    )


@app.cell(hide_code=True)
def _(
    DEFAULT_CHALLENGER,
    MILLION,
    distribution_order,
    label_order,
    measured_challengers,
    mo,
    regime_order,
    row_order,
    run,
):
    def format_rows(rows: int) -> str:
        return f"{rows / MILLION:g}M" if rows >= MILLION else f"{rows / 1e3:g}k"

    challenger = mo.ui.dropdown(
        measured_challengers,
        value=DEFAULT_CHALLENGER if DEFAULT_CHALLENGER in measured_challengers else measured_challengers[0],
        label="Challenger",
    )
    regime_filter = mo.ui.multiselect(
        regime_order,
        value=["column"] if "column" in regime_order else regime_order[:1],
        label="Regimes",
        full_width=True,
    )
    rows_filter = mo.ui.multiselect(
        {format_rows(r): r for r in row_order},
        value=[format_rows(MILLION if MILLION in row_order else row_order[-1])],
        label="Rows",
        full_width=True,
    )
    distribution_filter = mo.ui.multiselect(
        distribution_order,
        value=distribution_order,
        label="Distributions",
        full_width=True,
    )
    method_filter = mo.ui.multiselect(label_order, value=label_order, label="Methods", full_width=True)
    hide_flagged = mo.ui.switch(label="Hide cells measured under contention (*)")

    mo.sidebar(
        [
            mo.md("### Filters"),
            run,
            challenger,
            mo.md("<small>What polars-stats is compared against; the table at the top explains each.</small>"),
            regime_filter,
            rows_filter,
            hide_flagged,
            distribution_filter,
            method_filter,
        ],
        width="24rem",
    )
    return (
        challenger,
        distribution_filter,
        format_rows,
        hide_flagged,
        method_filter,
        regime_filter,
        rows_filter,
    )


@app.cell(hide_code=True)
def _(
    LOAD_RISE_LIMIT,
    MIN_CPU_RATIO,
    REFERENCE_CONTENDER,
    cells,
    challenger,
    distribution_filter,
    format_rows,
    format_speedup,
    hide_flagged,
    method_filter,
    pl,
    regime_filter,
    row_order,
    rows_filter,
):
    def with_speedups(cells: pl.DataFrame, challenger: str) -> pl.DataFrame:
        """The cells `challenger` was measured on, with their speedup, the `flagged` verdict and display fields."""
        speedup = pl.col(f"{challenger}_ms") / pl.col(f"{REFERENCE_CONTENDER}_ms")
        cpu_taken = (pl.col(f"{challenger}_cpu").cast(pl.Float64) < MIN_CPU_RATIO).fill_null(value=False)
        return (
            cells.filter(pl.col(f"{challenger}_ms").is_not_null())
            .with_columns(
                speedup=speedup,
                challenger_ms=pl.col(f"{challenger}_ms"),
                polars_stats_ms=pl.col(f"{REFERENCE_CONTENDER}_ms"),
                flagged=(pl.col("load_rise") > LOAD_RISE_LIMIT) | cpu_taken,
            )
            .with_columns(
                rows_label=pl.col("rows").replace_strict(
                    {r: format_rows(r) for r in row_order},
                    return_dtype=pl.String,
                ),
                speedup_text=pl.col("speedup").map_elements(
                    lambda speedup: format_speedup(speedup, unit=""), return_dtype=pl.String
                )
                + pl.when(~pl.col("matches")).then(pl.lit("!")).otherwise(pl.lit(""))
                + pl.when(pl.col("flagged")).then(pl.lit("*")).otherwise(pl.lit("")),
            )
        )

    _predicates = [
        pl.col("distribution").is_in(distribution_filter.value),
        pl.col("label").is_in(method_filter.value),
        pl.col("regime").is_in(regime_filter.value),
        pl.col("rows").is_in(rows_filter.value),
    ]
    if hide_flagged.value:
        _predicates.append(~pl.col("flagged"))
    shown = with_speedups(cells, challenger.value).filter(_predicates)
    return (shown,)


@app.cell(hide_code=True)
def _(alt):
    SPEEDUP_DOMAIN = (0.01, 100.0)

    def speedup_color() -> alt.Color:
        """Diverging log scale centred on parity, clamped at 100x either way so colours compare across filters."""
        return alt.Color(
            "speedup:Q",
            scale=alt.Scale(
                type="log",
                domain=list(SPEEDUP_DOMAIN),
                domainMid=1,
                clamp=True,
                scheme="blueorange",
                reverse=True,
            ),
            legend=alt.Legend(
                title="speedup",
                values=[0.01, 0.1, 1, 10, 100],
                labelExpr="datum.label + '×'",
                orient="right",
                gradientLength=240,
            ),
        )

    return (speedup_color,)


@app.cell(hide_code=True)
def _(
    alt,
    challenger,
    distribution_order,
    format_rows,
    label_order,
    regime_order,
    row_order,
    shown,
    speedup_color,
):
    _tooltip = [
        alt.Tooltip("distribution:N"),
        alt.Tooltip("method:N", title="method called"),
        alt.Tooltip("regime:N"),
        alt.Tooltip("rows:Q", format=","),
        alt.Tooltip("speedup:Q", format=".2f"),
        alt.Tooltip("polars_stats_ms:Q", title="polars_stats ms", format=",.3f"),
        alt.Tooltip("challenger_ms:Q", title=f"{challenger.value} ms", format=",.3f"),
        alt.Tooltip("load_rise:Q", title="load rise", format=".2f"),
        alt.Tooltip("matches:N", title="correctness check passed"),
    ]
    _base = alt.Chart().encode(
        x=alt.X(
            "label:N",
            sort=label_order,
            title=None,
            axis=alt.Axis(orient="top", labelAngle=-35, labelFontSize=11),
        ),
        y=alt.Y(
            "distribution:N",
            sort=distribution_order,
            title=None,
            axis=alt.Axis(labelFontSize=11),
        ),
    )
    _rect = _base.mark_rect(stroke="white", strokeWidth=1.5, cornerRadius=2).encode(
        color=speedup_color(), tooltip=_tooltip
    )
    _text = _base.mark_text(fontSize=10).encode(
        text="speedup_text:N",
        color=alt.condition(
            "abs(log(datum.speedup) / LN10) > 1.15",
            alt.value("white"),
            alt.value("#1f2328"),
        ),
        tooltip=_tooltip,
    )
    grid = (
        alt.layer(_rect, _text, data=shown)
        .properties(width=alt.Step(46), height=alt.Step(26))
        .facet(
            row=alt.Row(
                "regime:N",
                sort=regime_order,
                title=None,
                header=alt.Header(labelFontSize=13, labelFontWeight="bold"),
            ),
            column=alt.Column(
                "rows_label:N",
                sort=[format_rows(r) for r in row_order],
                title=None,
                header=alt.Header(labelFontSize=13, labelFontWeight="bold"),
            ),
            spacing=18,
        )
        .configure_view(stroke=None)
        .configure_axis(domain=False, ticks=False)
    )
    return (grid,)


@app.cell(hide_code=True)
def _(alt, label_order, regime_order, shown, speedup_color):
    _ticks = (
        alt.Chart()
        .mark_tick(thickness=2.5, size=16)
        .encode(
            x=alt.X(
                "speedup:Q",
                scale=alt.Scale(type="log"),
                title="speedup (log)",
                axis=alt.Axis(format="~g"),
            ),
            y=alt.Y("label:N", sort=label_order, title=None),
            color=speedup_color(),
            tooltip=[
                "distribution",
                "label",
                "regime",
                alt.Tooltip("rows:Q", format=","),
                alt.Tooltip("speedup:Q", format=".2f"),
            ],
        )
    )
    _parity = alt.Chart().mark_rule(color="#6b7280", strokeDash=[4, 3]).encode(x=alt.datum(1))
    spread = (
        alt.layer(_ticks, _parity, data=shown)
        .properties(width=760, height=alt.Step(18))
        .facet(
            row=alt.Row(
                "regime:N",
                sort=regime_order,
                title=None,
                header=alt.Header(labelFontSize=13, labelFontWeight="bold"),
            ),
            spacing=14,
        )
    )
    return (spread,)


@app.cell(hide_code=True)
def _(label_order, mo, pl, regime_order, shown):
    _pivot = shown.pivot(
        on="label",
        on_columns=[label for label in label_order if label in set(shown["label"])],
        index=["distribution", "regime", "rows"],
        values="speedup",
    ).sort(
        pl.col("distribution"),
        pl.col("regime").replace_strict(regime_order, range(len(regime_order))),
        pl.col("rows"),
    )
    table = mo.ui.table(
        _pivot,
        format_mapping={c: "{:.1f}×" for c in _pivot.columns if c not in ("distribution", "regime", "rows")}
        | {"rows": lambda v: f"{int(v):,}"},
        selection=None,
        page_size=40,
        max_columns=None,
        freeze_columns_left=["distribution", "regime", "rows"],
    )
    return (table,)


if __name__ == "__main__":
    app.run()
