"""Measurement engine, CLI option surface (`Sweep`, `Budget`) and report writers for the benchmarks.

Imported, not run: use ``uv run --group tools -m tools.benchmarks.run``.
"""

# ruff: noqa: T201
# pyright: reportUnknownParameterType=false
# `ScipyFrozen` aliases scipy-stubs' generic frozen types, whose own arguments are partly Unknown.
# `[tool.pyright] include` keeps tools/ out of `make typing`, but an editor still checks it.
from __future__ import annotations

import functools
import gc
import hashlib
import json
import multiprocessing as mp
import os
import pickle
import platform
import resource
import subprocess
import sys
import time
import zlib
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Literal, NamedTuple, TypedDict, TypeVar, cast, get_args

import numpy as np
import polars as pl
import scipy
from cyclopts import Parameter
from rich.console import Console
from rich.table import Table

from polars_stats import __version__ as polars_stats_version
from polars_stats import _internal, is_continuous

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence
    from typing import TypeAlias

    import numpy.typing as npt
    from scipy.stats._distn_infrastructure import rv_continuous_frozen, rv_discrete_frozen
    from typing_extensions import NotRequired, TypeIs

    from polars_stats import ContinuousDistribution, DiscreteDistribution

    ScipyFrozen: TypeAlias = rv_continuous_frozen | rv_discrete_frozen
    Distribution: TypeAlias = ContinuousDistribution | DiscreteDistribution
    Array: TypeAlias = "npt.NDArray[np.float64] | npt.NDArray[np.int64]"

    Outcome: TypeAlias = "pl.DataFrame | Array | np.float64 | float"
    """What one contender's call returns: a collected frame, an array, or a single moment."""

    Call: TypeAlias = Callable[[], "Outcome"]
    FrozenMethod: TypeAlias = Callable[["Array | None"], "Outcome"]
    """A frozen scipy method for one case, taking the evaluation points (`None` unless value-keyed)."""
    DistFactory: TypeAlias = Callable[["Params"], tuple[Distribution, ScipyFrozen]]
    Contender: TypeAlias = Callable[["Comparison", "Case"], "Call"]
    """Builds the zero-argument call one contender runs for one case.

    Inputs are built when the builder runs, outside the returned closure, so they count toward
    neither time nor peak memory. `CONTENDERS` keys builders by name because only the name can be
    pickled into the memory subprocess.
    """
    MemoryReply: TypeAlias = "float | str"
    """What the memory subprocess posts back: its peak in MiB, or the `repr` of what killed it."""


Method = Literal[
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
]

MethodKind = Literal["sampler", "value", "moment"]
"""Which family a method belongs to: how a contender builds its call, and how `matches` is gated.

`sampler` is gated on shape alone, since independent RNGs cannot agree on values. `value` evaluates a
shared input column on both sides, so values must agree. `moment` takes no input column, so its
output height follows the regime.
"""

ValueInput = Literal["support", "quantile"]
DensityToken = Literal["pdf", "pmf"]
MomentMethod = Literal["mean", "variance", "std", "entropy"]
"""The `Method` tokens whose `MethodSpec.kind` is `moment`, asserted below against `METHOD_SPECS`."""
OutputFormat = Literal["markdown", "json", "rich"]
Regime = Literal["scalar", "column", "broadcast"]
"""How a distribution's parameters are supplied: Python numbers, `pl.col`, or `pl.lit`.

Three different code paths on both sides, never cross-compared. `README.md` has the table.
"""

ALL_REGIMES: tuple[Regime, ...] = get_args(Regime)

ReferenceName = Literal["polars_stats"]
Challenger = Literal["scipy_roundtrip", "scipy_map_batches", "scipy"]
ContenderName = Literal[ReferenceName, Challenger]
"""Every `CONTENDERS` key in registration order, checked against `CONTENDERS` at import."""

ALL_CHALLENGERS: tuple[Challenger, ...] = get_args(Challenger)


def is_challenger(name: ContenderName) -> TypeIs[Challenger]:
    """Whether `name` is a challenger, i.e. any contender but the reference."""
    return name != REFERENCE_CONTENDER


_DENSITY = "{d}"
"""Stands in for the family-specific density token in a `MethodSpec` attribute name."""

_VALUE_COLUMN = "x"
"""Frame column holding the shared evaluation inputs. A parameter may not take this name."""

_PARAM_STREAM = 0x9E37
"""Second seed word for the parameter draws, keeping them off the evaluation-input stream."""

REFERENCE_CONTENDER: ReferenceName = "polars_stats"
"""The contender every ratio is taken against, and the one `matches` compares the others to."""

_POLARS_ENGINE: Literal["streaming"] = "streaming"
"""The engine every contender that collects a lazy query uses, so they all run the same chunked path."""

_DUMMY_COLUMN = "_"
"""The single column of a frame with nothing to carry: its height alone sets the row count."""

_COMMAND_TIMEOUT_S = 10.0

SCHEMA_VERSION = 7
"""`json` report schema. 7 added the per-measurement `cpu_ratio`; 6 added `sweep.challengers`, so a
cell may carry fewer contenders; 5 added machine provenance to `environment`, the per-cell contender
`order` and 1-minute load average before and after, and the `scipy_roundtrip` / `scipy_map_batches`
contenders; 4 replaced the single `ratio` with a `ratios` map keyed by challenger; 3 nested the
per-contender numbers under `measurements` and stamps `methods`; 2 added the regime axis, per-cell
iteration counts and nullable peak memory."""

# statrs and scipy implement the same special functions with different algorithms, so agreement is to
# high relative precision, not bit-equality. The scipy-parity suite owns the tight per-method bounds.
_MATCH_RTOL = 1e-5
_MATCH_ATOL = 1e-12

_MIB = 1024.0 * 1024.0

_CHILD_REPLY_TIMEOUT_S = 600.0
_CHILD_JOIN_TIMEOUT_S = 30.0

_Axis = TypeVar("_Axis", bound="int | str")


@dataclass(frozen=True)
class MethodSpec:
    """One row of the method metadata table: what to call on either side, and how to gate it.

    Both attribute names are `{d}`-templated for the density family, resolved against the
    distribution's own `pdf` / `pmf` token. `plugin_attr` doubles as the report label.
    """

    kind: MethodKind
    plugin_attr: str
    scipy_attr: str
    value_input: ValueInput | None = None
    multi_draw: bool = False


