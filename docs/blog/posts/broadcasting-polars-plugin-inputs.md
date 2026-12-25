---
draft: false
date: 2026-12-23
slug: broadcasting-polars-plugin-inputs
authors: [fbruzzesi]
categories: [Plugin authors]
description: >-
  Pass a literal or an aggregation to a Polars plugin and it can repeat one row's result down the whole frame, with no
  error. Why it happens, how to fix it in Rust, and how to test for it.
---

# Right height, wrong values: broadcasting in Polars plugins

In the first release of `polars-stats`, these two expressions gave different answers:

```python
ps.Normal(mu="baseline", sigma=1.0).cdf("temperature")
ps.Normal(mu="baseline", sigma=pl.lit(1.0)).cdf("temperature")
```

They ask the same question: how likely is a reading at or below this one, given the sensor's baseline? Here are both on
the in-memory engine, over 1,000 readings from 20.00 to 29.99 °C with a baseline of 25 °C:

| `sigma` | Rows | Distinct values | Result at 29.99 °C |
|---|---|---|---|
| `1.0` | 1,000 | 1,000 | 0.9999997 |
| `pl.lit(1.0)` | 1,000 | 1 | 0.0000003 |

The second expression computed only the first row, the coldest reading, and repeated its result down the whole frame.
The height was right, the dtype was right, and nothing raised.

The plugin had received two Series of length 1,000 and one of length 1. Polars does not promise to stretch the short one
to match, and the helper the plugin used to walk its inputs stops at the shortest. Any plugin with more than one input
can have this bug.

<!-- more -->

## One row out of a thousand

You don't need Rust to see it. Take a log of temperatures and an alert limit shared by every row, and compute how far
each reading is above the limit. `map_batches` receives its inputs as a list of Series, as a plugin does:

```python exec="yes" source="above" session="broadcasting"
import polars as pl


def subtract(inputs: list[pl.Series]) -> pl.Series:
    temperature, limit = inputs
    pairs = zip(temperature, limit)  # (1)!
    differences = [reading - threshold for reading, threshold in pairs]
    return pl.Series(differences, dtype=pl.Float64)


def excess(limit: pl.Expr) -> pl.Expr:
    return pl.map_batches(
        [pl.col("temperature"), limit],
        subtract,
        return_dtype=pl.Float64,
        is_elementwise=True,  # (2)!
    )


temperatures = [20.0 + i / 100 for i in range(1_000)]  # (3)!
readings = pl.DataFrame({"temperature": temperatures})
```

1. `zip` stops at the shorter of its two inputs.
2. Promises that each row's result depends on that row alone, so Polars may call the function batch by batch.
3. A thousand different readings, from 20.00 to 29.99 °C.

```python exec="yes" source="above" session="broadcasting" result="python"
print(readings.lazy().select(excess=excess(pl.lit(25.0))).collect(engine="in-memory"))
```

`limit` arrived as a Series of length 1, `zip` stopped after one pair, and 999 rows are gone.

## Four outcomes from one expression

Missing rows are easy to notice, but not every outcome is that visible. Here is the same expression on both engines,
under `select` and `with_columns`, on a tiny frame and on the full one:

```python exec="yes" source="above" session="broadcasting"
def outcome(frame: pl.DataFrame, engine: str, verb: str) -> str:
    run_verb = getattr(frame.lazy(), verb)  # (1)!
    query = run_verb(excess=excess(pl.lit(25.0)))
    try:
        result = query.collect(engine=engine)["excess"]
    except pl.exceptions.PolarsError:
        return "raises"
    return f"{len(result)} row(s), {result.n_unique()} distinct"  # (2)!
```

1. `frame.lazy().select` or `frame.lazy().with_columns`.
2. Every reading is different, so a correct result has as many distinct values as the frame has rows.

```python exec="yes" source="above" session="broadcasting" result="python"
for frame in (readings.head(4), readings):
    print(f"{frame.height} readings")
    for engine in ("in-memory", "streaming"):
        for verb in ("select", "with_columns"):
            print(f"  {engine:<10} {verb:<13} {outcome(frame, engine, verb)}")
```

On the full frame:

* **In-memory `select`**: one row comes back.
* **In-memory `with_columns`**: the query raises, because one row does not fit a frame of a thousand. Of the four, only
  this one tells you something is wrong.
* **Streaming `select`**: one row comes back per batch. The engine splits the column by thread count, so the height
  depends on the machine.
* **Streaming `with_columns`**: every row comes back, with the wrong values. Each batch produces a single value, and
  the engine repeats it over the batch.

Like the opening example, that last result has the right height and the right dtype, and nothing raises.

