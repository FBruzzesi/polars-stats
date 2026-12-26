---
icon: lucide/dices
description: >-
  Draw random variates from per-row distributions in a Polars query, with a seed that gives the same output on every
  engine, thread count and chunk layout.
---

# Sample reproducibly

Draw random variates as part of a query. The results do not depend on the engine, the thread count or how Polars chunks
the data.

## Draw one variate per row

`sample(seed)` draws from each row's own distribution:

```python exec="yes" source="above" session="sampling" result="python"
import polars as pl
import polars_stats as ps

dist = ps.Normal(mu="mu", sigma="sigma")
df = pl.DataFrame({"mu": [0.0, 10.0], "sigma": [1.0, 2.0]})

print(df.with_columns(draw=dist.sample(seed=42)))
```

## Draw several variates per row

`samples(size, seed)` returns an `Array` of width `size` per row:

```python exec="yes" source="above" session="sampling" result="python"
print(df.with_columns(draws=dist.samples(3, seed=42)))
```

For the same seed, `samples(size=1)` matches `sample` bit for bit. A larger `size` extends each row's array and does not
change the draws that are already there.

`size` has no maximum, and the whole `rows * size` result is materialised at once: a million rows at `size=10_000` needs
74.5 GiB. If the result is too large to allocate, the call raises `ComputeError`. If the allocation succeeds but the
machine does not have the memory, the OS kills the process, as it does for the equivalent `numpy` array. To prevent
this, draw in batches of rows.

## Draw without a frame

A sampler draws once per row, so a context with no rows draws nothing: `pl.select(ps.Normal().sample(seed=42))`
returns an empty frame, as `pl.select(pl.int_range(pl.len()))` does. With constant parameters, `sample_series(size,
seed)` draws `size` variates straight into a `pl.Series`:

```python exec="yes" source="above" session="sampling" result="python"
norm = ps.Normal()
print(norm.sample_series(3, seed=42))
```

These draws are bit for bit the draws that `sample(seed)` makes over a 3-row frame. Column-valued parameters need that
frame, so `sample_series` raises `TypeError` on them. To draw in a lazy query without your own frame, use a `Null`
column with one row per draw. It holds no data, so it costs no memory:

```python exec="yes" source="above" session="sampling" result="python"
size = 3
print(pl.select(pl.repeat(None, n=size, dtype=pl.Null()), eager=False).select(draw=norm.sample(seed=42)).collect())
```

## Reduce or expand the draws

To summarise per row, stay in the array:

```python exec="yes" source="above" session="sampling" result="python"
print(
    df.with_columns(draws=dist.samples(4, seed=7)).with_columns(
        mc_mean=pl.col("draws").arr.mean(),
        mc_max=pl.col("draws").arr.max(),
    )
)
```

To get one row per draw, use `explode`:

```python exec="yes" source="above" session="sampling" result="python"
print(df.with_columns(draw=dist.samples(2, seed=7)).explode("draw"))
```

## Make results reproducible

Pass an integer `seed`. The output is then deterministic across chunk layouts, thread counts, and both the in-memory and
streaming engines:

```python exec="yes" source="above" session="sampling" result="python"
lazy = pl.LazyFrame({"mu": [0.0, 10.0], "sigma": [1.0, 2.0]})
expr = ps.Normal(mu="mu", sigma="sigma").sample(seed=42)

print(lazy.with_columns(draw=expr).collect())
print(lazy.with_columns(draw=expr).collect(engine="streaming"))
```

For non-reproducible draws, omit `seed` (or pass `None`); the OS entropy then gives the seed. There is no global seed.
The `seed` argument is the only control, so you can reproduce a sampled column from the query alone.

Across operating systems and architectures, each row's random stream is the same, but the draws can differ. Most
samplers turn the stream into a draw through a transcendental function (`ln`, `exp`, `tan`), and each platform's math
library may round the last bit differently. So a seeded draw on Linux can differ from the same draw on macOS in its last
digits. In principle, a rejection sampler can then accept a different candidate. On any one platform the output repeats
bit for bit.

Draws are also reproducible **across releases**, from `0.0.1` onward. For a given seed, row position, parameters and
platform, `sample` and `samples` return the same values on every later version. A change to a draw algorithm is
therefore a breaking change. The release notes of that version will say so, and the change will not ship with an
unrelated fix.

The evaluation order has no effect. Each row derives its own generator from `(seed, row_index)`, so a row's draw depends
only on its position in the frame, and never on how Polars chunked or threaded the data.

## Related

* [Reference / Parameters and contracts](../reference/parameters-and-contracts.md#sampling): the element dtype per
    distribution, output length rules, and seed behaviour.
* [Explanation / Architecture](../explanation/architecture.md#sampling): the per-row RNG mechanics.
* [Explanation / Design notes](../explanation/design.md#sampling-derives-a-fresh-per-row-rng-from-root_seed-row_index):
    the reasons for that design, and the design that it replaced.
* [Blog / Same seed, same output](../blog/posts/reproducible-random-sampling-polars.md): why a seeded generator inside
    `map_batches` is not reproducible, and how per-row seeding corrects this.
