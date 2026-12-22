//! The regularized incomplete beta `I_x(a, b)` behind the density and both tails is evaluated here in log space, not
//! through statrs' `beta_reg`: its continued fraction stops at 141 terms, which truncates silently from shapes of
//! about `1e4`, its prefactor sums `ln_gamma` terms that cancel to `4.7e-9` absolute in the log at `a = b = 1e6`,
//! and its linear result underflows where the log is still representable. `ppf` and `isf` solve on it, and `entropy`
//! and the samplers run statrs.

use std::cell::OnceCell;
use std::f64::consts::SQRT_2;

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use statrs::distribution::Beta;
use statrs::function::erf::erfc_inv;
use statrs::statistics::Distribution as StatrsDistribution;

use crate::distributions::gamma::{
    scaled_ln_1p_mx, stirling_remainder, CONVERGENCE_EPS, LN_2PI, STIRLING_FROM,
    STIRLING_REMAINDER_SERIES,
};
use crate::distributions::{
    coerce_f64, on_unit_interval, param_keyed, validated_pair, value_keyed_derived_ternary,
    ParamDomain, ParamPair, ScalarParams,
};
use crate::maths::elementary::{bracketed_newton, expm1};
use crate::maths::tails::{Tail, Tails};
use crate::rng::{
    sample_by_index, sample_per_row_ternary, samples_by_index, samples_f64_output,
    samples_per_row_ternary, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

const A: ParamDomain = ParamDomain::positive("a");
const B: ParamDomain = ParamDomain::positive("b");

fn check_params(a: &Float64Chunked, b: &Float64Chunked) -> PolarsResult<()> {
    A.check_column(a)?;
    B.check_column(b)
}

fn build_dist(a: f64, b: f64) -> PolarsResult<Beta> {
    Beta::new(a, b).map_err(|e| polars_err!(ComputeError: "{e}"))
}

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

/// `ln Gamma(b + a) - ln Gamma(b)`, relatively exact as `a -> 0` where the difference of two `ln_gamma` calls
/// keeps only their absolute rounding. Below [`STIRLING_FROM`] `b` is shifted up by the recurrence, which
/// contributes `ln prod(1 + a / z)`; from there Stirling's formula is `(z - 1/2) ln(1 + a / z) - a + a ln(z + a)`
/// plus the remainders' increment, whose rounding is `eps a` against a value of at least `a ln 10`.
fn ln_gamma_increment(b: f64, a: f64) -> f64 {
    let (shifted, ln_steps) = shift_to_stirling(b, a);
    (shifted - 0.5) * (a / shifted).ln_1p() - a
        + a * (shifted + a).ln()
        + stirling_remainder_increment(shifted, a)
        - ln_steps
}

/// `b` shifted to [`STIRLING_FROM`] by unit steps `z`, and `ln prod(1 + a / z)` over them. The product is kept as
/// its excess over `1`, so one `ln_1p` reads it to full relative precision, without a branch per step. The excess
/// overflows only when a first `z` is below about `1e-300 a`, and then each step takes its own `ln_1p`.
fn shift_to_stirling(b: f64, a: f64) -> (f64, f64) {
    let mut shifted = b;
    let mut excess = 0.0_f64;
    while shifted < STIRLING_FROM {
        let step = a / shifted;
        excess = excess.mul_add(step, excess + step);
        shifted += 1.0;
    }
    if excess.is_finite() {
        return (shifted, excess.ln_1p());
    }
    let (mut shifted, mut ln_steps) = (b, 0.0);
    while shifted < STIRLING_FROM {
        ln_steps += (a / shifted).ln_1p();
        shifted += 1.0;
    }
    (shifted, ln_steps)
}

/// `mu(z + a) - mu(z)` term by term, each `z^-n ((z / (z + a))^n - 1)` as `z^-n (r - 1)(1 + r + ... + r^(n-1))`
/// with `r - 1 = -a / (z + a)`: the literal difference of two remainders near `1 / (12 z)` keeps only their
/// absolute rounding, `1e-18`, where the increment itself is `O(a)`.
fn stirling_remainder_increment(z: f64, a: f64) -> f64 {
    let r = z / (z + a);
    let (inverse, inverse_squared) = (z.recip(), (z * z).recip());
    let (mut geometric, mut r_power, mut z_power, mut total) = (0.0, 1.0, inverse, 0.0);
    for (index, coefficient) in STIRLING_REMAINDER_SERIES.iter().enumerate() {
        for _ in 0..if index == 0 { 1 } else { 2 } {
            geometric += r_power;
            r_power *= r;
        }
        total += coefficient * z_power * geometric;
        z_power *= inverse_squared;
    }
    total * (-a / (z + a))
}

/// From [`STIRLING_FROM`] on in both shapes the prefactor is DiDonato and Morris' `brcomp` form, which has
/// no `a ln a`-sized terms to cancel; below it `ln B(a, b)` is read off [`series_offset`] at the smaller shape, so
/// no term goes through statrs' `ln_gamma` and its `1e-14`.
#[derive(Clone)]
enum LnPrefactor {
    LnBeta(f64),
    /// `ln(x0^a y0^b / B(a, b)) = ln(a b / (2 pi (a + b))) / 2 - mu(a) - mu(b) + mu(a + b)` at the mean
    /// `x0 = a / (a + b)`, with `ln x0` and `ln y0`.
    Stirling {
        at_mean: f64,
        ln_x0: f64,
        ln_y0: f64,
    },
}

/// The regularized incomplete beta of shapes `(a, b)`, with every shape-only term hoisted.
///
/// Every evaluation takes the point twice, as `x` and as its complement `y = 1 - x`, and reads each logarithm
/// off whichever of the two is the smaller, so a caller holding only `y` exactly never forms `1 - y`.
// TODO(FBruzzesi): Drop the series and the continued fraction for statrs' once one release has both the truncation fix,
// https://github.com/statrs-dev/statrs/issues/434, and log-space tails, https://github.com/statrs-dev/statrs/issues/338:
// the first alone removes no code. The precision tests are the bar.
#[derive(Clone)]
pub(super) struct IncompleteBeta {
    a: f64,
    b: f64,
    sum: f64,
    /// `a + b` less its rounded [`Self::sum`], exactly.
    sum_correction: f64,
    prefactor: LnPrefactor,
    /// `-ln(s B(a, b))` for the smaller shape `s`, relatively exact, where `s <= 1` and its series reads it.
    small_series: Option<f64>,
    /// The same for the larger shape where it is at most `1` too, computed on first use: a point reads one side's
    /// series, and a build per row evaluates one point.
    large_series: OnceCell<f64>,
}

/// Terms after which the series or the continued fraction gives up and answers `NaN`, `3.5 ms` of work. Only points
/// next to the mean, `lambda ~ 0`, need many: the continued fraction takes 551 terms at `a = b = 1e6` and about
/// `4.4 (a + b)^(1/3)` beyond, so it answers there up to `a + b ~ 1e16`; 1.4 standard deviations away takes 155 at
/// `1e6`.
const MAX_TERMS: u32 = 1_000_000;

/// `-ln(a B(a, b))` as `ln Gamma(a + b) - ln Gamma(b) - ln Gamma(1 + a)`, every term `O(a)` as `a -> 0`.
fn series_offset(a: f64, b: f64) -> f64 {
    ln_gamma_increment(b, a) - ln_gamma_increment(1.0, a)
}

/// `(ln x, ln y)` for `x + y = 1`, each read off the smaller of the two: the larger one has rounded.
pub(super) fn ln_complements(x: f64, y: f64) -> (f64, f64) {
    (
        if x <= y { x.ln() } else { (-y).ln_1p() },
        if y <= x { y.ln() } else { (-x).ln_1p() },
    )
}

impl IncompleteBeta {
    pub(super) fn new(a: f64, b: f64) -> Self {
        let (small, large) = if a <= b { (a, b) } else { (b, a) };
        let sum = a + b;
        let small_offset = (small < STIRLING_FROM).then(|| series_offset(small, large));
        let prefactor = match small_offset {
            Some(offset) => LnPrefactor::LnBeta(-offset - small.ln()),
            None => {
                let remainders =
                    stirling_remainder(a) + stirling_remainder(b) - stirling_remainder(sum);
                let ln_large_share = -(small / large).ln_1p();
                let ln_small_share = -(large / small).ln_1p();
                let (ln_x0, ln_y0) = if a <= b {
                    (ln_small_share, ln_large_share)
                } else {
                    (ln_large_share, ln_small_share)
                };
                LnPrefactor::Stirling {
                    at_mean: 0.5 * (small.ln() + ln_large_share - LN_2PI) - remainders,
                    ln_x0,
                    ln_y0,
                }
            },
        };
        Self {
            a,
            b,
            sum,
            sum_correction: small - (sum - large),
            prefactor,
            small_series: small_offset.filter(|_| small <= 1.0),
            large_series: OnceCell::new(),
        }
    }

    /// `ln B(a, b)`. Relatively exact where the smaller shape is below [`STIRLING_FROM`]; from there it is read back
    /// off the prefactor at the mean, which cancels terms of order `a ln a`.
    pub(super) fn ln_beta(&self) -> f64 {
        match self.prefactor {
            LnPrefactor::LnBeta(ln_beta) => ln_beta,
            LnPrefactor::Stirling {
                at_mean,
                ln_x0,
                ln_y0,
            } => self.a * ln_x0 + self.b * ln_y0 - at_mean,
        }
    }

    /// `-ln(shape B(a, b))` for `shape` = `a` ([`Tail::Lower`]) or `b`, where that shape is at most `1`.
    pub(super) fn series_offset_on(&self, side: Tail) -> Option<f64> {
        let (shape, other) = match side {
            Tail::Lower => (self.a, self.b),
            Tail::Upper => (self.b, self.a),
        };
        if shape > 1.0 {
            None
        } else if (side == Tail::Lower) == (self.a <= self.b) {
            self.small_series
        } else {
            Some(
                *self
                    .large_series
                    .get_or_init(|| series_offset(shape, other)),
            )
        }
    }

    /// `lambda = a - (a + b) x = (a + b) y - b`, by `fma` off the smaller of `x` and `y`, which the caller holds
    /// exactly. The rounding of `a + b` is added back: the mean is `sqrt(a + b)` standard deviations from `0`, so it
    /// would cost `1e-11` relative at shapes of `1e9`.
    fn excess(&self, x: f64, y: f64) -> f64 {
        if x <= y {
            (-self.sum).mul_add(x, self.a) - self.sum_correction * x
        } else {
            self.sum.mul_add(y, -self.b) + self.sum_correction * y
        }
    }

    /// `ln(x^a y^b / B(a, b))` at a point given as `x`, `y = 1 - x` and their logarithms. In the Stirling form it
    /// is `a (ln(1 + e) - e) + b (ln(1 + f) - f)` plus its value at the mean, with `x = x0 (1 + e)`,
    /// `y = y0 (1 + f)` and `a e + b f = 0`, the excess `lambda = a - (a + b) x` read by [`Self::excess`].
    pub(super) fn ln_prefactor(&self, x: f64, y: f64, ln_x: f64, ln_y: f64) -> f64 {
        let (a, b) = (self.a, self.b);
        match self.prefactor {
            LnPrefactor::LnBeta(ln_beta) => a * ln_x + b * ln_y - ln_beta,
            LnPrefactor::Stirling {
                at_mean,
                ln_x0,
                ln_y0,
            } => {
                let lambda = self.excess(x, y);
                scaled_ln_1p_mx(a, -lambda / a, || ln_x - ln_x0)
                    + scaled_ln_1p_mx(b, lambda / b, || ln_y - ln_y0)
                    + at_mean
            },
        }
    }

    /// `ln(x^(a - 1) y^(b - 1) / B(a, b))` at an interior point, the prefactor over `x y`. Below [`STIRLING_FROM`] the
    /// exponents are reduced first, so a shape of `1` drops its logarithm exactly.
    fn ln_density(&self, x: f64, y: f64) -> f64 {
        let (ln_x, ln_y) = ln_complements(x, y);
        match self.prefactor {
            LnPrefactor::LnBeta(ln_beta) => (self.a - 1.0) * ln_x + (self.b - 1.0) * ln_y - ln_beta,
            LnPrefactor::Stirling { .. } => self.ln_prefactor(x, y, ln_x, ln_y) - ln_x - ln_y,
        }
    }

    /// Both tails at the point `(x, y)`, `x + y = 1`: `I_x(a, b)` is [`Tail::Lower`], its complement
    /// `I_y(b, a)` [`Tail::Upper`].
    ///
    /// The point is oriented as `(shape, other_shape, u) = (a, b, x)` or `(b, a, y)`, so the tail evaluated there is
    /// never formed as a complement. Where the side `u < (shape + 1) / (a + b + 2)` has `shape <= 1`, that tail can
    /// sit next to `1` with its complement carrying the answer, so the power series gives both; there `u < 2/3`,
    /// which bounds the series' length. The side is read off the smaller of `x` and `y`: the larger one has rounded.
    /// Otherwise the side below the mean, `lambda >= 0`, has `shape > 1` (the two sides differ only where both shapes
    /// are), its tail is below `1 - e^-1`, and the continued fraction times the prefactor gives it.
    pub(super) fn tails(&self, x: f64, y: f64) -> Tails {
        let (a, b) = (self.a, self.b);
        if x == 0.0 || y == 0.0 {
            let smaller = if x == 0.0 { Tail::Lower } else { Tail::Upper };
            return Tails {
                ln_prefactor: f64::NEG_INFINITY,
                smaller,
                ln_smaller: f64::NEG_INFINITY,
            };
        }
        let (ln_x, ln_y) = ln_complements(x, y);
        let ln_prefactor = self.ln_prefactor(x, y, ln_x, ln_y);
        let on_lower_side = if x <= y {
            x < (a + 1.0) / (self.sum + 2.0)
        } else {
            y > (b + 1.0) / (self.sum + 2.0)
        };
        let series = if on_lower_side {
            self.series_offset_on(Tail::Lower)
                .map(|offset| (Tail::Lower, a, b, x, a * ln_x + offset))
        } else {
            self.series_offset_on(Tail::Upper)
                .map(|offset| (Tail::Upper, b, a, y, b * ln_y + offset))
        };
        let (smaller, ln_smaller) = if let Some((side, shape, other_shape, u, exponent)) = series {
            let (ln_side, ln_other) = power_series(shape, other_shape, u, exponent);
            if ln_side <= ln_other {
                (side, ln_side)
            } else {
                (side.complement(), ln_other)
            }
        } else {
            let lambda = self.excess(x, y);
            let (side, shape, other_shape, u, v) = if lambda >= 0.0 {
                (Tail::Lower, a, b, x, y)
            } else {
                (Tail::Upper, b, a, y, x)
            };
            let fraction = continued_fraction(shape, other_shape, u, v, lambda.abs());
            (side, ln_prefactor + fraction.ln())
        };
        Tails {
            ln_prefactor,
            smaller,
            ln_smaller,
        }
    }

    /// `ln x` ([`Tail::Lower`]) or `ln y` where that tail's leading term, `x^a / (a B(a, b))` or `y^b / (b B(a, b))`,
    /// is `e^ln_mass`. Exact to `O(x)` where the root is small.
    fn ln_leading_term_root(&self, tail: Tail, ln_mass: f64) -> f64 {
        let shape = match tail {
            Tail::Lower => self.a,
            Tail::Upper => self.b,
        };
        let ln_shape_beta = self
            .series_offset_on(tail)
            .map_or_else(|| shape.ln() + self.ln_beta(), |offset| -offset);
        (ln_mass + ln_shape_beta) / shape
    }

    /// The `x` where `tail` is `level`, for `level` in `[0, 1]`: the support bounds at `0` and `1`, `NaN` where the
    /// solve does not converge.
    ///
    /// The solve matches the log of whichever tail is at most `1/2`; past `level = 1/2` that is the complement, at
    /// `ln(1 - level)`. A root whose `x` or `y` is below the smallest normal float is the leading term's root, since
    /// `x` moves there in subnormal steps no solve resolves. That term is accurate unless the other shape is near
    /// `1 / x`, past `1e290`.
    // TODO(FBruzzesi): Replace with statrs' `inverse_cdf` once a release fixes all of
    // https://github.com/statrs-dev/statrs/issues/435: it must always return, never panic, and be
    // accurate at small shapes and in the far tails. The `Beta` quantile tests are the bar.
    fn quantile(&self, tail: Tail, level: f64) -> f64 {
        if level == 0.0 || level == 1.0 {
            let at_lower_bound = (level == 0.0) == (tail == Tail::Lower);
            return if at_lower_bound { 0.0 } else { 1.0 };
        }
        let (ln_level, ln_complement) = (level.ln(), (-level).ln_1p());
        let (ln_lower_mass, ln_upper_mass) = match tail {
            Tail::Lower => (ln_level, ln_complement),
            Tail::Upper => (ln_complement, ln_level),
        };
        let ln_x_leading = self.ln_leading_term_root(Tail::Lower, ln_lower_mass);
        if ln_x_leading < LN_MIN_POSITIVE {
            return ln_x_leading.exp();
        }
        let ln_y_leading = self.ln_leading_term_root(Tail::Upper, ln_upper_mass);
        if ln_y_leading < LN_MIN_POSITIVE {
            return 1.0;
        }
        let (solved, solved_level, ln_target) = if level <= 0.5 {
            (tail, level, ln_level)
        } else {
            (tail.complement(), 1.0 - level, ln_complement)
        };
        let seed = self.log_odds_seed(solved, solved_level, ln_x_leading, ln_y_leading);
        let u = bracketed_newton(seed, -MAX_LOG_ODDS, MAX_LOG_ODDS, |u| {
            let (x, y) = point_at_log_odds(u);
            let tails = self.tails(x, y);
            let ln_mass = tails.ln_probability(solved);
            let residual = log_residual(solved, ln_mass, ln_target);
            let slope = (tails.ln_prefactor - ln_mass).exp();
            // Halley's step, as Newton's on `slope (1 - residual s / 2)`, with `s` the derivative of `ln slope`.
            let ln_slope_derivative = self.a * y - self.b * x
                + match solved {
                    Tail::Lower => -slope,
                    Tail::Upper => slope,
                };
            let halley_factor = 1.0 - 0.5 * residual * ln_slope_derivative / slope;
            if (0.5..=2.0).contains(&halley_factor) {
                (residual, slope * halley_factor)
            } else {
                (residual, slope)
            }
        });
        self.refine(u, solved, ln_target)
    }

    /// The matched tail's leading-term root while it lies on that tail's side of the mean, else the normal
    /// approximation to the log-odds, mean `ln(a / b)` and variance `1 / a + 1 / b`, at the level's `z`.
    fn log_odds_seed(
        &self,
        solved: Tail,
        solved_level: f64,
        ln_x_leading: f64,
        ln_y_leading: f64,
    ) -> f64 {
        let (a, b) = (self.a, self.b);
        let (ln_x, ln_y) = (ln_x_leading, ln_y_leading);
        let leading = match solved {
            Tail::Lower => (ln_x < -(b / a).ln_1p()).then(|| ln_x - (-ln_x.exp()).ln_1p()),
            Tail::Upper => (ln_y < -(a / b).ln_1p()).then(|| (-ln_y.exp()).ln_1p() - ln_y),
        };
        leading.unwrap_or_else(|| {
            let z = SQRT_2 * erfc_inv(2.0 * solved_level);
            let z = if solved == Tail::Lower { -z } else { z };
            (a / b).ln() + z * (a.recip() + b.recip()).sqrt()
        })
    }

    /// `x` at the log-odds `u`, after one Newton step in `x` itself where `x <= 1/2` is a normal float: the solve in
    /// `u` resolves `x` only to `eps |u|` relative. Above `1/2` the rounding of `x` is the larger error. A step that is
    /// not finite or leaves `(0, 1)` is dropped.
    fn refine(&self, u: f64, solved: Tail, ln_target: f64) -> f64 {
        let (x, y) = point_at_log_odds(u);
        if !(x <= y && x.is_normal()) {
            return x;
        }
        let ln_mass = self.tails(x, y).ln_probability(solved);
        let step =
            log_residual(solved, ln_mass, ln_target) * (ln_mass - self.ln_density(x, y)).exp();
        let refined = x - step;
        if refined > 0.0 && refined < 1.0 {
            refined
        } else {
            x
        }
    }
}

/// `ln_mass - ln_target` for the tail `solved`, signed to increase in `x`.
fn log_residual(solved: Tail, ln_mass: f64, ln_target: f64) -> f64 {
    match solved {
        Tail::Lower => ln_mass - ln_target,
        Tail::Upper => ln_target - ln_mass,
    }
}

/// `ln f64::MIN_POSITIVE`, below which `x` or `y` is subnormal.
const LN_MIN_POSITIVE: f64 = -708.396_418_532_264_1;

/// The log-odds bracket: within it both `x` and `y` are normal floats.
const MAX_LOG_ODDS: f64 = -LN_MIN_POSITIVE;

/// `(x, y)` at the log-odds `u = ln(x / y)`, the smaller one as `e^-|u| / (1 + e^-|u|)` rather than a complement.
fn point_at_log_odds(u: f64) -> (f64, f64) {
    let odds = (-u.abs()).exp();
    let (small, large) = (odds / (1.0 + odds), (1.0 + odds).recip());
    if u < 0.0 {
        (small, large)
    } else {
        (large, small)
    }
}

/// `(ln I_x(a, b), ln(1 - I_x(a, b)))` for `a <= 1`, by DLMF 8.17.7's hypergeometric series
/// `I_x(a, b) = e^E (1 + a S)`, `S = sum_{j >= 1} (1 - b)_j x^j / (j! (a + j))`, `E = a ln x - ln(a B(a, b))`.
/// The complement is `-expm1(E) - e^E a S`, both terms `O(a)` as `a -> 0`, so it keeps its relative precision
/// where `1 - I` would round it away. On its side `b x < a + 1 <= 2`, so the terms grow at most `e^2` before they
/// fall.
fn power_series(a: f64, b: f64, x: f64, exponent: f64) -> (f64, f64) {
    let mut coefficient = 1.0;
    let mut sum = 0.0;
    for j in 1..MAX_TERMS {
        let j = f64::from(j);
        coefficient *= (j - b) * x / j;
        let term = coefficient / (a + j);
        sum += term;
        if term.abs() <= CONVERGENCE_EPS * sum.abs() {
            let lower = exponent + (a * sum).ln_1p();
            let upper = -expm1(exponent) - exponent.exp() * a * sum;
            return (lower, upper.ln());
        }
    }
    (f64::NAN, f64::NAN)
}

/// The continued fraction `r` with `I_x(a, b) = x^a y^b r / B(a, b)`, `y = 1 - x`, below the mean, where
/// `lambda = a - (a + b) x >= 0`: DiDonato and Morris' `bfrac` (TOMS 708), a three-term recurrence rescaled every
/// step. It reads `lambda` and `y`, never `1 - x`: the textbook Lentz fraction (DLMF 8.17.22) forms `1 - x` in every
/// odd partial denominator, which at `x = 1 - 1e-8` from a rounded complement is `1e-8` relative off.
fn continued_fraction(a: f64, b: f64, x: f64, y: f64, lambda: f64) -> f64 {
    let c = lambda + 1.0;
    let c0 = b / a;
    let c1 = a.recip() + 1.0;
    let y_plus_one = y + 1.0;
    let mut growth = 1.0;
    let mut s = a + 1.0;
    let mut ratio = c1 / c;
    // Normalised by the first denominator `c / c1`, as every later step is: unnormalised, its product with `beta`
    // overflows at `lambda ~ 1e200`.
    let (mut numerator_previous, mut denominator_previous, mut numerator, mut denominator) =
        (0.0, ratio, ratio, 1.0);
    for m in 1..MAX_TERMS {
        let n = f64::from(m);
        let t = n / a;
        // Both reorderings differ from the direct form only in their last bit, so they wait for an overflow.
        let shape_factor = n * (b - n);
        let w = if shape_factor.is_finite() {
            shape_factor * x
        } else {
            n * ((b - n) * x)
        };
        let e = a / s;
        let growth_factor = growth * (growth + c0);
        let alpha = if growth_factor.is_finite() {
            growth_factor * e * e * (w * x)
        } else {
            growth * ((growth + c0) * x) * e * e * w
        };
        let e = (t + 1.0) / (c1 + t + t);
        let beta = n + w / s + e * (c + n * y_plus_one);
        growth = t + 1.0;
        s += 2.0;
        let numerator_next = alpha * numerator_previous + beta * numerator;
        let denominator_next = alpha * denominator_previous + beta * denominator;
        let previous_ratio = ratio;
        ratio = numerator_next / denominator_next;
        if (ratio - previous_ratio).abs() <= CONVERGENCE_EPS * ratio {
            return ratio;
        }
        numerator_previous = numerator / denominator_next;
        denominator_previous = denominator / denominator_next;
        numerator = ratio;
        denominator = 1.0;
    }
    f64::NAN
}

#[polars_expr(output_type=Float64)]
fn beta_params(inputs: &[Series]) -> PolarsResult<Series> {
    validated_pair(inputs, coerce_f64, check_params)
}

#[inline]
fn draw(dist: &Beta, rng: &mut impl rand::Rng) -> f64 {
    RandDistribution::sample(dist, rng)
}

#[polars_expr(output_type=Float64)]
fn beta_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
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
fn beta_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<BetaParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn beta_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<BetaParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build(build_dist)?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_f64_output)]
fn beta_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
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
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, pdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_pdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, ln_pdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, cdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, ln_cdf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, sf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, ln_sf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, ppf_value)
}

#[polars_expr(output_type=Float64)]
fn beta_isf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed_derived_ternary(inputs, check_params, IncompleteBeta::new, isf_value)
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

/// Differential entropy (nats), `ln B(a, b) - (a - 1) psi(a) - (b - 1) psi(b) + (a + b - 2) psi(a + b)`:
/// log-Beta and digamma have no Polars expression to move to.
#[polars_expr(output_type=Float64)]
fn beta_entropy(inputs: &[Series]) -> PolarsResult<Series> {
    param_keyed(inputs, coerce_f64, coerce_f64, check_params, |a, b| {
        Ok(build_dist(a, b)?
            .entropy()
            .expect("Beta::entropy is Some for every valid (a, b)"))
    })
}
