use super::{ln_product, mean, means, settled, sums, Estimate, Unsettled};
use crate::maths::elementary::{
    bracketed_newton, bracketed_secant, ln_quotient, polynomial, standardise, unstandardise,
    Evaluated,
};
use crate::maths::stirling::{
    ln_1p_mx_series, stirling_remainder, LN_2PI, LN_2PI_E, STIRLING_FROM,
};

/// A sample on the scale of its median and median absolute deviation, sorted. Where one value makes up more than half of
/// the sample, the deviation is the median of the others.
struct Standardised {
    median: f64,
    deviation: f64,
    values: Vec<f64>,
    /// How often the most common value of the sample occurs.
    most_common: usize,
}

/// Past this, the square of a standardised value overflows where the scale is small as well.
const LARGEST_STANDARDISED: f64 = 1e130;

impl Standardised {
    /// `None` where the sample is constant, or where the standardised values leave `f64`.
    fn new(sample: &[f64]) -> Option<Self> {
        let mut values = sample.to_vec();
        values.sort_unstable_by(f64::total_cmp);
        let most_common = values.chunk_by(|a, b| a == b).map(<[f64]>::len).max()?;
        let median = tighter_median(&values);
        let mut deviations: Vec<f64> = values.iter().map(|x| (x - median).abs()).collect();
        if 2 * most_common > values.len() {
            deviations.retain(|&deviation| deviation > 0.0);
        }
        if deviations.is_empty() {
            return None;
        }
        let middle = deviations.len() / 2;
        let (_, &mut deviation, _) = deviations.select_nth_unstable_by(middle, f64::total_cmp);
        if !deviation.is_finite() {
            return None;
        }
        for x in &mut values {
            *x = standardise(median, deviation, *x);
        }
        values
            .iter()
            .all(|x| x.abs() < LARGEST_STANDARDISED)
            .then_some(Self {
                median,
                deviation,
                values,
                most_common,
            })
    }

    /// `[loc, scale]` in the units of the sample.
    fn restore(&self, point: LocationScale) -> [f64; 2] {
        [
            unstandardise(self.median, self.deviation, point.loc),
            self.deviation * point.ln_scale.exp(),
        ]
    }
}

/// The median of the sorted `values`, and of the two middle ones that of the tighter half: seen from the other half, its
/// values could round to one.
fn tighter_median(values: &[f64]) -> f64 {
    let middle = values.len() / 2;
    let (lower, upper) = values.split_at(middle);
    let span = |half: &[f64]| half[half.len() - 1] - half[0];
    if lower.len() == upper.len() && span(lower) < span(upper) {
        lower[middle - 1]
    } else {
        upper[0]
    }
}

#[derive(Clone, Copy)]
struct LocationScale {
    loc: f64,
    ln_scale: f64,
}

impl LocationScale {
    fn with_spread(self, dof: f64) -> LocationSpread {
        LocationSpread {
            loc: self.loc,
            ln_spread: self.ln_scale + 0.5 * dof.ln(),
        }
    }
}

/// [`LocationScale`] with `spread = scale sqrt(dof)`, which makes the weight of `x` proportional to `1 / (1 + h^2)` for
/// `h = (x - loc) / spread`.
#[derive(Clone, Copy)]
struct LocationSpread {
    loc: f64,
    ln_spread: f64,
}

impl LocationSpread {
    fn with_scale(self, dof: f64) -> LocationScale {
        LocationScale {
            loc: self.loc,
            ln_scale: self.ln_spread - 0.5 * dof.ln(),
        }
    }

    /// `h` as a function of `x`.
    fn standardise(self) -> impl Fn(f64) -> f64 {
        let per_spread = (-self.ln_spread).exp();
        move |x| (x - self.loc) * per_spread
    }

    /// The mean of `ln(1 + h^2)`.
    fn mean_ln_1p_square(self, values: &[f64]) -> f64 {
        let h = self.standardise();
        ln_product(values, |x| 1.0 + h(x).powi(2)) / values.len() as f64
    }
}

