---
icon: lucide/triangle-alert
description: >-
  Null inputs give null results and invalid parameters raise in polars-stats: how to read undefined moments and find
  or quarantine the rows that raise.
---

# Handle nulls and errors

**A null input gives a null result; an invalid parameter raises**: this rule applies to every method. This page shows
how to work with it. For the full table of cases, see
[Reference / Parameters and contracts](../reference/parameters-and-contracts.md#nulls-nans-and-errors).

## Let nulls flow through

A `null` in any input on a row gives `null` on that row, never a stand-in constant. So you can score a frame with gaps
and handle the gaps later:

```python exec="yes" source="above" session="nulls-and-errors" result="python"
import polars as pl
import polars_stats as ps

df = pl.DataFrame({"x": [0.0, None, 1.0]}, schema={"x": pl.Float64})

print(df.with_columns(density=ps.Normal().pdf("x")))
```

A null *parameter* has the same effect: that row's result is null, and no error is raised. You see this when you
[estimate parameters](#fit-groups-that-have-no-estimate), because a group with too few rows has no estimate. The rule has no exceptions. A null
parameter makes the row null even where the evaluation point alone would give the answer; see
[Reference / Parameters and contracts](../reference/parameters-and-contracts.md#nulls-nans-and-errors).

## Read an undefined moment

If the distribution does not have a moment, that moment is `null` on every row whose parameters are valid. `Cauchy` has
no moments of any order, so `mean()`, `variance()` and `std()` are null. `median()` and `entropy()` are ordinary values:

```python exec="yes" source="above" session="nulls-and-errors" result="python"
heavy_tailed = ps.Cauchy(loc=0.0, scale=2.0)

print(
    pl.DataFrame({"_": [0]}).select(
        mean=heavy_tailed.mean(), median=heavy_tailed.median(), entropy=heavy_tailed.entropy()
    )
)
```

That null is an answer, not a failure, so a downstream `.mean()`, `.sum()` or `.drop_nulls()` silently absorbs it. Check
for it where a moment goes into an aggregate. An invalid `scale` on the row still raises, so a null never hides a bad
parameter.

A moment whose integral diverges is `+inf`, as in scipy. For `Pareto(scale, shape)` and `InverseGamma(shape, scale)`,
`mean()` is `+inf` for `shape <= 1`, and `variance()` / `std()` for `shape <= 2`. Each is finite above its threshold. A
column of shapes on both sides of `1` therefore gives finite means and infinities, with no nulls. An aggregate over it
is `inf`, and no row is silently lost.

## Find the rows that would raise

An invalid parameter *value* (`sigma <= 0`, `max <= min`, `p` outside `[0, 1]`, a `NaN` or an infinity) fails the
whole evaluation with a `ComputeError`, whatever else is on the row. Before you score, find these rows with an ordinary
filter:

```python exec="yes" source="above" session="nulls-and-errors" result="python"
frame = pl.DataFrame(
    {
        "reading": [1.0, 2.0, 3.0],
        "mu": [0.0, 0.0, 0.0],
        "sigma": [1.0, -1.0, 0.0],
    }
)

print(frame.filter(pl.col("sigma") <= 0))
```

## Fit groups that have no estimate

A group can be too small or too uniform to fit: one reading has no spread, so `Normal` has no `sigma`. `fit` then gives
null in every field, and the other groups keep their estimates:

```python exec="yes" source="above" session="nulls-and-errors" result="python"
readings = pl.DataFrame({"sensor": ["a", "a", "a", "b"], "reading": [1.0, 1.2, 0.9, 10.0]})

print(readings.group_by("sensor", maintain_order=True).agg(ps.Normal.fit("reading")).unnest("reading"))
```

To make such a group fail the query, pass `strict=True`:

```python exec="yes" source="above" session="nulls-and-errors" result="python"
try:
    readings.group_by("sensor").agg(ps.Normal.fit("reading", strict=True))
except pl.exceptions.ComputeError as exc:
    print(str(exc).splitlines()[0])
```

Two other cases do not depend on `strict`:

* **A value that the distribution cannot produce** (a negative value in `Exponential.fit`) raises. Filter it out before
    the fit, or fit another distribution.
* **A `NaN`** makes every estimate of its group `NaN`. A `NaN` parameter is invalid, so scoring with it fails the whole
    query. Use `fill_nan(None)` on the sample to ignore the `NaN` values, or on the estimates to give that group null
    results.

## Score anyway, quarantining the bad rows

Filter the invalid rows out of the branch that you score. Nulls need no special handling, because they propagate:

```python exec="yes" source="above" session="nulls-and-errors" result="python"
dist = ps.Normal(mu="mu", sigma="sigma")

scored = frame.filter(pl.col("sigma") > 0).with_columns(upper_tail=dist.sf("reading"))
quarantined = frame.filter(pl.col("sigma") <= 0)

print(scored)
print(quarantined)
```

To keep every row, replace the invalid parameters with `null`. Those rows then give a null result:

```python exec="yes" source="above" session="nulls-and-errors" result="python"
guarded = frame.with_columns(sigma=pl.when(pl.col("sigma") > 0).then("sigma").otherwise(None)).with_columns(
    upper_tail=dist.sf("reading")
)
print(guarded)
```

This changes a visible failure into a silent one. Do it only where a null result is the answer that you want.

## Catch the error instead

If the query is allowed to fail and you only need to report the error, catch `pl.exceptions.ComputeError`. The message
names the parameter and the invalid values:

```python exec="yes" source="above" session="nulls-and-errors" result="python"
try:
    frame.with_columns(dist.sf("reading"))
except pl.exceptions.ComputeError as exc:
    print(str(exc).splitlines()[0])
```

A scalar parameter is checked once. A column parameter is checked over the whole column before any row computes. A bad
scalar and a bad column row give the same error:

```python exec="yes" source="above" session="nulls-and-errors" result="python"
try:
    pl.DataFrame({"x": [0.5]}).with_columns(ps.Normal(mu=0.0, sigma=-1.0).pdf("x"))
except pl.exceptions.ComputeError as exc:
    print(str(exc).splitlines()[0])
```

A wrong parameter *type* raises a `TypeError` earlier, at construction, and no query runs.

## Related

* [Reference / Parameters and contracts](../reference/parameters-and-contracts.md#nulls-nans-and-errors): the full
    table, including `NaN`, out-of-support, and out-of-range quantiles.
* [Explanation / Design notes](../explanation/design.md#invalid-parameters-raise-they-never-silently-null): why an
    invalid parameter raises rather than nulling.
* [Explanation / Design notes](../explanation/design.md#moments-that-are-undefined-return-null-divergent-ones-return-inf):
    why an undefined moment is `null` and a divergent one is `+inf`.
