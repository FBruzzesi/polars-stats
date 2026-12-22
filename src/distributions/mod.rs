//! Shared drivers behind every `#[polars_expr]` in the distribution files.
//!
//! A plugin is a one-line shell over one driver here or in `crate::rng`; the driver owns input
//! alignment, the dtype gate, the parameter domain pass, null propagation and the row loop. Driver
//! names count plugin inputs: `value_keyed_binary` takes `(value, param)`, `value_keyed_ternary`
//! takes `(value, a, b)`, `value_keyed_quaternary` takes `(value, a, b, c)`.
//!
//! Contracts every driver keeps:
//!
//! * A null in any input nulls the row before the body runs.
//! * A `NaN` evaluation point is `NaN`, for every method including `ppf`, and never reaches a body:
//!   `NaN < 0.0` is false and `NaN.floor() as u64` is `0`, which would make Binomial answer a confident
//!   `P(X <= 0)`.
//! * An invalid parameter raises `ComputeError` from a pass over the whole column, before any row is
//!   built, so it raises beside a null or `NaN` point too.
//! * When every parameter is length 1 ([`params_are_constant`]) it is checked and built once and the
//!   value column takes [`value_keyed_scalar`], the same path the kwargs `_scalar` twins take. A null
//!   constant falls through to the row loop, which nulls every row and still runs the value dtype gate.

pub mod bernoulli;
pub mod beta;
pub mod binomial;
pub mod cauchy;
pub mod chi;
pub mod chisquared;
pub mod discrete_uniform;
pub mod exponential;
pub mod gamma;
pub mod geometric;
pub mod gumbel;
pub mod inverse_gamma;
pub mod laplace;
pub mod lognormal;
pub mod negative_binomial;
pub mod normal;
pub mod pareto;
pub mod poisson;
pub mod students_t;
pub mod triangular;
pub mod uniform;
pub mod weibull;

use std::borrow::Cow;
use std::cell::Cell;
use std::f64::consts::{LN_2, SQRT_2};

use polars::prelude::arity::{try_binary_elementwise, unary_elementwise};
use polars::prelude::*;
use polars_arrow::array::{Array as _, PrimitiveArray};
use polars_arrow::bitmap::{Bitmap, MutableBitmap};
use polars_arrow::compute::utils::{combine_validities_and, combine_validities_and3};
use polars_arrow::datatypes::ArrowDataType;
use polars_core::utils::{align_chunks_binary, align_chunks_ternary};
use statrs::function::erf::erfc_inv;

/// Broadcast every length-1 input up to the call's row count, and reject lengths that cannot align.
///
/// Polars broadcasts nothing into a plugin and the `*_elementwise` kernels truncate to their shortest
/// input, so every multi-input plugin calls this before any cast. Length-1 inputs never set the row
/// count: an all-length-1 call stays length 1, and a 0-row frame beside a `pl.lit` stays empty.
pub(crate) fn align_inputs(inputs: &[Series]) -> PolarsResult<Cow<'_, [Series]>> {
    let mut anchor: Option<&Series> = None;
    let mut needs_broadcast = false;

    for input in inputs {
        if input.len() == 1 {
            needs_broadcast = true;
        } else if let Some(anchor) = anchor {
            polars_ensure!(
                input.len() == anchor.len(),
                ShapeMismatch:
                "inputs have incompatible lengths: '{}' has length {} but '{}' has length {}. \
                 Every input must share one length, or be length 1 to broadcast",
                anchor.name(), anchor.len(), input.name(), input.len()
            );
        } else {
            anchor = Some(input);
        }
    }

    let row_count = match anchor {
        Some(anchor) if needs_broadcast => anchor.len(),
        _ => return Ok(Cow::Borrowed(inputs)),
    };

    Ok(Cow::Owned(
        inputs
            .iter()
            .map(|input| {
                if input.len() == 1 {
                    input.new_from_index(0, row_count)
                } else {
                    input.clone()
                }
            })
            .collect(),
    ))
}

/// Every parameter (every input after the evaluation point) is length 1: a `pl.lit`, or an
/// aggregate whose length polars only knows once it has run.
pub(crate) fn params_are_constant(inputs: &[Series]) -> bool {
    inputs[1..].iter().all(|param| param.len() == 1)
}

/// The dtype gate every evaluation point and float parameter passes: `Int*`, `UInt*`, `Float*` and
/// `Decimal` cast to `Float64`, a `Null`-typed column to all-null, anything else raises. Polars' own
/// cast would read `Boolean` as `0` / `1`, parse `String` and take a temporal dtype's integer
/// representation.
pub(crate) fn coerce_f64(input: &Series) -> PolarsResult<Float64Chunked> {
    let dtype = input.dtype();
    polars_ensure!(
        dtype.is_numeric() || dtype.is_null(),
        ComputeError: "'{}' must be a numeric column (Int*, UInt*, Float*, Decimal), got {}",
        input.name(), dtype
    );
    Ok(input.cast(&DataType::Float64)?.f64()?.clone())
}

/// What one float parameter must satisfy on its own. Every rule spells finiteness because the
/// `statrs` constructors do not (`Normal::new(0.0, f64::INFINITY)` is `Ok`).
#[derive(Clone, Copy)]
pub(crate) enum Rule {
    Finite,
    Positive,
    Probability,
    PositiveProbability,
}

impl Rule {
    #[inline(always)]
    fn accepts(self, x: f64) -> bool {
        match self {
            Self::Finite => x.is_finite(),
            Self::Positive => x.is_finite() && x > 0.0,
            Self::Probability => x.is_finite() && (0.0..=1.0).contains(&x),
            Self::PositiveProbability => x.is_finite() && x > 0.0 && x <= 1.0,
        }
    }

    /// Read as "`name` must be {describe}".
    fn describe(self) -> &'static str {
        match self {
            Self::Finite => "finite",
            Self::Positive => "finite and strictly positive",
            Self::Probability => "in [0, 1]",
            Self::PositiveProbability => "in (0, 1]",
        }
    }
}

pub(crate) struct ParamDomain {
    pub(crate) name: &'static str,
    pub(crate) rule: Rule,
}

impl ParamDomain {
    pub(crate) const fn finite(name: &'static str) -> Self {
        Self {
            name,
            rule: Rule::Finite,
        }
    }

    pub(crate) const fn positive(name: &'static str) -> Self {
        Self {
            name,
            rule: Rule::Positive,
        }
    }

    pub(crate) const fn probability(name: &'static str) -> Self {
        Self {
            name,
            rule: Rule::Probability,
        }
    }

    pub(crate) fn check(&self, value: f64) -> PolarsResult<()> {
        polars_ensure!(
            self.rule.accepts(value),
            ComputeError: "{} must be {}, got {}", self.name, self.rule.describe(), value
        );
        Ok(())
    }

