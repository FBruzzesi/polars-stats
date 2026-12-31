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
mod tail_methods;
pub mod triangular;
pub mod uniform;
pub mod weibull;

use std::borrow::Cow;

use polars::prelude::arity::{try_binary_elementwise, unary_elementwise};
use polars::prelude::*;
use polars_arrow::array::PrimitiveArray;
use polars_arrow::bitmap::{Bitmap, MutableBitmap};
use polars_arrow::compute::utils::{combine_validities_and, combine_validities_and3};
use polars_arrow::datatypes::ArrowDataType;
use polars_core::utils::{align_chunks_binary, align_chunks_ternary};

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

/// [`coerce_f64`] for a plugin that returns the column itself, in a buffer `input` does not share: some polars versions
/// compute `output - other` in the output's buffer, which would overwrite the user's column.
pub(crate) fn coerce_f64_owned(input: &Series) -> PolarsResult<Float64Chunked> {
    let mut column = coerce_f64(input)?;
    // Copies a buffer that is shared or came over FFI, and keeps one that the cast allocated.
    column.apply_mut(|x| x);
    Ok(column)
}

/// The integer counterpart of [`coerce_f64`]. A float dtype is refused even when every value is null,
/// because a cast would truncate `2.7` to `2`. The strict cast reports values outside the range.
pub(crate) fn coerce_i64(input: &Series) -> PolarsResult<Int64Chunked> {
    let dtype = input.dtype();
    if dtype == &DataType::Null {
        return Ok(input.cast(&DataType::Int64)?.i64()?.clone());
    }
    if !dtype.is_integer() {
        let msg = format!(
            "'{}' must be an integer column (Int*, UInt*), got {dtype}: cast it explicitly with \
             `.cast(pl.Int64)`. Casting it here would silently truncate a fractional value",
            input.name()
        );
        return Err(PolarsError::InvalidOperation(msg.into()));
    }
    let cast = input.strict_cast(&DataType::Int64).map_err(|e| {
        PolarsError::InvalidOperation(
            format!("'{}' must hold integers that fit in i64: {e}", input.name()).into(),
        )
    })?;
    Ok(cast.i64()?.clone())
}

/// What one float parameter must satisfy on its own. Every rule spells finiteness because the
/// `statrs` constructors do not (`Normal::new(0.0, f64::INFINITY)` is `Ok`).
#[derive(Clone, Copy, serde::Deserialize)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Rule {
    Finite,
    Positive,
    Probability,
    PositiveProbability,
}

impl Rule {
    #[inline(always)]
    pub(crate) fn accepts(self, x: f64) -> bool {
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
                let pairs = a_chunk.values().iter().zip(b_chunk.values().iter());
                match combine_validities_and(a_chunk.validity(), b_chunk.validity()) {
                    Some(present) if present.unset_bits() > 0 => {
                        pairs.zip(&present).fold(true, |ok, ((&a, &b), present)| {
                            ok & (!present | Self::accepts(a, b))
                        })
                    },
                    _ => pairs.fold(true, |ok, (&a, &b)| ok & Self::accepts(a, b)),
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
    let param = coerce_f64_owned(&inputs[0])?;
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

/// The two-parameter validator plugin: the second parameter where both are present, null elsewhere. Python may only test
/// it for null, because it can share that parameter's buffer (see [`coerce_f64_owned`]).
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

/// A distribution's float parameters and their rules, which the constant and the column checks both read. An
/// instance holds the constants a `_scalar` twin deserialises from its kwargs.
///
/// `value_keyed` of the arity traits ([`SingleParam`], [`ParamPair`], [`ParamTriple`]) ends in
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

    /// [`Self::check_joint`] over columns of one length. Override both or neither.
    fn check_joint_columns(_columns: [&Float64Chunked; N]) -> PolarsResult<()> {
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
    /// [`ScalarParams::check`] over columns of one length: the same rules in the same order.
    fn check_columns(a: &Float64Chunked, b: &Float64Chunked) -> PolarsResult<()> {
        let [a_domain, b_domain] = Self::DOMAINS;
        a_domain.check_column(a)?;
        b_domain.check_column(b)?;
        Self::check_joint_columns([a, b])
    }

    /// [`Self::value_keyed`] over parameter columns: `derive` runs once per row.
    fn value_keyed_columns<Branches>(
        inputs: &[Series],
        derive: impl Fn(f64, f64) -> Branches,
        select: impl Fn(&Branches, f64) -> Option<f64>,
    ) -> PolarsResult<Series> {
        value_keyed_ternary(
            inputs,
            coerce_f64,
            coerce_f64,
            Self::check_columns,
            |a, b| Ok(derive(a, b)),
            select,
        )
    }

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
}

impl<P: ScalarParams<2>> ParamPair for P {}

pub(crate) trait ParamTriple: ScalarParams<3> {
    /// [`ParamPair::check_columns`] over three columns.
    fn check_columns(
        a: &Float64Chunked,
        b: &Float64Chunked,
        c: &Float64Chunked,
    ) -> PolarsResult<()> {
        let [a_domain, b_domain, c_domain] = Self::DOMAINS;
        a_domain.check_column(a)?;
        b_domain.check_column(b)?;
        c_domain.check_column(c)?;
        Self::check_joint_columns([a, b, c])
    }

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

/// The three-parameter validator plugin: the third parameter where all three are present, null elsewhere, after
/// `check_params`' pass over the three columns. Python may only test it for null, as with [`validated_pair`].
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