/// More than the steps of [`LONGEST_LOCATION_SCALE_STEP`] from one end of the standardised values to the other.
const MAX_LOCATION_SCALE_STEPS: usize = 1000;

/// Newton leaves about the square of its last step.
const SETTLED_LOCATION_SCALE_STEP: f64 = 1e-9;

/// A step expected to be shorter than this is not taken.
const NEGLIGIBLE_LOCATION_SCALE_STEP: f64 = 4e-15;

/// Below this, and where the Hessian is not shifted, a Newton step is shorter than [`STALLED_STEP_RATIO`] of the one
/// before it unless both are rounding.
const SHRINKING_LOCATION_SCALE_STEP: f64 = 1e-2;

/// Below `1`, because steps of rounding between two points can shrink by an ulp each time.
const STALLED_STEP_RATIO: f64 = 0.9;

/// The step past which Newton is shortened.
const LONGEST_LOCATION_SCALE_STEP: f64 = 2.0;

/// A Newton step shorter than this fraction of the lowest eigenvalue of the Hessian always climbs: the third derivative
/// along it is too small to undo the gain.
const SURE_CLIMB_FRACTION: f64 = 0.125;

/// The rounding of the eigenvalues of the Hessian. Below this, the sign of one is not known.
const BEND_ROUNDING: f64 = 4.0 * f64::EPSILON;

/// The rounding of `loc`, in units of the scale, from which an estimate has no correct digit.
const COLLAPSED_LOC_ROUNDING: f64 = 1.0 / 16.0;

/// How far rounding alone can lower a log-likelihood near its maximum, relative to its size.
const LIKELIHOOD_ROUNDING: f64 = 1e-14;

