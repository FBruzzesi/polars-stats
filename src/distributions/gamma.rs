//! `Gamma(shape, rate)` is the standard gamma of the same shape read at `t = rate x`, so every
//! value-keyed method is the regularized incomplete gamma `P(shape, t)`, its complement `Q`, or an
//! inverse of one of them.

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use statrs::distribution::Gamma;
use statrs::function::gamma::{digamma, ln_gamma};

use crate::distributions::tail_methods::{
    positive_cdf, positive_isf, positive_ln_cdf, positive_ln_sf, positive_ppf, positive_sf,
    PositiveTails,
};
use crate::distributions::{
    coerce_f64, moment, validated_pair, ParamDomain, ParamPair, ScalarParams,
};
use crate::fit::{fit_diagnostics, fit_diagnostics_output};
use crate::maths::elementary::polynomial;
use crate::maths::incomplete_gamma::IncompleteGamma;
use crate::maths::stirling::LN_2PI_E;
use crate::maths::tails::{Tail, Tails};
use crate::rng::{
    sample_by_index, sample_per_row_ternary, samples_by_index, samples_f64_output,
    samples_per_row_ternary, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

const SHAPE: ParamDomain = ParamDomain::positive("shape");
const RATE: ParamDomain = ParamDomain::positive("rate");

fn build_dist(shape: f64, rate: f64) -> PolarsResult<Gamma> {
    Gamma::new(shape, rate).map_err(|e| polars_err!(ComputeError: "{e}"))
}

#[derive(serde::Deserialize)]
struct GammaParams {
    shape: f64,
    rate: f64,
}

impl ScalarParams<2> for GammaParams {
    const DOMAINS: [ParamDomain; 2] = [SHAPE, RATE];

    fn args(&self) -> [f64; 2] {
        [self.shape, self.rate]
    }
}

#[polars_expr(output_type=Float64)]
fn gamma_params(inputs: &[Series]) -> PolarsResult<Series> {
    validated_pair(inputs, coerce_f64, GammaParams::check_columns)
}

/// `Gamma(shape, rate)`: the standard gamma's incomplete gamma, read at `t = rate x`.
pub(super) struct ScaledGamma {
    standard: IncompleteGamma,
    rate: f64,
    ln_rate: f64,
}

impl ScaledGamma {
    pub(super) fn new(shape: f64, rate: f64) -> Self {
        Self {
            standard: IncompleteGamma::new(shape),
            rate,
            ln_rate: rate.ln(),
        }
    }

    /// `(t, ln t)` for `x > 0`; `ln t` is `ln rate + ln x` where `t` has left the normal range, so an
    /// underflowed product keeps its logarithm.
    fn standard_point(&self, x: f64) -> (f64, f64) {
        let t = self.rate * x;
        let u = if t.is_normal() {
            t.ln()
        } else {
            self.ln_rate + x.ln()
        };
        (t, u)
    }

    /// The density at `x = 0`: infinite below `shape = 1`, `rate` at it, `0` above it.
    fn pdf_at_origin(&self) -> f64 {
        let shape = self.standard.a;
        if shape < 1.0 {
            f64::INFINITY
        } else if shape == 1.0 {
            self.rate
        } else {
            0.0
        }
    }
}

impl PositiveTails for ScaledGamma {
    const CDF: Tail = Tail::Lower;

    fn tails_at(&self, x: f64) -> Option<Tails> {
        let (t, u) = self.standard_point(x);
        t.is_finite().then(|| self.standard.tails(t, u))
    }

    /// `exp(u) / rate` as `(exp(u / 2) / rate) exp(u / 2)`: `exp(u)` alone is subnormal or infinite where the
    /// quantile under a small or large `rate` is not.
    fn quantile(&self, tail: Tail, q: f64) -> f64 {
        let half = (self.standard.ln_quantile(tail, q) / 2.0).exp();
        (half / self.rate) * half
    }
}

pub(super) fn ln_pdf_value(gamma: &ScaledGamma, x: f64) -> Option<f64> {
    Some(if x < 0.0 {
        f64::NEG_INFINITY
    } else if x == 0.0 {
        gamma.pdf_at_origin().ln()
    } else {
        let (t, u) = gamma.standard_point(x);
        if t.is_finite() {
            gamma.ln_rate + gamma.standard.ln_density(t, u)
        } else {
            f64::NEG_INFINITY
        }
    })
}

/// `exp` of the log density: every factor of `rate^shape x^(shape - 1) e^(-rate x) / Gamma(shape)`
/// over- or underflows on its own somewhere the density is ordinary, which is where statrs is `NaN`.
pub(super) fn pdf_value(gamma: &ScaledGamma, x: f64) -> Option<f64> {
    if x == 0.0 {
        return Some(gamma.pdf_at_origin());
    }
    ln_pdf_value(gamma, x).map(f64::exp)
}

#[polars_expr(output_type=Float64)]
fn gamma_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    GammaParams::value_keyed_columns(inputs, ScaledGamma::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn gamma_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    GammaParams::value_keyed_columns(inputs, ScaledGamma::new, ln_pdf_value)
}

#[polars_expr(output_type_func=fit_diagnostics_output)]
fn gamma_fit_diagnostics(inputs: &[Series]) -> PolarsResult<Series> {
    fit_diagnostics(
        inputs,
        |[shape, rate]| ScaledGamma::new(shape, rate),
        ln_pdf_value,
    )
}

#[polars_expr(output_type=Float64)]
fn gamma_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    GammaParams::value_keyed_columns(inputs, ScaledGamma::new, positive_cdf)
}

