use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use statrs::consts::{LN_SQRT_2PI, SQRT_2PI};
use statrs::distribution::LogNormal;

use crate::distributions::{
    coerce_f64, normal, standardise, validated_pair, value_keyed_ternary, ParamDomain, ParamPair,
    ScalarParams,
};
use crate::rng::{
    sample_by_index, sample_per_row_ternary, samples_by_index, samples_f64_output,
    samples_per_row_ternary, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

const MU: ParamDomain = ParamDomain::finite("mu");
const SIGMA: ParamDomain = ParamDomain::positive("sigma");

fn check_params(mu: &Float64Chunked, sigma: &Float64Chunked) -> PolarsResult<()> {
    MU.check_column(mu)?;
    SIGMA.check_column(sigma)
}

fn build_dist(mu: f64, sigma: f64) -> PolarsResult<LogNormal> {
    LogNormal::new(mu, sigma).map_err(|e| polars_err!(ComputeError: "{e}"))
}

#[derive(serde::Deserialize)]
struct LogNormalParams {
    mu: f64,
    sigma: f64,
}

impl ScalarParams<2> for LogNormalParams {
    const DOMAINS: [ParamDomain; 2] = [MU, SIGMA];

    fn args(&self) -> [f64; 2] {
        [self.mu, self.sigma]
    }
}

fn value_keyed<Body>(inputs: &[Series], body: Body) -> PolarsResult<Series>
where
    Body: Fn(&LogNormal, f64) -> Option<f64>,
{
    value_keyed_ternary(
        inputs,
        coerce_f64,
        coerce_f64,
        check_params,
        build_dist,
        body,
    )
}

#[polars_expr(output_type=Float64)]
fn lognormal_sigma(inputs: &[Series]) -> PolarsResult<Series> {
    validated_pair(inputs, coerce_f64, check_params)
}

#[inline]
fn draw(dist: &LogNormal, rng: &mut impl rand::Rng) -> f64 {
    RandDistribution::sample(dist, rng)
}

#[polars_expr(output_type=Float64)]
fn lognormal_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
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
fn lognormal_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<LogNormalParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn lognormal_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<LogNormalParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn lognormal_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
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

/// `exp(-z^2 / 2) / (v sqrt(2 pi) sigma)`, `z = (ln(v) - mu) / sigma`, while the mass and every product of the
/// denominator are normal floats, `exp` of the log density past them; `0` at `v <= 0` and `v = inf`.
fn pdf_value(dist: &LogNormal, v: f64) -> Option<f64> {
    if v <= 0.0 || v.is_infinite() {
        return Some(0.0);
    }
    let sigma = dist.scale();
    let z = standardise(dist.location(), sigma, v.ln());
    let mass = (-0.5 * z * z).exp();
    let scaled = v * SQRT_2PI;
    let normaliser = scaled * sigma;
    if mass.is_normal() && scaled.is_normal() && normaliser.is_normal() {
        Some(mass / normaliser)
    } else {
        ln_pdf_value(dist, v).map(f64::exp)
    }
}

/// `-z^2 / 2 - ln(sqrt(2 pi)) - ln(v sigma)`, the last a sum of logs where the product leaves the normal range; `-inf` at
/// `v <= 0` and `v = inf`.
fn ln_pdf_value(dist: &LogNormal, v: f64) -> Option<f64> {
    if v <= 0.0 || v.is_infinite() {
        return Some(f64::NEG_INFINITY);
    }
    let sigma = dist.scale();
    let z = standardise(dist.location(), sigma, v.ln());
    let scale = v * sigma;
    let ln_scale = if scale.is_normal() {
        scale.ln()
    } else {
        v.ln() + sigma.ln()
    };
    Some(-0.5 * z * z - LN_SQRT_2PI - ln_scale)
}

/// The normal's cdf at `ln(v)`; `0` off the support (`v <= 0`).
fn cdf_value(dist: &LogNormal, v: f64) -> Option<f64> {
    if v <= 0.0 {
        Some(0.0)
    } else {
        Some(normal::cdf_at(dist.location(), dist.scale(), v.ln()))
    }
}

/// The normal's sf at `ln(v)`; `1` off the support (`v <= 0`).
fn sf_value(dist: &LogNormal, v: f64) -> Option<f64> {
    if v <= 0.0 {
        Some(1.0)
    } else {
        Some(normal::sf_at(dist.location(), dist.scale(), v.ln()))
    }
}

/// The normal's stable log-cdf at `ln(v)`; `-inf` off the support (`v <= 0`).
fn ln_cdf_value(dist: &LogNormal, v: f64) -> Option<f64> {
    if v <= 0.0 {
        Some(f64::NEG_INFINITY)
    } else {
        Some(normal::ln_cdf_at(dist.location(), dist.scale(), v.ln()))
    }
}

/// The normal's stable log-sf at `ln(v)`; `0` off the support (`v <= 0`).
fn ln_sf_value(dist: &LogNormal, v: f64) -> Option<f64> {
    if v <= 0.0 {
        Some(0.0)
    } else {
        Some(normal::ln_sf_at(dist.location(), dist.scale(), v.ln()))
    }
}

/// The normal's [`normal::ppf_at`] exponentiated; the endpoints map to `0` and `+inf`.
fn ppf_value(dist: &LogNormal, q: f64) -> Option<f64> {
    normal::ppf_at(dist.location(), dist.scale(), q).map(f64::exp)
}

/// The normal's [`normal::isf_at`] exponentiated, so the tail is solved on `q` itself rather than
/// through `ppf(1 - q)`. `exp` turns the normal's absolute error at the quantile into a relative one
/// here, so a large `sigma` amplifies it.
fn isf_value(dist: &LogNormal, q: f64) -> Option<f64> {
    normal::isf_at(dist.location(), dist.scale(), q).map(f64::exp)
}

#[polars_expr(output_type=Float64)]
fn lognormal_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, sf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_isf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, isf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_pdf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_pdf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_cdf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_sf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, sf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_cdf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_sf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ppf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn lognormal_isf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, isf_value)
}
