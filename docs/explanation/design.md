---
icon: lucide/lightbulb
description: >-
  The reasoning behind polars-stats' design decisions, from passing column-valued parameters as plugin inputs to
  deriving a per-row RNG for sampling.
---

# Design notes

This page gives the reasons for the choices in [Architecture](architecture.md), and the questions that are still open.
To learn what the code does, read [Architecture](architecture.md).

## Decisions taken

### Column-valued parameters travel in `inputs`, not `kwargs`

Polars plugins receive `inputs: &[Series]` (lazy, evaluated with the query) and `kwargs` (static, pickled when the
expression is built). If every parameter went in `kwargs`, no parameter could be a column, and column-valued parameters
are the main feature of this library. So a column-valued parameter always travels in `inputs`, as
`(value, param_1, ..., param_k)`. `kwargs` carries what cannot be a column: a sampler's `seed` and `size`.

Constant parameters may travel in `kwargs` too. When *every* parameter is a Python scalar, the samplers and the
value-keyed methods (`pdf`, `cdf`, `ppf`, ...) call a `_scalar` twin of their plugin. The twin takes the parameters from
`kwargs`. This is safe because one column-valued parameter is enough to select the general plugin, so a column never
goes into `kwargs`. The moments have no such twin: they send constants as length-1 `inputs`
(see [Constant parameters validate once, not per row](#constant-parameters-validate-once-not-per-row)).

### One Rust file per distribution, one plugin function per method that needs Rust

There were three options:

1. one function per `(distribution, method)`;
2. one function per method with an internal `DistKind` enum dispatch and a row-level `match`;
3. Rust only where a Polars expression cannot express the method, Python otherwise.

The library uses **1 and 3**. Rust gets the RNG, the special functions (`erf`, log-gamma, the regularized incomplete
beta or gamma), and anything with no elementary closed form. A Rust binding for arithmetic that Polars does natively
gives no accuracy or speed gain. It adds code to compile, a plugin name to keep literal, and a path to keep in parity
with its fast-path twin.

A method that Polars can express does not always stay in Python. The second test is **whether every row reaches the
validator**. A `pl.Expr` cannot raise per row, so a method that must reject an invalid parameterisation needs the
validating plugin to run on the invalid row. From polars 1.44, a `when` / `then` / `otherwise` **arm** is masked to null
on the rows it does not select. A validator that is only inside an arm never sees those rows, and the method silently
returns a value ([pola-rs/polars#29005](https://github.com/pola-rs/polars/issues/29005)). The **condition** is not
masked, and an expression with no branch has nothing to mask.

So a closed form stays in Python when it reads its validated parameter unconditionally, or names it in a `when(...)`
condition. It moves to Rust when it reads the parameter only inside an arm. A method that branches on the evaluation
value always does that.

Every distribution follows the rule in this table:

| Method | In Rust? | Notes |
|---|---|---|
| `sample` / `samples` | **always** | Not derivable in Python. Usually `statrs`' own `Distribution::sample`. |
| parameter validation | **always** | One validation-only round-trip per distribution, since a bare `pl.Expr` cannot raise per row. |
| `pdf` / `pmf`, `cdf` | **always** | A Rust body: an elementary closed form, or one over a special function from `src/maths/` or `statrs`. Branching on the value puts the validator inside an arm, so these cannot stay in Polars. |
| `ppf` | **always** | A closed form for most families, over `erfc_inv` for `Normal` and `LogNormal`. `Gamma`'s (which `InverseGamma` reads at `scale / x` and `Chi` at `x^2 / 2`), `StudentsT`'s and `Beta`'s are a bracketed Newton iteration on their log tails, and `Binomial`'s, `Poisson`'s and `NegativeBinomial`'s a bounded search over the support. Which one sets the parity tolerance. All are Rust bodies, for the same arm-masking reason. |
| `log_pdf` / `log_pmf` | **always** | Its own Rust body: `pdf(x).log()` would underflow. |
| `sf` | **always** | Its own Rust body: `1 - cdf` loses the upper tail. |
| `log_cdf` / `log_sf` | **always** | `statrs` exposes neither; each is its own Rust body. See [Contributing > Numerical stability](../contributing.md#numerical-stability). |
| `mean`, `variance`, `entropy` | Polars if closed-form | `n * p`, `loc`, `1 / rate`, `log(4 * pi * scale)`. Rust only where there is no closed form: a support sum, a gamma function (`Weibull`'s `mean`, `variance`, `std`, `Chi`'s `mean` and `variance`), or log-gamma plus digamma (`Beta`, `Chi`, `Gamma`, `ChiSquared`, `InverseGamma`, and `StudentsT`'s standard entropy, to which Polars adds `log(scale)`), or a division of one parameter by another (`Gamma`, `InverseGamma`, `NegativeBinomial` and `Pareto`'s `mean`, `variance`, `std`, through `mod.rs::moment`), which polars rounds differently when one is a scalar ([Accuracy](accuracy.md#structural)). `NegativeBinomial` has neither a closed form nor an affordable sum (`O(sd)` terms per row), so its `entropy` raises `NotImplementedError`. |
| `median` | override the default | The base default is `ppf(0.5)`. Overridden only where a closed form exists. |
| `std` | override the default | The base default `variance().sqrt()` saturates long before the answer does. Polars where the formula is closed-form, Rust where it needs a special function (`Weibull`) or divides one parameter by another (`Gamma`, `InverseGamma`, `NegativeBinomial`, `Pareto`). |
| `isf` | **always** | Solved against `q` itself: `ppf(1 - q)` saturates long before the answer does and, formed in polars, meets the quantile column ahead of the Rust dtype gate. It is value-keyed, so it carries the same arm-masking constraint as `ppf`. |

### Expose the conventional parameterisation, document the scipy mapping

A distribution takes its conventional parameters, which are also the parameters that `statrs` takes. The library never
adds an alias with the scipy name. `Exponential` takes `rate`, not scipy's `scale = 1 / rate`, and gains nothing if it
accepts both. An alias must be coerced, validated, tested on both fast paths, and explained in the docs.

Where the two conventions differ, the docs mention the difference in **exactly three places**: the class docstring, the
catalogue row in the [API reference](../reference/index.md#catalogue), and
[How-to / Migrate from scipy.stats](../how-to/migrate-from-scipy.md). Use a different
*convention*, and not only a different spelling, only where scipy's convention causes user errors. Give the reason in
the docstring.

### Sampling derives a fresh per-row RNG from `(root_seed, row_index)`

Every sampler needs one property: each row has a deterministic, independent stream that depends only on
`(root_seed, row_index)`, never on the position within a chunk. The output is then the same however Polars chunks or
threads the input, so `sample` is elementwise.

The generator is `Pcg64Mcg` (`rand_pcg`). It is cheap to construct (no key schedule) and has good statistical quality.
Its output is stable across releases and platforms, so each row's random stream is the same everywhere. Seeded draws
repeat bit for bit on one platform; [Sample reproducibly](../how-to/sampling.md#make-results-reproducible) covers the
cross-platform case. The root seed is resolved once per call (`SysRng` when `seed=None`). Each row then derives its own
generator from `(root_seed, row_index)`.

An earlier design advanced a single `ChaCha20Rng` once per row in iteration order. That coupled rows across chunks, so
the output depended on the order and was not streaming-safe. One `ChaCha20Rng` per row corrects this, but it made
sampling markedly slower (a key schedule plus a keystream block per draw). A one-shot hash-to-uniform would be cheaper
still. It is not the foundation because it serves only distributions that need a single uniform per draw.

### Constant parameters take a sampler fast path

`sample` has a second plugin, `<name>_sample_scalar`, for calls where every parameter is a Python scalar. The general
sampler is built for column-valued parameters. With constant parameters it does work that it does not need: it
broadcasts each scalar to a full-length column, sends it across FFI, checks the whole column, and rebuilds the
distribution per row. For a cheap draw (uniform is one multiply-add), that fixed work costs more than the draw.

The fast path passes the constant parameters in `kwargs`, validates and builds the distribution once, and sends only the
row index as an input. It uses the same `(root_seed, row_index)` seeding and the same draw, so its output is
byte-identical to the per-row path for any seed. A property test (`test_sample_scalar_fast_path_matches_per_row`) pins
that contract. The fast path does less work per row and has a lower peak memory (no constant columns). Reproducibility
and the chunk- and thread-invariance guarantees do not change.

The value-keyed methods have the same kind of twin, `<name>_<method>_scalar`.
[The first section](#column-valued-parameters-travel-in-inputs-not-kwargs) states when constants may travel in `kwargs`.

### Constant parameters validate once, not per row

The moments (`mean`, `variance`, `std`, `entropy`) and `support` do not build a distribution; they compute a Polars
expression. They still send their *validation* through a small Rust plugin (`normal_sigma`, `uniform_range`,
`bernoulli_proba`, `binomial_params`, `lognormal_sigma`, `exponential_rate`, `geometric_p`, `beta_params`,
`cauchy_scale`, `gumbel_scale`, `laplace_scale`, `pareto_shape`, `weibull_scale`, `poisson_rate`, `chisquared_dof`,
`studentst_scale`, `triangular_max`, `chi_dof`, `gamma_params`, `inversegamma_params`, `negativebinomial_params`). An
invalid parameterisation then raises the same `ComputeError` as the sampler and the value-keyed methods, and never gives
a meaningless moment (see "Invalid parameters raise"). With column parameters, the plugin checks each whole parameter
column once, before it builds any row.

When all parameters are scalars, the same plugin runs on length-1 `pl.lit` inputs, so its elementwise closure runs once.
A `pl.when(...)` validity gate then returns the validated quantity. In these cases there is no gate, because the moment
is the output of its own plugin, which validates inside:

* the `entropy` of `Beta`, `Binomial`, `Chi`, `ChiSquared`, `Gamma`, `InverseGamma` and `Poisson`;
* the `mean` / `variance` / `std` of `Gamma`, `InverseGamma`, `NegativeBinomial`, `Pareto` and `Weibull`;
* the `mean` / `variance` of `Chi` (whose `std` is the root of its `variance`).

Nothing in the expression is longer than one row, so the moment is a *scalar* column, and polars broadcasts it where it
meets a longer one. Only the standalone height differs (`df.select(Normal(0.0, 1.0).variance())` is one row). This needs
no new plugin and no kwargs, only the existing validators on fewer rows. The two spellings can disagree in the last bit;
see [Numerical accuracy](accuracy.md#structural).

This is the constant-parameter fast path of the sampler, applied to validation. The check stays in Rust and the raise
contract does not change (`moment_test.py` and the `*_scalar` validation tests pin it). For a constant, "per row" and
"once" are the same check.

The value-keyed methods do the same, but they select the path by *length*, not by expression kind. A Python scalar
travels in `kwargs`. `pl.lit(0.3)` and `pl.col("x").min()` arrive as ordinary length-1 inputs, and polars knows their
length only after the aggregate has run. When every parameter is length 1, the driver casts and checks those length-1
columns, builds once, and maps the method body over the value column. It never expands the parameters to full height and
never validates them again per row. This changes two things for the caller: the result on a 0-row frame, and which of
two simultaneous errors is reported. Both are in
[Parameters and contracts](../reference/parameters-and-contracts.md#nulls-nans-and-errors).

### `samples` draws each row's array in one native call

The multi-draw loop does not use `sample_iter`. That method advances a single stream in row order, which couples rows
across chunks and breaks the invariance that per-row seeding gives. `samples` uses one stream *per row*: the `size`
draws of row `i` are consecutive values from the `(root_seed, i)` stream, the same stream that gives `sample` its single
draw. The global row position is the key of the stream, so the output stays chunk-invariant. The per-row stream also
makes `samples(size=1)` equal `sample` bit for bit, and makes `samples` prefix-stable in `size` (property tests pin
both). Any stream shared across rows is still rejected.

`samples` is a single native plugin call that fills the whole `Array(inner, size)` column in one pass. It replaced a
construction of `size` separate `sample` calls joined by `concat_arr`.

### Binomial and Poisson sampling use `rand_distr`, not `statrs`

`statrs` (still true on 0.19) implements `Distribution<u64> for Binomial` as `(0..n).fold(...)`, one uniform draw per
trial. A sampled row then costs `n` RNG draws, 10,000 uniforms at `n = 10_000`, and the sampler is `O(n)`. It was faster
than scipy only for small `n`. The binomial sampler therefore draws from `rand_distr::Binomial` (inversion for small
`n*p`, BTPE otherwise, both `O(1)`-amortised), which keeps the sampling time flat in `n`. The crate itself computes the
value-keyed methods (`pmf`, `cdf`, `ppf`, ...) and `entropy`.

The Poisson sampler draws from `rand_distr::Poisson` for accuracy, and is no slower for it. The two tie at `rate = 4.5`,
where both use Knuth's method, and `rand_distr` is 2.5x to 3.5x faster from `rate = 20`.

`statrs`' rejection sampler accepts a candidate `k` by comparing against `k ln(rate) - ln(k!)` less `rate`. These terms
have the size of `rate ln(rate)` and cancel to a number of order `ln(rate)`. The comparison is off by `5.5e-3` in the
log at `rate = 1e12`, and by more than a factor of `e` from `1e15`, where it accepts its logistic proposal outright.
That proposal has the mean and variance of the Poisson, so the draws look right on both. Its excess kurtosis is
different: `1.0` at `rate = 1e16`, where a Poisson's is `1e-16`.

`rand_distr` uses Knuth's product of uniforms below `rate = 12`, and Ahrens and Dieter's PD above it. It reads the same
ratio from `ln(1 + v)` with `v = (rate - k) / k`, which has nothing to cancel. `NegativeBinomial` also draws its count
from `rand_distr::Poisson`, at a Gamma rate, so it depends on the same algorithm.

### Invalid parameters raise, they never silently null

An invalid parameter value raises `ComputeError` from the library's own domain check and fails the whole evaluation.
This applies to a scalar and to one bad column row (`sigma <= 0`, `max <= min`, `p` outside `[0, 1]`, any non-finite
parameter). The check runs over each parameter column before any row is built, so a null sibling parameter on the same
row does not hide the invalid value.

An earlier design returned null and kept the pipeline running. A silent null hides a modelling error: a user who does
not check for nulls gets wrong answers downstream, and cannot tell an invalid-parameter null from a null input. A raise
is visible, and it is the same for every distribution. It is also the same for scalar and column inputs, because both go
through the same domain check. Construction rejects only wrong *types*. A closed-form distribution cannot raise from a
bare `pl.Expr`, so it sends its parameters through one small validating plugin
(see [Architecture / Plugin granularity](architecture.md#plugin-granularity)).

The `confidence` of `interval` follows the same rule, although it is a method argument. It says which interval to
compute, so `interval(95)` is a mistake. A `q` outside `[0, 1]` is data, and `ppf` / `isf` answer null there. scipy
makes the same distinction: `norm.ppf(1.5)` is `nan` and `norm.interval(1.5)` raises.

`fit` separates the same two cases. A value outside the support contradicts the distribution that you chose, so it
raises. A group with no estimate, such as one with a single distinct value, contradicts nothing: it is a normal result
of grouping real data, and it must not stop the estimates of the others. Its fields are null, and `strict=True` makes it
raise.

### Moments that are undefined return null; divergent ones return `+inf`

`Cauchy`'s `mean()`, `variance()` and `std()` are null on every
valid row. `Pareto`'s and `InverseGamma`'s are `+inf` up to `shape = 1` (the mean) and `shape = 2` (the variance).
`StudentsT` has both cases, by `dof`: all three are null up to `dof = 1`, and `variance()` / `std()` are `+inf` up to
`dof = 2`.

There are three outcomes, and the behaviour of the quantity decides which one applies:

* **Undefined**, permanently or only on part of the range (a Cauchy mean; a Student-t mean at `dof <= 1`): **null**.
  Polars uses null for "no value here", and it is the Polars equivalent of scipy's `nan`. A parameter sweep across the
  threshold also continues, where an exception would stop it.
* **Divergent** (a Pareto mean at `shape <= 1`, its variance at `shape <= 2`): **`+inf`**, matching scipy. The
  integral has an answer, and the answer is infinite. Both thresholds are closed, as in scipy:
  `Pareto(1.0, 1.0).mean()` is `+inf`.
* **Invalid parameterisation**: raises, as everywhere else. A moment with no formula still goes through the parameter
  validator, so that this case stays separate from the other two: `Cauchy.mean()` is null for a valid `scale` and raises
  for a negative one.

**An undefined moment is null, not `NotImplementedError`**: an earlier version of this note said the opposite for the
permanently-undefined case. The rule changed for two reasons. A user who sweeps a parameter cannot tell the two cases
apart. A raise also makes a mixed `select` unusable, because one column with no mean fails the whole query.

This has a cost, and the class docstring must state it: a downstream `.mean()`, `.sum()` or `.drop_nulls()` silently
absorbs a null. A user who does not know that `Cauchy.mean()` is null can lose rows and not see it.

`NotImplementedError` is only for a quantity that this library has not implemented, such as the `NegativeBinomial`
entropy, which has no closed form at all. It raises as the expression is built, on both parameter routings, so the query
fails before it runs and never carries a null with a different meaning.
