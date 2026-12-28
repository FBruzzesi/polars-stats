use std::array;

use polars::prelude::arity::{binary_elementwise_values, unary_elementwise};
use polars::prelude::*;
use polars_core::runtime::RAYON;
use polars_core::utils::rayon::prelude::*;
use pyo3_polars::derive::polars_expr;
use serde::Deserialize;

use crate::distributions::{align_inputs, coerce_f64, coerce_i64, Rule};
use crate::maths::likelihood::{gamma_shape, inverse_digamma, BetaStatistics};
use crate::maths::stirling::scaled_ln_1p_mx;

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

/// `d - ln(1 + d)` from `d` and `1 + d`, which keeps the digits of `1 + d` near `0`.
///
/// A plugin, because it reads `d` once: on the streaming engine, two reads of a mean can differ in the last digit.
/// Both inputs are row-level: given a group's mean itself, polars would call the plugin once per group.
#[polars_expr(output_type=Float64)]
fn log_gap_term(inputs: &[Series]) -> PolarsResult<Series> {
    let inputs = align_inputs(inputs)?;
    let (deviations, ratios) = (coerce_f64(&inputs[0])?, coerce_f64(&inputs[1])?);
    let terms: Float64Chunked =
        binary_elementwise_values(&deviations, &ratios, |deviation, ratio| {
            scaled_ln_1p_mx(-1.0, deviation, || ratio.ln())
        });
    Ok(terms.into_series())
}

/// The likelihood equations that have no closed-form solution. Mirrored by `EquationFamily` in `_typing.py`.
#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "snake_case")]
enum EquationFamily {
    /// `shape` and `rate` from `mean(x)` and `ln(mean(x)) - mean(ln x)`.
    Gamma,
    /// `dof` from `mean(ln(x / 2))`.
    ChiSquared,
    /// `a` and `b` from the fields of [`BetaStatistics`], in order.
    Beta,
}

impl EquationFamily {
    /// One column per parameter, `NaN` where the statistics have no solution.
    fn solve(self, distribution: &str, statistics: &[Series]) -> PolarsResult<Vec<Series>> {
        match self {
            Self::Gamma => solve_groups(distribution, statistics, |[mean, log_gap]| {
                (is_positive(mean) && is_positive(log_gap)).then(|| {
                    let shape = gamma_shape(log_gap);
                    [shape, shape / mean]
                })
            }),
            Self::ChiSquared => solve_groups(distribution, statistics, |[mean_ln_half_x]| {
                mean_ln_half_x
                    .is_finite()
                    .then(|| [2.0 * inverse_digamma(mean_ln_half_x)])
            }),
            Self::Beta => solve_groups(
                distribution,
                statistics,
                |[mean, complement_mean, log_gap, complement_log_gap]| {
                    let statistics = BetaStatistics {
                        mean,
                        complement_mean,
                        log_gap,
                        complement_log_gap,
                    };
                    // Next to `1` the gap of `x` rounds to `0`, so only the spread is tested. Next to `0` the mean of
                    // `1 - x` rounds to `1`. A mean past `1` can hang `digamma_gap`.
                    let is_solvable = Rule::PositiveProbability.accepts(mean)
                        && Rule::PositiveProbability.accepts(complement_mean)
                        && is_positive(statistics.spread());
                    is_solvable.then(|| statistics.shapes())
                },
            ),
        }
    }
}

fn is_positive(statistic: f64) -> bool {
    Rule::Positive.accepts(statistic)
}

/// Below this many groups, handing the solves to the thread pool costs more than it saves.
const PARALLEL_SOLVE_MIN_GROUPS: usize = 1024;

/// One column per parameter. `solve` answers `None` where the statistics have no solution, which gives `NaN`, and `NaN`
/// where its iteration did not settle, which raises.
fn solve_groups<const STATISTICS: usize, const PARAMETERS: usize>(
    distribution: &str,
    statistics: &[Series],
    solve: impl Fn([f64; STATISTICS]) -> Option<[f64; PARAMETERS]> + Sync,
) -> PolarsResult<Vec<Series>> {
    let columns = statistics
        .iter()
        .map(|column| {
            let column = coerce_f64(column)?;
            Ok(column.iter().map(|x| x.unwrap_or(f64::NAN)).collect())
        })
        .collect::<PolarsResult<Vec<Vec<f64>>>>()?;

    let solve_group = |group: usize| {
        let statistics = array::from_fn(|i| columns[i][group]);
        let Some(parameters) = solve(statistics) else {
            return Ok([f64::NAN; PARAMETERS]);
        };
        polars_ensure!(
            !parameters.iter().any(|parameter| parameter.is_nan()),
            ComputeError:
            "{}.fit: the likelihood equations did not converge on the statistics {:?}. An unseeded random input can \
             cause this: give it a seed, or put it in a column first. Otherwise it is a bug in polars-stats: please \
             report it",
            distribution, statistics
        );
        Ok(parameters)
    };
    let groups = 0..statistics[0].len();
    let solutions: Vec<[f64; PARAMETERS]> = if groups.len() < PARALLEL_SOLVE_MIN_GROUPS {
        groups.map(solve_group).collect::<PolarsResult<_>>()?
    } else {
        RAYON.install(|| {
            groups
                .into_par_iter()
                .map(solve_group)
                .collect::<PolarsResult<_>>()
        })?
    };
    let parameters = (0..PARAMETERS).map(|i| {
        let values: Vec<f64> = solutions.iter().map(|solution| solution[i]).collect();
        Series::new(PlSmallStr::EMPTY, values)
    });
    Ok(parameters.collect())
}

/// Mirrored by `FitKwargs` in `_fit.py`.
#[derive(Deserialize)]
struct FitKwargs {
    distribution: String,
    /// Read as "every value must be {support}".
    support: String,
    strict: bool,
    /// `None` where the inputs are the estimates themselves.
    equations: Option<EquationFamily>,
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

/// One struct of parameters per group, from the inputs `(has_outside, has_nan, usable, *estimates)`, or the
/// statistics that `equations` reads in place of the estimates.
///
/// In order: a value outside the support raises, the equations are solved, a `NaN` makes the estimates `NaN`, and a
/// group that is not usable or has an estimate its rule refuses is null in every field, or raises under `strict`.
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

    let estimates = match kwargs.equations {
        Some(equations) => equations.solve(&kwargs.distribution, &inputs[3..])?,
        None => inputs[3..].to_vec(),
    };

    let nan = Series::new(PlSmallStr::EMPTY, [f64::NAN]);
    let mut has_estimate = inputs[2].bool()?.clone();
    let mut values = Vec::with_capacity(kwargs.parameters.len());
    for (parameter, input) in kwargs.parameters.iter().zip(&estimates) {
        values.push(match parameter.rule {
            Some(rule) => {
                let estimate = coerce_f64(input)?;
                let accepted =
                    unary_elementwise(&estimate, |value| value.map(|value| rule.accepts(value)));
                has_estimate = &has_estimate & &accepted;
                nan.zip_with(has_nan, &estimate.into_series())?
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
