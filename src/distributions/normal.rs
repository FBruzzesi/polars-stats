use std::f64::consts::{LN_2, SQRT_2};

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use statrs::consts::{LN_SQRT_2PI, SQRT_2PI};
use statrs::distribution::Normal;
use statrs::function::erf;
use statrs::statistics::Distribution as StatrsDistribution;

use crate::distributions::{
    coerce_f64, on_unit_interval, standardise, unstandardise, validated_pair, value_keyed_ternary,
    ParamDomain, ParamPair, ScalarParams,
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

fn value_keyed<Body>(inputs: &[Series], body: Body) -> PolarsResult<Series>
where
    Body: Fn(&Normal, f64) -> Option<f64>,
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
fn normal_sigma(inputs: &[Series]) -> PolarsResult<Series> {
    validated_pair(inputs, coerce_f64, check_params)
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
        check_params,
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
        check_params,
        build_dist,
        draw,
    )
}

fn ln_pdf_at(mu: f64, sigma: f64, x: f64) -> f64 {
    let z = standardise(mu, sigma, x);
    -0.5 * z * z - LN_SQRT_2PI - sigma.ln()
}

/// `exp(-z^2 / 2) / (sqrt(2 pi) sigma)` while both are normal floats, `exp` of the log density past either: the mass
/// underflows from `|z| ~ 37.6`, where a small `sigma` keeps the density ordinary.
fn pdf_at(mu: f64, sigma: f64, x: f64) -> f64 {
    let z = standardise(mu, sigma, x);
    let mass = (-0.5 * z * z).exp();
    let normaliser = SQRT_2PI * sigma;
    if mass.is_normal() && normaliser.is_normal() {
        mass / normaliser
    } else {
        ln_pdf_at(mu, sigma, x).exp()
    }
}

fn pdf_value(dist: &Normal, v: f64) -> Option<f64> {
    let (mu, sigma) = mu_sigma(dist);
    Some(pdf_at(mu, sigma, v))
}

fn ln_pdf_value(dist: &Normal, v: f64) -> Option<f64> {
    let (mu, sigma) = mu_sigma(dist);
    Some(ln_pdf_at(mu, sigma, v))
}

fn cdf_value(dist: &Normal, v: f64) -> Option<f64> {
    let (mu, sigma) = mu_sigma(dist);
    Some(cdf_at(mu, sigma, v))
}

fn sf_value(dist: &Normal, v: f64) -> Option<f64> {
    let (mu, sigma) = mu_sigma(dist);
    Some(sf_at(mu, sigma, v))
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

fn mu_sigma(dist: &Normal) -> (f64, f64) {
    let mu = dist.mean().expect("Normal always has a mean");
    let sigma = dist.std_dev().expect("Normal always has a std_dev");
    (mu, sigma)
}

/// `t = (x - mu) / (sigma sqrt 2)`, the argument of every tail below. It divides by `sqrt 2` last where `sigma sqrt 2` or
/// the distance leaves the normal range; the single division rounds once less.
fn erfc_argument(mu: f64, sigma: f64, x: f64) -> f64 {
    let distance = x - mu;
    let scale = sigma * SQRT_2;
    if scale.is_normal() && distance.is_finite() {
        distance / scale
    } else {
        standardise(mu, sigma, x) / SQRT_2
    }
}

/// `cdf(x)` as `0.5 erfc(-t)`; on plain parameters, as are the other `_at` functions, so `LogNormal` reaches them at
/// `ln(v)` without building a `Normal`.
pub(crate) fn cdf_at(mu: f64, sigma: f64, x: f64) -> f64 {
    0.5 * erf::erfc(-erfc_argument(mu, sigma, x))
}

pub(crate) fn sf_at(mu: f64, sigma: f64, x: f64) -> f64 {
    0.5 * erf::erfc(erfc_argument(mu, sigma, x))
}

/// `ln(cdf(x))` as `ln(0.5 erfc(-t))`.
pub(crate) fn ln_cdf_at(mu: f64, sigma: f64, x: f64) -> f64 {
    ln_half_erfc(-erfc_argument(mu, sigma, x))
}

/// `ln(sf(x))` as `ln(0.5 erfc(t))`.
pub(crate) fn ln_sf_at(mu: f64, sigma: f64, x: f64) -> f64 {
    ln_half_erfc(erfc_argument(mu, sigma, x))
}

fn ln_cdf_value(dist: &Normal, v: f64) -> Option<f64> {
    let (mu, sigma) = mu_sigma(dist);
    Some(ln_cdf_at(mu, sigma, v))
}

fn ln_sf_value(dist: &Normal, v: f64) -> Option<f64> {
    let (mu, sigma) = mu_sigma(dist);
    Some(ln_sf_at(mu, sigma, v))
}

/// The inverse of [`erfc_argument`], `mu + sigma sqrt(2) t`, which takes `sqrt 2` on the same side.
fn at_erfc_argument(mu: f64, sigma: f64, t: f64) -> f64 {
    let scale = sigma * SQRT_2;
    if scale.is_normal() {
        unstandardise(mu, scale, t)
    } else {
        unstandardise(mu, sigma, SQRT_2 * t)
    }
}

/// `mu - sigma sqrt(2) erfc_inv(2q)`. Null outside `[0, 1]`; the closed endpoints map to the infinite tails.
pub(crate) fn ppf_at(mu: f64, sigma: f64, q: f64) -> Option<f64> {
    on_unit_interval(&|q| at_erfc_argument(mu, sigma, -erf::erfc_inv(2.0 * q)), q)
}

/// `mu + sigma sqrt(2) erfc_inv(2q)`, solved on `q` itself. `ppf(1 - q)` would hand `erfc_inv`
/// the argument `2 - 2q`, which quantises the tail mass to `2.2e-16` before the inverse runs; the
/// symmetry `z_(1-q) = -z_q` puts the sign on the scale instead. Endpoints reverse `ppf`'s.
pub(crate) fn isf_at(mu: f64, sigma: f64, q: f64) -> Option<f64> {
    on_unit_interval(&|q| at_erfc_argument(mu, sigma, erf::erfc_inv(2.0 * q)), q)
}

fn ppf_value(dist: &Normal, q: f64) -> Option<f64> {
    let (mu, sigma) = mu_sigma(dist);
    ppf_at(mu, sigma, q)
}

fn isf_value(dist: &Normal, q: f64) -> Option<f64> {
    let (mu, sigma) = mu_sigma(dist);
    isf_at(mu, sigma, q)
}

#[polars_expr(output_type=Float64)]
fn normal_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, sf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_isf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, isf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_pdf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_pdf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_cdf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_sf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, sf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_cdf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_ln_sf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_ppf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn normal_isf_scalar(inputs: &[Series], kwargs: NormalParams) -> PolarsResult<Series> {
    kwargs.try_value_keyed(&inputs[0], build_dist, isf_value)
}
