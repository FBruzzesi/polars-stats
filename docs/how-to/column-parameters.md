---
icon: lucide/table
description: >-
  Give every row of a Polars DataFrame its own distribution: pass columns, expressions or Series as parameters, or
  derive them in the same query.
---

# Use column-valued parameters

Give each row its own distribution. Use columns that you already have, or parameters that you compute in the same query.

## Pass columns as parameters

Any parameter accepts a scalar, a column name (`str`), a `pl.Expr`, or a `pl.Series`. You can mix them in one
constructor:

```python
import polars as pl
import polars_stats as ps

ps.Normal(mu=pl.col("mu"), sigma=1.0)  # column mean, scalar scale
ps.Normal(mu=0.0, sigma=1.0)  # all scalar
ps.Uniform(min="min", max="max")  # column names as strings
ps.Binomial(n=pl.col("size"), p=pl.col("probas"))  # all expressions
```

The instance then evaluates one distribution per row:

```python exec="yes" source="above" session="column-parameters" result="python"
import polars as pl
import polars_stats as ps

df = pl.DataFrame({"mu": [0.0, 10.0], "sigma": [1.0, 2.0], "x": [0.5, 11.2]})

print(df.with_columns(p=ps.Normal(mu="mu", sigma="sigma").pdf("x")))
```

Method arguments follow the same rule: `pdf("x")` reads column `x`, exactly like `pdf(pl.col("x"))`. A bare string is
always a column reference, never a literal.

!!! tip "When you sample, pass a constant parameter as a plain number"

    `ps.Normal(mu=0.0, sigma=1.0)` and `ps.Normal(mu=pl.lit(0.0), sigma=pl.lit(1.0))` return the same rows. In
    `sample` and `samples`, only the first takes the constant-parameter fast path, which builds one distribution per
    call. With `pl.lit`, the samplers build it again per row. For all other methods, the two forms cost the same.

!!! warning "Counts are strict"

    A float parameter takes an `int` as the equal `float`, so `ps.Normal(mu=0, sigma=1)` works. A count parameter
    does not take a `float`: `Binomial(n=10, p=0.3)` wants an `int` for `n`. The full table is in
    [Reference / Parameters and contracts](../reference/parameters-and-contracts.md#accepted-inputs).

## Keep parameters in a lookup table

When parameters belong to an entity and not to a row, join them to the frame and pass the joined columns:

```python exec="yes" source="above" session="column-parameters" result="python"
readings = pl.DataFrame(
    {
        "sensor": ["a", "a", "b", "b"],
        "reading": [9.8, 10.4, 100.0, 135.0],
    }
)
baselines = pl.DataFrame({"sensor": ["a", "b"], "mu": [10.0, 100.0], "sigma": [0.5, 2.0]})

print(
    readings.join(baselines, on="sensor", maintain_order="left").with_columns(
        upper_tail=ps.Normal(mu="mu", sigma="sigma").sf("reading")
    )
)
```

## Derive parameters from the data

`fit` returns the maximum-likelihood estimate of a sample, as a struct with one field per constructor parameter. Unnest
it, then pass those columns:

```python exec="yes" source="above" session="column-parameters" result="python"
history = pl.DataFrame(
    {
        "sensor": ["a", "a", "a", "a", "b", "b", "b", "b"],
        "reading": [1.0, 1.2, 0.9, 1.1, 10.0, 10.5, 9.5, 10.2],
    }
)

print(
    history.with_columns(ps.Normal.fit("reading").over("sensor").alias("fit"))
    .unnest("fit")
    .with_columns(upper_tail=ps.Normal(mu="mu", sigma="sigma").sf("reading"))
)
```

For one row per group, use `group_by("sensor").agg(...)` instead of `over`. The struct has the name of its input column,
so give it an alias when the frame already has that column.

[`fit`](../reference/index.md#fit) returns the maximum-likelihood estimate. For another estimator, write ordinary Polars
expressions and pass those columns in the same way: a rolling baseline (`rolling_mean` / `rolling_std`), or a `sigma`
that divides by `n - 1` (`pl.col("reading").std()`).

An estimate can be missing: a group with one row has no `sigma`. Its fields are null, and that null propagates to the
result. See [Handle nulls and errors](nulls-and-errors.md#fit-groups-that-have-no-estimate).

## Compare two distributions

`log_likelihood` returns the sum of the log densities of a sample, one value per group. Use it to find which of two
fitted distributions describes each group better. This example compares them by the Akaike information criterion (AIC),
`2 * k - 2 * log_likelihood`, where `k` is the number of fitted parameters. The lower AIC is the better one:

```python exec="yes" source="above" session="column-parameters" result="python"
waits = pl.DataFrame(
    {
        "sensor": ["a", "a", "a", "a", "a", "b", "c", "c", "c"],
        "wait": [0.2, 0.5, 0.9, 1.4, 6.0, 3.0, 1.0, 2.0, float("nan")],
    }
)

fitted = (
    waits.with_columns(
        ps.Gamma.fit("wait").over("sensor").alias("gamma"),
        ps.Normal.fit("wait").over("sensor").alias("normal"),
    )
    .unnest("gamma", "normal")
    .with_columns(pl.col("shape", "rate", "mu", "sigma").fill_nan(None))
)

print(
    fitted.group_by("sensor", maintain_order=True).agg(
        n_obs=pl.col("wait").count(),
        aic_gamma=2 * 2 - 2 * ps.Gamma(shape="shape", rate="rate").log_likelihood("wait"),
        aic_normal=2 * 2 - 2 * ps.Normal(mu="mu", sigma="sigma").log_likelihood("wait"),
    )
)
```

Sensor `b` has one reading, so it has no estimate and its AIC is null. A plain `log_pdf("wait").sum()` would give it a
log-likelihood of `0.0`, which is higher than most real ones.

Sensor `c` has a `NaN` reading, so its estimates are `NaN`. A `NaN` parameter is invalid and fails the query, so
`fill_nan(None)` makes the estimates null. To ignore the `NaN` reading instead, use `fill_nan(None)` on `wait` before
the fit.

Before you compare:

* **Fit first, then score in a second step**: a `fit` written inside the `agg` that scores it runs again for each
    parameter.
* **To score part of a group, filter the rows, not the value alone**: when `pl.col("wait").filter(...)` keeps one
    value, that value can be scored once per row of the group. When it keeps several but not all, the query can fail.
* **Do not compare a continuous distribution with a discrete one**: one sums log densities, the other sums log
    probabilities.
* **Read the AIC of `Uniform`, `DiscreteUniform`, `Pareto` and `Triangular` with care**: the `2 * k` penalty assumes that
    the support does not depend on the fitted parameters, and theirs does.
* **`StudentsT.fit` returns a local maximum**: its likelihood has no global one, so its AIC is that of the
    [best local maximum](../reference/index.md#fit-studentst-and-triangular).

## Related

* [Compose in lazy pipelines](lazy-pipelines.md): the same parameters inside a `LazyFrame`, a window, or a `group_by`.
* [Reference / Parameters and contracts](../reference/parameters-and-contracts.md): every accepted input type.
* [Why polars-stats](../explanation/index.md): why the library has row-varying parameters.
