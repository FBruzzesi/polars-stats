//! `StudentsT(dof, loc, scale)` is evaluated here rather than through statrs' `StudentsT`: its density switches to the
//! normal from `dof = 1e8`, which is unboundedly off in the polynomial tails; its `cdf` squares the standardised point,
//! which overflows to a tail of `0` past `|t| ~ 1.3e154`; and its `inverse_cdf` is statrs' incomplete-beta inverse,
//! which can panic or never return. The tails are our log-space incomplete beta at `x = dof / (dof + t^2)`,
//! with `y = t^2 / (dof + t^2)` formed directly beside it.

use std::borrow::Cow;
use std::f64::consts::{LN_2, SQRT_2};

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use statrs::distribution::StudentsT;
use statrs::function::erf::erfc_inv;
use statrs::function::gamma::digamma;

use crate::distributions::{
    cauchy, coerce_f64, on_unit_interval, single_param_moment, validated_triple,
    value_keyed_quaternary, ParamDomain, ParamTriple, ScalarParams,
};
use crate::fit::{fit_diagnostics, fit_diagnostics_output};
use crate::maths::elementary::{
    bracketed_newton, ln_abs_expm1, polynomial, scale_exp, unstandardise, UndividedZ,
};
use crate::maths::incomplete_beta::IncompleteBeta;
use crate::maths::stirling::LN_2PI_E;
use crate::maths::tails::{Tail, Tails};
use crate::rng::{
    sample_by_index, sample_per_row_quaternary, samples_by_index, samples_f64_output,
    samples_per_row_quaternary, SampleKwargs, SampleScalarKwargs, SamplesKwargs,
    SamplesScalarKwargs,
};

const DOF: ParamDomain = ParamDomain::positive("dof");
const LOC: ParamDomain = ParamDomain::finite("loc");
const SCALE: ParamDomain = ParamDomain::positive("scale");

fn build_dist(dof: f64, loc: f64, scale: f64) -> PolarsResult<StudentsT> {
    StudentsT::new(loc, scale, dof).map_err(|e| polars_err!(ComputeError: "{e}"))
}

#[derive(serde::Deserialize)]
pub(crate) struct StudentsTParams {
    dof: f64,
    loc: f64,
    scale: f64,
}

impl ScalarParams<3> for StudentsTParams {
    const DOMAINS: [ParamDomain; 3] = [DOF, LOC, SCALE];

    fn args(&self) -> [f64; 3] {
        [self.dof, self.loc, self.scale]
    }
}

/// From this `ln(t^2 / dof)` on, `x = dof / (dof + t^2)` is below `1e-300`, a decade short of subnormal: `ln x` is read
/// off `ln(t^2 / dof)` and the far tail off the leading term of its power series, whose correction is `O(x)`.
const FAR_FROM_LN_RATIO: f64 = 690.0; // keep in sync with `tools/accuracy/audit.py` and `precision_test.py`

/// The largest `r` whose `ln` is not above [`FAR_FROM_LN_RATIO`], so a normal `r` is classified without its `ln`.
const FAR_FROM_RATIO: f64 = 4.604_606_404_783_251e299;

/// From this `dof` on the quantile is the normal's, equal to it up to `O(1 / dof)`: past `~1e275` the solver's
/// `t^2 / dof` is subnormal next to the median.
const NORMAL_QUANTILE_FROM_DOF: f64 = 1e270;

/// `r = t^2 / dof` at a standardised point `t`: itself up to [`FAR_FROM_LN_RATIO`], its logarithm past it.
#[derive(Clone, Copy)]
enum Ratio {
    Near(f64),
    Far { ln_r: f64 },
}

impl Ratio {
    fn from_ln(ln_r: f64) -> Self {
        if ln_r > FAR_FROM_LN_RATIO {
            Self::Far { ln_r }
        } else {
            Self::Near(ln_r.exp())
        }
    }
}

/// The standard `t` distribution of `dof` degrees of freedom, with every `dof`-only term hoisted.
#[derive(Clone)]
struct StandardT {
    dof: f64,
    ln_dof: f64,
    sqrt_dof: f64,
    half_dof: f64,
    half_dof_plus_half: f64,
    /// `I_x(dof / 2, 1 / 2)`, twice the tail beyond `|t|`; its complement `I_y(1 / 2, dof / 2)` is twice the mass
    /// between `0` and `|t|`.
    beta: IncompleteBeta,
    ln_beta: f64,
    /// The log density at `0`, `-ln(sqrt(dof) B(dof / 2, 1 / 2))`.
    ln_peak: f64,
}

