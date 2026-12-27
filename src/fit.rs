use polars::prelude::arity::unary_elementwise;
use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use serde::Deserialize;

use crate::distributions::{align_inputs, coerce_f64, Rule};

/// The input as `Float64` behind the dtype gate every plugin applies, for polars arithmetic on a raw column.
#[polars_expr(output_type=Float64)]
fn checked_f64(inputs: &[Series]) -> PolarsResult<Series> {
    Ok(coerce_f64(&inputs[0])?.into_series())
}

#[derive(Deserialize)]
struct FitKwargs {
    distribution: String,
    /// Read as "every value must be {support}".
    support: String,
    strict: bool,
    /// Each parameter's name and, for an estimate, the rule its constructor applies. One without a rule keeps its
    /// dtype, and its value beside a `NaN`.
    parameters: Vec<(String, Option<Rule>)>,
}

fn fit_struct_output(fields: &[Field], kwargs: FitKwargs) -> PolarsResult<Field> {
    let parameters = kwargs.parameters.iter().zip(&fields[3..]);
    let parameters = parameters.map(|((name, rule), field)| {
        let dtype = rule.map_or_else(|| field.dtype().clone(), |_| DataType::Float64);
        Field::new(name.into(), dtype)
    });
    Ok(Field::new(
        fields[0].name().clone(),
        DataType::Struct(parameters.collect()),
    ))
}

/// One struct of parameters per group, from the inputs `(outside, has_nan, usable, *parameters)`.
///
/// In order: a group with a value outside the support raises, one with a `NaN` has `NaN` estimates, and one that is
/// not usable, or with an estimate its rule refuses, is null in every field or raises under `strict`.
///
/// One plugin rather than a `when` per field: polars can skip a check inside a `when` arm, and it evaluates an
/// aggregate again at each mention.
#[polars_expr(output_type_func_with_kwargs=fit_struct_output)]
fn fit_struct(inputs: &[Series], kwargs: FitKwargs) -> PolarsResult<Series> {
    let name = inputs[0].name().clone();
    let inputs = align_inputs(inputs)?;
    let (outside, has_nan) = (inputs[0].bool()?, inputs[1].bool()?);
    let columns = &inputs[3..];
    polars_ensure!(
        !outside.any(),
        ComputeError: "{}.fit: every value must be {}", kwargs.distribution, kwargs.support
    );

    let mut fitted = inputs[2].bool()?.clone();
    for ((_, rule), column) in kwargs.parameters.iter().zip(columns) {
        if let Some(rule) = rule {
            let accepted = unary_elementwise(&coerce_f64(column)?, |x| x.map(|x| rule.accepts(x)));
            fitted = &fitted & &accepted;
        }
    }
    let fitted = fitted.fill_null_with_values(false)?;
    let answered = &fitted | has_nan;
    polars_ensure!(
        !kwargs.strict || answered.all(),
        ComputeError:
        "{}.fit: a group has no maximum-likelihood estimate, because it is empty or its values do not determine \
         valid parameters; strict=False answers null for it",
        kwargs.distribution
    );

    let fields = kwargs.parameters.iter().zip(columns);
    let fields = fields.map(|((name, rule), column)| {
        let column = if rule.is_some() {
            let nan = Series::new(PlSmallStr::EMPTY, [f64::NAN]);
            nan.zip_with(has_nan, &coerce_f64(column)?.into_series())?
        } else {
            column.clone()
        };
        let null = Series::full_null(PlSmallStr::EMPTY, 1, column.dtype());
        Ok(column.zip_with(&answered, &null)?.with_name(name.into()))
    });
    let fields = fields.collect::<PolarsResult<Vec<_>>>()?;
    Ok(StructChunked::from_series(name, answered.len(), fields.iter())?.into_series())
}
