use polars::prelude::arity::unary_elementwise;
use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use serde::Deserialize;

use crate::distributions::{align_inputs, coerce_f64, coerce_i64, Rule};

/// The input as `Float64` behind the dtype gate every plugin applies, for polars arithmetic on a raw column.
#[polars_expr(output_type=Float64)]
fn checked_f64(inputs: &[Series]) -> PolarsResult<Series> {
    Ok(coerce_f64(&inputs[0])?.into_series())
}

/// The integer counterpart of [`checked_f64`].
#[polars_expr(output_type=Int64)]
fn checked_i64(inputs: &[Series]) -> PolarsResult<Series> {
    Ok(coerce_i64(&inputs[0])?.into_series())
}

/// Mirrored by `FitKwargs` in `_fit.py`.
#[derive(Deserialize)]
struct FitKwargs {
    distribution: String,
    /// Read as "every value must be {support}".
    support: String,
    strict: bool,
    parameters: Vec<Parameter>,
}

#[derive(Deserialize)]
struct Parameter {
    name: String,
    /// `None` leaves the value as given: its dtype, and also beside a `NaN`.
    rule: Option<Rule>,
}

fn fit_struct_output(inputs: &[Field], kwargs: FitKwargs) -> PolarsResult<Field> {
    let fields = kwargs
        .parameters
        .iter()
        .zip(&inputs[3..])
        .map(|(parameter, input)| {
            let dtype = match parameter.rule {
                Some(_) => DataType::Float64,
                None => input.dtype().clone(),
            };
            Field::new(parameter.name.as_str().into(), dtype)
        })
        .collect();
    Ok(Field::new(
        inputs[0].name().clone(),
        DataType::Struct(fields),
    ))
}

/// One struct of parameters per group, from the inputs `(has_outside, has_nan, usable, *estimates)`.
///
/// In order: a value outside the support raises, a `NaN` makes the estimates `NaN`, and a group that is not usable or
/// has an estimate its rule refuses is null in every field, or raises under `strict`.
///
/// One plugin rather than a `when` per field, because polars can skip a check inside a `when` arm.
#[polars_expr(output_type_func_with_kwargs=fit_struct_output)]
fn fit_struct(inputs: &[Series], kwargs: FitKwargs) -> PolarsResult<Series> {
    let name = inputs[0].name().clone();
    let inputs = align_inputs(inputs)?;
    let (has_outside, has_nan) = (inputs[0].bool()?, inputs[1].bool()?);
    polars_ensure!(
        !has_outside.any(),
        ComputeError: "{}.fit: every value must be {}", kwargs.distribution, kwargs.support
    );

    let nan = Series::new(PlSmallStr::EMPTY, [f64::NAN]);
    let mut has_estimate = inputs[2].bool()?.clone();
    let mut values = Vec::with_capacity(kwargs.parameters.len());
    for (parameter, input) in kwargs.parameters.iter().zip(&inputs[3..]) {
        values.push(match parameter.rule {
            Some(rule) => {
                let estimates = coerce_f64(input)?;
                let accepted =
                    unary_elementwise(&estimates, |value| value.map(|value| rule.accepts(value)));
                has_estimate = &has_estimate & &accepted;
                nan.zip_with(has_nan, &estimates.into_series())?
            },
            None => input.clone(),
        });
    }
    let is_answered = &has_estimate.fill_null_with_values(false)? | has_nan;
    polars_ensure!(
        !kwargs.strict || is_answered.all(),
        ComputeError:
        "{}.fit: a group has no maximum-likelihood estimate, because it is empty or its values do not determine \
         valid parameters; strict=False answers null for it",
        kwargs.distribution
    );

    let fields = kwargs
        .parameters
        .iter()
        .zip(&values)
        .map(|(parameter, value)| {
            let null = Series::full_null(PlSmallStr::EMPTY, 1, value.dtype());
            let field = value.zip_with(&is_answered, &null)?;
            Ok(field.with_name(parameter.name.as_str().into()))
        })
        .collect::<PolarsResult<Vec<_>>>()?;
    Ok(StructChunked::from_series(name, is_answered.len(), fields.iter())?.into_series())
}