/// The maximum over `(loc, scale)` of the `t` likelihood of `dof` degrees of freedom that climbing from `start`
/// reaches. For `dof >= 1` it is the only one, and it exists where no value's share reaches `dof / (dof + 1)`. `None`
/// where the scale falls to the rounding of `loc`, as it does where the likelihood has no bound.
///
/// Newton on the half-plane of `(loc, scale)` with its hyperbolic metric, where the log-likelihood is concave for every
/// `dof >= 1`. In `(loc, ln scale)` it is not, and Newton stalls where one value's share is close to the limit. Below
/// `dof = 1` the Hessian is shifted where it has a positive eigenvalue. Every step thus points uphill, and one that
/// does not climb is halved.
fn t_location_scale(
    values: &[f64],
    dof: f64,
    start: LocationScale,
) -> Result<Option<LocationScale>, Unsettled> {
    let mut at = start.with_spread(dof);
    let mut climb: Option<Climb> = None;
    let mut was_settled = false;
    for _ in 0..MAX_LOCATION_SCALE_STEPS {
        let h = at.standardise();
        let [pull, share, twist, scale_bend] = means(values, |x| {
            let h = h(x);
            let square = h * h;
            let weight = (1.0 + square).recip();
            let share = square * weight;
            [
                h * weight,
                share,
                h * weight * (weight - share),
                2.0 * share * weight,
            ]
        });
        let likelihood_here = || -at.ln_spread - 0.5 * (dof + 1.0) * at.mean_ln_1p_square(values);
        let mut likelihood = None;
        if let Some(
            last @ Climb {
                likelihood: Some(before),
                ..
            },
        ) = climb
        {
            let here = likelihood_here();
            let rounding = LIKELIHOOD_ROUNDING * (1.0 + before.abs());
            // The share is `NaN` where a square overflows.
            if here < before - rounding || share.is_nan() {
                let halved = Climb {
                    length: 0.5 * last.length,
                    ..last
                };
                at = halved.end();
                climb = Some(halved);
                continue;
            }
            likelihood = Some(here);
        }
        let loc_rounding = f64::EPSILON * h(0.0).abs();
        if loc_rounding >= COLLAPSED_LOC_ROUNDING {
            return Ok(None);
        }

        // The gradient is `(pull, excess_share)` and the Hessian `-[[loc_bend, twist], [twist, scale_bend]]`, both
        // divided by `dof + 1`.
        let share_at_maximum = (dof + 1.0).recip();
        let excess_share = share - share_at_maximum;
        let loc_bend = 1.0 - scale_bend - share_at_maximum;
        let half_difference = 0.5 * (loc_bend - scale_bend);
        let lowest = 0.5 * (loc_bend + scale_bend) - half_difference.hypot(twist);
        let shift = if lowest < BEND_ROUNDING {
            (-2.0 * lowest).max(BEND_ROUNDING - lowest)
        } else {
            0.0
        };
        let (loc_bend, scale_bend) = (loc_bend + shift, scale_bend + shift);
        let [loc_step, scale_step] = if dof == 1.0 {
            // Half of the angle of the direction in which the Hessian is steepest.
            let steepest = 0.5 * (2.0 * twist).atan2(loc_bend - scale_bend);
            cauchy_step(values, at, steepest)
        } else {
            let determinant = loc_bend * scale_bend - twist * twist;
            [
                (pull * scale_bend - excess_share * twist) / determinant,
                (excess_share * loc_bend - pull * twist) / determinant,
            ]
        };
        let length = loc_step.hypot(scale_step);
        if length == 0.0 {
            return Ok(Some(at.with_scale(dof)));
        }
        // Rounding alone makes a long step where the scale is tiny next to `loc`, or where the likelihood is nearly flat.
        let flat_step = if dof == 1.0 {
            0.0
        } else {
            BEND_ROUNDING / (lowest + shift)
        };
        let rounding_step = (16.0 * loc_rounding).max(flat_step);
        let is_rounding = length < SHRINKING_LOCATION_SCALE_STEP.max(rounding_step)
            && lowest > -BEND_ROUNDING
            && climb.is_some_and(|last| length >= STALLED_STEP_RATIO * last.length);
        let is_sure = length < SURE_CLIMB_FRACTION * lowest;
        let next = Climb {
            from: at,
            likelihood: (!is_sure).then(|| likelihood.unwrap_or_else(likelihood_here)),
            direction: [loc_step / length, scale_step / length],
            length: length.min(LONGEST_LOCATION_SCALE_STEP),
        };
        at = next.end();
        // The last two steps give the factor of the quadratic convergence, but a first step that is long hides it.
        let is_next_negligible = climb.is_some_and(|last| {
            let factor = (length / last.length.powi(2)).max(1.0);
            factor * length.powi(2) < NEGLIGIBLE_LOCATION_SCALE_STEP
        });
        let is_settled = length < SETTLED_LOCATION_SCALE_STEP || is_next_negligible || is_rounding;
        // Between two distant halves, the flat direction can show its step only after the steep one has settled.
        if is_settled && (was_settled || dof != 1.0) {
            return Ok(Some(at.with_scale(dof)));
        }
        was_settled |= is_settled;
        climb = Some(next);
    }
    Err(Unsettled)
}

/// The Newton step of [`t_location_scale`] at `dof = 1`, in the basis of the angle `steepest`.
///
/// There each value is a unit vector `v`, at twice the angle of `h`: the gradient is the mean of `v` turned by a right
/// angle, and the Hessian that of `v v'`. Two distant halves of a sample are two opposite vectors. The likelihood is then
/// nearly flat between them, and all that tells its slope from `0` is how far each `v` is from the axis.
fn cauchy_step(values: &[f64], at: LocationSpread, steepest: f64) -> [f64; 2] {
    let h = at.standardise();
    let (sin, cos) = steepest.sin_cos();
    let [side, excess, across, across_square, along_square, product] = means(values, |x| {
        let h = h(x);
        let weight = (1.0 + h * h).recip();
        let (v_loc, v_scale) = ((1.0 - h * h) * weight, 2.0 * h * weight);
        let along = v_loc * cos + v_scale * sin;
        let across = v_scale * cos - v_loc * sin;
        let side = along.signum();
        // `along` is `side - excess`, and the sides cancel exactly.
        let excess = side * across * across / (1.0 + along.abs());
        [
            side,
            excess,
            across,
            across * across,
            along * along,
            along * across,
        ]
    });
    let along = side - excess;
    let determinant = along_square * across_square - product * product;
    let steep_step = (across * across_square + along * product) / determinant;
    let flat_step = -(along * along_square + across * product) / determinant;
    [
        steep_step * cos - flat_step * sin,
        steep_step * sin + flat_step * cos,
    ]
}

