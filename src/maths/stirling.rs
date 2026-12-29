//! Stirling's formula and `ln(1 + s) - s`, which the incomplete gamma and beta and the saddle-point masses share.

use crate::maths::elementary::polynomial;

pub(crate) const LN_2PI: f64 = 1.8378770664093456;

pub(crate) const LN_2PI_E: f64 = 2.8378770664093453;

/// From this argument on `ln Gamma` is read off Stirling's formula, so a caller can cancel the `a ln a` terms exactly
/// instead of rounding each of them.
pub(crate) const STIRLING_FROM: f64 = 10.0;

/// `B_2k / (2k (2k - 1))` for `k = 1..=7`: the asymptotic series of [`stirling_remainder`], truncated at `3e-17` at
/// `z = 10`.
pub(super) const STIRLING_REMAINDER_SERIES: [f64; 7] = [
    0.08333333333333333,
    -0.002777777777777778,
    0.0007936507936507937,
    -0.0005952380952380953,
    0.0008417508417508417,
    -0.0019175269175269176,
    0.00641025641025641,
];

/// Binet's remainder `mu(z) = ln Gamma(z) - (z - 1/2) ln z + z - ln(2 pi) / 2`, from [`STIRLING_FROM`] on.
pub(crate) fn stirling_remainder(z: f64) -> f64 {
    polynomial(&STIRLING_REMAINDER_SERIES, (z * z).recip()) / z
}

/// `B_2k / (2k)` for `k = 1..=7`: the series of [`ln_minus_digamma_past_half`].
const LN_MINUS_DIGAMMA_SERIES: [f64; 7] = [
    0.08333333333333333,
    -0.008333333333333333,
    0.003968253968253968,
    -0.004166666666666667,
    0.007575757575757576,
    -0.021092796092796094,
    0.08333333333333333,
];

/// `ln z - psi(z) = 1 / (2 z) - mu'(z)` for `mu` the [`stirling_remainder`], from [`STIRLING_FROM`] on.
pub(crate) fn ln_minus_digamma(z: f64) -> f64 {
    0.5 / z + ln_minus_digamma_past_half(z)
}

/// `-mu'(z)`, what [`ln_minus_digamma`] adds to `1 / (2 z)`, for a difference in which those leading terms cancel.
pub(crate) fn ln_minus_digamma_past_half(z: f64) -> f64 {
    let inverse_square = (z * z).recip();
    inverse_square * polynomial(&LN_MINUS_DIGAMMA_SERIES, inverse_square)
}

/// `1/3, 1/5, ..., 1/33`, the `atanh` series of [`ln_1p_mx`] past its linear term.
const ATANH_SERIES: [f64; 16] = [
    1.0 / 3.0,
    1.0 / 5.0,
    1.0 / 7.0,
    1.0 / 9.0,
    1.0 / 11.0,
    1.0 / 13.0,
    1.0 / 15.0,
    1.0 / 17.0,
    1.0 / 19.0,
    1.0 / 21.0,
    1.0 / 23.0,
    1.0 / 25.0,
    1.0 / 27.0,
    1.0 / 29.0,
    1.0 / 31.0,
    1.0 / 33.0,
];

/// `ln(1 + s) - s`, scipy's `log1pmx`. Below `|s| = 1/2` it is `-s w + 2 (w^3 / 3 + w^5 / 5 + ...)` with
/// `w = s / (2 + s)`, the `atanh` series of `ln(1 + s)` with the linear term cancelled exactly: the literal
/// difference keeps only `~ulp / s` relative. There `w^2 < 1/9`, so the terms left out are below `1e-16` of the sum.
pub(super) fn ln_1p_mx(s: f64) -> f64 {
    if s.abs() < 0.5 {
        ln_1p_mx_series(s)
    } else {
        s.ln_1p() - s
    }
}

/// [`ln_1p_mx`] below `|s| = 1/2`.
#[inline]
pub(super) fn ln_1p_mx_series(s: f64) -> f64 {
    let w = s / (2.0 + s);
    let w_squared = w * w;
    // Two half-length chains joined by `w^16`: one chain of sixteen steps is bound by their latency.
    let (low, high) = ATANH_SERIES.split_at(ATANH_SERIES.len() / 2);
    let w_16 = w_squared.powi(8);
    let series = polynomial(low, w_squared) + w_16 * polynomial(high, w_squared);
    2.0 * w * w_squared * series - s * w
}

/// `scale (ln(1 + s) - s)`: [`ln_1p_mx`] below `|s| = 1/2`, and past it from `ln(1 + s)` read some other way, where
/// forming `1 + s` from `s` would round.
pub(crate) fn scaled_ln_1p_mx(scale: f64, s: f64, ln_1p: impl FnOnce() -> f64) -> f64 {
    if s.abs() < 0.5 {
        scale * ln_1p_mx(s)
    } else {
        scale * (ln_1p() - s)
    }
}

/// Relative convergence target of the incomplete gamma and incomplete beta series and continued fractions.
pub(super) const CONVERGENCE_EPS: f64 = f64::EPSILON / 2.0;
