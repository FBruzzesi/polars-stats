use polars::prelude::*;
use pyo3_polars::derive::polars_expr;

use crate::distributions::{coerce_f64, ParamDomain};

const CONFIDENCE: ParamDomain = ParamDomain::probability("confidence");

/// `(1 - confidence) / 2`, the mass outside each bound of any distribution's `interval(confidence)`.
#[polars_expr(output_type=Float64)]
fn interval_tail(inputs: &[Series]) -> PolarsResult<Series> {
    let confidence = coerce_f64(&inputs[0])?;
    CONFIDENCE.check_column(&confidence)?;
    let tail = confidence.apply_values(|c| (1.0 - c) / 2.0);
    Ok(tail.into_series())
}
