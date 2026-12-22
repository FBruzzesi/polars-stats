//! What a distribution answers from its two tails: the value-keyed bodies shared by the count distributions
//! ([`DiscreteTails`]) and the positive continuous ones ([`PositiveTails`]), and the entropy as a support sum.

use crate::distributions::on_unit_interval;
use crate::maths::tails::{Tail, Tails};

/// A support-sum term below this fraction of the sum so far ends that direction of the sum.
const ENTROPY_TERM_FRACTION: f64 = f64::EPSILON / 2.0;

/// Shannon entropy (nats), `-sum p ln p` over the support `0..=support_max`, from `mode` outward, each mass from
/// `ln_mass`. The terms fall with the masses away from the mode, except where a mass exceeds `1 / e`; each term is
/// added before the stopping test, which steps over that one rise.
pub(super) fn entropy_from_the_mode(
    ln_mass: impl Fn(f64) -> f64,
    mode: f64,
    support_max: f64,
) -> f64 {
    let entropy_term = |k: f64| {
        let ln_p = ln_mass(k);
        -ln_p.exp() * ln_p
    };
    let mut sum = entropy_term(mode);
    for direction in [-1.0, 1.0] {
        let mut k = mode + direction;
        while (0.0..=support_max).contains(&k) {
            let term = entropy_term(k);
            sum += term;
            if term <= ENTROPY_TERM_FRACTION * sum {
                break;
            }
            k += direction;
        }
    }
    sum
}

/// A count distribution whose `P(X <= k)` is one tail of a regularized incomplete gamma or beta.
pub(super) trait DiscreteTails {
    /// The tail that is `P(X <= k)`; its complement is `P(X > k)`.
    const CDF: Tail;

    /// Both tails at a point `k >= 0`, or `None` where the whole mass is at or below `k`, `+inf` included.
    fn tails_at(&self, k: f64) -> Option<Tails>;

    /// `ln P(X = k)` at a support point.
    fn ln_mass(&self, k: f64) -> f64;

    /// The smallest `k` with `P(X <= k) >= level` for [`Self::CDF`], or with `P(X > k) <= level` otherwise.
    fn quantile(&self, tail: Tail, level: f64) -> f64;
}

/// `-inf` off the support: below `0`, a non-integral point, and `+inf`, which `floor` keeps integral.
pub(super) fn discrete_ln_pmf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    Some(if k >= 0.0 && k.floor() == k && k.is_finite() {
        dist.ln_mass(k)
    } else {
        f64::NEG_INFINITY
    })
}

pub(super) fn discrete_pmf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    discrete_ln_pmf(dist, k).map(f64::exp)
}

pub(super) fn discrete_cdf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    Some(if k < 0.0 {
        0.0
    } else {
        dist.tails_at(k)
            .map_or(1.0, |tails| tails.probability(D::CDF))
    })
}

pub(super) fn discrete_ln_cdf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    Some(if k < 0.0 {
        f64::NEG_INFINITY
    } else {
        dist.tails_at(k)
            .map_or(0.0, |tails| tails.ln_probability(D::CDF))
    })
}

pub(super) fn discrete_sf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    Some(if k < 0.0 {
        1.0
    } else {
        dist.tails_at(k)
            .map_or(0.0, |tails| tails.probability(D::CDF.complement()))
    })
}

pub(super) fn discrete_ln_sf<D: DiscreteTails>(dist: &D, k: f64) -> Option<f64> {
    Some(if k < 0.0 {
        0.0
    } else {
        dist.tails_at(k).map_or(f64::NEG_INFINITY, |tails| {
            tails.ln_probability(D::CDF.complement())
        })
    })
}

pub(super) fn discrete_ppf<D: DiscreteTails>(dist: &D, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(D::CDF, q), q)
}

pub(super) fn discrete_isf<D: DiscreteTails>(dist: &D, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(D::CDF.complement(), q), q)
}

/// A continuous distribution on `x > 0` whose `P(X <= x)` is one tail of a regularized incomplete function read at a
/// transformed point `t`.
pub(super) trait PositiveTails {
    /// The tail that is `P(X <= x)`; its complement is `P(X > x)`.
    const CDF: Tail;

    /// Both tails at `x > 0`, or `None` where `t` overflows, which leaves the lower tail `1` and the upper `0`.
    fn tails_at(&self, x: f64) -> Option<Tails>;

    /// The `x` where `tail` is `q`, for `q` in `[0, 1]`.
    fn quantile(&self, tail: Tail, q: f64) -> f64;
}

pub(super) fn positive_cdf<D: PositiveTails>(dist: &D, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        0.0
    } else {
        dist.tails_at(x)
            .map_or(D::CDF.past_overflow().0, |tails| tails.probability(D::CDF))
    })
}

pub(super) fn positive_ln_cdf<D: PositiveTails>(dist: &D, x: f64) -> Option<f64> {
    Some(if x <= 0.0 {
        f64::NEG_INFINITY
    } else {
        dist.tails_at(x).map_or(D::CDF.past_overflow().1, |tails| {
            tails.ln_probability(D::CDF)
        })
    })
}

pub(super) fn positive_sf<D: PositiveTails>(dist: &D, x: f64) -> Option<f64> {
    let tail = D::CDF.complement();
    Some(if x <= 0.0 {
        1.0
    } else {
        dist.tails_at(x)
            .map_or(tail.past_overflow().0, |tails| tails.probability(tail))
    })
}

pub(super) fn positive_ln_sf<D: PositiveTails>(dist: &D, x: f64) -> Option<f64> {
    let tail = D::CDF.complement();
    Some(if x <= 0.0 {
        0.0
    } else {
        dist.tails_at(x)
            .map_or(tail.past_overflow().1, |tails| tails.ln_probability(tail))
    })
}

pub(super) fn positive_ppf<D: PositiveTails>(dist: &D, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(D::CDF, q), q)
}

pub(super) fn positive_isf<D: PositiveTails>(dist: &D, q: f64) -> Option<f64> {
    on_unit_interval(&|q| dist.quantile(D::CDF.complement(), q), q)
}
