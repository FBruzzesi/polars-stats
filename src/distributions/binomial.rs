//! The tails and quantiles of `Binomial(n, p)` read the incomplete beta at `x = p`: `P(X > k) = I_p(k + 1, n - k)`
//! and `P(X <= k)` is its complement. The textbook cdf `I_{1-p}(n - k, k + 1)` rounds `1 - p` to `1` at a tiny `p` and
//! loses the whole upper tail. The mass is Loader's saddle-point form.

use polars::prelude::*;
use pyo3_polars::derive::polars_expr;
use rand::distr::Distribution as RandDistribution;
use rand_distr::Binomial as BinomialSampler;

use crate::distributions::tail_methods::{
    discrete_cdf, discrete_isf, discrete_ln_cdf, discrete_ln_pmf, discrete_ln_sf, discrete_pmf,
    discrete_ppf, discrete_sf, entropy_from_the_mode, DiscreteTails,
};
use crate::distributions::{
    coerce_f64, param_keyed, validated_pair, value_keyed_scalar, value_keyed_ternary, ParamDomain,
};
use crate::fit::{fit_diagnostics_output, FittedGroups};
use crate::maths::elementary::{ln_quotient, polynomial};
use crate::maths::incomplete_beta::{ln_complements, IncompleteBeta};
use crate::maths::stirling::{
    scaled_ln_1p_mx, stirling_remainder, LN_2PI, LN_2PI_E, STIRLING_FROM,
};
use crate::maths::tails::{discrete_quantile, Tail, Tails};
use crate::rng::{
    sample_by_index, sample_per_row_ternary, samples_by_index, samples_per_row_ternary,
    samples_u64_output, SampleKwargs, SampleScalarKwargs, SamplesKwargs, SamplesScalarKwargs,
};

/// `n` has no rule of its own beyond the `u64` [`coerce_n`] makes it.
const P: ParamDomain = ParamDomain::probability("p");

fn check_params(_n: &UInt64Chunked, p: &Float64Chunked) -> PolarsResult<()> {
    P.check_column(p)
}

/// `n` stays a `u64` so `n - k` is exact past `2^53`.
struct Binomial {
    n: u64,
    p: f64,
    q: f64,
}

impl Binomial {
    fn new(n: u64, p: f64) -> Self {
        Self { n, p, q: 1.0 - p }
    }
}

/// [`stirling_remainder`] at `1, 2, ..., 9`, below the reach of its series.
const SMALL_COUNT_REMAINDERS: [f64; 9] = [
    0.08106146679532726,
    0.0413406959554093,
    0.02767792568499834,
    0.020790672103765093,
    0.016644691189821193,
    0.013876128823070748,
    0.01189670994589177,
    0.010411265261972096,
    0.009255462182712733,
];

fn stirling_remainder_of_count(count: u64) -> f64 {
    let z = count as f64;
    if z < STIRLING_FROM {
        SMALL_COUNT_REMAINDERS[count as usize - 1]
    } else {
        stirling_remainder(z)
    }
}

/// `count` as two floats that sum to it exactly: its top 53 bits and the rest, `0` up to `2^53`.
fn split_count(count: u64) -> (f64, f64) {
    let low_bits = (u64::BITS - count.leading_zeros()).saturating_sub(f64::MANTISSA_DIGITS);
    let low = count & ((1 << low_bits) - 1);
    ((count - low) as f64, low as f64)
}

impl DiscreteTails for Binomial {
    /// `P(X <= k)`, the complement of `P(X > k) = I_p(k + 1, n - k)`.
    const CDF: Tail = Tail::Upper;

    /// `None` from `k = n` up, where the whole mass is at or below `k`.
    fn tails_at(&self, k: f64) -> Option<Tails> {
        let k = k.floor() as u64;
        (k < self.n)
            .then(|| IncompleteBeta::new((k + 1) as f64, (self.n - k) as f64).tails(self.p, self.q))
    }

