use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use statrs::consts::SQRT_2PI;
use statrs::distribution::LogNormal;

use crate::distributions::{
    coerce_f64, normal, on_the_line, on_unit_interval, validated_pair, ParamDomain, ParamPair,
    ScalarParams,
};
use crate::fit::{fit_diagnostics, fit_diagnostics_output};
use crate::rng::{
    sample_by_index, sample_per_row_ternary, samples_by_index, samples_f64_output,
    samples_per_row_ternary, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

const MU: ParamDomain = ParamDomain::finite("mu");
const SIGMA: ParamDomain = ParamDomain::positive("sigma");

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

#[polars_expr(output_type=Float64)]
fn lognormal_sigma(inputs: &[Series]) -> PolarsResult<Series> {
    validated_pair(inputs, coerce_f64, LogNormalParams::check_columns)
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
        LogNormalParams::check_columns,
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
        LogNormalParams::check_columns,
        build_dist,
        draw,
    )
}

/// `(ln(v) - mu) / sigma`, whose difference never overflows: `|ln(v)| < 746` at a positive finite `v`.
fn z_score(mu: f64, sigma: f64, v: f64) -> f64 {
    (v.ln() - mu) / sigma
}

/// The normal's log density at `z` and scale `v sigma`, whose log is a sum where the product leaves the normal range.
fn ln_density(z: f64, sigma: f64, v: f64) -> f64 {
    let scale = v * sigma;
    let ln_scale = if scale.is_normal() {
        scale.ln()
    } else {
        v.ln() + sigma.ln()
    };
    normal::ln_density(z, ln_scale)
}

fn derive_ln_pdf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    move |v: f64| {
        if v <= 0.0 || v.is_infinite() {
            f64::NEG_INFINITY
        } else {
            ln_density(z_score(mu, sigma, v), sigma, v)
        }
    }
}

/// `exp(-z^2 / 2) / (v sqrt(2 pi) sigma)`, `z = (ln(v) - mu) / sigma`, while the mass and every product of the
/// denominator are normal floats, `exp` of the log density past them.
fn derive_pdf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    move |v: f64| {
        if v <= 0.0 || v.is_infinite() {
            return 0.0;
        }
        let z = z_score(mu, sigma, v);
        let mass = (-0.5 * z * z).exp();
        let scaled = v * SQRT_2PI;
        let normaliser = scaled * sigma;
        if mass >= f64::MIN_POSITIVE && scaled.is_normal() && normaliser.is_normal() {
            mass / normaliser
        } else {
            ln_density(z, sigma, v).exp()
        }
    }
}

/// The normal's `tail` at `ln(v)`, `off_support` at `v <= 0`.
fn at_ln_value(tail: impl Fn(f64) -> f64, off_support: f64) -> impl Fn(f64) -> f64 {
    move |v: f64| {
        if v <= 0.0 {
            off_support
        } else {
            tail(v.ln())
        }
    }
}

fn derive_cdf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    at_ln_value(normal::derive_cdf(mu, sigma), 0.0)
}

fn derive_sf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    at_ln_value(normal::derive_sf(mu, sigma), 1.0)
}

fn derive_ln_cdf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    at_ln_value(normal::derive_ln_cdf(mu, sigma), f64::NEG_INFINITY)
}

fn derive_ln_sf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    at_ln_value(normal::derive_ln_sf(mu, sigma), 0.0)
}

fn derive_ppf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let normal_ppf = normal::derive_ppf(mu, sigma);
    move |q: f64| normal_ppf(q).exp()
}

/// `exp` turns the normal quantile's absolute error into a relative one, so a large `sigma` amplifies it.
fn derive_isf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let normal_isf = normal::derive_isf(mu, sigma);
    move |q: f64| normal_isf(q).exp()
}

#[polars_expr(output_type=Float64)]
fn lognormal_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    LogNormalParams::value_keyed_columns(inputs, derive_pdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    LogNormalParams::value_keyed_columns(inputs, derive_ln_pdf, on_the_line)
}

#[polars_expr(output_type_func=fit_diagnostics_output)]
fn lognormal_fit_diagnostics(inputs: &[Series]) -> PolarsResult<Series> {
    fit_diagnostics(inputs, |[mu, sigma]| derive_ln_pdf(mu, sigma), on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    LogNormalParams::value_keyed_columns(inputs, derive_cdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_sf(inputs: &[Series]) -> PolarsResult<Series> {
    LogNormalParams::value_keyed_columns(inputs, derive_sf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    LogNormalParams::value_keyed_columns(inputs, derive_ln_cdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    LogNormalParams::value_keyed_columns(inputs, derive_ln_sf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    LogNormalParams::value_keyed_columns(inputs, derive_ppf, on_unit_interval)
}

#[polars_expr(output_type=Float64)]
fn lognormal_isf(inputs: &[Series]) -> PolarsResult<Series> {
    LogNormalParams::value_keyed_columns(inputs, derive_isf, on_unit_interval)
}

#[polars_expr(output_type=Float64)]
fn lognormal_pdf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_pdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_pdf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ln_pdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_cdf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_cdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_sf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_sf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_cdf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ln_cdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ln_sf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ln_sf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn lognormal_ppf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ppf, on_unit_interval)
}

#[polars_expr(output_type=Float64)]
fn lognormal_isf_scalar(inputs: &[Series], kwargs: LogNormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_isf, on_unit_interval)
}
