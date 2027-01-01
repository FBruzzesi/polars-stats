//! The maximum-likelihood estimates that no fixed set of statistics determines: every step reads the sample again.
//!
//! Each function takes a non-empty sample inside the support, with no `NaN`.

mod gumbel;
mod negative_binomial;
mod students_t;
mod triangular;

use std::array;
use std::f64::consts::LN_2;

pub(crate) use gumbel::{gumbel, gumbel_at_loc, weibull, weibull_at_scale};
pub(crate) use negative_binomial::{negative_binomial, negative_binomial_at_p};
pub(crate) use students_t::{
    cauchy, cauchy_at_loc, students_t, students_t_at_dof, students_t_at_dof_and_loc,
};
pub(crate) use triangular::triangular;

use crate::maths::elementary::frexp;

/// The iteration of a solve spent its budget, or met a `NaN`.
#[derive(Debug)]
pub(crate) struct Unsettled;

/// The parameters in the order of the constructor, `None` where the sample has no estimate.
pub(crate) type Estimate<const N: usize> = Result<Option<[f64; N]>, Unsettled>;

/// A root from `maths::elementary`, whose solvers answer `NaN` where they do not converge.
fn settled(root: f64) -> Result<f64, Unsettled> {
    if root.is_nan() {
        Err(Unsettled)
    } else {
        Ok(root)
    }
}

/// Sums and products in this many lanes vectorise.
const LANES: usize = 8;

/// The sums of `N` terms over the values, in one pass.
fn sums<T: Copy, const N: usize>(values: &[T], terms: impl Fn(T) -> [f64; N]) -> [f64; N] {
    let mut lanes = [[0.0; N]; LANES];
    let mut add = |values: &[T]| {
        for (sums, &x) in lanes.iter_mut().zip(values) {
            for (sum, term) in sums.iter_mut().zip(terms(x)) {
                *sum += term;
            }
        }
    };
    let (chunks, rest) = values.as_chunks::<LANES>();
    chunks.iter().for_each(|chunk| add(chunk));
    add(rest);
    array::from_fn(|i| lanes.iter().map(|sums| sums[i]).sum())
}

/// The means of `N` terms over the values, in one pass.
fn means<const N: usize>(values: &[f64], terms: impl Fn(f64) -> [f64; N]) -> [f64; N] {
    sums(values, terms).map(|sum| sum / values.len() as f64)
}

fn mean(values: &[f64]) -> f64 {
    let [mean] = means(values, |x| [x]);
    mean
}

/// The logarithm of the product of a positive `factor` over the values. The exponents are summed apart, exactly, so the
/// product never leaves `f64` and one logarithm is enough.
fn ln_product(values: &[f64], factor: impl Fn(f64) -> f64) -> f64 {
    let (mut mantissas, mut exponents) = ([1.0; LANES], [0_i64; LANES]);
    let mut multiply = |values: &[f64]| {
        for (lane, &x) in values.iter().enumerate() {
            let (mantissa, exponent) = frexp(mantissas[lane] * factor(x));
            mantissas[lane] = mantissa;
            exponents[lane] += i64::from(exponent);
        }
    };
    let (chunks, rest) = values.as_chunks::<LANES>();
    chunks.iter().for_each(|chunk| multiply(chunk));
    multiply(rest);
    let exponent: i64 = exponents.iter().sum();
    mantissas.iter().product::<f64>().ln() + exponent as f64 * LN_2
}
