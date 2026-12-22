//! The density, the tails and the quantiles of `Beta(a, b)` read the incomplete beta at `x`, and
//! `entropy` and the samplers run statrs.

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use statrs::distribution::Beta;
use statrs::statistics::Distribution as StatrsDistribution;

use crate::distributions::{
    coerce_f64, on_unit_interval, param_keyed, validated_pair, value_keyed_derived_ternary,
    ParamDomain, ParamPair, ScalarParams,
};
use crate::maths::incomplete_beta::IncompleteBeta;
use crate::maths::tails::Tail;
use crate::rng::{
    sample_by_index, sample_per_row_ternary, samples_by_index, samples_f64_output,
    samples_per_row_ternary, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

const A: ParamDomain = ParamDomain::positive("a");
const B: ParamDomain = ParamDomain::positive("b");

fn check_params(a: &Float64Chunked, b: &Float64Chunked) -> PolarsResult<()> {
    A.check_column(a)?;
    B.check_column(b)
}

fn build_dist(a: f64, b: f64) -> PolarsResult<Beta> {
    Beta::new(a, b).map_err(|e| polars_err!(ComputeError: "{e}"))
}

#[derive(serde::Deserialize)]
struct BetaParams {
    a: f64,
    b: f64,
}

impl ScalarParams<2> for BetaParams {
    const DOMAINS: [ParamDomain; 2] = [A, B];

    fn args(&self) -> [f64; 2] {
        [self.a, self.b]
    }
}

#[polars_expr(output_type=Float64)]
fn beta_params(inputs: &[Series]) -> PolarsResult<Series> {
    validated_pair(inputs, coerce_f64, check_params)
}

#[inline]
fn draw(dist: &Beta, rng: &mut impl rand::Rng) -> f64 {
    RandDistribution::sample(dist, rng)
}

#[polars_expr(output_type=Float64)]
fn beta_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
    sample_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        check_params,
        build_dist,
        draw,
    )
}

#[polars_expr(output_type=Float64)]
fn beta_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<BetaParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn beta_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<BetaParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn beta_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
    samples_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        check_params,
        build_dist,
        draw,
    )
}

/// The density outside the open interval: `0` past either end, and at an end the one-sided limit its shape sets,
/// `+inf` below `1`, the other shape at `1`, `0` above. `None` inside.
fn boundary_density(beta: &IncompleteBeta, x: f64) -> Option<f64> {
    let limit = |shape: f64, other_shape: f64| {
        if shape < 1.0 {
            f64::INFINITY
        } else if shape == 1.0 {
            other_shape
        } else {
            0.0
        }
    };
    if x == 0.0 {
        Some(limit(beta.a, beta.b))
    } else if x == 1.0 {
        Some(limit(beta.b, beta.a))
    } else {
        (!(0.0..=1.0).contains(&x)).then_some(0.0)
    }
}

fn pdf_value(beta: &IncompleteBeta, x: f64) -> Option<f64> {
    Some(boundary_density(beta, x).unwrap_or_else(|| beta.ln_density(x, 1.0 - x).exp()))
}

fn ln_pdf_value(beta: &IncompleteBeta, x: f64) -> Option<f64> {
    Some(boundary_density(beta, x).map_or_else(|| beta.ln_density(x, 1.0 - x), f64::ln))
}

fn cdf_value(beta: &IncompleteBeta, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        0.0
    } else if x >= 1.0 {
        1.0
    } else {
        beta.tails(x, 1.0 - x).probability(Tail::Lower)
    })
}

fn sf_value(beta: &IncompleteBeta, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        1.0
    } else if x >= 1.0 {
        0.0
    } else {
        beta.tails(x, 1.0 - x).probability(Tail::Upper)
    })
}

fn ln_cdf_value(beta: &IncompleteBeta, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        f64::NEG_INFINITY
    } else if x >= 1.0 {
        0.0
    } else {
        beta.tails(x, 1.0 - x).ln_probability(Tail::Lower)
    })
}

fn ln_sf_value(beta: &IncompleteBeta, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        0.0
    } else if x >= 1.0 {
        f64::NEG_INFINITY
    } else {
        beta.tails(x, 1.0 - x).ln_probability(Tail::Upper)
    })
}

fn ppf_value(beta: &IncompleteBeta, q: f64) -> Option<f64> {
    on_unit_interval(&|q| beta.quantile(Tail::Lower, q), q)
}

/// Solved on `q` itself, never on `1 - q`.
fn isf_value(beta: &IncompleteBeta, q: f64) -> Option<f64> {
    on_unit_interval(&|q| beta.quantile(Tail::Upper, q), q)
}

#[polars_expr(output_type=Float64)]
fn beta_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, sf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_isf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, isf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_pdf_scalar(inputs: &[Series], kwargs: BetaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], IncompleteBeta::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_pdf_scalar(inputs: &[Series], kwargs: BetaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], IncompleteBeta::new, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_cdf_scalar(inputs: &[Series], kwargs: BetaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], IncompleteBeta::new, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_cdf_scalar(inputs: &[Series], kwargs: BetaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], IncompleteBeta::new, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_sf_scalar(inputs: &[Series], kwargs: BetaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], IncompleteBeta::new, sf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_sf_scalar(inputs: &[Series], kwargs: BetaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], IncompleteBeta::new, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ppf_scalar(inputs: &[Series], kwargs: BetaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], IncompleteBeta::new, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_isf_scalar(inputs: &[Series], kwargs: BetaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], IncompleteBeta::new, isf_value)
}

/// Differential entropy (nats), `ln B(a, b) - (a - 1) psi(a) - (b - 1) psi(b) + (a + b - 2) psi(a + b)`:
/// log-Beta and digamma have no Polars expression to move to.
#[polars_expr(output_type=Float64)]
fn beta_entropy(inputs: &[Series]) -> PolarsResult<Series> {
    param_keyed(inputs, coerce_f64, coerce_f64, check_params, |a, b| {
        Ok(build_dist(a, b)?
            .entropy()
            .expect("Beta::entropy is Some for every valid (a, b)"))
    })
}
