"""Turn benchmark runs into the curated results the docs page and the README summary are built from.

```terminal
uv run --group tools -m tools.benchmarks.publish tools/benchmarks/results/<run-a> tools/benchmarks/results/<run-b>
uv run --group tools -m tools.benchmarks.publish <run> --readme README.md  # also rewrite the README summary
```

Each run is a directory of `json` reports (schema 5 or later), searched recursively. Runs from different
machines, builds or library versions are refused rather than averaged.
"""

from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import TYPE_CHECKING, Literal, TypedDict, get_args

import polars as pl
from cyclopts import App

from tools.benchmarks._harness import REFERENCE_CONTENDER, Challenger, Regime

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from tools.benchmarks._harness import Environment, ReportPayload

Status = Literal["ok", "mismatch", "load", "unstable"]
"""Why a cell is or is not quotable, worst first: a failed correctness gate, then a busy machine, then
run-to-run disagreement."""

_MIN_SCHEMA = 5
"""The first schema whose `environment` carries the machine provenance the comparison needs."""

_LOAD_RISE_LIMIT = 1.0
"""Protocol: a cell whose 1-minute load rose by more than this while it ran is re-run, not quoted."""

_STABILITY_TOLERANCE = 0.10
"""Protocol: a cell measured in several runs is quoted only if its speedups agree within 10%."""

_MARKDOWN_WIDTH = 120
"""The repository's markdown line limit (rumdl MD013), which the summary's caption must respect."""

_WHOLE_SPEEDUP = 10.0
_MILLION = 1_000_000
"""From here up a speedup prints as a whole number, below it with two significant figures."""

MachineField = Literal[
    "cpu", "cores", "ram_bytes", "threads", "polars_stats", "polars", "scipy", "numpy", "extension_md5"
]
"""The `Environment` fields every run must share for their numbers to be comparable."""

_MACHINE_FIELDS: tuple[MachineField, ...] = get_args(MachineField)

_CELL_KEYS = ("distribution", "regime", "method", "n_samples", "rows", "baseline")

_SUMMARY_ROWS = (
    ("pdf", "pmf", "log_pdf", "log_pmf", "cdf", "log_cdf", "sf", "log_sf"),
    ("ppf", "isf"),
    ("sample", "samples"),
    ("mean", "variance", "std", "entropy"),
)
"""The README summary's rows: report labels grouped by method family, in display order."""

_SHARED_LABELS = {"pdf": "pdf/pmf", "pmf": "pdf/pmf", "log_pdf": "log_pdf/log_pmf", "log_pmf": "log_pdf/log_pmf"}
"""Labels the two density families share one summary entry under."""

_REGIME_PROSE: Mapping[Regime, str] = {
    "column": "every parameter a column, one value per row",
    "scalar": "every parameter a Python number",
    "broadcast": "every parameter a length-1 expression",
}

_BASELINE_PROSE: Mapping[Challenger, str] = {
    "scipy_roundtrip": "scipy's frozen API on `to_numpy()` copies of the same columns, the result put back as a column",
    "scipy_map_batches": "scipy's frozen API inside `pl.map_batches` over the same columns",
    "scipy": "scipy's frozen API on NumPy arrays already in memory",
}

_HARNESS_URL = "https://github.com/FBruzzesi/polars-stats/tree/main/tools/benchmarks"
"""Absolute, because the README is also the PyPI description, where a relative link breaks."""

SUMMARY_HEADING = "## Performance"
"""The README block's heading, written inside the markers so an empty block renders nothing."""

SUMMARY_START = "<!-- benchmark-summary:start -->"
SUMMARY_END = "<!-- benchmark-summary:end -->"


class Provenance(TypedDict):
    """The `environment.json` written next to the results: what produced them."""

    runs: list[str]
    environment: Environment


def _reports(run_dir: Path) -> Iterator[ReportPayload]:
    paths = sorted(run_dir.rglob("*.json"))
    if not paths:
        msg = f"{run_dir}: no json report found"
        raise ValueError(msg)
    for path in paths:
        report: ReportPayload = json.loads(path.read_text(encoding="utf-8"))
        if report["schema"] < _MIN_SCHEMA:
            msg = f"{path}: schema {report['schema']} predates machine provenance (need {_MIN_SCHEMA} or later)"
            raise ValueError(msg)
        yield report