    /// `ln(C(n, k) p^k q^(n - k))`. Inside the support, Stirling's formula for each factorial with its `n ln n`-sized
    /// terms cancelled: `ln(n / (2 pi k (n - k))) / 2`, the three remainders, less half the Poisson deviances (Loader's
    /// `bd0`) of `k` from `n p` and of `n - k` from `n q`, each `-count (ln(1 + s) - s)` for `s = (mean - count) /
    /// count`. At either end the one power left, with `0 ln 0 = 0` at `p = 0` and `p = 1`.
    // TODO(FBruzzesi): Replace with statrs' `ln_pmf` once a release has the same saddle-point form,
    // https://github.com/statrs-dev/statrs/pull/418, and it passes the precision tests. `split_count` and
    // `stirling_remainder_of_count` then go too.
    fn ln_mass(&self, k: f64) -> f64 {
        let k = k as u64;
        if k > self.n {
            return f64::NEG_INFINITY;
        }
        let failures = self.n - k;
        if k == 0 || failures == 0 {
            let ln_power = |count: u64, ln_base: f64| {
                if count == 0 {
                    0.0
                } else {
                    count as f64 * ln_base
                }
            };
            let (ln_p, ln_q) = ln_complements(self.p, self.q);
            return ln_power(k, ln_p) + ln_power(failures, ln_q);
        }
        let remainders = stirling_remainder_of_count(self.n)
            - stirling_remainder_of_count(k)
            - stirling_remainder_of_count(failures);
        let (n, p, q) = (self.n as f64, self.p, self.q);
        // `n p - k`, by `fma` off the smaller of `p` and `q`, which is exact, and with `n` and `n - k` split where a
        // float would round them: off the mean the deviances are steep in it.
        let (n_high, n_low) = split_count(self.n);
        let excess = if p <= q {
            n_high.mul_add(p, -(k as f64)) + n_low * p
        } else {
            let (failures_high, failures_low) = split_count(failures);
            -(n_high.mul_add(q, -failures_high) + n_low.mul_add(q, -failures_low))
        };
        let (k, failures) = (k as f64, failures as f64);
        0.5 * ((n / (k * failures)).ln() - LN_2PI)
            + remainders
            + scaled_ln_1p_mx(k, excess / k, || ln_quotient(n * p, k))
            + scaled_ln_1p_mx(failures, -excess / failures, || {
                ln_quotient(n * q, failures)
            })
    }

    /// Seeded at the continuity-corrected Cornish-Fisher estimate `mean + sd (z + skew (z^2 - 1) / 6) - 1/2`, whose
    /// `sd skew` is `1 - 2p`. The search can end past `n`: at `+inf`, or at the next float where `n` itself rounds
    /// down. It is cut to `n` by comparison because `f64::min` would also turn a `NaN` tail into `n`.
    fn quantile(&self, tail: Tail, level: f64) -> f64 {
        let (n, p, q) = (self.n as f64, self.p, self.q);
        let k = discrete_quantile(
            |k| self.tails_at(k),
            Self::CDF,
            tail,
            level,
            |z| n * p + (n * p * q).sqrt() * z + (1.0 - 2.0 * p) * (z * z - 1.0) / 6.0 - 0.5,
        );
        if k > n {
            n
        } else {
            k
        }
    }
}

/// The samplers draw from `rand_distr::Binomial`, `O(1)`-amortised (inversion for small `n p`, BTPE
/// otherwise), where `statrs`' draw is one uniform per trial. Both accept the same parameter set.
fn build_sampler(n: u64, p: f64) -> PolarsResult<BinomialSampler> {
    BinomialSampler::new(n, p).map_err(|e| {
        PolarsError::InvalidOperation(format!("p must be in [0, 1], got {p}: {e}").into())
    })
}

/// An `n` column as the `UInt64` both distribution types take. A float dtype is refused rather than
/// cast, since a cast would truncate `2.7` to `2` while the Python closed-form moments keep `2.7`;
/// the strict cast reports a negative `n`, where the default cast would null the row. Widening to
/// `UInt64` rather than `Int64` keeps the whole `u64` range reachable.
///
/// A `Null`-dtype column widens to all-null so null-in-null-out holds; the dtype gate stays
/// column-level, so a float column is refused even when every value in it is null.
pub(crate) fn coerce_n(n: &Series) -> PolarsResult<UInt64Chunked> {
    let dtype = n.dtype();
    if dtype == &DataType::Null {
        return Ok(n.cast(&DataType::UInt64)?.u64()?.clone());
    }
    if !dtype.is_integer() {
        let msg = format!(
            "n must be an integer column, got {dtype}: cast it explicitly, e.g. \
             `pl.col(\"n\").cast(pl.Int64)`. n counts trials, so casting it here would silently \
             truncate a fractional value"
        );
        return Err(PolarsError::InvalidOperation(msg.into()));
    }
    let widened = n.strict_cast(&DataType::UInt64).map_err(|e| {
        PolarsError::InvalidOperation(format!("n must be a non-negative integer: {e}").into())
    })?;
    Ok(widened.u64()?.clone())
}

