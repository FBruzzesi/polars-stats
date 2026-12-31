//! `Chi(dof)` is `sqrt(2 T)` for `T` the standard gamma of shape `dof / 2`, so every value-keyed method is
//! the incomplete gamma at `t = x^2 / 2`. Not statrs' `Chi`: it takes an integer `freedom`, and its sampler
//! sums `freedom` squared normals per draw.

use std::f64::consts::{LN_2, SQRT_2};

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use rand::RngExt;
use statrs::distribution::Gamma;
use statrs::function::gamma::{digamma, ln_gamma};

use crate::distributions::tail_methods::{
    positive_cdf, positive_isf, positive_ln_cdf, positive_ln_sf, positive_ppf, positive_sf,
    PositiveTails,
};
use crate::distributions::{
    single_param_moment, validated_param, value_keyed_derived_binary, ParamDomain, ScalarParams,
    SingleParam,
};
use crate::fit::{fit_diagnostics, fit_diagnostics_output};
use crate::maths::elementary::{ln_quotient, polynomial, scale_exp};
use crate::maths::incomplete_gamma::IncompleteGamma;
use crate::maths::tails::{Tail, Tails};
use crate::rng::{
    sample_by_index, sample_per_row_binary, samples_by_index, samples_f64_output,
    samples_per_row_binary, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

const DOF: ParamDomain = ParamDomain::positive("dof");

#[derive(serde::Deserialize)]
struct ChiParams {
    dof: f64,
}

impl ScalarParams<1> for ChiParams {
    const DOMAINS: [ParamDomain; 1] = [DOF];

    fn args(&self) -> [f64; 1] {
        [self.dof]
    }
}

#[polars_expr(output_type=Float64)]
fn chi_dof(inputs: &[Series]) -> PolarsResult<Series> {
    validated_param(inputs, &DOF)
}

/// `sqrt(2 / pi)`, the half-normal's density at the origin.
const SQRT_2_OVER_PI: f64 = 0.797_884_560_802_865_4;

struct StandardChi {
    standard: IncompleteGamma,
    dof: f64,
}

impl StandardChi {
    fn new(dof: f64) -> Self {
        Self {
            standard: IncompleteGamma::new(0.5 * dof),
            dof,
        }
    }

    /// `(t, ln t)` for `x > 0`, with `t = x (x / 2)`: `x^2` alone overflows from `x = 1.34e154`, where `t` does not.
    /// `ln t` is `2 ln x - ln 2` where `t` has left the normal range, so an underflowed square keeps its logarithm.
    fn standard_point(x: f64) -> (f64, f64) {
        let t = x * (0.5 * x);
        let u = if t.is_normal() {
            t.ln()
        } else {
            2.0 * x.ln() - LN_2
        };
        (t, u)
    }

    /// The density at `x = 0`: infinite below `dof = 1`, the half-normal's `sqrt(2 / pi)` at it, `0` above it.
    fn pdf_at_origin(&self) -> f64 {
        if self.dof < 1.0 {
            f64::INFINITY
        } else if self.dof == 1.0 {
            SQRT_2_OVER_PI
        } else {
            0.0
        }
    }
}

impl PositiveTails for StandardChi {
    const CDF: Tail = Tail::Lower;

    /// `None` where `x^2 / 2` overflows, which is the whole upper tail as far as `f64` can say.
    fn tails_at(&self, x: f64) -> Option<Tails> {
        let (t, u) = Self::standard_point(x);
        t.is_finite().then(|| self.standard.tails(t, u))
    }

    /// `sqrt(2) e^(u / 2)` at the `u = ln t` where the gamma's `tail` is `q`.
    fn quantile(&self, tail: Tail, q: f64) -> f64 {
        SQRT_2 * (0.5 * self.standard.ln_quantile(tail, q)).exp()
    }
}

/// `ln(t^a e^-t / Gamma(a + 1)) + ln(dof / x)` at `a = dof / 2`: the density `f_T(t) x` is the gamma's series
/// prefactor at `t` times `a x / t = dof / x`.
fn ln_pdf_value(chi: &StandardChi, x: f64) -> Option<f64> {
    Some(if x < 0.0 {
        f64::NEG_INFINITY
    } else if x == 0.0 {
        chi.pdf_at_origin().ln()
    } else {
        let (t, u) = StandardChi::standard_point(x);
        if t.is_finite() {
            chi.standard.ln_prefactor(t, u) + ln_quotient(chi.dof, x)
        } else {
            f64::NEG_INFINITY
        }
    })
}

/// `exp` of the log density: `x^(dof - 1)` and `e^(-x^2 / 2)` each over- or underflow on their own somewhere the
/// density is ordinary.
fn pdf_value(chi: &StandardChi, x: f64) -> Option<f64> {
    if x == 0.0 {
        return Some(chi.pdf_at_origin());
    }
    ln_pdf_value(chi, x).map(f64::exp)
}

#[polars_expr(output_type=Float64)]
fn chi_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_binary(inputs, &DOF, StandardChi::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn chi_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_binary(inputs, &DOF, StandardChi::new, ln_pdf_value)
}

#[polars_expr(output_type_func=fit_diagnostics_output)]
fn chi_fit_diagnostics(inputs: &[Series]) -> PolarsResult<Series> {
    fit_diagnostics(inputs, |[dof]| StandardChi::new(dof), ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn chi_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_binary(inputs, &DOF, StandardChi::new, positive_cdf)
}

#[polars_expr(output_type=Float64)]
fn chi_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_binary(inputs, &DOF, StandardChi::new, positive_ln_cdf)
}

#[polars_expr(output_type=Float64)]
fn chi_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_binary(inputs, &DOF, StandardChi::new, positive_sf)
}

