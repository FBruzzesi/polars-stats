//! The density, the tails and the quantiles of `Beta(a, b)` read the incomplete beta at `x`, and
//! the samplers run statrs' `Beta`, or its `Gamma` at tiny shapes.

use std::hint::select_unpredictable;

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use rand::RngExt;
use statrs::distribution::{Beta, Gamma};
use statrs::function::gamma::{digamma, ln_gamma};

use crate::distributions::{
    coerce_f64, moment, on_unit_interval, validated_pair, ParamDomain, ParamPair, ScalarParams,
};
use crate::fit::{fit_diagnostics, fit_diagnostics_output};
use crate::maths::incomplete_beta::IncompleteBeta;
use crate::maths::stirling::{ln_minus_digamma, stirling_remainder, LN_2PI, STIRLING_FROM};
use crate::maths::tails::Tail;
use crate::rng::{
    sample_by_index, sample_per_row_ternary, samples_by_index, samples_f64_output,
    samples_per_row_ternary, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

const A: ParamDomain = ParamDomain::positive("a");
const B: ParamDomain = ParamDomain::positive("b");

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
    validated_pair(inputs, coerce_f64, BetaParams::check_columns)
}

/// Below this `a + b`, both of statrs' gamma draws can underflow, and `0 / 0` is `NaN`: a chance of about
/// `10^(-323.6 (a + b))`, `4e-33` here. The switch reads the shapes only, since redrawing would bias the result.
const TINY_SHAPES_BELOW: f64 = 0.1;

enum BetaSampler {
    Statrs(Beta),
    TinyShapes(TinyShapesSampler),
}

/// `x / (x + y)` for `x = G(a + 1) U^(1 / a)` and `y = G(b + 1) V^(1 / b)`, with the larger of the two powers divided
/// out, so at most one of `x` and `y` underflows.
struct TinyShapesSampler {
    gamma_a_plus_1: Gamma,
    gamma_b_plus_1: Gamma,
    smaller_shape: f64,
    smaller_over_a: f64,
    smaller_over_b: f64,
}

impl TinyShapesSampler {
    /// Out of line: inlined, it slows a column of ordinary shapes by 15%.
    #[cold]
    #[inline(never)]
    fn new(a: f64, b: f64) -> PolarsResult<Self> {
        let standard_gamma =
            |shape| Gamma::new(shape, 1.0).map_err(|e| polars_err!(ComputeError: "{e}"));
        let smaller_shape = a.min(b);
        Ok(Self {
            gamma_a_plus_1: standard_gamma(a + 1.0)?,
            gamma_b_plus_1: standard_gamma(b + 1.0)?,
            smaller_shape,
            smaller_over_a: smaller_shape / a,
            smaller_over_b: smaller_shape / b,
        })
    }

    /// Reads the random stream in statrs' order, so a seed gives statrs' draw to rounding wherever both of statrs'
    /// gamma draws are normal floats.
    fn draw(&self, rng: &mut impl rand::Rng) -> f64 {
        let ln_u = rng.random::<f64>().ln();
        let gamma_a = RandDistribution::sample(&self.gamma_a_plus_1, rng);
        let ln_v = rng.random::<f64>().ln();
        let gamma_b = RandDistribution::sample(&self.gamma_b_plus_1, rng);
        // `ln_u / a - ln_v / b`, whose two quotients both overflow at subnormal shapes.
        let ln_power_ratio =
            (ln_u * self.smaller_over_a - ln_v * self.smaller_over_b) / self.smaller_shape;
        let smaller_power = (-ln_power_ratio.abs()).exp();
        let a_is_smaller = ln_power_ratio < 0.0;
        let x = gamma_a * select_unpredictable(a_is_smaller, smaller_power, 1.0);
        let y = gamma_b * select_unpredictable(a_is_smaller, 1.0, smaller_power);
        x / (x + y)
    }
}

