//! Elementary functions and location-scale steps in the forms that keep their digits and their range, and the
//! guarded Newton solve.

use std::f64::consts::LN_2;

/// `2^-53`, below which `exp(t) - 1` rounds to `t`. [`expm1`] returns `t` outright there: its identity halves `t`,
/// which costs a subnormal its last bit.
const EXPM1_IS_IDENTITY_BELOW: f64 = 1.1102230246251565e-16;

/// `exp(t) - 1` as `2 exp(t / 2) sinh(t / 2)`, which has no subtraction to cancel. Not
/// `f64::exp_m1`, which differs by one ulp on roughly a fifth of the left tail. `sinh(t / 2)` overflows
/// above `|t| ~ 1420`; every caller crosses to a direct form long before that.
#[inline]
pub(crate) fn expm1(t: f64) -> f64 {
    if t.abs() < EXPM1_IS_IDENTITY_BELOW {
        return t;
    }
    let half = t / 2.0;
    2.0 * half.exp() * half.sinh()
}

/// `ln|exp(t) - 1|` as `ln(2) + t / 2 + ln|sinh(t / 2)|`, which stays relative where `expm1(t).ln()` would round the
/// answer away. For `t < 0` it is the log of `1 - exp(t)`.
#[inline]
pub(crate) fn ln_abs_expm1(t: f64) -> f64 {
    let half = t / 2.0;
    LN_2 + half + half.sinh().abs().ln()
}

/// `ln(a / b)` for positive `a` and `b`: from the quotient where it is normal, and from `ln a - ln b` only where it is
/// not, since that difference is `|ln a| eps` off where the two cancel, `6e-14` relative at `a = 1e-300`.
#[inline]
pub(crate) fn ln_quotient(a: f64, b: f64) -> f64 {
    let quotient = a / b;
    if quotient.is_normal() {
        quotient.ln()
    } else {
        a.ln() - b.ln()
    }
}

/// `c_0 + c_1 x + c_2 x^2 + ...` by Horner's rule.
pub(crate) fn polynomial(coefficients: &[f64], x: f64) -> f64 {
    let Some((&leading, rest)) = coefficients.split_last() else {
        return 0.0;
    };
    rest.iter()
        .rev()
        .fold(leading, |acc, coefficient| acc * x + coefficient)
}

/// `scale * exp(t)` within 1.5 ulp of the exact value wherever it is a finite `f64`, a subnormal `scale`
/// included: [`ldexp_exp`] on `scale`'s exact split `m 2^e`. For a zero or non-finite `scale` it is the
/// IEEE product.
pub(crate) fn scale_exp(scale: f64, t: f64) -> f64 {
    if !(scale.is_finite() && scale != 0.0) {
        return scale * t.exp();
    }
    let (mantissa, exponent) = frexp(scale);
    ldexp_exp(mantissa, exponent, t)
}

/// `mantissa 2^exponent exp(t)` for `|mantissa|` in `[0.5, 4)` and `|exponent| <= 2200`, within 1.5 ulp of
/// the exact value wherever it is a finite `f64`, though `2^exponent` and `exp(t)` may each leave `f64`.
/// `t = n ln 2 + r` is split exactly, so only `mantissa exp(r)` rounds, and `2^(exponent + n)` rounds again
/// only where the result is subnormal. Past `|t| = 3000` the result is `0` or infinite, and there it is
/// `mantissa exp(t)`. `n` is floored, not rounded, so `r` keeps one sign: the macOS `exp` costs three times
/// as much on arguments of mixed sign.
pub(crate) fn ldexp_exp(mantissa: f64, exponent: i32, t: f64) -> f64 {
    if t.abs() > 3000.0 {
        return mantissa * t.exp();
    }
    let n = (t * std::f64::consts::LOG2_E).floor();
    let r = (t - n * LN2_HI) - n * LN2_LO;
    let power = (exponent + n as i32).clamp(-1080, 1030);
    let half_power = power / 2;
    mantissa * r.exp() * power_of_two(half_power) * power_of_two(power - half_power)
}