#[polars_expr(output_type=Float64)]
fn chi_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_binary(inputs, &DOF, StandardChi::new, positive_ln_sf)
}

#[polars_expr(output_type=Float64)]
fn chi_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_binary(inputs, &DOF, StandardChi::new, positive_ppf)
}

#[polars_expr(output_type=Float64)]
fn chi_isf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_binary(inputs, &DOF, StandardChi::new, positive_isf)
}

#[polars_expr(output_type=Float64)]
fn chi_pdf_scalar(inputs: &[Series], kwargs: ChiParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], StandardChi::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn chi_ln_pdf_scalar(inputs: &[Series], kwargs: ChiParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], StandardChi::new, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn chi_cdf_scalar(inputs: &[Series], kwargs: ChiParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], StandardChi::new, positive_cdf)
}

#[polars_expr(output_type=Float64)]
fn chi_ln_cdf_scalar(inputs: &[Series], kwargs: ChiParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], StandardChi::new, positive_ln_cdf)
}

#[polars_expr(output_type=Float64)]
fn chi_sf_scalar(inputs: &[Series], kwargs: ChiParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], StandardChi::new, positive_sf)
}

#[polars_expr(output_type=Float64)]
fn chi_ln_sf_scalar(inputs: &[Series], kwargs: ChiParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], StandardChi::new, positive_ln_sf)
}

#[polars_expr(output_type=Float64)]
fn chi_ppf_scalar(inputs: &[Series], kwargs: ChiParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], StandardChi::new, positive_ppf)
}

#[polars_expr(output_type=Float64)]
fn chi_isf_scalar(inputs: &[Series], kwargs: ChiParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], StandardChi::new, positive_isf)
}

/// From this `dof` `variance` and `entropy` are asymptotic series in `1 / dof`: their direct forms cancel terms of
/// order `dof` and `dof ln dof` down to a limit of order `1`.
const MOMENT_SERIES_FROM: f64 = 30.0;

/// The coefficients `c_j` of `dof^-j` in `dof - 2 (Gamma((dof + 1) / 2) / Gamma(dof / 2))^2`, from the Stirling
/// series of `ln Gamma(z + 1/2) - ln Gamma(z)`, whose `z^(1 - 2m)` coefficient is `(2^(1 - 2m) - 2) B_2m / (2m (2m -
/// 1))`.
const VARIANCE_SERIES: [f64; 14] = [
    0.5,
    -0.125,
    -0.0625,
    0.039_062_5,
    0.089_843_75,
    -0.051_757_812_5,
    -0.289_550_781_25,
    0.157_623_291_015_625,
    1.680_343_627_929_687_5,
    -0.884_029_388_427_734_4,
    -15.474_744_796_752_93,
    7.986_789_464_950_562,
    207.992_516_875_267_03,
    -106.197_644_904_255_87,
];

/// `(mean, variance)`, the mean `m_k = sqrt(2) Gamma((k + 1) / 2) / Gamma(k / 2)` at `k = dof` and the variance
/// `k - m_k^2`. From [`MOMENT_SERIES_FROM`] the variance is its series and the mean `sqrt(k - variance)`. Below it
/// both recur down from `k + 2`, `m_k = m_(k + 2) k / (k + 1)` and `v_k = k (1 + k v_(k + 2)) / (k + 1)^2`: every
/// term is positive, so nothing cancels as `k - m_k^2` does, and no `Gamma` is evaluated to over- or underflow.
fn mean_and_variance(dof: f64) -> (f64, f64) {
    if dof >= MOMENT_SERIES_FROM {
        let variance = polynomial(&VARIANCE_SERIES, dof.recip());
        return ((dof - variance).sqrt(), variance);
    }
    let (mean, variance) = mean_and_variance(dof + 2.0);
    let ratio = dof / (dof + 1.0);
    (ratio * mean, ratio * (1.0 + dof * variance) / (dof + 1.0))
}