#[polars_expr(output_type=Float64)]
fn gamma_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    GammaParams::value_keyed_columns(inputs, ScaledGamma::new, positive_ln_cdf)
}

#[polars_expr(output_type=Float64)]
fn gamma_sf(inputs: &[Series]) -> PolarsResult<Series> {
    GammaParams::value_keyed_columns(inputs, ScaledGamma::new, positive_sf)
}

#[polars_expr(output_type=Float64)]
fn gamma_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    GammaParams::value_keyed_columns(inputs, ScaledGamma::new, positive_ln_sf)
}

#[polars_expr(output_type=Float64)]
fn gamma_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    GammaParams::value_keyed_columns(inputs, ScaledGamma::new, positive_ppf)
}

#[polars_expr(output_type=Float64)]
fn gamma_isf(inputs: &[Series]) -> PolarsResult<Series> {
    GammaParams::value_keyed_columns(inputs, ScaledGamma::new, positive_isf)
}

#[polars_expr(output_type=Float64)]
fn gamma_pdf_scalar(inputs: &[Series], kwargs: GammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledGamma::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn gamma_ln_pdf_scalar(inputs: &[Series], kwargs: GammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledGamma::new, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn gamma_cdf_scalar(inputs: &[Series], kwargs: GammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledGamma::new, positive_cdf)
}

#[polars_expr(output_type=Float64)]
fn gamma_ln_cdf_scalar(inputs: &[Series], kwargs: GammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledGamma::new, positive_ln_cdf)
}

#[polars_expr(output_type=Float64)]
fn gamma_sf_scalar(inputs: &[Series], kwargs: GammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledGamma::new, positive_sf)
}

#[polars_expr(output_type=Float64)]
fn gamma_ln_sf_scalar(inputs: &[Series], kwargs: GammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledGamma::new, positive_ln_sf)
}

#[polars_expr(output_type=Float64)]
fn gamma_ppf_scalar(inputs: &[Series], kwargs: GammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledGamma::new, positive_ppf)
}

#[polars_expr(output_type=Float64)]
fn gamma_isf_scalar(inputs: &[Series], kwargs: GammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledGamma::new, positive_isf)
}

/// From this shape the entropy is its asymptotic series: statrs' `shape + ln_gamma(shape) +
/// (1 - shape) digamma(shape)` cancels terms of order `shape ln shape` down to `ln(shape) / 2`, and
/// is `2.3e-8` relative off at `shape = 1e8`. The truncated series holds `3e-16` relative here.
pub(super) const ENTROPY_SERIES_FROM: f64 = 30.0;

/// The coefficients `c_j` of `a^-j`, `j = 1..=8`, in `a + ln Gamma(a) + (1 - a) psi(a) - ln(2 pi e a) / 2`:
/// `B_2k / (2k - 1)` and `-B_2k / (2k)` from the Stirling series of the two terms, the first less `1/2`.
const ENTROPY_SERIES: [f64; 8] = [
    -0.3333333333333333,
    -0.08333333333333333,
    -0.011111111111111112,
    0.008333333333333333,
    0.004761904761904762,
    -0.003968253968253968,
    -0.004761904761904762,
    0.004166666666666667,
];

/// Differential entropy (nats), `shape - ln(rate) + ln Gamma(shape) + (1 - shape) psi(shape)`.
pub(super) fn entropy(shape: f64, rate: f64) -> f64 {
    if shape < ENTROPY_SERIES_FROM {
        return shape - rate.ln() + ln_gamma(shape) + (1.0 - shape) * digamma(shape);
    }
    let inverse_shape = shape.recip();
    let correction = polynomial(&ENTROPY_SERIES, inverse_shape) * inverse_shape;
    0.5 * (LN_2PI_E + shape.ln()) + correction - rate.ln()
}

/// Differential entropy (nats): digamma has no Polars expression to move to.
#[polars_expr(output_type=Float64)]
fn gamma_entropy(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, GammaParams::check_columns, entropy)
}

#[polars_expr(output_type=Float64)]
fn gamma_mean(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, GammaParams::check_columns, |shape, rate| {
        shape / rate
    })
}

/// `sqrt(shape) / rate`, which [`gamma_variance`] squares: `rate^2` alone over- and underflows where the variance
/// does not, and `sqrt(x * x)` is `x`, so `std` is the exact root of `variance`.
fn standard_deviation(shape: f64, rate: f64) -> f64 {
    shape.sqrt() / rate
}

#[polars_expr(output_type=Float64)]
fn gamma_variance(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, GammaParams::check_columns, |shape, rate| {
        let deviation = standard_deviation(shape, rate);
        deviation * deviation
    })
}

#[polars_expr(output_type=Float64)]
fn gamma_std(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, GammaParams::check_columns, standard_deviation)
}

#[inline]
fn draw(dist: &Gamma, rng: &mut impl rand::Rng) -> f64 {
    RandDistribution::sample(dist, rng)
}

#[polars_expr(output_type=Float64)]
fn gamma_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
    sample_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        GammaParams::check_columns,
        build_dist,
        draw,
    )
}

#[polars_expr(output_type=Float64)]
fn gamma_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<GammaParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn gamma_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<GammaParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn gamma_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
    samples_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        GammaParams::check_columns,
        build_dist,
        draw,
    )
}
