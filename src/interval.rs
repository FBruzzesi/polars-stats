use polars::prelude::*;
use pyo3_polars::derive::polars_expr;

use crate::distributions::{single_param_moment, ParamDomain};

const CONFIDENCE: ParamDomain = ParamDomain::probability("confidence");

/// The mass `interval(confidence)` leaves in each tail. Belongs to no distribution: every one's `interval`
/// evaluates its two inverses here.
#[polars_expr(output_type=Float64)]
fn interval_tail(inputs: &[Series]) -> PolarsResult<Series> {
    single_param_moment(inputs, &CONFIDENCE, |confidence| (1.0 - confidence) / 2.0)
}
