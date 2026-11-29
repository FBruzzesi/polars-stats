---
draft: false
date: 2026-11-29
slug: where-the-plan-stops
authors: [fbruzzesi]
categories: [Usage]
description: >-
  A scipy.stats result lands outside the Polars query plan. A distribution method
  written as an expression stays in it, and composes like any other expression.
---

# Where the plan stops: `scipy.stats` inside a `LazyFrame`

`scipy.stats` already handles per-row distributions. Pass arrays as the parameters and a frozen distribution
broadcasts them against the evaluation points, so scoring each sensor reading against its own sensor's baseline is
one call:

```python exec="yes" source="above" session="plan-stops" result="python"
import numpy as np
from scipy import stats

reading = np.array([9.8, 10.4, 135.0])
mu = np.array([10.0, 10.0, 100.0])
sigma = np.array([0.5, 0.5, 2.0])

print(stats.norm(loc=mu, scale=sigma).sf(reading))
```

For the arithmetic, a Polars user needs nothing more. The trouble starts with where the result lands, which is a NumPy
array, outside both the query plan and the expression API.

<!-- more -->

## The scipy route ends at `collect()`

Say the readings and the per-sensor baselines are both lazy, and you want the upper-tail probability of every reading
from the north site. Sensor `c` is new and has no baseline yet.

```python exec="yes" source="above" session="plan-stops" result="python"
import polars as pl

readings = pl.LazyFrame(
    {
        "sensor": ["a", "a", "b", "b", "c"],
        "site": ["north", "north", "south", "north", "north"],
        "reading": [9.8, 10.4, 100.0, 135.0, 7.0],
        "battery": [0.9, 0.8, 0.7, 0.6, 0.5],
        "firmware": ["1.2", "1.2", "2.0", "2.0", "2.0"],
    }
)
baselines = pl.LazyFrame({"sensor": ["a", "b"], "mu": [10.0, 100.0], "sigma": [0.5, 2.0]})

joined = readings.join(baselines, on="sensor", how="left")
print(joined.explain())
```

scipy takes arrays, so you collect the query before you can score it. The optimiser plans what comes before
`collect()` and nothing after it. It does not know the scoring needs three of the five reading columns, or that only
the north site matters, so the plan reads all five columns of every row (`PROJECT */5 COLUMNS`). Against a Parquet
scan, that is every column of every row group. You can write the `select` and the `filter` before `collect()` by hand,
and keep them in step with whatever the query does next. The optimiser does that work only for the part of the query
it can see.

```python exec="yes" source="above" session="plan-stops" result="python"
frame = joined.collect()
upper_tail = stats.norm(loc=frame["mu"].to_numpy(), scale=frame["sigma"].to_numpy()).sf(frame["reading"].to_numpy())

scored = frame.with_columns(upper_tail=upper_tail).filter(pl.col("site") == "north")
print(scored.select("sensor", "reading", "upper_tail"))
```

The array lines up with `frame` because nothing came between `to_numpy()` and `with_columns`. Put a filter, a sort or
a join in that gap and the alignment is yours to restore. Sensor `c` scores `NaN`: a float NumPy array has no null, so
the missing baseline arrives as `NaN` and `NaN` is what comes back.

## `map_batches` keeps it in the plan

Wrapping the scipy call in `map_batches` puts it back inside the query:

```python exec="yes" source="above" session="plan-stops" result="python"
def scipy_norm_sf(batch: pl.Series) -> pl.Series:
    fields = batch.struct.unnest()
    dist = stats.norm(loc=fields["mu"].to_numpy(), scale=fields["sigma"].to_numpy())
    return pl.Series(dist.sf(fields["reading"].to_numpy()))


udf_query = (
    readings.join(baselines, on="sensor", how="left")
    .with_columns(upper_tail=pl.struct("reading", "mu", "sigma").map_batches(scipy_norm_sf, return_dtype=pl.Float64))
    .filter(pl.col("site") == "north")
    .select("sensor", "reading", "upper_tail")
)
print(udf_query.explain())
```

Projection pushdown is back (`3/5 COLUMNS`), but the site filter stays above the `python_udf()` node. Polars cannot
see inside the callback, so it cannot assume a row's result depends on that row alone, and filtering first could change
the answer. Pass `is_elementwise=True` and the filter moves below the join; that flag is a promise about the body of
the function, and keeping it is up to you. Sensor `c` still scores `NaN`, for the same reason as before.

## The same score as an expression

With `polars-stats`, the upper tail is a Polars expression:

```python exec="yes" source="above" session="plan-stops" result="python"
import polars_stats as ps

baseline = ps.Normal(mu="mu", sigma="sigma")
query = (
    readings.join(baselines, on="sensor", how="left")
    .with_columns(upper_tail=baseline.sf("reading"))
    .filter(pl.col("site") == "north")
    .select("sensor", "reading", "upper_tail")
)
import re  # markdown-exec: hide

_print = print  # markdown-exec: hide
print = lambda plan: _print(re.sub(r'/[^\s"(]*/(polars_stats/_internal)', r"\1", plan))  # markdown-exec: hide
print(query.explain())
print = _print  # markdown-exec: hide
```

The call is a named node in the plan (`normal_sf`). The library registers it as elementwise, so with no flag from you
the optimiser moves the site filter under the join, next to the scan, and reads three of the five columns. The result:

```python exec="yes" source="above" session="plan-stops" result="python"
print(query.collect())
```

Sensor `c` scores `null`. The library follows Polars' rules rather than NumPy's: a null input gives a null result,
and an invalid parameter such as `sigma <= 0` raises instead of returning `NaN`.
[Handle nulls and errors](../../how-to/nulls-and-errors.md) covers both cases.

## One distribution, any frame

A scipy frozen distribution holds arrays, so it belongs to the frame they came from. Each new question about the data
means another `collect()` and another round of `to_numpy()`. `baseline` holds column names. It describes one
distribution per row of any frame with `mu` and `sigma` columns, and each method returns an expression that goes
wherever Polars takes one: a filter, an aggregation, a window.

None of that needs a `LazyFrame`. `frame` is the eager `DataFrame` collected for scipy earlier, and the same `baseline`
counts each sensor's readings in the upper 1% tail and sums their log-likelihood:

```python exec="yes" source="above" session="plan-stops" result="python"
per_sensor = (
    frame.drop_nulls("mu")
    .group_by("sensor", maintain_order=True)
    .agg(
        tail_readings=(baseline.sf("reading") < 0.01).sum(),
        log_likelihood=baseline.log_pdf("reading").sum(),
    )
)
print(per_sensor)
```

`drop_nulls` leaves out sensor `c`, which has no baseline to score against.

## Where the result lands

The scores agree wherever both libraries return one. scipy returns an array outside the plan, so the work around it
(projection, filtering, alignment, missing values) moves into your code. An expression stays inside the plan, and the
optimiser does that work. On an eager `DataFrame` there is no plan to optimise, and the expression still saves the
round trips through `to_numpy()`.

The [README](https://github.com/FBruzzesi/polars-stats#why) has the short version of this argument, and
[Compose in lazy pipelines](../../how-to/lazy-pipelines.md) shows the patterns that follow from it: scoring inside a
join, aggregating a density over a window, collecting per group.
