use polars::prelude::*;
use pyo3_polars::derive::polars_expr;

use crate::distributions::{align_inputs, coerce_f64_owned};

fn bounds_struct_output(inputs: &[Field]) -> PolarsResult<Field> {
    let bounds = ["lower", "upper"].map(|name| Field::new(name.into(), DataType::Float64));
    Ok(Field::new(
        inputs[0].name().clone(),
        DataType::Struct(bounds.to_vec()),
    ))
}

/// `{lower, upper}`, null as a whole where `lower` is null. Both bounds are null on the same rows.
///
/// Not `when(...).then(struct)` in polars: that evaluates the masked bound twice in an eager `select`,
/// and on older supported versions it puts the nulls on the wrong rows of a chunked frame.
#[polars_expr(output_type_func=bounds_struct_output)]
fn bounds_struct(inputs: &[Series]) -> PolarsResult<Series> {
    let name = inputs[0].name().clone();
    let inputs = align_inputs(inputs)?;
    let lower = coerce_f64_owned(&inputs[0].rechunk())?
        .into_series()
        .with_name("lower".into());
    let upper = coerce_f64_owned(&inputs[1].rechunk())?
        .into_series()
        .with_name("upper".into());
    let validity = lower.chunks()[0].validity().cloned();
    let bounds = StructChunked::from_series(name, lower.len(), [&lower, &upper].into_iter())?;
    Ok(bounds.with_outer_validity(validity).into_series())
}