/// A step on the half-plane of `(loc, scale)`.
#[derive(Clone, Copy)]
struct Climb {
    from: LocationSpread,
    /// The log-likelihood at `from`, `None` where the step is short enough to climb for sure.
    likelihood: Option<f64>,
    /// A unit vector in units of the scale.
    direction: [f64; 2],
    length: f64,
}

impl Climb {
    /// The end of the geodesic, an arc of a circle with its centre on the line `scale = 0`.
    fn end(&self) -> LocationSpread {
        let [loc, scale] = self.direction;
        let turn = self.length.sinh();
        let shrink = self.length.cosh() - scale * turn;
        LocationSpread {
            loc: self.from.loc + self.from.ln_spread.exp() * loc * turn / shrink,
            ln_spread: self.from.ln_spread - shrink.ln(),
        }
    }
}

/// `[loc, scale]`. The sample has no estimate where one value makes up half of it.
pub(crate) fn cauchy(sample: &[f64]) -> Estimate<2> {
    Ok(students_t_at_dof(sample, 1.0)?.map(|[_, loc, scale]| [loc, scale]))
}

/// `[loc, scale]` at a known `loc`.
pub(crate) fn cauchy_at_loc(sample: &[f64], loc: f64) -> Estimate<2> {
    Ok(t_scale(sample, 1.0, loc)?.map(|scale| [loc, scale]))
}

/// `[dof, loc, scale]` at a known `dof` and `loc`.
pub(crate) fn students_t_at_dof_and_loc(sample: &[f64], dof: f64, loc: f64) -> Estimate<3> {
    Ok(t_scale(sample, dof, loc)?.map(|scale| [dof, loc, scale]))
}

/// `[dof, loc, scale]` at a known `dof >= 1`.
pub(crate) fn students_t_at_dof(sample: &[f64], dof: f64) -> Estimate<3> {
    let Some(standardised) = Standardised::new(sample) else {
        return Ok(None);
    };
    if has_collapsing_scale(standardised.most_common, sample.len(), dof) {
        return Ok(None);
    }
    let values = standardised.values.as_slice();
    let point = if dof >= NEAR_NORMAL_DOF.max(NEAR_NORMAL_DOF_PER_VALUE * values.len() as f64) {
        Some(near_normal_location_scale(values, dof)?)
    } else {
        let start = LocationScale {
            loc: 0.0,
            ln_scale: 0.0,
        };
        t_location_scale(values, dof, start)?
    };
    Ok(point.map(|point| {
        let [loc, scale] = standardised.restore(point);
        [dof, loc, scale]
    }))
}

/// From this `dof` on, rounding hides the curvature that [`t_location_scale`] steps by, `2 / dof` of its unit.
const NEAR_NORMAL_DOF: f64 = 1e5;

/// From this many degrees of freedom per value, each step of [`near_normal_location_scale`] leaves at most a tenth of the
/// error.
const NEAR_NORMAL_DOF_PER_VALUE: f64 = 10.0;

const MAX_FIXED_POINT_STEPS: usize = 100;

const SETTLED_FIXED_POINT_STEP: f64 = 1e-14;

