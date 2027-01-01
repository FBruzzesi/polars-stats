---
icon: lucide/list-checks
description: >-
  What every polars-stats distribution accepts and returns: input types and dtypes, parameter validity, sampling, and
  the null, NaN and error contract.
---

# Parameters and contracts

This page lists what every distribution accepts, what it returns, and what happens when an input is missing or invalid.
The how-to guides show what to do about it.

## Accepted inputs

Constructor parameters and value-keyed method arguments follow the same coercion rules, with one difference. A count or
integer bound rejects a `float`, while a float parameter and a method argument accept both. An `int` given to a float
parameter is read as the equal `float`, so `Normal(0, 1)` is `Normal(0.0, 1.0)`.

Any type registered as a `numbers.Real` counts as the equal `int` or the nearest `float`: a numpy integer or floating
scalar (`np.int64(3)`, `np.float32(0.5)`), or a `Fraction`. `Decimal` is not one and raises `TypeError`.

`Uniform` and `DiscreteUniform` both name their bounds `min` and `max`, but the bounds of `Uniform` are float parameters
and the bounds of `DiscreteUniform` are integer bounds.

| Input | Float parameter (`mu`, `sigma`, `loc`, `scale`, `p`, `rate`, `a`, `b`, `Uniform`'s `min` / `max`, `Triangular`'s `min` / `mode` / `max`) | Count parameter (`n`) | Integer bound (`DiscreteUniform`'s `min` / `max`) | Method argument (`x`, `q`) |
|---|---|---|---|---|
| `float` | accepted | `TypeError` | `TypeError` | accepted |
| `int` | accepted, as the equal `float` | accepted (`0` to `2**63 - 1`) | accepted (any `Int64`) | accepted |
| `bool` | `TypeError` | `TypeError` | `TypeError` | `TypeError` |
| `str` | read as `pl.col(name)` | read as `pl.col(name)` | read as `pl.col(name)` | read as `pl.col(name)` |
| `pl.Expr` | passed through | passed through | passed through | passed through |
| `pl.Series` | wrapped as `pl.lit(series)` | wrapped as `pl.lit(series)` | wrapped as `pl.lit(series)` | wrapped as `pl.lit(series)` |
| anything else | `TypeError` | `TypeError` | `TypeError` | `TypeError` |

A `str` is always a column reference, never a literal value. A Python scalar becomes `pl.lit(value)`, a length-1
scalar column that the Rust plugin broadcasts to the call's row count
(see [Architecture](../explanation/architecture.md#column-valued-parameters)).

The scalar semantics of Polars then apply. An expression whose inputs are *all* constant is a scalar column:
`df.select(Normal(0.0, 1.0).mean())` returns **one row**, `group_by().agg()` returns a scalar and not a list per group,
and a 0-row frame still returns one row. Any column-valued input sets the length instead.

`sample()` and `samples()` are the exception. They pass a per-row index as a hidden full-length input. So they are full
height for all parameters, and a 0-row frame returns no rows.

You can use a length-1 *expression* wherever you can use a column. It broadcasts and does not truncate, so
`Normal(mu=pl.col("mu").mean(), sigma=1.0).pdf("x")` is full height. Lengths that are neither equal nor 1 raise.

!!! warning "Length-1 inputs inside `over()` and `group_by().agg()` need polars 1.34"

    Before polars 1.34, polars itself mishandles a length-1 input when it evaluates the expression *inside* a partition
    context. The result depends on the distribution and method. You get a `PanicException` or, below 1.33, values in
    group order that are not scattered back to row order. Both defects are fixed upstream and need no change here.

    Nothing else is affected. `select` and `with_columns` broadcast correctly on every supported version. You can also
    aggregate first and apply the distribution to the result:

    ```python
    (
        frame.group_by("g")
        .agg(mu=pl.col("x").mean(), sigma=pl.col("x").std())
        .with_columns(p=ps.Normal(mu="mu", sigma="sigma").cdf(1.0))
    )
    ```

    You can also compute a parameter with `.over("g")` and use it in a plain `select`. The defect applies only when the
    distribution expression itself is inside `over()` or `agg()`.

A column in either position must be numeric: any `Int*` or `UInt*` width up to `Int128` / `UInt128`, `Float16` /
`Float32` / `Float64`, or `Decimal`. A `Null`-typed column counts as numeric and propagates nulls. Numeric columns
are cast to `Float64` at evaluation, so an integer column works wherever a float is expected.

The closed-form moments cast the same way before their arithmetic. An integer, `Decimal` or `Float32` column therefore
gives the moment of its `Float64` cast, as a `Float64`. The exception is a moment that returns a parameter column
unchanged (`Normal`'s `mean`, `std` and `median`, `Laplace`'s `mean` and `median`, the `median` of `Cauchy` and
`StudentsT`): it keeps the column's dtype.

The integer parameters are the exception to the cast. The count `n` and `DiscreteUniform`'s bounds must already hold
integers, of any integer dtype, because a cast from float would silently truncate. `n` widens to `UInt64` and the
bounds to `Int64`, so a `UInt64` bound *value* above `i64::MAX` raises and does not wrap. The rule looks at the dtype,
so a float column raises even when every value in it is null. A `Null`-dtype column propagates nulls like any other
parameter.

In **either position** the Rust plugin enforces that rule on every method. A `Boolean`, `String`, `Categorical`, `Enum`,
`Struct`, `Object` or temporal column raises `ComputeError`, and no row computes. The error names the column and the
dtype that the plugin received (`Object` arrives as `binary`). The plugin does not parse anything, and does not read
anything as `0` / `1`. If you mean a number, cast the column to `Float64`.

Only the exception type can vary:

* Where a closed-form moment's own polars arithmetic meets a parameter column before the plugin does (`Uniform.mean()`
  on a `String` `min`), polars raises `InvalidOperationError`.
* On polars older than 1.25, an `Object` column in either position raises `PanicException` from polars' own arrow
  export.

## Parameter validity

Values are validated at *evaluation*, not at construction, and identically for scalar and column-valued parameters.
The count parameter `n` is the exception. A Python `int` outside `[0, 2**63 - 1]` raises `ValueError` at construction,
because it is coerced to a `UInt64` literal and passed to the fast paths as a kwarg. An `n` *column* may hold any count
that its dtype can, up to `UInt64`.

| Distribution | Required | Also required |
|---|---|---|
| `Beta(a, b)` | `a > 0`, `b > 0` | both finite |
| `Cauchy(loc, scale)` | `scale > 0` | both finite |
| `Chi(dof)` | `dof > 0` | finite |
| `ChiSquared(dof)` | `dof > 0` | finite |
| `Exponential(rate)` | `rate > 0` | finite |
| `Gamma(shape, rate)` | `shape > 0`, `rate > 0` | both finite |
| `Gumbel(loc, scale)` | `scale > 0` | both finite |
| `InverseGamma(shape, scale)` | `shape > 0`, `scale > 0` | both finite |
| `Laplace(loc, scale)` | `scale > 0` | both finite |
| `LogNormal(mu, sigma)` | `sigma > 0` | both finite |
| `Normal(mu, sigma)` | `sigma > 0` | both finite |
| `Pareto(scale, shape)` | `scale > 0`, `shape > 0` | both finite |
| `StudentsT(dof, loc, scale)` | `dof > 0`, `scale > 0` | all finite: `dof = inf` is `Normal(loc, scale)`, not a `StudentsT` |
| `Triangular(min, mode, max)` | `max > min`, `min <= mode <= max` | all finite, `max - min` finite |
| `Uniform(min, max)` | `max > min` | `max - min` finite |
| `Weibull(shape, scale)` | `shape > 0`, `scale > 0` | both finite |
| `Bernoulli(p)` | `0 <= p <= 1` | |
| `Binomial(n, p)` | `n >= 0`, `0 <= p <= 1` | `n` integral |
| `DiscreteUniform(min, max)` | `min <= max`, both inclusive | `max - min + 1` fits `Int64` |
| `Geometric(p)` | `0 < p <= 1` | `p = 0` rejected, unlike `Bernoulli` |
| `NegativeBinomial(r, p)` | `r > 0`, `0 < p <= 1` | both finite; `sample` / `samples` also need `r (1 - p) / p <= 1.844e19` |
| `Poisson(rate)` | `rate > 0` | finite; `sample` / `samples` also need `rate <= 1.844e19` |

A violation raises `ComputeError` and fails the whole evaluation. The check runs over each parameter column before any
row computes. So an invalid value raises even on a row whose other parameter is null, or whose evaluation point is null
or `NaN`. See [nulls, NaNs and errors](#nulls-nans-and-errors) below.

## Sampling

`sample(seed)` returns one variate per row; `samples(size, seed)` returns `Array(inner=<element dtype>, shape=size)`.
Both arguments are checked at call time. A `size <= 0` raises `ValueError`, and so does a `seed` outside `[0, 2**63)`. A
`seed` or `size` that is not an `int` or a numpy integer raises `TypeError`, `bool` included.

The seed crosses FFI as a pickled kwarg that Rust decodes as `i64`, one bit less than the `u64` that it is read into. So
polars' own `Expr.sample` accepts some seeds that this library refuses.

`size` has no maximum. A call allocates `rows * size` elements at the start. It raises `ComputeError` if that product
does not fit a `usize`, or if the allocator refuses the allocation. When the request reaches the allocator, the message
names the size, the row count and the byte count. A `size` too large for the plugin's kwargs decoder raises before that,
with a generic message. If the allocator accepts a request that the machine cannot back, the OS kills the process, and
there is no exception to catch.

`sample_series(size, seed)` returns `size` variates as a `pl.Series` named `"sample"`, bit-identical to `sample(seed)`
over a `size`-row frame. It takes constant parameters only: a column-valued one, `pl.lit(...)` included, raises
`TypeError`. Its `size` may be `0`, which gives an empty Series. A negative `size` raises `ValueError`.

The element dtype depends on the distribution and is not normalised to `Float64`:

| Distribution | Sample dtype |
|---|---|
| `Bernoulli` | `Boolean` |
| `Binomial`, `Geometric`, `NegativeBinomial`, `Poisson` | `UInt64` |
| `DiscreteUniform` | `Int64` |
| `Beta`, `Cauchy`, `Chi`, `ChiSquared`, `Exponential`, `Gamma`, `Gumbel`, `InverseGamma`, `Laplace`, `LogNormal`, `Normal`, `Pareto`, `StudentsT`, `Triangular`, `Uniform`, `Weibull` | `Float64` |

| Aspect | Behaviour |
|---|---|
| Output length | the surrounding context: frame length under `select` / `with_columns`, partition length under `over` / `group_by`; a context with no rows, `pl.select(...)` included, draws nothing |
| `seed=<int>` | deterministic on one platform across chunking, thread count, and engine (in-memory or streaming); [between platforms](../how-to/sampling.md#make-results-reproducible) draws can differ |
| `seed=None` | non-reproducible by design (OS entropy), resolved once per call |
| Output name | `"sample"` / `"samples"` when every parameter is a scalar, otherwise the first parameter expression's root name |
| `samples(1, seed)` | bit-identical to `sample(seed)`; growing `size` extends each row's array without changing existing draws |
| Null parameter on a row | `sample` yields `null`; `samples` yields a `null` array, not an array of nulls |

## Nulls, NaNs and errors

**`null` is only for missing inputs; an invalid parameter raises**: if a bad parameter gave a silent
null, you could not tell it from a missing input, and it would propagate wrong answers downstream.

The rows are in order of precedence. For each row of data, the first case that applies decides the result. So a raise
outranks a null, and a null parameter outranks a `NaN` evaluation point. "Present" means non-null.

| Situation | When detected | Behaviour |
|---|---|---|
| Wrong parameter *type* (a `list`, a `float` for a count or integer bound, a `bool`) | Python `__init__` | `TypeError`, no query runs |
| Non-numeric column in either position (`Boolean`, `String`, `Categorical`, `Enum`, `Struct`, `Object`, temporal) | Rust evaluation | `ComputeError` naming the column and its dtype, no row computes; polars' `InvalidOperationError` where a closed-form moment's arithmetic meets a parameter column first (see [Accepted inputs](#accepted-inputs)) |
| Invalid *present* parameter value: outside its domain, `NaN`, `+inf` or `-inf`, as a scalar or on any column row | Rust evaluation | `ComputeError`, fails the whole evaluation, never silently nulls, whatever else is on the row: a null sibling parameter, a null or `NaN` evaluation point |
| The same, on a **0-row** frame | Rust evaluation | A *constant* parameterisation still raises; a parameter *column* returns an empty result (see below) |
| `confidence` outside `[0, 1]` or `NaN` in `interval` | Python call for a number, Rust evaluation for a column | `ValueError` for a number; `ComputeError` for a column, fails the whole evaluation, whatever else is on the row. `1` maps to `(ppf(0), isf(0))`, the bounds of `support()`, though a point mass can give its one point (`Geometric(1.0)` gives `(1, 1)`); `0` maps to `(ppf(0.5), isf(0.5))` |
| `rows * size` in `samples` too large to address or allocate | Rust evaluation | `ComputeError`, fails the whole evaluation (see [Sampling](#sampling)) |
| `null` parameter on a row | per row | `null` on that row, on every method and at every evaluation point, `NaN` and off-support included (see below); a null struct, not a struct of nulls, with `as_struct=True` |
| `null` value, quantile or `confidence` argument on a row | per row | `null` on that row, or a null struct with `as_struct=True` |
| A moment the distribution does not have (`Cauchy.mean()`, `variance()`, `std()`; `StudentsT`'s at `dof <= 1`) | per row | `null` on every valid row; an invalid parameter on the row still raises |
| A moment whose integral diverges (`Pareto.mean()` and `InverseGamma.mean()` at `shape <= 1`, `variance()` / `std()` at `shape <= 2`; `StudentsT.variance()` / `std()` at `1 < dof <= 2`) | per row | `+inf`, as scipy returns; a `null` is reserved for a moment with no value at all |
| `NaN` value or quantile argument on a row | per row | `NaN` on that row, `ppf` / `isf` included (matches scipy) |
| `q` outside `[0, 1]` in `ppf` / `isf` | per row | `null`, guaranteed for every distribution and both parameter regimes (pinned by `tests/property/ppf_domain_test.py`). `q` exactly `0` or `1` is in range and maps to a support bound |
| `x` outside the support (e.g. `pdf` below a `Uniform`'s `min`) | per row | `0.0` (matches scipy) |
| `pmf(3.5)` for a discrete distribution | per row | `0.0` (matches scipy) |
| Deep-tail underflow (`sf` of a 60-sigma event) | per row | `0.0`; `log_sf` keeps resolution where it has a stable form, see [Numerical accuracy](../explanation/accuracy.md) |

**A `null` parameter nulls the answer, on the support and off it**: a missing parameter gives a missing answer, as
`null * 0` is `null` in polars. No off-support constant outranks it. On a row whose `p` is null,
`Bernoulli(p="p").pmf(2)` is `null` and not `0.0`, and so is `Exponential(rate="rate").cdf(-1)`.

The same rule applies to each bound of `Uniform`, although one bound can be enough to give the answer. On a row whose
`min` is null and whose `max` is `1.0`, `pdf(5.0)` and `cdf(5.0)` are both `null`, and so is every method at `0.5`. If
either bound is null, both inverses are null at every quantile, in range and out.

**`log_likelihood` aggregates, so one row with a null parameter nulls its whole group**: without that row, the sum would
be partial and could compare as better than the full one. A row whose value is null is dropped, null parameter or not.
A group with no values gives `null`, not `0.0`. A `NaN` value gives `NaN`. A value outside the support gives `-inf`, one
with an infinite density gives `inf`, and the two together give `NaN`.

**On a 0-row frame, a constant parameterisation is still checked and a parameter column is not**: a Python scalar and
a length-1 expression (`pl.lit(5.0)`, `pl.col("x").min()`) are one parameterisation, validated once per call before any
row is read. So `Uniform(5.0, 2.0)` and `Uniform(pl.lit(5.0), pl.lit(2.0))` both raise on an empty frame. A parameter
column is validated over its values, and an empty column has none, so `Uniform(pl.col("lo"), pl.col("hi"))` returns an
empty result. This applies to a value that the strict cast refuses (`Binomial(n=pl.lit(-5))`) and to a value outside its
domain.

The same once-per-call check runs before the value column's dtype gate. So when both are invalid, a constant
parameterisation reports the parameter and a parameter column reports the value column. `interval` checks a `confidence`
column first, so it reports that column in both cases.

`Cauchy` and `StudentsT` (at `dof <= 1`) are the distributions with a moment that has no value. `Pareto`,
`InverseGamma` and `StudentsT` (at `1 < dof <= 2`) are the ones with a moment that diverges on part of the parameter
range. Every other distribution has finite moments wherever its parameters are valid. The reasons for the two answers
are in [Design notes](../explanation/design.md#moments-that-are-undefined-return-null-divergent-ones-return-inf).

## Fit

[`fit`](index.md#fit) takes one numeric column, with the dtype rule of [Accepted inputs](#accepted-inputs).
`DiscreteUniform.fit` needs an integer dtype. It drops nulls. `Binomial.fit` also takes [`n`](#the-n-of-binomialfit). For
each group, the first case that applies decides the result:

| Situation | Behaviour |
|---|---|
| An `n` of `Binomial` that is negative, not of an integer dtype, or not constant within the group | `ComputeError`, fails the whole evaluation |
| A value outside the support, or an infinite value | `ComputeError`, fails the whole evaluation |
| A `NaN` | `NaN` in every estimated field; the `n` of `Binomial` and a fixed parameter stay |
| No estimate that the constructor accepts | null in every field, or `ComputeError` with `strict=True` (off by default, unlike in `cast`) |
| Any other group | the estimates |

With `diagnostics=True`, `n_obs` is never null: it is `0` for a group that is empty or all null. `log_likelihood` is `NaN`
beside a `NaN`, and null in a group with no estimate, never `0.0`.

These groups have no estimate:

* a group that is empty or all null;
* a constant group, for every continuous distribution except `Chi`, `ChiSquared` and `Exponential`, and for
    `NegativeBinomial`;
* a group of zeros, for `Exponential` and `Poisson`;
* a group that holds a `0`, for `Beta`, `Chi`, `ChiSquared`, `Gamma`, `InverseGamma`, `LogNormal` and `Weibull`, or a
    `1`, for `Beta`: the value does not raise, but its logarithm, or that of `1 - x`, is not finite;
* a group whose variance (dividing by its size) is at most its mean, for `NegativeBinomial`: the likelihood rises towards
    its limit, a `Poisson` distribution;
* a group in which one value makes up at least half of the values, for `Cauchy`, or more than half, for `StudentsT`;
* a group of two values, for `Cauchy` and `StudentsT`;
* a group whose likelihood has no local maximum, or none as likely as a normal distribution, for `StudentsT`: see
    [the reference](index.md#fit-studentst-and-triangular);
* a group whose `scale` would be within the rounding of `loc`, for `Cauchy` and `StudentsT`, as where several values
    differ from each other only by rounding;
* a group with `n = 0`, for `Binomial`;
* a group whose estimate, or a step towards it such as the variance, overflows or underflows `Float64`;
* a group whose width overflows `Int64`, for `DiscreteUniform`.

`fit` reads its input more than once, except for `Cauchy`, `Gumbel`, `NegativeBinomial`, `StudentsT`, `Triangular` and
`Weibull` without `diagnostics=True`, and without a fixed `scale` (`Gumbel`), `r` (`NegativeBinomial`) or `shape`
(`Weibull`). Polars can draw an unseeded random expression, such as `pl.col("x").sample(10)`, again at each read. The
fields then describe different samples, or `fit` raises. Give the expression a seed, or put it in a column first.

### A fixed parameter in `fit`

A [fixed parameter](index.md#fix-a-parameter) is checked when you call `fit`, not when Polars runs the query. It must be
a real number (an integer for `DiscreteUniform`), or `fit` raises `TypeError`. A number that the constructor refuses
raises `ValueError`.

**The support follows the fixed value.** A value below a fixed `scale` of `Pareto`, or past a fixed bound of `Uniform` or
`DiscreteUniform`, raises `ComputeError`.

**A group has no estimate only where the likelihood has no maximum beside the fixed value**, so a constant group or a
single value is often enough. These groups have none, besides those that are empty and those whose estimate, or a step
towards it, leaves `Float64`:

* a group in which every value equals the fixed `mu` of `Normal`, `loc` of `Laplace` or `Gumbel`, `scale` of `Pareto` or
    `Weibull`, or bound of `Uniform`, or in which every `ln(x)` equals the fixed `mu` of `LogNormal`;
* a group that holds a `0`, for `InverseGamma` and `LogNormal`, and for `Gamma` and `Weibull` unless the fixed `shape` is
    `1`. At `1` both are an `Exponential`, which needs one value above `0`;
* a group that holds a `0` or a `1`, for `Beta`. Beside `a=1` a `0` is valid, and beside `b=1` a `1`, but the group needs
    another value too;
* a group of zeros, and every group beside `p=1`, for `NegativeBinomial` with a fixed `p`;
* a group in which one value makes up at least `dof / (dof + 1)` of the values, for `StudentsT` with a fixed `dof`. Where
    `loc` is fixed too, only the values equal to it count. `Cauchy` with a fixed `loc` has this rule at `dof = 1`.
    Without a fixed `loc`, values that differ from each other only by rounding can count as one;
* a group whose width overflows `Int64`, for `DiscreteUniform`.

### The `n` of `Binomial.fit`

`n` is a count parameter, with the rules of [Accepted inputs](#accepted-inputs): one integer for every group, or a column
or expression with the `n` of each group. Polars does not split a `pl.Series` by group, so use one in `select` only.

A row where the value or `n` is null is dropped whole: its value is not compared with `n`, and its `n` can differ from
that of the group. `n_obs` does not count it. A negative `n` or a wrong dtype raises on such a row too. To fit a part of
the rows, filter both inputs.

`n` must be constant within a group, because the result has one `n`. Where each row has its own `n`, the estimate of a
common `p` is the sum of the values divided by the sum of `n`, over the rows where neither is null:

```python
x, n = pl.col("x"), pl.col("n")
p = x.filter(n.is_not_null()).sum() / n.filter(x.is_not_null()).sum()
```

## Related

* [Handle nulls and errors](../how-to/nulls-and-errors.md): what to do about each of these cases.
* [Design notes](../explanation/design.md#invalid-parameters-raise-they-never-silently-null): why it raises.