impl StandardT {
    fn new(dof: f64) -> Self {
        let half_dof = 0.5 * dof;
        let beta = IncompleteBeta::new(half_dof, 0.5);
        let ln_beta = beta.ln_beta();
        let ln_dof = dof.ln();
        Self {
            dof,
            ln_dof,
            sqrt_dof: dof.sqrt(),
            half_dof,
            half_dof_plus_half: half_dof + 0.5,
            beta,
            ln_beta,
            ln_peak: -0.5 * ln_dof - ln_beta,
        }
    }

    /// `ln((dof / 2) B(dof / 2, 1 / 2))`, relatively exact as `dof -> 0`.
    fn ln_half_dof_beta(&self) -> f64 {
        self.beta
            .ln_leading_coefficient_on(Tail::Lower)
            .map_or_else(
                || self.half_dof.ln() + self.ln_beta,
                |ln_coefficient| -ln_coefficient,
            )
    }

    /// The ratio at an undivided `t`. `ln_scale` is the log of the parameter itself, which `undivided` may have halved.
    fn ratio_at(&self, undivided: UndividedZ, ln_scale: f64) -> Ratio {
        let w = undivided.distance / undivided.scale / self.sqrt_dof;
        let r = w * w;
        if r.is_normal() {
            return if r > FAR_FROM_RATIO {
                Ratio::Far { ln_r: r.ln() }
            } else {
                Ratio::Near(r)
            };
        }
        if undivided.distance == 0.0 {
            return Ratio::Near(0.0);
        }
        let ln_r = if w.is_normal() {
            2.0 * w.abs().ln()
        } else {
            2.0 * (undivided.ln_distance() - ln_scale) - self.ln_dof
        };
        Ratio::from_ln(ln_r)
    }

    fn ratio_at_t(&self, t: f64) -> Ratio {
        self.ratio_at(UndividedZ::new(0.0, 1.0, t), 0.0)
    }

    fn ratio_at_ln_t(&self, ln_t: f64) -> Ratio {
        let t = ln_t.exp();
        if t.is_normal() {
            self.ratio_at_t(t)
        } else {
            Ratio::from_ln(2.0 * ln_t - self.ln_dof)
        }
    }

    /// `(dof + 1) / 2 ln(1 + r)`, the log density's fall from the peak.
    fn ln_decay(&self, ratio: Ratio) -> f64 {
        let ln_1p_r = match ratio {
            Ratio::Near(r) => r.ln_1p(),
            Ratio::Far { ln_r } => ln_r + (-ln_r).exp().ln_1p(),
        };
        self.half_dof_plus_half * ln_1p_r
    }

    fn ln_density(&self, ratio: Ratio) -> f64 {
        self.ln_peak - self.ln_decay(ratio)
    }

    /// `I_x(dof / 2, 1 / 2)` ([`Tail::Lower`]) and `I_y(1 / 2, dof / 2)` at the ratio, each formed directly.
    fn tails(&self, ratio: Ratio) -> Tails {
        let ln_r = match ratio {
            Ratio::Near(r) => {
                let total = 1.0 + r;
                return self.beta.tails(total.recip(), r / total);
            },
            Ratio::Far { ln_r } => ln_r,
        };
        let ln_x = -(ln_r + (-ln_r).exp().ln_1p());
        let ln_y = -ln_x.exp();
        let ln_far = self.half_dof * ln_x - self.ln_half_dof_beta();
        let (direct, ln_direct) = if ln_far <= -LN_2 {
            (Tail::Lower, ln_far)
        } else {
            (Tail::Upper, ln_one_minus_exp(ln_far))
        };
        Tails {
            ln_prefactor: self.half_dof * ln_x + 0.5 * ln_y - self.ln_beta,
            direct,
            ln_direct,
        }
    }