    /// Nulls are skipped: a missing parameter is a missing answer, not an invalid one.
    pub(crate) fn check_column(&self, column: &Float64Chunked) -> PolarsResult<()> {
        // A constant rule per arm, so each fold gets its own inlined `accepts`.
        let all_valid = match self.rule {
            Rule::Finite => all_present_accepted(column, |x| Rule::Finite.accepts(x)),
            Rule::Positive => all_present_accepted(column, |x| Rule::Positive.accepts(x)),
            Rule::Probability => all_present_accepted(column, |x| Rule::Probability.accepts(x)),
            Rule::PositiveProbability => {
                all_present_accepted(column, |x| Rule::PositiveProbability.accepts(x))
            },
        };
        if all_valid {
            return Ok(());
        }
        column
            .iter()
            .flatten()
            .try_for_each(|value| self.check(value))
    }
}

/// Whether every non-null value of `column` passes. A null slot's backing value is unspecified (in
/// practice `0.0`), so the validity bitmap masks it out.
fn all_present_accepted(column: &Float64Chunked, accepts: impl Fn(f64) -> bool) -> bool {
    // `fold` with `&`, not `all`: without an early exit the loop vectorises.
    column.downcast_iter().all(|chunk| {
        let values = chunk.values().iter();
        match chunk.validity() {
            Some(validity) if validity.unset_bits() > 0 => values
                .zip(validity)
                .fold(true, |ok, (&v, present)| ok & (!present | accepts(v))),
            _ => values.fold(true, |ok, &v| ok & accepts(v)),
        }
    })
}

/// What two parameters must satisfy together, checked only where both are present. Implemented by
/// one unit struct per joint rule, so the column pass is monomorphised over `accepts`.
pub(crate) trait PairDomain {
    type Native: NumericNative;
    const NAMES: (&'static str, &'static str);
    /// Read as "`NAMES.1` must be {DESCRIPTION}".
    const DESCRIPTION: &'static str;

    fn accepts(a: Self::Native, b: Self::Native) -> bool;

    fn check(a: Self::Native, b: Self::Native) -> PolarsResult<()> {
        let (a_name, b_name) = Self::NAMES;
        polars_ensure!(
            Self::accepts(a, b),
            ComputeError: "{} must be {}, got {}={}, {}={}", b_name, Self::DESCRIPTION, a_name, a, b_name, b
        );
        Ok(())
    }

    /// `a` and `b` must have one length; their chunk layouts may differ.
    fn check_columns<T>(a: &ChunkedArray<T>, b: &ChunkedArray<T>) -> PolarsResult<()>
    where
        T: PolarsNumericType<Native = Self::Native>,
    {
        let (a_aligned, b_aligned) = align_chunks_binary(a, b);
        let all_valid = a_aligned
            .downcast_iter()
            .zip(b_aligned.downcast_iter())
            .all(|(a_chunk, b_chunk)| {
                if a_chunk.null_count() == 0 && b_chunk.null_count() == 0 {
                    let pairs = a_chunk.values().iter().zip(b_chunk.values().iter());
                    pairs.fold(true, |ok, (&a, &b)| ok & Self::accepts(a, b))
                } else {
                    a_chunk.iter().zip(b_chunk.iter()).all(|pair| match pair {
                        (Some(&a), Some(&b)) => Self::accepts(a, b),
                        _ => true,
                    })
                }
            });
        if all_valid {
            return Ok(());
        }
        a.iter().zip(b.iter()).try_for_each(|pair| match pair {
            (Some(a), Some(b)) => Self::check(a, b),
            _ => Ok(()),
        })
    }
}

/// The one-parameter validator plugin: the parameter unchanged after `domain`'s column pass, nulls
/// included. The Python moments derive from it, so an invalid parameter raises there too.
pub(crate) fn validated_param(inputs: &[Series], domain: &ParamDomain) -> PolarsResult<Series> {
    let param = coerce_f64(&inputs[0])?;
    domain.check_column(&param)?;
    Ok(param.into_series())
}

/// Two parameters and no evaluation point: `body(a, b)` per row, null where either is null, after
/// `check_params`'s pass over both columns. Backs the two-parameter moments with no closed form
/// (`entropy`). The output is named after the first input.
pub(crate) fn param_keyed<A, B, CoerceA, CoerceB, Check, Body>(
    inputs: &[Series],
    coerce_a: CoerceA,
    coerce_b: CoerceB,
    check_params: Check,
    body: Body,
) -> PolarsResult<Series>
where
    A: PolarsNumericType,
    B: PolarsNumericType,
    CoerceA: Fn(&Series) -> PolarsResult<ChunkedArray<A>>,
    CoerceB: Fn(&Series) -> PolarsResult<ChunkedArray<B>>,
    Check: Fn(&ChunkedArray<A>, &ChunkedArray<B>) -> PolarsResult<()>,
    Body: Fn(A::Native, B::Native) -> PolarsResult<f64>,
{
    let inputs = align_inputs(inputs)?;
    let a = coerce_a(&inputs[0])?;
    let b = coerce_b(&inputs[1])?;
    check_params(&a, &b)?;

    let out: Float64Chunked = try_binary_elementwise(&a, &b, |a, b| match (a, b) {
        (Some(a), Some(b)) => body(a, b).map(Some),
        _ => Ok(None),
    })?;
    Ok(out.into_series())
}

/// A two-parameter moment: `formula(a, b)` per row through [`param_keyed`], so it validates, nulls and broadcasts
/// as the validators do, and divides exactly where polars would multiply a column by a scalar's reciprocal.
pub(crate) fn moment(
    inputs: &[Series],
    check_params: impl Fn(&Float64Chunked, &Float64Chunked) -> PolarsResult<()>,
    formula: impl Fn(f64, f64) -> f64,
) -> PolarsResult<Series> {
    param_keyed(inputs, coerce_f64, coerce_f64, check_params, |a, b| {
        Ok(formula(a, b))
    })
}

/// A one-parameter moment: `formula(param)` per row after the domain pass, null where `param` is. `unary_elementwise`,
/// not `apply_values`, which runs the formula on null slots too.
pub(crate) fn single_param_moment(
    inputs: &[Series],
    domain: &ParamDomain,
    formula: impl Fn(f64) -> f64,
) -> PolarsResult<Series> {
    let param = coerce_f64(&inputs[0])?;
    domain.check_column(&param)?;
    let out: Float64Chunked = unary_elementwise(&param, |row| row.map(&formula));
    Ok(out.into_series())
}

