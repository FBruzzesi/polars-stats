use std::f64::consts::{E, PI};

use super::{mean, means, settled, Estimate, Unsettled};
use crate::maths::elementary::{bracketed_newton, ln_quotient, scale_exp};

/// `[loc, scale]`.
pub(crate) fn gumbel(sample: &[f64]) -> Estimate<2> {
    let min = sample.iter().copied().fold(f64::INFINITY, f64::min);
    let distances: Vec<f64> = sample.iter().map(|x| x - min).collect();
    Ok(decay(distances)?
        .map(|Decay { rate, mean_decay }| [min - mean_decay.ln() / rate, rate.recip()]))
}

/// `[shape, scale]`: [`gumbel`] on `-ln x`. A sample that holds a `0` has no estimate.
pub(crate) fn weibull(sample: &[f64]) -> Estimate<2> {
    let max = sample.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let distances = sample.iter().map(|&x| ln_quotient_near_one(max, x));
    Ok(decay(distances.collect())?
        .map(|Decay { rate, mean_decay }| [rate, scale_exp(max, mean_decay.ln() / rate)]))
}

/// `[loc, scale]` at a known `loc`.
pub(crate) fn gumbel_at_loc(sample: &[f64], loc: f64) -> Estimate<2> {
    let deviations = sample.iter().map(|x| x - loc).collect();
    Ok(rate_from_deviations(deviations)?.map(|rate| [loc, rate.recip()]))
}

/// `[shape, scale]` at a known `scale`: [`gumbel_at_loc`] on `-ln x`. A sample that holds a `0` has no estimate.
pub(crate) fn weibull_at_scale(sample: &[f64], scale: f64) -> Estimate<2> {
    let deviations = sample
        .iter()
        .map(|&x| ln_quotient_near_one(scale, x))
        .collect();
    Ok(rate_from_deviations(deviations)?.map(|rate| [rate, scale]))
}

/// [`ln_quotient`], which also keeps the digits of `a - b` where the two are close.
fn ln_quotient_near_one(a: f64, b: f64) -> f64 {
    if b < 0.5 * a || b > 2.0 * a {
        ln_quotient(a, b)
    } else {
        -((b - a) / a).ln_1p()
    }
}

/// The rate `t` with `1 / t = mean(d (1 - e^(-t d)))` for the deviations `d` from a known location. `None` where all are
/// `0`, or where one is infinite.
fn rate_from_deviations(mut deviations: Vec<f64>) -> Result<Option<f64>, Unsettled> {
    let largest = deviations.iter().fold(0.0, |max: f64, d| max.max(d.abs()));
    if !(largest > 0.0 && largest.is_finite()) {
        return Ok(None);
    }
    for d in &mut deviations {
        *d /= largest;
    }
    let smallest = deviations.iter().copied().fold(f64::INFINITY, f64::min);
    let [mean_square] = means(&deviations, |d| [d * d]);
    let seed = 0.5 * (STANDARD_GUMBEL_MEAN_SQUARE / mean_square).ln();
    // No term is negative. Each is at most `e^t - 1`, and one of them is at least `1 - e^-t`.
    let lowest = LOWEST_RATE.ln();
    let highest = (deviations.len() as f64 + 1.0).ln();
    let ln_rate = bracketed_newton(seed, lowest, highest, |ln_rate| {
        let rate = ln_rate.exp();
        // Taken out because the macOS `exp` costs three times as much on arguments of mixed sign. Capped because
        // `inf * 0` is `NaN`.
        let largest_decay = (-rate * smallest).exp().min(f64::MAX);
        let [inverse_rate, slope] = means(&deviations, |d| {
            let decay = largest_decay * (-rate * (d - smallest)).exp();
            // `1 - decay` is enough: at the root, `mean(|d|)` is at most `1.4 / t`.
            [d * (1.0 - decay), d * d * decay]
        });
        (
            (rate * inverse_rate).ln(),
            1.0 + rate * slope / inverse_rate,
        )
    });
    Ok(Some(settled(ln_rate)?.exp() / largest))
}

/// `pi^2 / 6 + euler^2`.
const STANDARD_GUMBEL_MEAN_SQUARE: f64 = 1.978;

/// Below the `t` with `t (e^t - 1) = 1`.
const LOWEST_RATE: f64 = 0.8;

/// The solution of [`decay`].
struct Decay {
    rate: f64,
    /// `mean(e^(-rate y))`.
    mean_decay: f64,
}

/// The rate `t` with `mean(y) - sum(y e^(-t y)) / sum(e^(-t y)) = 1 / t`. `y` are the distances from the smallest value
/// of a sample, so one of them is `0`. `None` where all are, or where one is infinite.
fn decay(mut distances: Vec<f64>) -> Result<Option<Decay>, Unsettled> {
    let largest = distances.iter().copied().fold(0.0, f64::max);
    if !(largest > 0.0 && largest.is_finite()) {
        return Ok(None);
    }
    for y in &mut distances {
        *y /= largest;
    }
    let mean_distance = mean(&distances);
    let [variance] = means(&distances, |y| [(y - mean_distance).powi(2)]);
    // The scale of a Gumbel distribution is `sqrt(6) / pi` of its standard deviation.
    let seed = PI / (6.0 * variance).sqrt();
    // The second mean is not negative, and at most `(n - 1) / (e t)`, since `y e^(-t y) <= 1 / (e t)`.
    let lowest = -mean_distance.ln();
    let highest = lowest + (1.0 + (distances.len() - 1) as f64 / E).ln();
    let ln_rate = bracketed_newton(seed.ln(), lowest, highest, |ln_rate| {
        let rate = ln_rate.exp();
        let [decay, first, second] = means(&distances, |y| {
            let decay = (-rate * y).exp();
            [decay, y * decay, y * y * decay]
        });
        let tilted_mean = first / decay;
        let tilted_variance = second / decay - tilted_mean * tilted_mean;
        let gap = rate * (mean_distance - tilted_mean);
        (gap - 1.0, gap + rate * rate * tilted_variance)
    });
    let rate = settled(ln_rate)?.exp();
    let [mean_decay] = means(&distances, |y| [(-rate * y).exp()]);
    Ok(Some(Decay {
        rate: rate / largest,
        mean_decay,
    }))
}