METHOD_SPECS: Mapping[Method, MethodSpec] = {
    "sample": MethodSpec(kind="sampler", plugin_attr="sample", scipy_attr="rvs"),
    "samples": MethodSpec(kind="sampler", plugin_attr="samples", scipy_attr="rvs", multi_draw=True),
    "density": MethodSpec(kind="value", plugin_attr=_DENSITY, scipy_attr=_DENSITY, value_input="support"),
    "log_density": MethodSpec(
        kind="value", plugin_attr=f"log_{_DENSITY}", scipy_attr=f"log{_DENSITY}", value_input="support"
    ),
    "cdf": MethodSpec(kind="value", plugin_attr="cdf", scipy_attr="cdf", value_input="support"),
    "log_cdf": MethodSpec(kind="value", plugin_attr="log_cdf", scipy_attr="logcdf", value_input="support"),
    "sf": MethodSpec(kind="value", plugin_attr="sf", scipy_attr="sf", value_input="support"),
    "log_sf": MethodSpec(kind="value", plugin_attr="log_sf", scipy_attr="logsf", value_input="support"),
    "ppf": MethodSpec(kind="value", plugin_attr="ppf", scipy_attr="ppf", value_input="quantile"),
    "isf": MethodSpec(kind="value", plugin_attr="isf", scipy_attr="isf", value_input="quantile"),
    "mean": MethodSpec(kind="moment", plugin_attr="mean", scipy_attr="mean"),
    "variance": MethodSpec(kind="moment", plugin_attr="variance", scipy_attr="var"),
    "std": MethodSpec(kind="moment", plugin_attr="std", scipy_attr="std"),
    "entropy": MethodSpec(kind="moment", plugin_attr="entropy", scipy_attr="entropy"),
}
"""What a method is and what to call on either side. Insertion order is report order."""

ALL_METHODS: tuple[Method, ...] = tuple(METHOD_SPECS)

if _missing := sorted(set(get_args(Method)) - set(METHOD_SPECS)):
    # A token with no row is silently absent from ALL_METHODS, so the default sweep quietly narrows.
    _msg = f"Method tokens with no METHOD_SPECS row: {_missing}"
    raise RuntimeError(_msg)

if _not_moments := sorted(m for m in get_args(MomentMethod) if METHOD_SPECS[m].kind != "moment"):
    # Otherwise `Comparison.undefined_moments` could drop a value-keyed cell from a sweep in silence.
    _msg = f"MomentMethod tokens whose MethodSpec.kind is not 'moment': {_not_moments}"
    raise RuntimeError(_msg)


@dataclass(frozen=True)
class ParamSpec:
    """How to realise one parameter: a fixed value, plus the inclusive domain `column` draws from.

    `[low, high]` must admit only valid parameterisations, joint constraints included: an ordered
    pair like `min < max` is two non-overlapping domains, so realisation never has to retry. Holding
    `scalar` fixed is what lets `broadcast` be compared against `scalar`: same numbers, other path.
    """

    scalar: float | int
    low: float
    high: float
    integer: bool = False

    def __post_init__(self) -> None:
        if self.low > self.high:
            msg = f"domain is empty: low={self.low} > high={self.high}"
            raise ValueError(msg)
        if not self.low <= self.scalar <= self.high:
            msg = f"scalar={self.scalar} lies outside its own domain [{self.low}, {self.high}]"
            raise ValueError(msg)

    def draw(self, rng: np.random.Generator, rows: int) -> Array:
        """One `column`-regime array of `rows` valid values."""
        if self.integer:
            return rng.integers(int(self.low), int(self.high) + 1, size=rows, dtype=np.int64)
        return rng.uniform(self.low, self.high, size=rows).astype(np.float64, copy=False)

    @property
    def fixed(self) -> Array:
        """The length-1 array the `scalar` and `broadcast` regimes share."""
        if self.integer:
            return np.array([self.scalar], dtype=np.int64)
        return np.array([self.scalar], dtype=np.float64)


def _only_value(values: Array) -> float | int:
    return int(values[0]) if np.issubdtype(values.dtype, np.integer) else float(values[0])


@dataclass(frozen=True)
class Params:
    """One regime's realised parameters, in the two forms a `DistFactory` needs.

    `plugin` and `scipy` are the same numbers viewed differently, so a factory spells each parameter
    once per side and stays regime-agnostic.
    """

    regime: Regime
    values: Mapping[str, Array]
    """Per parameter: length `rows` under `column`, length 1 otherwise."""

    def plugin(self, name: str) -> float | int | pl.Expr:
        """The parameter as `polars_stats` should receive it, which is what selects the code path.

        A Python number routes to the constant-parameter fast path; `pl.lit` gives a length-1 input
        the plugin broadcasts; `pl.col` gives the per-row path.
        """
        if self.regime == "column":
            return pl.col(name)
        value = _only_value(self.values[name])
        return pl.lit(value) if self.regime == "broadcast" else value

    def plugin_int(self, name: str) -> int | pl.Expr:
        """`plugin` narrowed for the constructors that require an `int`.

        The check is on the realised dtype, so a `ParamSpec` missing `integer=True` raises here in
        every regime rather than deep inside the plugin.
        """
        if not np.issubdtype(self.values[name].dtype, np.integer):
            msg = f"{name!r} realised as a float; declare it as ParamSpec(..., integer=True)"
            raise TypeError(msg)
        value = self.plugin(name)
        return value if isinstance(value, (int, pl.Expr)) else int(value)

    def scipy(self, name: str) -> float | int | Array:
        """The parameter as frozen scipy should receive it: a scalar, or the array to broadcast."""
        return _only_value(self.values[name]) if self.regime == "scalar" else self.values[name]

    @property
    def columns(self) -> dict[str, Array]:
        """The parameter columns the frame must carry, which is only the `column` regime's."""
        return dict(self.values) if self.regime == "column" else {}


@dataclass(frozen=True)
class Comparison:
    """A distribution to benchmark: one `ParamSpec` per parameter, and a factory building both sides.

    `build` turns realised `Params` into `(polars_stats instance, frozen scipy)`, applying scipy's
    reparameterisation (e.g. ``lognorm(s=sigma, scale=exp(mu))``). It must be a module-level function:
    a `Comparison` is pickled into the memory subprocess, so a lambda or closure would not survive.
    """

    name: str
    params: Mapping[str, ParamSpec]
    build: DistFactory
    density_token: DensityToken = field(init=False)
    """`pdf` or `pmf`, resolved once here rather than per cell: resolving it builds the pair."""
    undefined_moments: frozenset[MomentMethod] = frozenset()
    """Moments the distribution has no value for (`Cauchy.mean()` is null, scipy's is `nan`), so there is no
    cell to time and nothing for the gate to compare."""

    def __post_init__(self) -> None:
        if _VALUE_COLUMN in self.params:
            msg = f"{self.name}: a parameter may not be named {_VALUE_COLUMN!r}"
            raise ValueError(msg)
        try:
            pickle.dumps(self.build)
        except (AttributeError, TypeError, pickle.PicklingError) as exc:
            msg = f"{self.name}: build must be picklable to reach the memory subprocess ({exc})"
            raise TypeError(msg) from exc

        dist, _ = self.build(_realise_params(self, regime="scalar", rows=1, seed=0))
        token: DensityToken = "pdf" if is_continuous(dist) else "pmf"
        object.__setattr__(self, "density_token", token)

    def label(self, method: Method) -> str:
        """The report label for `method`: the `polars_stats` attribute actually called."""
        return METHOD_SPECS[method].plugin_attr.format(d=self.density_token)