On four readings, the streaming engine gets everything right. With at least four threads, it hands the function one
reading at a time, so a length-1 limit is as long as the column. A unit test on a handful of rows passes there and
fails on the in-memory engine. This bug got past the `polars-stats` tests that way.

## The compiled version

Back to `polars-stats`. The plugin behind `Normal.cdf` takes three inputs (the value, `mu` and `sigma`), and passed them
to `try_ternary_elementwise`, the helper Polars provides for walking three columns together. It zips them too. This is
what that plugin returns, called on its own over 1,000 rows split into one or two chunks. With `sigma=pl.lit(1.0)`, a
literal:

| Engine | Verb | One chunk | Two chunks |
|---|---|---|---|
| in-memory | `select` | 1 row | 2 rows |
| in-memory | `with_columns` | raises | 1,000 rows, 2 distinct |
| streaming | `select` | 4 rows | 4 rows |
| streaming | `with_columns` | 1,000 rows, 4 distinct | 1,000 rows, 4 distinct |

With `sigma=pl.col("x").max()`, an aggregation:

| Engine | Verb | One chunk | Two chunks |
|---|---|---|---|
| in-memory | `select` | 1 row | panics |
| in-memory | `with_columns` | raises | panics |
| streaming | `select` | correct | correct |
| streaming | `with_columns` | correct | correct |

That is `polars-stats` 0.0.1 on Polars 2.2.0 with `POLARS_MAX_THREADS=4`.

With a literal, the in-memory engine calls the plugin once per chunk, and each call returns one row: two chunks, two
rows. With an aggregation, it passes the whole two-chunk column in a single call.

The streaming engine stretches `pl.col("x").max()` to the batch length before calling the plugin, but passes a literal
through at length 1. The in-memory engine stretches neither. Testing with one kind of length-1 input tells you little
about the other.

The panic comes from the step before the zip, where the helper lines up the chunks of its inputs. From
`align_chunks_ternary` in `polars-core`:

```rust
if a.chunks.len() == 1 && b.chunks.len() == 1 && c.chunks.len() == 1 {
    return (Cow::Borrowed(a), Cow::Borrowed(b), Cow::Borrowed(c)); // (1)!
}

assert!(
    a.len() == b.len() && b.len() == c.len(),
    "expected arrays of the same length"
);
```

1. Three single-chunk inputs return here, before the lengths are compared.

If every input is a single chunk, the function returns before the assert and the zip truncates. If any input has more
than one, the assert fires. Whether you hear about the mistake depends on how the frame was built: one file or
several, rechunked or not.

The opening example returned 1,000 rows because of one more step. `Normal.cdf` wraps the plugin in a `when/then` that
handles null and NaN, and that expression broadcasts. On the in-memory engine and a single-chunk frame, the plugin's one
row was spread over the whole frame, under either verb.

## Padding the inputs in Python

That release already had a defence. A Python scalar never reached the plugin at length 1, because the constructor
expanded it to the height of the frame:

```python
pl.repeat(value, n=pl.len())
```

That is why `sigma=1.0` worked in the opening example. `pl.lit(1.0)` did not, and neither did `pl.col("sigma").max()` or
`.first()`. Those are expressions the caller wrote, and Python cannot tell how long an expression will be until the
query runs. Checking for literals would catch `pl.lit` and miss the other two.

The plugin does know the lengths, because it holds the data.

## Align the inputs in Rust