def load_cells(run_dirs: Sequence[Path]) -> tuple[pl.DataFrame, Environment]:
    """One row per run, cell and challenger, plus the environment every report shares.

    Raises:
        ValueError: when a run holds no report, a report predates schema 5, or two reports differ on a
            `_MACHINE_FIELDS` entry.
    """
    records: list[dict[str, object]] = []
    first: Environment | None = None
    for run, run_dir in enumerate(run_dirs):
        for report in _reports(run_dir):
            environment = report["environment"]
            if first is None:
                first = environment
            elif differing := [key for key in _MACHINE_FIELDS if environment[key] != first[key]]:
                msg = f"{run_dir}/{report['distribution']}: differs from the first report in {', '.join(differing)}"
                raise ValueError(msg)
            for result in report["results"]:
                measurements = result["measurements"]
                reference_ms = measurements[REFERENCE_CONTENDER]["p50_ms"]
                records.extend(
                    {
                        "run": run,
                        "distribution": report["distribution"],
                        "regime": result["regime"],
                        "method": result["method"],
                        "n_samples": result["n_samples"],
                        "rows": result["rows"],
                        "baseline": name,
                        "polars_stats_ms": reference_ms,
                        "baseline_ms": measurement["p50_ms"],
                        "matches": result["matches"],
                        "load_rise": result["load_1m_after"] - result["load_1m_before"],
                    }
                    for name, measurement in measurements.items()
                    if name != REFERENCE_CONTENDER
                )
    if first is None:
        msg = "no run directory given"
        raise ValueError(msg)
    return pl.DataFrame(records, infer_schema_length=None), first


def publish(cells: pl.DataFrame) -> pl.DataFrame:
    """One row per cell and challenger: the median p50 of each side across runs, the speedup, and a `Status`.

    `speedup` is the challenger's time over `polars_stats`'s, so above 1 means `polars_stats` is faster.
    """
    speedup = pl.col("baseline_ms") / pl.col("polars_stats_ms")
    status = (
        pl.when(~pl.col("matches"))
        .then(pl.lit("mismatch"))
        .when(pl.col("max_load_rise") > _LOAD_RISE_LIMIT)
        .then(pl.lit("load"))
        .when(pl.col("speedup_spread") > _STABILITY_TOLERANCE)
        .then(pl.lit("unstable"))
        .otherwise(pl.lit("ok"))
    )
    return (
        cells.group_by(_CELL_KEYS, maintain_order=True)
        .agg(
            polars_stats_ms=pl.col("polars_stats_ms").median(),
            baseline_ms=pl.col("baseline_ms").median(),
            runs=pl.len(),
            matches=pl.col("matches").all(),
            max_load_rise=pl.col("load_rise").max(),
            speedup_spread=speedup.max() / speedup.min() - 1.0,
        )
        .with_columns(speedup=speedup, status=status.cast(pl.Enum(get_args(Status))))
        .select(*_CELL_KEYS, "polars_stats_ms", "baseline_ms", "speedup", "runs", "status")
    )


def _check_publish_flags_each_status() -> None:
    """Prove `publish` gives each `Status` its precedence: gate, then load, then stability."""
    base = {"distribution": "d", "method": "cdf", "n_samples": None, "rows": 10, "baseline": "scipy"}
    cases = {
        "ok": [(1.0, 2.0, True, 0.0), (1.0, 2.1, True, 0.0)],
        "mismatch": [(1.0, 2.0, False, 5.0)],
        "load": [(1.0, 2.0, True, 1.5)],
        "unstable": [(1.0, 2.0, True, 0.0), (1.0, 3.0, True, 0.0)],
    }
    rows = [
        {**base, "regime": expected, "run": run, "polars_stats_ms": ours, "baseline_ms": theirs}
        | {"matches": matches, "load_rise": rise}
        for expected, runs in cases.items()
        for run, (ours, theirs, matches, rise) in enumerate(runs)
    ]
    got = dict(publish(pl.DataFrame(rows)).select("regime", "status").iter_rows())
    if got != {expected: expected for expected in cases}:
        msg = f"publish assigns the wrong status: {got}"
        raise RuntimeError(msg)


_check_publish_flags_each_status()


def _fill(prose: str) -> str:
    return textwrap.fill(prose, width=_MARKDOWN_WIDTH, break_long_words=False, break_on_hyphens=False)


def _format_speedup(speedup: float) -> str:
    return f"{speedup:.0f}x" if speedup >= _WHOLE_SPEEDUP else f"{speedup:.2g}x"


