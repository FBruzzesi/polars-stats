"""Turn benchmark runs into the curated results the docs page and the README summary are built from.

```terminal
uv run --group tools -m tools.benchmarks.publish tools/benchmarks/results/<run-a> tools/benchmarks/results/<run-b>
uv run --group tools -m tools.benchmarks.publish <run> --readme README.md  # also rewrite the README summary
```

Each run is a directory of `json` reports (schema 5 or later), searched recursively. Runs from different
machines, builds or library versions are refused rather than averaged.
"""

from __future__ import annotations

import itertools
import json
import textwrap
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Literal, NamedTuple, TypedDict, TypeGuard, get_args

import polars as pl
from cyclopts import App, Parameter

from tools.benchmarks._harness import REFERENCE_CONTENDER, Challenger, Environment, Regime, is_challenger
from tools.benchmarks._protocol import (
    LOAD_RISE_LIMIT,
    MIN_CPU_RATIO,
    STABILITY_TOLERANCE,
    family_speedups,
    format_speedup,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from tools.benchmarks._harness import ReportPayload

Status = Literal["ok", "mismatch", "load", "unstable", "partial"]
"""Why a cell is or is not quotable, worst first: a failed correctness gate, a contended machine,
run-to-run disagreement, then a cell that some runs did not measure."""

_MIN_SCHEMA = 5
"""The first schema whose `environment` carries the machine provenance the comparison needs."""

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
    "column": "every parameter a column, one value per row",
    "scalar": "every parameter a Python number",
    "broadcast": "every parameter a length-1 expression",
}

