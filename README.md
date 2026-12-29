<!-- rumdl-disable MD033 MD041 -->

<p align="center">
  <img src="https://raw.githubusercontent.com/FBruzzesi/polars-stats/main/docs/assets/logo.svg" alt="polars-stats logo" width="120" height="120">
</p>

<h1 align="center">polars-stats</h1>

<p align="center">
  <a href="https://pypi.org/project/polars-stats/"><img src="https://img.shields.io/pypi/v/polars-stats" alt="PyPI version"></a>
  <a href="https://pypi.org/project/polars-stats/"><img src="https://img.shields.io/pypi/pyversions/polars-stats" alt="Supported Python versions"></a>
  <a href="https://pypistats.org/packages/polars-stats"><img src="https://img.shields.io/pypi/dm/polars-stats" alt="Monthly downloads"></a>
  <a href="https://github.com/FBruzzesi/polars-stats/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/polars-stats" alt="License"></a>
  <a href="https://fbruzzesi.github.io/polars-stats/"><img src="https://github.com/FBruzzesi/polars-stats/actions/workflows/docs.yml/badge.svg?branch=main" alt="Documentation"></a>
  <a href="https://github.com/FBruzzesi/polars-stats/actions/workflows/security.yml"><img src="https://github.com/FBruzzesi/polars-stats/actions/workflows/security.yml/badge.svg?branch=main" alt="Security checks"></a>
</p>

