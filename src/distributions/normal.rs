use std::f64::consts::{LN_2, SQRT_2};

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use statrs::consts::{LN_SQRT_2PI, SQRT_2PI};
use statrs::distribution::Normal;
use statrs::function::erf;

use crate::distributions::{
    coerce_f64, on_the_line, on_unit_interval, validated_pair, ParamDomain, ParamPair, ScalarParams,
};
use crate::fit::{fit_diagnostics, fit_diagnostics_output};
use crate::maths::elementary::{standardise, unstandardise};
use crate::rng::{
    sample_by_index, sample_per_row_ternary, samples_by_index, samples_f64_output,
    samples_per_row_ternary, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

const MU: ParamDomain = ParamDomain::finite("mu");
const SIGMA: ParamDomain = ParamDomain::positive("sigma");

fn build_dist(mu: f64, sigma: f64) -> PolarsResult<Normal> {
    Normal::new(mu, sigma).map_err(|e| polars_err!(ComputeError: "{e}"))
}

#[derive(serde::Deserialize)]
struct NormalParams {
    mu: f64,
    sigma: f64,
}

impl ScalarParams<2> for NormalParams {
    const DOMAINS: [ParamDomain; 2] = [MU, SIGMA];

    fn args(&self) -> [f64; 2] {
        [self.mu, self.sigma]
    }
}

#[polars_expr(output_type=Float64)]
fn normal_sigma(inputs: &[Series]) -> PolarsResult<Series> {
    validated_pair(inputs, coerce_f64, NormalParams::check_columns)
}

#[inline]
fn draw(dist: &Normal, rng: &mut impl rand::Rng) -> f64 {
    RandDistribution::sample(dist, rng)
}

#[polars_expr(output_type=Float64)]
fn normal_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
    sample_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        NormalParams::check_columns,
        build_dist,
        draw,
    )
}

#[polars_expr(output_type=Float64)]
fn normal_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<NormalParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn normal_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<NormalParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn normal_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
    samples_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        NormalParams::check_columns,
        build_dist,
        draw,
    )
}

/// `ln(exp(-z^2 / 2) / (sqrt(2 pi) scale))`, `scale` given by its logarithm.
pub(super) fn ln_density(z: f64, ln_scale: f64) -> f64 {
    -0.5 * z * z - LN_SQRT_2PI - ln_scale
}

fn derive_ln_pdf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let ln_sigma = sigma.ln();
    move |x: f64| ln_density(standardise(mu, sigma, x), ln_sigma)
}

/// `exp(-z^2 / 2) / (sqrt(2 pi) sigma)` while both are normal floats, `exp` of the log density past either: the mass
/// underflows from `|z| ~ 37.6`, where a small `sigma` keeps the density ordinary. An overflowing `x - mu` gives no mass
/// either, so only that arm needs [`standardise`].
fn derive_pdf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let normaliser = SQRT_2PI * sigma;
    let normaliser_is_normal = normaliser.is_normal();
    move |x: f64| {
        let z = (x - mu) / sigma;
        let mass = (-0.5 * z * z).exp();
        if mass >= f64::MIN_POSITIVE && normaliser_is_normal {
            mass / normaliser
        } else {
            ln_density(standardise(mu, sigma, x), sigma.ln()).exp()
        }
    }
}

/// Past this `erfc(t)` is close to underflowing (`~1e-274` at `t = 25`, `0` near `t = 26.6`), so
/// [`ln_erfc`] switches to the asymptotic series. The two branches agree to `~1e-13` here.
const LN_ERFC_ASYMPTOTIC_MIN: f64 = 25.0;

/// `ln(erfc(t))`, finite in the right tail where `erfc(t).ln()` is `-inf`: the direct log below
/// [`LN_ERFC_ASYMPTOTIC_MIN`], the log of
/// `exp(-t^2) / (t sqrt(pi)) * (1 - 1/(2t^2) + 3/(4t^4) - 15/(8t^6) + ...)` above it.
fn ln_erfc(t: f64) -> f64 {
    if t < LN_ERFC_ASYMPTOTIC_MIN {
        erf::erfc(t).ln()
    } else {
        let t2 = t * t;
        let u = 0.5 / t2;
        let series = 1.0 - u * (1.0 - 3.0 * u * (1.0 - 5.0 * u * (1.0 - 7.0 * u)));
        -t2 - t.ln() - 0.5 * statrs::consts::LN_PI + series.ln()
    }
}

