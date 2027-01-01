//! The likelihood equations of the gamma and beta families, solved for their shapes from a sample's statistics.
//!
//! Each solve is `NaN` only where its iteration does not settle; the caller passes statistics that have a solution.

use std::f64::consts::EULER_GAMMA;

use crate::maths::elementary::{
    bracketed_newton, bracketed_secant, ln_quotient, polynomial, Evaluated,
};
use crate::maths::stirling::{ln_minus_digamma, ln_minus_digamma_past_half, STIRLING_FROM};

/// `B_2k` for `k = 1..=7`: the asymptotic series of `z psi'(z) - 1`.
const TRIGAMMA_SERIES: [f64; 7] = [
    0.16666666666666666,
    -0.03333333333333333,
    0.023809523809523808,
    -0.03333333333333333,
    0.07575757575757576,
    -0.2531135531135531,
    1.1666666666666667,
];

/// `ln z - psi(z)`, which falls from `inf` to `0` between `1 / z` and `1 / (2z)`, and `z psi'(z) - 1`, how fast it falls
/// in `ln z`. The second is only Newton's slope: an error in it costs steps, not digits. For `z > 0`.
fn digamma_gap(z: f64) -> (f64, f64) {
    let mut shifted = z;
    let (mut reciprocals, mut squared_reciprocals) = (0.0, 0.0);
    while shifted < STIRLING_FROM {
        let reciprocal = shifted.recip();
        reciprocals += reciprocal;
        squared_reciprocals += reciprocal * reciprocal;
        shifted += 1.0;
    }
    let inverse_square = (shifted * shifted).recip();
    let gap = ln_minus_digamma(shifted);
    let fall = 0.5 / shifted + inverse_square * polynomial(&TRIGAMMA_SERIES, inverse_square);
    if shifted == z {
        return (gap, fall);
    }
    (
        (z / shifted).ln() + reciprocals + gap,
        z * (squared_reciprocals + (1.0 + fall) / shifted) - 1.0,
    )
}

/// The gamma shape `a` with `ln a - psi(a) = log_gap`, for a finite `log_gap > 0`: the log of a sample's mean less the
/// mean of its logs.
pub(crate) fn gamma_shape(log_gap: f64) -> f64 {
    let distance = log_gap - 3.0;
    let seed = (-distance + (distance * distance + 24.0 * log_gap).sqrt()) / (12.0 * log_gap);
    let ln_shape = bracketed_newton(
        seed.ln(),
        -(2.0 * log_gap).ln(),
        -log_gap.ln(),
        |ln_shape| {
            let (gap, fall) = digamma_gap(ln_shape.exp());
            ((log_gap / gap).ln(), fall / gap)
        },
    );
    ln_shape.exp()
}

/// The `a` with `psi(a) = target`, for a finite `target`. `inf` where `a` exceeds `f64`.
pub(crate) fn inverse_digamma(target: f64) -> f64 {
    // `ln(a - 1/2) < psi(a) < ln a`, where `target` itself stands in for an `e^target` past `f64`.
    let exp = target.exp();
    let upper = if exp.is_finite() {
        (exp + 0.5).ln()
    } else {
        target
    };
    // `psi(a)` is close to `ln(a - 1/2)` above, and to `-1 / a - euler` near `0`.
    let seed = if target < -2.22 {
        -(-(target + EULER_GAMMA)).ln()
    } else {
        upper
    };
    let ln_root = bracketed_newton(seed, target, upper, |ln_root| {
        let (gap, fall) = digamma_gap(ln_root.exp());
        (ln_root - gap - target, 1.0 + fall)
    });
    ln_root.exp()
}

/// `psi(z + step) - psi(z)` for `z > 0` and `step >= 0`, which keeps its digits where the two are close. Below a `step` of
/// about `1e-6` the last term cancels.
pub(crate) fn digamma_rise(z: f64, step: f64) -> f64 {
    let mut shifted = z;
    let mut terms = 0.0;
    while shifted < STIRLING_FROM {
        // Two divisions, because the product of the divisors can underflow.
        terms += step / (shifted + step) / shifted;
        shifted += 1.0;
    }
    let end = shifted + step;
    terms
        + (step / shifted).ln_1p()
        + 0.5 * (step / end) / shifted
        + (ln_minus_digamma_past_half(shifted) - ln_minus_digamma_past_half(end))
}

/// The logarithm past which a solution is `inf`.
const LN_MAX: f64 = 709.78;

/// Added to both ends of the bracket of [`inverse_rise`]. A bound can equal the root to rounding, and both residuals
/// would then have one sign.
const BRACKET_MARGIN: f64 = 1e-6;

/// The `z` with `rise(z) = target`, for a `rise` like [`digamma_rise`] that falls in `z` and stays between `least / z` and
/// `most / z`, and a positive `target`. `inf` where `z` exceeds `f64`.
pub(crate) fn inverse_rise(target: f64, least: f64, most: f64, rise: impl Fn(f64) -> f64) -> f64 {
    // Close to a straight line: `rise` is about a multiple of `1 / z` at both ends.
    let evaluate = |ln_z: f64| Evaluated {
        at: ln_z,
        residual: ln_quotient(target, rise(ln_z.exp())),
    };
    let lowest = least.ln() - target.ln() - BRACKET_MARGIN;
    let highest = most.ln() - target.ln() + BRACKET_MARGIN;
    let end = evaluate(highest.min(LN_MAX));
    if highest > LN_MAX && end.residual < 0.0 {
        return f64::INFINITY;
    }
    bracketed_secant(evaluate(lowest), end, |ln_z| evaluate(ln_z).residual).exp()
}