/// `column` nulled wherever `other` is, over `column`'s own value buffers. Both must have one length.
fn with_nulls_of<T: PolarsNumericType>(
    column: Float64Chunked,
    other: &ChunkedArray<T>,
) -> Float64Chunked {
    if other.null_count() == 0 {
        return column;
    }
    let (column, other) = align_chunks_binary(&column, other);
    let chunks = column
        .downcast_iter()
        .zip(other.downcast_iter())
        .map(|(chunk, other)| {
            let validity = combine_validities_and(chunk.validity(), other.validity());
            chunk.clone().with_validity(validity)
        });
    Float64Chunked::from_chunk_iter(column.name().clone(), chunks)
}

/// The two-parameter validator plugin: the second parameter where both are present, null elsewhere.
pub(crate) fn validated_pair<A, CoerceA, Check>(
    inputs: &[Series],
    coerce_a: CoerceA,
    check_params: Check,
) -> PolarsResult<Series>
where
    A: PolarsNumericType,
    CoerceA: Fn(&Series) -> PolarsResult<ChunkedArray<A>>,
    Check: Fn(&ChunkedArray<A>, &Float64Chunked) -> PolarsResult<()>,
{
    let inputs = align_inputs(inputs)?;
    let a = coerce_a(&inputs[0])?;
    let b = coerce_f64(&inputs[1])?;
    check_params(&a, &b)?;

    let validated = with_nulls_of(b, &a);
    Ok(validated.with_name(a.name().clone()).into_series())
}

/// The constant-parameter value-keyed path: `body(state, value)` over the evaluation column, with
/// `state` built once by the caller. Both the kwargs `_scalar` twins and the drivers' constant branch
/// call this, so the two spellings of a constant parameterisation run one instantiation.
pub(crate) fn value_keyed_scalar<State, Body>(
    value: &Series,
    state: &State,
    body: Body,
) -> PolarsResult<Series>
where
    Body: Fn(&State, f64) -> Option<f64>,
{
    let value = coerce_f64(value)?;
    let out: Float64Chunked = unary_elementwise(&value, |point| {
        point.and_then(|v| {
            if v.is_nan() {
                Some(f64::NAN)
            } else {
                body(state, v)
            }
        })
    });
    Ok(out.into_series())
}

/// The constant parameters a `_scalar` twin deserialises from its kwargs, checked once per call.
///
/// Every method of the arity traits ([`SingleParam`], [`ParamPair`], [`ParamTriple`]) ends in
/// [`value_keyed_scalar`], the instantiation the column driver's length-1 branch runs, so the kwargs
/// and length-1 spellings of a constant parameterisation agree bit for bit.
pub(crate) trait ScalarParams<const N: usize> {
    /// One domain per parameter, in [`Self::args`] order.
    const DOMAINS: [ParamDomain; N];

    /// The parameters in `_param_exprs` order.
    fn args(&self) -> [f64; N];

    /// The rules that span parameters, run after every parameter passed its own domain.
    fn check_joint(&self) -> PolarsResult<()> {
        Ok(())
    }

    fn check(&self) -> PolarsResult<()> {
        Self::DOMAINS
            .iter()
            .zip(self.args())
            .try_for_each(|(domain, value)| domain.check(value))?;
        self.check_joint()
    }
}

pub(crate) trait SingleParam: ScalarParams<1> {
    fn build<State>(&self, build: impl FnOnce(f64) -> PolarsResult<State>) -> PolarsResult<State> {
        self.check()?;
        let [a] = self.args();
        build(a)
    }

    fn value_keyed<Branches>(
        &self,
        value: &Series,
        derive: impl FnOnce(f64) -> Branches,
        select: impl Fn(&Branches, f64) -> Option<f64>,
    ) -> PolarsResult<Series> {
        self.check()?;
        let [a] = self.args();
        value_keyed_scalar(value, &derive(a), select)
    }
}

impl<P: ScalarParams<1>> SingleParam for P {}

pub(crate) trait ParamPair: ScalarParams<2> {
    fn build<State>(
        &self,
        build: impl FnOnce(f64, f64) -> PolarsResult<State>,
    ) -> PolarsResult<State> {
        self.check()?;
        let [a, b] = self.args();
        build(a, b)
    }

    fn value_keyed<Branches>(
        &self,
        value: &Series,
        derive: impl FnOnce(f64, f64) -> Branches,
        select: impl Fn(&Branches, f64) -> Option<f64>,
    ) -> PolarsResult<Series> {
        self.check()?;
        let [a, b] = self.args();
        value_keyed_scalar(value, &derive(a, b), select)
    }

    /// [`Self::value_keyed`] for a constructor that can fail, as `statrs`' do.
    fn try_value_keyed<State>(
        &self,
        value: &Series,
        build: impl FnOnce(f64, f64) -> PolarsResult<State>,
        body: impl Fn(&State, f64) -> Option<f64>,
    ) -> PolarsResult<Series> {
        value_keyed_scalar(value, &self.build(build)?, body)
    }
}

impl<P: ScalarParams<2>> ParamPair for P {}

pub(crate) trait ParamTriple: ScalarParams<3> {
    fn build<State>(
        &self,
        build: impl FnOnce(f64, f64, f64) -> PolarsResult<State>,
    ) -> PolarsResult<State> {
        self.check()?;
        let [a, b, c] = self.args();
        build(a, b, c)
    }

    fn value_keyed<Branches>(
        &self,
        value: &Series,
        derive: impl FnOnce(f64, f64, f64) -> Branches,
        select: impl Fn(&Branches, f64) -> Option<f64>,
    ) -> PolarsResult<Series> {
        self.check()?;
        let [a, b, c] = self.args();
        value_keyed_scalar(value, &derive(a, b, c), select)
    }
}

impl<P: ScalarParams<3>> ParamTriple for P {}

/// A `Float64` column written chunk by chunk into one zeroed buffer, whose validity bitmap is
/// allocated at the first null row: a call without a null never builds one.
struct LazyNullOutput {
    values: Vec<f64>,
    /// `None` until a row is null; from then on it covers every row before `chunk_end`.
    validity: Option<MutableBitmap>,
    chunk_end: usize,
}

impl LazyNullOutput {
    fn new(len: usize) -> Self {
        Self {
            values: vec![0.0; len],
            validity: None,
            chunk_end: 0,
        }
    }