@dataclass(frozen=True)
class Budget:
    """How hard to measure one cell: whichever limit binds first.

    A cell whose *single* call already costs more than `max_seconds` is measured exactly once, since
    `min_iterations` of those would overshoot the budget several times over.
    """

    max_iterations: Annotated[int, Parameter(help="Upper bound on timed runs per cell.")] = 50
    max_seconds: Annotated[float, Parameter(help="Wall-clock budget for one cell's timed loop.")] = 30.0
    min_iterations: Annotated[int, Parameter(help="Lower bound on timed runs per cell.")] = 3

    def __post_init__(self) -> None:
        if self.min_iterations < 1 or self.max_iterations < self.min_iterations:
            msg = (
                "need 1 <= min_iterations <= max_iterations; "
                f"got min_iterations={self.min_iterations}, max_iterations={self.max_iterations}"
            )
            raise ValueError(msg)
        if not np.isfinite(self.max_seconds) or self.max_seconds <= 0:
            msg = f"max_seconds must be finite and > 0, got {self.max_seconds}"
            raise ValueError(msg)

    @property
    def payload(self) -> BudgetPayload:
        """This budget as a `json` report object."""
        return {
            "max_iterations": self.max_iterations,
            "max_seconds": self.max_seconds,
            "min_iterations": self.min_iterations,
        }


@dataclass(frozen=True)
class Case:
    """One measurable cell: which distribution, which method, which regime, at which sizes.

    It must stay picklable: `_isolated_peak_mib` sends it to a spawned subprocess, which rebuilds
    the call from the case and a contender name because a built closure cannot be pickled.

    `n_samples` is the draws-per-row width for the one method that has one, and `None` for the rest.
    One `seed` covers the samplers, the evaluation inputs and the parameter draws.
    """

    distribution: str
    method: Method
    regime: Regime
    rows: int
    n_samples: int | None
    seed: int

    @property
    def spec(self) -> MethodSpec:
        return METHOD_SPECS[self.method]

    @property
    def draws_per_row(self) -> int:
        """The draws-per-row width, for the one method that has one."""
        if self.n_samples is None:
            msg = f"{self.method} has no draws axis, so no width"
            raise AssertionError(msg)
        return self.n_samples

    @property
    def id(self) -> str:
        """A stable label for this cell, used in report diffs and subprocess error messages."""
        draws = "" if self.n_samples is None else f",draws={self.n_samples}"
        return f"{self.distribution}.{self.method}[{self.regime},rows={self.rows}{draws},seed={self.seed}]"


def _distinct(axis: str, values: tuple[_Axis, ...]) -> tuple[_Axis, ...]:
    if len(set(values)) != len(values):
        msg = f"{axis} contains a repeated value, which would measure the same cell twice: {list(values)}"
        raise ValueError(msg)
    return values


_MULTI_VALUE = Parameter(consume_multiple=True, negative_iterable="")
"""`--rows 1 2 3`, not `--rows 1 --rows 2`, and no `--empty-rows` counterpart."""


@dataclass(frozen=True)
class Sweep:
    """A grid to benchmark in one report: regimes x methods x `rows`, crossed with `n_samples`.

    Every method except `samples` works one value per row and ignores `n_samples`, so it is
    benchmarked once per `rows` value; `samples` runs the full `rows` x `n_samples` product.

    This is also the CLI's option surface: `run.py` flattens it, so the defaults here are the
    defaults a bare `-m tools.benchmarks.run` uses.
    """

    rows: Annotated[tuple[int, ...], _MULTI_VALUE, Parameter(help="Row counts to sweep over.")] = (1_000_000,)
    n_samples: Annotated[tuple[int, ...], _MULTI_VALUE, Parameter(help="Draws-per-row widths for `samples`.")] = (10,)
    regimes: Annotated[tuple[Regime, ...], _MULTI_VALUE, Parameter(help="Parameter regimes to compare.")] = ALL_REGIMES
    methods: Annotated[tuple[Method, ...], _MULTI_VALUE, Parameter(help="Methods to compare.")] = ALL_METHODS
    challengers: Annotated[
        tuple[Challenger, ...],
        _MULTI_VALUE,
        Parameter(help="Contenders to time against polars_stats, which always runs."),
    ] = ALL_CHALLENGERS
    budget: Annotated[Budget, Parameter(name="*")] = field(default_factory=Budget)
    seed: Annotated[int, Parameter(help="Seed for the samplers, evaluation inputs and parameter draws.")] = 0

    def __post_init__(self) -> None:
        if not self.rows or not self.n_samples or not self.regimes or not self.methods or not self.challengers:
            msg = "rows, n_samples, regimes, methods and challengers must each contain at least one value"
            raise ValueError(msg)
        if any(value < 1 for value in (*self.rows, *self.n_samples)):
            msg = f"every rows / n_samples value must be >= 1; got rows={self.rows}, n_samples={self.n_samples}"
            raise ValueError(msg)
        for axis, values in (
            ("rows", self.rows),
            ("n_samples", self.n_samples),
            ("regimes", self.regimes),
            ("methods", self.methods),
            ("challengers", self.challengers),
        ):
            _distinct(axis, values)

    @property
    def contenders(self) -> tuple[ContenderName, ...]:
        """The reference, then the selected challengers in registration order, whatever order they were given in."""
        return (REFERENCE_CONTENDER, *(name for name in ALL_CHALLENGERS if name in self.challengers))

    def cases(self, distribution: str) -> Iterator[Case]:
        """Expand this sweep into one `Case` per cell, in report order.

        Regime is the outermost axis, so each regime's block is contiguous and internally ordered
        exactly as a single-regime run would be.
        """
        for regime in self.regimes:
            for method in self.methods:
                widths: tuple[int | None, ...] = self.n_samples if METHOD_SPECS[method].multi_draw else (None,)
                for rows in self.rows:
                    for width in widths:
                        yield Case(
                            distribution=distribution,
                            method=method,
                            regime=regime,
                            rows=rows,
                            n_samples=width,
                            seed=self.seed,
                        )


class BudgetPayload(TypedDict):
    """A `Budget` as it appears in a `json` report."""

    max_iterations: int
    max_seconds: float
    min_iterations: int


class MeasurementPayload(TypedDict):
    """One contender's numbers as they appear in a `json` report."""

    p50_ms: float
    std_ms: float | None
    iterations: int
    cpu_ratio: NotRequired[float]
    """Absent before schema 7."""
    peak_mib: float | None