/// Constant parameters, deserialised once per call. The value-keyed `_scalar` twins derive a [`Binomial`] from them
/// and the samplers build theirs through [`Self::build_sampler`]; neither can rebuild per row. Swapping `(n, p)` is a
/// compile error.
#[derive(serde::Deserialize)]
struct BinomialParams {
    n: u64,
    p: f64,
}

impl BinomialParams {
    fn build_sampler(&self) -> PolarsResult<BinomialSampler> {
        P.check(self.p)?;
        build_sampler(self.n, self.p)
    }

    fn value_keyed<Body>(&self, value: &Series, body: Body) -> PolarsResult<Series>
    where
        Body: Fn(&Binomial, f64) -> Option<f64>,
    {
        P.check(self.p)?;
        value_keyed_scalar(value, &Binomial::new(self.n, self.p), body)
    }
}

fn value_keyed<Body>(inputs: &[Series], body: Body) -> PolarsResult<Series>
where
    Body: Fn(&Binomial, f64) -> Option<f64>,
{
    value_keyed_ternary(
        inputs,
        coerce_n,
        coerce_f64,
        check_params,
        |n, p| Ok(Binomial::new(n, p)),
        body,
    )
}

#[inline]
fn draw(dist: &BinomialSampler, rng: &mut impl rand::Rng) -> u64 {
    dist.sample(rng)
}

#[polars_expr(output_type=UInt64)]
fn binomial_sample(inputs: &[Series], kwargs: SampleKwargs) -> PolarsResult<Series> {
    sample_per_row_ternary(
        inputs,
        kwargs,
        coerce_n,
        coerce_f64,
        check_params,
        build_sampler,
        draw,
    )
}

#[polars_expr(output_type=UInt64)]
fn binomial_sample_scalar(
    inputs: &[Series],
    kwargs: SampleScalarKwargs<BinomialParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build_sampler()?;
    sample_by_index(&inputs[0], kwargs.seed, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_u64_output)]
fn binomial_samples_scalar(
    inputs: &[Series],
    kwargs: SamplesScalarKwargs<BinomialParams>,
) -> PolarsResult<Series> {
    let dist = kwargs.params.build_sampler()?;
    samples_by_index(&inputs[0], kwargs.seed, kwargs.size, |rng| draw(&dist, rng))
}

#[polars_expr(output_type_func_with_kwargs=samples_u64_output)]
fn binomial_samples(inputs: &[Series], kwargs: SamplesKwargs) -> PolarsResult<Series> {
    samples_per_row_ternary(
        inputs,
        kwargs,
        coerce_n,
        coerce_f64,
        check_params,
        build_sampler,
        draw,
    )
}

#[polars_expr(output_type=Float64)]
fn binomial_pmf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, discrete_pmf)
}

#[polars_expr(output_type=Float64)]
fn binomial_ln_pmf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, discrete_ln_pmf)
}

#[polars_expr(output_type_func=fit_diagnostics_output)]
fn binomial_fit_diagnostics(inputs: &[Series]) -> PolarsResult<Series> {
    let groups = FittedGroups::new(inputs)?;
    let (n, p) = (groups.parameter(0).u64()?, groups.parameter(1).f64()?);
    groups.with_diagnostics::<Float64Type, _>(
        |group| Some(Binomial::new(n.get(group)?, p.get(group)?)),
        discrete_ln_pmf,
    )
}

#[polars_expr(output_type=Float64)]
fn binomial_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, discrete_cdf)
}

#[polars_expr(output_type=Float64)]
fn binomial_ln_cdf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, discrete_ln_cdf)
}

#[polars_expr(output_type=Float64)]
fn binomial_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, discrete_sf)
}

#[polars_expr(output_type=Float64)]
fn binomial_ln_sf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, discrete_ln_sf)
}

#[polars_expr(output_type=Float64)]
fn binomial_ppf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, discrete_ppf)
}