/// `ln(pi e) / 2`, the entropy's limit as `dof` grows.
const HALF_LN_PI_E: f64 = 1.072_364_942_924_700_2;

/// The coefficients `c_j` of `dof^-j`, `j = 1..`, in the entropy less [`HALF_LN_PI_E`], from the Stirling series of
/// `ln Gamma(dof / 2)` and `psi(dof / 2)`.
const ENTROPY_SERIES: [f64; 13] = [
    -0.166_666_666_666_666_66,
    -0.166_666_666_666_666_66,
    -0.088_888_888_888_888_89,
    0.066_666_666_666_666_67,
    0.152_380_952_380_952_37,
    -0.126_984_126_984_126_98,
    -0.609_523_809_523_809_5,
    0.533_333_333_333_333_3,
    4.309_764_309_764_31,
    -3.878_787_878_787_879,
    -47.124_475_524_475_53,
    43.198_046_398_046_4,
    735.179_487_179_487_2,
];

/// Differential entropy (nats), `ln Gamma(dof / 2) + (dof - ln 2 - (dof - 1) psi(dof / 2)) / 2`.
fn entropy(dof: f64) -> f64 {
    if dof < MOMENT_SERIES_FROM {
        let half_dof = 0.5 * dof;
        return ln_gamma(half_dof) + 0.5 * (dof - LN_2 - (dof - 1.0) * digamma(half_dof));
    }
    let inverse_dof = dof.recip();
    HALF_LN_PI_E + polynomial(&ENTROPY_SERIES, inverse_dof) * inverse_dof
}

#[polars_expr(output_type=Float64)]
fn chi_mean(inputs: &[Series]) -> PolarsResult<Series> {
    single_param_moment(inputs, &DOF, |dof| mean_and_variance(dof).0)
}

#[polars_expr(output_type=Float64)]
fn chi_variance(inputs: &[Series]) -> PolarsResult<Series> {
    single_param_moment(inputs, &DOF, |dof| mean_and_variance(dof).1)
}

#[polars_expr(output_type=Float64)]
fn chi_entropy(inputs: &[Series]) -> PolarsResult<Series> {
    single_param_moment(inputs, &DOF, entropy)
}

/// `sqrt(2 G)` for `G` statrs' standard gamma draw, read from the random stream exactly as statrs' `ChiSquared(dof)`
/// reads it, so from `dof = 2` a seed's draws squared are that `ChiSquared`'s to an ulp or two. Below `dof = 2` statrs
/// scales a draw at shape `dof / 2 + 1` by `U^(2 / dof)`, which underflows where the chi draw is still a normal `f64`;
/// here the root is scaled by `e^(ln(U) / dof)` instead, so the draw is `0` only where it rounds to `0`, and it
/// differs from statrs' by about `|ln U^(2 / dof)|` ulps.
struct ChiSampler {
    gamma: Gamma,
    /// `dof` below `2`, where the gamma draw is made at `dof / 2 + 1` after `U`.
    boosted_dof: Option<f64>,
}

fn build_sampler(dof: f64) -> PolarsResult<ChiSampler> {
    let boosted_dof = (dof < 2.0).then_some(dof);
    let shape = if boosted_dof.is_some() {
        0.5 * dof + 1.0
    } else {
        0.5 * dof
    };
    let gamma = Gamma::new(shape, 1.0).map_err(|e| polars_err!(ComputeError: "{e}"))?;
    Ok(ChiSampler { gamma, boosted_dof })
}

#[inline]
fn draw(sampler: &ChiSampler, rng: &mut impl rand::Rng) -> f64 {
    let Some(dof) = sampler.boosted_dof else {
        return SQRT_2 * RandDistribution::sample(&sampler.gamma, rng).sqrt();
    };
    let uniform: f64 = rng.random();
    let root = SQRT_2 * RandDistribution::sample(&sampler.gamma, rng).sqrt();
    scale_exp(root, uniform.ln() / dof)
}

#[polars_expr(output_type=Float64)]
fn chi_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
    sample_per_row_binary(inputs, kwargs, &DOF, build_sampler, draw)
}

#[polars_expr(output_type=Float64)]
fn chi_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<ChiParams>,
) -> PolarsResult<Series> {
    let sampler = kwargs.params.build(build_sampler)?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&sampler, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn chi_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<ChiParams>,
) -> PolarsResult<Series> {
    let sampler = kwargs.params.build(build_sampler)?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| {
        draw(&sampler, rng)
    })
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn chi_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
    samples_per_row_binary(inputs, kwargs, &DOF, build_sampler, draw)
}
