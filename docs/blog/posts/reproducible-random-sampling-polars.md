---
draft: false
date: 2026-12-12
slug: reproducible-random-sampling-polars
authors: [fbruzzesi]
categories: [Usage, Plugin authors]
description: >-
  A seeded NumPy generator in Polars map_batches can return a different output on every run and engine.
  Per-row seeding makes random sampling reproducible.
---

# Same seed, same output: reproducible random sampling in Polars

After seeding a random generator, you expect the same numbers every time you run the code.
Put that generator inside a Polars query and the numbers also depend on how the engine splits the column before your
function sees it, which is something you never chose.

Say you want to test an alert rule against sensor data: take a log of true temperatures and add the error of a sensor
whose readings scatter around the true value with a standard deviation of 0.5 °C. The log holds four days at
one reading a minute, one file per day:

```python exec="yes" source="above" session="same-seed"
import numpy as np
import polars as pl

pl.Config.set_float_precision(2)  # markdown-exec: hide


def day_of_readings(day: int) -> pl.DataFrame:
    minute = np.arange(24 * 60)
    daily_cycle = 2.0 * np.sin(2 * np.pi * (minute / (24 * 60) - 0.375))
    temperature = (21.0 + 0.3 * day + daily_cycle).round(1)
    return pl.DataFrame({"day": day, "temperature": temperature})


days = [day_of_readings(day) for day in range(1, 5)]
readings = pl.concat(days, rechunk=False).lazy()  # (1)!
```

1. `rechunk=False` keeps each file as its own chunk, as a scan over several files would.

The obvious way to add the error is a NumPy generator, seeded once per run, inside a `map_batches` callback. Run it a
few times with the same seed:

```python exec="yes" source="above" session="same-seed"
def simulate(readings: pl.LazyFrame, seed: int) -> pl.DataFrame:
    rng = np.random.default_rng(seed)  # (1)!

    def add_sensor_error(temperature: pl.Series) -> pl.Series:
        error = rng.normal(scale=0.5, size=len(temperature))
        return temperature + error

    simulated = pl.col("temperature").map_batches(
        add_sensor_error,
        return_dtype=pl.Float64,
        is_elementwise=True,  # (2)!
    )
    return readings.with_columns(simulated=simulated).collect()
```

1. One generator per run. Each call to `add_sensor_error` picks up the stream where the previous call stopped.
2. The flag the [previous post](where-the-plan-stops.md) used to let the optimiser push a filter past a Python
    function. It promises that a row's result depends on that row alone.

```python exec="yes" source="above" session="same-seed" result="python"
runs = [simulate(readings, seed=42) for _ in range(8)]
print("same as the first run:", [run.equals(runs[0]) for run in runs])
```

Same seed, same data, same query, and the runs disagree. Which ones match the first changes every time this page is
built.

<!-- more -->

## Polars decides how big each batch is

`is_elementwise=True` lets Polars call the function on whatever batches suit it, on whatever threads are free. The
in-memory engine passes one chunk at a time, so the four files make four calls, and the order in which those calls
reach the generator decides which day gets which numbers. The streaming engine ignores the chunks and splits the column
by thread count: the same log arrives in four 1,440-row pieces at `POLARS_MAX_THREADS=4` and in ten 576-row pieces at
10.

Here is a 100,000-row frame in a single chunk, streamed five times at each thread count (25 times at two threads, where
a mismatch is rarer), each run compared with the in-memory result:

| `POLARS_MAX_THREADS` | Calls per query | Rows matching the in-memory result |
|---|---|---|
| 1 | 1 | 100,000 in all 5 runs |
| 2 | 2 | 100,000 in 23 of 25 runs, 0 in the other 2 |
| 4 | 4 | 50,000, 50,000, 0, 0, 50,000 |
| 8 | 8 | 37,500, 25,000, 12,500, 12,500, 25,000 |

That is Polars 2.2.0 on an Apple M5 under macOS. From two threads up, the output changes from one run to the next.

## Seeding the generator inside `map_batches`

Creating the generator inside the callback leaves no state to carry from one call to the next, so the order of the
calls no longer matters:

```python exec="yes" source="above" session="same-seed"
batch_sizes: list[int] = []


def add_sensor_error(temperature: pl.Series) -> pl.Series:
    batch_sizes.append(len(temperature))
    rng = np.random.default_rng(seed=42)  # (1)!
    return temperature + rng.normal(scale=0.5, size=len(temperature))


simulated = pl.col("temperature").map_batches(add_sensor_error, return_dtype=pl.Float64, is_elementwise=True)
query = readings.with_columns(simulated=simulated)
result = query.collect(engine="in-memory")  # (2)!
```

1. A fresh generator on every call, so every batch starts the same stream.
2. The in-memory engine calls the function once per chunk, here once per file, whatever the thread count.

```python exec="yes" source="above" session="same-seed" result="python"
error = pl.col("simulated") - pl.col("temperature")
by_day = result.group_by("day", maintain_order=True)
print("rows per call:", batch_sizes)
print(by_day.agg(first_errors=error.head(3)))
```

The output is now the same on every run, and **it is wrong**. Every call started the same stream, so all four days got
the same errors in the same order. Nothing raised a warning, and nothing in the output looks off until you compare one
day with the next. On the streaming engine the repeats follow the thread count instead of the files: at ten threads
they come every 576 rows.

You could drop `is_elementwise` instead. Both engines then pass the whole column in one call and both problems go
away, but you lose the filter pushdown that flag bought in the previous post, and the streaming engine has to gather
the full column before it can call you. Both versions break the promise the flag makes: a row's error depends on where
the row sits in its batch, or on when its batch ran, as well as on the row itself.

## A compiled plugin has the same problem