/// The maximum that [`t_location_scale`] finds, for a `dof` next to the normal limit, where it starts.
///
/// Each step takes the mean and the deviation under the weights `(dof + 1) / (dof + z^2)`, which always climbs and leaves
/// at most the largest `z^2 / (dof + z^2)` of an error. At the maximum no weighted `z^2` exceeds the number of values.
fn near_normal_location_scale(values: &[f64], dof: f64) -> Result<LocationScale, Unsettled> {
    let inverse_dof = dof.recip();
    let mut at = TProfile::normal(values).at;
    let mut previous_step = f64::INFINITY;
    for _ in 0..MAX_FIXED_POINT_STEPS {
        let scale = at.ln_scale.exp();
        let [mean_weight, pull, square] = means(values, |x| {
            let z = (x - at.loc) / scale;
            let weight = (1.0 + inverse_dof) / (1.0 + inverse_dof * z * z);
            [weight, weight * z, weight * z * z]
        });
        let loc_step = pull / mean_weight;
        let ln_scale_step = 0.5 * (square - pull * loc_step).ln();
        at = LocationScale {
            loc: at.loc + scale * loc_step,
            ln_scale: at.ln_scale + ln_scale_step,
        };
        let step = loc_step.abs().max(ln_scale_step.abs());
        // A step that does not shrink is the rounding of the means, which grows with the sample.
        if step < SETTLED_FIXED_POINT_STEP || step > 0.5 * previous_step {
            return Ok(at);
        }
        previous_step = step;
    }
    Err(Unsettled)
}

/// Whether the likelihood grows as `scale` goes to `0` around a value with this many `occurrences`, which it does from a
/// share of `dof / (dof + 1)`. The margin is the rounding of `dof`, as of a `1.1`, and of the product.
fn has_collapsing_scale(occurrences: usize, size: usize, dof: f64) -> bool {
    occurrences as f64 >= dof * (size - occurrences) as f64 * (1.0 - 4.0 * f64::EPSILON)
}

/// Within this factor of `1`, `dof` keeps the terms of [`t_scale`] in `f64`. Past it, the scale no longer depends on it.
const EXTREME_DOF: f64 = 1e290;

/// From this `dof` on, [`t_scale`] starts at the root mean square of the distances. Below it, a few far values dominate
/// that mean, and the geometric one is closer to the scale.
const RMS_SEED_FROM_DOF: f64 = 2.0;

/// Stands in for `u` in [`t_scale`] where a value equals `loc` or the square overflows.
const LARGEST_U: f64 = 1e300;

