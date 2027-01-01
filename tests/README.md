# Test layout convention

**One registry row per distribution, one file per contract**: a new distribution adds a row to
[`_registry.py`](_registry.py) and inherits every shared contract; it writes new test *files* only for facts that are
genuinely its own.

Tests split by what they assert, into four places:

1. [The registry: `tests/_registry.py`](#1-the-registry-tests_registrypy)
2. [Behavioural contracts: `tests/distributions/`](#2-behavioural-contracts-testsdistributions)
3. [SciPy parity: `tests/scipy_parity/<name>_test.py`](#3-scipy-parity-testsscipy_parityname_testpy)
4. [Property tests: `tests/property/`](#4-property-tests-testsproperty)

A few files sit at the root of `tests/`, outside the four. `type_guard_test.py` checks, per registry row, that
`is_discrete` / `is_continuous` partition the catalogue; `this_test.py` covers `polars_stats.this`;
[`plugin_boundary_dtype_test.py`](plugin_boundary_dtype_test.py) and
[`samples_allocation_test.py`](samples_allocation_test.py) run a subprocess per case, because the abort each guards
against would take pytest down with it, and a new distribution adds nothing to them. `_polars_compat.py` holds the
shims over the polars API differences between the supported floor and the latest release.

## 1. The registry: `tests/_registry.py`

One frozen `DistSpec` per distribution, holding its class, whether it is `continuous`, its parameters (each with a
constructor keyword, a column in the shared contract frame, and a type), a `hypothesis` strategy, one `example`
parameterisation, the evaluation window, the support `bounds`, a discriminating `on_support_point`, the recorded
`sample` dtype, the finite out-of-domain `invalid` table, and the family's mass field (`integration_bounds` for a
continuous row, `support` for a discrete one). Its `FitCase` holds samples with an estimate, with none, and outside the
support, and `fixed_fits` has one more per combination of parameters that `fit` can fix.

[`conftest.py`](conftest.py) delivers it: a test that requests the `spec` fixture runs once per distribution, and
`dist` hangs off it. `contract_frame` and `single_row_frame` are standalone fixtures over the registry's own
`CONTRACT_FRAME`.

Everything else is **derived**, not recorded, so the row stays a table: the six parameter spellings come from
`parameters` (`spec.build("scalar" | "column" | "masked" | "literal" | "series" | "name")`), the density methods from
the family, the off-support points from `bounds`, and the non-finite invalid sweep from the float parameters.

[`distributions/registry_test.py`](distributions/registry_test.py) is the guard: it cross-checks
`polars_stats.__all__` against the rows, so a distribution exported without a row fails a test rather than being
silently skipped.

Seven sparse per-distribution tables sit outside the row, because most distributions have no entry and a field that is
empty more often than not is a bespoke fact wearing a row's clothes. A table more than one module reads lives in
`_registry.py` beside the rows; one only its own test file reads stays in that file.

| Table | Lives in | What it records |
| --- | --- | --- |
| `DEGENERATE` | `_registry.py` | parameterisations where the mass collapses onto one point |
| `ULP_TOLERANT_MOMENTS` | `_registry.py` | the `(spec, moment)` pairs that are not bit-exact across routings |
| `UNDEFINED_MOMENTS` | `_registry.py` | the `(spec, moment)` pairs with no value, pinned to null on every valid row |
| `UNIMPLEMENTED_MOMENTS` | `_registry.py` | the `(spec, moment)` pairs that raise `NotImplementedError`, skipped by the shared moment contracts |
| `_DENSITY_AT_ENDPOINT` | `support_test.py` | the density *at* a finite support endpoint |
| `_STD_IS_NOT_THE_ROOT` | `moments_test.py` | the specs whose direct-form `std` is not bit-exactly `variance().sqrt()` |
| `_PASS_THROUGH_MOMENTS` | `moments_test.py` | the `(spec, moment)` pairs that return a parameter unchanged, so keep its column's dtype |

None is invisible. Six are keyed by `DistributionName`, and each `DEGENERATE` entry names its distribution as one,
so a mistyped name is a type error. `registry_test.py` also ties the four in `_registry.py` back to `ALL_SPECS`, and
`_DENSITY_AT_ENDPOINT` is asserted present whenever the support has a finite endpoint.

## 2. Behavioural contracts: `tests/distributions/`

Flat, one file per contract, asserting behaviour a numeric match against SciPy cannot see. Most are parametrised over
the registry; `identities_test.py` and `precision_test.py` hold bespoke facts and are not.

| File | Contract |
| --- | --- |
| `validation_test.py` | an invalid parameter raises and names its rule; a null one nulls that row only; a null or `NaN` evaluation point; a null row, in any input and in any chunk, leaves every other row unchanged; the numeric and integer dtype gates |
| `support_test.py` | outside the support the answers are saturated constants, and a finite endpoint of a continuous support is already saturated; `support()` returns the recorded bounds, null only on a null-parameter row |
| `inverse_test.py` | `ppf(0)` / `ppf(1)` are the support bounds, and a discrete inverse is integer-valued |
| `interval_test.py` | `interval(confidence)` covers at least `confidence`, raises outside `[0, 1]`, and reaches the support at `1` and the median at `0` |
| `as_struct_test.py` | `interval` and `support` with `as_struct=True` hold the bounds of the pair, null as a whole where the pair is null, and raise whether the struct or one field is read |
| `moments_test.py` | `std` is the square root of `variance`, the mean is inside the support, the variance is non-negative, or both are null where `UNDEFINED_MOMENTS` records them; a divergent `Pareto` or `InverseGamma` moment is `+inf` on both routings, and a `StudentsT` one null, `+inf` or finite by `dof` |
| `construct_test.py` | the constructor refuses a wrong scalar *type* and defers every *value* to evaluation |
| `input_unchanged_test.py` | arithmetic on a method leaves the input frame and the expressions beside it unchanged; only older supported polars versions can fail it |
| `naming_test.py` | output names follow polars' first-input rule; a `str` argument means `pl.col(name)` |
| `fast_path_test.py` | the constant-parameter paths refuse and accept exactly what the per-row paths do |
| `sample_test.py`, `samples_test.py` | shape, dtype, per-row independence, support, and a CLT-tolerance mean check; `sample_series` length, name and dtype at `size` 0 and 1, and one draw per position rather than one draw repeated |
| `seeded_draws_test.py` | seeded `sample` / `samples` output matches the committed `seeded_draws.txt` (integers exactly, floats to a relative `1e-12` for libm rounding); regenerating it to change an existing line is a breaking change, adding a new distribution's lines is not |
| `fit_test.py` | `fit` gives one struct per group in every context; bad data raises, a `NaN` gives `NaN`, and a group with no estimate is null or raises under `strict`; the same with `diagnostics=True`, whose `log_likelihood` is the sum of the log densities at the estimate |
| `log_likelihood_test.py` | `log_likelihood` is the sum of the log densities in every context; null for a sample with no values or with a null parameter beside a value, never `0.0` or a partial sum |
| `broadcast_test.py` | length-1 and over-long inputs, in `select` and in partition contexts |
| `identities_test.py` | algebraic reductions between distributions, and a distribution's own symmetry |
| `precision_test.py` | numerical-regime facts with no shared contract and no scipy oracle |

`repr_test.py` and `sampler_args_test.py` are registry-parametrised too, on a single subject each;
`row_index_test.py` and `std_representable_range_test.py` sit outside the registry axis.

**Where a new distribution's bespoke facts go**: an algebraic identity to `identities_test.py`, a numerical-regime
fact to `precision_test.py`, anything else to the file that owns its subject. A fact true of exactly one distribution
stays a bespoke test; it never becomes a registry field.

## 3. SciPy parity: `tests/scipy_parity/<name>_test.py`

One table-driven module per distribution. Each lists its methods as `Case` rows and runs them through the shared
harness in [`_harness.py`](scipy_parity/_harness.py), which compares every method against the matching `scipy.stats`
attribute across a parameter grid. Adding a method is one row; the comparison mechanics (grid selection, Boolean→float
casting, tolerance) are not re-implemented. `fit_test.py` is the exception: it compares the `fit` of every distribution
that has one, without the harness.

Tolerances follow the *upstream implementation*, not aspiration: closed-form methods hold the default absolute `1e-12`,
and methods routed through `erf`/`erfc` or a binary-search `inverse_cdf` pass a relaxed per-`Case` tolerance (the
normal cdf/sf family at `1e-9`, for example). Document any exception inline on the `Case`.

This suite is also *why* most per-distribution value assertions are unnecessary: parity pins the scalar path against
scipy, `property/value_keyed_test.py` pins the other parameter spellings against it bit for bit, and the two compose.

## 4. Property tests: `tests/property/`

Distribution-agnostic invariants under [`hypothesis`](https://hypothesis.readthedocs.io), parametrised over the same
registry (with `@pytest.mark.parametrize("spec", ALL_SPECS)` rather than the fixture, since `@given` cannot draw from a
fixture):

| File | Invariant |
| --- | --- |
| `cdf_test.py` | `0 <= cdf(x) <= 1`, `cdf` non-decreasing in `x`, and `cdf(ppf(q)) ~= q` on the open unit interval (continuous) |
| `pdf_test.py` | the density is non-negative; the trapezoidal integral of `pdf` over the (truncated) support and the sum of `pmf` over the finite support are `~= 1` |
| `ppf_domain_test.py` | `ppf` / `isf` are null outside the unit interval and not null at its closed endpoints |
| `value_dtype_test.py` | every numeric evaluation-point dtype matches `Float64`; a non-numeric value or parameter column fails fast |
| `sample_test.py` | seeded draws reproduce, the constant-parameter samplers draw what the per-row ones do, a `samples` prefix is stable in size and length, null rows stay null without perturbing the others, and `sample_series` draws what `sample` draws over a frame, bit for bit |
| `value_keyed_test.py`, `moment_test.py`, `fast_path_context_test.py` | the constant-parameter path equals the per-row path bit for bit, for values and moments, across polars contexts |

The capped profile in [`conftest.py`](property/conftest.py) (`max_examples`, `deadline=None`) keeps the suite under
the CI budget and non-flaky; raise `max_examples` locally when investigating a failure.
