//! `InverseGamma(shape, scale)` is `scale / Y` for `Y` the standard gamma of the same shape, so every value-keyed
//! method is `gamma.rs`'s incomplete gamma read at `t = scale / x` with the tails swapped: `P(X <= x)` is the gamma's
//! upper tail `Q(shape, t)` and `P(X > x)` its lower tail `P(shape, t)`. statrs' `InverseGamma` is not used: it
//! evaluates the same tails through the `gamma_ur` / `gamma_lr` that `gamma.rs` replaced, and its sampler draws
//! `+inf` wherever the gamma draw underflows, whatever `scale` is.

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::RngExt;
use rand_distr::{Open01, StandardNormal};
use statrs::function::gamma::{digamma, ln_gamma};

use crate::distributions::gamma::{self, IncompleteGamma};
use crate::distributions::{
    coerce_f64, moment, on_unit_interval, scale_exp, validated_pair, value_keyed_derived_ternary,
    ParamDomain, ParamPair, ScalarParams, Tail, Tails,
};
use crate::rng::{
    sample_by_index, sample_per_row_ternary, samples_by_index, samples_f64_output,
    samples_per_row_ternary, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

const SHAPE: ParamDomain = ParamDomain::positive("shape");
const SCALE: ParamDomain = ParamDomain::positive("scale");

fn check_params(shape: &Float64Chunked, scale: &Float64Chunked) -> PolarsResult<()> {
    SHAPE.check_column(shape)?;
    SCALE.check_column(scale)
}

#[derive(serde::Deserialize)]
struct InverseGammaParams {
    shape: f64,
    scale: f64,
}

impl ScalarParams<2> for InverseGammaParams {
    const DOMAINS: [ParamDomain; 2] = [SHAPE, SCALE];

    fn args(&self) -> [f64; 2] {
        [self.shape, self.scale]
    }
}

struct ScaledInverseGamma {
    standard: IncompleteGamma,
    shape: f64,
    scale: f64,
    ln_scale: f64,
}

impl ScaledInverseGamma {
    fn new(shape: f64, scale: f64) -> Self {
        Self {
            standard: IncompleteGamma::new(shape),
            shape,
            scale,
            ln_scale: scale.ln(),
        }
    }

    /// `(t, ln t)` for `x > 0`; `ln t` is `ln scale - ln x` where `t` has left the normal range, so an underflowed
    /// ratio keeps its logarithm. `x = +inf` is `t = 0` with `ln t = -inf`, where both tails read their edge.
    fn standard_point(&self, x: f64) -> (f64, f64) {
        let t = self.scale / x;
        let u = if t.is_normal() {
            t.ln()
        } else {
            self.ln_scale - x.ln()
        };
        (t, u)
    }

    /// The gamma's two tails at `x > 0`, or `None` where `scale / x` overflows, which puts `x` below all of `X`'s
    /// mass as far as `f64` can say.
    fn tails_at(&self, x: f64) -> Option<Tails> {
        let (t, u) = self.standard_point(x);
        t.is_finite().then(|| self.standard.tails(t, u))
    }

    /// The `x` where `X`'s `tail` is `q`, for `q` in `[0, 1]`: `scale / t` at the `t` where the gamma's other tail
    /// is `q`. Past `q = 1/2` it solves the complement at `ln(1 - q)`, exact by Sterbenz, so the solve always
    /// targets the smaller tail, and a target of `ln 0` is the support edge.
    fn quantile(&self, tail: Tail, q: f64) -> f64 {
        let (standard_tail, ln_target) = if q <= 0.5 {
            (tail.complement(), q.ln())
        } else {
            (tail, (-q).ln_1p())
        };
        if ln_target == f64::NEG_INFINITY {
            return if standard_tail == Tail::Lower {
                f64::INFINITY
            } else {
                0.0
            };
        }
        scale_exp(
            self.scale,
            -self.standard.ln_quantile(standard_tail, ln_target),
        )
    }

    /// `ln(shape / x)` from the ratio where it is normal: `ln shape - ln x` is `|ln shape| eps` off where the two
    /// cancel, `6e-14` relative on the density at `shape = 1e-300`.
    fn ln_shape_over(&self, x: f64) -> f64 {
        let ratio = self.shape / x;
        if ratio.is_normal() {
            ratio.ln()
        } else {
            self.shape.ln() - x.ln()
        }
    }
}

/// `ln(t^shape e^-t / Gamma(shape + 1)) + ln(shape / x)`: the density `scale^shape x^(-shape - 1) e^(-scale / x) /
/// Gamma(shape)` is the gamma's series prefactor at `t` times `shape / x`.
fn ln_pdf_value(dist: &ScaledInverseGamma, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        f64::NEG_INFINITY
    } else {
        let (t, u) = dist.standard_point(x);
        if t.is_finite() {
            dist.standard.ln_prefactor(t, u) + dist.ln_shape_over(x)
        } else {
            f64::NEG_INFINITY
        }
    })
}

