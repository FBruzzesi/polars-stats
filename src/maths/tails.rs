//! The two tails of a regularized incomplete function at a point, and the discrete inverses' search over them.

use std::cell::Cell;
use std::f64::consts::SQRT_2;

use statrs::function::erf::erfc_inv;

use crate::maths::elementary::expm1;

/// Which tail of a regularized incomplete gamma or beta: `Lower` is `P(a, t)` or `I_x(a, b)`, `Upper` its
/// complement.
#[derive(Clone, Copy, PartialEq)]
pub(crate) enum Tail {
    Lower,
    Upper,
}

impl Tail {
    pub(crate) const fn complement(self) -> Self {
        match self {
            Self::Lower => Self::Upper,
            Self::Upper => Self::Lower,
        }
    }

    /// `(P, ln P)` for this tail once its point has overflowed: all of the mass for the lower tail, none for the upper.
    pub(crate) const fn past_overflow(self) -> (f64, f64) {
        match self {
            Self::Lower => (1.0, 0.0),
            Self::Upper => (0.0, f64::NEG_INFINITY),
        }
    }
}

/// Both tails at a point, from the one that was computed directly; the other is its complement. The direct one is at or
/// near the smaller, so the complement keeps its digits.
pub(crate) struct Tails {
    /// The log of the prefactor the tails' series share: `ln(t^a e^-t / Gamma(a + 1))` for the incomplete
    /// gamma, `ln(x^a y^b / B(a, b))` for the incomplete beta.
    pub(crate) ln_prefactor: f64,
    pub(crate) direct: Tail,
    pub(crate) ln_direct: f64,
}

impl Tails {
    pub(crate) fn ln_probability(&self, tail: Tail) -> f64 {
        if self.direct == tail {
            self.ln_direct
        } else {
            (-self.ln_direct.exp()).ln_1p()
        }
    }

    /// The complement is `-expm1` of the direct tail's log only while that tail is not small: the
    /// `sinh` identity behind [`expm1`] overflows past `|ln| ~ 1420`, and below `e^-1` the plain
    /// `1 - exp` has nothing to cancel.
    pub(crate) fn probability(&self, tail: Tail) -> f64 {
        if self.direct == tail {
            self.ln_direct.exp()
        } else if self.ln_direct > -1.0 {
            -expm1(self.ln_direct)
        } else {
            1.0 - self.ln_direct.exp()
        }
    }
}

/// Relative slack on the discrete inverses' step comparison. The tails are compared as logs, where it is an absolute
/// slack, so `cdf(k)` or `sf(k)` itself inverts to `k` whichever way its last ulp rounded. Once the tail compared is
/// `1 - q` below about `5e-5`, the rounding of `q` exceeds the slack and the answer can be `k + 1`.
const STEP_TOLERANCE: f64 = 1e-12;

/// The smallest support point `k` with `P(X <= k) >= level` when `tail` is `cdf`, or with `P(X > k) <= level`
/// otherwise, for `level` in `[0, 1]` and `tails_at(k)` the two tails at `k` (`None` where the whole mass is at or
/// below `k`, `+inf` included). Past `level = 1/2` it compares the other tail at `ln(1 - level)`, exact by Sterbenz,
/// so the comparison is always on the smaller tail. A target of `ln 0` is the support edge: `ppf(0)` and `isf(1)` are
/// `0`, `ppf(1)` and `isf(0)` are `+inf`. `seed_at(z)`, `z` the normal quantile of the cdf level, starts the search; a
/// `NaN` seed starts it at `0`. A tail that evaluates to `NaN` makes the answer `NaN`.
pub(crate) fn discrete_quantile(
    tails_at: impl Fn(f64) -> Option<Tails>,
    cdf: Tail,
    tail: Tail,
    level: f64,
    seed_at: impl Fn(f64) -> f64,
) -> f64 {
    let (smaller, ln_target) = if level <= 0.5 {
        (tail, level.ln())
    } else {
        (tail.complement(), (-level).ln_1p())
    };
    if ln_target == f64::NEG_INFINITY {
        return if smaller == cdf { 0.0 } else { f64::INFINITY };
    }
    let z = SQRT_2 * erfc_inv(2.0 * level);
    let seed = seed_at(if tail == cdf { -z } else { z });
    let seed = if seed.is_nan() {
        0.0
    } else {
        seed.ceil().clamp(0.0, f64::MAX)
    };
    let unresolved = Cell::new(false);
    let reached = |k: f64| {
        unresolved.get()
            || tails_at(k).is_none_or(|tails| {
                let ln_probability = tails.ln_probability(smaller);
                if ln_probability.is_nan() {
                    unresolved.set(true);
                    true
                } else if smaller == cdf {
                    ln_probability >= ln_target - STEP_TOLERANCE
                } else {
                    ln_probability <= ln_target + STEP_TOLERANCE
                }
            })
    };
    let k = smallest_support_point(reached, seed);
    if unresolved.get() {
        f64::NAN
    } else {
        k
    }
}

/// The smallest support point `k >= 0` with `reached(k)`, for a `reached` that is monotone in `k` and holds at
/// `+inf`: the discrete inverses' search, seeded near the answer.
///
/// The gallop out from `seed` starts at one float spacing, so no step vanishes above `2^53`. Down, it stops at
/// `0`; up, it ends because `reached(+inf)`, and the doubling step gets there within about 1100 evaluations. The
/// bisection ends once no float lies strictly inside the bracket, within about 2100 more.
fn smallest_support_point(reached: impl Fn(f64) -> bool, seed: f64) -> f64 {
    let mut step = (seed * f64::EPSILON).max(1.0);
    let (mut lo, mut hi) = if reached(seed) {
        let mut hi = seed;
        loop {
            if hi == 0.0 {
                return 0.0;
            }
            let below = (hi - step).max(0.0);
            if !reached(below) {
                break (below, hi);
            }
            hi = below;
            step *= 2.0;
        }
    } else {
        let mut lo = seed;
        loop {
            let above = lo + step;
            if reached(above) {
                break (lo, above);
            }
            lo = above;
            step *= 2.0;
        }
    };
    loop {
        let mid = (lo + (hi - lo) / 2.0).floor();
        if mid <= lo || mid >= hi {
            return hi;
        }
        if reached(mid) {
            hi = mid;
        } else {
            lo = mid;
        }
    }
}
