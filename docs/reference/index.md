---
icon: lucide/book-open
description: >-
  API reference for polars-stats: the distribution catalogue, the method surface shared by every distribution, type
  guards and compatibility.
---

# API reference

Technical description of the machinery. The generated docstrings live on two pages, [Continuous](continuous.md) and
[Discrete](discrete.md); the input types, dtypes, and error contracts are in
[Parameters and contracts](parameters-and-contracts.md).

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

Each class names its parameters after the distribution's conventional parameters. `Normal` and `LogNormal` default to
`mu=0.0, sigma=1.0`, and `Gumbel`, `Laplace` and `StudentsT` to `loc=0.0, scale=1.0`; the others have no defaults.
Parameter values are validated at evaluation, not at construction.

## Method surface

Every distribution exposes the same surface, defined on the base classes. Value-keyed methods take a scalar, a column
name (`str`), or a `pl.Expr`; argument-free statistics take none. All return a `pl.Expr`, except `sample_series`,
which returns a `pl.Series`, and `interval` and `support`, which return a tuple of two `pl.Expr`, or one struct
`pl.Expr` with `as_struct=True`.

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
| `mean()` | yes | yes | `E[X]` |
| `variance()` / `std()` | yes | yes | variance and its square root |
| `median()` | yes | yes | `ppf(0.5)`, or a closed form when available |
| `entropy()` | yes | yes | differential / Shannon entropy, in nats |
| `support(*, as_struct=False)` | yes | yes | the support's bounds as two `Float64` expressions, `inf` on an unbounded side |
| `sample(seed=None)` | yes | yes | one variate per row |
| `samples(size, seed=None)` | yes | yes | a width-`size` `Array` per row |
| `sample_series(size, seed=None)` | yes | yes | `size` variates as a `pl.Series`, constant parameters only |

Every value-keyed method runs in Rust (a native `statrs` binding or a hand-written stable form); `median` is
`ppf(0.5)` unless a closed form exists, and `std` is `sqrt(variance)` unless a form with a wider representable range
does. `interval` is `(ppf(tail), isf(tail))` with `tail = (1 - confidence) / 2`, two expressions named
`interval_lower` and `interval_upper`.

With `as_struct=True`, `interval` and `support` return one struct named after the method, with fields `lower` and
`upper`. Several confidence levels then fit in one call, where the fixed names of the pairs would clash:
`with_columns(ci50=dist.interval(0.5, as_struct=True), ci95=dist.interval(0.95, as_struct=True))`.

Use `support` to check that a value is possible, and `interval` to check that it is likely: `support()` is the whole
range the distribution can take, `interval(confidence)` the part of it holding `confidence` of the mass.

Argument-free statistics return one value per row of parameters: with column-valued parameters, `mean()` yields the
mean of a different distribution on every row. A moment the distribution does not have is **null**, one whose
integral diverges is **`+inf`**, and both still raise on an invalid parameter; see
[Parameters and contracts](parameters-and-contracts.md#nulls-nans-and-errors).

## Type guards

Two module-level guards say which kind a distribution is, for code that accepts either and has to pick between
`pmf` and `pdf`. Both narrow the argument's type, so the branch body needs no cast.

::: polars_stats.is_discrete

::: polars_stats.is_continuous

## Compatibility

| Dimension | Values |
|---|---|
| Python | 3.10 to 3.14 (per `requires-python`), single abi3 wheel |
| Polars | `>=1.15` (the `pyo3-polars` ABI floor) |
| OS | wheels for Linux x86_64/aarch64, macOS arm64/x86_64, Windows x86_64 |
| Runtime dependencies | `polars` only |