    /// `|t|` with `P(T < -|t|) = p`, for `p` in `[0, 1/2]`.
    fn quantile_magnitude(&self, p: f64) -> Magnitude {
        if p == 0.0 {
            return Magnitude::Value(f64::INFINITY);
        }
        if p == 0.5 {
            return Magnitude::Value(0.0);
        }
        if self.dof == 1.0 {
            let t = -cauchy::standard_quantile(p);
            if t.is_finite() {
                Magnitude::Value(t)
            } else {
                Magnitude::Log(cauchy::ln_overflowed_quantile(p))
            }
        } else if self.dof == 2.0 {
            Magnitude::Value((1.0 - 2.0 * p) / (2.0 * p * (1.0 - p)).sqrt())
        } else if self.dof == 4.0 {
            Magnitude::Value(quartic_quantile_magnitude(p))
        } else if self.dof >= NORMAL_QUANTILE_FROM_DOF {
            Magnitude::Value(SQRT_2 * erfc_inv(2.0 * p))
        } else {
            let equation = QuantileEquation::at(p);
            let ln_t = self.ln_quantile_magnitude(p, equation);
            let t = ln_t.exp();
            if t.is_normal() {
                Magnitude::Value(self.refine(t, equation))
            } else {
                Magnitude::Log(ln_t)
            }
        }
    }

    /// The residual of `equation` at `ratio`, increasing in `|t|`, and the log of its incomplete beta there.
    fn residual(&self, ratio: Ratio, equation: QuantileEquation) -> (f64, f64) {
        let ln_mass = self.tails(ratio).ln_probability(equation.tail);
        let residual = match equation.tail {
            Tail::Lower => equation.ln_mass - ln_mass,
            Tail::Upper => ln_mass - equation.ln_mass,
        };
        (residual, ln_mass)
    }

    /// One Newton step in `t` itself: the solve in `ln t` resolves `t` only to `eps |ln t|` relative. Either incomplete
    /// beta moves at `2 f(t)` in `t`.
    fn refine(&self, t: f64, equation: QuantileEquation) -> f64 {
        let ratio = self.ratio_at_t(t);
        let (residual, ln_mass) = self.residual(ratio, equation);
        let refined = t - residual * (ln_mass - LN_2 - self.ln_density(ratio)).exp();
        if refined.is_finite() {
            refined
        } else {
            t
        }
    }

    /// `ln|t|` with `P(T < -|t|) = p`, for `p` in `(0, 1/2)`: Newton on `equation` in `ln|t|`, every proposal clamped
    /// into a bisection bracket.
    ///
    /// The bracket is exact. With `x = dof / (dof + t^2)` and `a = dof / 2`, the hypergeometric series of the far
    /// tail gives `x^a / (a B) <= I_x(a, 1/2) <= x^a / (a B) (1 - x)^(-1/2)`. The left bound reaching `2p` puts `|t|` at
    /// least at `t_g`; past `t_g`, `(1 - x)^(-1/2)` is at most its value at `t_g`, which puts `|t|` at most at `t_h`.
    /// Deep in the tail the two meet, and `t_g` is the seed; elsewhere the seed is the Cornish-Fisher expansion
    /// (Abramowitz and Stegun 26.7.5).
    fn ln_quantile_magnitude(&self, p: f64, equation: QuantileEquation) -> f64 {
        let ln_p = p.ln();
        let a = self.half_dof;
        let ln_x_max = (LN_2 + ln_p + self.ln_half_dof_beta()) / a;
        let (mut lo, mut hi) = if ln_x_max < 0.0 {
            let ln_x_min = ln_x_max + 0.5 * ln_one_minus_exp(ln_x_max) / a;
            (self.ln_t_at_ln_x(ln_x_max), self.ln_t_at_ln_x(ln_x_min))
        } else {
            (MIN_LN_QUANTILE, MAX_LN_QUANTILE)
        };
        if lo > MAX_LN_QUANTILE {
            return f64::INFINITY;
        }
        lo -= BRACKET_SLACK * lo.abs().max(1.0);
        hi = (hi + BRACKET_SLACK * hi.abs().max(1.0)).min(MAX_LN_QUANTILE);
        bracketed_newton(self.cornish_fisher(p).ln(), lo, hi, |u| {
            let ratio = self.ratio_at_ln_t(u);
            let (residual, ln_mass) = self.residual(ratio, equation);
            let slope = (LN_2 + self.ln_density(ratio) + u - ln_mass).exp();
            (residual, slope)
        })
    }

    /// `ln|t|` at `ln x`: `t^2 = dof (1 - x) / x`.
    fn ln_t_at_ln_x(&self, ln_x: f64) -> f64 {
        0.5 * (self.ln_dof - ln_x + ln_one_minus_exp(ln_x))
    }