/// The scale that maximises the `t` likelihood at `dof` and `loc`. With `u = (scale / (x - loc))^2` and `i = 1 / dof`, it
/// solves `sum((1 - u) / (i + u)) = 0`.
///
/// A term falls from `dof`, far from `loc`, to `-1`, next to it. Where `dof / (dof + 1)` of the values are next to `loc`,
/// those limits cancel, so they are summed exactly and apart from the distance of each term to its limit. The solve is on
/// `ln(negative / positive)` of the two signs, whose slope in `ln scale` is between `1` and `4`.
fn t_scale(sample: &[f64], dof: f64, loc: f64) -> Result<Option<f64>, Unsettled> {
    let mut distances: Vec<f64> = sample.iter().map(|x| (x - loc).abs()).collect();
    let largest = distances.iter().copied().fold(0.0, f64::max);
    if !(largest > 0.0 && largest.is_finite()) {
        return Ok(None);
    }
    for d in &mut distances {
        *d /= largest;
    }
    let size = distances.len();
    let copies_of_loc = distances.iter().filter(|&&d| d == 0.0).count();
    if has_collapsing_scale(copies_of_loc, size, dof) {
        return Ok(None);
    }
    let dof = dof.clamp(EXTREME_DOF.recip(), EXTREME_DOF);
    let inverse_dof = dof.recip();
    let size = size as f64;
    let copies_of_loc = copies_of_loc as f64;
    let seed = if dof < RMS_SEED_FROM_DOF {
        ln_product(&distances, |d| if d == 0.0 { 1.0 } else { d }) / (size - copies_of_loc)
    } else {
        let [mean_square] = means(&distances, |d| [d * d]);
        0.5 * mean_square.ln()
    };
    // Every distance is at most `1`, and the ones that are not `0` are at least `smallest`.
    let smallest = distances
        .iter()
        .copied()
        .filter(|&d| d > 0.0)
        .fold(1.0, f64::min);
    let spare_share = (size - copies_of_loc - copies_of_loc * inverse_dof) / size;
    let lowest = smallest.ln() + 0.5 * spare_share.ln();
    let ln_scale = bracketed_newton(seed, lowest, 0.0, |ln_scale| {
        let scale = ln_scale.exp();
        let [far_count, far_shortfall, far_slope, near_excess, near_slope] =
            sums(&distances, |d| {
                let u = (scale / d).powi(2).min(LARGEST_U);
                let weight = (inverse_dof + u).recip();
                let share = u * weight;
                // Masks, because a branch here costs three times as much.
                let is_far = f64::from(u < inverse_dof);
                let is_near = 1.0 - is_far;
                [
                    is_far,
                    is_far * share,
                    is_far * share * inverse_dof * weight,
                    is_near * weight,
                    is_near * weight * share,
                ]
            });
        let limit_sum = dof.mul_add(far_count, far_count - size);
        let positive = (1.0 + inverse_dof) * near_excess + limit_sum.max(0.0);
        let negative = (1.0 + dof) * far_shortfall + (-limit_sum).max(0.0);
        let slope =
            (1.0 + dof) * far_slope / negative + (1.0 + inverse_dof) * near_slope / positive;
        (ln_quotient(negative, positive), 2.0 * slope)
    });
    Ok(Some(largest * settled(ln_scale)?.exp()))
}

/// The likelihood of a `t` distribution at `dof = 1 / inverse_dof`, maximised over `(loc, scale)`.
#[derive(Clone, Copy)]
struct TProfile {
    inverse_dof: f64,
    at: LocationScale,
    /// Twice the derivative of the mean log-likelihood in `inverse_dof`.
    slope: f64,
}

/// The longest move, in units of the scale, for which [`TProfile::extrapolate`] trusts its line.
const LONGEST_EXTRAPOLATION: f64 = 0.25;

/// Below this excess over `3`, relative to its own size, a kurtosis is that of the normal limit up to rounding.
const KURTOSIS_ROUNDING: f64 = 1e-14;

/// The square of `h` from which [`TProfile::new`] takes the logarithm of `1 + h^2`. The shares below it are below `1/2`,
/// as [`ln_1p_mx_series`] needs.
const FAR_SQUARE: f64 = 0.5;

impl TProfile {
    /// A start for the solve at the next `inverse_dof`: on the line through `earlier` and this profile, or at this
    /// profile where that line moves far.
    fn extrapolate(&self, earlier: &Self, inverse_dof: f64) -> LocationScale {
        let ratio = (inverse_dof - self.inverse_dof) / (self.inverse_dof - earlier.inverse_dof);
        let loc_move = ratio * (self.at.loc - earlier.at.loc);
        let ln_scale_move = ratio * (self.at.ln_scale - earlier.at.ln_scale);
        if (loc_move / self.at.ln_scale.exp()).hypot(ln_scale_move) > LONGEST_EXTRAPOLATION {
            return self.at;
        }
        LocationScale {
            loc: self.at.loc + loc_move,
            ln_scale: self.at.ln_scale + ln_scale_move,
        }
    }

    /// The normal limit, where the slope is `(kurtosis - 3) / 2`.
    fn normal(values: &[f64]) -> Self {
        let loc = mean(values);
        let largest = values
            .iter()
            .fold(0.0, |max: f64, x| max.max((x - loc).abs()));
        let [second, fourth] = means(values, |x| {
            let square = ((x - loc) / largest).powi(2);
            [square, square * square]
        });
        let kurtosis = fourth / (second * second);
        let excess = kurtosis - 3.0;
        Self {
            inverse_dof: 0.0,
            at: LocationScale {
                loc,
                ln_scale: largest.ln() + 0.5 * second.ln(),
            },
            slope: if excess > KURTOSIS_ROUNDING * kurtosis {
                0.5 * excess
            } else {
                excess.min(0.0)
            },
        }
    }