_CHALLENGER_PROSE: Mapping[Challenger, str] = {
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
    contended = (pl.col("load_rise") > LOAD_RISE_LIMIT) | (
        pl.col("cpu_ratio").cast(pl.Float64) < MIN_CPU_RATIO
    ).fill_null(value=False)
    status = (
        pl.when(~pl.col("matches"))
        .then(pl.lit("mismatch"))
        .when(pl.col("contended"))
        .then(pl.lit("load"))
        .when(pl.col("speedup_spread") > STABILITY_TOLERANCE)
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


def _fill(prose: str) -> str:
    return textwrap.fill(prose, width=_MARKDOWN_WIDTH, break_long_words=False, break_on_hyphens=False)


def _rows_label(rows: int) -> str:
    return f"{rows / _MILLION:g}M" if rows >= _MILLION else f"{rows / _THOUSAND:g}k"


def summary_markdown(  # noqa: PLR0913
    curated: pl.DataFrame,
    environment: Environment,
    *,
    run_count: int,
    cpu_checked: bool,
    regime: Regime,
    rows: Sequence[int],
    challenger: Challenger,
) -> str:
    """The README summary: how it was measured, then each method family's speedup at each of `rows`.

    A table cell comes from `family_speedups` over `ok` cells only, so a cell with any other `Status` never
    reaches the README. `cpu_checked` says whether every measurement carried a `cpu_ratio`, which decides
    whether the prose may claim that check.

    Raises:
        ValueError: when a value of `rows` has no `ok` cell for `regime` and `challenger`.
    """
    quotable = curated.filter(
        pl.col("regime") == regime,
        pl.col("rows").is_in(rows),
        pl.col("challenger") == challenger,
        pl.col("status") == "ok",
    )
    if missing := sorted(set(rows) - set(quotable["rows"])):
        msg = f"no ok cell for regime={regime}, challenger={challenger} at rows={missing}"
        raise ValueError(msg)
    summary = family_speedups(quotable)
    methods = summary.select("family", "methods").unique(maintain_order=True)
    speedups = {
        (row["family"], row["rows"]): f"{format_speedup(row['median'])} ({format_speedup(row['geometric_mean'])})"
        for row in summary.iter_rows(named=True)
    }

    env = environment
    runs = "from one benchmark run" if run_count == 1 else f"as the median of {run_count} benchmark runs"
    contention = f"that ran while the machine's load rose by more than {LOAD_RISE_LIMIT:g}"
    if cpu_checked:
        contention += " or while another process took CPU time from them"
    excluded = ["whose outputs failed the correctness check", contention]
    if run_count > 1:
        excluded += [
            f"whose speedups disagreed between runs by more than {STABILITY_TOLERANCE:.0%}",
            "that some runs did not measure",
        ]
    labels = [_rows_label(count) for count in rows]
    machine = (
        f"Measured with [`tools/benchmarks`]({_HARNESS_URL}) {runs} on {env['cpu']} "
        f"({env['cores']} cores, {env['ram_bytes'] / 2**30:.0f} GiB RAM, polars on {env['threads']} threads), "
        f"with {env['python']}, polars-stats {env['polars_stats']} ({env['build']} build), polars {env['polars']}, "
        f"NumPy {env['numpy']} and SciPy {env['scipy']}."
    )
    method = [
        f"Every cell is the `{regime}` regime ({_REGIME_PROSE[regime]}) at {_join(labels)} rows.",
        (
            f"The speedup is the median time of `{challenger}` ({_CHALLENGER_PROSE[challenger]}) over the median "
            "time of `polars_stats`, so above 1x polars-stats is faster."
        ),
    ]
    if challenger == "scipy":
        method.append(
            "That is scipy at its cheapest. Called from a Polars pipeline, and above all from a `LazyFrame`, scipy "
            "also pays to get the data out and the result back in: `to_numpy()` and a new column, or a "
            "`map_batches` call. That cost is fixed per call plus one copy of the data, so the speedup a pipeline "
            f"sees is larger, most of all at small row counts ([measured here]({_HARNESS_URL}#{_OVERHEAD_ANCHOR}))."
        )
    method += [
        f"Cells {', '.join(excluded[:-1])} or {excluded[-1]} are left out.",
        (
            "Each table cell is the median speedup over every distribution and method in the row, with the geometric "
            "mean in parentheses."
        ),
        "The numbers belong to this machine: measure on yours before relying on them.",
        "To do so, clone the repository, build it with `make install-release` and run:",
    ]
    command = (
        f"uv run --group tools -m tools.benchmarks.run --regimes {regime} "
        f"--rows {' '.join(f'{count:_}' for count in rows)} --challengers {challenger}"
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
        f"| methods | {' | '.join(f'{label} rows' for label in labels)} |",
        f"| --- |{' ---: |' * len(rows)}",
        *(
            f"| {methods_held} | {' | '.join(speedups.get((index, count), '-') for count in rows)} |"
            for index, methods_held in methods.iter_rows()
        ),
    ]
    return "\n".join(lines)


def _join(words: Sequence[str]) -> str:
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} and {words[-1]}"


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
    rows: Annotated[tuple[int, ...], Parameter(consume_multiple=True)] = (10_000, 100_000, 1_000_000),
    challenger: Challenger = "scipy",
    readme: Path | None = None,
) -> None:
    """Write `results.csv` and `environment.json` to the output directory and print the README summary.

    Nothing is written unless the summary can be built, so a failed call leaves every output as it was.

    Arguments:
        runs: Run directories, one per run day. Their reports must share machine, build and versions.
            Publish one thread count at a time, each to its own output directory.
        output_dir: Where `results.csv` and `environment.json` are written.
        regime: The regime the README summary reports.
        rows: The row counts the README summary reports, one table column each.
        challenger: The challenger the README summary reports against.
        readme: A markdown file whose summary block (between the `benchmark-summary` markers) is rewritten.
    """
    cells, environment = load_cells(runs)
    curated = curate(cells)
    summary = summary_markdown(
        curated,
        environment,
        run_count=len(runs),
        cpu_checked=cells["cpu_ratio"].null_count() == 0,
        regime=regime,
        rows=rows,
        challenger=challenger,
    )
    git_shas = dict(
        cells.group_by("run").agg(pl.col("git_sha").drop_nulls().unique().sort()).select("run", "git_sha").iter_rows()
    )
    provenance: Provenance = {
        "runs": [{"name": run_dir.name, "git_shas": git_shas[run]} for run, run_dir in enumerate(runs)],
        "environment": environment,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    results_table(curated).write_csv(output_dir / "results.csv", float_precision=4)
    (output_dir / "environment.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    counts = curated["status"].value_counts(sort=True)
    print(f"wrote {output_dir}: {curated.height} cells, " + ", ".join(f"{s} {n}" for s, n in counts.iter_rows()))  # noqa: T201
    print(summary)  # noqa: T201
    if readme is not None:
        block = f"\n{SUMMARY_HEADING}\n\n{summary}\n"
        readme.write_text(replace_summary(readme.read_text(encoding="utf-8"), block), encoding="utf-8")
        print(f"rewrote the summary in {readme}")  # noqa: T201


if __name__ == "__main__":
    app()
