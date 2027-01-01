---
icon: lucide/book-open
description: >-
  API reference for polars-stats: the distribution catalogue, the method surface shared by every distribution, type
  guards and compatibility.
---

# API reference

The generated docstrings are on two pages, [Continuous](continuous.md) and [Discrete](discrete.md). The input types,
dtypes, and error contracts are in [Parameters and contracts](parameters-and-contracts.md).

For worked examples, see the [tutorial](../tutorial.md) and the [How-to guides](../how-to/index.md).

## Catalogue

| Distribution | Kind | Parameters | scipy equivalent |
|---|---|---|---|
| `Beta(a, b)` | continuous | `a > 0`, `b > 0` | `beta(a, b)` |
| `Cauchy(loc, scale)` | continuous | `scale > 0` | `cauchy(loc=loc, scale=scale)`; its undefined moments are `null` here, `nan` there |
| `Chi(dof)` | continuous | `dof > 0` | `chi(df=dof)` |
| `ChiSquared(dof)` | continuous | `dof > 0` | `chi2(df=dof)` |
| `Exponential(rate)` | continuous | `rate > 0` | `expon(scale=1 / rate)` |
| `Gamma(shape, rate)` | continuous | `shape > 0`, `rate > 0` | `gamma(a=shape, scale=1 / rate)` |
| `Gumbel(loc, scale)` | continuous | `scale > 0` | `gumbel_r(loc=loc, scale=scale)` |
| `InverseGamma(shape, scale)` | continuous | `shape > 0`, `scale > 0` | `invgamma(a=shape, scale=scale)`; the divergent moments are `+inf` in both |
| `Laplace(loc, scale)` | continuous | `scale > 0` | `laplace(loc=loc, scale=scale)` |
| `LogNormal(mu, sigma)` | continuous | `sigma > 0` | `lognorm(s=sigma, scale=exp(mu))` |
| `Normal(mu, sigma)` | continuous | `sigma > 0` | `norm(loc=mu, scale=sigma)` |
| `Pareto(scale, shape)` | continuous | `scale > 0`, `shape > 0` | `pareto(b=shape, scale=scale)`; the divergent moments are `+inf` in both |
| `StudentsT(dof, loc, scale)` | continuous | `dof > 0`, `scale > 0` | `t(df=dof, loc=loc, scale=scale)`; the moments it has no value for are `null` here, `nan` there |
| `Triangular(min, mode, max)` | continuous | `max > min`, `min <= mode <= max` | `triang(c=(mode - min) / (max - min), loc=min, scale=max - min)` |
| `Uniform(min, max)` | continuous | `max > min` | `uniform(loc=min, scale=max - min)` |
| `Weibull(shape, scale)` | continuous | `shape > 0`, `scale > 0` | `weibull_min(c=shape, scale=scale)` |
| `Bernoulli(p)` | discrete | `0 <= p <= 1` | `bernoulli(p)` |
| `Binomial(n, p)` | discrete | `n >= 0`, `0 <= p <= 1` | `binom(n, p)` |
| `DiscreteUniform(min, max)` | discrete | `min <= max`, both inclusive | `randint(low=min, high=max + 1)`; **`max` is inclusive** |
| `Geometric(p)` | discrete | `0 < p <= 1` | `geom(p)` |
| `NegativeBinomial(r, p)` | discrete | `r > 0`, `0 < p <= 1` | `nbinom(n=r, p=p)`; counts failures, `r` need not be an integer; `entropy` raises |
| `Poisson(rate)` | discrete | `rate > 0` | `poisson(mu=rate)`; `mu = 0` is a point mass there and raises here |

Each class uses the conventional parameter names of its distribution. `Normal` and `LogNormal` default to
`mu=0.0, sigma=1.0`, and `Gumbel`, `Laplace` and `StudentsT` to `loc=0.0, scale=1.0`; the others have no defaults.
Parameter values are validated at evaluation, not at construction.

## Method surface

Every distribution has the same methods, defined on the base classes. Value-keyed methods take a scalar, a column name
(`str`), or a `pl.Expr`; argument-free statistics take none. All methods return a `pl.Expr`, with these exceptions:

* `sample_series` returns a `pl.Series`.
* `interval` and `support` return a tuple of two `pl.Expr`, or one struct `pl.Expr` with `as_struct=True`.

| Method | Continuous | Discrete | Meaning |
|---|---|---|---|
| `pdf(x)` | yes | no | probability density |
| `log_pdf(x)` | yes | no | log density |
| `pmf(x)` | no | yes | probability mass |
| `log_pmf(x)` | no | yes | log mass |
| `cdf(x)` | yes | yes | `P(X <= x)` |
| `sf(x)` | yes | yes | survival, `P(X > x)`, accurate in the upper tail |
| `ppf(q)` | yes | yes | inverse cdf, `q` in `[0, 1]` |
| `isf(q)` | yes | yes | inverse survival, the `x` with `sf(x) = q` |
| `interval(confidence, *, as_struct=False)` | yes | yes | `(lower, upper)`, the equal-tailed interval holding `confidence` of the mass, or at least that much for a discrete distribution |
| `log_cdf(x)` | yes | yes | log cdf |
| `log_sf(x)` | yes | yes | log survival |
| `log_likelihood(x)` | yes | yes | sum of `log_pdf(x)` or `log_pmf(x)` over a sample, one value per group |
| `mean()` | yes | yes | `E[X]` |
| `variance()` / `std()` | yes | yes | variance and its square root |
| `median()` | yes | yes | `ppf(0.5)`, or a closed form when available |
| `entropy()` | yes | yes | differential / Shannon entropy, in nats |
| `support(*, as_struct=False)` | yes | yes | the support's bounds as two `Float64` expressions, `inf` on an unbounded side |
| `sample(seed=None)` | yes | yes | one variate per row |
| `samples(size, seed=None)` | yes | yes | a width-`size` `Array` per row |
| `sample_series(size, seed=None)` | yes | yes | `size` variates as a `pl.Series`, constant parameters only |

Every value-keyed method runs in Rust. `median` is `ppf(0.5)` unless a closed form exists. `std` is `sqrt(variance)`
unless a different form has a wider representable range. `interval` is `(ppf(tail), isf(tail))` with
`tail = (1 - confidence) / 2`, two expressions named `interval_lower` and `interval_upper`.