    /// `None` where [`t_location_scale`] has none.
    fn new(
        values: &[f64],
        inverse_dof: f64,
        start: LocationScale,
    ) -> Result<Option<Self>, Unsettled> {
        let dof = inverse_dof.recip();
        let Some(at) = t_location_scale(values, dof, start)? else {
            return Ok(None);
        };
        let h = at.with_spread(dof).standardise();
        // At the maximum the shares `h^2 / (1 + h^2)` average to `1 / (dof + 1)`. Taking that out of the slope leaves
        // two positive terms of its own order, where the plain form is a difference that vanishes as `dof` grows. For
        // the same reason, `ln(1 + h^2) - share` is a series where `h` is small.
        let [near_gap, far_share] = means(values, |x| {
            let square = h(x).powi(2);
            let share = square / (1.0 + square);
            if square < FAR_SQUARE {
                [-ln_1p_mx_series(-share), 0.0]
            } else {
                [0.0, share]
            }
        });
        let far_ln_1p_squares = ln_product(values, |x| {
            let square = h(x).powi(2);
            if square < FAR_SQUARE {
                1.0
            } else {
                1.0 + square
            }
        });
        let gap = near_gap + (far_ln_1p_squares / values.len() as f64 - far_share);
        Ok(Some(Self {
            inverse_dof,
            at,
            slope: gap * dof * dof - scaled_digamma_gap(dof),
        }))
    }

    fn evaluated(&self) -> Evaluated {
        Evaluated {
            at: self.inverse_dof,
            residual: self.slope,
        }
    }

    fn mean_log_likelihood(&self, values: &[f64]) -> f64 {
        if self.inverse_dof == 0.0 {
            return -self.at.ln_scale - 0.5 * LN_2PI_E;
        }
        let dof = self.inverse_dof.recip();
        let mean_ln_1p_square = self.at.with_spread(dof).mean_ln_1p_square(values);
        ln_t_peak(dof) - self.at.ln_scale - 0.5 * (dof + 1.0) * mean_ln_1p_square
    }
}

/// The log density at `0` of a standard `t` distribution.
fn ln_t_peak(dof: f64) -> f64 {
    let mut z = 0.5 * dof;
    let mut ln_ratio = -0.5 * z.ln();
    while z < STIRLING_FROM {
        ln_ratio -= (0.5 / z).ln_1p();
        z += 1.0;
    }
    ln_ratio + 0.5 * z.ln() + (z * (0.5 / z).ln_1p() - 0.5) + stirling_remainder(z + 0.5)
        - stirling_remainder(z)
        - 0.5 * LN_2PI
}

/// From this `dof` on the asymptotic series of [`scaled_digamma_gap`] is exact.
const DIGAMMA_GAP_SERIES_FROM: f64 = 32.0;

/// The series of [`scaled_digamma_gap`] in `1 / dof^2`, past `1 / 2 + dof / (dof + 1)`.
const DIGAMMA_GAP_SERIES: [f64; 7] = [0.0, -0.25, 0.5, -2.125, 15.5, -172.75, 2730.5];

/// `dof^2 (psi((dof + 1) / 2) - psi(dof / 2) - 1 / (dof + 1))`, which tends to `3 / 2`.
fn scaled_digamma_gap(dof: f64) -> f64 {
    let mut shifted = dof;
    let mut terms = 0.0;
    while shifted < DIGAMMA_GAP_SERIES_FROM {
        terms += 6.0 / (shifted * (shifted + 1.0) * (shifted + 3.0));
        shifted += 2.0;
    }
    let series = 0.5
        + shifted / (shifted + 1.0)
        + polynomial(&DIGAMMA_GAP_SERIES, (shifted * shifted).recip());
    dof * dof * terms + (dof / shifted).powi(2) * series
}

