---
icon: lucide/arrow-right-left
description: >-
  Port scipy.stats code to Polars expressions: method names, parameterisation differences such as scale and rate, per-
  row parameters and per-group fits.
---

# Migrate from scipy.stats

Use this page to port `scipy.stats` code that runs against Polars data. The method names are almost the same. Most
errors come from the parameters.

The build of this page runs the `polars-stats` snippets. It does not run the `scipy` snippets, which are for comparison.

## Translate the method names

| `scipy.stats` | `polars-stats` | Note |
|---|---|---|
| `pdf(x)` / `pmf(k)` | `pdf(x)` / `pmf(k)` | same |
| `logpdf` / `logpmf` | `log_pdf` / `log_pmf` | underscore |
| `cdf` / `logcdf` | `cdf` / `log_cdf` | underscore |
| `sf` / `logsf` | `sf` / `log_sf` | underscore |
| `ppf` / `isf` | `ppf` / `isf` | same |
| `interval(confidence)` | `interval(confidence)` | two `Float64` expressions, `interval_lower` and `interval_upper`; unpack with `*`, or pass `as_struct=True` for one struct |
| `mean()` / `median()` / `std()` | `mean()` / `median()` / `std()` | same |
| `var()` | `variance()` | renamed |
| `entropy()` | `entropy()` | same, in nats |
| `support()` | `support()` | two `Float64` expressions, `support_lower` and `support_upper`; unpack with `*`, or pass `as_struct=True` for one struct |
| `rvs(size=n, random_state=s)` | `sample_series(n, seed=s)`, or per row `sample(seed=s)` / `samples(n, seed=s)` | `sample_series` takes constant parameters only; see [Sample reproducibly](sampling.md) |
| `fit(data)` | [`fit(x)`](../reference/index.md#fit) | one struct per group; see [Port a per-group fit](#port-a-per-group-fit) |
| `nnlf(theta, data)` | `log_likelihood(x)` | **opposite sign**: `nnlf` is the negative log-likelihood; one value per group. At the estimate, `fit(x, diagnostics=True)` returns it too |
| `moment`, `stats`, `expect` | none | see [what is missing](#what-has-no-equivalent) |

## Translate the parameters

`scipy` sets parameters through `loc` / `scale` shims; `polars-stats` uses each distribution's conventional parameters.
Some parameters do not have the same value in both, so check this table:

| `scipy.stats` | `polars-stats` | Watch out |
|---|---|---|
| `norm(loc=mu, scale=sigma)` | `Normal(mu=mu, sigma=sigma)` | same meaning |
| `lognorm(s=sigma, scale=exp(mu))` | `LogNormal(mu=mu, sigma=sigma)` | `scale` is `exp(mu)`, not `mu` |
| `expon(scale=1 / rate)` | `Exponential(rate=rate)` | **inverted**: `scale` is `1 / rate` |
| `gamma(a=shape, scale=1 / rate)` | `Gamma(shape=shape, rate=rate)` | **`a` is the shape** and `scale` is `1 / rate`, as for `expon` |
| `chi(df)` | `Chi(dof=df)` | **`df` is `dof`**; it is the square root of `ChiSquared(dof)` |
| `chi2(df)` | `ChiSquared(dof=df)` | **`df` is `dof`**; it is `Gamma(shape=dof / 2, rate=1 / 2)` |
| `invgamma(a=shape, scale=scale)` | `InverseGamma(shape=shape, scale=scale)` | **`a` is the shape**; `scale` multiplies the variate, unlike `Gamma`'s `rate` |
| `uniform(loc=min, scale=max - min)` | `Uniform(min=min, max=max)` | **`scale` is the width**, not the upper bound |
| `triang(c, loc=loc, scale=scale)` | `Triangular(min=loc, mode=loc + c * scale, max=loc + scale)` | **`c` is the mode's fraction of the width**; the mode is passed as a point |
| `beta(a, b)` | `Beta(a=a, b=b)` | same meaning |
| `cauchy(loc=loc, scale=scale)` | `Cauchy(loc=loc, scale=scale)` | same meaning; see the undefined-moment row below |
| `laplace(loc=loc, scale=scale)` | `Laplace(loc=loc, scale=scale)` | same meaning |
| `gumbel_r(loc=loc, scale=scale)` | `Gumbel(loc=loc, scale=scale)` | same meaning; `gumbel_l(loc, scale)` has no class: it is `-X` for `X ~ Gumbel(loc=-loc, scale=scale)` |
| `t(df, loc=loc, scale=scale)` | `StudentsT(dof=df, loc=loc, scale=scale)` | **`df` is `dof`**; the moments `scipy` returns as `nan` at `df <= 1` are `null` here |
| `pareto(b=shape, scale=scale)` | `Pareto(scale=scale, shape=shape)` | **`b` is the shape**, and the argument order is `(scale, shape)`: pass both by keyword |
| `weibull_min(c=shape, scale=scale)` | `Weibull(shape=shape, scale=scale)` | **`c` is the shape**; `weibull_max` and `exponweib` have no counterpart |
| `bernoulli(p)` | `Bernoulli(p=p)` | same meaning |
| `binom(n, p)` | `Binomial(n=n, p=p)` | same meaning |
| `geom(p)` | `Geometric(p=p)` | same meaning; `p = 0` raises here, `scipy` allows it |
| `nbinom(n, p)` | `NegativeBinomial(r=n, p=p)` | **`n` is `r`**, the number of successes; both count failures, not trials. `p = 0` raises here, and `entropy` raises `NotImplementedError` |
| `poisson(mu)` | `Poisson(rate=mu)` | **`mu` is the `rate`** λ, named as in `Exponential` and `Gamma`; `mu = 0` raises here, `scipy` allows it |
| `randint(low=min, high=max + 1)` | `DiscreteUniform(min=min, max=max)` | **`high` is exclusive, `max` is inclusive**: pass `max = high - 1` |

There are two more differences:

* **No `loc` / `scale` shifting**: `scipy` lets you shift and scale any distribution (`expon(loc=5, scale=2)`).
    `polars-stats` does not, so shift the values yourself: `Exponential(rate=0.5).cdf(pl.col("x") - 5.0)`.
* **Counts and integer bounds are strict**: `scipy.stats.binom(10.0, 0.3)` is fine; `ps.Binomial(n=10.0, p=0.3)` raises
    `TypeError`. Write `n=10`. The bounds of `DiscreteUniform` also need an `int`. A float parameter accepts an `int`, so
    `ps.Normal(0, 1)` works.

## Port a whole-column evaluation

Before, the code leaves Polars and comes back:

```python
import numpy as np
from scipy import stats

x = df["x"].to_numpy()
df = df.with_columns(upper_tail=pl.Series(stats.norm(loc=0.0, scale=1.0).sf(x)))
```

After, the code stays inside the expression engine:

```python exec="yes" source="above" session="migrate" result="python"
import polars as pl
import polars_stats as ps

df = pl.DataFrame({"x": [-1.0, 0.5, 2.0]})

print(df.with_columns(upper_tail=ps.Normal(mu=0.0, sigma=1.0).sf("x")))
```

## Port per-row parameters

`scipy` broadcasts parameter arrays, so both versions are vectorised. The difference is the round trip: three
`to_numpy()` calls, a `pl.Series` on the way back, and manual realignment if there is a filter between them.

```python
x = df["x"].to_numpy()
mu = df["mu"].to_numpy()
sigma = df["sigma"].to_numpy()
df = df.with_columns(density=pl.Series(stats.norm(loc=mu, scale=sigma).pdf(x)))
```

After, the code is one expression that a `LazyFrame` can plan:

```python exec="yes" source="above" session="migrate" result="python"
per_row = pl.DataFrame({"mu": [0.0, 10.0], "sigma": [1.0, 2.0], "x": [0.5, 11.2]})

print(per_row.with_columns(density=ps.Normal(mu="mu", sigma="sigma").pdf("x")))
```

## Port a per-group fit

`fit` is a classmethod that returns an expression, so the fit and the scoring stay in one query:

```python
# scipy: group, fit, score, reassemble
scored = []
for name, part in df.group_by("sensor"):
    mu, sigma = stats.norm.fit(part["reading"].to_numpy())
    scored.append(part.with_columns(tail=pl.Series(stats.norm(mu, sigma).sf(part["reading"]))))
df = pl.concat(scored)
```

```python exec="yes" source="above" session="migrate" result="python"
history = pl.DataFrame(
    {
        "sensor": ["a", "a", "a", "b", "b", "b"],
        "reading": [1.0, 1.2, 0.9, 10.0, 10.5, 9.5],
    }
)

print(
    history.with_columns(ps.Normal.fit("reading").over("sensor").alias("fit"))
    .unnest("fit")
    .with_columns(tail=ps.Normal(mu="mu", sigma="sigma").sf("reading"))
)
```

Both return the maximum-likelihood estimate, so `sigma` divides by `n`. There are three differences:

* `scipy` also estimates `loc` and `scale`, unless you fix them. To estimate the same parameters as `polars-stats`, pass
    `floc=0` for `lognorm`, `expon`, `pareto`, `gamma`, `invgamma` and `weibull_min`, and `floc=0, fscale=1` for `beta`,
    `chi2` and `chi`. `gamma` returns a scale, which is `1 / rate`. `triang` returns `c`, which is
    `(mode - min) / (max - min)`.
* `scipy`'s discrete distributions have no `fit`; the classes here do.
* `fit` has no starting values. `Binomial.fit` takes `n`, because it estimates only `p`. `n` can be a column, so groups
    with a different `n` still need only one call.

To fix a parameter, pass it by its name instead of as `f0`, `floc` or `fscale`:

| `scipy.stats` | `polars-stats` |
|---|---|
| `norm.fit(x, floc=0)` | `Normal.fit("x", mu=0)` |
| `norm.fit(x, fscale=2)` | `Normal.fit("x", sigma=2)` |
| `lognorm.fit(x, f0=0.5, floc=0)` | `LogNormal.fit("x", sigma=0.5)` |
| `lognorm.fit(x, floc=0, fscale=3)` | `LogNormal.fit("x", mu=math.log(3))` |
| `laplace.fit(x, floc=0)` | `Laplace.fit("x", loc=0)` |
| `pareto.fit(x, floc=0, fscale=3)` | `Pareto.fit("x", scale=3)` |
| `gamma.fit(x, f0=2, floc=0)` | `Gamma.fit("x", shape=2)` |
| `gamma.fit(x, floc=0, fscale=0.5)` | `Gamma.fit("x", rate=2)` |
| `invgamma.fit(x, f0=2, floc=0)` | `InverseGamma.fit("x", shape=2)` |
| `invgamma.fit(x, floc=0, fscale=2)` | `InverseGamma.fit("x", scale=2)` |
| `weibull_min.fit(x, f0=2, floc=0)` | `Weibull.fit("x", shape=2)` |
| `weibull_min.fit(x, floc=0, fscale=2)` | `Weibull.fit("x", scale=2)` |
| `gumbel_r.fit(x, floc=0)` | `Gumbel.fit("x", loc=0)` |
| `gumbel_r.fit(x, fscale=2)` | `Gumbel.fit("x", scale=2)` |
| `beta.fit(x, f0=2, floc=0, fscale=1)` | `Beta.fit("x", a=2)` |
| `beta.fit(x, f1=3, floc=0, fscale=1)` | `Beta.fit("x", b=3)` |
| `cauchy.fit(x, floc=0)` | `Cauchy.fit("x", loc=0)` |
| `t.fit(x, f0=4)` | `StudentsT.fit("x", dof=4)` |
| `t.fit(x, f0=4, floc=0)` | `StudentsT.fit("x", dof=4, loc=0)` |

`gamma.fit(x, f0=1, floc=0)` refuses a sample that holds a `0`. `Gamma.fit("x", shape=1)` accepts it, and gives the
estimate of `Exponential.fit`. [The reference](../reference/index.md#fix-a-parameter) lists every parameter that can be
fixed.

## Behaviour differences to expect

| | `scipy.stats` | `polars-stats` |
|---|---|---|
| Missing data | no null type; `nan` in, `nan` out | `null` in, `null` out, and `NaN` in, `NaN` out |
| Invalid parameter (`scale=-1`) | returns `nan` silently | raises `ComputeError` and fails the query |
| `interval` with a `nan` confidence | `(nan, nan)` | raises, as it does outside `[0, 1]` in both libraries |
| Undefined moment (`cauchy.mean()`) | `nan` | `null`, which a downstream `.mean()` / `.sum()` / `.drop_nulls()` absorbs silently |
| Divergent moment (`pareto(b=1).mean()`) | `inf` | `inf`, the same |
| Return type | NumPy array | `pl.Expr` |
| Randomness | `random_state` / global NumPy state | per-call `seed` only, no global state |
| Accuracy | reference implementation | matched to `1e-12` absolute in the parity suite, relaxed to `1e-9` / `1e-6` for erf-based and search-based `ppf` methods |
| `DiscreteUniform.median()` | `randint.median()` is `ppf(0.5)`, a support point | the midpoint `(min + max) / 2`, which for an even support size is not a support point |
| Discrete `ppf(0)` / `isf(1)` | the point below the support, `a - 1` (`geom.ppf(0)` is `0`, `binom.ppf(0)` is `-1`); continuous families answer the support bound | the smallest support point for every family (`Geometric.ppf(0)` is `1`), the value `ppf(q)` gives for every `q > 0` |
| `Uniform` / `Triangular` `support()` upper bound | `loc + scale` with `scale = max - min`, which can round one ulp off `max` (`15.219999999999999` for `min = 6.2`, `max = 15.22`) | `max` itself |
| Upper bound of `interval(c)` | `ppf((1 + c) / 2)`, which is the support's upper bound once `(1 + c) / 2` rounds to `1`: `norm.interval(1 - 2**-53)` is `(-8.29, inf)` | `isf((1 - c) / 2)`, the same quantile solved against the tail: `Normal().interval(1 - 2**-53)` is `(-8.29, 8.29)`; see [Numerical accuracy](../explanation/accuracy.md) for the families whose `isf` forms the complement |
| Discrete `ppf` / `isf` / `interval` exactly on a cdf step | `geom(0.3).ppf(0.51)` is `2`, the answer for the decimal `0.51`; `randint(1, 21).interval(0.9)` is `(1, 19)` | `3` and `(1, 20)`, the answers for the stored doubles; on a step the two can differ by one support point, see [Numerical accuracy](../explanation/accuracy.md#structural) |

## What has no equivalent

* `fit(data, method="MM")` and other estimators: compute them as Polars expressions.
* `moment(n)`, `stats(moments=...)`, `expect(...)`: not implemented.
* `loc` / `scale` shifting of arbitrary distributions: shift the input instead.
* Distributions outside the [catalogue](../reference/index.md#catalogue), which is short but growing.
* Multivariate distributions, `rv_histogram`, and hypothesis tests: out of scope.

Where a distribution or method is missing, use `scipy`. The two libraries work together in one project.