    /// Appends one aligned chunk. A row unset in `inputs_valid`, the chunk's combined input
    /// validity, is null and never reaches `answer`; a row `answer` maps to `None` is null too.
    ///
    /// One loop serves chunks with and without nulls so `answer` has one call site to inline into.
    /// `#[inline(never)]` keeps the loop out of the plugin entry, where a large `answer` would stop
    /// inlining its own callees.
    #[inline(never)]
    fn write_chunk<Row>(
        &mut self,
        inputs_valid: Option<Bitmap>,
        rows: impl ExactSizeIterator<Item = Row>,
        answer: impl Fn(Row) -> PolarsResult<Option<f64>>,
    ) -> PolarsResult<()> {
        let chunk_start = self.chunk_end;
        self.chunk_end += rows.len();
        let inputs_valid = inputs_valid.filter(|valid| valid.unset_bits() > 0);
        match (&inputs_valid, &mut self.validity) {
            (Some(inputs_valid), validity) => validity
                .get_or_insert_with(|| valid_prefix(self.values.len(), chunk_start))
                .extend_from_bitmap(inputs_valid),
            (None, Some(validity)) => validity.extend_constant(self.chunk_end - chunk_start, true),
            (None, None) => {},
        }
        let (capacity, chunk_end) = (self.values.len(), self.chunk_end);
        let slots = self.values[chunk_start..chunk_end].iter_mut();
        for (offset, (slot, row)) in slots.zip(rows).enumerate() {
            if inputs_valid
                .as_ref()
                .is_some_and(|valid| !valid.get_bit(offset))
            {
                continue;
            }
            match answer(row)? {
                Some(value) => *slot = value,
                None => mark_null(
                    &mut self.validity,
                    capacity,
                    chunk_end,
                    chunk_start + offset,
                ),
            }
        }
        Ok(())
    }

    fn finish(self, name: PlSmallStr) -> Float64Chunked {
        let validity = self.validity.map(Into::into);
        let array = PrimitiveArray::new(ArrowDataType::Float64, self.values.into(), validity);
        Float64Chunked::with_chunk(name, array)
    }
}

/// A validity bitmap with room for `capacity` rows and its first `len` set.
fn valid_prefix(capacity: usize, len: usize) -> MutableBitmap {
    let mut validity = MutableBitmap::with_capacity(capacity);
    validity.extend_constant(len, true);
    validity
}

#[cold]
#[inline(never)]
fn mark_null(validity: &mut Option<MutableBitmap>, capacity: usize, chunk_end: usize, row: usize) {
    validity
        .get_or_insert_with(|| valid_prefix(capacity, chunk_end))
        .set(row, false);
}

/// Value-keyed driver over `(value, param)`: `build` turns the parameter into the per-row state
/// (`statrs` distribution or closed-form branch table) and `body` evaluates it at the point.
///
/// `build` and `body` stay generic `Fn`s so they monomorphise into the row loop; a `&dyn Fn` or a
/// `fn` pointer would cost an indirect call per row.
pub(crate) fn value_keyed_binary<State, Build, Body>(
    inputs: &[Series],
    domain: &ParamDomain,
    build: Build,
    body: Body,
) -> PolarsResult<Series>
where
    Build: Fn(f64) -> PolarsResult<State>,
    Body: Fn(&State, f64) -> Option<f64>,
{
    if params_are_constant(inputs) {
        let param = coerce_f64(&inputs[1])?;
        domain.check_column(&param)?;
        if let Some(param) = param.get(0) {
            return value_keyed_scalar(&inputs[0], &build(param)?, body);
        }
    }

    let inputs = align_inputs(inputs)?;
    let value = coerce_f64(&inputs[0])?;
    let param = coerce_f64(&inputs[1])?;
    domain.check_column(&param)?;

    let (value, param) = align_chunks_binary(&value, &param);
    let mut out = LazyNullOutput::new(value.len());
    for (value_chunk, param_chunk) in value.downcast_iter().zip(param.downcast_iter()) {
        let inputs_valid = combine_validities_and(value_chunk.validity(), param_chunk.validity());
        let rows = value_chunk.values().iter().zip(param_chunk.values().iter());
        out.write_chunk(inputs_valid, rows, |(&value, &param)| {
            if value.is_nan() {
                return Ok(Some(f64::NAN));
            }
            Ok(body(&build(param)?, value))
        })?;
    }
    Ok(out.finish(value.name().clone()).into_series())
}

/// Value-keyed driver over `(value, a, b)`. Each parameter has its own coercer, so a mixed
/// `(UInt64, Float64)` parameterisation (Binomial's `n` beside its `p`) fits; `check_params` is the
/// caller's pass over both columns, each alone and the pair together.
pub(crate) fn value_keyed_ternary<A, B, State, CoerceA, CoerceB, Check, Build, Body>(
    inputs: &[Series],
    coerce_a: CoerceA,
    coerce_b: CoerceB,
    check_params: Check,
    build: Build,
    body: Body,
) -> PolarsResult<Series>
where
    A: PolarsNumericType,
    B: PolarsNumericType,
    CoerceA: Fn(&Series) -> PolarsResult<ChunkedArray<A>>,
    CoerceB: Fn(&Series) -> PolarsResult<ChunkedArray<B>>,
    Check: Fn(&ChunkedArray<A>, &ChunkedArray<B>) -> PolarsResult<()>,
    Build: Fn(A::Native, B::Native) -> PolarsResult<State>,
    Body: Fn(&State, f64) -> Option<f64>,
{
    if params_are_constant(inputs) {
        let (a, b) = (coerce_a(&inputs[1])?, coerce_b(&inputs[2])?);
        check_params(&a, &b)?;
        if let Some((a, b)) = a.get(0).zip(b.get(0)) {
            return value_keyed_scalar(&inputs[0], &build(a, b)?, body);
        }
    }

    let inputs = align_inputs(inputs)?;
    let value = coerce_f64(&inputs[0])?;
    let a = coerce_a(&inputs[1])?;
    let b = coerce_b(&inputs[2])?;
    check_params(&a, &b)?;

    let (value, a, b) = align_chunks_ternary(&value, &a, &b);
    let mut out = LazyNullOutput::new(value.len());
    let chunks = value.downcast_iter().zip(a.downcast_iter());
    for ((value_chunk, a_chunk), b_chunk) in chunks.zip(b.downcast_iter()) {
        let inputs_valid = combine_validities_and3(
            value_chunk.validity(),
            a_chunk.validity(),
            b_chunk.validity(),
        );
        let pairs = value_chunk.values().iter().zip(a_chunk.values().iter());
        let rows = pairs.zip(b_chunk.values().iter());
        out.write_chunk(inputs_valid, rows, |((&value, &a), &b)| {
            if value.is_nan() {
                return Ok(Some(f64::NAN));
            }
            Ok(body(&build(a, b)?, value))
        })?;
    }
    Ok(out.finish(value.name().clone()).into_series())
}

