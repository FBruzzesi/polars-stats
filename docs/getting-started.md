---
icon: lucide/rocket
description: >-
  Install polars-stats, evaluate a probability distribution as a Polars expression, and pass DataFrame columns as
  distribution parameters.
---

# Getting started

Install the package, evaluate one distribution, and find the next page to read. To build something real step by step, do
the [tutorial](tutorial.md).

## Install

```bash
pip install polars-stats
```

Requires Python `>=3.10` and `polars>=1.15`. On the platforms below you do not compile anything. The wheels are `abi3`,
so one wheel per platform works for every Python from 3.10 up.

| Platform | Targets |
| --- | --- |
| Linux (glibc, manylinux 2.17) | `x86_64`, `aarch64` |
| macOS | `x86_64`, `arm64` (Apple silicon) |
| Windows | `x64` |
| Source | sdist, built on install and needs a Rust toolchain |

There are no wheels for Alpine (musl) and Windows on ARM. `polars` publishes wheels for both, but `polars-stats` does
not yet, so `pip` uses the sdist there. If you need one of these wheels,
[open an issue](https://github.com/FBruzzesi/polars-stats/issues) and it gets added.

To build from source, see [Contributing](contributing.md#build-from-source).

## Evaluate a distribution

Choose a class, give it parameters, and call a method. Every method returns a `pl.Expr`, so you can use it in any
expression context:

```python exec="yes" source="above" session="getting-started" result="python"
import polars as pl
import polars_stats as ps

dist = ps.Normal(mu=0.0, sigma=1.0)

df = pl.DataFrame({"x": [-1.0, 0.0, 1.0]})

print(
    df.with_columns(
        density=dist.pdf("x"),
        upper_tail=dist.sf("x"),
    )
)
```

Parameters have the conventional names of the distribution (`mu` / `sigma`, `min` / `max`, `a` / `b`). Each class
docstring gives the `scipy.stats` translation. A `str` argument such as `pdf("x")` is a column reference, identical to
`pdf(pl.col("x"))`.

## Parameters can be columns

Any parameter accepts a column, so one instance describes a different distribution per row:

```python exec="yes" source="above" session="getting-started" result="python"
per_row = pl.DataFrame({"mu": [0.0, 10.0], "sigma": [1.0, 2.0], "x": [0.5, 11.2]})

print(per_row.with_columns(density=ps.Normal(mu="mu", sigma="sigma").pdf("x")))
```

Each row has its own `Normal`. The density is an ordinary column that you can filter, join, or aggregate.

## Where to next

* [Tutorial](tutorial.md): build a per-row anomaly detector end to end, in seven steps.
* [How-to guides](how-to/index.md): recipes for parameters from columns, lazy queries, sampling, nulls, and
    migrating from `scipy.stats`.
* [API reference](reference/index.md): the distribution catalogue, the method surface, and the input contracts.
* [Explanation](explanation/index.md): why the library exists and how it is built.