    /// The Cornish-Fisher `|t|` at the normal quantile of `p`, through the `dof^-4` term.
    fn cornish_fisher(&self, p: f64) -> f64 {
        let z = SQRT_2 * erfc_inv(2.0 * p);
        let z2 = z * z;
        let terms = [
            z,
            z * polynomial(&[1.0, 1.0], z2) / 4.0,
            z * polynomial(&[3.0, 16.0, 5.0], z2) / 96.0,
            z * polynomial(&[-15.0, 17.0, 19.0, 3.0], z2) / 384.0,
            z * polynomial(&[-945.0, -1920.0, 1482.0, 776.0, 79.0], z2) / 92160.0,
        ];
        polynomial(&terms, self.dof.recip())
    }
}

/// The equation the inverse solves at `p`: `I_x(dof / 2, 1 / 2) = 2p` in the tail, `I_y(1 / 2, dof / 2) = 1 - 2p`
/// from [`CENTRAL_FROM`] on, where `1 - 2p` is exact (Sterbenz) and `ln 2p` next to `-ln 2` would resolve a small `t`
/// only to `eps / t` relative.
#[derive(Clone, Copy)]
struct QuantileEquation {
    tail: Tail,
    ln_mass: f64,
}

const CENTRAL_FROM: f64 = 0.25;

impl QuantileEquation {
    fn at(p: f64) -> Self {
        if p <= CENTRAL_FROM {
            Self {
                tail: Tail::Lower,
                ln_mass: (2.0 * p).ln(),
            }
        } else {
            Self {
                tail: Tail::Upper,
                ln_mass: (1.0 - 2.0 * p).ln(),
            }
        }
    }
}

/// The bracket where no bound holds: `|t|` from `e^-800`, below the quantile at the largest `p` short of `1/2` for any
/// `dof` up to `f64::MAX`, to `e^1500`, which `scale * |t|` overflows at every positive `scale`.
const MIN_LN_QUANTILE: f64 = -800.0;
const MAX_LN_QUANTILE: f64 = 1500.0;

/// Relative widening of the exact bracket, against the rounding of the bounds themselves.
const BRACKET_SLACK: f64 = 1e-9;

/// `ln(1 - exp(l))` for `l <= 0`, relatively exact on both sides of `l = -ln 2`.
fn ln_one_minus_exp(l: f64) -> f64 {
    if l < -LN_2 {
        (-l.exp()).ln_1p()
    } else {
        ln_abs_expm1(l)
    }
}

/// The quantile at `dof = 4`, the root of a quartic: with `p (1 - p) = c^2 / 4` and `1 - 2p = s`,
/// `theta = atan2(s, c)`, `|t|^2 = 8 sin(2 theta / 3) sin(theta / 3) / c`. The textbook
/// `2 sqrt(cos(acos(c) / 3) / c - 1)` cancels in the difference and in `acos` near the center.
fn quartic_quantile_magnitude(p: f64) -> f64 {
    let c = 2.0 * (p * (1.0 - p)).sqrt();
    let theta = (1.0 - 2.0 * p).atan2(c);
    2.0 * (2.0 * (2.0 * theta / 3.0).sin() * (theta / 3.0).sin() / c).sqrt()
}

/// A standard quantile's magnitude, or its logarithm where `|t|` overflows while `scale |t|` may not.
enum Magnitude {
    Value(f64),
    Log(f64),
}

/// `StudentsT(dof, loc, scale)`: the standard distribution read at `t = (x - loc) / scale`, which is never formed
/// before the ratio `t^2 / dof` needs it. The standard part is borrowed where one `dof` serves every row.
struct ScaledT<'s> {
    standard: Cow<'s, StandardT>,
    loc: f64,
    scale: f64,
    ln_scale: f64,
}

impl<'s> ScaledT<'s> {
    fn new(dof: f64, loc: f64, scale: f64) -> Self {
        Self::over(Cow::Owned(StandardT::new(dof)), loc, scale)
    }

    fn over(standard: Cow<'s, StandardT>, loc: f64, scale: f64) -> Self {
        Self {
            standard,
            loc,
            scale,
            ln_scale: scale.ln(),
        }
    }

    fn undivided_t(&self, value: f64) -> UndividedZ {
        UndividedZ::new(self.loc, self.scale, value)
    }

    fn tails_at(&self, undivided_t: UndividedZ) -> Tails {
        let ratio = self.standard.ratio_at(undivided_t, self.ln_scale);
        self.standard.tails(ratio)
    }

