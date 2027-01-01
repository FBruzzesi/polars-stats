use std::array;
use std::borrow::Cow;
use std::ops::Range;

use polars::prelude::arity::{binary_elementwise_values, unary_elementwise};
use polars::prelude::*;
use polars_core::runtime::RAYON;
use polars_core::utils::rayon::prelude::*;
use pyo3_polars::derive::polars_expr;
use serde::Deserialize;

use crate::distributions::binomial::coerce_n;
use crate::distributions::cauchy::CauchyParams;
use crate::distributions::gumbel::GumbelParams;
use crate::distributions::negative_binomial::NegativeBinomialParams;
use crate::distributions::students_t::StudentsTParams;
use crate::distributions::triangular::TriangularParams;
use crate::distributions::weibull::WeibullParams;
use crate::distributions::{
    align_inputs, coerce_f64, coerce_f64_owned, coerce_i64, ParamDomain, Rule, ScalarParams,
};
use crate::maths::likelihood::{beta_shape, gamma_shape, inverse_digamma, BetaStatistics};
use crate::maths::sample_likelihood::{self, Estimate, Unsettled};
use crate::maths::stirling::scaled_ln_1p_mx;

/// The input as `Float64` behind the dtype gate every plugin applies, for polars arithmetic on a raw column.
#[polars_expr(output_type=Float64)]
fn checked_f64(inputs: &[Series]) -> PolarsResult<Series> {
    Ok(coerce_f64_owned(&inputs[0])?.into_series())
}

/// The integer counterpart of [`checked_f64`].
#[polars_expr(output_type=Int64)]
fn checked_i64(inputs: &[Series]) -> PolarsResult<Series> {
    Ok(coerce_i64(&inputs[0])?.into_series())
}

/// The counterpart of [`checked_f64`] for the `n` of `Binomial`, with the messages of its constructor.
#[polars_expr(output_type=UInt64)]
fn checked_u64(inputs: &[Series]) -> PolarsResult<Series> {
    Ok(coerce_n(&inputs[0])?.into_series())
}

/// The `n` of each group of `Binomial.fit`, from its minimum and maximum there. Raises where they differ.
#[polars_expr(output_type=UInt64)]
fn constant_n(inputs: &[Series]) -> PolarsResult<Series> {
    let inputs = align_inputs(inputs)?;
    let (min, max) = (&inputs[0], &inputs[1]);
    if let Some(group) = min.u64()?.not_equal(max.u64()?).first_true_idx() {
        polars_bail!(
            ComputeError:
            "Binomial.fit: n must be constant within a group, and one group has both {} and {}",
            min.get(group)?, max.get(group)?
        );
    }
    Ok(max.clone())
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
    /// `shape` from `digamma(shape)`.
    Digamma,
    /// One shape from `mean(ln x)` and the other shape, or its mirror image from `mean(ln(1 - x))`.
    BetaShape,
}