`polars-stats` is a [Polars](https://pola.rs) expression plugin that exposes
[`scipy.stats`](https://docs.scipy.org/doc/scipy/reference/stats.html)-style probability distributions natively inside
Polars expressions, with parameters that can be columns. The math runs in Rust, partly on the
[`statrs`](https://docs.rs/statrs) crate; the Python layer is a thin, typed surface of distribution classes.

[![Open in molab](https://marimo.io/molab-shield.svg)](https://molab.marimo.io/github/FBruzzesi/polars-stats/blob/main/docs/notebooks/explore.py)

* [Why](#why)
* [Quick example](#quick-example)
* [Performance](#performance)
* [Numerical accuracy](#numerical-accuracy)
* [Installation](#installation)
* [Documentation](#documentation)
* [A note on the Rust code](#a-note-on-the-rust-code)
* [Related projects](#related-projects)
* [License](#license)

## Why

Statistical work on Polars data usually means leaving Polars. `scipy.stats` already handles per-row parameters:
`stats.norm(loc=mu_array, scale=sigma_array).sf(x_array)` evaluates every element against its own distribution,
vectorised, with no Python loop. What it returns is a NumPy array rather than a `pl.Expr`, and that costs three things:

* **The lazy plan**: a `LazyFrame` has to `collect()` first, and pushdown stops at that boundary.
* **Alignment**: keeping the result row-aligned through later joins, filters and `over` is the caller's job.
* **Nullability**: NumPy has no null, and an invalid parameter such as `scale=-1` returns `NaN` instead of raising.

The alternatives that stay inside Polars are a Python UDF through `map_elements`, which is slow and holds the GIL, or a
hand-rolled expression per distribution, which is easy to get subtly wrong in the tails. `polars-stats` returns a
`pl.Expr` instead, so the plan, the alignment and the nulls stay with Polars. [Why polars-stats](https://fbruzzesi.github.io/polars-stats/explanation/) has the full
comparison, including what this library gives up, and
[Where the plan stops](https://fbruzzesi.github.io/polars-stats/blog/2026/11/29/where-the-plan-stops/) walks through it
on a worked example.

## Quick example

Anomaly scoring, where each row carries its own baseline:

```python
import polars as pl
import polars_stats as ps

readings = pl.LazyFrame(
    {
        "value": [9.8, 101.0, 12.1, 250.0],
        "mu": [10.0, 100.0, 10.0, 100.0],
        "sigma": [0.5, 2.0, 0.5, 2.0],
    }
)

norm = ps.Normal(mu="mu", sigma="sigma")

anomalies = readings.with_columns(upper_tail=norm.sf("value")).filter(pl.col("upper_tail") < 0.01).collect()
print(anomalies)
```

```terminal
shape: (2, 4)
┌───────┬───────┬───────┬────────────┐
│ value ┆ mu    ┆ sigma ┆ upper_tail │
│ ---   ┆ ---   ┆ ---   ┆ ---        │
│ f64   ┆ f64   ┆ f64   ┆ f64        │
╞═══════╪═══════╪═══════╪════════════╡
│ 12.1  ┆ 10.0  ┆ 0.5   ┆ 0.000013   │
│ 250.0 ┆ 100.0 ┆ 2.0   ┆ 0.0        │
└───────┴───────┴───────┴────────────┘
```

Each row is scored against its own `Normal(mu, sigma)`, in one vectorised pass, without leaving the lazy engine.

Every distribution follows the same contracts:

* **Lazy-native**: every method returns a `pl.Expr`, so a distribution composes in a `LazyFrame` query like any other
  expression.

* **Column-valued parameters**: a parameter can be a scalar, a column name or any Polars expression, so a single
  instance describes a different distribution per row:

    ```python
    import polars as pl
    import polars_stats as ps

    norm = ps.Normal(mu=pl.col("mu"), sigma=pl.col("sigma"))
    norm.cdf(pl.col("x"))
    ```

* **Polars null and error semantics**: a `null` input gives a `null` result, and an invalid parameter raises a
  `ComputeError` rather than returning `NaN`.

* **Per-group fitting**: `ps.Normal.fit("x")` is an aggregation, so it estimates the parameters of every group in one
  query. The [reference](https://fbruzzesi.github.io/polars-stats/reference/#fit) gives the estimate of each distribution.

* **Reproducible sampling**: every draw is keyed on `(seed, row index)`, so a seeded column repeats across runs,
  chunkings, thread counts, and both engines.

<!-- benchmark-summary:start -->

## Performance

Measured with [`tools/benchmarks`](https://github.com/FBruzzesi/polars-stats/tree/main/tools/benchmarks) as the median
of 2 benchmark runs on Apple M5 (10 cores, 24 GiB RAM, polars on 10 threads), with CPython 3.14.10, polars-stats 0.5.0
(release build), polars 2.2.0, NumPy 2.5.5 and SciPy 1.18.1.

<img src="https://raw.githubusercontent.com/FBruzzesi/polars-stats/main/docs/assets/benchmarks/speedup-summary.webp" alt="Median and geometric-mean speedup of polars-stats over scipy per method family">

Each cell is a speedup, the median time of `scipy` (scipy's frozen API on NumPy arrays already in memory) over that of
`polars_stats` on the same method and inputs: above 1x, polars-stats is faster. A summary cell is the median, then the
geometric mean, over every distribution and method in its row.

The bold row groups are the three ways to give a distribution its parameters. Each is a separate code path on both
sides, so compare within a group, never across:

* **column**: every parameter is a column, so each row has its own distribution (the per-row workload polars-stats is
    built for).
* **scalar**: every parameter is a Python number, which takes polars-stats' constant-parameter fast path.
* **broadcast**: every parameter is a length-1 expression such as `pl.lit(2.0)`, broadcast to every row.

In `scalar` and `broadcast` a moment is a single number, so its time is almost all the fixed cost of building and
collecting a query, which scipy does not pay.

`scipy` is scipy at its cheapest. Inside a Polars pipeline, and above all a `LazyFrame`, it also pays to move the data
out and the result back in (`to_numpy()` and a new column, or a `map_batches` call): a fixed cost per call plus one copy
of the data. The speedup a pipeline sees is therefore larger, most of all at small row counts ([measured
here](https://github.com/FBruzzesi/polars-stats/tree/main/tools/benchmarks#the-three-scipy-contenders-mostly-measure-the-same-thing)).

Cells whose outputs failed the correctness check, that ran while the machine's load rose by more than 1 or while another
process took CPU time from them, whose speedups disagreed between runs by more than 10% or that some runs did not
measure are left out. The numbers belong to this machine, so measure on yours before relying on them: clone the
repository, build it with `make install-release` and run:

```bash
uv run --group tools -m tools.benchmarks.run --rows 10_000 100_000 1_000_000 --challengers scipy
```

The [Performance](https://fbruzzesi.github.io/polars-stats/performance/) page has every cell: one table per regime, with
each distribution at every row count.

<!-- benchmark-summary:end -->

## Numerical accuracy

Every method of every distribution is checked against an [`mpmath`](https://mpmath.org) oracle at 50 digits, including
inputs many decades past where `scipy` itself saturates. [Numerical accuracy](https://fbruzzesi.github.io/polars-stats/explanation/accuracy/) has the tolerances, which methods
to use in the tails, and every known limit with its regime and magnitude.

## Installation

```bash
pip install polars-stats
```

Requires Python `>=3.10` and `polars>=1.15`.

Wheels are `abi3`, so one wheel per platform covers every Python from 3.10 up: Linux (manylinux) `x86_64` and
`aarch64`, macOS `x86_64` and `arm64`, and Windows `x64`. Alpine (musl) and Windows on ARM have no wheel, although
`polars` publishes one for both, so `pip` builds from the sdist there and needs a Rust toolchain. Open an issue if you
need either target and it gets added.

## Documentation

The full docs live at [fbruzzesi.github.io/polars-stats](https://fbruzzesi.github.io/polars-stats/). Pick the entry point that matches what you are doing:

| Page | What it covers |
|---|---|
| [Getting started](https://fbruzzesi.github.io/polars-stats/getting-started/) | install and evaluate your first distribution, in a minute |
| [Tutorial](https://fbruzzesi.github.io/polars-stats/tutorial/) | learn by building a per-row anomaly detector, step by step |
| [Exploration notebook](https://molab.marimo.io/github/FBruzzesi/polars-stats/blob/main/docs/notebooks/explore.py) | try every method on a sensor fleet you can edit, in molab with nothing installed (sign in to run it) |
| [How-to guides](https://fbruzzesi.github.io/polars-stats/how-to/) | recipes: parameters from columns, lazy pipelines, sampling, nulls, porting `scipy` code |
| [API reference](https://fbruzzesi.github.io/polars-stats/reference/) | the catalogue, the method surface, the input and error contracts, generated docstrings |
| [Explanation](https://fbruzzesi.github.io/polars-stats/explanation/) | why the library exists, what it trades away, and how it is built |
| [Contributing](https://fbruzzesi.github.io/polars-stats/contributing/) | build from source, run the checks, add a distribution |

For LLMs and coding agents: [llms.txt](https://fbruzzesi.github.io/polars-stats/llms.txt) indexes these pages, and
[llms-full.txt](https://fbruzzesi.github.io/polars-stats/llms-full.txt) has all of them in one file.

## A note on the Rust code

**I am not a Rust expert, and a good part of the Rust layer was written with AI assistance.**

What I vouch for is the behaviour, which the test suite pins: parity with `scipy.stats` on every method,
property-based invariants, and bit-identical results between the constant-parameter fast paths and the per-row paths.

If you spot Rust that should be written differently, an issue or PR is very welcome.

## Related projects

`polars-stats` is not the first take on statistics inside Polars expressions. Three projects cover neighbouring
ground and may fit better if your need matches their scope:

* [`polars-random`](https://github.com/diegoglozano/polars-random) generates random columns as native Polars
  expressions (uniform, normal, binomial, integers), with column-valued parameters, per-call seeds and a global
  `set_random_seed`. Its `.random` namespaces on `Expr`, `DataFrame` and `LazyFrame` read naturally when sampling is
  the whole job. `polars-stats` treats sampling as one method of a full distribution, next to `pdf` / `cdf` / `sf` /
  `ppf`, their log variants and closed-form moments.
* [`polars_rng`](https://github.com/alipatti/polars_rng) exposes one sampling expression per distribution
  (`prng.normal(mu=pl.col("x"), sigma=3)`), also as a Rust plugin over `statrs` with column-valued parameters. Its
  sampling catalogue is wider (categorical and integer draws), so for pure simulation it may be the better fit. It has
  no `pdf` / `cdf` / `ppf` or moments, and it draws from a thread-local RNG with no `seed` argument, where
  `polars-stats` keys every draw on `(seed, row index)`.
* [`polars_normal_stats`](https://github.com/MaxwellB13/polars_normal_stats) handles the Normal distribution with
  three expressions, `normal_cdf` / `normal_ppf` / `normal_pdf`, evaluated at a column of points with a scalar `mean`
  and `std`, which covers the common case. `polars-stats` generalises the idea to a catalogue of distributions behind
  one scipy-like API, with column-valued parameters, survival functions, `log_cdf` / `log_sf` and reproducible
  sampling.

## License

This project is licensed under the MIT license.