@dataclass(frozen=True)
class Measurement:
    """One contender's cost for one cell: median +/- std runtime (ms) over `iterations` runs.

    `std_ms` is `nan` for a single-iteration cell, which the reports render as `-` rather than a
    flattering zero. `cpu_ratio` is the process's CPU time over wall time across the timed loop: a
    single-threaded call reads about 1 unless another process took its CPU. `peak_mib` is `None`
    unless peak memory was requested, since measuring it costs a subprocess.
    """

    p50_ms: float
    std_ms: float
    iterations: int
    cpu_ratio: float
    peak_mib: float | None = None

    @property
    def payload(self) -> MeasurementPayload:
        """This measurement as a `json` report object, with `nan` nulled out to keep it parseable."""
        return {
            "p50_ms": self.p50_ms,
            "std_ms": _finite_or_none(self.std_ms),
            "iterations": self.iterations,
            "cpu_ratio": self.cpu_ratio,
            "peak_mib": self.peak_mib,
        }


@dataclass(frozen=True)
class Result:
    """One case's outcome: a `Measurement` per contender, the correctness verdict, and the load it ran under."""

    case: Case
    label: str
    """The report label: the `polars_stats` method actually called (`density` -> `pdf` / `pmf`)."""
    measurements: Mapping[ContenderName, Measurement]
    """Keyed in `Sweep.contenders` order, reference first."""
    matches: bool
    order: tuple[ContenderName, ...]
    """The order the contenders were timed in, rotated per case by `_run_order`."""
    load_1m_before: float
    """The 1-minute load average when the cell started."""
    load_1m_after: float
    """The 1-minute load average when the cell, memory subprocesses included, finished."""

    def ratio(self, contender: ContenderName) -> float:
        """`contender`'s median time over the reference's: > 1 means the reference is faster."""
        base = self.measurements[REFERENCE_CONTENDER].p50_ms
        return self.measurements[contender].p50_ms / base if base > 0 else float("nan")


def _time_call(call: Call, budget: Budget) -> tuple[Outcome, Measurement]:
    """Time `call` under `budget`, returning the warmup's output for the correctness gate.

    The warmup is not reported; its duration sets how many iterations the budget can afford.
    """
    start = time.perf_counter()
    outcome = call()
    warmup_s = time.perf_counter() - start

    if warmup_s > budget.max_seconds:
        planned = 1
    else:
        affordable = budget.max_iterations if warmup_s <= 0.0 else int(budget.max_seconds / warmup_s)
        planned = max(budget.min_iterations, min(budget.max_iterations, affordable))

    durations_s = np.empty(planned, dtype=np.float64)
    cpu_start_s = time.process_time()
    loop_start_s = time.perf_counter()
    deadline = loop_start_s + budget.max_seconds
    measured = 0
    for index in range(planned):
        call_start = time.perf_counter()
        call()
        durations_s[index] = time.perf_counter() - call_start
        measured = index + 1
        if measured >= budget.min_iterations and time.perf_counter() >= deadline:
            break
    cpu_ratio = (time.process_time() - cpu_start_s) / (time.perf_counter() - loop_start_s)

    timed_s = durations_s[:measured]
    std_s = float(np.std(timed_s, ddof=1)) if measured > 1 else float("nan")
    return outcome, Measurement(float(np.median(timed_s)) * 1_000.0, std_s * 1_000.0, measured, cpu_ratio)


def _rss_peak_bytes() -> int:
    """The process's resident-set high-water mark so far. macOS reports it in bytes, Linux in KiB."""
    peak: int = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def _peak_mib(call: Call) -> float:
    """Peak resident-set growth in MiB during a single `call()`, from the kernel's own high-water mark.

    Runs in a fresh subprocess, so the mark before the call is what the imports left behind and the
    mark after it is the call's true peak, with no sampling gap. A call whose peak stays under the
    import mark reads `0.0`. The result is held alive until the final reading so the output buffer
    counts toward the peak. Same-machine relative numbers, not absolute footprints.
    """
    gc.collect()
    before = _rss_peak_bytes()
    result = call()
    after = _rss_peak_bytes()
    del result
    return max(0.0, (after - before) / _MIB)


def _realise_params(comparison: Comparison, *, regime: Regime, rows: int, seed: int) -> Params:
    """Realise a case's parameters, deterministically from `(regime, rows, seed)` alone.

    Every contender and each memory subprocess calls this independently and must get the same
    numbers, or the contenders get measured on different distributions. The draws take their own
    seed stream, so widening a parameter domain cannot shift the evaluation inputs.
    """
    rng = np.random.default_rng([seed, _PARAM_STREAM])
    values = {
        name: spec.draw(rng, rows) if regime == "column" else spec.fixed for name, spec in comparison.params.items()
    }
    return Params(regime=regime, values=values)


def _evaluation_points(case: Case, frozen: ScipyFrozen) -> Array:
    """Deterministic evaluation inputs for a value-keyed method, shared by both sides.

    The inverses get uniform quantiles from ``[0, 1)``; every other method gets the distribution's
    own seeded draws. Feeding an inverse the support draws instead puts almost every row on the
    null-outside-``[0, 1]`` path, which measures the guard rather than the algorithm.

    `rvs` takes the plain int seed here, unlike the timed samplers in `_frozen_method`: this is input
    construction, outside every timed closure, so only its reproducibility matters. The length is
    asserted because scipy requires the evaluation point to broadcast against `column` parameters.
    """
    match case.spec.value_input:
        case "quantile":
            values: Array = np.random.default_rng(case.seed).uniform(0.0, 1.0, size=case.rows)
        case "support":
            values = np.asarray(frozen.rvs(size=case.rows, random_state=case.seed), dtype=np.float64)
        case _:
            msg = f"{case.method} is not a value-keyed method, so it has no evaluation inputs"
            raise AssertionError(msg)
    if values.shape != (case.rows,):
        msg = f"{case.id}: evaluation inputs have shape {values.shape}, expected {(case.rows,)}"
        raise AssertionError(msg)
    return values


def _input_frame(params: Params, case: Case, points: Array | None) -> pl.LazyFrame:
    """The frame a `polars_stats` call selects from.

    Under `column` the parameter columns set the call's row count. Otherwise it comes from the frame,
    which a moment needs only one row of: with length-1 parameters the `select` returns height 1
    whatever it is given, so building a `rows`-long one would allocate a column nothing reads.
    """
    columns: dict[str, Array] = params.columns
    if points is not None:
        columns[_VALUE_COLUMN] = points
    if columns:
        return pl.LazyFrame(columns)
    # No columns to carry, so only the height matters: the sampler expressions key off `pl.len()`.
    return pl.LazyFrame({_DUMMY_COLUMN: pl.Boolean()}).clear(1 if case.spec.kind == "moment" else case.rows)


class _FrameInputs(NamedTuple):
    """What every frame-based contender starts from: the same frame, built the same way."""

    params: Params
    dist: Distribution
    frame: pl.LazyFrame
    columns: tuple[str, ...]
    """The frame columns a scipy contender reads: the `column` parameters, then the evaluation points."""


