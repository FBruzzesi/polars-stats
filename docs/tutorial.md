---
icon: lucide/graduation-cap
description: >-
  Build an anomaly detector in one lazy Polars query: score each sensor reading against its own Normal baseline with
  pdf, sf, log_sf and isf.
---

# Tutorial: score telemetry against per-row baselines

In this tutorial you build an anomaly detector in one lazy Polars query. The query does three things:

* It scores every sensor reading against the baseline distribution of *its own sensor*.
* It ranks the outliers, even when their probabilities underflow to zero.
* It turns an alarm rate into a physical reading limit.

You use the four methods that do most statistical work (`pdf`, `sf`, `log_sf`, `isf`), and parameters that are columns.

You need Python `>=3.10` and:

```bash
pip install polars-stats
```

The build of this page runs every snippet below, and each snippet continues from the previous one. Do them in order to
get exactly the output shown.

## Step 1: get some readings

Two temperature sensors report on very different scales. Copy this code into a Python session:

```python exec="yes" source="above" session="tutorial" result="python"
import polars as pl
import polars_stats as ps

readings = pl.DataFrame(
    {
        "sensor": ["temp-a", "temp-a", "temp-a", "temp-b", "temp-b", "temp-b"],
        "reading": [9.8, 10.4, 40.0, 99.4, 101.2, 250.0],
    }
)
print(readings)
```

Two of those six readings are faults: `40.0` on `temp-a` and `250.0` on `temp-b`. Your task is to find them without
either number in the code.

## Step 2: score against a single baseline

Build a Normal distribution. For every reading, calculate how much probability lies above it. That upper-tail
probability is the survival function, `sf`:

```python exec="yes" source="above" session="tutorial" result="python"
shared = ps.Normal(mu=10.0, sigma=0.5)

print(readings.with_columns(upper_tail=shared.sf("reading")))
```

`sf("reading")` reads the column named `reading`. A bare string is always a column reference.

The scores for sensor `temp-a` are correct. But every `temp-b` reading looks impossible, including the healthy ones,
because the code scored them against `temp-a`'s baseline. One distribution cannot serve both sensors.

## Step 3: give every row its own baseline

Put each sensor's baseline in its own frame, then join that frame to the readings:

```python exec="yes" source="above" session="tutorial" result="python"
baselines = pl.DataFrame(
    {
        "sensor": ["temp-a", "temp-b"],
        "mu": [10.0, 100.0],
        "sigma": [0.5, 2.0],
    }
)

joined = readings.join(baselines, on="sensor", maintain_order="left")
print(joined)
```

Now pass those columns as the distribution's parameters:

```python exec="yes" source="above" session="tutorial" result="python"
baseline = ps.Normal(mu="mu", sigma="sigma")

scored = joined.with_columns(upper_tail=baseline.sf("reading"))
print(scored)
```

The single `baseline` object described a different `Normal` on every row: `Normal(10.0, 0.5)` on the `temp-a` rows and
`Normal(100.0, 2.0)` on the `temp-b` rows. All four healthy readings now score between `0.2` and `0.7`. Only the two
faults are near zero.

## Step 4: flag the faults

An upper tail below `0.001` means "less than a 1-in-1000 reading for this sensor". Filter on it:

```python exec="yes" source="above" session="tutorial" result="python"
alarm_rate = 0.001

print(scored.filter(pl.col("upper_tail") < alarm_rate))
```

The result has two rows, the two faults. The code has no threshold in reading units.

## Step 5: rank faults whose probability underflows

Both faults report an `upper_tail` of exactly `0.0`. Their true probabilities are around `10^-784` and `10^-1224`, far
below the smallest number that a `Float64` can hold. Both become zero, so you cannot tell them apart. Use the logarithm
instead:

```python exec="yes" source="above" session="tutorial" result="python"
ranked = scored.with_columns(log_tail=baseline.log_sf("reading")).sort("log_tail")
print(ranked)
```

`log_sf` does the full calculation in log space, so it stays finite where `sf` has already rounded to zero. The `temp-b`
fault at `-2817` is more extreme than the `temp-a` fault at `-1805`, and the sort puts the worst fault first. Use
`log_sf` to rank deep tails, and `sf` to get a readable probability.

## Step 6: turn the alarm rate into a reading limit

Operators want a limit in degrees, not a probability. `isf` inverts the survival function: give it a tail probability,
and it returns the reading value that has exactly that much probability above it.

```python exec="yes" source="above" session="tutorial" result="python"
print(baselines.with_columns(limit=ps.Normal(mu="mu", sigma="sigma").isf(alarm_rate)))
```

Each sensor has one 1-in-1000 limit, derived from its own baseline: `11.5` for `temp-a`, `106.2` for `temp-b`. If you
change `alarm_rate`, both limits change with it.

## Step 7: assemble the detector

No step above needed a materialised `DataFrame`. Every method returned a `pl.Expr`, so the full detector is one lazy
query that Polars optimises and evaluates in a single pass:

```python exec="yes" source="above" session="tutorial" result="python"
baseline = ps.Normal(mu="mu", sigma="sigma")

alerts = (
    readings.lazy()
    .join(baselines.lazy(), on="sensor", maintain_order="left")
    .with_columns(
        upper_tail=baseline.sf("reading"),
        log_tail=baseline.log_sf("reading"),
        limit=baseline.isf(alarm_rate),
    )
    .filter(pl.col("upper_tail") < alarm_rate)
    .select("sensor", "reading", "limit", "log_tail")
    .sort("log_tail")
    .collect()
)
print(alerts)
```

The query returns the two faults, each with the limit it broke and a severity score that ranks them. All the work stays
in the Polars engine.

## What you built

* A distribution with column parameters, so one object scores every row against its own baseline.
* Tail probabilities with `sf`, a tail *ranking* with `log_sf`, and a threshold in reading units with `isf`.
* A single lazy query that includes the statistics.

## Where to next

* Explore interactively: the
    [exploration notebook](https://molab.marimo.io/github/FBruzzesi/polars-stats/blob/main/docs/notebooks/explore.py)
    is a marimo notebook of the same ideas on a small fleet that you can edit, with widgets for every method. It opens
    in molab, marimo's hosted notebooks. You do not install anything, but you must sign in to run it. To run it locally,
    download [the file](https://github.com/FBruzzesi/polars-stats/blob/main/docs/notebooks/explore.py) and run
    `uvx marimo edit --sandbox explore.py`, which installs its dependencies in an isolated environment.
* Solve a specific problem: the [How-to guides](how-to/index.md) cover deriving parameters from data, sampling,
    nulls, and porting `scipy.stats` code.
* Look something up: the [API reference](reference/index.md) has the distribution catalogue and the full method
    surface.
* Understand the design: [Why polars-stats](explanation/index.md) explains the benefits and the costs of this approach.