    /// The cdf at `undivided_t`, and the sf at its mirror.
    fn lower_tail(&self, undivided_t: UndividedZ) -> f64 {
        let tails = self.tails_at(undivided_t);
        if undivided_t.distance < 0.0 {
            0.5 * tails.probability(Tail::Lower)
        } else {
            0.5 + 0.5 * tails.probability(Tail::Upper)
        }
    }

    /// The log of [`Self::lower_tail`]. On the near side it is `ln(1 - I_x / 2)` or `ln((1 + I_y) / 2)`, whichever
    /// incomplete beta was computed directly, so neither rounds a small answer away.
    fn ln_lower_tail(&self, undivided_t: UndividedZ) -> f64 {
        let tails = self.tails_at(undivided_t);
        if undivided_t.distance < 0.0 {
            return tails.ln_probability(Tail::Lower) - LN_2;
        }
        let direct = tails.ln_direct.exp();
        match tails.direct {
            Tail::Lower => (-0.5 * direct).ln_1p(),
            Tail::Upper => direct.ln_1p() - LN_2,
        }
    }

    /// The point where `tail` is `q`, solved on `min(q, 1 - q)` (exact by Sterbenz past `1/2`). `loc` may bring back a
    /// `scale |t|` that overflows, so neither arm adds an infinite distance.
    fn quantile(&self, tail: Tail, q: f64) -> f64 {
        let (tail, p) = if q <= 0.5 {
            (tail, q)
        } else {
            (tail.complement(), 1.0 - q)
        };
        let sign = if tail == Tail::Lower { -1.0 } else { 1.0 };
        match self.standard.quantile_magnitude(p) {
            Magnitude::Value(t) => unstandardise(self.loc, self.scale, sign * t),
            Magnitude::Log(ln_t) => {
                let distance = scale_exp(self.scale, ln_t);
                if distance.is_finite() {
                    self.loc + sign * distance
                } else {
                    2.0 * (0.5 * self.loc + sign * scale_exp(self.scale, ln_t - LN_2))
                }
            },
        }
    }

    fn ln_density_at(&self, undivided_t: UndividedZ) -> f64 {
        let ratio = self.standard.ratio_at(undivided_t, self.ln_scale);
        self.standard.ln_density(ratio) - self.ln_scale
    }
}

fn ln_pdf_value(dist: &ScaledT, v: f64) -> Option<f64> {
    Some(dist.ln_density_at(dist.undivided_t(v)))
}

/// `exp` of the log density, as `Gamma`'s: `(1 + t^2 / dof)^(-(dof + 1) / 2)` over- or underflows on its own where
/// the density is ordinary.
fn pdf_value(dist: &ScaledT, v: f64) -> Option<f64> {
    ln_pdf_value(dist, v).map(f64::exp)
}

fn cdf_value(dist: &ScaledT, v: f64) -> Option<f64> {
    Some(dist.lower_tail(dist.undivided_t(v)))
}

fn ln_cdf_value(dist: &ScaledT, v: f64) -> Option<f64> {
    Some(dist.ln_lower_tail(dist.undivided_t(v)))
}

fn sf_value(dist: &ScaledT, v: f64) -> Option<f64> {
    Some(dist.lower_tail(dist.undivided_t(v).mirrored()))
}

fn ln_sf_value(dist: &ScaledT, v: f64) -> Option<f64> {
    Some(dist.ln_lower_tail(dist.undivided_t(v).mirrored()))
}

fn ppf_value(dist: &ScaledT, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(Tail::Lower, q), q)
}

/// `isf(q) = ppf(1 - q)` through the symmetry `2 loc - ppf(q)`, solved on `q` itself.
fn isf_value(dist: &ScaledT, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(Tail::Upper, q), q)
}

fn value_keyed(
    inputs: &[Series],
    select: impl Fn(&ScaledT<'_>, f64) -> Option<f64>,
) -> PolarsResult<Series> {
    let shared = shared_standard(&inputs[1])?;
    value_keyed_quaternary(
        inputs,
        StudentsTParams::check_columns,
        |dof, loc, scale| {
            let standard = shared
                .as_ref()
                .map_or_else(|| Cow::Owned(StandardT::new(dof)), Cow::Borrowed);
            Ok(ScaledT::over(standard, loc, scale))
        },
        select,
    )
}

/// The standard distribution of a length-1 `dof`, built once rather than on every row it is broadcast to.
fn shared_standard(dof: &Series) -> PolarsResult<Option<StandardT>> {
    if dof.len() != 1 {
        return Ok(None);
    }
    let dof = coerce_f64(dof)?;
    DOF.check_column(&dof)?;
    Ok(dof.get(0).map(StandardT::new))
}

#[polars_expr(output_type=Float64)]
fn studentst_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ln_pdf_value)
}