impl EquationFamily {
    /// One column per parameter that is not fixed, `NaN` where the statistics have no solution.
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
            Self::Digamma => solve_groups(distribution, statistics, |[digamma]| {
                digamma.is_finite().then(|| [inverse_digamma(digamma)])
            }),
            Self::BetaShape => solve_groups(distribution, statistics, |[mean_ln, other_shape]| {
                is_positive(-mean_ln).then(|| [beta_shape(-mean_ln, other_shape)])
            }),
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

fn outside_support(distribution: &str, support: &str) -> PolarsError {
    polars_err!(ComputeError: "{}.fit: every value must be {}", distribution, support)
}

fn no_estimate(distribution: &str) -> PolarsError {
    polars_err!(
        ComputeError:
        "{}.fit: a group has no maximum-likelihood estimate, because it is empty or its values do not determine \
         valid parameters; strict=False answers null for it",
        distribution
    )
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
    /// Set where the equations do not solve for this parameter.
    fixed: Option<f64>,
}

fn fit_struct_output(inputs: &[Field], kwargs: FitKwargs) -> PolarsResult<Field> {
    let fields = kwargs
        .parameters
        .iter()
        .enumerate()
        .map(|(i, parameter)| {
            let dtype = match (parameter.rule, kwargs.equations) {
                (None, None) => inputs[3 + i].dtype().clone(),
                _ => DataType::Float64,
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
    if has_outside.any() {
        return Err(outside_support(&kwargs.distribution, &kwargs.support));
    }

    let estimates = match kwargs.equations {
        Some(equations) => {
            let mut solved = equations
                .solve(&kwargs.distribution, &inputs[3..])?
                .into_iter();
            let groups = has_nan.len();
            kwargs
                .parameters
                .iter()
                .map(|parameter| match parameter.fixed {
                    Some(fixed) => Series::new(PlSmallStr::EMPTY, vec![fixed; groups]),
                    None => solved
                        .next()
                        .expect("a solve has one column per parameter that is not fixed"),
                })
                .collect()
        },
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
    if kwargs.strict && !is_answered.all() {
        return Err(no_estimate(&kwargs.distribution));
    }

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

/// The distributions whose likelihood reads the whole sample at every step of its solve, by their `_distribution_name`.
#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "lowercase")]
enum SampleFamily {
    Cauchy,
    Gumbel,
    NegativeBinomial,
    StudentsT,
    Triangular,
    Weibull,
}

/// From the sample and one entry per parameter, `None` where it is estimated, to all the parameters in the order of the
/// constructor. `None` where the sample has no estimate.
type Solve = fn(&[f64], &[Option<f64>]) -> Result<Option<Vec<f64>>, Unsettled>;

/// How [`fit_sample`] reads a sample of one distribution.
struct SampleEstimator {
    distribution: &'static str,
    /// Read as "every value must be {support}".
    support: &'static str,
    is_in_support: fn(&[f64]) -> bool,
    parameters: &'static [ParamDomain],
    solve: Solve,
}

/// An estimate as the [`Solve`] type has it, whatever its number of parameters.
fn into_vec<const N: usize>(estimate: Estimate<N>) -> Result<Option<Vec<f64>>, Unsettled> {
    Ok(estimate?.map(Vec::from))
}

/// The panic of a solve on a combination of fixed parameters that has none.
const UNSUPPORTED_COMBINATION: &str =
    "`fit` in Python refuses this combination of fixed parameters";

impl SampleFamily {
    fn estimator(self) -> SampleEstimator {
        match self {
            Self::Cauchy => SampleEstimator {
                distribution: "Cauchy",
                support: "finite",
                is_in_support: |sample| all_or_nan(sample, f64::is_finite),
                parameters: &CauchyParams::DOMAINS,
                solve: |sample, fixed| match *fixed {
                    [None, None] => into_vec(sample_likelihood::cauchy(sample)),
                    [Some(loc), None] => into_vec(sample_likelihood::cauchy_at_loc(sample, loc)),
                    _ => unreachable!("{UNSUPPORTED_COMBINATION}"),
                },
            },
            Self::Gumbel => SampleEstimator {
                distribution: "Gumbel",
                support: "finite",
                is_in_support: |sample| all_or_nan(sample, f64::is_finite),
                parameters: &GumbelParams::DOMAINS,
                solve: |sample, fixed| match *fixed {
                    [None, None] => into_vec(sample_likelihood::gumbel(sample)),
                    [Some(loc), None] => into_vec(sample_likelihood::gumbel_at_loc(sample, loc)),
                    _ => unreachable!("{UNSUPPORTED_COMBINATION}"),
                },
            },
            Self::NegativeBinomial => SampleEstimator {
                distribution: "NegativeBinomial",
                support: "an integer >= 0",
                is_in_support: |sample| {
                    all_or_nan(sample, |x| x.is_finite() & (x >= 0.0) & (x == x.floor()))
                },
                parameters: &NegativeBinomialParams::DOMAINS,
                solve: |sample, fixed| match *fixed {
                    [None, None] => into_vec(sample_likelihood::negative_binomial(sample)),
                    [None, Some(p)] => {
                        into_vec(sample_likelihood::negative_binomial_at_p(sample, p))
                    },
                    _ => unreachable!("{UNSUPPORTED_COMBINATION}"),
                },
            },
            Self::StudentsT => SampleEstimator {
                distribution: "StudentsT",
                support: "finite",
                is_in_support: |sample| all_or_nan(sample, f64::is_finite),
                parameters: &StudentsTParams::DOMAINS,
                solve: |sample, fixed| match *fixed {
                    [None, None, None] => into_vec(sample_likelihood::students_t(sample)),
                    [Some(dof), None, None] => {
                        into_vec(sample_likelihood::students_t_at_dof(sample, dof))
                    },
                    [Some(dof), Some(loc), None] => into_vec(
                        sample_likelihood::students_t_at_dof_and_loc(sample, dof, loc),
                    ),
                    _ => unreachable!("{UNSUPPORTED_COMBINATION}"),
                },
            },
            Self::Triangular => SampleEstimator {
                distribution: "Triangular",
                support: "finite",
                is_in_support: |sample| all_or_nan(sample, f64::is_finite),
                parameters: &TriangularParams::DOMAINS,
                solve: |sample, _| into_vec(sample_likelihood::triangular(sample)),
            },
            Self::Weibull => SampleEstimator {
                distribution: "Weibull",
                support: "non-negative and finite",
                is_in_support: |sample| all_or_nan(sample, |x| x.is_finite() & (x >= 0.0)),
                parameters: &WeibullParams::DOMAINS,
                solve: |sample, fixed| match *fixed {
                    [None, None] => into_vec(sample_likelihood::weibull(sample)),
                    [None, Some(scale)] => {
                        into_vec(sample_likelihood::weibull_at_scale(sample, scale))
                    },
                    _ => unreachable!("{UNSUPPORTED_COMBINATION}"),
                },
            },
        }
    }
}

/// Without an early return, so that it vectorises.
fn all(sample: &[f64], accepts: impl Fn(f64) -> bool) -> bool {
    sample.iter().fold(true, |all, &x| all & accepts(x))
}

fn all_or_nan(sample: &[f64], accepts: impl Fn(f64) -> bool) -> bool {
    all(sample, |x| x.is_nan() | accepts(x))
}

impl SampleEstimator {
    /// The estimates from the values of one group without its nulls, `None` where it has none.
    fn estimates(&self, sample: &[f64], fixed: &[Option<f64>]) -> PolarsResult<Option<Vec<f64>>> {
        if !(self.is_in_support)(sample) {
            return Err(outside_support(self.distribution, self.support));
        }
        if !all(sample, |x| !x.is_nan()) {
            let parameters = fixed.iter().map(|value| value.unwrap_or(f64::NAN));
            return Ok(Some(parameters.collect()));
        }
        if sample.is_empty() {
            return Ok(None);
        }
        let estimates = (self.solve)(sample, fixed).map_err(|Unsettled| {
            polars_err!(
                ComputeError:
                "{}.fit: the solve did not converge on a group of {} values. Clusters of values very far apart next \
                 to their own spread can cause this; if the group has none, please report it as a bug in polars-stats",
                self.distribution, sample.len()
            )
        })?;
        Ok(estimates.filter(|estimates| {
            self.parameters
                .iter()
                .zip(estimates)
                .all(|(parameter, &estimate)| parameter.rule.accepts(estimate))
        }))
    }
}

/// Mirrored by `FitSampleKwargs` in `_fit.py`.
#[derive(Deserialize)]
struct FitSampleKwargs {
    distribution: SampleFamily,
    strict: bool,
    /// One per parameter, `None` where it is estimated.
    fixed: Vec<Option<f64>>,
}

fn fit_sample_output(inputs: &[Field], kwargs: FitSampleKwargs) -> PolarsResult<Field> {
    let parameters = kwargs.distribution.estimator().parameters;
    let fields = parameters
        .iter()
        .map(|parameter| Field::new(parameter.name.into(), DataType::Float64))
        .collect();
    Ok(Field::new(
        inputs[0].name().clone(),
        DataType::Struct(fields),
    ))
}

/// The struct of parameters of one group, from its values as `Float64`. It applies the rules of [`fit_struct`], in the
/// same order.
///
/// It aggregates: polars calls it once per group. Up to polars 1.24, a list of the values into an elementwise plugin
/// raises under `over` and has the wrong dtype under `agg`. The second input is not read: with one input alone, the
/// in-memory engine also calls the plugin on an empty series for an `agg` with no groups, which raises under `strict`.
#[polars_expr(output_type_func_with_kwargs=fit_sample_output)]
fn fit_sample(inputs: &[Series], kwargs: FitSampleKwargs) -> PolarsResult<Series> {
    let estimator = kwargs.distribution.estimator();
    let values = inputs[0].f64()?;
    // `cont_slice` refuses a column with nulls or with several chunks.
    let sample: Cow<[f64]> = values.cont_slice().map_or_else(
        |_| Cow::Owned(values.iter().flatten().collect()),
        Cow::Borrowed,
    );
    let estimates = estimator.estimates(&sample, &kwargs.fixed)?;
    if kwargs.strict && estimates.is_none() {
        return Err(no_estimate(estimator.distribution));
    }
    let fields: Vec<Series> = estimator
        .parameters
        .iter()
        .enumerate()
        .map(|(i, parameter)| {
            let value = estimates.as_ref().map(|estimates| estimates[i]);
            Series::new(parameter.name.into(), [value])
        })
        .collect();
    Ok(StructChunked::from_series(inputs[0].name().clone(), 1, fields.iter())?.into_series())
}

const N_OBS: &str = "n_obs";
const LOG_LIKELIHOOD: &str = "log_likelihood";

/// The fields of the fitted struct, then `n_obs` and `log_likelihood`.
pub(crate) fn fit_diagnostics_output(inputs: &[Field]) -> PolarsResult<Field> {
    let DataType::Struct(parameters) = inputs[1].dtype() else {
        polars_bail!(ComputeError: "expected the struct of a fit, got {}", inputs[1].dtype());
    };
    let mut fields = parameters.clone();
    fields.push(Field::new(N_OBS.into(), DataType::UInt32));
    fields.push(Field::new(LOG_LIKELIHOOD.into(), DataType::Float64));
    Ok(Field::new(
        inputs[0].name().clone(),
        DataType::Struct(fields),
    ))
}

/// How many log densities are worth one task of the thread pool.
const VALUES_PER_TASK: usize = 16_384;

/// The sum adds up blocks of this many values, which bounds the rounding error of a large one.
const VALUES_PER_BLOCK: usize = 128;

/// The inputs `(samples, fit)` of a `<name>_fit_diagnostics` plugin.
///
/// `samples` holds one list per group, or the values of a single group where `_with_diagnostics` in `_fit.py` cannot
/// build that list.
pub(crate) struct FittedGroups {
    name: PlSmallStr,
    /// The samples end to end, with their nulls.
    values: Series,
    /// Where each sample is in `values`.
    ranges: Vec<Range<usize>>,
    /// One column per parameter, one row per group.
    parameters: Vec<Series>,
}

impl FittedGroups {
    pub(crate) fn new(inputs: &[Series]) -> PolarsResult<Self> {
        let samples = match inputs[0].dtype() {
            DataType::List(_) => inputs[0].clone(),
            _ => inputs[0].implode()?.into_series(),
        };
        let inputs = [samples, inputs[1].clone()];
        let inputs = align_inputs(&inputs)?;
        let samples = inputs[0].list()?.rechunk();
        let offsets = samples.downcast_as_array().offsets();
        Ok(Self {
            name: inputs[0].name().clone(),
            values: samples.get_inner().rechunk(),
            ranges: offsets
                .windows(2)
                .map(|ends| ends[0] as usize..ends[1] as usize)
                .collect(),
            parameters: inputs[1].struct_()?.fields_as_series(),
        })
    }

    pub(crate) fn parameter(&self, index: usize) -> &Series {
        &self.parameters[index]
    }

    /// The fitted structs with `n_obs` and `log_likelihood` added.
    ///
    /// `build` gives the distribution of a group, `None` where it has no estimate. It never sees a `NaN` estimate.
    pub(crate) fn with_diagnostics<T, Distribution>(
        &self,
        build: impl Fn(usize) -> Option<Distribution> + Sync,
        ln_density: impl Fn(&Distribution, T::Native) -> Option<f64> + Sync,
    ) -> PolarsResult<Series>
    where
        T: PolarsNumericType,
    {
        let values = self.values.unpack::<T>()?.downcast_as_array();
        let validity = values.validity().filter(|valid| valid.unset_bits() > 0);
        let values = values.values().as_slice();
        let valid_indices = |range: Range<usize>| {
            range.filter(|&i| validity.is_none_or(|validity| validity.get_bit(i)))
        };
        let float_parameters: Vec<&Float64Chunked> = self
            .parameters
            .iter()
            .filter_map(|parameter| parameter.f64().ok())
            .collect();
        let has_nan_estimate = |group: usize| {
            float_parameters
                .iter()
                .any(|parameter| parameter.get(group).is_some_and(f64::is_nan))
        };

        let partial_sum = |group: usize, part: Range<usize>| -> Option<f64> {
            let distribution = build(group)?;
            let blocks = part.clone().step_by(VALUES_PER_BLOCK).map(|start| {
                valid_indices(start..part.end.min(start + VALUES_PER_BLOCK))
                    .map(|i| ln_density(&distribution, values[i]).unwrap_or(f64::NAN))
                    .sum::<f64>()
            });
            Some(blocks.sum())
        };
        let log_likelihood = |group: usize| -> Option<f64> {
            if has_nan_estimate(group) {
                return Some(f64::NAN);
            }
            let sample = self.ranges[group].clone();
            if sample.len() <= VALUES_PER_TASK {
                return partial_sum(group, sample);
            }
            // Collected first, because rayon would add the parts in an order that varies from call to call.
            let partial_sums: Option<Vec<f64>> = sample
                .clone()
                .into_par_iter()
                .step_by(VALUES_PER_TASK)
                .map(|start| partial_sum(group, start..sample.end.min(start + VALUES_PER_TASK)))
                .collect();
            Some(partial_sums?.iter().sum())
        };
        let groups = 0..self.ranges.len();
        let log_likelihoods: Vec<Option<f64>> = if values.len() <= VALUES_PER_TASK {
            groups.map(log_likelihood).collect()
        } else {
            RAYON.install(|| groups.into_par_iter().map(log_likelihood).collect())
        };
        let n_obs: Vec<u32> = self
            .ranges
            .iter()
            .map(|sample| {
                let nulls = validity.map_or(0, |validity| {
                    validity.null_count_range(sample.start, sample.len())
                });
                (sample.len() - nulls) as u32
            })
            .collect();

        let mut fields = self.parameters.clone();
        fields.push(Series::new(N_OBS.into(), n_obs));
        fields.push(Series::new(LOG_LIKELIHOOD.into(), log_likelihoods));
        let structs =
            StructChunked::from_series(self.name.clone(), self.ranges.len(), fields.iter())?;
        Ok(structs.into_series())
    }
}

/// The `<name>_fit_diagnostics` plugin of a distribution whose parameters are all floats.
///
/// `build` and `ln_density` are the two functions that its `<name>_ln_pdf` or `<name>_ln_pmf` plugin gives its driver.
pub(crate) fn fit_diagnostics<const PARAMETERS: usize, Distribution>(
    inputs: &[Series],
    build: impl Fn([f64; PARAMETERS]) -> Distribution + Sync,
    ln_density: impl Fn(&Distribution, f64) -> Option<f64> + Sync,
) -> PolarsResult<Series> {
    let groups = FittedGroups::new(inputs)?;
    let columns = (0..PARAMETERS)
        .map(|index| groups.parameter(index).f64())
        .collect::<PolarsResult<Vec<_>>>()?;
    groups.with_diagnostics::<Float64Type, _>(
        |group| {
            let mut parameters = [0.0; PARAMETERS];
            for (parameter, column) in parameters.iter_mut().zip(&columns) {
                *parameter = column.get(group)?;
            }
            Some(build(parameters))
        },
        ln_density,
    )
}