/// Value-keyed driver over `(value, a, b, c)`, three float parameters; `check_params` is the caller's pass over the
/// three columns, each alone and together.
pub(crate) fn value_keyed_quaternary<State, Check, Build, Body>(
    inputs: &[Series],
    check_params: Check,
    build: Build,
    body: Body,
) -> PolarsResult<Series>
where
    Check: Fn(&Float64Chunked, &Float64Chunked, &Float64Chunked) -> PolarsResult<()>,
    Build: Fn(f64, f64, f64) -> PolarsResult<State>,
    Body: Fn(&State, f64) -> Option<f64>,
{
    if params_are_constant(inputs) {
        let a = coerce_f64(&inputs[1])?;
        let b = coerce_f64(&inputs[2])?;
        let c = coerce_f64(&inputs[3])?;
        check_params(&a, &b, &c)?;
        if let (Some(a), Some(b), Some(c)) = (a.get(0), b.get(0), c.get(0)) {
            return value_keyed_scalar(&inputs[0], &build(a, b, c)?, body);
        }
    }

    let inputs = align_inputs(inputs)?;
    let value = coerce_f64(&inputs[0])?;
    let a = coerce_f64(&inputs[1])?;
    let b = coerce_f64(&inputs[2])?;
    let c = coerce_f64(&inputs[3])?;
    check_params(&a, &b, &c)?;

    let (value, a, b) = align_chunks_ternary(&value, &a, &b);
    let c = c.rechunk().match_chunks(value.chunk_lengths());
    let mut out = LazyNullOutput::new(value.len());
    let chunks = value.downcast_iter().zip(a.downcast_iter());
    let chunks = chunks.zip(b.downcast_iter()).zip(c.downcast_iter());
    for (((value_chunk, a_chunk), b_chunk), c_chunk) in chunks {
        let three_valid = combine_validities_and3(
            value_chunk.validity(),
            a_chunk.validity(),
            b_chunk.validity(),
        );
        let inputs_valid = combine_validities_and(three_valid.as_ref(), c_chunk.validity());
        let rows = value_chunk.values().iter().zip(a_chunk.values().iter());
        let rows = rows
            .zip(b_chunk.values().iter())
            .zip(c_chunk.values().iter());
        out.write_chunk(inputs_valid, rows, |(((&value, &a), &b), &c)| {
            if value.is_nan() {
                return Ok(Some(f64::NAN));
            }
            Ok(body(&build(a, b, c)?, value))
        })?;
    }
    Ok(out.finish(value.name().clone()).into_series())
}

/// [`value_keyed_binary`] for a closed form: `derive` turns the parameter into the method's branch
/// table and cannot fail, `select` picks the branch the point lands on. `derive` runs once per call
/// on a constant parameter and once per row on a column.
pub(crate) fn value_keyed_derived_binary<Branches, Derive, Select>(
    inputs: &[Series],
    domain: &ParamDomain,
    derive: Derive,
    select: Select,
) -> PolarsResult<Series>
where
    Derive: Fn(f64) -> Branches,
    Select: Fn(&Branches, f64) -> Option<f64>,
{
    value_keyed_binary(inputs, domain, |param| Ok(derive(param)), select)
}

/// [`value_keyed_ternary`] for a closed form over two float parameters.
pub(crate) fn value_keyed_derived_ternary<Branches, Check, Derive, Select>(
    inputs: &[Series],
    check_params: Check,
    derive: Derive,
    select: Select,
) -> PolarsResult<Series>
where
    Check: Fn(&Float64Chunked, &Float64Chunked) -> PolarsResult<()>,
    Derive: Fn(f64, f64) -> Branches,
    Select: Fn(&Branches, f64) -> Option<f64>,
{
    value_keyed_ternary(
        inputs,
        coerce_f64,
        coerce_f64,
        check_params,
        |a, b| Ok(derive(a, b)),
        select,
    )
}

/// The three-parameter validator plugin: the third parameter where all three are present, null elsewhere, after
/// `check_params`' pass over the three columns.
pub(crate) fn validated_triple<Check>(
    inputs: &[Series],
    check_params: Check,
) -> PolarsResult<Series>
where
    Check: Fn(&Float64Chunked, &Float64Chunked, &Float64Chunked) -> PolarsResult<()>,
{
    let inputs = align_inputs(inputs)?;
    let a = coerce_f64(&inputs[0])?;
    let b = coerce_f64(&inputs[1])?;
    let c = coerce_f64(&inputs[2])?;
    check_params(&a, &b, &c)?;

    let validated = with_nulls_of(with_nulls_of(c, &a), &b);
    Ok(validated.with_name(a.name().clone()).into_series())
}

/// `2^-53`, below which `t^2 / 2` is under half an ulp of `t` and `exp(t) - 1` is `t` itself. The
/// identity in [`expm1`] agrees down to `t ~ 4.5e-308` and then halves `t` into the subnormals,
/// which costs its last bit and flushes the smallest subnormal to `0`, so `t` is returned outright.
const EXPM1_IS_IDENTITY_BELOW: f64 = 1.1102230246251565e-16;

/// `exp(t) - 1` as `2 exp(t / 2) sinh(t / 2)`, which has no subtraction to cancel. Not
/// `f64::exp_m1`, which differs by one ulp on roughly a fifth of the left tail; `_base.expm1` spells
/// the same identity for the moments assembled in Polars. `sinh(t / 2)` overflows above `|t| ~ 1420`;
/// every caller crosses to a direct form long before that.
#[inline]
pub(crate) fn expm1(t: f64) -> f64 {
    if t.abs() < EXPM1_IS_IDENTITY_BELOW {
        return t;
    }
    let half = t / 2.0;
    2.0 * half.exp() * half.sinh()
}

/// `ln|exp(t) - 1|` as `ln(2) + t / 2 + ln|sinh(t / 2)|`: [`expm1`] read term by term on the log
/// scale, so the rounding stays relative where `expm1(t).ln()` would round the answer away. The
/// absolute value carries `t < 0`, where this is the log of `1 - exp(t)`.
#[inline]
pub(crate) fn ln_abs_expm1(t: f64) -> f64 {
    let half = t / 2.0;
    std::f64::consts::LN_2 + half + half.sinh().abs().ln()
}

/// A closed form on a support with a lower bound: a constant below `floor`, the parameter's arm on
/// `[floor, inf)`.
pub(crate) struct Sides<Arm> {
    pub(crate) floor: f64,
    pub(crate) below_support: f64,
    pub(crate) on_support: Arm,
}

impl<Arm: Fn(f64) -> f64> Sides<Arm> {
    /// A bare `<`, so `-0.0` sits where `0.0` does; a `NaN` point never reaches here.
    pub(crate) fn at(&self, value: f64) -> Option<f64> {
        Some(if value < self.floor {
            self.below_support
        } else {
            (self.on_support)(value)
        })
    }

    /// The same form read at `transform(x)` on `[floor, inf)`, its below-support constant kept: one
    /// distribution as another on a transformed variate.
    pub(crate) fn read_at(
        self,
        floor: f64,
        transform: impl Fn(f64) -> f64,
    ) -> Sides<impl Fn(f64) -> f64> {
        let on_support = self.on_support;
        Sides {
            floor,
            below_support: self.below_support,
            on_support: move |x: f64| on_support(transform(x)),
        }
    }
}