#[polars_expr(output_type_func=fit_diagnostics_output)]
fn studentst_fit_diagnostics(inputs: &[Series]) -> PolarsResult<Series> {
    fit_diagnostics(
        inputs,
        |[dof, loc, scale]| ScaledT::new(dof, loc, scale),
        ln_pdf_value,
    )
}

#[polars_expr(output_type=Float64)]
fn studentst_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, sf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_isf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, isf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_pdf_scalar(inputs: &[Series], kwargs: StudentsTParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledT::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_ln_pdf_scalar(inputs: &[Series], kwargs: StudentsTParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledT::new, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_cdf_scalar(inputs: &[Series], kwargs: StudentsTParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledT::new, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_ln_cdf_scalar(inputs: &[Series], kwargs: StudentsTParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledT::new, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_sf_scalar(inputs: &[Series], kwargs: StudentsTParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledT::new, sf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_ln_sf_scalar(inputs: &[Series], kwargs: StudentsTParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledT::new, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_ppf_scalar(inputs: &[Series], kwargs: StudentsTParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledT::new, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn studentst_isf_scalar(inputs: &[Series], kwargs: StudentsTParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], ScaledT::new, isf_value)
}

/// The validated `scale`, which the Python moments gate on.
#[polars_expr(output_type=Float64)]
fn studentst_scale(inputs: &[Series]) -> PolarsResult<Series> {
    validated_triple(inputs, StudentsTParams::check_columns)
}

/// From this `dof` the standard entropy is its asymptotic series: the direct form's digamma difference is `~1 / dof`
/// and cancels more digits as `dof` grows. The 13 terms below are within `6.4e-17` relative here.
const ENTROPY_SERIES_FROM: f64 = 20.0;

/// The coefficients `c_j` of `dof^-j`, `j = 1..=13`, in the standard entropy less `ln(2 pi e) / 2`.
const ENTROPY_SERIES: [f64; 13] = [
    1.0,
    0.25,
    -1.0 / 6.0,
    -0.125,
    0.3,
    0.25,
    -17.0 / 14.0,
    -17.0 / 16.0,
    155.0 / 18.0,
    7.75,
    -2073.0 / 22.0,
    -691.0 / 8.0,
    38227.0 / 26.0,
];

/// The standard distribution's differential entropy (nats),
/// `(dof + 1) / 2 (psi((dof + 1) / 2) - psi(dof / 2)) + ln(sqrt(dof) B(dof / 2, 1 / 2))`.
fn standard_entropy(dof: f64) -> f64 {
    if dof < ENTROPY_SERIES_FROM {
        let standard = StandardT::new(dof);
        return standard.half_dof_plus_half
            * (digamma(standard.half_dof_plus_half) - digamma(standard.half_dof))
            - standard.ln_peak;
    }
    let inverse_dof = dof.recip();
    0.5 * LN_2PI_E + polynomial(&ENTROPY_SERIES, inverse_dof) * inverse_dof
}

/// The entropy of the standard distribution, which depends on `dof` alone.
#[polars_expr(output_type=Float64)]
fn studentst_entropy(inputs: &[Series]) -> PolarsResult<Series> {
    single_param_moment(inputs, &DOF, standard_entropy)
}

/// statrs' draw: `Gamma(dof / 2, 1 / 2)`, then a normal of scale `scale sqrt(dof / g)` (Devroye). At a tiny `dof`
/// the gamma draw underflows to `0` and the draw is `+-inf`, as scipy's.
#[inline]
fn draw(dist: &StudentsT, rng: &mut impl rand::Rng) -> f64 {
    RandDistribution::sample(dist, rng)
}

#[polars_expr(output_type=Float64)]
fn studentst_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
    sample_per_row_quaternary(
        inputs,
        kwargs,
        StudentsTParams::check_columns,
        build_dist,
        draw,
    )
}

#[polars_expr(output_type=Float64)]
fn studentst_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<StudentsTParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn studentst_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<StudentsTParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn studentst_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
    samples_per_row_quaternary(
        inputs,
        kwargs,
        StudentsTParams::check_columns,
        build_dist,
        draw,
    )
}