/// fdlibm's split of `ln 2`: `LN2_HI` has 32 significant bits, so `n * LN2_HI` is exact for `|n| < 2^21`.
const LN2_HI: f64 = 6.931_471_803_691_238e-1;
const LN2_LO: f64 = 1.908_214_929_270_587_7e-10;

/// `x = m 2^e` with `|m|` in `[0.5, 1)`, exactly, for a finite nonzero `x`.
pub(crate) fn frexp(x: f64) -> (f64, i32) {
    let (x, lift) = if x.abs() < f64::MIN_POSITIVE {
        (x * power_of_two(64), 64)
    } else {
        (x, 0)
    };
    let bits = x.to_bits();
    let biased_exponent = ((bits >> 52) & 0x7ff) as i32;
    let mantissa = f64::from_bits(bits & !(0x7ff << 52) | (1022 << 52));
    (mantissa, biased_exponent - 1022 - lift)
}

/// `2^k` for `k` in `[-1022, 1023]`.
fn power_of_two(k: i32) -> f64 {
    f64::from_bits(((k + 1023) as u64) << 52)
}

/// `(value - loc) / scale`, or `value / scale - loc / scale` where the distance overflows (`value` and `loc` of
/// opposite signs near `f64::MAX`). An infinite `value` is its own answer: the split form reads `inf - inf` once
/// `loc / scale` overflows.
#[inline]
pub(crate) fn standardise(loc: f64, scale: f64, value: f64) -> f64 {
    let distance = value - loc;
    if distance.is_finite() {
        distance / scale
    } else {
        standardise_overflowed(loc, scale, value)
    }
}

#[cold]
#[inline(never)]
fn standardise_overflowed(loc: f64, scale: f64, value: f64) -> f64 {
    if value.is_infinite() {
        value
    } else {
        value / scale - loc / scale
    }
}

/// `z = distance / scale` kept as the pair, for a form that outlives the quotient. Both are in units of `e^ln_unit`:
/// `1`, or `2` where `value - loc` overflows. Halving always would drop the last bit of a subnormal `scale`.
#[derive(Clone, Copy)]
pub(crate) struct UndividedZ {
    pub(crate) distance: f64,
    pub(crate) scale: f64,
    pub(crate) ln_unit: f64,
}

impl UndividedZ {
    #[inline]
    pub(crate) fn new(loc: f64, scale: f64, value: f64) -> Self {
        let distance = value - loc;
        if distance.is_finite() {
            Self {
                distance,
                scale,
                ln_unit: 0.0,
            }
        } else {
            Self::overflowed(loc, scale, value)
        }
    }

    #[cold]
    #[inline(never)]
    fn overflowed(loc: f64, scale: f64, value: f64) -> Self {
        Self {
            distance: 0.5 * value - 0.5 * loc,
            scale: 0.5 * scale,
            ln_unit: LN_2,
        }
    }

    /// The pair at `2 loc - value`, whose cdf is the sf at `value` for a symmetric distribution.
    #[inline]
    pub(crate) fn mirrored(self) -> Self {
        Self {
            distance: -self.distance,
            ..self
        }
    }

    /// `ln|value - loc|`, finite where the difference is not.
    #[inline]
    pub(crate) fn ln_distance(self) -> f64 {
        self.distance.abs().ln() + self.ln_unit
    }
}

/// `loc + scale z`, the inverse of [`standardise`], split the same way where `scale z` overflows; an infinite `z`
/// keeps the direct form.
#[inline]
pub(crate) fn unstandardise(loc: f64, scale: f64, z: f64) -> f64 {
    let offset = scale * z;
    if offset.is_finite() || z.is_infinite() {
        loc + offset
    } else {
        scale * (loc / scale + z)
    }
}

/// Only a pathological seed, which falls back to bisection, spends this budget.
const MAX_NEWTON_STEPS: usize = 200;

/// Two Newton steps in a row, `p` then `s`, put the next one at about `s^3 / p^2`. Once that is below
/// this fraction of the tolerance the iterate is returned without the evaluation that would only
/// confirm it; after a bisection there is no `p` and the iteration runs on.
const SETTLED_STEP_FRACTION: f64 = 1.0 / 1024.0;

