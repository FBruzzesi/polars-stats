//! `ln(X / scale)` of a `Pareto(scale, shape)` variate is `Exponential(shape)`. The cumulative forms
//! and the inverses are `exponential.rs`'s read at that log ratio; the densities carry the Jacobian
//! `1 / x` as well.

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use statrs::distribution::Pareto;

use crate::distributions::{
    coerce_f64, exponential, moment, on_unit_interval, validated_pair, ParamDomain, ParamPair,
    ScalarParams, Sides,
};
use crate::fit::{fit_diagnostics, fit_diagnostics_output};
use crate::maths::elementary::scale_exp;
use crate::rng::{
    sample_by_index, sample_per_row_ternary, samples_by_index, samples_f64_output,
    samples_per_row_ternary, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

const SCALE: ParamDomain = ParamDomain::positive("scale");
const SHAPE: ParamDomain = ParamDomain::positive("shape");

fn build_dist(scale: f64, shape: f64) -> PolarsResult<Pareto> {
    Pareto::new(scale, shape).map_err(|e| polars_err!(ComputeError: "{e}"))
}

#[derive(serde::Deserialize)]
struct ParetoParams {
    scale: f64,
    shape: f64,
}

impl ScalarParams<2> for ParetoParams {
    const DOMAINS: [ParamDomain; 2] = [SCALE, SHAPE];

    fn args(&self) -> [f64; 2] {
        [self.scale, self.shape]
    }
}

/// `ln(x / scale)` for `x >= scale`, as `ln_1p` of the excess `(x - scale) / scale`, which Sterbenz
/// makes exact up to `x = 2 scale`: the literal `(x / scale).ln()` rounds the ratio first and is off
/// by `1.5e-2` relative at `x = scale (1 + 1e-14)`. Once the excess overflows, under a tiny `scale`
/// beside an ordinary `x`, the difference of logs takes over.
fn log_ratio(scale: f64, x: f64) -> f64 {
    let excess = (x - scale) / scale;
    if excess.is_finite() {
        excess.ln_1p()
    } else {
        x.ln() - scale.ln()
    }
}

/// `(shape / x) (scale / x)^shape` on the support, `0` below, as `(shape * half / x) * half` with
/// `half = exp(-shape ln(x / scale) / 2)`. The literal power forms `scale^shape` and `x^(shape + 1)`,
/// `0 / 0` at `scale = 1e-4, shape = 100`; a single `exp(-shape t)` rounds into the subnormals before
/// `shape / x` restores the magnitude. `half` is applied before the division because `shape / x`
/// alone overflows where the density is ordinary (`4.5e305` at `scale = 1e-300, shape = 1e10`), and
/// `shape * half` cannot, `half` never exceeding `1` on the support.
fn derive_pdf(scale: f64, shape: f64) -> Sides<impl Fn(f64) -> f64> {
    Sides {
        floor: scale,
        below_support: 0.0,
        on_support: move |x: f64| {
            let half = (-shape * log_ratio(scale, x) / 2.0).exp();
            (shape * half / x) * half
        },
    }
}

/// `ln(shape) - shape ln(x / scale) - ln(x)`: the exponential's `ln(rate) - rate t` less `ln(x)`.
/// Not `shape ln(scale) - (shape + 1) ln(x)`, whose two large terms cancel to an absolute error of
/// `shape * eps * ln(x)`: `1.4e-5` relative at `shape = 1e12`.
fn derive_ln_pdf(scale: f64, shape: f64) -> Sides<impl Fn(f64) -> f64> {
    let exponential = exponential::derive_ln_pdf(shape);
    Sides {
        floor: scale,
        below_support: f64::NEG_INFINITY,
        on_support: move |x: f64| (exponential.on_support)(log_ratio(scale, x)) - x.ln(),
    }
}

fn derive_cdf(scale: f64, shape: f64) -> Sides<impl Fn(f64) -> f64> {
    exponential::derive_cdf(shape).read_at(scale, move |x| log_ratio(scale, x))
}

fn derive_ln_cdf(scale: f64, shape: f64) -> Sides<impl Fn(f64) -> f64> {
    exponential::derive_ln_cdf(shape).read_at(scale, move |x| log_ratio(scale, x))
}

fn derive_sf(scale: f64, shape: f64) -> Sides<impl Fn(f64) -> f64> {
    exponential::derive_sf(shape).read_at(scale, move |x| log_ratio(scale, x))
}

fn derive_ln_sf(scale: f64, shape: f64) -> Sides<impl Fn(f64) -> f64> {
    exponential::derive_ln_sf(shape).read_at(scale, move |x| log_ratio(scale, x))
}

/// `scale (1 - q)^(-1 / shape)` as `scale exp(t)`, `t = -ln_1p(-q) / shape` the exponential
/// quantile: the power would round `1 - q` first, quantising a small `q` to `1.1e-16` absolute.
fn derive_ppf(scale: f64, shape: f64) -> impl Fn(f64) -> f64 {
    let exponential = exponential::derive_ppf(shape);
    move |quantile: f64| scale_exp(scale, exponential(quantile))
}

/// `scale q^(-1 / shape)` as `scale exp(-ln(q) / shape)`, solved on `q` itself.
fn derive_isf(scale: f64, shape: f64) -> impl Fn(f64) -> f64 {
    let exponential = exponential::derive_isf(shape);
    move |quantile: f64| scale_exp(scale, exponential(quantile))
}

#[polars_expr(output_type=Float64)]
fn pareto_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    ParetoParams::value_keyed_columns(inputs, derive_pdf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    ParetoParams::value_keyed_columns(inputs, derive_ln_pdf, Sides::at)
}

#[polars_expr(output_type_func=fit_diagnostics_output)]
fn pareto_fit_diagnostics(inputs: &[Series]) -> PolarsResult<Series> {
    fit_diagnostics(
        inputs,
        |[scale, shape]| derive_ln_pdf(scale, shape),
        Sides::at,
    )
}

#[polars_expr(output_type=Float64)]
fn pareto_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    ParetoParams::value_keyed_columns(inputs, derive_cdf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    ParetoParams::value_keyed_columns(inputs, derive_ln_cdf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_sf(inputs: &[Series]) -> PolarsResult<Series> {
    ParetoParams::value_keyed_columns(inputs, derive_sf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    ParetoParams::value_keyed_columns(inputs, derive_ln_sf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    ParetoParams::value_keyed_columns(inputs, derive_ppf, on_unit_interval)
}

#[polars_expr(output_type=Float64)]
fn pareto_isf(inputs: &[Series]) -> PolarsResult<Series> {
    ParetoParams::value_keyed_columns(inputs, derive_isf, on_unit_interval)
}

#[polars_expr(output_type=Float64)]
fn pareto_pdf_scalar(inputs: &[Series], kwargs: ParetoParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_pdf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_ln_pdf_scalar(inputs: &[Series], kwargs: ParetoParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ln_pdf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_cdf_scalar(inputs: &[Series], kwargs: ParetoParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_cdf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_ln_cdf_scalar(inputs: &[Series], kwargs: ParetoParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ln_cdf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_sf_scalar(inputs: &[Series], kwargs: ParetoParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_sf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_ln_sf_scalar(inputs: &[Series], kwargs: ParetoParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ln_sf, Sides::at)
}

#[polars_expr(output_type=Float64)]
fn pareto_ppf_scalar(inputs: &[Series], kwargs: ParetoParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_ppf, on_unit_interval)
}

#[polars_expr(output_type=Float64)]
fn pareto_isf_scalar(inputs: &[Series], kwargs: ParetoParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], derive_isf, on_unit_interval)
}

/// The validated `shape`, which the Python moments gate on.
#[polars_expr(output_type=Float64)]
fn pareto_shape(inputs: &[Series]) -> PolarsResult<Series> {
    validated_pair(inputs, coerce_f64, ParetoParams::check_columns)
}

/// `scale shape / (shape - 1)`, `+inf` for `shape <= 1`, where the integral diverges.
#[polars_expr(output_type=Float64)]
fn pareto_mean(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, ParetoParams::check_columns, |scale, shape| {
        if shape > 1.0 {
            scale * (shape / (shape - 1.0))
        } else {
            f64::INFINITY
        }
    })
}

/// `(scale / (shape - 1))^2 shape / (shape - 2)`, `+inf` for `shape <= 2`.
#[polars_expr(output_type=Float64)]
fn pareto_variance(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, ParetoParams::check_columns, |scale, shape| {
        if shape > 2.0 {
            let spread = scale / (shape - 1.0);
            spread * spread * (shape / (shape - 2.0))
        } else {
            f64::INFINITY
        }
    })
}

/// `scale / (shape - 1) sqrt(shape / (shape - 2))`, `+inf` for `shape <= 2`, not the root of the variance: squaring
/// and unsquaring the scale saturates about 300 decades earlier.
#[polars_expr(output_type=Float64)]
fn pareto_std(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, ParetoParams::check_columns, |scale, shape| {
        if shape > 2.0 {
            scale / (shape - 1.0) * (shape / (shape - 2.0)).sqrt()
        } else {
            f64::INFINITY
        }
    })
}

#[inline]
fn draw(dist: &Pareto, rng: &mut impl rand::Rng) -> f64 {
    RandDistribution::sample(dist, rng)
}

#[polars_expr(output_type=Float64)]
fn pareto_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
    sample_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        ParetoParams::check_columns,
        build_dist,
        draw,
    )
}

#[polars_expr(output_type=Float64)]
fn pareto_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<ParetoParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn pareto_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<ParetoParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn pareto_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
    samples_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        ParetoParams::check_columns,
        build_dist,
        draw,
    )
}
