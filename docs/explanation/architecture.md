---
icon: lucide/layers
description: >-
  How polars-stats is wired: Python distribution classes, Rust plugin functions and the maths behind them,
  column-valued parameters, per-row sampling and the null contract.
---

# Architecture

This page describes what `polars-stats` is and how it is wired. For the reasons behind these choices and the open
questions, see [Design notes](design.md).

## Three layers

* Python API layer (`polars_stats/`): distribution classes (Normal, Bernoulli, ...). They coerce parameters into
    `pl.Expr` and register plugin calls. They implement a method directly as a `pl.Expr` when the closed form is
    trivial.

* FFI layer (`pyo3-polars` plugin functions): one `#[polars_expr]` per (distribution, method) where Rust is required.
    Nulls propagate per row, and an invalid parameter on a row raises.

* Math layer, in two parts:
    * `src/maths/`: what this repository computes itself. It has the regularized incomplete gamma and beta with their
      inverses, the likelihood equations that `fit` solves, Stirling's formula, the discrete inverses' search, and the
      elementary helpers. It has no dependency on polars or plugins.
      A closed form that only one distribution needs stays in that distribution's file.
    * `statrs`: the special functions `erfc`, `erfc_inv`, `ln_gamma` and `digamma`, and most samplers.

## Public method surface

