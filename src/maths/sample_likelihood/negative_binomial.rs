use super::{settled, sums, Estimate, Unsettled};
use crate::maths::elementary::{bracketed_secant, Evaluated};
use crate::maths::likelihood::{digamma_rise, inverse_rise};
use crate::maths::stirling::{ln_minus_digamma_past_half, scaled_ln_1p_mx, STIRLING_FROM};

/// A value of the sample, and how many of its occurrences this stands for.
#[derive(Clone, Copy)]
struct CountedValue {
    value: f64,
    occurrences: usize,
}

/// The sample with its repeated values counted, where they span fewer integers than it has values.
fn count_values(sample: &[f64], min: f64, max: f64) -> Vec<CountedValue> {
    if max - min >= sample.len() as f64 {
        return sample
            .iter()
            .map(|&value| CountedValue {
                value,
                occurrences: 1,
            })
            .collect();
    }
    let mut occurrences = vec![0; (max - min) as usize + 1];
    for x in sample {
        occurrences[(x - min) as usize] += 1;
    }
    (0_u32..)
        .zip(occurrences)
        .filter(|&(_, occurrences)| occurrences > 0)
        .map(|(above_min, occurrences)| CountedValue {
            value: min + f64::from(above_min),
            occurrences,
        })
        .collect()
}

/// `[r, p]`. The sample holds integers.
pub(crate) fn negative_binomial(sample: &[f64]) -> Estimate<2> {
    let min = sample.iter().copied().fold(f64::INFINITY, f64::min);
    let max = sample.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    // Past `i128`, the rounding of the mean can give a constant sample a variance.
    if min == max {
        return Ok(None);
    }
    let counts = count_values(sample, min, max);
    let mean = weighted_sum(&counts, |x| x) / sample.len() as f64;
    let overdispersion = overdispersion(&counts, sample.len(), mean);
    if !(overdispersion > 0.0 && overdispersion.is_finite()) {
        return Ok(None);
    }

    let evaluate = |ln_r: f64| Evaluated {
        at: ln_r,
        residual: score(&counts, mean, ln_r.exp()),
    };
    let seed = evaluate(-overdispersion.ln());
    let is_below = seed.residual < 0.0;
    let mut near = seed;
    let mut step = if is_below { 0.25 } else { -0.25 };
    let far = loop {
        let far = evaluate(near.at + step);
        if far.residual.is_nan() {
            return Err(Unsettled);
        }
        if (far.residual < 0.0) != is_below {
            break far;
        }
        near = far;
        step *= 2.0;
    };
    let (lo, hi) = if is_below { (near, far) } else { (far, near) };
    let r = settled(bracketed_secant(lo, hi, |ln_r| evaluate(ln_r).residual))?.exp();
    Ok(Some([r, r / (r + mean)]))
}

/// `[r, p]` at a known `p`, where `mean(psi(x + r)) - psi(r) = -ln p`. `None` where the sample is all `0`, or `p` is `1`.
pub(crate) fn negative_binomial_at_p(sample: &[f64], p: f64) -> Estimate<2> {
    let min = sample.iter().copied().fold(f64::INFINITY, f64::min);
    let max = sample.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    if max == 0.0 || p == 1.0 {
        return Ok(None);
    }
    let counts = count_values(sample, min, max);
    let size = sample.len() as f64;
    let positive_share = weighted_sum(&counts, |x| f64::from(x > 0.0)) / size;
    let mean = weighted_sum(&counts, |x| x) / size;
    // The rise from `r` to `r + x` is a sum of `x` terms, the first and the largest of which is `1 / r`.
    let r = settled(inverse_rise(-p.ln(), positive_share, mean, |r| {
        let rise = digamma_rise_by_integers(r);
        weighted_sum(&counts, rise) / size
    }))?;
    Ok(Some([r, p]))
}

/// `psi(r + x) - psi(r)` as a function of an integer `x >= 0`. [`digamma_rise`] adds the first terms again for every `x`.
fn digamma_rise_by_integers(r: f64) -> impl Fn(f64) -> f64 {
    let head = (STIRLING_FROM - r).ceil().max(0.0) as usize;
    let mut head_sums = [0.0; STIRLING_FROM as usize + 1];
    for j in 0..head {
        head_sums[j + 1] = head_sums[j] + (r + j as f64).recip();
    }
    move |x| {
        if x <= head as f64 {
            head_sums[x as usize]
        } else {
            head_sums[head] + digamma_rise(r + head as f64, x - head as f64)
        }
    }
}

fn weighted_sum(counts: &[CountedValue], term: impl Fn(f64) -> f64) -> f64 {
    let [sum] = sums(counts, |count| {
        [count.occurrences as f64 * term(count.value)]
    });
    sum
}

/// `(variance - mean) / mean^2`, whose sign decides whether there is an estimate: in exact integers unless they overflow.
fn overdispersion(counts: &[CountedValue], size: usize, mean: f64) -> f64 {
    let exact = || {
        let (mut sum, mut sum_of_squares) = (0_i128, 0_i128);
        for count in counts {
            // The cast saturates past `i128`, where the square overflows as well.
            let value = count.value as i128;
            let total = value.checked_mul(count.occurrences as i128)?;
            sum = sum.checked_add(total)?;
            sum_of_squares = sum_of_squares.checked_add(total.checked_mul(value)?)?;
        }
        let size = size as i128;
        let excess = size
            .checked_mul(sum_of_squares)?
            .checked_sub(sum.checked_mul(sum)?)?
            .checked_sub(size.checked_mul(sum)?)?;
        Some(excess as f64 / (sum as f64 * sum as f64))
    };
    exact().unwrap_or_else(|| {
        let squares = weighted_sum(counts, |x| ((x - mean) / mean).powi(2));
        squares / size as f64 - mean.recip()
    })
}

/// The derivative of the log-likelihood in `r`, as `ln(b / a)` for its two halves `a - b`: negative below the estimate.
///
/// With `G(d) = d - ln(1 + d)`, `a` is the sum over the sample of `sum over j < x of G(1 / (r + j))` and `b` that of
/// `G((x - mean) / (r + mean))`. The textbook score subtracts sums that agree in every digit near the Poisson limit.
fn score(counts: &[CountedValue], mean: f64, r: f64) -> f64 {
    // The first terms of the inner sum are added one by one, and the rest is `h(from) - h(r + x)` for
    // `h(z) = ln z - digamma(z)`, whose leading terms `1 / (2 z)` are subtracted exactly.
    let head = (STIRLING_FROM - r).ceil().max(0.0) as usize;
    let mut head_sums = [0.0; STIRLING_FROM as usize + 1];
    for j in 0..head {
        let z = r + j as f64;
        head_sums[j + 1] = head_sums[j] + scaled_ln_1p_mx(-1.0, z.recip(), || ((z + 1.0) / z).ln());
    }
    let from = r + head as f64;
    let past_half_from = ln_minus_digamma_past_half(from);
    let a = weighted_sum(counts, |x| {
        if x <= head as f64 {
            return head_sums[x as usize];
        }
        let to = r + x;
        head_sums[head]
            + 0.5 * ((x - head as f64) / to) / from
            + (past_half_from - ln_minus_digamma_past_half(to))
    });
    let b = weighted_sum(counts, |x| {
        let deviation = (x - mean) / (r + mean);
        scaled_ln_1p_mx(-1.0, deviation, || ((r + x) / (r + mean)).ln())
    });
    (b / a).ln()
}