def _frame_inputs(comparison: Comparison, case: Case) -> _FrameInputs:
    params = _realise_params(comparison, regime=case.regime, rows=case.rows, seed=case.seed)
    dist, frozen = comparison.build(params)
    points = _evaluation_points(case, frozen) if case.spec.kind == "value" else None
    columns = (*params.columns, *((_VALUE_COLUMN,) if points is not None else ()))
    return _FrameInputs(params, dist, _input_frame(params, case, points), columns)


def _polars_stats_call(comparison: Comparison, case: Case) -> Call:
    """One lazy `select` on the streaming engine, the path users hit at scale."""
    _, dist, frame, _ = _frame_inputs(comparison, case)
    spec = case.spec
    attr = spec.plugin_attr.format(d=comparison.density_token)
    match spec.kind:
        case "value":
            expr = getattr(dist, attr)(pl.col(_VALUE_COLUMN))
        case "moment":
            expr = getattr(dist, attr)()
        case "sampler":
            expr = dist.samples(case.draws_per_row, seed=case.seed) if spec.multi_draw else dist.sample(seed=case.seed)
    return lambda: frame.select(s=expr).collect(engine=_POLARS_ENGINE)


def _frozen_method(comparison: Comparison, case: Case, frozen: ScipyFrozen) -> FrozenMethod:
    """`frozen`'s method for `case`, shared by every scipy contender so they all draw the same way.

    Samplers get a `Generator` per call, never `random_state=<int>`: an int makes scipy draw from a
    legacy MT19937 `RandomState`, a 1.1x to 2.4x handicap against our `Pcg64Mcg` (README, "RNG family").
    """
    spec = case.spec
    method = getattr(frozen, spec.scipy_attr.format(d=comparison.density_token))
    match spec.kind:
        case "value":
            return cast("FrozenMethod", method)
        case "moment":
            return lambda _: method()
        case "sampler":
            seed = case.seed
            if not spec.multi_draw:
                rows = case.rows
                return lambda _: method(size=rows, random_state=np.random.default_rng(seed))
            if case.regime == "column":
                # `(rows, draws)` cannot broadcast against length-`rows` parameters, only
                # `(draws, rows)` can. The transpose back is a view, so scipy never materialises the
                # row-major layout the polars_stats side returns.
                transposed = (case.draws_per_row, case.rows)
                return lambda _: method(size=transposed, random_state=np.random.default_rng(seed)).T
            size = (case.rows, case.draws_per_row)
            return lambda _: method(size=size, random_state=np.random.default_rng(seed))


def _scipy_call(comparison: Comparison, case: Case) -> Call:
    """The frozen distribution's matching method on ready NumPy arrays, with no frame on either side."""
    params = _realise_params(comparison, regime=case.regime, rows=case.rows, seed=case.seed)
    _, frozen = comparison.build(params)
    points = _evaluation_points(case, frozen) if case.spec.kind == "value" else None
    evaluate = _frozen_method(comparison, case, frozen)
    return lambda: evaluate(points)


def _scipy_on_arrays(comparison: Comparison, case: Case, params: Params, arrays: Mapping[str, Array]) -> pl.Series:
    """Frozen scipy on arrays read out of a frame, the result as a polars column.

    The frozen distribution is built here, from the `column` parameters in `arrays`, so its
    construction is charged to the caller's timer as it is in a user's pipeline. `comparison.build`
    also builds the unused polars_stats instance: a few microseconds of expression construction.
    """
    values = {name: arrays.get(name, value) for name, value in params.values.items()}
    _, frozen = comparison.build(Params(regime=params.regime, values=values))
    outcome = _frozen_method(comparison, case, frozen)(arrays.get(_VALUE_COLUMN))
    return pl.Series("s", np.atleast_1d(outcome))


def _scipy_roundtrip_call(comparison: Comparison, case: Case) -> Call:
    """Frozen scipy on `to_numpy()` copies of the input frame's columns, the result put back as a column.

    The workflow polars_stats replaces, timed whole: reading the columns out, building the frozen
    distribution, evaluating, and wrapping the result. The frame is collected outside the timer, as
    the eager frame a user already holds.
    """
    params, _, frame, columns = _frame_inputs(comparison, case)
    collected = frame.collect()

    def evaluate() -> pl.DataFrame:
        arrays = {name: collected[name].to_numpy() for name in columns}
        return _scipy_on_arrays(comparison, case, params, arrays).to_frame()

    return evaluate


def _scipy_map_batches_call(comparison: Comparison, case: Case) -> Call:
    """Frozen scipy inside one `pl.map_batches` over the input frame, collected on `_POLARS_ENGINE`.

    Not elementwise, so the function sees each column whole rather than per streaming chunk, where a
    sampler would restart its seed at every chunk boundary.
    """
    params, dist, frame, columns = _frame_inputs(comparison, case)

    def evaluate(batch: Sequence[pl.Series]) -> pl.Series:
        arrays = {series.name: series.to_numpy() for series in batch if series.name in columns}
        return _scipy_on_arrays(comparison, case, params, arrays)

    # Frozen scipy draws a discrete distribution as int64 and returns float64 for everything else.
    element_dtype = pl.Int64 if case.spec.kind == "sampler" and not is_continuous(dist) else pl.Float64
    # Undeclared, polars infers the dtype by calling the function on a 2-row sample inside every collect.
    dtype = pl.Array(element_dtype, case.draws_per_row) if case.spec.multi_draw else element_dtype
    # With no column to read, the dummy column is an input only so the function has a row count to key off.
    expr = pl.map_batches(list(columns) or [_DUMMY_COLUMN], evaluate, return_dtype=dtype)
    return lambda: frame.select(s=expr).collect(engine=_POLARS_ENGINE)


CONTENDERS: Mapping[ContenderName, Contender] = {
    REFERENCE_CONTENDER: _polars_stats_call,
    "scipy_roundtrip": _scipy_roundtrip_call,
    "scipy_map_batches": _scipy_map_batches_call,
    "scipy": _scipy_call,
}
"""The registered contenders. Insertion order is column order: the reference, then the headline
challenger (`scipy_roundtrip`, the workflow polars_stats replaces)."""


if tuple(CONTENDERS) != get_args(ContenderName):
    # Otherwise `--challengers` could offer a name with no builder, or never select a registered one.
    _msg = f"ContenderName must list {tuple(CONTENDERS)} in CONTENDERS order; it lists {get_args(ContenderName)}"
    raise RuntimeError(_msg)


def _is_array(outcome: Outcome) -> TypeIs[Array]:
    return isinstance(outcome, np.ndarray)