The pull request
[Broadcast length-1 plugin inputs instead of silently truncating the result](https://github.com/FBruzzesi/polars-stats/pull/58)
moved the job there. Every plugin function with more than one input starts by aligning them. A compact version you can
copy:

```rust
use polars::prelude::arity::binary_elementwise_values;
use polars::prelude::*;
use pyo3_polars::derive::polars_expr;

fn align_inputs(inputs: &[Series]) -> PolarsResult<Vec<Series>> {
    let mut lengths = inputs.iter().map(|s| s.len());
    let len = lengths.find(|&n| n != 1).unwrap_or(1); // (1)!
    inputs
        .iter()
        .map(|s| match s.len() {
            n if n == len => Ok(s.clone()), // (2)!
            1 => Ok(s.new_from_index(0, len)), // (3)!
            n => polars_bail!(ShapeMismatch: "expected length 1 or {len}, got {n}"),
        })
        .collect()
}

#[polars_expr(output_type=Float64)]
fn excess(inputs: &[Series]) -> PolarsResult<Series> {
    let inputs = align_inputs(inputs)?; // (4)!
    let temperature = inputs[0].cast(&DataType::Float64)?;
    let limit = inputs[1].cast(&DataType::Float64)?;
    let out: Float64Chunked = binary_elementwise_values(
        temperature.f64()?,
        limit.f64()?,
        |reading, threshold| reading - threshold,
    );
    Ok(out.into_series())
}
```

1. The first length that is not 1 sets the row count.
2. Cloning a `Series` bumps a reference count and copies no data.
3. Repeats the single value (index 0) `len` times.
4. From here on, every input has the same length, so the zip has nothing to cut.

Besides a column next to a literal, it has to handle three cases:

* **Every input has length 1**: the result has length 1 too, and Polars broadcasts it against the other columns, as it
  does for any scalar expression.
* **The frame is empty**: the column has length 0 and the literal has length 1, and the result must be empty. Taking
  the longest input as the row count gets this wrong, which is why the code looks for a length other than 1.
* **The lengths are 3 and 2**: no broadcast makes sense, so it raises.

It works on lengths, so a literal, a `.max()` and a one-row column are all the same case.

Here is the public API after the fix, with an aggregation for `mu` next to a full-length `sigma`:

```python exec="yes" source="above" session="broadcasting"
import polars_stats as ps

hottest = ps.Normal(
    mu=pl.col("temperature").max(),  # (1)!
    sigma=0.1 * pl.col("temperature"),  # (2)!
)
query = readings.lazy().select("temperature", p=hottest.cdf("temperature"))
in_memory = query.collect(engine="in-memory")
streaming = query.collect(engine="streaming")
```

1. Length 1: the hottest reading, shared by every row.
2. Full length: one spread per row.

```python exec="yes" source="above" session="broadcasting" result="python"
print("engines agree:", in_memory.equals(streaming))
print(in_memory.tail(3))
```

Never broadcast a row index. The [previous post](reproducible-random-sampling-polars.md)
seeds each draw from the row's position. Stretch a length-1 index over the frame and every row sits at position 0, so
every row gets the same draw. `align_inputs` only sees lengths, so it can't tell an index from a parameter. The caller
has to build the index at full length.

## Test it so that it can fail

The test compares a length-1 input with the same value written out in full. Run it on both engines, on a frame with
many more rows than you have threads, and with more than one chunk.

```python exec="yes" source="above" session="broadcasting"
from collections.abc import Callable

halves = [readings.head(500), readings.tail(500)]
two_chunks = pl.concat(halves, rechunk=False).lazy()  # (1)!


def check(name: str, call: Callable[[pl.Expr], pl.Expr]) -> None:
    for short in (pl.lit(25.0), pl.col("temperature").max()):  # (2)!
        full = pl.repeat(short, n=pl.len())  # (3)!
        for engine in ("in-memory", "streaming"):
            got = two_chunks.select(call(short)).collect(engine=engine)
            want = two_chunks.select(call(full)).collect(engine=engine)
            verdict = "pass" if got.equals(want) else "FAIL"
            print(f"{name:<11} {engine:<10} {verdict}  {short}")


def normal_cdf(mu: pl.Expr) -> pl.Expr:
    return ps.Normal(mu=mu, sigma=0.1 * pl.col("temperature")).cdf("temperature")
```

1. `rechunk=False` keeps the two halves as separate chunks.
2. The two kinds of length-1 input: a literal and an aggregation.
3. The same value, written out once per row.

```python exec="yes" source="above" session="broadcasting" result="python"
check("excess", excess)
check("Normal.cdf", normal_cdf)
```

The unfixed function passes one combination of the four: the aggregation on the streaming engine. Run only that one
and you would ship the bug.

Compare values as well as heights. A plugin that broadcasts its result instead of its inputs has the right height and
one value repeated all the way down.

In `polars-stats`,
[`broadcast_test.py`](https://github.com/FBruzzesi/polars-stats/blob/main/tests/distributions/broadcast_test.py) makes
this comparison on 4,096 rows for the value methods and samplers of every distribution, with a separate test for a
multi-chunk frame, and CI runs the whole suite once per engine. A new distribution that skips the alignment fails
there.

## The takeaway

If you write a plugin with more than one input, the length of each input is part of its contract. I asked about this in
a Polars issue, [What is the input-length contract for elementwise UDFs and expression plugins?][input-length], and a
Polars collaborator answered that broadcasting is up to the plugin. They also said that the difference between the
engines looks like a bug, and so does the exception under `with_columns`, so the outcomes above may change.

Either way, align the inputs in the first line of the function, before anything zips them, and test with a literal and
an aggregation on both engines.

The [architecture notes](../../explanation/architecture.md#column-valued-parameters) describe how `polars-stats`
handles constant parameters, including the shortcut that skips the expansion when all of them have length 1, and
[Use column-valued parameters](../../how-to/column-parameters.md) shows what you can pass.

[input-length]: https://github.com/pola-rs/polars/issues/28918