The method surface (`pdf`/`pmf`, `cdf`, `sf`, `ppf`, `isf`, `interval`, the `log_*` family, `mean`, `variance`, `std`,
`median`, `entropy`, `support`, `sample`, `samples`) is defined on the abstract base classes `ContinuousDistribution`
and `DiscreteDistribution`. The catalogue and the full table live in the [API
reference](../reference/index.md#method-surface).

**Template-method split**: every value-keyed method is *concrete in the base*. It coerces the argument with `as_expr`
and delegates everything else to a private hook (`_pdf`, `_cdf`, `_ppf`, ...). The hook receives an already-coerced
`pl.Expr` and owns the whole per-row contract, including the null and `NaN` rows (null in, null out; `NaN` in, `NaN`
out, matching scipy). There is no layer between the hook and the caller.
[Design notes](design.md#one-rust-file-per-distribution-one-plugin-function-per-method-that-needs-rust) explain why a
`when` / `then` / `otherwise` above the hook is not safe for those rows.

**Every hook dispatches to Rust by name**: a subclass declares `_distribution_name` (`"normal"`, `"beta"`, ...). The
base hook for each value-keyed method calls the plugin `<name>_<method>` (`normal_cdf`, `beta_ln_pdf`, ...) through
`_value_plugin`, or its `<name>_<method>_scalar` twin when every parameter is constant. The valid names are `Literal`
aliases in `polars_stats/_typing.py`, so a typo is a type error. A subclass overrides a hook only where the Rust body
does not exist.

**Override the private `_x` hook, never the public method**: the public methods only coerce. `median` (`ppf(0.5)`) and
`std` (`variance().sqrt()`) are built from the hooks and the public moments, so they bypass a public override.

`_isf` is solved against `q` itself, in Rust. `_ppf(1 - q)` quantises a small quantile before the inverse runs, and
polars would compute `1 - q` before the Rust dtype gate.

The moments have the same split at the parameter level. A closed-form moment is a polars expression over the parameters,
cast to `Float64` inside the formula. `_moment` gates it on the distribution's `_validated_params`: one validating
plugin call (`normal_sigma`, `uniform_range`, ...) that raises on an invalid parameterisation and is null on a null one.
`support` gates its two bounds the same way. Some moments have no closed form (`Beta.entropy`, `Binomial.entropy`), and
some divide one parameter by another (`Gamma.mean`). These call their own parameter-keyed plugin through
`_param_plugin`, which validates inside. Both kinds run once, on length-1 literals, when the parameters are constant.

## Column-valued parameters

Every distribution `__init__` coerces each parameter with one shared helper, `coerce_float` (`coerce_count` for count
parameters like Binomial's `n`). For the accepted inputs and their coercions, see
[Reference / Parameters and contracts](../reference/parameters-and-contracts.md#accepted-inputs).

A scalar becomes `pl.lit(value)`, a length-1 scalar column, and Rust owns row-alignment. Polars broadcasts nothing into
a plugin, so `align_inputs` broadcasts every length-1 input up to the call's row count before any cast. It aligns by
*length*, not by expression kind, so it handles a user-written `.first()` or `.max()` parameter like a literal. The
value-keyed drivers take one shortcut before that. When *every* parameter is length 1, they validate and build once and
never expand the parameters, so a `pl.lit` or an aggregate parameter costs what a Python scalar does.

An expression whose inputs are *all* constant is therefore a scalar column, so `df.select(Normal(0.0, 1.0).mean())`
is one row; any column-valued input sets the length instead. See
[Reference / Parameters and contracts](../reference/parameters-and-contracts.md#accepted-inputs).

On the Rust side, a plugin function receives `inputs: &[Series]` of `(value, param_1, ..., param_k)`. It passes each one
through the numeric dtype gate (`coerce_f64`): a numeric or `Null`-typed column casts to `Float64Chunked`, and anything
else raises. It then iterates per chunk, propagates nulls, and builds the row's state from its parameters. That state is
the terms that do not depend on the value, or the sampler.

`kwargs` carries only what cannot be column-valued: a sampler's `seed` and `size`, and the parameters of a `_scalar`
plugin. The samplers and the value-keyed methods call a `_scalar` plugin when every parameter is a Python scalar (see
[Design notes](design.md#column-valued-parameters-travel-in-inputs-not-kwargs)).

## Plugin granularity

**One Rust file per distribution, one `#[polars_expr]` per method that needs Rust**: the closed-form moments
(Bernoulli's `mean`, `variance`, `entropy`; Exponential's, Uniform's, ...) live in Python as `pl.Expr` and compose with
the expression engine. Sampling gets a Rust plugin function, and so does each method that needs a special function, from
`src/maths/` or from `statrs`. The elementary value-keyed closed forms get one too. They branch on the evaluation value,
which puts the validator inside a `when` arm where polars can mask it (see
[Design notes](design.md#one-rust-file-per-distribution-one-plugin-function-per-method-that-needs-rust)).

**Parameter validation needs Rust**: a bare `pl.Expr` cannot raise per row. So a method computed in Python sends its
parameters through one small validating plugin, which raises on a bad row and returns a reused quantity. Only the
closed-form moments need this, because the value-keyed methods already validate inside their own plugin:

* `normal_sigma` validates `sigma > 0`, so `Normal.mean()` raises exactly as `Normal.pdf()` does.
* `uniform_range` returns `max - min` and raises on `max <= min`, for `Uniform`'s five moments.
* `bernoulli_proba`, `exponential_rate` and `geometric_p` do the same for `Bernoulli`, `Exponential` and `Geometric`.

So a pure-math `mean` also makes one FFI round trip. It loses a little throughput, and every method reports an invalid
parameterisation in the same way.

**A plugin whose output Polars computes on never returns the buffer of its input**: some Polars versions compute in
place, which would overwrite the user's column, and casting `Float64` to `Float64` copies nothing. So `checked_f64`,
`bounds_struct` and the validators with one parameter copy a shared buffer. The others can return it, because Python only
tests the output of the validators with two or three parameters for null, and `fit` only aggregates, casts or tests
`checked_i64` and `checked_u64`.

Nine plugins belong to no distribution:

* `interval_tail` takes a `confidence` column. It raises outside `[0, 1]` and returns the tail mass that `interval`
  passes to `_ppf` and `_isf`.
* `bounds_struct` joins two bounds into the struct that `interval` and `support` return with `as_struct=True`.
* `checked_f64` and `checked_i64` cast the sample that `fit` reads, and raise on a dtype that is not numeric or not
  integer. `checked_u64` does the same for the `n` of `Binomial.fit`, and also raises on a negative value.
* `constant_n` returns the `n` of each group in `Binomial.fit`, and raises where it varies.
* `log_gap_term` is the row-level term of a statistic that `Beta`, `Gamma` and `InverseGamma` fit from. It keeps its
  digits on nearly constant data.
* `fit_struct` turns one row per group into the struct that `fit` returns. Polars aggregations compute the estimates, or
  the few statistics that a likelihood equation with no closed form needs, which the plugin then solves. An aggregation
  cannot raise, so the plugin also applies the rules for bad data and for groups with no estimate. A fixed parameter of
  `fit` arrives as a literal estimate, or as a keyword argument beside an equation, and comes back as given.
* `fit_sample` does the whole `fit` of `Cauchy`, `Gumbel`, `NegativeBinomial`, `StudentsT`, `Triangular` and `Weibull`,
  under the same rules. No fixed set of statistics determines these estimates: every step of the solve reads the sample
  again. So this plugin aggregates: polars calls it once per group, with the values of that group. It gets the fixed
  parameters as keyword arguments. Where one of them leaves a closed form, as `scale` does for `Gumbel`, `fit` calls
  `fit_struct` instead.

One plugin per distribution, `<name>_fit_diagnostics`, serves `fit(..., diagnostics=True)`. It takes the sample and the
struct that `fit` returned, and adds `n_obs` and `log_likelihood` to it. It mentions the fit once, so the fit runs once.
The sample arrives as one list per group, so polars calls the plugin once for all groups. Older polars versions refuse
that list, and there the plugin aggregates like `fit_sample`. The log density is that of the `<name>_ln_pdf` or
`<name>_ln_pmf` plugin, with the distribution built once per group.

## Sampling

`sample(seed)` returns one draw per row from the row-specific distribution. `samples(size, seed)` returns an
`Array(inner=..., shape=size)`, drawn as one native multi-draw plugin call per frame. The `size` draws of row `i` are
consecutive values from the one per-row stream keyed `(seed, i)`. So `samples(size=1)` matches `sample` bit for bit, and
a larger `size` extends each row's array and does not change the existing draws.

**Per-row seeding**: the root seed is resolved once per plugin call (`SysRng` when `seed=None`). Each row then derives
its own `Pcg64Mcg` generator from `(root_seed, row_index)` with two splitmix64 mixing draws. The row index arrives as a
regular input column, so it tracks the partition under `over` / `group_by`.

The index is an *identity*, not a parameter, so it is the one input that must never be broadcast. A parameter can be
longer than the frame, so the per-row samplers size the index by the call's row count (`row_index_expr(params)`) and not
by `pl.len()`. In that case a `pl.len()`-sized index would have length 1 and broadcast to position 0 on every row. The
result would be one draw repeated at full height, with no error. The plugin cannot repair this, because the streaming
engine splits such a call into one-row morsels, and the plugin sees only the flattened index.

The same `(root_seed, row_index)` always gives the same stream, which makes `sample` elementwise and invariant to
chunking and thread count. `Pcg64Mcg` is cheap to construct (a small number of integer operations, no key schedule) and
passes TestU01 BigCrush. Its output is stable across `rand_pcg` releases and platforms, so the per-row stream is the
same on every OS and architecture. The draws are not always bit-identical across platforms. Most samplers pass the
stream through a transcendental function, and each platform's math library rounds those in its own way.
[Sample reproducibly](../how-to/sampling.md#make-results-reproducible) states the guarantee.

**Constant-parameter fast path**: when every distribution parameter is a Python scalar (the common case), the sampler
uses a dedicated plugin, `<name>_sample_scalar`. The parameters travel in `kwargs` and are validated once, and only the
row index crosses FFI. The general plugin would send one broadcast column per parameter and validate it again on every
row.

The shared `sample_by_index` helper in `rng.rs` resolves the seed once and maps the dense, non-null index straight into
the typed output. Each distribution writes the two fast-path shells by hand over `sample_by_index` /
`samples_by_index`. Its parameters travel in `SampleScalarKwargs<P>` / `SamplesScalarKwargs<P>`, the generic `seed` /
`size` wrappers in `rng.rs` around the distribution's own `<Name>Params`. The shells use the same
`(root_seed, row_index)` seeding and call the same named `draw` as the per-row path, so the output is byte-identical for
the same seed (a property test pins that equality). Column-valued parameters still take the general per-row plugin,
which is itself a shell over the `sample_per_row_*` / `samples_per_row_*` drivers in the same file.

The value-keyed methods use the same routing: `pdf`, `cdf`, `ppf` and the others call `<name>_<method>_scalar`, which
validates and builds once and takes only the value column across FFI. The moments have no `_scalar` plugin: they receive
constants as length-1 literals.

!!! info "Earlier `ChaCha20` design (removed)"

    An earlier design advanced a single `ChaCha20Rng` once per row in iteration order. That coupled rows across chunks
    and was not streaming-safe. One `ChaCha20Rng` per row corrected this, but made sampling markedly slower (a key
    schedule plus a keystream block per draw). Per-row `Pcg64Mcg` is both correct and cheap, so it replaced that
    design. `statrs`'s sampling traits consume it directly.

## Null and error contract

The full table is in
[Reference / Parameters and contracts](../reference/parameters-and-contracts.md#nulls-nans-and-errors). An invalid
parameter value raises a `ComputeError` and fails the evaluation; `null` is only for `null` *inputs*. Construction
rejects only wrong *types*. Python does not validate parameter values, so a bad scalar and a bad column row give the
same error.

## Stack

The math runs in `src/maths/` and on `statrs` 0.19. The plugin glue is `pyo3-polars` over `pyo3` (abi3). The per-row
seeded RNG is `rand_pcg` (`Pcg64Mcg`), with `rand` for `SysRng`. `serde` deserialises the plugin `kwargs`: `seed`,
`size` and the constant parameters. The reason for each dependency, and for each excluded crate, is in
[Contributing / Stack](../contributing.md#stack). The repository layout is in
[Contributing / Repository layout](../contributing.md#repository-layout). The supported Python, Polars, and OS versions
are in [Reference / Compatibility](../reference/index.md#compatibility).