/// The grid over `1 / dof` on which the slope is searched for a maximum: this many steps up to `dof = 1`, and below it
/// steps of this ratio.
const INVERSE_DOF_STEPS: u32 = 64;
const INVERSE_DOF_RATIO: f64 = 1.02;

/// The likelihood has no bound at the end of the search, so the grid stops this far short of it.
const UNBOUNDED_MARGIN: f64 = 1.0 / 1024.0;

/// `[dof, loc, scale]`: the best of the normal limit, the maxima above `dof = 1`, and the first maximum met when `dof`
/// falls from `1`. `None` where that is the normal limit. There is no global maximum: with `loc` on a value that occurs
/// `m` times in `n`, the likelihood has no bound from `dof = m / (n - m)` down, as `scale` goes to `0`.
pub(crate) fn students_t(sample: &[f64]) -> Estimate<3> {
    let Some(standardised) = Standardised::new(sample) else {
        return Ok(None);
    };
    if 2 * standardised.most_common > sample.len() {
        return Ok(None);
    }
    let best = best_t_profile(&standardised)?;
    Ok(best.map(|best| {
        let [loc, scale] = standardised.restore(best.at);
        [best.inverse_dof.recip(), loc, scale]
    }))
}

/// `None` where the sample has no estimate.
fn best_t_profile(sample: &Standardised) -> Result<Option<TProfile>, Unsettled> {
    let values = sample.values.as_slice();
    let others = values.len() - sample.most_common;
    let last_inverse_dof = others as f64 / sample.most_common as f64 * (1.0 - UNBOUNDED_MARGIN);

    let normal = TProfile::normal(values);
    let mut best = None;
    // Where the slope is positive, the normal limit is not a maximum.
    let mut highest = if normal.slope <= 0.0 {
        normal.mean_log_likelihood(values)
    } else {
        f64::NEG_INFINITY
    };
    let mut previous = normal;
    let mut earlier: Option<TProfile> = None;
    for step in 1.. {
        let below_one = previous.inverse_dof >= 1.0;
        if previous.inverse_dof >= last_inverse_dof || (below_one && previous.slope <= 0.0) {
            break;
        }
        let inverse_dof = if below_one {
            previous.inverse_dof * INVERSE_DOF_RATIO
        } else {
            f64::from(step) / f64::from(INVERSE_DOF_STEPS)
        };
        let inverse_dof = inverse_dof.min(last_inverse_dof);
        let start = match earlier {
            Some(earlier) if !below_one => previous.extrapolate(&earlier, inverse_dof),
            _ => previous.at,
        };
        let Some(next) = TProfile::new(values, inverse_dof, start)? else {
            break;
        };
        if previous.slope > 0.0 && next.slope <= 0.0 {
            let maximum = maximum_between(values, previous, next)?;
            let likelihood = maximum.mean_log_likelihood(values);
            if likelihood > highest {
                (best, highest) = (Some(maximum), likelihood);
            }
        }
        earlier = Some(previous);
        previous = next;
    }
    Ok(best)
}

/// The maximum between two profiles, whose slopes are positive at `lo` and not at `hi`.
fn maximum_between(values: &[f64], lo: TProfile, hi: TProfile) -> Result<TProfile, Unsettled> {
    if hi.slope == 0.0 {
        return Ok(hi);
    }
    let mut last = lo;
    let root = bracketed_secant(
        lo.evaluated(),
        hi.evaluated(),
        |inverse_dof| match TProfile::new(values, inverse_dof, last.at) {
            Ok(Some(profile)) => {
                last = profile;
                profile.slope
            },
            Ok(None) | Err(Unsettled) => f64::NAN,
        },
    );
    settled(root)?;
    Ok(last)
}
