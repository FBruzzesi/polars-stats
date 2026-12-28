---
icon: lucide/compass
description: >-
  Why polars-stats exists: what scipy.stats already does well, what moving Polars data through NumPy costs, and what
  an expression plugin gives up.
---

# Why polars-stats

These pages explain what problem this library solves, how it is built, and why. You do not need them to *use* the
library.

## The problem

Statistical work on Polars data usually means leaving Polars. You call `.to_numpy()`, give the arrays to `scipy.stats`,
and build a `pl.Series` from the result. Two alternatives stay inside Polars, and both are worse. A Python UDF through
`map_elements` is slow and holds the GIL. A hand-written expression per distribution can easily be wrong in the tails.

## What scipy already does well

`scipy` broadcasts parameter arrays: `stats.norm(loc=mu_array, scale=sigma_array).sf(x_array)` scores every element
against its own distribution, vectorised, with no Python loop. So `scipy` already has per-row parameters.

The result, however, is a NumPy array and not a `pl.Expr`. That difference has four costs:

* **The round trip**: every parameter column and every evaluation point is materialised to NumPy, and the result is
    wrapped back into a `Series`. On a `LazyFrame` you must `collect()` first, which cuts the query in half.
* **The optimiser**: predicate pushdown, projection pushdown, and streaming stop at a `collect()` in the middle of the
    query. Polars cannot push a filter after the scoring to a point before it.
* **Alignment**: after the values leave the frame, you must keep the result row-aligned through joins, filters, and
    partitions. Inside `over` or `group_by` this is difficult.
* **Missing data**: NumPy has no null, so `scipy` uses `NaN` for a missing value too. An invalid parameter such as
    `scale=-1` silently returns `NaN` and does not raise, so a modelling error can go far before you see it.

## What this library does about it

`polars-stats` makes a distribution an expression builder:

* Every method returns a `pl.Expr`, so it composes in a lazy plan.
* Every parameter accepts a column, so one instance describes a different distribution per row.
* Nulls stay nulls, and an invalid parameter raises.

The math runs in Rust. It uses the [`statrs`](https://docs.rs/statrs) crate where that crate keeps its accuracy, and
this library's own forms where it does not.

## What it costs

* **A much smaller catalogue**: scipy has more than a hundred distributions, and this library has a short list. It has
    no multivariate distributions and no hypothesis tests. The [catalogue](../reference/index.md#catalogue) shows what
    is available, and it is still growing.
* **Estimation for part of the catalogue**: [`fit`](../reference/index.md#fit) covers the distributions whose
    maximum-likelihood estimate has a closed form. For the others, you write the estimator as a Polars expression.
* **No `loc` / `scale` shims**: to shift or scale an arbitrary distribution, transform the values yourself.
* **An FFI boundary per method call**: even a closed-form `mean()` makes one round trip into Rust, to keep parameter
    validation uniform.
* **A compiled dependency**: the package is a Rust extension module, and the `pyo3-polars` ABI can change between Polars
    releases.

Where a distribution or a method is missing, use `scipy`. Both libraries can be in one project. See
[Migrate from scipy.stats](../how-to/migrate-from-scipy.md) for the mapping.

## Read on

* [Architecture](architecture.md): what the system is and how it is wired, from the Python distribution classes to the
    Rust plugins. It covers the layer split, plugin granularity, the constant-parameter fast paths, and sampling.
* [Design notes](design.md): the *why* behind those choices and the questions still open, one decision per section,
    with the trade-offs.
* [Numerical accuracy](accuracy.md): how accuracy is checked against a high-precision oracle, the tolerance of each kind
    of method, and the known limits in the tails.
* [Performance](../performance.md): how long polars-stats takes against `scipy.stats` on one machine, per method family,
    parameter regime and row count, and how to read those numbers.

To build, test, or extend the project, start with [Contributing](../contributing.md).