def _outputs_agree(case: Case, reference: Outcome, challenger: Outcome) -> bool:
    """Correctness gate for one reference-vs-challenger output pair.

    * Samplers: shape-only, since independent RNGs cannot match values.
    * Value-keyed methods evaluate the same inputs on both sides, so values must agree to
      `np.allclose` within the loose `_MATCH_RTOL` / `_MATCH_ATOL`. The scipy-parity suite owns the
      tight bounds.
    * Moments: height follows the regime. With length-1 parameters both sides return one value; with
      parameter columns both return one value per row.

    The reference must return a polars frame. A challenger may return an array or a single-column
    frame, which is read as its column's NumPy view.
    """
    if not isinstance(reference, pl.DataFrame):
        msg = f"{case.id}: reference contender returned {type(reference).__name__}, expected a DataFrame"
        raise TypeError(msg)
    if isinstance(challenger, pl.DataFrame):
        challenger = challenger.to_series().to_numpy()
    spec = case.spec
    if spec.kind == "moment":
        expected = case.rows if case.regime == "column" else 1
        allowed = ((case.rows,),) if case.regime == "column" else ((), (1,))
        if reference.height != expected or np.shape(challenger) not in allowed:
            return False
        return _values_agree(reference, challenger)
    if not _is_array(challenger):
        msg = f"{case.id}: challenger returned {type(challenger).__name__}, expected an array"
        raise TypeError(msg)
    if spec.multi_draw:
        dtype = reference.to_series().dtype
        return (
            reference.height == case.rows
            and isinstance(dtype, pl.Array)
            and dtype.size == case.draws_per_row
            and challenger.shape == (case.rows, case.draws_per_row)
        )
    if reference.height != case.rows or challenger.shape != (case.rows,):
        return False
    return True if spec.kind == "sampler" else _values_agree(reference, challenger)


def _values_agree(reference: pl.DataFrame, challenger: Outcome) -> bool:
    """Whether the two sides agree to the harness's loose sanity tolerances.

    A null on our side fails the gate outright. `to_numpy` renders it as `nan`, which `equal_nan`
    would otherwise read as agreeing with a genuine scipy `nan`, turning a regression into an `ok`.
    """
    reference_values = reference.to_series().cast(pl.Float64)
    if reference_values.null_count():
        return False
    return np.allclose(
        reference_values.to_numpy(),
        np.asarray(challenger, dtype=np.float64),
        rtol=_MATCH_RTOL,
        atol=_MATCH_ATOL,
        equal_nan=True,
    )


def _check_gate_can_reject() -> None:
    """Prove `_outputs_agree` both accepts a real match and rejects each way it can be wrong.

    A broken gate reports `ok` for every cell forever, and nothing else in the repo exercises it, so
    it is checked at import rather than mid-sweep. The matching cases are there because a gate stuck
    on `False` would satisfy every rejection; the frame cases cover a challenger returning a frame.

    Not in `tests/`: importing this module there would drag scipy, cyclopts and rich into the
    `testing` group, which the `tools` group comment in `pyproject.toml` forbids.
    """
    cdf_case = Case("_check", "cdf", "scalar", 3, None, 0)
    cdf_frame = pl.DataFrame({"s": [0.25, 0.5, 0.75]})
    samples_case = Case("_check", "samples", "scalar", 2, 3, 0)
    samples_frame = pl.DataFrame({"s": [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]}, schema={"s": pl.Array(pl.Float64, 3)})
    expectations = (
        ("matching values", True, cdf_case, cdf_frame, np.array([0.25, 0.5, 0.75])),
        ("value past rtol", False, cdf_case, cdf_frame, np.array([0.25, 0.5, 0.7501])),
        ("short reference", False, cdf_case, pl.DataFrame({"s": [0.25, 0.5]}), np.array([0.25, 0.5, 0.75])),
        ("null reference", False, cdf_case, pl.DataFrame({"s": [0.25, None, 0.75]}), np.array([0.25, 0.5, 0.75])),
        ("matching draws", True, samples_case, samples_frame, np.zeros((2, 3))),
        ("wrong draw width", False, samples_case, samples_frame, np.zeros((2, 2))),
        ("frame past rtol", False, cdf_case, cdf_frame, pl.DataFrame({"s": [0.25, 0.5, 0.7501]})),
        ("matching frame draws", True, samples_case, samples_frame, samples_frame),
    )
    for label, expected, case, reference, challenger in expectations:
        if _outputs_agree(case, reference, challenger) is not expected:
            msg = f"_outputs_agree is broken: {label!r} should be {expected}"
            raise RuntimeError(msg)


_check_gate_can_reject()


def _peak_memory_worker(
    queue: mp.Queue[MemoryReply], comparison: Comparison, case: Case, contender: ContenderName
) -> None:
    """Subprocess entrypoint: rebuild `contender`'s call from the registry and post back its peak."""
    try:
        queue.put(_peak_mib(CONTENDERS[contender](comparison, case)))
    except BaseException as exc:  # noqa: BLE001 - surface any child failure to the parent as a message
        queue.put(repr(exc))


def _isolated_peak_mib(comparison: Comparison, case: Case, contender: ContenderName) -> float:
    """Peak memory of one call, measured in a fresh spawned process."""
    spawn = mp.get_context("spawn")
    queue: mp.Queue[MemoryReply] = spawn.Queue()
    proc = spawn.Process(target=_peak_memory_worker, args=(queue, comparison, case, contender))
    proc.start()
    try:
        reply = queue.get(timeout=_CHILD_REPLY_TIMEOUT_S)
    except BaseException:
        proc.terminate()
        raise
    finally:
        proc.join(timeout=_CHILD_JOIN_TIMEOUT_S)
        if proc.is_alive():
            proc.kill()
            proc.join(timeout=_CHILD_JOIN_TIMEOUT_S)
    if isinstance(reply, float):
        return reply
    msg = f"memory subprocess for {case.id} ({contender}) failed: {reply}"
    raise RuntimeError(msg)


def _run_order(case: Case, contenders: tuple[ContenderName, ...]) -> tuple[ContenderName, ...]:
    """`contenders`, rotated by a stable hash of `case.id`, so no contender always runs first.

    `zlib.crc32` rather than `hash`, which is salted per process: a re-run must repeat the order.
    """
    start = zlib.crc32(case.id.encode()) % len(contenders)
    return contenders[start:] + contenders[:start]


def _measure_case(
    comparison: Comparison, case: Case, *, contenders: tuple[ContenderName, ...], budget: Budget, memory: bool
) -> Result:
    """Time `contenders` (the reference first) on one case, gate correctness, and optionally profile memory.

    The correctness gate reads each timed loop's own warmup output, so no contender is called an
    extra time to produce it.
    """
    order = _run_order(case, contenders)
    load_1m_before = os.getloadavg()[0]
    outcomes: dict[ContenderName, Outcome] = {}
    timings: dict[ContenderName, Measurement] = {}
    for name in order:
        outcomes[name], timings[name] = _time_call(CONTENDERS[name](comparison, case), budget)
    reference = outcomes[REFERENCE_CONTENDER]
    verdicts = [_outputs_agree(case, reference, outcomes[name]) for name in contenders[1:]]
    peaks = {name: _isolated_peak_mib(comparison, case, name) for name in contenders} if memory else {}
    return Result(
        case=case,
        label=comparison.label(case.method),
        measurements={name: replace(timings[name], peak_mib=peaks.get(name)) for name in contenders},
        matches=bool(verdicts) and all(verdicts),
        order=order,
        load_1m_before=load_1m_before,
        load_1m_after=os.getloadavg()[0],
    )