fn build_sampler(a: f64, b: f64) -> PolarsResult<BetaSampler> {
    if a + b < TINY_SHAPES_BELOW {
        TinyShapesSampler::new(a, b).map(BetaSampler::TinyShapes)
    } else {
        Beta::new(a, b)
            .map(BetaSampler::Statrs)
            .map_err(|e| polars_err!(ComputeError: "{e}"))
    }
}

#[inline]
fn draw(sampler: &BetaSampler, rng: &mut impl rand::Rng) -> f64 {
    match sampler {
        BetaSampler::Statrs(beta) => RandDistribution::sample(beta, rng),
        BetaSampler::TinyShapes(tiny_shapes) => tiny_shapes.draw(rng),
    }
}

#[polars_expr(output_type=Float64)]
fn beta_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
    sample_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        BetaParams::check_columns,
        build_sampler,
        draw,
    )
}

#[polars_expr(output_type=Float64)]
fn beta_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<BetaParams>,
) -> PolarsResult<Series> {
    let sampler = kwargs.params.build(build_sampler)?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&sampler, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn beta_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<BetaParams>,
) -> PolarsResult<Series> {
    let sampler = kwargs.params.build(build_sampler)?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| {
        draw(&sampler, rng)
    })
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn beta_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
    samples_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        BetaParams::check_columns,
        build_sampler,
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
    BetaParams::value_keyed_columns(inputs, IncompleteBeta::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    BetaParams::value_keyed_columns(inputs, IncompleteBeta::new, ln_pdf_value)
}

#[polars_expr(output_type_func=fit_diagnostics_output)]
fn beta_fit_diagnostics(inputs: &[Series]) -> PolarsResult<Series> {
    fit_diagnostics(inputs, |[a, b]| IncompleteBeta::new(a, b), ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    BetaParams::value_keyed_columns(inputs, IncompleteBeta::new, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    BetaParams::value_keyed_columns(inputs, IncompleteBeta::new, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_sf(inputs: &[Series]) -> PolarsResult<Series> {
    BetaParams::value_keyed_columns(inputs, IncompleteBeta::new, sf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    BetaParams::value_keyed_columns(inputs, IncompleteBeta::new, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    BetaParams::value_keyed_columns(inputs, IncompleteBeta::new, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_isf(inputs: &[Series]) -> PolarsResult<Series> {
    BetaParams::value_keyed_columns(inputs, IncompleteBeta::new, isf_value)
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

/// Below this smaller shape the entropy is its leading term, `-(1 / a + 1 / b - 2 / (a + b))`, to rounding.
const LEADING_TERM_BELOW: f64 = 1e-20;

/// Differential entropy (nats), `ln B(a, b) - (a - 1) psi(a) - (b - 1) psi(b) + (a + b - 2) psi(a + b)`. From
/// [`STIRLING_FROM`] on, a shape's terms of size `z ln z` are cancelled on paper.
fn entropy(a: f64, b: f64) -> f64 {
    let (small, large) = (a.min(b), a.max(b));
    let total = a + b;
    if small < LEADING_TERM_BELOW {
        let ratio = small / large;
        return -(1.0 + ratio * ratio) / (1.0 + ratio) / small;
    }
    if large < STIRLING_FROM {
        return ln_gamma(small) + ln_gamma(large)
            - ln_gamma(total)
            - (small - 1.0) * digamma(small)
            - (large - 1.0) * digamma(large)
            + (total - 2.0) * digamma(total);
    }
    let small_terms = if small < STIRLING_FROM {
        ln_gamma(small) + small - (small - 1.0) * digamma(small)
    } else {
        0.5 * (LN_2PI + small.ln())
            + stirling_remainder(small)
            + (small - 1.0) * ln_minus_digamma(small)
    };
    let large_and_total_terms = 0.5 * large.ln() - 1.5 * total.ln() + stirling_remainder(large)
        - stirling_remainder(total)
        + (large - 1.0) * ln_minus_digamma(large)
        - (total - 2.0) * ln_minus_digamma(total);
    small_terms + large_and_total_terms
}

#[polars_expr(output_type=Float64)]
fn beta_entropy(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, BetaParams::check_columns, entropy)
}
