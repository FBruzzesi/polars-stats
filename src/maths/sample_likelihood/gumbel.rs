use std::f64::consts::{E, PI};

use super::{mean, means};
use crate::maths::elementary::{bracketed_newton, ln_quotient, scale_exp};

/// `[loc, scale]`.
pub(crate) fn gumbel(sample: &[f64]) -> Option<[f64; 2]> {
    let min = sample.iter().copied().fold(f64::INFINITY, f64::min);
    let distances: Vec<f64> = sample.iter().map(|x| x - min).collect();
    let (rate, mean_decay) = decay_rate(distances)?;
    Some([min - mean_decay.ln() / rate, rate.recip()])
}

/// `[shape, scale]`: [`gumbel`] on `-ln x`. A sample that holds a `0` has no estimate.
pub(crate) fn weibull(sample: &[f64]) -> Option<[f64; 2]> {
    let max = sample.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let distances = sample.iter().map(|&x| {
        if x < 0.5 * max {
            ln_quotient(max, x)
        } else {
            -((x - max) / max).ln_1p()
        }
    });
    let (shape, mean_decay) = decay_rate(distances.collect())?;
    Some([shape, scale_exp(max, mean_decay.ln() / shape)])
}

/// The rate `t` with `mean(y) - sum(y e^(-t y)) / sum(e^(-t y)) = 1 / t`, and `mean(e^(-t y))` there. `y` are the
/// distances from the smallest value of a sample, so one of them is `0`.
fn decay_rate(mut distances: Vec<f64>) -> Option<(f64, f64)> {
    let largest = distances.iter().copied().fold(0.0, f64::max);
    if !(largest > 0.0 && largest.is_finite()) {
        return None;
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
    let rate = bracketed_newton(seed.ln(), lowest, highest, |ln_rate| {
        let rate = ln_rate.exp();
        let [decay, first, second] = means(&distances, |y| {
            let decay = (-rate * y).exp();
            [decay, y * decay, y * y * decay]
        });
        let tilted_mean = first / decay;
        let tilted_variance = second / decay - tilted_mean * tilted_mean;
        let gap = rate * (mean_distance - tilted_mean);
        (gap - 1.0, gap + rate * rate * tilted_variance)
    })
    .exp();
    let [mean_decay] = means(&distances, |y| [(-rate * y).exp()]);
    Some((rate / largest, mean_decay))
}