def measure_cases(comparison: Comparison, sweep: Sweep, *, memory: bool = False) -> Iterator[Result]:
    """Yield one `Result` per cell of the sweep grid, in report order.

    A cell that raises is reported and skipped, so neither a bad cell nor an interrupt discards the
    cells already measured.
    """
    cases = [case for case in sweep.cases(comparison.name) if case.method not in comparison.undefined_moments]
    try:
        for index, case in enumerate(cases, start=1):
            print(f"  [{index}/{len(cases)}] {case.id}", end="\r", flush=True)
            try:
                yield _measure_case(comparison, case, contenders=sweep.contenders, budget=sweep.budget, memory=memory)
            except Exception as exc:  # noqa: BLE001 - one bad cell must not abandon the sweep
                print(f"\nSKIPPED {case.id}: {exc!r}")
    finally:
        print(" " * 100, end="\r")


def write_report(
    comparison: Comparison, results: Sequence[Result], sweep: Sweep, *, output_format: OutputFormat, output_dir: Path
) -> Path | None:
    """Render `results` in `output_format`. Markdown/JSON are written to ``output_dir/<name>.<ext>``; rich prints.

    Returns the written path for the file formats, or `None` for the terminal (`rich`) format.
    """
    if output_format == "rich":
        _render_rich(comparison, results, sweep)
        return None

    renderer, ext = (_render_markdown, "md") if output_format == "markdown" else (_render_json, "json")
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{comparison.name}.{ext}"
    path.write_text(renderer(comparison, results, sweep), encoding="utf-8")
    print(f"wrote {path}")
    return path


def _memory_measured(results: Sequence[Result]) -> bool:
    return any(m.peak_mib is not None for r in results for m in r.measurements.values())


class ReportRow(NamedTuple):
    """One report row's cell contents, shared by every renderer, which only styles them."""

    regime: str
    label: str
    rows: str
    n_samples: str
    iterations: str
    times: tuple[str, ...]
    ratios: tuple[float, ...]
    peaks: tuple[str, ...]
    matches: bool

    @property
    def head(self) -> tuple[str, ...]:
        return (self.regime, self.label, self.rows, self.n_samples, self.iterations)


def _report_headers(contenders: tuple[ContenderName, ...], *, memory: bool) -> list[str]:
    """The report's column headers, shared by every renderer. `contenders` starts with the reference."""
    challengers = contenders[1:]
    return [
        "regime",
        "method",
        "rows",
        "n_samples",
        f"iters ({'/'.join(contenders)})",
        *(f"{name} (ms)" for name in contenders),
        *(f"{name} / {REFERENCE_CONTENDER}" for name in challengers),
        *(f"{name} (MiB)" for name in contenders if memory),
        "match",
    ]


def _report_row(result: Result, *, memory: bool, plus_minus: str) -> ReportRow:
    contenders = tuple(result.measurements)

    def timing(name: ContenderName) -> str:
        measurement = result.measurements[name]
        spread = "-" if np.isnan(measurement.std_ms) else f"{measurement.std_ms:.3f}"
        return f"{measurement.p50_ms:.3f} {plus_minus} {spread}"

    case = result.case
    return ReportRow(
        regime=case.regime,
        label=result.label,
        rows=f"{case.rows:_}",
        n_samples="-" if case.n_samples is None else str(case.n_samples),
        iterations="/".join(str(result.measurements[name].iterations) for name in contenders),
        times=tuple(timing(name) for name in contenders),
        ratios=tuple(result.ratio(name) for name in contenders[1:]),
        peaks=tuple(f"{result.measurements[name].peak_mib:.1f}" for name in contenders if memory),
        matches=result.matches,
    )


BuildProfile = Literal["release", "debug", "unknown"]


def build_profile() -> BuildProfile:
    """Whether the installed extension was compiled with optimisations.

    `unknown` means the extension predates the `__debug_build__` flag, so it cannot vouch for
    itself; the guard treats that the same as `debug` rather than assuming the good case.
    """
    if (flag := getattr(_internal, "__debug_build__", None)) is None:
        return "unknown"
    return "debug" if flag else "release"


def require_release_build() -> None:
    """Refuse to measure an unoptimised build.

    A debug `maturin develop` runs the Rust math unoptimised, which makes `polars_stats` look far
    slower than scipy's optimised C and produces a table that looks entirely normal.
    """
    if (profile := build_profile()) == "release":
        return
    detail = (
        "the installed polars_stats was built with `maturin develop` (debug profile)"
        if profile == "debug"
        else "the installed polars_stats predates the build-profile flag, so it cannot report its profile"
    )
    msg = (
        f"refusing to benchmark: {detail}. A debug build runs the Rust math unoptimised, which would "
        "make polars_stats look far slower than scipy and invalidate every number. "
        "Run `make install-release` first."
    )
    raise RuntimeError(msg)


class Environment(TypedDict):
    """The version, machine and build stamp a saved report carries."""

    python: str
    platform: str
    polars: str
    scipy: str
    numpy: str
    polars_stats: str
    build: BuildProfile
    cpu: str
    cores: int | None
    ram_bytes: int
    threads: int
    """`pl.thread_pool_size()`: fixed once polars is imported, so `POLARS_MAX_THREADS` is read then."""
    git_sha: str | None
    """The commit of the checkout the harness runs from; `None` outside a git checkout."""
    git_dirty: bool | None
    """Whether tracked files differ from `git_sha`. Untracked files do not count."""
    extension_md5: str
    """md5 of the compiled extension `polars_stats` imported, the library its plugin calls load."""


def _command_stdout(*args: str, cwd: Path | None = None) -> str | None:
    """`args`' stripped stdout, or `None` when the command is missing or fails."""
    try:
        done = subprocess.run(args, capture_output=True, text=True, check=True, cwd=cwd, timeout=_COMMAND_TIMEOUT_S)  # noqa: S603
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip()


def _cpu_model() -> str:
    """The CPU's model name, which `platform.processor()` reduces to `arm` on Apple Silicon."""
    if sys.platform == "darwin" and (brand := _command_stdout("sysctl", "-n", "machdep.cpu.brand_string")):
        return brand
    if sys.platform.startswith("linux"):
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                return line.partition(":")[2].strip()
    return platform.processor()


def _extension_md5() -> str:
    return hashlib.md5(Path(_internal.__file__).read_bytes(), usedforsecurity=False).hexdigest()


