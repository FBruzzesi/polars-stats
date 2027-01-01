---
icon: lucide/hammer
description: >-
  Build polars-stats from source with maturin and uv, run the lint, typing and test checks, and add a new probability
  distribution in Rust and Python.
---

# Contributing

## Build from source

The package is a compiled Rust extension. `maturin` builds it, and `uv` manages the environment and the lockfile.

```bash
make install           # uvx maturin develop
make install-release   # uvx maturin develop --release (use for benchmarking)
```

## Day-to-day commands

Use the `Makefile` targets, so that the flags stay the same as in CI:

```bash
make test       # POLARS_MAX_THREADS=4 uv run --group testing pytest tests
make typing     # pyrefly + pyright + mypy (all three, as in CI)
make lint       # every prek hook CI runs + cargo fmt (nightly) + clippy
make security   # cargo deny check + uv audit over every uv.lock group (as in CI)
make benchmark  # polars_stats vs scipy comparison report (tools/benchmarks/)
```

`make test` sets `POLARS_MAX_THREADS=4` on purpose. This forces multi-thread, multi-chunk execution, so the tests
exercise the chunk- and thread-invariance of `sample`.

It does not pin a query engine, so it runs the one that your environment resolves (`POLARS_ENGINE_AFFINITY`, else the
polars default). CI runs both, because the two chunk a plugin's inputs differently: in-memory calls it once over the
whole column, streaming once per morsel. A chunk-boundary or input-length bug can therefore pass under one and fail
under the other. To pin an engine:

```bash
POLARS_ENGINE_AFFINITY=in-memory uv run --group testing pytest tests
POLARS_ENGINE_AFFINITY=streaming uv run --group testing pytest tests
```

To preview these docs locally:

```bash
uv run --group docs zensical serve
```

## Repository layout

```text
polars-stats/
├── Cargo.toml
├── pyproject.toml
├── rust-toolchain.toml
├── src/
│   ├── lib.rs                # pymodule entry + global allocator
│   ├── fit.rs                # the plugins that only `fit` calls
│   ├── interval.rs           # `interval_tail`, the `confidence` column check
│   ├── rng.rs                # per-row RNG + the sampler drivers every plugin shells over
│   ├── maths/                # special functions and numeric helpers, no polars
│   └── distributions/        # one Rust file per distribution, plus the plumbing they share
│       ├── mod.rs            # dtype gate, parameter domains, constant-parameter traits, row drivers
│       └── tail_methods.rs   # the cdf, sf and quantile bodies the tail-based distributions share
├── polars_stats/
│   ├── __init__.py           # public exports
│   └── distributions/
│       ├── _base.py          # ABCs + coercion helpers
│       ├── _fit.py           # what the `fit` classmethods share
│       └── _<name>.py        # one Python class per distribution
├── tests/
│   ├── _registry.py          # one DistSpec row per distribution, plus the shared contract frame
│   ├── conftest.py           # the fixtures that deliver it
│   ├── distributions/        # flat, one file per behavioural contract, parametrised over the rows
│   ├── property/             # hypothesis-based invariant tests
│   └── scipy_parity/         # scipy reference-oracle tests
├── tools/                    # hand-run tooling, outside the package and the test suite
│   ├── accuracy/audit.py     # the mpmath tail-accuracy audit (`make audit`)
│   └── benchmarks/           # the polars_stats vs scipy harness (`make benchmark`)
└── docs/                     # this documentation, one directory per Diataxis quadrant
```

## Stack

### Rust runtime