/// `ln(0.5 * erfc(s))` with full relative precision on both sides: [`ln_erfc`] for `s >= 0`,
/// `ln_1p(-0.5 * erfc(-s))` for `s < 0`, where `erfc(s)` rounds to `2` and the direct log collapses
/// to `0` instead of the true tiny negative (`-7.6e-24` at 10 sigma).
fn ln_half_erfc(s: f64) -> f64 {
    if s >= 0.0 {
        -LN_2 + ln_erfc(s)
    } else {
        (-0.5 * erf::erfc(-s)).ln_1p()
    }
}

/// `t = (x - mu) / (sigma sqrt 2)`, the argument of every tail below. It divides by `sqrt 2` last where `sigma sqrt 2`
/// or the distance leaves the normal range; the single division rounds once less.
fn derive_erfc_argument(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let scale = sigma * SQRT_2;
    let scale_is_normal = scale.is_normal();
    move |x: f64| {
        let distance = x - mu;
        if scale_is_normal && distance.is_finite() {
            distance / scale
        } else {
            standardise(mu, sigma, x) / SQRT_2
        }
    }
}

pub(super) fn derive_cdf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let erfc_argument = derive_erfc_argument(mu, sigma);
    move |x: f64| 0.5 * erf::erfc(-erfc_argument(x))
}

pub(super) fn derive_sf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let erfc_argument = derive_erfc_argument(mu, sigma);
    move |x: f64| 0.5 * erf::erfc(erfc_argument(x))
}

pub(super) fn derive_ln_cdf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let erfc_argument = derive_erfc_argument(mu, sigma);
    move |x: f64| ln_half_erfc(-erfc_argument(x))
}

pub(super) fn derive_ln_sf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let erfc_argument = derive_erfc_argument(mu, sigma);
    move |x: f64| ln_half_erfc(erfc_argument(x))
}

/// The inverse of [`derive_erfc_argument`], `mu + sigma sqrt(2) t`, with the same split on `sigma sqrt 2`.
fn derive_point_at_erfc_argument(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let scale = sigma * SQRT_2;
    let scale_is_normal = scale.is_normal();
    move |t: f64| {
        if scale_is_normal {
            unstandardise(mu, scale, t)
        } else {
            unstandardise(mu, sigma, SQRT_2 * t)
        }
    }
}

pub(super) fn derive_ppf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let point_at = derive_point_at_erfc_argument(mu, sigma);
    move |q: f64| point_at(-erf::erfc_inv(2.0 * q))
}

/// Solved on `q` itself: `ppf(1 - q)` would quantise the tail mass to `2.2e-16` before the inverse runs.
pub(super) fn derive_isf(mu: f64, sigma: f64) -> impl Fn(f64) -> f64 {
    let point_at = derive_point_at_erfc_argument(mu, sigma);
    move |q: f64| point_at(erf::erfc_inv(2.0 * q))
}

#[polars_expr(output_type=Float64)]
fn normal_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    NormalParams::value_keyed_columns(inputs, derive_pdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    NormalParams::value_keyed_columns(inputs, derive_ln_pdf, on_the_line)
}

#[polars_expr(output_type_func=fit_diagnostics_output)]
fn normal_fit_diagnostics(inputs: &[Series]) -> PolarsResult<Series> {
    fit_diagnostics(inputs, |[mu, sigma]| derive_ln_pdf(mu, sigma), on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    NormalParams::value_keyed_columns(inputs, derive_cdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_sf(inputs: &[Series]) -> PolarsResult<Series> {
    NormalParams::value_keyed_columns(inputs, derive_sf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    NormalParams::value_keyed_columns(inputs, derive_ln_cdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    NormalParams::value_keyed_columns(inputs, derive_ln_sf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    NormalParams::value_keyed_columns(inputs, derive_ppf, on_unit_interval)
}

#[polars_expr(output_type=Float64)]
fn normal_isf(inputs: &[Series]) -> PolarsResult<Series> {
    NormalParams::value_keyed_columns(inputs, derive_isf, on_unit_interval)
}

#[polars_expr(output_type=Float64)]
fn normal_pdf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_pdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_pdf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ln_pdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_cdf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_cdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_sf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_sf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_cdf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ln_cdf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_sf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ln_sf, on_the_line)
}

#[polars_expr(output_type=Float64)]
fn normal_ppf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ppf, on_unit_interval)
}

#[polars_expr(output_type=Float64)]
fn normal_isf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_isf, on_unit_interval)
}
