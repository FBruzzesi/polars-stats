---
icon: lucide/sigma
---

# polars-stats

`polars-stats` is a [Polars](https://pola.rs) expression plugin. It gives you
[`scipy.stats`](https://docs.scipy.org/doc/scipy/reference/stats.html)-style probability distributions as native Polars
expressions, with parameters that can be columns. The math runs in Rust, partly on the
[`statrs`](https://docs.rs/statrs) crate. The Python layer is a thin, typed set of distribution classes.

## Why

Statistical work on Polars data usually means leaving Polars. `scipy.stats` already has per-row parameters:
`stats.norm(loc=mu_array, scale=sigma_array).sf(x_array)` evaluates every element against its own distribution,
vectorised, with no Python loop. But it returns a NumPy array and not a `pl.Expr`, and that has three costs:

* **The lazy plan**: a `LazyFrame` has to `collect()` first, and pushdown stops at that boundary.
* **Alignment**: you must keep the result row-aligned through later joins, filters and `over`.
* **Nulls**: NumPy has no null, and an invalid parameter such as `scale=-1` returns `NaN` and does not raise.

Two alternatives stay inside Polars. A Python UDF through `map_elements` is slow and holds the GIL. A hand-written
expression per distribution can easily be wrong in the tails. `polars-stats` returns a `pl.Expr`, so the plan, the
alignment and the nulls stay with Polars. [Why polars-stats](explanation/index.md) has the full comparison, including
what this library does not do.

## Quick example

This example finds anomalies when each row has its own baseline:

```python exec="yes" source="above" session="index" result="python"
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

Polars scores each row against its own `Normal(mu, sigma)`, in one vectorised pass, inside the lazy engine.

Every distribution follows the same contracts:

* **Lazy-native**: every method returns a `pl.Expr`, so a distribution composes in a `LazyFrame` query like any other
  expression.

* **Column-valued parameters**: a parameter can be a scalar, a column name or any Polars expression, so one instance
  describes a different distribution per row:

    ```python
    import polars as pl
    import polars_stats as ps

    norm = ps.Normal(mu=pl.col("mu"), sigma=pl.col("sigma"))
    norm.cdf(pl.col("x"))
    ```

* **Polars null and error semantics**: a `null` input gives a `null` result, and an invalid parameter raises a
  `ComputeError`.

* **Reproducible sampling**: every draw is keyed on `(seed, row index)`, so a seeded column is the same for all runs,
  chunkings and thread counts, and on both engines.

## Performance

[Performance](performance.md) shows the speedup over `scipy.stats` for every distribution and method, in each parameter
regime and at every row count. It also gives the machine and the versions.

## Numerical accuracy

Every method of every distribution is checked against an [`mpmath`](https://mpmath.org) oracle at 50 digits. The inputs
go many decades past the point where `scipy` saturates. [Numerical accuracy](explanation/accuracy.md) gives the
tolerances, the methods to use in the tails, and every known limit with its regime and magnitude.

## Installation

```bash
pip install polars-stats
```

Requires Python `>=3.10` and `polars>=1.15`.

## Documentation

Choose the page for your task:

| Page | What it covers |
|---|---|
| [Getting started](getting-started.md) | install and evaluate your first distribution, in a minute |
| [Tutorial](tutorial.md) | learn by building a per-row anomaly detector, step by step |
| [Exploration notebook](https://molab.marimo.io/github/FBruzzesi/polars-stats/blob/main/docs/notebooks/explore.py) | try every method on a sensor fleet you can edit, in molab with nothing installed (sign in to run it) |
| [How-to guides](how-to/index.md) | recipes: parameters from columns, lazy pipelines, sampling, nulls, porting `scipy` code |
| [API reference](reference/index.md) | the catalogue, the method surface, the input and error contracts, generated docstrings |
| [Explanation](explanation/index.md) | why the library exists, what it trades away, and how it is built |
| [Contributing](contributing.md) | build from source, run the checks, add a distribution |

<!-- rumdl-disable-next-line MD057 -->
For LLMs and coding agents: [llms.txt](llms.txt) indexes these pages, and [llms-full.txt](llms-full.txt) has all of
them in one file.

## A note on the Rust code

**I am not a Rust expert, and a good part of the Rust layer was written with AI assistance.**

What I vouch for is the behaviour, which the test suite pins: parity with `scipy.stats` on every method,
property-based invariants, and bit-identical results between the constant-parameter fast paths and the per-row paths.

If you spot Rust that should be written differently, an issue or PR is very welcome.

## Related projects

Three other projects do statistics inside Polars expressions. One of them may be a better fit for your scope:

* [`polars-random`](https://github.com/diegoglozano/polars-random) generates random columns as native Polars
  expressions (uniform, normal, binomial, integers), with column-valued parameters, per-call seeds and a global
  `set_random_seed`. It has `.random` namespaces on `Expr`, `DataFrame` and `LazyFrame`, which read naturally when you
  only need to sample. In `polars-stats`, sampling is one method of a full distribution, next to `pdf` / `cdf` / `sf` /
  `ppf`, their log variants and closed-form moments.
* [`polars_rng`](https://github.com/alipatti/polars_rng) has one sampling expression per distribution
  (`prng.normal(mu=pl.col("x"), sigma=3)`), also as a Rust plugin over `statrs` with column-valued parameters. Its
  sampling catalogue is wider (categorical and integer draws), so it may be the better fit for pure simulation. It has
  no `pdf` / `cdf` / `ppf` or moments. It draws from a thread-local RNG with no `seed` argument, where `polars-stats`
  keys every draw on `(seed, row index)`.
* [`polars_normal_stats`](https://github.com/MaxwellB13/polars_normal_stats) handles the Normal distribution with
  three expressions, `normal_cdf` / `normal_ppf` / `normal_pdf`. They evaluate a column of points with a scalar `mean`
  and `std`, which covers the common case. `polars-stats` has a catalogue of distributions behind one scipy-like API,
  with column-valued parameters, survival functions, `log_cdf` / `log_sf` and reproducible sampling.

## License

This project is licensed under the MIT license.