/// `exp` of the log density: as `Gamma`'s, every factor over- or underflows on its own somewhere the density is
/// ordinary.
fn pdf_value(dist: &ScaledInverseGamma, x: f64) -> Option<f64> {
    ln_pdf_value(dist, x).map(f64::exp)
}

fn cdf_value(dist: &ScaledInverseGamma, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        0.0
    } else {
        dist.tails_at(x)
            .map_or(0.0, |tails| tails.probability(Tail::Upper))
    })
}

fn ln_cdf_value(dist: &ScaledInverseGamma, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        f64::NEG_INFINITY
    } else {
        dist.tails_at(x)
            .map_or(f64::NEG_INFINITY, |tails| tails.ln_probability(Tail::Upper))
    })
}

fn sf_value(dist: &ScaledInverseGamma, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        1.0
    } else {
        dist.tails_at(x)
            .map_or(1.0, |tails| tails.probability(Tail::Lower))
    })
}

fn ln_sf_value(dist: &ScaledInverseGamma, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        0.0
    } else {
        dist.tails_at(x)
            .map_or(0.0, |tails| tails.ln_probability(Tail::Lower))
    })
}

fn ppf_value(dist: &ScaledInverseGamma, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(Tail::Lower, q), q)
}

fn isf_value(dist: &ScaledInverseGamma, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(Tail::Upper, q), q)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, ScaledInverseGamma::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, ScaledInverseGamma::new, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, ScaledInverseGamma::new, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, ScaledInverseGamma::new, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, ScaledInverseGamma::new, sf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, ScaledInverseGamma::new, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, ScaledInverseGamma::new, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_isf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, ScaledInverseGamma::new, isf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_pdf_scalar(inputs: &[Series], kwargs: InverseGammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledInverseGamma::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_ln_pdf_scalar(
    inputs: &[Series],
    kwargs: InverseGammaParams,
) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledInverseGamma::new, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_cdf_scalar(inputs: &[Series], kwargs: InverseGammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledInverseGamma::new, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_ln_cdf_scalar(
    inputs: &[Series],
    kwargs: InverseGammaParams,
) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledInverseGamma::new, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_sf_scalar(inputs: &[Series], kwargs: InverseGammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledInverseGamma::new, sf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_ln_sf_scalar(
    inputs: &[Series],
    kwargs: InverseGammaParams,
) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledInverseGamma::new, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_ppf_scalar(inputs: &[Series], kwargs: InverseGammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledInverseGamma::new, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_isf_scalar(inputs: &[Series], kwargs: InverseGammaParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledInverseGamma::new, isf_value)
}

/// The validated `scale`, which the Python moments gate on.
#[polars_expr(output_type=Float64)]
fn inversegamma_scale(inputs: &[Series]) -> PolarsResult<Series> {
    validated_pair(inputs, coerce_f64, check_params)
}

/// Differential entropy (nats), `shape + ln(scale) + ln Gamma(shape) - (1 + shape) psi(shape)`. Past `gamma.rs`'s
/// series threshold that cancels terms of order `shape ln shape`, so there it is `ln(scale) + H(Y) - 2 psi(shape)`
/// for `Y` the standard gamma, from `H(scale / Y) = H(Y) + ln(scale) - 2 E[ln Y]`, whose terms grow as
/// `ln(shape) / 2` and `2 ln(shape)` and do not cancel.
fn entropy(shape: f64, scale: f64) -> f64 {
    if shape < gamma::ENTROPY_SERIES_FROM {
        return shape + scale.ln() + ln_gamma(shape) - (1.0 + shape) * digamma(shape);
    }
    scale.ln() + gamma::entropy(shape, 1.0) - 2.0 * digamma(shape)
}

#[polars_expr(output_type=Float64)]
fn inversegamma_entropy(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, check_params, entropy)
}

/// `scale / (shape - 1)`, `+inf` for `shape <= 1`, where the integral diverges.
#[polars_expr(output_type=Float64)]
fn inversegamma_mean(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, check_params, |shape, scale| {
        if shape > 1.0 {
            scale / (shape - 1.0)
        } else {
            f64::INFINITY
        }
    })
}

/// `spread (spread / (shape - 2))` with `spread = scale / (shape - 1)`, `+inf` for `shape <= 2`: `spread^2` alone
/// over- and underflows where the variance does not.
#[polars_expr(output_type=Float64)]
fn inversegamma_variance(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, check_params, |shape, scale| {
        if shape > 2.0 {
            let spread = scale / (shape - 1.0);
            spread * (spread / (shape - 2.0))
        } else {
            f64::INFINITY
        }
    })
}