@functools.cache
def capture_environment() -> Environment:
    """The provenance every report of this process carries.

    Cached, so the first call is the snapshot: `run.main` takes it before measuring, which keeps a
    rebuild or commit during a long sweep from being stamped onto numbers measured before it.
    """
    checkout = Path(__file__).parent
    status = _command_stdout("git", "status", "--porcelain", "--untracked-files=no", cwd=checkout)
    return {
        "python": f"{platform.python_implementation()} {platform.python_version()}",
        "platform": platform.platform(),
        "polars": pl.__version__,
        "scipy": scipy.__version__,
        "numpy": np.__version__,
        "polars_stats": polars_stats_version,
        "build": build_profile(),
        "cpu": _cpu_model(),
        "cores": os.cpu_count(),
        "ram_bytes": os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"),
        "threads": pl.thread_pool_size(),
        "git_sha": _command_stdout("git", "rev-parse", "HEAD", cwd=checkout),
        "git_dirty": None if status is None else bool(status),
        "extension_md5": _extension_md5(),
    }


def _header_lines(sweep: Sweep, results: Sequence[Result]) -> list[str]:
    env = capture_environment()
    budget = sweep.budget
    memory = "peak RSS (MiB), isolated subprocess" if _memory_measured(results) else "not measured (pass --memory)"
    return [
        f"- rows: {', '.join(f'{r:_}' for r in sweep.rows)}; `samples` draws per row: "  # noqa: ISC004
        f"{', '.join(str(n) for n in sweep.n_samples)}",
        f"- methods: {', '.join(sweep.methods)}",
        f"- contenders: {', '.join(sweep.contenders)}",
        (
            f"- regimes: {', '.join(sweep.regimes)}. **Never compare across regimes**: a column cell"
            " does strictly more work per row by design"
        ),
        (
            f"- budget per cell: <= {budget.max_iterations} iterations, <= {budget.max_seconds:g}s,"
            f" >= {budget.min_iterations}; `iters` is the count actually measured, per contender"
        ),
        f"- time p50 +/- std (ms); memory: {memory}",
        f"- {env['python']} on {env['platform']}",
        f"- polars_stats {env['polars_stats']} ({env['build']} build), polars {env['polars']},"  # noqa: ISC004
        f" scipy {env['scipy']}, numpy {env['numpy']}",
        f"- {env['cpu']}, {env['cores']} cores, {env['ram_bytes'] / (_MIB * 1024):.0f} GiB RAM,"  # noqa: ISC004
        f" {env['threads']} polars threads",
        f"- git {env['git_sha']}{' (dirty)' if env['git_dirty'] else ''}, extension md5 {env['extension_md5']}",
    ]


def _render_markdown(comparison: Comparison, results: Sequence[Result], sweep: Sweep) -> str:
    """A markdown document (heading, environment stamp, table), ready to paste into the docs."""
    memory = _memory_measured(results)
    headers = _report_headers(sweep.contenders, memory=memory)
    aligns = ["---", "---", *("---:" for _ in headers[2:-1]), ":---:"]
    lines = [
        f"## {comparison.name}: polars_stats vs scipy.stats",
        "",
        *_header_lines(sweep, results),
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(aligns) + " |",
    ]
    for result in results:
        row = _report_row(result, memory=memory, plus_minus="+/-")
        cells = [
            row.regime,
            f"`{row.label}`",
            *row.head[2:],
            *row.times,
            *(f"{ratio:.2f}x" for ratio in row.ratios),
            *row.peaks,
            "ok" if row.matches else "**MISMATCH**",
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


class SweepPayload(TypedDict):
    """The sweep configuration as it appears in a `json` report."""

    rows: list[int]
    n_samples: list[int]
    regimes: list[Regime]
    methods: list[Method]
    challengers: list[Challenger]
    budget: BudgetPayload
    seed: int


class ResultPayload(TypedDict):
    """One cell as it appears in a `json` report."""

    regime: Regime
    method: str
    """The report label, the method actually called (`density` -> `pdf` / `pmf`), so not a `Method`."""
    rows: int
    n_samples: int | None
    measurements: dict[ContenderName, MeasurementPayload]
    ratios: dict[ContenderName, float | None]
    matches: bool
    order: list[ContenderName]
    load_1m_before: float
    load_1m_after: float


class ReportPayload(TypedDict):
    """A whole `json` report."""

    schema: int
    distribution: str
    environment: Environment
    sweep: SweepPayload
    results: list[ResultPayload]


def _finite_or_none(value: float) -> float | None:
    """`None` for a value `json.dumps(allow_nan=False)` would refuse."""
    return None if np.isnan(value) else value


def _render_json(comparison: Comparison, results: Sequence[Result], sweep: Sweep) -> str:
    """Machine-readable report: schema, environment, sweep, and one object per cell."""
    payload: ReportPayload = {
        "schema": SCHEMA_VERSION,
        "distribution": comparison.name,
        "environment": capture_environment(),
        "sweep": {
            "rows": list(sweep.rows),
            "n_samples": list(sweep.n_samples),
            "regimes": list(sweep.regimes),
            "methods": list(sweep.methods),
            "challengers": list(sweep.challengers),
            "budget": sweep.budget.payload,
            "seed": sweep.seed,
        },
        "results": [
            {
                "regime": result.case.regime,
                "method": result.label,
                "rows": result.case.rows,
                "n_samples": result.case.n_samples,
                "measurements": {name: m.payload for name, m in result.measurements.items()},
                # `allow_nan=False` below would abort the write after the whole sweep had run.
                "ratios": {name: _finite_or_none(result.ratio(name)) for name in sweep.contenders[1:]},
                "matches": result.matches,
                "order": list(result.order),
                "load_1m_before": result.load_1m_before,
                "load_1m_after": result.load_1m_after,
            }
            for result in results
        ],
    }
    return json.dumps(payload, indent=2, allow_nan=False) + "\n"


def _render_rich(comparison: Comparison, results: Sequence[Result], sweep: Sweep) -> None:
    """Print a coloured table to the terminal (ratio green when polars_stats wins, red otherwise)."""
    env = capture_environment()
    memory = _memory_measured(results)
    budget = sweep.budget
    table = Table(
        title=f"{comparison.name}: polars_stats vs scipy.stats",
        caption=(
            f"<= {budget.max_iterations} iters / <= {budget.max_seconds:g}s per cell "
            f"| time p50 +/- std (ms){', peak RSS (MiB)' if memory else ''} "
            f"| regimes are separate paths, never cross-compared "
            f"| polars_stats {env['polars_stats']} ({env['build']}), polars {env['polars']},"
            f" scipy {env['scipy']}, numpy {env['numpy']}"
        ),
    )
    headers = _report_headers(sweep.contenders, memory=memory)
    table.add_column(headers[0], style="magenta")
    table.add_column(headers[1], style="bold cyan")
    for header in headers[2:-1]:
        table.add_column(header, justify="right")
    table.add_column(headers[-1], justify="center")
    for result in results:
        row = _report_row(result, memory=memory, plus_minus="±")
        table.add_row(
            *row.head,
            *row.times,
            *(f"[{'green' if ratio >= 1.0 else 'red'}]{ratio:.2f}x[/]" for ratio in row.ratios),
            *row.peaks,
            "[green]ok[/]" if row.matches else "[red]MISMATCH[/]",
        )
    Console().print(table)