| Crate | Purpose |
|---|---|
| `polars` / `polars-arrow` | Series and expression types in Rust (pinned transitively by `pyo3-polars`; `dtype-full` adds ~3.4 MiB to the installed extension, ~0.9 MiB to the wheel, and stops an unknown dtype aborting the interpreter at the plugin boundary) |
| `polars-core` | `POOL` and its `rayon` re-export, so the multi-draw fill runs on the thread pool Polars itself uses |
| `pyo3-polars` | the `#[polars_expr]` macro and FFI glue (source of ABI churn) |
| `pyo3` | Python FFI, abi3 for forward compatibility |
| `statrs` 0.19 | `erfc`, `erfc_inv`, `ln_gamma` and `digamma`, and most samplers |
| `rand_distr` 0.6 | `O(1)`-amortised binomial draw (statrs' is `O(n)` per row) and the Poisson draw (statrs' cancels at a large `rate`); exact build version pinned by `Cargo.lock`, see [Design notes](explanation/design.md#binomial-and-poisson-sampling-use-rand_distr-not-statrs) |
| `rand` 0.10 | `TryRng` / `SysRng` for the unseeded root seed |
| `rand_pcg` 0.10 | `Pcg64Mcg` per-row RNG for deterministic seeded sampling |
| `serde` | deserialise the plugin `kwargs`: `seed`, `size` and the constant parameters |

Deliberately excluded: `rand_chacha` (replaced by `rand_pcg`; per-row `ChaCha20`
construction made sampling markedly slower, see [Design notes](explanation/design.md#sampling-derives-a-fresh-per-row-rng-from-root_seed-row_index)),
`ndarray` (Polars is Arrow-native), `scirs2-stats` (pre-1.0). There is also no direct `rayon` dependency. The multi-draw
fill in `rng.rs` parallelises through the re-export in `polars-core`, on the same `POOL` that Polars uses.

### Python runtime

Only `polars>=1.15`. No other runtime dependencies.

### Dev and CI tooling

* Dev dependencies are grouped in `pyproject.toml` (`testing`, `tools`, `typing`, `docs`) and installed with
    `uv sync --group ...`.
* Tests run under `pytest` with `scipy` + `numpy` as the parity oracle (`tests/scipy_parity/`) and `hypothesis` for
    property tests; the `tools/benchmarks/` comparison report measures wall-clock time and peak memory against `scipy.stats`.
* Python is checked by `ruff` (lint + format) and three type checkers in CI (`mypy`, `pyright`, `pyrefly`);
    Rust by `cargo fmt` (nightly) and `cargo clippy --all-features --all-targets -- -D warnings`.
    Prose and config are linted by `rumdl` (Markdown), `ryl` (YAML), `zizmor` (GitHub Actions), `codespell` and
    `typos`, and `uv-lock` keeps `uv.lock` in step with `pyproject.toml`. All are wired through
    `.pre-commit-config.yaml`, and `prek` runs them both locally and in CI. The hook versions pinned there are the
    single source of truth. Do not bypass the hooks with `--no-verify` unless asked.

## Adding a distribution

Copy an existing pair and modify it. Use `Uniform` (`_uniform.py` / `uniform.rs`) as the canonical continuous example
and `Bernoulli` as the discrete one.

Each distribution that is open for contribution has a GitHub issue with its exact spec and checklist: the
parameterisation, the scipy equivalent, every closed form, the contract it settles, and the traps found in earlier
attempts. **That issue is canonical** if it conflicts with this section; if it does, please say so on the issue. The
issues labelled **good first issue** need no new Rust math, and the rest need a special-function port.

Before you write code, resolve the choices that the issue flags (a validator arity, a scipy reparameterisation, an
out-of-regime convention). Write the scipy-parity test first, and keep a pull request to one distribution.

1. **Rust**: add `src/distributions/<name>.rs`, register it in `src/distributions/mod.rs`, and implement a
   `#[polars_expr]` only for methods that need it. The table in
   [Design notes](explanation/design.md#one-rust-file-per-distribution-one-plugin-function-per-method-that-needs-rust)
   shows which methods need it. Obey these rules for every plugin function:

    * **`align_inputs(inputs)?` first, before any cast**, for any plugin with more than one input. Polars broadcasts
      nothing into a plugin, and `try_*_elementwise` truncates to its shortest input, so a plugin without this call
      silently drops every row past the first. `tests/distributions/broadcast_test.py` catches a missed one. The
      value-keyed drivers in `mod.rs` skip it when *every* parameter is length 1: they check the constant once and
      never expand it. Use those drivers; do not write that branch yourself.
    * **`is_elementwise=True`**, which the shared `register_plugin` shim fixes for you. A method gives one value per row,
      so an aggregating plugin would break it under `over` and `group_by`. Only the plugins of `fit` that read a whole
      sample aggregate: `fit_sample`, and `<name>_fit_diagnostics` on older polars versions.
    * **Null in, null out**: the drivers in `mod.rs` and `src/rng.rs` do this for you. A raw `.into_iter()` over chunks
      does not, and it looks like ordinary Rust, so do not use one.
    * **`<name>_fit_diagnostics`**, for the `diagnostics` keyword of `fit`: one line over `fit_diagnostics` in
      `src/fit.rs`, with the two functions that `<name>_ln_pdf` or `<name>_ln_pmf` gives its driver. Use `FittedGroups`
      there for a parameter or a value that is not a `Float64`.
    * Always write the samplers in Rust. Every sampler is a one-line shell over a driver in `src/rng.rs`. No sampler
      resolves a seed, coerces an input or writes a row loop itself. This keeps seeding, `null` propagation (a `null` in
      any input nulls the row) and the invalid-parameter error contract in one place.

        The per-row `<name>_sample` / `<name>_samples` (multi-draw, backing `samples`) take the parameter columns, plus
        a row index as the last input, plus a `build` that constructs the row's draw state. Choose the driver by the
        number of parameters:

        * One parameter: `sample_per_row_binary` / `samples_per_row_binary`. Pass its `ParamDomain`.
        * Two: `sample_per_row_ternary` / `samples_per_row_ternary`. Pass each parameter's coercer and
          `<Name>Params::check_columns`.
        * Three floats: `sample_per_row_quaternary` / `samples_per_row_quaternary`. Pass `<Name>Params::check_columns`.

        The constant-parameter fast paths `<name>_sample_scalar` / `<name>_samples_scalar` build once through
        `kwargs.params.build(build_dist)` on `SampleScalarKwargs<<Name>Params>` / `SamplesScalarKwargs<<Name>Params>`.
        They then give `sample_by_index` / `samples_by_index` the row index and a draw closure. Every driver takes its
        output dtype from what `draw` returns, so no call site names a polars type. Give the distribution one named
        `fn draw` and call it from all four shells. That shared call, not a test, keeps them byte-identical.

    * Some methods need a **special function** (`erf`, log-gamma, regularized incomplete beta/gamma, ...) or have no
      elementary closed form. Take the special function from `src/maths/` if it is there, otherwise from `statrs` where
      `statrs` is accurate. Hoist every parameter-only term. Then write one of these:

        * one `derive_<method>` closure per method (`normal.rs`, over `erfc`);
        * one named `*_value` body per method over a state struct,
          `fn cdf_value(dist: &ScaledGamma, v: f64) -> Option<f64>`, where the methods share expensive terms
          (`gamma.rs`).

        Call it from two one-line shells. The per-row `<name>_<method>` goes over `value_keyed_ternary` in
        `src/distributions/mod.rs` or one of its siblings. The constant-parameter `<name>_<method>_scalar` goes over
        `kwargs.value_keyed(&inputs[0], ScaledGamma::new, cdf_value)`, which checks the constant, builds once and maps
        the body through `value_keyed_scalar`.

        The driver's constant branch (every parameter length 1) calls the same `value_keyed_scalar` with the same body.
        So a Python scalar and a length-1 literal or aggregate run one instantiation and agree bit for bit. The hoist
        is structural: the shell passes the constructor and does not call it, and the trait method calls it once, so no
        shell can rebuild per row.

    * Other methods are an **elementary** closed form with no special function (a Normal's `0.5*log(2*pi*e*sigma^2)`, a
      Bernoulli's `1 - p` at 0, `mean = n*p`, ...). For these, the test is **whether every row reaches the validator**,
      not whether Polars can express the arithmetic:

        * The closed form reads the validated parameter **unconditionally** (`Bernoulli.mean` is the validator's own
          output), or names it in a `when(...)` **condition** (`_moment`'s `when(validator.is_not_null())` gate):
          **leave it in Python as a Polars expression.** A Rust binding for arithmetic that Polars does natively adds
          code and no benefit. In practice these are the moments: `mean`, `variance`, `std`, `median`, `entropy`. The
          exception is a moment that divides one parameter by another. Polars divides a column by a scalar as a
          reciprocal multiply, so that moment goes to Rust through `mod.rs::moment` (`gamma_mean`, `pareto_mean`).
        * The closed form reads the validated parameter **only inside a `when` / `then` / `otherwise` arm**, as every
          method that branches on the *evaluation value* does: **compute it in Rust**. From polars 1.44 an arm is
          masked to null on the rows it does not select. The validator then never sees an invalid parameter on those
          rows, and the method silently returns a value and does not raise
          ([pola-rs/polars#29005](https://github.com/pola-rs/polars/issues/29005)). No Polars expression can spell a
          guard that survives the optimiser. In practice these are the value-keyed methods: `pdf` / `pmf`, `log_pdf` /
          `log_pmf`, `cdf`, `log_cdf`, `sf`, `log_sf`, `ppf`, `isf`. `DiscreteUniform`, `Bernoulli`, `Exponential`,
          `Geometric` and `Uniform` are the worked examples: the base routes every value-keyed method to its
          `<name>_<method>` Rust body, and only the moments stay in `_<name>.py`.
        * Split such a body into two parts. A `derive` turns the parameters into their branch answers, and a `select`
          picks one by the evaluation value. The shape depends on the branch answers:

            * If the parameters alone fix them, the table is non-generic and `derive` is an associated constructor
              (`bernoulli.rs`'s `Mass::pmf` / `Mass::at`, `uniform.rs`'s `Density::pdf`).
            * If a branch still depends on the evaluation point, the table carries an `Arm` type parameter and `derive`
              is a free function. Examples are the `derive_cdf` of `exponential.rs`, `geometric.rs`, `pareto.rs` and
              `weibull.rs` over the shared `Sides<Arm>` in `mod.rs`, whose `floor` the four set to `0`, `1`, the
              `scale` and `0`. Another is `uniform.rs`'s `derive_cdf` / `Regions::at`.
            * An inverse needs no table: `derive` returns the arm and `select` is the shared `on_unit_interval`.

            `derive` runs once per call on the constant path, and once per row when a parameter is a column. A body that
            recomputed the parameter-only terms per row regressed the constant-parameter path by up to 195% at 10M rows.

        * The per-row shell is one line over `value_keyed_derived_binary(inputs, &DOMAIN, derive, select)` (one
          parameter) or `<Name>Params::value_keyed_columns(inputs, derive, select)` (two floats). These wrap
          `value_keyed_binary` / `value_keyed_ternary` with `derive` as an infallible `build`, so every column call
          runs the drivers' one row loop, `LazyNullOutput::write_chunk`. Three float parameters call
          `value_keyed_quaternary(inputs, <Name>Params::check_columns, build, select)` directly.
          `discrete_uniform.rs`'s six `point_keyed` methods keep polars' `try_ternary_elementwise`, to hold an integer
          point in integer arithmetic. The `_scalar` twin is `kwargs.value_keyed(&inputs[0], derive, select)`. It checks
          the constant and calls `value_keyed_scalar(value, &derive(p), select)`, the same call that the driver's
          constant branch makes.
    * State each parameter's domain once as a `ParamDomain` constant (`ParamDomain::finite("mu")`,
      `ParamDomain::positive("sigma")`, `ParamDomain::probability("p")`). For any other rule, add a `Rule` variant.
      State a joint constraint as a unit struct that implements `PairDomain` (`uniform.rs`'s `Bounds`).

        Every column-parameter plugin runs `ParamDomain::check_column` (one parameter) or
        `<Name>Params::check_columns` (two or three) over its parameter columns before its row loop. Every `_scalar`
        twin runs `<Name>Params`' `check` once. So an invalid parameter raises the same `ComputeError` in both regimes,
        whatever else its row holds.

        In the distribution's file, `<Name>Params` implements `ScalarParams<N>` (defined in `mod.rs`). `DOMAINS` lists
        the constants in `args()` order, and both `check` and `check_columns` read it. A joint rule goes in
        `check_joint` for constants and `check_joint_columns` for columns, which run after the domains. Override both,
        with the same rules in the same order (`uniform.rs`, `triangular.rs`).

        The blanket `SingleParam` / `ParamPair` / `ParamTriple` traits then supply `build` and `value_keyed`, and the
        last two also supply `check_columns`. Import the one that matches the arity. A parameter that is not an `f64`
        (`Binomial`'s `n`, `DiscreteUniform`'s bounds) cannot go in `args()`. Those two distributions keep inherent
        methods on their `<Name>Params`, and a `check_params` of their own for the columns. Keep a
        `build_dist(...) -> PolarsResult<Dist>` around the `statrs` constructor for the row loops; after the domain
        pass it cannot fail.

2. **Python**: add `polars_stats/distributions/_<name>.py`, subclassing `ContinuousDistribution` or
   `DiscreteDistribution`. In `__init__`, coerce each parameter with `coerce_float` / `coerce_count`. Coerce types only:
   **never validate values** at construction, because invalid values must raise in Rust. Store the fast-path bundle
   `self._scalar_kwargs = scalar_kwargs(...)`. The base owns all routing (`sample`, `samples`, `_value_plugin`,
   `_param_plugin`, `_validated`, `_moment`). A subclass declares only what is distribution-specific:

    * `_distribution_name: ClassVar[DistributionName]` (e.g. `"normal"`), the prefix of every plugin the base calls:
      the samplers (`<name>_sample` / `_sample_scalar` / `_samples` / `_samples_scalar`), the value-keyed hooks
      (`<name>_pdf`, `<name>_ln_cdf`, ...) and the validator. The base reads `_scalar_kwargs` to route constant
      parameters to the `_scalar` twins. Add the name to `DistributionName` in `polars_stats/_typing.py`.
    * `_param_exprs`, the coerced parameters as a tuple in plugin-input order; the *first* sets the output's root name.
    * Nothing for the value-keyed methods. The base hooks (`_pdf` / `_pmf`, `_log_*`, `_cdf`, `_sf`, `_ppf`, `_isf`)
      each call `self._value_plugin("<method>", value)`, which resolves `<name>_<method>` (`ln_` for the log forms).
      Override a hook only where the Rust body does not exist.
    * `_validated_params`, the validating plugin call that gates the moments. It is abstract on the base, so every
      distribution defines one, even when all its moments are their own plugins.

        In Rust, write a plugin that returns a reused quantity, raises on invalid parameters and nulls on a null one
        (`uniform_range` returns `max - min`, `normal_sigma` the validated `sigma`). Its suffix must be in
        `ParamFunction`. Cast each input, run the domain pass, then return the quantity through one of these helpers:

        * `validated_param(inputs, &DOMAIN)` returns the checked column itself for one parameter (`bernoulli_proba`).
        * `validated_pair(inputs, coerce_a, <Name>Params::check_columns)` returns the second parameter where both are
          present (`normal_sigma`, `beta_params`).
        * `validated_triple(inputs, <Name>Params::check_columns)` returns the third of three float parameters
          (`studentst_scale`).
        * `param_keyed(inputs, coerce_a, coerce_b, <Name>Params::check_columns, |a, b| ...)` returns any other per-row
          quantity, null where either parameter is null (`uniform_range`, `beta_entropy`). It takes no output name,
          because polars resolves an expression's output name from its first input.

        In Python, `_validated_params` is one of these:

        * `self._validated("<suffix>", <the same quantity as a polars expr>)`, which runs the plugin per row for column
          parameters and once, on length-1 literals, for constants;
        * `self._param_plugin("<suffix>")`, when the plugin's own output is the answer on both routings
          (`DiscreteUniform.support_size`, whose `Float64` count must not be recomputed in polars).
    * `_support`, the support's `(lower, upper)` as constants or raw parameter exprs (`(0.0, math.inf)`,
      `(self._min, self._max)`); the base's `support()` gates them on `_validated_params`, casts and names them.
    * The closed-form moments, as `self._moment(<formula over the parameters>)`. This mentions the validator once,
      however many times the formula names a parameter. Pass each parameter that the formula does arithmetic on through
      `as_float64`, so that an integer or `Decimal` column does not wrap or keep its scale. A moment that returns a
      parameter unchanged (`Normal.mean`) skips the cast and keeps the column's dtype. A moment whose formula *is* the
      validated quantity reads `_validated_params` directly (`Bernoulli.mean`, `Exponential`'s five, `Uniform.range`).
      A moment with no closed form, or one that divides one parameter by another, is its own parameter-keyed plugin,
      `self._param_plugin("<moment>")`, which validates inside.

    **Never override the public `pdf` / `cdf` / ... methods**, nor the base-owned `sample` / `samples` /
    `_value_plugin` / `_param_plugin` / `_validated` / `_moment`. Export the class from `polars_stats/__init__.py`.

3. **Tests**: a new distribution touches its own files **and** the shared registry.

    !!! note "The registry row is the one thing that cannot be forgotten quietly"

        Without the row, the suite does not know that your distribution exists, so it cannot report that it skipped it.
        `tests/distributions/registry_test.py` cross-checks `polars_stats.__all__` against the rows and fails when they
        disagree.

    All of:

    * `tests/_registry.py`: **one `DistSpec` row**, in the only registry there is. The row carries `name`, `cls`,
      `continuous`, `parameters` (each with its constructor keyword, its column in the shared contract frame, and its
      type), a `param_strategy`, an `example`, `eval_range`, `bounds`, `on_support_point`, `sample_dtype`, the finite
      out-of-domain `invalid` table, and `integration_bounds` (continuous) or `support` (discrete). Every shared
      contract reads the row. Its `fit` entry is a `FitCase`: samples with an estimate, with none, and outside the
      support. `fixed_fits` has one more per combination of parameters that `fit` can fix.

        Add a column per parameter to `CONTRACT_FRAME` in the same file; no two parameters of one distribution may
        share one. Add the name to `DistributionName` in `polars_stats/_typing.py`, which types the row and the seven
        sparse tables below. `tests/distributions/registry_test.py` fails if a distribution is exported without a row.

    * Possibly a row in one of the seven **sparse** tables. They are not `DistSpec` fields because most distributions
      have no entry:

        * `support_test.py::_DENSITY_AT_ENDPOINT`: the density *at* a finite support endpoint, whose value is the
          distribution's own and not a saturated constant. It is **required** when the support has a finite endpoint,
          and the test fails when it is missing.
        * `_registry.py::DEGENERATE`: parameterisations where the mass collapses onto one point. Opt-in.
        * `_registry.py::ULP_TOLERANT_MOMENTS`: moments that are not bit-exact across the two parameter routings.
          Opt-in.
        * `_registry.py::UNDEFINED_MOMENTS`: moments the distribution does not have, pinned to null on every valid row.
          Opt-in.
        * `_registry.py::UNIMPLEMENTED_MOMENTS`: moments that exist but raise `NotImplementedError`, which the shared
          moment contracts skip. Opt-in.
        * `moments_test.py::_STD_IS_NOT_THE_ROOT`: a direct-form `std` that `variance().sqrt()` rounds differently.
          Opt-in.
        * `moments_test.py::_PASS_THROUGH_MOMENTS`: every moment that returns a parameter unchanged. The narrow-dtype
          test fails on one that is missing.

        Add to either tolerance table only because a bit-exactness assertion fails, never to quiet one.

    * Any **bespoke** facts, appended to the file that owns their subject in `tests/distributions/`. An algebraic
      reduction to another distribution goes in `identities_test.py`. A numerical-regime fact with no scipy oracle goes
      in `precision_test.py`. If a shared contract already states a fact, it needs no new test; see
      [`tests/README.md`](https://github.com/FBruzzesi/polars-stats/blob/main/tests/README.md) for the file-by-file map.
    * `tests/scipy_parity/<name>_test.py`: one `Case` per method against `scipy.stats.<name>` through the shared
      `_harness.py`. The default absolute tolerance is `1e-12`, relaxed per `Case` to `1e-9` / `1e-6` for erf-based or
      binary-search-`ppf` methods.
    * `tests/distributions/seeded_draws.txt`: record the new distribution's seeded draws. Regenerate the file with
      `POLARS_STATS_UPDATE_SEEDED_DRAWS=1 uv run pytest tests/distributions/seeded_draws_test.py`, and check that the
      diff only adds its lines. If any other line changes, the reproducibility promise is broken.
4. **Update the umbrella issue** when the change merges.

## Numerical stability

**Every method must be accurate in the regime it exists to serve**: `log_sf` exists for the deep tail, so a `log_sf`
that returns `-inf` there does not work, even though every test passes. `log_cdf` composed as `cdf().log()` is a
stopgap, and if you ship one you must justify it.

Never write `isf` as `ppf(1 - q)`, because the loss would happen *before* your code runs. `1 - q` resolves to `1.1e-16`
absolute, so the tail mass is already quantised to `1.1e-16 / q` relative, and no inverse can recover it. Solve against
`q` itself: use a symmetry or a closed form, or enter a two-sided solve from the other end.

**A composed method inherits the weakest part's range, and the composition is often wider than the part**: `std()`
defaults to `variance().sqrt()`, and a variance that correctly overflows can hide a standard deviation that does
not. Find the domain of the composed quantity, not the domain of its parts.

**Reassociate before you use log space or a branch**: a density computed as `exp(log_pdf)` is correct in the subnormal
range, but it loses one to two orders of magnitude everywhere else, because `exp(log(rate))` does not round-trip to
`rate`. It then needs a threshold, and `when/then/otherwise` evaluates both sides. `(rate * exp(t / 2)) * exp(t / 2)` is
the same product with no branch and no threshold constant. Rearrange so that the one unavoidable rounding happens last.
The halves form rounds twice where `rate * exp(t / 2)` is subnormal and the answer is not, which needs
`exp(t / 2) > 1`. Where that loss matters, split both factors into mantissa and exponent, as `ldexp_exp` does.

**The test suite cannot catch this for you**: it has three structural blind spots, and each one has let a real defect
through:

* parity grids are finite and curated, so they never probe the extreme regime;
* `scipy` is not a valid oracle in the tails: its own `logcdf` / `logsf` are naive for the incomplete-beta and
    incomplete-gamma families, so parity *passes* while both libraries return `-inf`;
* property tests assert shape, not accuracy: a value that is relatively wrong by `1e-3` can still be monotonic and
    integrate to one.

**Choose the oracle deliberately, and say which one you used and why**: use `scipy` where it is finite and known to be
accurate. Beyond that, use `mpmath` at high precision, or an exact closed-form identity. Never assert against a `scipy`
value that is itself saturated. An oracle for a *discrete* inverse needs exact rational arithmetic, because a rounding
there becomes a jump between support points and not a small error.

**Fix the algorithm, or document the caveat**: there is no third option. Caveats go in
[Numerical accuracy](explanation/accuracy.md), quantified with a regime and a magnitude ("relative error
`~1.1e-16 / q`", not "may be inaccurate in the tails"). That page is the only place for them: do not add per-class
docstring blocks, and do not state the same limit in several places. **A runtime warning is never the fix**: it cannot
fire per-row from inside the engine, and a Python-side scalar-only warning would break the scalar/column symmetry that
the architecture guarantees.

**Claim a tolerance and justify it**: `1e-12` for elementary closed forms, `1e-10` for special-function methods
(`2e-10` through `erfc`, which is what `statrs` holds), `1e-9` for log-scale, `1e-8` for a support-sum
entropy, `1e-6` or integer-valued for a discrete binary-search `ppf`. A relaxed tolerance needs a one-line
reason in the `Case`.

**`statrs`' `inverse_cdf` is not a safe default**: for the discrete families it is a binary search, so its parity
tolerance is the search's convergence and not a formula's. State the `1e-6` loosening in the `Case`. Where it is *not* a
binary search, it has been wrong in several ways. It was off by `8.7e-10` for `Gamma(2, 1)` at `q = 1e-30`, whose
quantile is `1.4e-15`. For `Beta` it panicked, hung *and* saturated. Copy this pattern: a bounded solve with every
Newton proposal clamped into a bisection bracket. `IncompleteGamma::solve_ln_quantile` in
`src/maths/incomplete_gamma.rs` is one.

**Run `make audit` for a new distribution**, and add its oracle to the registry in `tools/accuracy/audit.py`. A
distribution absent from the audit is unaudited, as one absent from `tests/_registry.py` is untested; `make audit` fails
on a distribution with no oracle. Never limit the sweep to the regime where the implementation is known to be good,
because the sweep then cannot find the defect. Sweep extreme *parameters* too, not only extreme inputs.

**Ask what class a finding belongs to before you close it**: treat "this method is exempt" as a hypothesis to probe, not
an argument to accept. Both rules come from real defects. A `pdf`-in-log-space defect was fixed once and found again
elsewhere. Three distributions were cleared from the `isf` fix by reasoning, and each one failed the first probe aimed
at it.

**Where the recipes live**:

* `exponential.rs`'s `derive_ln_sf`: an exact closed form.
* `exponential.rs`'s `derive_cdf`: the `sinh` identity that replaces `expm1`.
* `_lognormal.py`'s `_std`: `1 - exp(-t)` through `tanh`, because Polars has no `expm1`.
* `exponential.rs`'s `derive_ln_cdf` and `uniform.rs`'s `derive_ln_cdf`: `log1p` on the near-certain side.
* `geometric.rs`'s `smallest_support_point`: the one-ulp tie rule of a discrete inverse, decided in the log domain that
    both sides entered through.
* `normal.rs`'s `ln_erfc`: a special function ported to log space, the pattern for the hard cases.
* `derive_isf` in `normal.rs` (a symmetry) and `lognormal.rs` (composing one).
* `Sides::read_at` in `mod.rs` with `pareto.rs`'s and `weibull.rs`'s `log_ratio`: one distribution read as another on a
    transformed variate. The transform is formed from an exact difference, so the support edge keeps its digits.
* `weibull.rs`'s `second_moment_terms`: a difference of two special-function values, replaced by its own series where
    the two cancel. The crossover is where the direct form still has the digits that the series keeps.
* `maths/incomplete_gamma.rs`'s `IncompleteGamma`: a special function that `statrs` has, re-derived where its own form
    cancels. The prefactor is read off Stirling's formula. The smaller tail is computed directly and the other as its
    complement. The bulk at a large shape is Temme's uniform expansion. The inverse is Newton in `ln t` inside a bracket
    that holds for every shape.

## Conventions

Prose, in PRs and docs: no em dashes or double hyphens (use commas, colons, or parentheses); lead with the answer;
state uncertainty explicitly; end non-trivial answers with a short "Blind spots" section.

Code: KISS and YAGNI; production-grade type hints and explicit error handling. Write no comments by default; add one
only when the *why* is not obvious. Do not refactor speculatively. Do not add backwards-compatibility shims unless
asked. Do not add the `DistKind` dispatch macro (rejected for v1, see
[Design notes](explanation/design.md#one-rust-file-per-distribution-one-plugin-function-per-method-that-needs-rust)).

Tests: assert on `pl.Series` / `pl.DataFrame` via `polars.testing`, not Python lists. For random output, assert the null
mask, not values. You can read a scalar result with `.item(...)` and compare it via `pytest.approx`. scipy parity stays
on `numpy` `assert_allclose`.

Git: one change per distribution; commit messages mirror the existing history (`feat:`, `fix:`, `refactor:`). Do not
use destructive git operations without explicit approval.