/// `scale / ((shape - 1) sqrt(shape - 2))`, `+inf` for `shape <= 2`.
#[polars_expr(output_type=Float64)]
fn inversegamma_std(inputs: &[Series]) -> PolarsResult<Series> {
    moment(inputs, check_params, |shape, scale| {
        if shape > 2.0 {
            scale / (shape - 1.0) / (shape - 2.0).sqrt()
        } else {
            f64::INFINITY
        }
    })
}

/// `scale / Y` for `Y` Marsaglia and Tsang's gamma draw. Below `shape = 1` that draw is `Y' U^(1 / shape)` for `Y'`
/// a draw at `shape + 1`, and `U^(1 / shape)` alone underflows for half the draws at `shape = 1e-3`, so the factor is
/// applied to `scale / Y'` as `e^(-ln(U) / shape)`, in log space where `scale / Y'` has left the normal range: the
/// draw is `+inf` only where `scale / Y` itself leaves `f64`.
struct InverseGammaSampler {
    scale: f64,
    /// `a - 1/3` at the shape `a` the gamma draw is made at.
    d: f64,
    /// `1 / sqrt(9 d)`.
    c: f64,
    /// `1 / shape` below `shape = 1`, where the gamma draw is made at `shape + 1`.
    inverse_shape: Option<f64>,
}

fn build_sampler(shape: f64, scale: f64) -> PolarsResult<InverseGammaSampler> {
    let inverse_shape = (shape < 1.0).then(|| shape.recip());
    let d = if inverse_shape.is_some() {
        shape + 1.0
    } else {
        shape
    } - 1.0 / 3.0;
    Ok(InverseGammaSampler {
        scale,
        d,
        c: (9.0 * d).sqrt().recip(),
        inverse_shape,
    })
}

#[inline]
fn draw(sampler: &InverseGammaSampler, rng: &mut impl rand::Rng) -> f64 {
    let InverseGammaSampler {
        scale,
        d,
        c,
        inverse_shape,
    } = *sampler;
    let gamma = loop {
        let z: f64 = rng.sample(StandardNormal);
        let cube_root = 1.0 + c * z;
        if cube_root <= 0.0 {
            continue;
        }
        let v = cube_root * cube_root * cube_root;
        let u: f64 = rng.random();
        let z_squared = z * z;
        if u < 1.0 - 0.0331 * z_squared * z_squared
            || u.ln() < 0.5 * z_squared + d * (1.0 - v + v.ln())
        {
            break d * v;
        }
    };
    let reciprocal = scale / gamma;
    let Some(inverse_shape) = inverse_shape else {
        return reciprocal;
    };
    let uniform: f64 = rng.sample(Open01);
    let ln_boost = -uniform.ln() * inverse_shape;
    if reciprocal.is_normal() {
        scale_exp(reciprocal, ln_boost)
    } else {
        (scale.ln() - gamma.ln() + ln_boost).exp()
    }
}

#[polars_expr(output_type=Float64)]
fn inversegamma_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
    sample_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        check_params,
        build_sampler,
        draw,
    )
}

#[polars_expr(output_type=Float64)]
fn inversegamma_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<InverseGammaParams>,
) -> PolarsResult<Series> {
    let sampler = kwargs.params.build(build_sampler)?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&sampler, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn inversegamma_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<InverseGammaParams>,
) -> PolarsResult<Series> {
    let sampler = kwargs.params.build(build_sampler)?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| {
        draw(&sampler, rng)
    })
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn inversegamma_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
    samples_per_row_ternary(
        inputs,
        kwargs,
        coerce_f64,
        coerce_f64,
        check_params,
        build_sampler,
        draw,
    )
}