/// `ln(a / b)` for positive `a` and `b`: from the quotient where it is normal, and from `ln a - ln b` only where it is
/// not, since that difference is `|ln a| eps` off where the two cancel, `6e-14` relative at `a = 1e-300`.
#[inline]
pub(crate) fn ln_quotient(a: f64, b: f64) -> f64 {
    let quotient = a / b;
    if quotient.is_normal() {
        quotient.ln()
    } else {
        a.ln() - b.ln()
    }
}

/// A support-sum term below this fraction of the sum so far ends that direction of the sum.
const ENTROPY_TERM_FRACTION: f64 = f64::EPSILON / 2.0;

/// Shannon entropy (nats), `-sum p ln p` over the support `0..=support_max`, from `mode` outward, each mass from
/// `ln_mass`. The terms fall with the masses away from the mode, except where a mass exceeds `1 / e`; each term is
/// added before the stopping test, which steps over that one rise.
pub(crate) fn entropy_from_the_mode(
    ln_mass: impl Fn(f64) -> f64,
    mode: f64,
    support_max: f64,
) -> f64 {
    let entropy_term = |k: f64| {
        let ln_p = ln_mass(k);
        -ln_p.exp() * ln_p
    };
    let mut sum = entropy_term(mode);
    for direction in [-1.0, 1.0] {
        let mut k = mode + direction;
        while (0.0..=support_max).contains(&k) {
            let term = entropy_term(k);
            sum += term;
            if term <= ENTROPY_TERM_FRACTION * sum {
                break;
            }
            k += direction;
        }
    }
    sum
}

/// `c_0 + c_1 x + c_2 x^2 + ...` by Horner's rule.
pub(crate) fn polynomial(coefficients: &[f64], x: f64) -> f64 {
    coefficients
        .iter()
        .rev()
        .fold(0.0, |acc, coefficient| acc * x + coefficient)
}

/// `scale * exp(t)` within 1.5 ulp of the exact value wherever it is a finite `f64`, a subnormal `scale`
/// included: [`ldexp_exp`] on `scale`'s exact split `m 2^e`. For a zero or non-finite `scale` it is the
/// IEEE product.
pub(crate) fn scale_exp(scale: f64, t: f64) -> f64 {
    if !(scale.is_finite() && scale != 0.0) {
        return scale * t.exp();
    }
    let (mantissa, exponent) = frexp(scale);
    ldexp_exp(mantissa, exponent, t)
}

/// `mantissa 2^exponent exp(t)` for `|mantissa|` in `[0.5, 4)` and `|exponent| <= 2200`, within 1.5 ulp of
/// the exact value wherever it is a finite `f64`, though `2^exponent` and `exp(t)` may each leave `f64`.
/// `t = n ln 2 + r` is split exactly, so only `mantissa exp(r)` rounds, and `2^(exponent + n)` rounds again
/// only where the result is subnormal. Past `|t| = 3000` the result is `0` or infinite, and there it is
/// `mantissa exp(t)`. `n` is floored, not rounded, so `r` keeps one sign: the macOS `exp` costs three times
/// as much on arguments of mixed sign.
pub(crate) fn ldexp_exp(mantissa: f64, exponent: i32, t: f64) -> f64 {
    if t.abs() > 3000.0 {
        return mantissa * t.exp();
    }
    let n = (t * std::f64::consts::LOG2_E).floor();
    let r = (t - n * LN2_HI) - n * LN2_LO;
    let power = (exponent + n as i32).clamp(-1080, 1030);
    let half_power = power / 2;
    mantissa * r.exp() * power_of_two(half_power) * power_of_two(power - half_power)
}

/// fdlibm's split of `ln 2`: `LN2_HI` has 32 significant bits, so `n * LN2_HI` is exact for `|n| < 2^21`.
const LN2_HI: f64 = 6.931_471_803_691_238e-1;
const LN2_LO: f64 = 1.908_214_929_270_587_7e-10;

/// `x = m 2^e` with `|m|` in `[0.5, 1)`, exactly, for a finite nonzero `x`.
pub(crate) fn frexp(x: f64) -> (f64, i32) {
    let (x, lift) = if x.abs() < f64::MIN_POSITIVE {
        (x * power_of_two(64), 64)
    } else {
        (x, 0)
    };
    let bits = x.to_bits();
    let biased_exponent = ((bits >> 52) & 0x7ff) as i32;
    let mantissa = f64::from_bits(bits & !(0x7ff << 52) | (1022 << 52));
    (mantissa, biased_exponent - 1022 - lift)
}

/// `2^k` for `k` in `[-1022, 1023]`.
fn power_of_two(k: i32) -> f64 {
    f64::from_bits(((k + 1023) as u64) << 52)
}

/// Which tail of a regularized incomplete gamma or beta: `Lower` is `P(a, t)` or `I_x(a, b)`, `Upper` its
/// complement.
#[derive(Clone, Copy, PartialEq)]
enum Tail {
    Lower,
    Upper,
}

impl Tail {
    const fn complement(self) -> Self {
        match self {
            Self::Lower => Self::Upper,
            Self::Upper => Self::Lower,
        }
    }

    /// `(P, ln P)` for this tail once its point has overflowed: all of the mass for the lower tail, none for the upper.
    const fn past_overflow(self) -> (f64, f64) {
        match self {
            Self::Lower => (1.0, 0.0),
            Self::Upper => (0.0, f64::NEG_INFINITY),
        }
    }
}

/// The smaller of the two tails at a point, on the log scale; the other one is its complement.
struct Tails {
    /// The log of the prefactor the tails' series share: `ln(t^a e^-t / Gamma(a + 1))` for the incomplete
    /// gamma, `ln(x^a y^b / B(a, b))` for the incomplete beta.
    ln_prefactor: f64,
    smaller: Tail,
    ln_smaller: f64,
}

impl Tails {
    fn ln_probability(&self, tail: Tail) -> f64 {
        if self.smaller == tail {
            self.ln_smaller
        } else {
            (-self.ln_smaller.exp()).ln_1p()
        }
    }

    /// The complement is `-expm1` of the smaller tail's log only while that tail is not small: the
    /// `sinh` identity behind [`expm1`] overflows past `|ln| ~ 1420`, and below `e^-1` the plain
    /// `1 - exp` has nothing to cancel.
    fn probability(&self, tail: Tail) -> f64 {
        if self.smaller == tail {
            self.ln_smaller.exp()
        } else if self.ln_smaller > -1.0 {
            -expm1(self.ln_smaller)
        } else {
            1.0 - self.ln_smaller.exp()
        }
    }
}