/// The beta shape `a` with `psi(a + b) - psi(a) = -mean(ln x)`, from that positive mean and the other shape `b`.
pub(crate) fn beta_shape(negated_mean_ln: f64, other_shape: f64) -> f64 {
    inverse_rise(
        negated_mean_ln,
        other_shape.min(1.0),
        other_shape.max(1.0),
        |shape| digamma_rise(shape, other_shape),
    )
}

/// The statistics of a sample in `(0, 1)` that determine its beta shapes. The complements are the sample's own, not
/// `1 - mean`, which loses its digits next to `1`.
pub(crate) struct BetaStatistics {
    pub(crate) mean: f64,
    pub(crate) complement_mean: f64,
    /// `ln(mean(x)) - mean(ln x)`.
    pub(crate) log_gap: f64,
    /// The same of `1 - x`.
    pub(crate) complement_log_gap: f64,
}

const MAX_BETA_STEPS: usize = 50;

/// The step in either unknown past which Newton is shortened. Samples converge without it. Statistics that belong to no
/// sample would run off to `inf`, which reads as a group with no estimate.
const LONGEST_BETA_STEP: f64 = 2.0;

/// Newton leaves about the square of its last step.
const SETTLED_BETA_STEP: f64 = 1e-9;

impl BetaStatistics {
    /// The weighted mean of the log gaps: positive exactly where the sample varies.
    pub(crate) fn spread(&self) -> f64 {
        self.mean * self.log_gap + self.complement_mean * self.complement_log_gap
    }

    /// The statistics of `1 - x`, whose shapes are `b` and `a`.
    fn mirrored(&self) -> Self {
        Self {
            mean: self.complement_mean,
            complement_mean: self.mean,
            log_gap: self.complement_log_gap,
            complement_log_gap: self.log_gap,
        }
    }

    /// `a / (a + b)`, `b / (a + b)` and `ln(b / (a + b) / complement_mean)` at a shift. For a `mean` up to `1/2`, past
    /// which the logarithm cancels against the shift.
    fn shares(&self, shift: f64) -> (f64, f64, f64) {
        let ln_ratio_b = -(self.mean * shift.exp_m1()).ln_1p();
        (
            self.mean * (shift + ln_ratio_b).exp(),
            self.complement_mean * ln_ratio_b.exp(),
            ln_ratio_b,
        )
    }

    /// The shapes `[a, b]` that maximise the likelihood, for finite statistics with a positive [`Self::spread`].
    /// `[inf, inf]` where their sum exceeds `f64`, `[NaN, NaN]` where Newton does not settle.
    ///
    /// The equations are `psi(a) - psi(a + b) = mean(ln x)` and its mirror image in `b`. For large shapes they nearly
    /// coincide, so Newton runs on their difference and on their average weighted by the shares of `a` and `b`. Its
    /// unknowns are `ln(a + b)` and `shift = logit(a / (a + b)) - logit(mean)`, whose digits tell the equations apart.
    pub(crate) fn shapes(&self) -> [f64; 2] {
        if self.mean > self.complement_mean {
            let [b, a] = self.mirrored().shapes();
            return [a, b];
        }
        let mut shift = 0.0;
        let mut ln_size = -(2.0 * self.spread()).ln();
        for _ in 0..MAX_BETA_STEPS {
            let (share_a, share_b, ln_ratio_b) = self.shares(shift);
            let size = ln_size.exp();
            if size.is_infinite() {
                return [f64::INFINITY; 2];
            }
            let (a, b) = (size * share_a, size * share_b);
            let (gap_a, fall_a) = digamma_gap(a);
            let (gap_b, fall_b) = digamma_gap(b);
            let (gap_size, fall_size) = digamma_gap(size);

            let difference = shift + (self.log_gap - self.complement_log_gap) - (gap_a - gap_b);
            let average = share_a * shift
                + ln_ratio_b
                + share_a * self.log_gap
                + share_b * self.complement_log_gap
                - (share_a * gap_a + share_b * gap_b - gap_size);

            let difference_by_shift = 1.0 + share_b * fall_a + share_a * fall_b;
            let difference_by_size = fall_a - fall_b;
            let average_by_shift = share_a * share_b * (difference + difference_by_size);
            let average_by_size = share_a * fall_a + share_b * fall_b - fall_size;
            let determinant =
                difference_by_shift * average_by_size - average_by_shift * difference_by_size;
            let shift_step =
                (average * difference_by_size - difference * average_by_size) / determinant;
            let size_step =
                (difference * average_by_shift - average * difference_by_shift) / determinant;

            let longest = shift_step.abs().max(size_step.abs());
            let fraction = (LONGEST_BETA_STEP / longest).min(1.0);
            shift += fraction * shift_step;
            ln_size += fraction * size_step;
            if longest < SETTLED_BETA_STEP {
                let (share_a, share_b, _) = self.shares(shift);
                let size = ln_size.exp();
                return [size * share_a, size * share_b];
            }
        }
        [f64::NAN; 2]
    }
}