`log_likelihood` is the only method in this table that aggregates: it gives one value per group in `group_by().agg()`
and `over()`, and one row in `select`. To choose between two distributions with it, see
[Compare two distributions](../how-to/column-parameters.md#compare-two-distributions).

With `as_struct=True`, `interval` and `support` return one struct named after the method, with fields `lower` and
`upper`. You can then put several confidence levels in one call, where the fixed names of the pairs would clash:
`with_columns(ci50=dist.interval(0.5, as_struct=True), ci95=dist.interval(0.95, as_struct=True))`.

Use `support` to check that a value is possible, and `interval` to check that it is likely. `support()` is the whole
range of the distribution, and `interval(confidence)` is the part of it that holds `confidence` of the mass.

Argument-free statistics return one value per row of parameters. With column-valued parameters, `mean()` gives the mean
of a different distribution on every row. A moment that the distribution does not have is **null**, and a moment whose
integral diverges is **`+inf`**. Both still raise on an invalid parameter; see
[Parameters and contracts](parameters-and-contracts.md#nulls-nans-and-errors).

## Fit

`fit(value, *, strict=False, diagnostics=False)` is a classmethod that returns the maximum-likelihood estimate of a
sample, as one `Struct` `pl.Expr` with a field per constructor parameter. It is an aggregation: one struct per group in
`group_by().agg()` and `over()`, and one row in `select`. Every distribution has it:

| Distribution | Estimate |
|---|---|
| `Beta` | `a` and `b` solve `digamma(a) - digamma(a + b) = mean(ln(x))` and `digamma(b) - digamma(a + b) = mean(ln(1 - x))` |
| `Cauchy` | `loc` and `scale` solve `mean(w (x - loc)) = 0` and `mean(w) = 1`, with `w = 2 scale**2 / (scale**2 + (x - loc)**2)` |
| `Chi` | `dof` solves `digamma(dof / 2) = mean(ln(x**2 / 2))` |
| `ChiSquared` | `dof` solves `digamma(dof / 2) = mean(ln(x / 2))` |
| `Exponential` | `rate = 1 / mean` |
| `Gamma` | `shape` solves `ln(shape) - digamma(shape) = ln(mean) - mean(ln(x))`, and `rate = shape / mean` |
| `Gumbel` | `scale` solves `scale = mean(x) - sum(x w) / sum(w)` with `w = exp(-x / scale)`, and `loc = -scale ln(mean(w))` |
| `InverseGamma` | the `Gamma` estimate of `1 / x`, whose `rate` is the `scale` |
| `Laplace` | `loc` is the median, `scale` the mean absolute deviation from it |
| `LogNormal` | `mu` and `sigma` are the mean and the `ddof=0` standard deviation of `ln(x)` |
| `Normal` | `mu` and `sigma` are the mean and the `ddof=0` standard deviation |
| `Pareto` | `scale` is the minimum, `shape = 1 / mean(ln(x / scale))` |
| `StudentsT` | `dof`, `loc` and `scale` at the best local maximum of the likelihood; see [below](#fit-studentst-and-triangular) |
| `Triangular` | `min`, `mode` and `max` at the maximum of the likelihood; see [below](#fit-studentst-and-triangular) |
| `Uniform` | `min` and `max` of the sample |
| `Weibull` | the `Gumbel` estimate of `-ln(x)`: `shape = 1 / scale` and `scale = exp(-loc)` |
| `Bernoulli` | `p` is the mean |
| `Binomial` | `p = mean / n`; `fit(value, n)` takes `n`, an integer or a column that is constant within each group, and returns it as a field |
| `DiscreteUniform` | `min` and `max` of the sample, as `Int64` |
| `Geometric` | `p = 1 / mean` |
| `NegativeBinomial` | `r` solves `mean(digamma(x + r)) - digamma(r) = ln(1 + mean / r)`, and `p = r / (r + mean)` |
| `Poisson` | `rate` is the mean |

Where there is no closed form, `fit` solves for the estimate numerically: it takes no starting value and no tolerance.
For `Cauchy`, `Gumbel`, `NegativeBinomial`, `StudentsT`, `Triangular` and `Weibull`, every step of the solve reads the
whole group again. These cost more than the others on a query with many small groups. `Triangular` also takes
longer than in proportion to the size of a group.

The struct has the name of its input, and an input of several columns, such as a selector, gives one struct each. What
happens to nulls, `NaN` and a group with no estimate is in
[Parameters and contracts](parameters-and-contracts.md#fit).

With `diagnostics=True`, two fields follow the parameters:

* `n_obs`, as `UInt32`: the number of values that `fit` read. Nulls are not counted, and a `NaN` is;
* `log_likelihood`, as `Float64`: the sum of `log_pdf` or `log_pmf` over those values at the estimate.

They are what an information criterion needs to
[compare two distributions](../how-to/column-parameters.md#compare-two-distributions). To score parameters that do not
come from a `fit`, use the method `log_likelihood`. On older Polars versions the keyword costs one plugin call per group,
which is slow on many small groups.

### Fix a parameter

To estimate one parameter where you know the other, pass the known one by its name: `Normal.fit("x", mu=0.0)`. The
result keeps one field per parameter, and the fixed one comes back as given. It is one Python or NumPy number for every
group, not a column. A value that the constructor refuses raises `ValueError` when you call `fit`, and so does fixing
every parameter.

| Distribution | Fixed | Estimate of the other |
|---|---|---|
| `Beta` | `a` | solves `digamma(b) - digamma(a + b) = mean(ln(1 - x))` |
| `Beta` | `b` | solves `digamma(a) - digamma(a + b) = mean(ln(x))` |
| `Cauchy` | `loc` | solves `mean(d**2 / (d**2 + scale**2)) = 1 / 2`, with `d = x - loc` |
| `Gamma` | `shape` | `rate = shape / mean` |
| `Gamma` | `rate` | solves `digamma(shape) = mean(ln(x)) + ln(rate)` |
| `Gumbel` | `loc` | solves `scale = mean(d * (1 - exp(-d / scale)))`, with `d = x - loc` |
| `Gumbel` | `scale` | `loc = -scale ln(mean(exp(-x / scale)))` |
| `InverseGamma` | `shape` | `scale = shape / mean(1 / x)` |
| `InverseGamma` | `scale` | solves `digamma(shape) = ln(scale) - mean(ln(x))` |
| `Laplace` | `loc` | `scale = mean(abs(x - loc))` |
| `Laplace` | `scale` | `loc` is the median |
| `LogNormal` | `mu` or `sigma` | the `Normal` estimate on `ln(x)` |
| `Normal` | `mu` | `sigma = sqrt(mean((x - mu)**2))` |
| `Normal` | `sigma` | `mu` is the mean |
| `Pareto` | `scale` | `shape = 1 / mean(ln(x / scale))` |
| `Pareto` | `shape` | `scale` is the minimum |
| `StudentsT` | `dof`, at least `1` | `loc` and `scale`, at the maximum of the likelihood |
| `StudentsT` | `dof` and `loc` | solves `mean(d**2 / (d**2 + dof * scale**2)) = 1 / (dof + 1)`, with `d = x - loc` |
| `Uniform` | `min` or `max` | the other bound is that of the sample |
| `Weibull` | `shape` | `scale = mean(x**shape)**(1 / shape)` |
| `Weibull` | `scale` | solves `1 / shape = mean((y**shape - 1) * ln(y))`, with `y = x / scale` |
| `DiscreteUniform` | `min` or `max` | the other bound is that of the sample |
| `NegativeBinomial` | `r` | `p = r / (r + mean)` |
| `NegativeBinomial` | `p` | solves `mean(digamma(x + r)) - digamma(r) = -ln(p)` |

**These parameters cannot be fixed**: the `scale` of `Cauchy` and `StudentsT`, the `loc` of `StudentsT` without its
`dof`, a `dof` below `1` without `loc`, and those of `Triangular`. With the first and the third, the likelihood can have
several maxima.

A fixed bound changes the support, and a fixed parameter changes which groups have an estimate: see
[Parameters and contracts](parameters-and-contracts.md#a-fixed-parameter-in-fit). To fix the `n` of `Binomial`, which
can be a column, pass the `n` that its `fit` requires.

### Fit `StudentsT` and `Triangular`

**The likelihood of `StudentsT` has no global maximum**: with `loc` on one value of the sample and a small enough `dof`,
it grows without bound as `scale` goes to `0`. `fit` compares these candidates and returns the most likely one:

* every local maximum with `dof >= 1`;
* the first local maximum that it meets when `dof` falls from `1`;
* the limit `dof = inf`, which is a normal distribution. Where this one is the best, the group has no estimate. This is
    common on data that looks normal, and [`Normal.fit`](#fit) has the estimate there.

The normal limit is a candidate only where the kurtosis of the group is at most 3. A group without any candidate has no
estimate either: its likelihood rises all the way as `dof` falls. This happens mostly in groups of 5 to 7 values.

**The `mode` of `Triangular` is always a value of the sample**, and it can equal `min` or `max`. Where two modes are
equally likely, as can happen on a symmetric sample, `fit` returns the lower one.

## Type guards

Two module-level guards tell you if a distribution is discrete or continuous. Use them in code that accepts both and
must choose between `pmf` and `pdf`. Both narrow the argument's type, so the branch body needs no cast.

::: polars_stats.is_discrete

::: polars_stats.is_continuous

## Compatibility

| Dimension | Values |
|---|---|
| Python | 3.10 to 3.14 (per `requires-python`), single abi3 wheel |
| Polars | `>=1.15` (the `pyo3-polars` ABI floor) |
| OS | wheels for Linux x86_64/aarch64, macOS arm64/x86_64, Windows x86_64 |
| Runtime dependencies | `polars` only |