#[polars_expr(output_type=Float64)]
fn binomial_isf(inputs: &[Series]) -> PolarsResult<Series> {
    value_keyed(inputs, discrete_isf)
}

#[polars_expr(output_type=Float64)]
fn binomial_pmf_scalar(inputs: &[Series], kwargs: BinomialParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], discrete_pmf)
}

#[polars_expr(output_type=Float64)]
fn binomial_ln_pmf_scalar(inputs: &[Series], kwargs: BinomialParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], discrete_ln_pmf)
}

#[polars_expr(output_type=Float64)]
fn binomial_cdf_scalar(inputs: &[Series], kwargs: BinomialParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], discrete_cdf)
}

#[polars_expr(output_type=Float64)]
fn binomial_ln_cdf_scalar(inputs: &[Series], kwargs: BinomialParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], discrete_ln_cdf)
}

#[polars_expr(output_type=Float64)]
fn binomial_sf_scalar(inputs: &[Series], kwargs: BinomialParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], discrete_sf)
}

#[polars_expr(output_type=Float64)]
fn binomial_ln_sf_scalar(inputs: &[Series], kwargs: BinomialParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], discrete_ln_sf)
}

#[polars_expr(output_type=Float64)]
fn binomial_ppf_scalar(inputs: &[Series], kwargs: BinomialParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], discrete_ppf)
}

#[polars_expr(output_type=Float64)]
fn binomial_isf_scalar(inputs: &[Series], kwargs: BinomialParams) -> PolarsResult<Series> {
    kwargs.value_keyed(&inputs[0], discrete_isf)
}

#[polars_expr(output_type=Float64)]
fn binomial_params(inputs: &[Series]) -> PolarsResult<Series> {
    validated_pair(inputs, coerce_n, check_params)
}

/// From this variance `v = n p q` the entropy is its asymptotic series, truncated `7e-17` relative here and falling as
/// `v^-5`; below it the support sum, whose length grows as `sqrt(v)`.
const ENTROPY_SERIES_FROM: f64 = 1e3;

/// The coefficients `c_j` of `v^-j`, `j = 1..=4`, the asymptotic series adds to `ln(2 pi e v) / 2`, each a polynomial
/// in `p q`, lowest power first: Stirling's series of `ln X!` and `ln (n - X)!` expanded about `n p` and `n q` and
/// averaged over the binomial central moments. At `p q = 0` they are `Poisson`'s, negated.
const ENTROPY_SERIES: [&[f64]; 4] = [
    &[-1.0 / 12.0, 1.0 / 3.0],
    &[-1.0 / 24.0, 1.0 / 6.0, -1.0 / 12.0],
    &[-19.0 / 360.0, 17.0 / 60.0, -1.0 / 3.0, 1.0 / 90.0],
    &[
        -9.0 / 80.0,
        23.0 / 30.0,
        -22.0 / 15.0,
        2.0 / 3.0,
        1.0 / 120.0,
    ],
];

/// Shannon entropy (nats), the same for `p` and `1 - p`, so read at the smaller: `1 - p` is exact from `p = 1 / 2` up.
/// A point mass is `0`, where the sum's first term would be `0 * -inf`.
fn entropy(n: u64, p: f64) -> f64 {
    let p = p.min(1.0 - p);
    if n == 0 || p == 0.0 {
        return 0.0;
    }
    let binomial = Binomial::new(n, p);
    let n = n as f64;
    let bernoulli_variance = p * binomial.q;
    let variance = n * bernoulli_variance;
    if variance >= ENTROPY_SERIES_FROM {
        let inverse_variance = variance.recip();
        let coefficients = ENTROPY_SERIES.map(|c| polynomial(c, bernoulli_variance));
        return 0.5 * (LN_2PI_E + variance.ln())
            + polynomial(&coefficients, inverse_variance) * inverse_variance;
    }
    entropy_from_the_mode(|k| binomial.ln_mass(k), (n * p).floor(), n)
}

/// Shannon entropy (nats): the support sum below [`ENTROPY_SERIES_FROM`] has no Polars expression to move to.
#[polars_expr(output_type=Float64)]
fn binomial_entropy(inputs: &[Series]) -> PolarsResult<Series> {
    param_keyed(inputs, coerce_n, coerce_f64, check_params, |n, p| {
        Ok(entropy(n, p))
    })
}