/// Relative slack on the discrete inverses' step comparison. The tails are compared as logs, where it is an absolute
/// slack, so `cdf(k)` or `sf(k)` itself inverts to `k` whichever way its last ulp rounded. Once the tail compared is
/// `1 - q` below about `5e-5`, the rounding of `q` exceeds the slack and the answer can be `k + 1`.
const STEP_TOLERANCE: f64 = 1e-12;

/// The smallest support point `k` with `P(X <= k) >= level` when `tail` is `cdf`, or with `P(X > k) <= level`
/// otherwise, for `level` in `[0, 1]` and `tails_at(k)` the two tails at `k` (`None` where the whole mass is at or
/// below `k`, `+inf` included). Past `level = 1/2` it compares the other tail at `ln(1 - level)`, exact by Sterbenz,
/// so the comparison is always on the smaller tail. A target of `ln 0` is the support edge: `ppf(0)` and `isf(1)` are
/// `0`, `ppf(1)` and `isf(0)` are `+inf`. `seed_at(z)`, `z` the normal quantile of the cdf level, starts the search; a
/// `NaN` seed starts it at `0`. A tail that evaluates to `NaN` makes the answer `NaN`.
fn discrete_quantile(
    tails_at: impl Fn(f64) -> Option<Tails>,
    cdf: Tail,
    tail: Tail,
    level: f64,
    seed_at: impl Fn(f64) -> f64,
) -> f64 {
    let (smaller, ln_target) = if level <= 0.5 {
        (tail, level.ln())
    } else {
        (tail.complement(), (-level).ln_1p())
    };
    if ln_target == f64::NEG_INFINITY {
        return if smaller == cdf { 0.0 } else { f64::INFINITY };
    }
    let z = SQRT_2 * erfc_inv(2.0 * level);
    let seed = seed_at(if tail == cdf { -z } else { z });
    let seed = if seed.is_nan() {
        0.0
    } else {
        seed.ceil().clamp(0.0, f64::MAX)
    };
    let unresolved = Cell::new(false);
    let reached = |k: f64| {
        unresolved.get()
            || tails_at(k).is_none_or(|tails| {
                let ln_probability = tails.ln_probability(smaller);
                if ln_probability.is_nan() {
                    unresolved.set(true);
                    true
                } else if smaller == cdf {
                    ln_probability >= ln_target - STEP_TOLERANCE
                } else {
                    ln_probability <= ln_target + STEP_TOLERANCE
                }
            })
    };
    let k = smallest_support_point(reached, seed);
    if unresolved.get() {
        f64::NAN
    } else {
        k
    }
}

/// The smallest support point `k >= 0` with `reached(k)`, for a `reached` that is monotone in `k` and holds at
/// `+inf`: the discrete inverses' search, seeded near the answer.
///
/// The gallop out from `seed` starts at one float spacing, so no step vanishes above `2^53`. Down, it stops at
/// `0`; up, it ends because `reached(+inf)`, and the doubling step gets there within about 1100 evaluations. The
/// bisection ends once no float lies strictly inside the bracket, within about 2100 more.
fn smallest_support_point(reached: impl Fn(f64) -> bool, seed: f64) -> f64 {
    let mut step = (seed * f64::EPSILON).max(1.0);
    let (mut lo, mut hi) = if reached(seed) {
        let mut hi = seed;
        loop {
            if hi == 0.0 {
                return 0.0;
            }
            let below = (hi - step).max(0.0);
            if !reached(below) {
                break (below, hi);
            }
            hi = below;
            step *= 2.0;
        }
    } else {
        let mut lo = seed;
        loop {
            let above = lo + step;
            if reached(above) {
                break (lo, above);
            }
            lo = above;
            step *= 2.0;
        }
    };
    loop {
        let mid = (lo + (hi - lo) / 2.0).floor();
        if mid <= lo || mid >= hi {
            return hi;
        }
        if reached(mid) {
            hi = mid;
        } else {
            lo = mid;
        }
    }
}

/// A count distribution whose `P(X <= k)` is one tail of a regularized incomplete gamma or beta.
trait DiscreteTails {
    /// The tail that is `P(X <= k)`; its complement is `P(X > k)`.
    const CDF: Tail;

    /// Both tails at a point `k >= 0`, or `None` where the whole mass is at or below `k`, `+inf` included.
    fn tails_at(&self, k: f64) -> Option<Tails>;

    /// `ln P(X = k)` at a support point.
    fn ln_mass(&self, k: f64) -> f64;

    /// The smallest `k` with `P(X <= k) >= level` for [`Self::CDF`], or with `P(X > k) <= level` otherwise.
    fn quantile(&self, tail: Tail, level: f64) -> f64;
}

/// `-inf` off the support: below `0`, a non-integral point, and `+inf`, which `floor` keeps integral.
fn discrete_ln_pmf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    Some(if k >= 0.0 && k.floor() == k && k.is_finite() {
        dist.ln_mass(k)
    } else {
        f64::NEG_INFINITY
    })
}

fn discrete_pmf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    discrete_ln_pmf(dist, k).map(f64::exp)
}

fn discrete_cdf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    Some(if k < 0.0 {
        0.0
    } else {
        dist.tails_at(k)
            .map_or(1.0, |tails| tails.probability(D::CDF))
    })
}

fn discrete_ln_cdf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    Some(if k < 0.0 {
        f64::NEG_INFINITY
    } else {
        dist.tails_at(k)
            .map_or(0.0, |tails| tails.ln_probability(D::CDF))
    })
}

fn discrete_sf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    Some(if k < 0.0 {
        1.0
    } else {
        dist.tails_at(k)
            .map_or(0.0, |tails| tails.probability(D::CDF.complement()))
    })
}

fn discrete_ln_sf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    Some(if k < 0.0 {
        0.0
    } else {
        dist.tails_at(k).map_or(f64::NEG_INFINITY, |tails| {
            tails.ln_probability(D::CDF.complement())
        })
    })
}

fn discrete_ppf<D: DiscreteTails>(dist: &D, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(D::CDF, q), q)
}

fn discrete_isf<D: DiscreteTails>(dist: &D, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(D::CDF.complement(), q), q)
}

/// A continuous distribution on `x > 0` whose `P(X <= x)` is one tail of a regularized incomplete function read at a
/// transformed point `t`.
trait PositiveTails {
    /// The tail that is `P(X <= x)`; its complement is `P(X > x)`.
    const CDF: Tail;

    /// Both tails at `x > 0`, or `None` where `t` overflows, which leaves the lower tail `1` and the upper `0`.
    fn tails_at(&self, x: f64) -> Option<Tails>;

    /// The `x` where `tail` is `q`, for `q` in `[0, 1]`.
    fn quantile(&self, tail: Tail, q: f64) -> f64;
}

