"""Turn benchmark runs into the curated results, and the tables the README and the docs page show.

```terminal
uv run --group tools -m tools.benchmarks.publish tools/benchmarks/results/<run-a> tools/benchmarks/results/<run-b>
```

Each run is a directory of `json` reports (schema 5 or later), searched recursively. Runs from different
machines, builds or library versions are refused rather than averaged.
"""

from __future__ import annotations

import functools
import itertools
import json
import textwrap
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Literal, NamedTuple, TypedDict, TypeGuard, get_args

import polars as pl
from cyclopts import App, Parameter
from great_tables import GT, loc, md, style

from tools.benchmarks._harness import (
    REFERENCE_CONTENDER,
    Challenger,
    Environment,
    Regime,
    is_challenger,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence

    from tools.benchmarks._harness import ReportPayload

    Embed = Callable[[str, GT, str], str]
    """Puts one table into the markdown: its file stem, the table, and its alt text."""

Status = Literal["ok", "mismatch", "load", "unstable", "partial"]
"""Why a cell is or is not quotable, worst first: a failed correctness gate, a contended machine,
run-to-run disagreement, then a cell that some runs did not measure."""

_MIN_SCHEMA = 5
"""The first schema whose `environment` carries the machine provenance the comparison needs."""

_LOAD_RISE_LIMIT = 1.0
"""A cell whose 1-minute load rose by more than this while it ran is re-run, not quoted."""

_MIN_CPU_RATIO = 0.9
"""A cell whose challenger was on a CPU for less than this share of its timed wall time was contended.

`scipy` and `scipy_roundtrip` compute on one thread, so uncontended they read 0.99 to 1.0, and about
0.45 with the cores oversubscribed twice over. `scipy_map_batches` reads near 2 because polars' own
threads run beside it, which makes it the least sensitive. Unlike the load average, this sees a short cell.
"""

_STABILITY_TOLERANCE = 0.10
"""A cell measured in several runs is quoted only if its speedups agree within this fraction."""

_WHOLE_SPEEDUP = 10.0
"""From here up a speedup prints as a whole number, below it with two significant figures."""

_TIMES = "\N{MULTIPLICATION SIGN}"
_DASH = "\N{EN DASH}"
_GEO_MEAN = "geo\N{NON-BREAKING HYPHEN}mean"

_METHOD_FAMILIES: Mapping[str, tuple[str, ...]] = {
    "density and probabilities": ("pdf", "pmf", "log_pdf", "log_pmf", "cdf", "log_cdf", "sf", "log_sf"),
    "quantiles": ("ppf", "isf"),
    "sampling": ("sample", "samples"),
    "moments": ("mean", "variance", "std", "entropy"),
}
"""Report labels grouped by method family, in display order: a summary row and a regime-table spanner each."""

_DISPLAY_ORDER = [method for methods in _METHOD_FAMILIES.values() for method in methods]
_FAMILY_OF = {method: index for index, methods in enumerate(_METHOD_FAMILIES.values()) for method in methods}

_DENSITY_LABELS = {"pdf": "pdf/pmf", "pmf": "pdf/pmf", "log_pdf": "log_pdf/log_pmf", "log_pmf": "log_pdf/log_pmf"}
"""Labels the two density families share one summary row and one regime-table column under."""

_PALETTE = ["#c2410c", "#fdba74", "#ffffff", "#93c5fd", "#1d4ed8"]
"""Orange where the challenger is faster, white at parity, blue where polars_stats is."""

_MISSING_COLOUR = "#f3f4f6"

_MIN_COLOUR_REACH = 2.0
"""The colour scale spans at least 100x either way, in log10; wider when a value goes past it."""

_MARKDOWN_WIDTH = 120
"""The repository's markdown line limit (rumdl MD013), which the summary's caption must respect."""

_THOUSAND = 1_000
_MILLION = 1_000_000

_OVERHEAD_ANCHOR = "the-three-scipy-contenders-mostly-measure-the-same-thing"
"""The tools README section that measures what a pipeline adds on top of `scipy`."""

SharedField = Literal[
    "python",
    "build",
    "cpu",
    "cores",
    "ram_bytes",
    "threads",
    "polars_stats",
    "polars",
    "scipy",
    "numpy",
    "extension_md5",
]
"""The `Environment` fields every run must share for their numbers to be comparable."""

RunField = Literal["platform", "git_sha", "git_dirty"]
"""The `Environment` fields that may differ between runs. Each run's `git_sha` goes to `environment.json`."""

_SHARED_FIELDS: tuple[SharedField, ...] = get_args(SharedField)

if _unclassified := sorted(set(Environment.__required_keys__) ^ {*_SHARED_FIELDS, *get_args(RunField)}):
    # Otherwise a new provenance field would be neither compared across runs nor recorded per run.
    _msg = f"Environment fields that are not exactly one of SharedField and RunField: {_unclassified}"
    raise RuntimeError(_msg)

_CELL_KEYS = ("distribution", "regime", "method", "n_samples", "rows")
"""What identifies a cell, across challengers and runs."""

_REGIME_PROSE: Mapping[Regime, str] = {
    "column": (
        "every parameter is a column, so each row has its own distribution. This is the per-row workload "
        "polars-stats is built for."
    ),
    "scalar": "every parameter is a Python number, which takes polars-stats' constant-parameter fast path.",
    "broadcast": "every parameter is a length-1 expression such as `pl.lit(2.0)`, broadcast to every row.",
}
"""What each regime means, in the order the tables show them: the per-row workload first."""

_REGIME_ORDER: tuple[Regime, ...] = tuple(_REGIME_PROSE)

_CHALLENGER_PROSE: Mapping[Challenger, str] = {
    "scipy_roundtrip": "scipy's frozen API on `to_numpy()` copies of the same columns, the result put back as a column",
    "scipy_map_batches": "scipy's frozen API inside `pl.map_batches` over the same columns",
    "scipy": "scipy's frozen API on NumPy arrays already in memory",
}

_HARNESS_URL = "https://github.com/FBruzzesi/polars-stats/tree/main/tools/benchmarks"
"""Absolute, because the README is also the PyPI description, where a relative link breaks."""

_RAW_URL = "https://raw.githubusercontent.com/FBruzzesi/polars-stats/main"
"""Where the README's table images are served from, absolute for the same reason."""

_PERFORMANCE_URL = "https://fbruzzesi.github.io/polars-stats/performance/"
"""The docs page with every cell, which the README links to instead of showing them."""

SUMMARY_HEADING = "## Performance"
"""The README block's heading, written inside the markers so an empty block renders nothing."""

SUMMARY_START = "<!-- benchmark-summary:start -->"
SUMMARY_END = "<!-- benchmark-summary:end -->"


class RunProvenance(TypedDict):
    """One run directory as `environment.json` records it."""

    name: str
    git_shas: list[str]
    """Every commit its reports were measured at; more than one means the harness changed mid-run."""


class Provenance(TypedDict):
    """The `environment.json` written next to the results: what produced them."""

    runs: list[RunProvenance]
    environment: Environment


class CellRecord(TypedDict):
    """One measurement of one cell against one challenger, in one run."""

    run: int
    measurement: int
    """The harness result this row came from, shared by its challengers; a re-run is a new measurement."""
    distribution: str
    regime: Regime
    method: str
    n_samples: int | None
    rows: int
    challenger: Challenger
    polars_stats_ms: float
    challenger_ms: float
    matches: bool
    load_rise: float
    cpu_ratio: float | None
    """The challenger's CPU time over wall time; `None` before schema 7."""
    git_sha: str | None


def _is_report(document: object) -> TypeGuard[ReportPayload]:
    """Whether `document` claims to be a `json` report of schema `_MIN_SCHEMA` or later.

    A `TypeGuard`, not a `TypeIs`: only the schema stamp is checked, so a `False` says nothing about
    the shape of what failed.
    """
    return isinstance(document, dict) and isinstance(schema := document.get("schema"), int) and schema >= _MIN_SCHEMA


def _read_reports(run_dir: Path) -> Iterator[ReportPayload]:
    paths = sorted(run_dir.rglob("*.json"))
    if not paths:
        msg = f"{run_dir}: no json report found"
        raise ValueError(msg)
    for path in paths:
        document = json.loads(path.read_text(encoding="utf-8"))
        if not _is_report(document):
            msg = f"{path}: not a json report of schema {_MIN_SCHEMA} or later, which machine provenance needs"
            raise ValueError(msg)
        yield document


def load_cells(run_dirs: Sequence[Path]) -> tuple[pl.DataFrame, Environment]:
    """One row per run, measured cell and challenger, plus the environment every report shares.

    Raises:
        ValueError: when a run holds no report, a report predates schema 5 or was measured from a
            checkout with uncommitted changes, or two reports differ on a `SharedField`.
    """
    records: list[CellRecord] = []
    first: Environment | None = None
    measurement_ids = itertools.count()
    for run, run_dir in enumerate(run_dirs):
        for report in _read_reports(run_dir):
            environment = report["environment"]
            where = f"{run_dir}/{report['distribution']}"
            if environment["git_dirty"] is not False:
                msg = f"{where}: measured with git_dirty={environment['git_dirty']}; commit, then re-run it"
                raise ValueError(msg)
            if first is None:
                first = environment
            elif differing := [key for key in _SHARED_FIELDS if environment[key] != first[key]]:
                msg = f"{where}: differs from the first report in {', '.join(differing)}"
                raise ValueError(msg)
            for result in report["results"]:
                measurements = result["measurements"]
                reference_ms = measurements[REFERENCE_CONTENDER]["p50_ms"]
                measurement_id = next(measurement_ids)
                records.extend(
                    {
                        "run": run,
                        "measurement": measurement_id,
                        "distribution": report["distribution"],
                        "regime": result["regime"],
                        "method": result["method"],
                        "n_samples": result["n_samples"],
                        "rows": result["rows"],
                        "challenger": name,
                        "polars_stats_ms": reference_ms,
                        "challenger_ms": measurement["p50_ms"],
                        "matches": result["matches"],
                        "load_rise": result["load_1m_after"] - result["load_1m_before"],
                        "cpu_ratio": measurement.get("cpu_ratio"),
                        "git_sha": environment["git_sha"],
                    }
                    for name, measurement in measurements.items()
                    if is_challenger(name)
                )
    if first is None:
        msg = "no run directory given"
        raise ValueError(msg)
    return pl.DataFrame(records, infer_schema_length=None), first


def curate(cells: pl.DataFrame) -> pl.DataFrame:
    """One row per cell and challenger: the median p50 of each side across runs, the speedup, and a `Status`.

    `speedup` is the challenger's time over `polars_stats`'s, so above 1 means `polars_stats` is faster.
    A cell measured more than once in one run keeps its least contended measurement there, every challenger
    with it, so a re-run replaces a flagged cell; a failed correctness gate in any measurement still counts.
    `polars_stats_ms` belongs to the cell, so it is the same for every challenger.
    """
    run_count = cells["run"].n_unique()
    contended = (pl.col("load_rise") > _LOAD_RISE_LIMIT) | (
        pl.col("cpu_ratio").cast(pl.Float64) < _MIN_CPU_RATIO
    ).fill_null(value=False)
    status = (
        pl.when(~pl.col("matches"))
        .then(pl.lit("mismatch"))
        .when(pl.col("contended"))
        .then(pl.lit("load"))
        .when(pl.col("speedup_spread") > _STABILITY_TOLERANCE)
        .then(pl.lit("unstable"))
        .when(pl.col("runs") < run_count)
        .then(pl.lit("partial"))
        .otherwise(pl.lit("ok"))
    )
    measured = cells.with_columns(contended=contended).with_columns(
        matches=pl.col("matches").all().over(*_CELL_KEYS, "challenger"),
        measurement_contended=pl.col("contended").any().over("measurement"),
    )
    least_contended = (
        pl.col("measurement")
        .sort_by("measurement_contended", "load_rise", "measurement")
        .first()
        .over("run", *_CELL_KEYS)
    )
    chosen = measured.filter(pl.col("measurement") == least_contended)
    reference = (
        chosen.unique(["run", *_CELL_KEYS], maintain_order=True)
        .group_by(_CELL_KEYS, maintain_order=True)
        .agg(polars_stats_ms=pl.col("polars_stats_ms").median())
    )
    run_speedup = pl.col("challenger_ms") / pl.col("polars_stats_ms")
    return (
        chosen.group_by(*_CELL_KEYS, "challenger", maintain_order=True)
        .agg(
            challenger_ms=pl.col("challenger_ms").median(),
            runs=pl.len(),
            matches=pl.col("matches").first(),
            contended=pl.col("contended").any(),
            speedup_spread=run_speedup.max() / run_speedup.min() - 1.0,
        )
        .join(reference, on=list(_CELL_KEYS), nulls_equal=True, maintain_order="left")
        .with_columns(speedup=pl.col("challenger_ms") / pl.col("polars_stats_ms"))
        .with_columns(status=status.cast(pl.Enum(get_args(Status))))
        .select(*_CELL_KEYS, "challenger", "polars_stats_ms", "challenger_ms", "speedup", "runs", "status")
    )


def results_table(curated: pl.DataFrame) -> pl.DataFrame:
    """`curated` as `results.csv` holds it: one row per cell, then `<challenger>_ms`, `_speedup` and `_status`.

    Raises:
        RuntimeError: when a cell's `polars_stats_ms` differs between challengers, which would split it in two.
    """
    values = {"challenger_ms": "ms", "speedup": "speedup", "status": "status"}
    challengers = curated["challenger"].unique(maintain_order=True).to_list()
    table = curated.pivot(on="challenger", index=[*_CELL_KEYS, "polars_stats_ms"], values=list(values)).select(
        *_CELL_KEYS,
        "polars_stats_ms",
        *(
            pl.col(f"{value}_{challenger}").alias(f"{challenger}_{suffix}")
            for challenger in challengers
            for value, suffix in values.items()
        ),
    )
    if table.height != curated.select(_CELL_KEYS).unique().height:
        msg = "a cell's polars_stats_ms differs between challengers, so results.csv would hold it twice"
        raise RuntimeError(msg)
    return table


class _Measured(NamedTuple):
    run: int
    polars_stats_ms: float
    challenger_ms: float
    matches: bool
    load_rise: float
    cpu_ratio: float | None
    challenger: str = "scipy"
    measurement: int | None = None
    """Rows sharing a measurement came from one harness result; `None` gives the row its own."""


def _check_curate_flags_each_status() -> None:
    """Prove `curate` ranks each `Status`, counts runs, and lets a clean re-run replace a contended one.

    The two-challenger re-run fails if the choice is made per challenger: the stale measurement is clean
    for `scipy_roundtrip`, and its slower `polars_stats` time would make that challenger `unstable`.
    """
    base = {"distribution": "d", "method": "cdf", "n_samples": None, "rows": 10}
    clean = _Measured(1, 1.0, 2.0, matches=True, load_rise=0.0, cpu_ratio=1.0)
    stale = clean._replace(run=0, polars_stats_ms=9.0, measurement=0)
    cases: dict[str, tuple[dict[str, tuple[Status, int]], list[_Measured]]] = {
        "ok": ({"scipy": ("ok", 2)}, [clean._replace(run=0), clean._replace(challenger_ms=2.1, cpu_ratio=None)]),
        "mismatch": ({"scipy": ("mismatch", 2)}, [clean._replace(run=0, matches=False, load_rise=5.0), clean]),
        "load rise": ({"scipy": ("load", 2)}, [clean._replace(run=0, load_rise=1.5), clean]),
        "cpu taken": ({"scipy": ("load", 2)}, [clean._replace(run=0, cpu_ratio=0.5), clean]),
        "unstable": ({"scipy": ("unstable", 2)}, [clean._replace(run=0), clean._replace(challenger_ms=3.0)]),
        "partial": ({"scipy": ("partial", 1)}, [clean._replace(run=0)]),
        "re-run": (
            {"scipy": ("ok", 2)},
            [clean._replace(run=0, challenger_ms=9.0, load_rise=1.5), clean._replace(run=0), clean],
        ),
        "re-run, two challengers": (
            {"scipy": ("ok", 2), "scipy_roundtrip": ("ok", 2)},
            [
                stale._replace(cpu_ratio=0.5),
                stale._replace(challenger="scipy_roundtrip"),
                *(
                    clean._replace(run=run, challenger=challenger, measurement=1 + run)
                    for run in (0, 1)
                    for challenger in ("scipy", "scipy_roundtrip")
                ),
            ],
        ),
    }
    measurement_ids: dict[tuple[str, int | str], int] = {}
    rows = []
    for label, (_, measurements) in cases.items():
        for index, measured in enumerate(measurements):
            key = (label, measured.measurement if measured.measurement is not None else f"row {index}")
            measurement_id = measurement_ids.setdefault(key, len(measurement_ids))
            rows.append({**base, "regime": label, **measured._asdict(), "measurement": measurement_id})
    frame = pl.DataFrame(rows, infer_schema_length=None)
    curated = curate(frame)
    got = {
        (label, challenger): (status, runs)
        for label, challenger, status, runs in curated.select("regime", "challenger", "status", "runs").iter_rows()
    }
    expected = {
        (label, challenger): verdict
        for label, (verdicts, _) in cases.items()
        for challenger, verdict in verdicts.items()
    }
    if got != expected:
        msg = f"curate assigns the wrong status or run count: {got}"
        raise RuntimeError(msg)
    results_table(curated)


_check_curate_flags_each_status()


def _fill(prose: str, bullet: str = "") -> str:
    indent = " " * 4 if bullet else ""
    return textwrap.fill(
        prose,
        width=_MARKDOWN_WIDTH,
        initial_indent=bullet,
        subsequent_indent=indent,
        break_long_words=False,
        break_on_hyphens=False,
    )


def _rows_label(rows: int) -> str:
    return f"{rows / _MILLION:g}M" if rows >= _MILLION else f"{rows / _THOUSAND:g}k"


def _format_speedup(speedup: float) -> str:
    return f"{speedup:.0f}{_TIMES}" if speedup >= _WHOLE_SPEEDUP else f"{speedup:.2g}{_TIMES}"


def _family_speedups(cells: pl.DataFrame, *, by: Sequence[str] = ()) -> pl.DataFrame:
    """The median and geometric-mean speedup per method family and row count, sorted by `by`, family and rows.

    `cells` holds quotable cells only, with `method` (the report label), `rows`, `speedup` and every column in
    `by`. `methods` lists the labels a family holds across every row count, so a method never measured is not
    implied.
    """
    ranked = cells.sort(pl.col("method").replace_strict(_DISPLAY_ORDER, range(len(_DISPLAY_ORDER)))).with_columns(
        family=pl.col("method").replace_strict(_FAMILY_OF, return_dtype=pl.Int64)
    )
    methods = ranked.group_by(*by, "family", maintain_order=True).agg(
        methods=pl.col("method").replace(_DENSITY_LABELS).unique(maintain_order=True).str.join(", ")
    )
    return (
        ranked.group_by(*by, "family", "rows")
        .agg(median=pl.col("speedup").median(), geometric_mean=pl.col("speedup").log().mean().exp())
        .join(methods, on=[*by, "family"])
        .sort(*by, "family", "rows")
    )


def _colour_reach(log_speedups: pl.DataFrame) -> float:
    """How far, in log10, the colour scale must reach either way so no value falls off it.

    `data_color` greys a value outside its domain as if it were missing, and a symmetric domain keeps 1x white.
    """
    furthest = log_speedups.select(pl.max_horizontal(pl.all().abs().max())).item()
    return max(_MIN_COLOUR_REACH, furthest or 0.0)


def _speedup_cells(table: GT, columns: list[str], reach: float) -> GT:
    """Print `columns`, which hold log10 speedups, as speedups coloured on a log scale centred on 1x."""
    return table.fmt(
        lambda log_speedup: _DASH if log_speedup is None else _format_speedup(10**log_speedup), columns=columns
    ).data_color(columns=columns, palette=_PALETTE, domain=[-reach, reach], na_color=_MISSING_COLOUR)


def summary_table(quotable: pl.DataFrame, *, challenger: Challenger) -> GT:
    """Each method family's median and geometric-mean speedup: a row group per regime, a column pair per row count."""
    summary = _family_speedups(quotable, by=["regime"])
    row_counts = sorted(summary["rows"].unique())
    columns = [f"{stat}_{count}" for count in row_counts for stat in ("median", "geometric_mean")]
    wide = (
        summary.with_columns(pl.col("median", "geometric_mean").log10())
        .pivot(on="rows", index=["regime", "family", "methods"], values=["median", "geometric_mean"])
        .sort(pl.col("regime").replace_strict(_REGIME_ORDER, range(len(_REGIME_ORDER))), "family")
        .select("regime", "methods", *columns)
    )
    table = (
        GT(wide, rowname_col="methods", groupname_col="regime", id="speedup-summary")
        .tab_header(
            title=f"Speedup vs {challenger}",
            subtitle="median and geometric mean over each row's distributions and methods",
        )
        .tab_stubhead("methods")
        .cols_label({column: "median" if column.startswith("median") else _GEO_MEAN for column in columns})
        .tab_style(style=style.text(weight="bold"), locations=loc.row_groups())
    )
    for count in row_counts:
        table = table.tab_spanner(f"{_rows_label(count)} rows", columns=[f"median_{count}", f"geometric_mean_{count}"])
    return _speedup_cells(table, columns, _colour_reach(wide.select(columns)))


def _scored_cells(curated: pl.DataFrame, challenger: Challenger) -> pl.DataFrame:
    """Every cell against `challenger`, with its table column label and a log10 speedup, null unless `ok`."""
    label = pl.col("method").replace(_DENSITY_LABELS)
    return curated.filter(pl.col("challenger") == challenger).select(
        "distribution",
        "regime",
        "rows",
        "n_samples",
        log_speedup=pl.when(pl.col("status") == "ok").then(pl.col("speedup").log10()),
        label=pl.when(pl.col("n_samples").is_null())
        .then(label)
        .otherwise(pl.format(f"{{}} {_TIMES}{{}}", label, pl.col("n_samples"))),
        rank=pl.col("method").replace_strict(_DISPLAY_ORDER, range(len(_DISPLAY_ORDER))),
        family=pl.col("method").replace_strict(_FAMILY_OF, return_dtype=pl.Int64),
    )


def regime_table(scored: pl.DataFrame, *, regime: Regime, challenger: Challenger, reach: float) -> GT:
    """One regime from `_scored_cells`: every method's speedup, with each distribution's row counts side by side."""
    cells = scored.filter(pl.col("regime") == regime)
    row_labels = {count: _rows_label(count) for count in cells["rows"].unique()}
    columns = cells.select("label", "rank", "n_samples", "family").unique().sort("rank", "n_samples")
    labels = columns["label"].unique(maintain_order=True).to_list()
    wide = (
        cells.pivot(on="label", index=["distribution", "rows"], values="log_speedup")
        .sort("distribution", "rows")
        .select("distribution", pl.col("rows").replace_strict(row_labels, return_dtype=pl.String), *labels)
    )
    table = (
        GT(wide, rowname_col="rows", groupname_col="distribution", id=f"speedup-{regime}")
        .tab_header(title=md(f"**{regime}** regime"), subtitle=f"speedup vs {challenger} at each row count")
        .cols_align("center", columns=labels)
        .tab_options(table_font_size="13px", row_group_as_column=True, data_row_padding="2px")
        .opt_horizontal_padding(scale=0.4)
        .tab_source_note(
            f"{_DASH} marks a cell that was not measured (a moment the distribution does not define) or that was "
            "left out after a failed check."
        )
    )
    for index, family in enumerate(_METHOD_FAMILIES):
        if spanned := columns.filter(pl.col("family") == index)["label"].unique(maintain_order=True).to_list():
            table = table.tab_spanner(family, columns=spanned)
    return _speedup_cells(table, labels, reach)


def inline_html(_name: str, table: GT, _alt: str) -> str:
    """An `Embed` for the docs page: the table's own HTML, which keeps its text searchable and sharp."""
    # A blank line would end the raw HTML block that Python-Markdown passes through untouched.
    return "\n".join(line for line in table.as_raw_html().splitlines() if line.strip())


def webp_images(output_dir: Path) -> Embed:
    """An `Embed` for the README: GitHub and PyPI strip inline styles, so each table goes in as an image.

    `output_dir` is relative to the repository root, since the image URL is built from it. Saving needs a local
    Chrome or Chromium, which great-tables drives through `nokap`.
    """
    base = f"{_RAW_URL}/{output_dir.as_posix()}"

    def embed(name: str, table: GT, alt: str) -> str:
        table.gtsave(output_dir / f"{name}.webp")
        return f'<img src="{base}/{name}.webp" alt="{alt}">'

    return embed


def performance_markdown(  # noqa: PLR0913
    curated: pl.DataFrame,
    environment: Environment,
    *,
    run_count: int,
    cpu_checked: bool,
    rows: Sequence[int],
    challenger: Challenger,
    embed: Embed,
    regime_tables: bool,
) -> str:
    """How the numbers were measured, the summary table and how to read it, then every cell.

    With `regime_tables`, every cell is one `regime_table` per regime, each in a `<details>`; without, a link to
    the docs page that has them. The summary counts `ok` cells only, so a cell with any other `Status` never
    reaches it; the regime tables show the others as a dash. `cpu_checked` says whether every measurement carried
    a `cpu_ratio`, which decides whether the prose may claim that check. Every check runs before `embed` is first
    called.

    Raises:
        ValueError: when a value of `rows` has no `ok` cell against `challenger`.
    """
    measured = curated.filter(pl.col("rows").is_in(rows), pl.col("challenger") == challenger)
    quotable = measured.filter(pl.col("status") == "ok")
    if missing := sorted(set(rows) - set(quotable["rows"])):
        msg = f"no ok cell against challenger={challenger} at rows={missing}"
        raise ValueError(msg)
    scored = _scored_cells(measured, challenger)
    reach = _colour_reach(scored.select("log_speedup"))
    regimes: list[Regime] = [regime for regime in _REGIME_ORDER if (scored["regime"] == regime).any()]

    env = environment
    runs = "from one benchmark run" if run_count == 1 else f"as the median of {run_count} benchmark runs"
    contention = f"that ran while the machine's load rose by more than {_LOAD_RISE_LIMIT:g}"
    if cpu_checked:
        contention += " or while another process took CPU time from them"
    excluded = ["whose outputs failed the correctness check", contention]
    if run_count > 1:
        excluded += [
            f"whose speedups disagreed between runs by more than {_STABILITY_TOLERANCE:.0%}",
            "that some runs did not measure",
        ]
    machine = (
        f"Measured with [`tools/benchmarks`]({_HARNESS_URL}) {runs} on {env['cpu']} "
        f"({env['cores']} cores, {env['ram_bytes'] / 2**30:.0f} GiB RAM, polars on {env['threads']} threads), "
        f"with {env['python']}, polars-stats {env['polars_stats']} ({env['build']} build), polars {env['polars']}, "
        f"NumPy {env['numpy']} and SciPy {env['scipy']}."
    )
    reading = [
        (
            f"Each cell is a speedup: the median time of `{challenger}` ({_CHALLENGER_PROSE[challenger]}) over the "
            "median time of `polars_stats` for the same method on the same inputs, so above 1x polars-stats is "
            "faster. A summary cell is the median, then the geometric mean, over every distribution and method in "
            "its row."
        ),
        (
            "The bold row groups are the three ways to give a distribution its parameters. Each is a separate code "
            "path on both sides, so compare within a group, never across:"
        ),
    ]
    regime_bullets = [f"**{regime}**: {_REGIME_PROSE[regime]}" for regime in regimes]
    caveats = [
        (
            "In `scalar` and `broadcast` a moment is a single number, so its time is almost all the fixed cost of "
            "building and collecting a query, which scipy does not pay."
        ),
    ]
    if challenger == "scipy":
        caveats.append(
            "`scipy` is scipy at its cheapest. Called from a Polars pipeline, and above all from a `LazyFrame`, "
            "scipy also pays to get the data out and the result back in: `to_numpy()` and a new column, or a "
            "`map_batches` call. That cost is fixed per call plus one copy of the data, so the speedup a pipeline "
            f"sees is larger, most of all at small row counts ([measured here]({_HARNESS_URL}#{_OVERHEAD_ANCHOR}))."
        )
    caveats.append(
        f"Cells {', '.join(excluded[:-1])} or {excluded[-1]} are left out. The numbers belong to this machine: "
        "measure on yours before relying on them. To do so, clone the repository, build it with "
        "`make install-release` and run:"
    )
    command = (
        "uv run --group tools -m tools.benchmarks.run "
        f"--rows {' '.join(f'{count:_}' for count in rows)} --challengers {challenger}"
    )
    summary_alt = f"Median and geometric-mean speedup of polars-stats over {challenger} per method family"
    if regime_tables:
        every_cell = [
            "\n".join(
                (
                    "<details>",
                    f"<summary>Every cell in the <strong>{regime}</strong> regime</summary>",
                    "",
                    embed(
                        f"speedup-{regime}",
                        regime_table(scored, regime=regime, challenger=challenger, reach=reach),
                        f"Speedup of polars-stats over {challenger} per distribution, method and row count, "
                        f"{regime} regime",
                    ),
                    "",
                    "</details>",
                )
            )
            for regime in regimes
        ]
    else:
        every_cell = [
            _fill(
                f"The [Performance]({_PERFORMANCE_URL}) page has every cell: one table per regime, with each "
                "distribution at every row count."
            )
        ]
    lines = [
        _fill(machine),
        "",
        embed("speedup-summary", summary_table(quotable, challenger=challenger), summary_alt),
        "",
        *(line for paragraph in reading for line in (_fill(paragraph), "")),
        *(_fill(bullet, bullet="* ") for bullet in regime_bullets),
        "",
        *(line for paragraph in caveats for line in (_fill(paragraph), "")),
        "```bash",
        command,
        "```",
        "",
        "\n\n".join(every_cell),
    ]
    return "\n".join(lines)


def replace_summary(markdown: str, summary: str) -> str:
    """`markdown` with the text between `SUMMARY_START` and `SUMMARY_END` replaced by `summary`.

    Raises:
        ValueError: unless both markers appear exactly once, start first.
    """
    if markdown.count(SUMMARY_START) != 1 or markdown.count(SUMMARY_END) != 1:
        msg = f"expected one {SUMMARY_START} and one {SUMMARY_END}"
        raise ValueError(msg)
    head, _, rest = markdown.partition(SUMMARY_START)
    _, _, tail = rest.partition(SUMMARY_END)
    if SUMMARY_END in head:
        msg = f"{SUMMARY_END} comes before {SUMMARY_START}"
        raise ValueError(msg)
    return f"{head}{SUMMARY_START}\n{summary}\n{SUMMARY_END}{tail}"


app = App(name="publish", help="Curate benchmark runs into the published results and the README and docs tables.")


@app.default
def main(
    runs: list[Path],
    *,
    output_dir: Path = Path("docs/assets/benchmarks"),
    rows: Annotated[tuple[int, ...], Parameter(consume_multiple=True)] = (10_000, 100_000, 1_000_000),
    challenger: Challenger = "scipy",
    readme: Path = Path("README.md"),
    docs: Path = Path("docs/performance.md"),
) -> None:
    """Write `results.csv` and `environment.json`, and the tables into the README and the docs page.

    Both pages are always rewritten together, so they never quote different runs. Only the images are written
    before every table is built, so a failed call leaves the CSV and both pages as they were.

    Arguments:
        runs: Run directories, one per run day. Their reports must share machine, build and versions.
            Publish one thread count at a time, each to its own output directory.
        output_dir: Where `results.csv`, `environment.json` and the README's summary image are written. Relative
            to the repository root, since the image's URL is built from it.
        rows: The row counts the tables report, a summary column pair and a row per distribution each.
        challenger: The challenger the tables report against.
        readme: The markdown file whose `benchmark-summary` block gets the summary as an image.
        docs: The markdown file whose `benchmark-summary` block gets every table as HTML.
    """
    cells, environment = load_cells(runs)
    curated = curate(cells)
    block = functools.partial(
        performance_markdown,
        curated,
        environment,
        run_count=len(runs),
        cpu_checked=cells["cpu_ratio"].null_count() == 0,
        rows=rows,
        challenger=challenger,
    )
    docs_page = replace_summary(docs.read_text(encoding="utf-8"), f"\n{block(embed=inline_html, regime_tables=True)}\n")
    output_dir.mkdir(parents=True, exist_ok=True)
    readme_block = f"\n{SUMMARY_HEADING}\n\n{block(embed=webp_images(output_dir), regime_tables=False)}\n"
    readme_page = replace_summary(readme.read_text(encoding="utf-8"), readme_block)
    git_shas = dict(
        cells.group_by("run").agg(pl.col("git_sha").drop_nulls().unique().sort()).select("run", "git_sha").iter_rows()
    )
    provenance: Provenance = {
        "runs": [{"name": run_dir.name, "git_shas": git_shas[run]} for run, run_dir in enumerate(runs)],
        "environment": environment,
    }

    results_table(curated).write_csv(output_dir / "results.csv", float_precision=4)
    (output_dir / "environment.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    counts = curated["status"].value_counts(sort=True)
    print(f"wrote {output_dir}: {curated.height} cells, " + ", ".join(f"{s} {n}" for s, n in counts.iter_rows()))  # noqa: T201
    docs.write_text(docs_page, encoding="utf-8")
    readme.write_text(readme_page, encoding="utf-8")
    print(f"rewrote the tables in {docs} and {readme}, with the README's summary image in {output_dir}")  # noqa: T201


if __name__ == "__main__":
    app()
