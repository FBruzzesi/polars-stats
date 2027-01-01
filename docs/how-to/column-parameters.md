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

### When you know one of the parameters

Pass the one that you know, and `fit` estimates the other. The residuals of a calibrated sensor are centred on `0`, so
only their spread is unknown, and one residual is enough to estimate it:

```python exec="yes" source="above" session="column-parameters" result="python"
residuals = pl.DataFrame({"sensor": ["a", "a", "a", "b"], "residual": [0.3, -0.1, 0.2, -0.5]})

print(residuals.group_by("sensor", maintain_order=True).agg(ps.Normal.fit("residual", mu=0.0)).unnest("residual"))
```

[The reference](../reference/index.md#fix-a-parameter) lists the parameters that each distribution can fix.

## Compare two distributions

With `diagnostics=True`, `fit` also returns `n_obs`, the number of values, and `log_likelihood`, the sum of their log
densities at the estimate. Use them to find which of two fitted distributions describes each group better. This example
compares them by the Akaike information criterion (AIC), `2 * k - 2 * log_likelihood`, where `k` is the number of
estimated parameters. The lower AIC is the better one:

```python exec="yes" source="above" session="column-parameters" result="python"
waits = pl.DataFrame(
    {
        "sensor": ["a", "a", "a", "a", "a", "b", "c", "c", "c"],
        "wait": [0.2, 0.5, 0.9, 1.4, 6.0, 3.0, 1.0, 2.0, float("nan")],
    }
)

fitted = waits.group_by("sensor", maintain_order=True).agg(
    ps.Gamma.fit("wait", diagnostics=True).alias("gamma"),
    ps.Normal.fit("wait", diagnostics=True).alias("normal"),
)

print(
    fitted.select(
        "sensor",
        n_obs=pl.col("gamma").struct.field("n_obs"),
        aic_gamma=2 * 2 - 2 * pl.col("gamma").struct.field("log_likelihood"),
        aic_normal=2 * 2 - 2 * pl.col("normal").struct.field("log_likelihood"),
    )
)
```

Sensor `b` has one reading, so it has no estimate and its AIC is null. A plain `log_pdf("wait").sum()` would give it a
log-likelihood of `0.0`, which is higher than most real ones.

Sensor `c` has a `NaN` reading, so its estimates and its AIC are `NaN`. To ignore that reading instead, use
`fill_nan(None)` on `wait` before the fit.

Before you compare:

* **Do not compare a continuous distribution with a discrete one**: one sums log densities, the other sums log
    probabilities.
* **Count only the estimated parameters in `k`**: `Binomial.fit` returns `n` as you gave it, so its `k` is 1. A fixed
    parameter does not count either.
* **Read the AIC of `Uniform`, `DiscreteUniform`, `Pareto` and `Triangular` with care**: the `2 * k` penalty assumes that
    the support does not depend on the fitted parameters, and theirs does.
* **`StudentsT.fit` returns a local maximum**: its likelihood has no global one, so its AIC is that of the
    [best local maximum](../reference/index.md#fit-studentst-and-triangular).

### Score parameters that you did not fit on the same sample

The method `log_likelihood` scores a sample against any parameters, such as a baseline from another period:

```python exec="yes" source="above" session="column-parameters" result="python"
baseline = pl.DataFrame({"sensor": ["a", "b"], "shape": [1.0, 2.0], "rate": [0.5, 1.0]})

print(
    waits.join(baseline, on="sensor")
    .group_by("sensor", maintain_order=True)
    .agg(ps.Gamma(shape="shape", rate="rate").log_likelihood("wait"))
)
```

* **Fit in a step of its own**: a `fit` written inside the `agg` that scores it runs again for each parameter.
* **To score part of a group, filter the rows, not the value alone**: when `pl.col("wait").filter(...)` keeps one
    value, that value can be scored once per row of the group. When it keeps several but not all, the query can fail.
* **Use `fill_nan(None)` on parameters that can be `NaN`**: a `NaN` parameter is invalid and fails the query.

## Related

* [Compose in lazy pipelines](lazy-pipelines.md): the same parameters inside a `LazyFrame`, a window, or a `group_by`.
* [Reference / Parameters and contracts](../reference/parameters-and-contracts.md): every accepted input type.
* [Why polars-stats](../explanation/index.md): why the library has row-varying parameters.