/// The root of an increasing `residual(u)` in `[lo, hi]`, by Newton with every proposal that leaves the bracket
/// (or is `NaN`) replaced by bisection. `residual_and_slope(u)` returns the residual and its derivative. `NaN` on a
/// `NaN` residual or past [`MAX_NEWTON_STEPS`]; never an unconverged iterate.
pub(crate) fn bracketed_newton(
    seed: f64,
    lo: f64,
    hi: f64,
    residual_and_slope: impl Fn(f64) -> (f64, f64),
) -> f64 {
    bracketed_newton_within(f64::EPSILON, seed, lo, hi, residual_and_slope)
}

/// [`bracketed_newton`] to `precision`, absolute for a root below `1` and relative above.
pub(crate) fn bracketed_newton_within(
    precision: f64,
    seed: f64,
    mut lo: f64,
    mut hi: f64,
    residual_and_slope: impl Fn(f64) -> (f64, f64),
) -> f64 {
    let mut u = seed.max(lo).min(hi);
    let mut previous_step: f64 = 0.0;
    for _ in 0..MAX_NEWTON_STEPS {
        let (residual, slope) = residual_and_slope(u);
        if residual.is_nan() {
            return f64::NAN;
        }
        if residual == 0.0 {
            return u;
        }
        if residual < 0.0 {
            lo = u;
        } else {
            hi = u;
        }
        let newton = u - residual / slope;
        let step = (newton - u).abs();
        let tolerance = precision * u.abs().max(1.0);
        if step <= tolerance {
            return newton;
        }
        if hi - lo <= 4.0 * tolerance {
            return u;
        }
        if newton.is_nan() || newton <= lo || newton >= hi {
            u = 0.5 * (lo + hi);
            previous_step = 0.0;
            continue;
        }
        if step.powi(3) <= SETTLED_STEP_FRACTION * tolerance * previous_step.powi(2) {
            return newton;
        }
        u = newton;
        previous_step = step;
    }
    f64::NAN
}

const MAX_SECANT_STEPS: usize = 200;

/// A point of a root search and the residual there.
#[derive(Clone, Copy)]
pub(crate) struct Evaluated {
    pub(crate) at: f64,
    pub(crate) residual: f64,
}

/// A sign change of `residual` between `lo` and `hi`, by the secant that halves the residual of an end it keeps twice
/// (the Illinois rule). The last point evaluated is the one returned. `NaN` past [`MAX_SECANT_STEPS`] or on a `NaN`
/// residual.
pub(crate) fn bracketed_secant(
    mut lo: Evaluated,
    mut hi: Evaluated,
    mut residual: impl FnMut(f64) -> f64,
) -> f64 {
    if let Some(root) = [lo, hi].into_iter().find(|end| end.residual == 0.0) {
        return root.at;
    }
    let mut kept_lo = None;
    for _ in 0..MAX_SECANT_STEPS {
        let tolerance = f64::EPSILON * lo.at.abs().max(hi.at.abs()).max(1.0);
        let secant = hi.at - hi.residual * (hi.at - lo.at) / (hi.residual - lo.residual);
        let at = if secant > lo.at && secant < hi.at {
            secant
        } else {
            0.5 * (lo.at + hi.at)
        };
        let next = Evaluated {
            at,
            residual: residual(at),
        };
        if next.residual.is_nan() {
            return f64::NAN;
        }
        if next.residual == 0.0 || hi.at - lo.at <= 4.0 * tolerance {
            return at;
        }
        let keeps_lo = (next.residual > 0.0) == (hi.residual > 0.0);
        let (replaced, kept) = if keeps_lo {
            (&mut hi, &mut lo)
        } else {
            (&mut lo, &mut hi)
        };
        let moved = (at - replaced.at).abs();
        *replaced = next;
        if kept_lo == Some(keeps_lo) {
            kept.residual *= 0.5;
        }
        kept_lo = Some(keeps_lo);
        if moved <= tolerance {
            return at;
        }
    }
    f64::NAN
}
