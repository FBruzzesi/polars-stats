---
icon: lucide/lightbulb
description: >-
  The reasoning behind polars-stats' design decisions, from passing column-valued parameters as plugin inputs to
  deriving a per-row RNG for sampling.
---

# Design notes

The *why* behind the choices in [Architecture](architecture.md), and the questions still open. If you want to know what
the code does, read [Architecture](architecture.md). If you want to know why it does it that way, read this.

## Decisions taken

### Column-valued parameters travel in `inputs`, not `kwargs`

Polars plugins receive `inputs: &[Series]` (lazy, evaluated with the query) and `kwargs` (static, pickled when the
expression is built). Putting every parameter in `kwargs` would block column-valued parameters, which is the whole
differentiator. So a column-valued parameter always travels in `inputs`, as `(value, param_1, ..., param_k)`, and
`kwargs` carries what cannot be a column: a sampler's `seed` and `size`.

Constant parameters may travel in `kwargs` too. When *every* parameter is a Python scalar, the samplers and the
value-keyed methods (`pdf`, `cdf`, `ppf`, ...) call a `_scalar` twin of their plugin, which takes the parameters from
`kwargs`. That is safe because one column-valued parameter is enough to select the general plugin, so nothing
column-valued is ever forced into `kwargs`. The moments have no such twin: they send constants as length-1 `inputs`
(see [Constant parameters validate once, not per row](#constant-parameters-validate-once-not-per-row)).

### One Rust file per distribution, one plugin function per method that needs Rust

Three options were considered:

1. one function per `(distribution, method)`;
2. one function per method with an internal `DistKind` enum dispatch and a row-level `match`;
3. Rust only where a Polars expression cannot express the method, Python otherwise.

The result is **1 & 3**. Rust gets the RNG, the special functions (`erf`, log-gamma, the regularized incomplete beta
or gamma), and anything with no elementary closed form. A Rust binding for arithmetic Polars does natively is dead FFI
surface: more to compile, one more plugin name to keep literal, one more path to hold in parity with its own fast-path
twin, and no accuracy or speed gain for it.

Being expressible in Polars is necessary for staying in Python, but not sufficient. The second test is **whether every
row reaches the validator**: a `pl.Expr` cannot raise per row, so a method that must reject an invalid parameterisation
depends on the validating plugin actually running on the offending row. From polars 1.44 a `when` / `then` /
`otherwise` **arm** is masked to null on the rows it does not select, so a validator reachable only from inside an arm
never sees them and the method silently returns a value
([pola-rs/polars#29005](https://github.com/pola-rs/polars/issues/29005)). The **condition** is not masked, and an
unbranched expression has nothing to mask. So a closed form stays in Python when its validated parameter is read
unconditionally or named in a `when(...)` condition, and moves to Rust when it is read only inside an arm, which is
what branching on the evaluation value always looks like.

The table below is the rule, which every distribution follows. Method by method:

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

A distribution takes the parameters it is conventionally defined by, which is also what `statrs` takes. A
scipy-spelled alias is never added: `Exponential` takes `rate`, not scipy's `scale = 1 / rate`, and gains nothing from
accepting both. An alias has to be coerced, validated, tested on both fast paths, and explained forever.

Where the two conventions genuinely differ, the divergence gets **exactly three mentions**: the class docstring, the
catalogue row in the [API reference](../reference/index.md#catalogue), and
[How-to / Migrate from scipy.stats](../how-to/migrate-from-scipy.md). Diverge from scipy's *convention* rather than
just its spelling only where scipy's is a footgun, and say why in the docstring.

### Sampling derives a fresh per-row RNG from `(root_seed, row_index)`

Every sampler needs one property: a deterministic, independent stream per row that depends only on
`(root_seed, row_index)`, never on position within a chunk. That makes output invariant to how Polars chunks or threads
the input, so `sample` is genuinely elementwise.

The generator is `Pcg64Mcg` (`rand_pcg`): cheap to construct (no key schedule), good statistical quality, and output
stable across releases and platforms, so each row's random stream is the same everywhere. Seeded draws repeat bit for
bit on one platform; [Sample reproducibly](../how-to/sampling.md#make-results-reproducible) covers the cross-platform
case. The root seed is resolved once per call (`SysRng` when `seed=None`); each row then derives its own generator from
`(root_seed, row_index)`.

This replaced an earlier "single `ChaCha20Rng` advanced once per row in iteration order" design, which coupled rows
across chunks (order-dependent, not streaming-safe). The naive fix, a `ChaCha20Rng` per row, made sampling markedly
slower (a key schedule plus a keystream block per draw). A one-shot hash-to-uniform would be cheaper still but only
serves distributions needing a single uniform per draw, so it is deliberately not the foundation.

### Constant parameters take a sampler fast path

`sample` ships a second plugin, `<name>_sample_scalar`, used when every parameter is a Python scalar. The general
sampler is built for the differentiator (column-valued parameters), but it makes the common constant-parameter case pay
for machinery it does not use: each scalar is broadcast to a full-length column, marshalled across FFI, checked
over the whole column, and the distribution is rebuilt per row. For a cheap draw (uniform is one multiply-add) that
fixed overhead dominates the draw itself.

The fast path passes the constant parameters in `kwargs`, validates and builds the distribution once, and sends only the
row index as an input. It keeps the exact `(root_seed, row_index)` seeding and the same draw, so its output is
byte-identical to the per-row path for any seed; that equality is the contract, pinned by a property test
(`test_sample_scalar_fast_path_matches_per_row`) rather than left implicit. The result is less per-row work and lower
peak memory (no constant columns), with reproducibility and the chunk- and thread-invariance guarantees untouched.

The value-keyed methods have the same kind of twin, `<name>_<method>_scalar`. When constants may ride in `kwargs` is
stated once, in [the first section](#column-valued-parameters-travel-in-inputs-not-kwargs).

### Constant parameters validate once, not per row

The moments (`mean`, `variance`, `std`, `entropy`) and `support` do not build a distribution; they compute a Polars
expression. But they still route their *validation* through a small Rust plugin (`normal_sigma`, `uniform_range`,
`bernoulli_proba`, `binomial_params`, `lognormal_sigma`, `exponential_rate`, `geometric_p`, `beta_params`,
`cauchy_scale`, `gumbel_scale`, `laplace_scale`, `pareto_shape`, `weibull_scale`, `poisson_rate`, `chisquared_dof`,
`studentst_scale`, `triangular_max`, `chi_dof`, `gamma_params`, `inversegamma_params`, `negativebinomial_params`) so
an invalid parameterisation raises the same `ComputeError` as the sampler and value-keyed methods rather than silently
producing a nonsense moment (see "Invalid parameters raise"). With column parameters that plugin checks each parameter
column once, over the whole column, before any row is built.

For all-scalar parameters the same plugin is called on length-1 `pl.lit` inputs, so its elementwise closure runs once.
The validated quantity is returned behind a `pl.when(...)` validity gate, except for the `entropy` of `Beta`,
`Binomial`, `Chi`, `ChiSquared`, `Gamma`, `InverseGamma` and `Poisson`, the `mean` / `variance` / `std` of `Gamma`,
`InverseGamma`, `NegativeBinomial`, `Pareto` and `Weibull`, and the `mean` / `variance` of `Chi` (whose `std` is the
root of its `variance`), where the moment is its own plugin's output, validated inside. Nothing in the expression is
longer than one row, so the moment is a *scalar* column that polars broadcasts wherever it meets a longer one; only the
standalone height differs (`df.select(Normal(0.0, 1.0).variance())` is one row). This needs no new plugin and no
kwargs, only the existing validators called on fewer rows. The two spellings can disagree in the last bit; see
[Numerical accuracy](accuracy.md#structural).

It is the same "constant parameters take a fast path" idea as the sampler, applied to validation: nothing leaves Rust,
and the raise contract is unchanged (pinned by `moment_test.py` and the `*_scalar` validation tests). For a constant,
"per row" and "once" are the same check.

The value-keyed methods do the same, and they reach it by *length* rather than by expression kind. A Python scalar
rides in `kwargs`, but `pl.lit(0.3)` and `pl.col("x").min()` arrive as ordinary length-1 inputs whose length polars
only knows once the aggregate has run. When every parameter is length 1 the driver casts and checks those length-1
columns, builds once, and maps the method body over the value column, so the parameters are never expanded to full
height and never re-validated per row. What that changes for the caller (a 0-row frame, and which of two simultaneous
errors is reported) is in [Parameters and contracts](../reference/parameters-and-contracts.md#nulls-nans-and-errors).

### `samples` draws each row's array in one native call

`sample_iter` was rejected for the multi-draw loop body: it advances a single stream in row order, which couples rows
across chunks and breaks the invariance the per-row seeding exists to provide. `samples` instead uses one stream *per
row*: row `i`'s `size` draws are consecutive values from the `(root_seed, i)` stream, the same stream `sample` takes its
single draw from. That stays chunk-invariant because the stream is keyed by global row position; what remains rejected
is any stream shared across rows. The per-row stream is what makes `samples(size=1)` equal `sample` bit for bit and
`samples` prefix-stable in `size` (both pinned by property tests).

It also runs as a single native plugin call that fills the whole `Array(inner, size)` column in one pass, replacing an
earlier construction of `size` separate `sample` calls glued by `concat_arr`.

### Binomial and Poisson sampling use `rand_distr`, not `statrs`

`statrs` (still true on 0.19) implements `Distribution<u64> for Binomial` as `(0..n).fold(...)`, one uniform draw per
trial, so a sampled row costs `n` RNG draws. At `n = 10_000` that is 10,000 uniforms per row, turning the sampler
`O(n)`; the constant-factor wins over scipy held only for small `n`. The binomial sampler therefore draws from
`rand_distr::Binomial` (inversion for small `n*p`, BTPE otherwise, both `O(1)`-amortised), keeping sampling time flat
in `n`. The value-keyed methods (`pmf`, `cdf`, `ppf`, ...) and `entropy` are computed in the crate.

The Poisson sampler draws from `rand_distr::Poisson` for accuracy, and is no slower for it: the two tie at `rate = 4.5`,
where both use Knuth's method, and `rand_distr` is 2.5x to 3.5x faster from `rate = 20`. `statrs`' rejection sampler
accepts a candidate `k` by comparing against `k ln(rate) - ln(k!)` less `rate`, terms of size `rate ln(rate)` that
cancel to a number of order `ln(rate)`. The comparison is off by `5.5e-3` in the log at `rate = 1e12` and by more than a
factor of `e` from `1e15`, where it accepts its logistic proposal outright. That proposal shares the Poisson's mean and
variance, so the draws look right on both, but carry its excess kurtosis: `1.0` at `rate = 1e16`, where a Poisson's is
`1e-16`. `rand_distr`'s (Knuth's product of uniforms below `rate = 12`, Ahrens and Dieter's PD above it) reads the same
ratio off `ln(1 + v)` with `v = (rate - k) / k`, which has nothing to cancel. `NegativeBinomial` draws its count
from `rand_distr::Poisson` too, at a Gamma rate, so it rests on the same algorithm.

### Invalid parameters raise, they never silently null

An invalid parameter value, scalar or one bad column row (`sigma <= 0`, `max <= min`, `p` outside `[0, 1]`, any
non-finite parameter), raises `ComputeError` from the library's own domain check and fails the whole evaluation. The
check runs over each parameter column before any row is built, so a null sibling parameter on the same row does not
hide it.

This reverses an earlier "produce null, keep the pipeline running" decision. Silently nulling hides a modelling error: a
user who does not check for nulls gets wrong answers downstream, and an invalid-parameter null is indistinguishable from
a legitimately-null input. Raising is loud, uniform across distributions, and uniform across scalar vs column inputs,
because a scalar and a column pass through the same domain check. Construction rejects only wrong
*types*. A closed-form distribution cannot raise from a bare `pl.Expr`, so it routes parameters through one small
validating plugin (see [Architecture / Plugin granularity](architecture.md#plugin-granularity)).

The `confidence` of `interval` follows the same rule, though it is a method argument: it says which interval to compute,
so `interval(95)` is a mistake rather than a data point with no answer. A `q` outside `[0, 1]` is data, and `ppf` /
`isf` answer null there. scipy splits them the same way: `norm.ppf(1.5)` is `nan` and `norm.interval(1.5)` raises.

### Moments that are undefined return null; divergent ones return `+inf`

`Cauchy` bites one half, `Pareto` and `InverseGamma` the other: `Cauchy`'s `mean()`, `variance()` and `std()` are
null on every valid row, `Pareto`'s and `InverseGamma`'s are `+inf` below `shape = 1` (the mean) and `shape = 2` (the
variance). `StudentsT` bites both, by `dof`:
all three are null up to `dof = 1`, and `variance()` / `std()` are `+inf` up to `dof = 2`.
Three outcomes, and the distinction is what the quantity does rather than whether the user asked a reasonable question:

* **Undefined**, permanently or only on part of the range (a Cauchy mean; a Student-t mean at `dof <= 1`): **null**.
  It is Polars' own representation of "no value here", it is what scipy's `nan` maps to under the Polars idiom, and it
  keeps a parameter sweep across the threshold from dying on an exception.
* **Divergent** (a Pareto mean at `shape <= 1`, its variance at `shape <= 2`): **`+inf`**, matching scipy. The
  integral has an answer and it is infinite, which is different from having none. Both thresholds are closed, as in
  scipy: `Pareto(1.0, 1.0).mean()` is `+inf`.
* **Invalid parameterisation**: raises, as everywhere else. This is the case the other two must not be confused with,
  so a moment with no formula at all still routes through the parameter validator: `Cauchy.mean()` is null for a valid
  `scale` and raises for a negative one.

**An undefined moment is null, not `NotImplementedError`**: an earlier version of this note said the opposite for the
permanently-undefined case. It was reversed because the two cases are indistinguishable to a user sweeping a
parameter, and because raising makes a mixed `select` unusable: one column having no mean should not fail the query.

The cost is real and belongs in the class docstring rather than being hidden: a null is silently absorbed by a
downstream `.mean()`, `.sum()` or `.drop_nulls()`, so a user who does not know `Cauchy.mean()` is null can lose rows
without noticing. `NotImplementedError` is reserved for a quantity this library has not implemented, such as a
`NegativeBinomial` entropy with no closed form at all. It raises as the expression is built, on both parameter
routings, so a query that asks for it fails before it runs rather than carrying a null that means something else.