def summary_markdown(
    published: pl.DataFrame,
    environment: Environment,
    *,
    run_days: int,
    regime: Regime,
    rows: int,
    baseline: Challenger,
) -> str:
    """The README summary: how it was measured, then each method family's median and geometric-mean speedup.

    Only `ok` cells count, so a gate failure, a busy machine or an unstable cell never reaches the README. Each
    row lists the methods it actually holds, so a pass that was never run cannot be implied.

    Raises:
        ValueError: when no `ok` cell matches `regime`, `rows` and `baseline`.
    """
    display_order = [method for methods in _SUMMARY_ROWS for method in methods]
    family = {method: index for index, methods in enumerate(_SUMMARY_ROWS) for method in methods}
    table = (
        published.filter(
            pl.col("regime") == regime,
            pl.col("rows") == rows,
            pl.col("baseline") == baseline,
            pl.col("status") == "ok",
        )
        .sort(pl.col("method").replace_strict(display_order, range(len(display_order))))
        .group_by(pl.col("method").replace_strict(family, return_dtype=pl.Int64).alias("family"), maintain_order=True)
        .agg(
            methods=pl.col("method").replace(_SHARED_LABELS).unique(maintain_order=True).str.join(", "),
            median=pl.col("speedup").median(),
            geometric_mean=pl.col("speedup").log().mean().exp(),
        )
    )
    if table.is_empty():
        msg = f"no ok cell for regime={regime}, rows={rows}, baseline={baseline}"
        raise ValueError(msg)
    env = environment
    runs = "from one benchmark run" if run_days == 1 else f"as the median of {run_days} benchmark runs"
    excluded = ["whose outputs failed the correctness check", "that ran while the machine's load rose by more than 1"]
    if run_days > 1:
        excluded.append("whose speedups disagreed between runs by more than 10%")
    rows_label = f"{rows / _MILLION:g}M" if rows >= _MILLION else f"{rows:,}"
    command = (
        f"uv run --group tools -m tools.benchmarks.run --regimes {regime} --rows {rows:_} --challengers {baseline}"
    )
    machine = (
        f"Measured with [`tools/benchmarks`]({_HARNESS_URL}) {runs} on {env['cpu']} "
        f"({env['cores']} cores, {env['ram_bytes'] / 2**30:.0f} GiB RAM, polars on {env['threads']} threads), "
        f"with {env['python']}, polars-stats {env['polars_stats']} ({env['build']} build), polars {env['polars']}, "
        f"NumPy {env['numpy']} and SciPy {env['scipy']}."
    )
    method = (
        f"Every cell is the `{regime}` regime ({_REGIME_PROSE[regime]}) at {rows_label} rows.",
        (
            f"The speedup is the median time of `{baseline}` ({_BASELINE_PROSE[baseline]}) over the median time "
            "of `polars_stats`, so above 1x polars-stats is faster."
        ),
        f"Cells {', '.join(excluded[:-1])} or {excluded[-1]} are left out.",
        "The numbers belong to this machine: measure on yours before relying on them.",
        "To do so, clone the repository, build it with `make install-release` and run:",
    )
    lines = [
        _fill(machine),
        "",
        *(_fill(sentence) for sentence in method),
        "",
        "```bash",
        command,
        "```",
        "",
        "| methods | median speedup | geometric-mean speedup |",
        "| --- | ---: | ---: |",
        *(
            f"| {row['methods']} | {_format_speedup(row['median'])} | {_format_speedup(row['geometric_mean'])} |"
            for row in table.iter_rows(named=True)
        ),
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


app = App(name="publish", help="Curate benchmark runs into the published results and the README summary.")


@app.default
def main(
    runs: list[Path],
    *,
    output_dir: Path = Path("docs/assets/benchmarks"),
    regime: Regime = "column",
    rows: int = 1_000_000,
    baseline: Challenger = "scipy_roundtrip",
    readme: Path | None = None,
) -> None:
    """Write `results.csv` and `environment.json` to the output directory and print the README summary.

    Arguments:
        runs: Run directories, one per run day. Their reports must share machine, build and versions.
        output_dir: Where `results.csv` and `environment.json` are written.
        regime: The regime the README summary reports.
        rows: The row count the README summary reports.
        baseline: The challenger the README summary reports against.
        readme: A markdown file whose summary block (between the `benchmark-summary` markers) is rewritten.
    """
    cells, environment = load_cells(runs)
    published = publish(cells)
    output_dir.mkdir(parents=True, exist_ok=True)
    published.write_csv(output_dir / "results.csv", float_precision=4)
    provenance: Provenance = {"runs": [run.name for run in runs], "environment": environment}
    (output_dir / "environment.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    counts = published["status"].value_counts(sort=True)
    print(f"wrote {output_dir}: {published.height} cells, " + ", ".join(f"{s} {n}" for s, n in counts.iter_rows()))  # noqa: T201

    summary = summary_markdown(published, environment, run_days=len(runs), regime=regime, rows=rows, baseline=baseline)
    print(summary)  # noqa: T201
    if readme is not None:
        block = f"\n{SUMMARY_HEADING}\n\n{summary}\n"
        readme.write_text(replace_summary(readme.read_text(encoding="utf-8"), block), encoding="utf-8")
        print(f"rewrote the summary in {readme}")  # noqa: T201


if __name__ == "__main__":
    app()