fn positive_cdf<D: PositiveTails>(dist: &D, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        0.0
    } else {
        dist.tails_at(x)
            .map_or(D::CDF.past_overflow().0, |tails| tails.probability(D::CDF))
    })
}

fn positive_ln_cdf<D: PositiveTails>(dist: &D, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        f64::NEG_INFINITY
    } else {
        dist.tails_at(x).map_or(D::CDF.past_overflow().1, |tails| {
            tails.ln_probability(D::CDF)
        })
    })
}

fn positive_sf<D: PositiveTails>(dist: &D, x: f64) -> Option<f64> {
    let tail = D::CDF.complement();
    Some(if x <= 0.0 {
        1.0
    } else {
        dist.tails_at(x)
            .map_or(tail.past_overflow().0, |tails| tails.probability(tail))
    })
}

fn positive_ln_sf<D: PositiveTails>(dist: &D, x: f64) -> Option<f64> {
    let tail = D::CDF.complement();
    Some(if x <= 0.0 {
        0.0
    } else {
        dist.tails_at(x)
            .map_or(tail.past_overflow().1, |tails| tails.ln_probability(tail))
    })
}

fn positive_ppf<D: PositiveTails>(dist: &D, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(D::CDF, q), q)
}

fn positive_isf<D: PositiveTails>(dist: &D, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(D::CDF.complement(), q), q)
}

/// `(value - loc) / scale`, or `value / scale - loc / scale` where the distance overflows (`value` and `loc` of
/// opposite signs near `f64::MAX`). An infinite `value` is its own answer: the split form reads `inf - inf` once
/// `loc / scale` overflows. That arm is `#[cold]`, which keeps it out of the row loop.
#[inline]
pub(crate) fn standardise(loc: f64, scale: f64, value: f64) -> f64 {
    let distance = value - loc;
    if distance.is_finite() {
        distance / scale
    } else {
        standardise_overflowed(loc, scale, value)
    }
}

#[cold]
#[inline(never)]
fn standardise_overflowed(loc: f64, scale: f64, value: f64) -> f64 {
    if value.is_infinite() {
        value
    } else {
        value / scale - loc / scale
    }
}

/// `z = distance / scale` kept as the pair, for a form that survives the quotient over- or underflowing. Both are in
/// units of `e^ln_unit`: `1`, or `2` where `value - loc` overflows. Halving always would drop the last bit of a
/// subnormal `scale`.
#[derive(Clone, Copy)]
pub(crate) struct UndividedZ {
    pub(crate) distance: f64,
    pub(crate) scale: f64,
    pub(crate) ln_unit: f64,
}

impl UndividedZ {
    #[inline]
    pub(crate) fn new(loc: f64, scale: f64, value: f64) -> Self {
        let distance = value - loc;
        if distance.is_finite() {
            Self {
                distance,
                scale,
                ln_unit: 0.0,
            }
        } else {
            Self::overflowed(loc, scale, value)
        }
    }

    #[cold]
    #[inline(never)]
    fn overflowed(loc: f64, scale: f64, value: f64) -> Self {
        Self {
            distance: 0.5 * value - 0.5 * loc,
            scale: 0.5 * scale,
            ln_unit: LN_2,
        }
    }

    /// The pair at `2 loc - value`, whose cdf is the sf at `value` for a symmetric distribution.
    #[inline]
    pub(crate) fn mirrored(self) -> Self {
        Self {
            distance: -self.distance,
            ..self
        }
    }

    /// `ln|value - loc|`, finite where the difference is not.
    #[inline]
    pub(crate) fn ln_distance(self) -> f64 {
        self.distance.abs().ln() + self.ln_unit
    }
}

/// `loc + scale z`, the inverse of [`standardise`], split the same way where `scale z` overflows; an infinite `z`
/// keeps the direct form.
#[inline]
pub(crate) fn unstandardise(loc: f64, scale: f64, z: f64) -> f64 {
    let offset = scale * z;
    if offset.is_finite() || z.is_infinite() {
        loc + offset
    } else {
        scale * (loc / scale + z)
    }
}

/// The `select` of a closed form whose support is the whole line, so there is no branch to pick.
#[inline]
pub(crate) fn on_the_line<Arm: Fn(f64) -> f64>(arm: &Arm, value: f64) -> Option<f64> {
    Some(arm(value))
}

/// The `select` every inverse shares: the arm on `[0, 1]`, null outside it. `-0.0` is inside.
#[inline]
pub(crate) fn on_unit_interval<Arm: Fn(f64) -> f64>(arm: &Arm, quantile: f64) -> Option<f64> {
    (0.0..=1.0).contains(&quantile).then(|| arm(quantile))
}

/// The step budget, past which [`bracketed_newton`] answers `NaN` rather than an unconverged iterate. Only a
/// pathological seed spends it on bisection.
const MAX_NEWTON_STEPS: usize = 200;

/// Two Newton steps in a row, `p` then `s`, put the next one at about `s^3 / p^2`. Once that is below
/// this fraction of the tolerance the iterate is returned without the evaluation that would only
/// confirm it; after a bisection there is no `p` and the iteration runs on.
const SETTLED_STEP_FRACTION: f64 = 1.0 / 1024.0;

/// The root of an increasing `residual(u)` in `[lo, hi]`, by Newton with every proposal that leaves the bracket
/// (or is `NaN`) replaced by bisection. `residual_and_slope(u)` returns the residual and its derivative. `NaN` on a
/// `NaN` residual or past [`MAX_NEWTON_STEPS`]; never an unconverged iterate.
pub(crate) fn bracketed_newton(
    seed: f64,
    mut lo: f64,
    mut hi: f64,
    residual_and_slope: impl Fn(f64) -> (f64, f64),
) -> f64 {
    let mut u = seed.max(lo).min(hi);
    let mut previous_step: f64 = 0.0;
    for _ in 0..MAX_NEWTON_STEPS {
        let (residual, slope) = residual_and_slope(u);
        if residual.is_nan() {
            return f64::NAN;
        }
        if residual == 0.0 {
            return u;
        }
        if residual < 0.0 {
            lo = u;
        } else {
            hi = u;
        }
        let newton = u - residual / slope;
        let step = (newton - u).abs();
        let tolerance = f64::EPSILON * u.abs().max(1.0);
        if step <= tolerance {
            return newton;
        }
        if hi - lo <= 4.0 * tolerance {
            return u;
        }
        if newton.is_nan() || newton <= lo || newton >= hi {
            u = 0.5 * (lo + hi);
            previous_step = 0.0;
            continue;
        }
        if step.powi(3) <= SETTLED_STEP_FRACTION * tolerance * previous_step.powi(2) {
            return newton;
        }
        u = newton;
        previous_step = step;
    }
    f64::NAN
}