Moving the sampler into Rust changes nothing. A plugin receives Series too, and the engine still picks their length.
The first sampler in `polars-stats` did what the second version above does: it seeded a generator at the start of
each call and stepped it once per row, so every batch replayed the same stream until
[polars-stats#5](https://github.com/FBruzzesi/polars-stats/pull/5) replaced it. The plugin had no way to fix this from
inside, because Polars does not tell a plugin where its batch starts in the column.

## Seed each row from its position

The fix is to make each draw depend only on what the batching cannot change: the seed and the row's position. The
position travels into the plugin as an ordinary input column (an `int_range` over the frame), so the engine splits it
along with the parameters and every row arrives with its own index. Each row then builds its own generator from the
pair:

```rust
fn row_rng(&self, index: u64) -> Pcg64Mcg {
    let lo = splitmix64(self.root_seed ^ index.wrapping_mul(0x9E37_79B9_7F4A_7C15)); // (1)!
    let hi = splitmix64(lo);
    Pcg64Mcg::new((((hi as u128) << 64) | lo as u128) | 1) // (2)!
}
```

1. Two splitmix64 rounds spread neighbouring positions across the generator's state, so rows 41 and 42 do not get
    related streams.
2. `Pcg64Mcg` needs an odd state; the `| 1` makes sure it gets one.

No state passes from one row to the next, so the batch sizes, the thread count and the call order have nothing left to
change. Here are the same four days with [`polars-stats`](../../getting-started.md):

```python exec="yes" source="above" session="same-seed"
import polars_stats as ps

measurement = ps.Normal(mu="temperature", sigma=0.5)  # (1)!
query = readings.with_columns(simulated=measurement.sample(seed=42))
in_memory = query.collect(engine="in-memory")
streaming = query.collect(engine="streaming")
```

1. One normal distribution per row, centred on that row's true temperature.

```python exec="yes" source="above" session="same-seed" result="python"
by_day = in_memory.group_by("day", maintain_order=True)
print("engines agree:", in_memory.equals(streaming))
print(by_day.agg(first_errors=error.head(3)))
```

The two engines agree, and each day gets its own errors.

A row's generator can also keep going past its first draw.
[`samples(n, seed)`](../../reference/index.md#method-surface) takes the first `n` values from it, so
`samples(1)` matches `sample`, and asking for more draws keeps the ones you already had:

```python exec="yes" source="above" session="same-seed" result="python"
rooms = pl.DataFrame({"room": ["office", "server room"], "temperature": [21.5, 18.0]})
print(
    rooms.with_columns(
        one=measurement.sample(seed=7),
        three=measurement.samples(3, seed=7),
    )
)
```

## What "position" means

A row's position is its row number at the point in the query where `sample` runs, counted from zero. Polars does not
store it with the row, so anything that changes the frame before the sampler changes the draws. Take a small log from
two sensors that read the same two temperatures:

```python exec="yes" source="above" session="same-seed" result="python"
log = pl.DataFrame({"sensor": ["a", "a", "b", "b"], "temperature": [21.0, 21.5, 21.0, 21.5]})
draw = measurement.sample(seed=7)
print(log.with_columns(whole_frame=draw, per_sensor=draw.over("sensor")))
```

`whole_frame` numbers the rows 0 to 3, so every row gets its own draw. `per_sensor` runs the sampler once per sensor,
and positions restart at zero in each group. Sensor `b` has the same parameters as sensor `a` at the same positions,
so it gets the same draws. To give each group its own draws, sample over the whole frame, outside `over`.

Filters work the same way. Filter after sampling and the rows that survive keep their draws: the optimiser does not
move a filter below the sampler. Filter before, and the rows that survive are numbered again from zero:

```python exec="yes" source="above" session="same-seed" result="python"
is_b = pl.col("sensor") == "b"
sample_first = log.lazy().with_columns(draw=draw).filter(is_b).collect()
filter_first = log.lazy().filter(is_b).with_columns(draw=draw).collect()

print(
    pl.DataFrame(
        {
            "sample_then_filter": sample_first["draw"],
            "filter_then_sample": filter_first["draw"],
        }
    )
)
pl.Config.set_float_precision(None)  # markdown-exec: hide
```

Sampled first, sensor `b` keeps the draws it had in the full log. Filtered first, its rows sit at positions 0 and 1,
so they get the draws sensor `a` had. In every case, the same seed on the same frame gives the same output: change the
frame the sampler sees, and the output changes with it.

## What it cost

The first per-row version built a ChaCha20 generator for every row, which meant a key schedule and a keystream block
for each draw, and sampling slowed down badly. [polars-stats#7](https://github.com/FBruzzesi/polars-stats/pull/7)
switched to `Pcg64Mcg`, which takes a few integer operations to build.

Seeding every row still costs something next to one long stream. With constant parameters on one thread, here is
`sample` over 2,000,000 rows against `samples(2_000_000)` on a single row:

| Distribution | `sample`, per row (ns/draw) | `samples`, one stream (ns/draw) | Ratio |
|---|---|---|---|
| `Uniform(0, 1)` | 3.2 | 1.2 | 2.6x |
| `Normal(0, 1)` | 4.9 | 2.0 | 2.5x |
| `Gamma(2.5, 1)` | 8.4 | 6.4 | 1.3x |

The seeding adds two to three nanoseconds a draw whatever the distribution, so it weighs most where the draw itself is
cheap. Medians of 21 interleaved runs, `POLARS_MAX_THREADS=1`, `polars-stats` 0.3.0 on Polars 2.2.0, Apple M5 under
macOS.

Reproducibility won anyway. A single stream can only be split across threads by changing its numbers, and then the
split decides the output, which is the bug this post started with. Per-row streams need no coordination between
threads, and they keep the promise `is_elementwise` makes, so `sample` sits in a lazy query like any other expression.
The guarantee holds across releases too: the same seed, position and parameters give the same draws in later versions,
and any change to a draw algorithm ships as a breaking change.

If you need many draws from one distribution and one thread is enough, call `samples(n)` on a one-row frame. It walks
a single row's stream and skips the per-row seeding.

## The takeaway

A function inside a query sees whatever batches the engine hands it. Anything it carries from one call to the next,
whether a generator, a counter or a running total, ends up depending on how the column was split. Build the result
from what each call receives instead, which for sampling means the seed and the row's position.

[Sample reproducibly](../../how-to/sampling.md) covers the API, and the
[architecture notes](../../explanation/architecture.md#sampling) cover the per-row seeding in detail. The property
tests in [`tests/property/sample_test.py`](https://github.com/FBruzzesi/polars-stats/blob/main/tests/property/sample_test.py)
pin it: seeded output, `samples(1)` against `sample`, and prefix stability as `n` and the frame grow.
