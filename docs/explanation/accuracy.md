---
icon: lucide/ruler
description: >-
  How polars-stats checks numerical accuracy, when to use the log methods in the distribution tails, and the known
  limits, including those from statrs.
---

# Numerical accuracy

The maths runs on [`statrs`](https://docs.rs/statrs), so for `Normal`, `LogNormal`, the inverses of
`Beta` and the `entropy` of `Beta` and `Binomial` accuracy is largely inherited: where `statrs` is good, so is this library,
and where `statrs` 0.19 has a known defect, this release inherits that too. The inherited defects
are tracked upstream and listed below with a regime and a magnitude, next to the limits that are
structural. This page states the posture, the tolerances, and every limit worth knowing.

## How it is checked

`make audit` (`tools/accuracy/audit.py`) sweeps every distribution, every public method and every
parameter regime against an [`mpmath`](https://mpmath.org) oracle at 50 digits, including inputs
many decades past where `scipy` itself saturates. Each probe is *classified* rather than merely
measured, because a single relative-error number says nothing about the case that matters most: a
method that returns `-inf` or `0.0` where the true value is finite and representable is a different
kind of failure from one that is off in the last few digits.

The tolerance a method claims depends on what it is made of: `1e-12` for elementary closed forms,
`1e-10` for special-function methods, `1e-9` for log-scale results, and `1e-6` or integer equality
for a discrete `ppf` resolved by binary search.

One honesty note for this release: an unfiltered sweep does not run to completion, because the
`Beta.ppf` / `isf` extreme-tail probes land in the `statrs` non-termination band documented below.
`make audit` therefore skips those two by default until the upstream fix lands, and records each skip
in the report with its reason rather than dropping it. `--skip` replaces that default set, so a bare
`--skip` runs the full sweep and will not return.

## Use the log methods in the tails, where they are log methods

`cdf` and `sf` return `0.0` once the true value drops below ~`1e-308`, which is a `float64` range
limit and not something an algorithm can fix. For `Normal`, `LogNormal`, `Gamma`, `ChiSquared`, `InverseGamma`, `Chi`,
`StudentsT`, `Beta`, `Binomial`, `Poisson`, `NegativeBinomial` and the closed-form distributions (`Uniform`,
`Triangular`, `Exponential`, `Cauchy`, `Gumbel`, `Laplace`, `Pareto`, `Weibull`, `Bernoulli`, `Geometric`,
`DiscreteUniform`), `log_cdf` and
`log_sf` stay finite far past that and are the right methods for tail scoring. Likewise `isf(q)` rather than
`ppf(1 - q)` on all of those but `Beta`: forming the complement quantises the tail mass to `1.1e-16`
absolute before any inverse runs.

In this release that half of the advice does **not** extend to `Beta`: its `isf` is the `ppf(1 - quantile)`
composition, so it carries the complement's quantisation (`1.1e-16 / q` relative, and for `q` below `1.1e-16` the
complement is exactly `1.0`, so it returns the upper support bound `1.0`). The regimes and magnitudes are in the
inherited limits below.

## Known limits

### Structural

* **Discrete `ppf` / `isf` at a step boundary**: `Binomial`, `Poisson` and `NegativeBinomial` search for the support
  point, comparing whichever tail is smaller at the quantile in log space, so a quantile within `1e-12` *relative* of a
  step in that tail may return the neighbouring support point. `ppf(cdf(k))` is `k` wherever `1 - q` still resolves the
  tail it is compared against, and can be `k + 1` past that: `Binomial(100, 0.5).ppf(cdf(75))` is `76`, where
  `sf(75)` is `9.1e-8`. `isf(sf(k))` is `k` in the upper tail until `sf(k)` is subnormal.
  `Geometric.ppf` / `isf` decide the same tie in the log domain, testing `k * log1p(-p)` against `log1p(-q)` rather
  than re-deriving `cdf(k)`. That is deliberate: across
  1997 probes sitting on and either side of exact step boundaries it disagrees with exact rational
  arithmetic 357 times, against 490 for the alternative. The price is
  that `ppf` and `cdf` are not exact mutual inverses there, and the miss goes both ways, by at most
  one support point: at `p = 1e-8` with `q = sf(1)`, `isf(q)` is `2` where `1` is the answer. On a
  step the two roundings decide the last bit, so which side a given quantile falls on is also the
  platform's `exp` and `log1p` and not the rule alone: at `p = 0.1` with `q` one ulp above `cdf(10)`,
  `ppf(q)` is `10` on Apple's libm and `11` on glibc, because their `exp` puts `cdf(10)` itself an ulp
  apart. Neither libm is [correctly rounded](https://core-math.gitlabpages.inria.fr/), and a last-bit
  difference sits well inside
  [the error glibc documents](https://www.gnu.org/software/libc/manual/html_node/Errors-in-Math-Functions.html)
  for it. Only the one-support-point bound is portable, so it is the only thing pinned. `scipy`'s
  [`geom._ppf`](https://github.com/scipy/scipy/blob/main/scipy/stats/_discrete_distns.py) made the
  opposite trade: it tests against its own `_cdf`, so `ppf(cdf(k))` round-trips to `k` there.
  `Geometric(0.3).ppf(0.51)` shows the two rules part. The double nearest `0.51` sits `8.9e-18`
  above the exact `cdf(2) = 0.51`, so the two readings of the input have different answers: `2` for
  the decimal `0.51`, `3` for the stored double. Both libraries form the same ratio,
  `log1p(-0.51) / log1p(-0.3) = 2.0000000000000004`, and ceil it to `3`; the step-back decides. scipy
  re-derives `cdf(2)` in the linear domain, where its `expm1` lands exactly on `0.51`, so
  `cdf(2) >= q` reads true and it steps back to `2`. This library compares `2 * log1p(-0.3)` against
  `log1p(-0.51)`, where the two sides differ by one ulp, and answers `3`. `isf(0.49)` mirrors it (`3`
  here, `2` in scipy, whose `isf` is `ppf(1 - q)`). Parity is gated at integer equality rather than
  at a float tolerance.

    `DiscreteUniform.ppf` / `isf` are closed forms rather than searches, and `ppf` carries scipy's
    own rounding, bit for bit: in a one-ulp quantile window above each cdf step edge, `q * N` rounds
    down across the integer boundary and the answer sits one support point below the exact rational
    one, so there `cdf(ppf(q)) < q`. Outside that window both inverses agree with exact rational
    arithmetic, checked on `N = 6, 8, 15, 101` and `1000`. **On** an exactly representable edge the
    two contracts diverge, and this library inverts its own `sf` rather than the exact rational:
    `isf` probes both neighbours of its candidate and keeps the smallest point whose survival
    quotient still satisfies the quantile, so `isf(sf(x)) == x` holds for 5/6, 15/15 and 101/101
    support points on `(1,6)`, `(-5,9)` and `(0,100)`, against 2/6, 7/15 and 58/101 under the
    rational rule. The one remaining miss is `sf`'s, not the inverse's: its reciprocal multiply
    lands an ulp below the exact `k / N`, so the point it came from genuinely no longer satisfies
    the survival contract at that quantile, and the portable bound stays one support point.
* **A `float` evaluation point cannot address a support narrower than one float step**:
  at `2**62` one float step is 1024 wide, so all 11 points of `{min, ..., min + 10}` denote the same
  `float64`. `cdf`, `sf` and their logs then answer for the whole support at once, because `value >= max`
  is true for each of them; `pmf` / `log_pmf` test membership rather than a count, so they are
  unaffected. Passing the point as a Python `int` keeps the arithmetic exact, since the count is
  subtracted in `Int64` inside the support: `cdf(min + 5)` on `DiscreteUniform(2**62, 2**62 + 10)`
  is `6/11` from an `int` and `1.0` from the equal `float`. It applies to any support whose width is
  below `2**-52` of its magnitude.
* **`DiscreteUniform.ppf` / `isf` return fewer distinct points than such a support has**: the same
  regime on the *output* side, and there is no `int` spelling to escape to: the candidate is formed as
  `min + ceil(q * N) - 1` in `Float64`, where `min + 1 - 1` is not `min` above `2**53`.
  `DiscreteUniform(2**60, 2**60 + 4).ppf(q)` answers `min` for every `q`, and
  `DiscreteUniform(2**53 + 2, 2**53 + 12)` resolves 3 of its 11 points. Both inverses are exact for
  bounds inside `±2**53`, which is where a support that a `float64` quantile can address at all lives.
* **A moment can be correctly rounded and still land outside the support**: `mean` and `median` form
  the midpoint as `min + (max - min) // 2` in `Int64` and round once, so they are exact for bounds
  inside `±2**53` and within one ulp everywhere else. Summing the two bounds in `Float64` instead
  would round each before they cancel, which costs up to `1.2e-13` relative for bounds straddling
  zero. For a support narrower than one float step near the `Int64` extremes the midpoint can still
  sit up to half a step outside `[min, max]` when compared in exact integers: it does so for about
  99% of random supports of width `< 20` drawn from `[2**62, 2**63)`, because the bounds themselves
  are not representable there. It never happens for a support wider than one float step, nor anywhere
  inside `±2**53`.
* **A constant parameter and a column parameter can differ in the last bit**: polars divides a column by a
  scalar as a multiply by the scalar's reciprocal, which rounds twice, and by another column exactly, so a
  closed form evaluated as a polars expression can round differently depending on which of its parameters
  are columns. Every moment that divides by a parameter is therefore computed in Rust, where one body serves
  every routing. What remains are `Geometric.std` / `.entropy` and `Triangular.std`, evaluated as polars
  expressions, at or below `1e-15` relative, roughly 4x a double's ULP. Everything else runs the same Rust
  body either way and stays bit-identical.

    `Geometric`'s two are narrower than the rest: both divide by `p`, and only a `pl.repeat(p, n=pl.len())`
    parameter moves the last bit, because polars keeps that spelling scalar-backed and divides by it with a
    reciprocal multiply. A materialised `p` column matches the constant bit for bit.
* **`float64` range, not algorithm**: some quantities genuinely exceed the type: `LogNormal`'s
  variance overflows above `sigma ~ 18.8`, and `Exponential.pdf` lands in the subnormal range once
  `rate * x` passes ~708, where only one or two significant digits remain. `log_pdf` is exact well
  past that.

    `Cauchy` has one such quantity, at the small end of `scale`. Its peak density is `1 / (pi scale)`,
    which exceeds `float64` below `scale ~ 1.77e-309`, so `Cauchy(0, 1e-310).pdf(0.0)` is `+inf`.
    That is the density itself leaving the type, not an intermediate: the same object answers
    `pdf(1e-156)` as `31.8` and `pdf(1.0)` as `3.18e-311`, and `log_pdf` is exact throughout
    (`708.04` at the point where `pdf` reports `3.15e307`). `entropy` has no range limit anywhere in
    `scale`. `ppf` and `isf` overflow to an infinity exactly where the quantile itself leaves the
    type: `Cauchy(0, 1e308).ppf(0.1)` is `-inf` because the true `-3.08e308` is past `float64`'s
    largest value. The audited range is `scale` in `1e-8` to `1e8`.

    `Pareto` has the same kind of limit at both ends of its quantile functions. `ppf` and `isf` are
    `scale * exp(t)` with `t` the exponential quantile, and they overflow to `+inf` exactly where the
    answer does: `Pareto(1e-300, 1.0).isf(1e-310)` is `1e10` although a single `exp(713.8)` is not
    representable, while `Pareto(1.0, 1e-8).median()` is `+inf` because the true `2 ** 1e8` is.
    `median` is the base `ppf(0.5)` rather than a second spelling of the same formula, so it carries
    that guard too. The other methods read the exponential's closed form at `ln(x / scale)`, formed
    from the exact excess `(x - scale) / scale`, so `cdf` keeps full relative precision at
    `x = scale (1 + 1e-14)` where the literal `1 - (scale / x) ** shape` is off by `1.5e-2`; where the
    excess itself overflows, under a tiny `scale` beside an ordinary `x`, a difference of logs takes
    over. The audited range is `shape` in `1e-8` to `1e8` and `scale` in `1e-8` to `1e8`.

    `Weibull` reads the unit exponential at the power `(x / scale) ** shape`, formed as
    `exp(shape ln(x / scale))` with the log ratio taken from the exact excess `(x - scale) / scale`
    near `scale`: the literal power rounds the ratio first, and the exponent magnifies that rounding
    into `shape * 1.1e-16` relative. `log_cdf` is the log of the power itself below `t = 2^-53`, so it
    stays finite where `cdf` has underflowed: `Weibull(100, 1e-5).log_cdf(1e-9)` is `-921.03`.
    `variance` and `std` do **not** form `Gamma(1 + 2 / shape) - Gamma(1 + 1 / shape) ** 2` literally:
    the two gammas tend to `1` and the difference to `pi ** 2 / (6 shape ** 2)`, so the subtraction is
    `1e-7` relative off at `shape = 1e4` and `3.7x` at `1e8`, in `statrs` and `scipy` alike. Above
    `shape = 8` the log-gamma ratio is a series in `1 / shape` instead, and the variance holds `1e-13`
    relative to `shape = 1e8`; the gamma-function moments otherwise hold `~1e-14`, what `statrs`'
    Lanczos `gamma` and `ln_gamma` carry near `1` and `2`. `mean` and `std` are `scale * exp(t)` with
    `t` a log-gamma, so they saturate where the moment does rather than where the gamma function does:
    `Weibull(0.004, 1e-300).mean()` is `3.23e192` although `Gamma(251)` is not representable, and
    `variance` is the square of `std` rather than a second spelling of the same product. That range
    costs a few ulps of the log-gamma times `|t|`, so the two moments ease to `2e-13` where `t`
    reaches the hundreds (`shape = 0.01`) rather than saturating there. The audited range is `shape`
    in `1e-8` to `1e8` and `scale` in `1e-8` to `1e8`, plus a `shape` of `1e-35` and `1e-30` under a
    `scale` of `1e300` and `1e308`; past `shape ~ 6.7e153` the series argument
    `1 / shape ** 2` underflows and `variance` and `std` collapse to `0`, as they do in `scipy`.
* **`Gamma` evaluates its own regularized incomplete gamma**: every value-keyed method is `P(shape, rate x)`, its
  complement or an inverse, computed in log space: the power series below the mean, Legendre's continued fraction
  above it, DLMF 8.7.3 where the point and the shape are both small, and from `shape = 100` Temme's uniform
  expansion (DLMF 8.12) within `0.3 shape` of the mean, where the series would need about `9 sqrt(shape)` terms.
  The expansion's `erfc` is a scaled `erfcx` of its own, a Taylor polynomial below `2` and Laplace's continued
  fraction above, not `statrs`' `erfc`. Four smaller limits hold inside the audited range:

    * `pdf`, `cdf` and `sf` are the exponentials of their logs, so their relative error is the log's absolute
      error: `1.3e-13` at `sf = e ** -705`. Where `rate x` is not exact, its rounding is magnified by the slope of
      the log tail, about `37 sqrt(shape)` at the edge of `float64` range: `1.4e-11` relative at `Gamma(1e8, 3)`.
    * Below `shape = 10` the prefactor's `ln Gamma(shape + 1)` is `statrs`' `ln_gamma`, whose `~1e-14` absolute
      error the logs carry: `log_cdf` at the mean of `Gamma(9.999999999999998, 1)` is `2.4e-14` relative off,
      against `1.6e-15` at `shape = 10`.
    * `log_pdf` holds `~1e-15` absolute rather than relative where it crosses `0` because `ln rate` cancels
      `(shape - 1) ln(rate x)`: `Gamma(2, 1e8).log_pdf(1e-16)` is `-1.0000004e-8` against a true
      `-1.0000000021e-8`.
    * `entropy` is `statrs`' closed form below `shape = 30`, which holds `1e-13` there, and its own asymptotic
      series above, where the closed form cancels to `2.3e-8` relative at `shape = 1e8`.

    `scipy`'s `gammainc` stops its power series at 2000 terms, so 5 standard deviations below the mean it returns
    the lower tail `4.3e-6` relative off at `shape = 1e6` and `35%` off at `1e8`; parity against `scipy` is only
    meaningful below `shape ~ 1e4`. The audited range is `shape` in `1e-8` to `1e8` and `rate` in `1e-8` to `1e8`.
* **`ChiSquared(dof)` runs `Gamma(dof / 2, 1 / 2)`'s code**, so every limit above holds at `shape = dof / 2`. The
  audited range is `dof` in `2e-8` to `2e8`.
* **`InverseGamma(shape, scale)` reads `Gamma`'s incomplete gamma at `t = scale / x`** with the tails swapped, so
  every limit above holds there, the rounding of `t` included: `scale / x` always rounds, which is `2.3e-13` relative
  on `pdf` and `log_sf` five standard deviations from the mean of `InverseGamma(1e6, 1e6)`, where `scipy`'s `pdf`
  and `logsf` are `6.4e-10` and `3.0e-7` off. `scipy`'s `gammaincinv` is `5.5e-10` relative off on the same
  distribution's `isf(1e-7)`. `entropy` is the closed form below `shape = 30`: `1e-15` relative below `shape = 1`,
  where it grows as `1 / shape`, and `2.6e-13` absolute from there to `30`, so it loses its relative digits where it
  crosses `0` (near `shape = 3` at `scale = 1`). Above `30` it is `Gamma`'s series, which holds `1e-14` absolute. The
  audited range is `shape` in `1e-8` to `1e8` and `scale` in `1e-8` to `1e8`.
* **`Chi(dof)` reads `Gamma`'s incomplete gamma at `t = x^2 / 2`**, so every limit above holds at `shape = dof / 2`,
  the rounding of `t` included: `x^2` always rounds, which is `1.1e-13` absolute on `log_pdf` six standard deviations
  from the mean of `Chi(1e6)`, where `scipy`'s `logpdf` is `1.2e-9` off. From `dof = 30` `variance` is an asymptotic
  series in `1 / dof` and `mean` is `sqrt(dof - variance)`; below it both recur down from `dof + 2` with no
  cancellation, and the two hold `8e-16` relative from `dof = 1e-300` to `1e300`. `scipy`'s `var` is `dof - mean^2`,
  `6.1e-12` absolute off at `dof = 100` and `1.1e-5` relative at `dof = 1e10`. `entropy` is its direct form below
  `dof = 30`, `1.7e-13` relative worst near `dof = 28`, and an asymptotic series from it, `2e-16`; it crosses `0` near
  `dof = 0.4546`, where it loses its relative digits. The audited range is `dof` in `1e-300` to `2e8` for the
  value-keyed methods, to `1e300` for the moments.
* **`StudentsT` reads the same log-space incomplete beta as `Beta`'s log tails**, at `x = dof / (dof + t^2)` with
  `y = t^2 / (dof + t^2)` formed beside it rather than as `1 - x`, and solves its own inverse. `statrs`' `StudentsT`
  switches to the normal from `dof = 1e8` and squares the standardised point, and `scipy` does the latter too:
  `t(1).sf(1e200)` is `0.0` there and `StudentsT(1.0).sf(1e200)` is `3.18e-201` here. Past `ln(t^2 / dof) = 690` the
  tail is the leading term of its power series, exact to `O(x)` with `x < 1e-300`. Three limits hold inside the
  audited range:

    * `pdf`, `cdf` and `sf` are the exponentials of their logs, as for `Gamma`: `1.6e-13` relative at
      `StudentsT(1e-3).pdf(2.3e243)`, which is `1.2e-247`.
    * `ppf` and `isf` are closed forms at `dof` `1`, `2` and `4`, and elsewhere a bracketed Newton iteration,
      finished by one step in `t` itself: `1.6e-13` relative at worst. It solves on the log tail out to `q = 1/4` and
      on the central mass `1 - 2q` from there, which keeps `StudentsT(3.0).ppf(0.5 + 1e-15)` relatively exact;
      `scipy`'s `t(3).ppf` is `5.8e-7` relative off at that `q`. `StudentsT(5.0).ppf(1e-300)` is `-1.57e60`;
      `scipy`'s `t(5).ppf(1e-300)` is `+inf`.
    * `entropy` is the digamma form below `dof = 20`, whose digamma difference cancels to `4.3e-15` relative just
      below it, and its asymptotic series in `1 / dof` from there.

    The audited range is `dof` in `1e-3` to `1e8` and `scale` in `1e-8` to `1e8`.
* **`Poisson` reads `Gamma`'s incomplete gamma at `t = rate`**: `cdf` and `sf` are its upper and lower tails at shape
  `floor(k) + 1`, and `pmf` is its prefactor at shape `k`, Stirling's form of `-rate + k ln(rate) - ln(k!)`. Written
  out, that difference cancels: `scipy`'s `logpmf` and `statrs`' `ln_pmf` are `1.1e-12` absolute off at `rate = 1e3`
  and `2.5e-7` at `rate = 1e8`, so parity against `scipy` is only meaningful below `rate ~ 1e3`. Two limits hold
  inside the audited range:

    * `pmf`, `cdf` and `sf` are the exponentials of their logs, as for `Gamma`: `1.5e-13` relative at
      `Poisson(1000).pmf(2247)`, which is `2.7e-251`.
    * Up to `k = 8`, `cdf` and `sf` read `ln Gamma(k + 2)` off `statrs`' `ln_gamma`, as `Gamma` does at those shapes:
      `4.2e-14` relative at `Poisson(0.01).sf(6)`. `pmf` reads `ln(k!)` from an exact table there instead.

    Past `2 ** 53` the shape `k + 1` of an integer `k` rounds to a neighbouring float (to `k` itself from `2 ** 54` on),
    so `cdf` / `sf` answer for a neighbouring point, off by about `pmf / cdf ~ 1 / sqrt(2 pi rate)`:
    `Poisson(1e20).cdf(1e20)` is `1.3e-11` below one half where the exact value is above it. `pmf` reads the shape
    `k` itself and is unaffected; `scipy`'s `poisson.cdf` rounds the same way. The audited range is `rate` in `1e-8`
    to `1e8`.
* **`Beta`'s density and tails, `Binomial`'s tails and quantiles, and every value-keyed `NegativeBinomial` method read
  a log-space regularized incomplete beta**: DLMF 8.17.7's power series where the first shape is at most `1`, DiDonato
  and Morris' continued fraction (TOMS 708 `bfrac`) otherwise, and a prefactor in Stirling's form from shapes of `10`,
  which has no `ln_gamma`-sized terms to cancel. The log probes agree with the oracle to `2e-14` relative. Its one cost
  is next to the mean, `x = a / (a + b)`, where the continued fraction runs longest and its rounding grows with the
  shapes: `0.2 ms` a row at `a = b = 1e12`, and `1.9 ms` and `1.5e-13` relative at `1e15`. From `a + b ~ 2e16` it
  stops at a million terms and answers `NaN` there, within `0.01` standard deviations of the mean at `1e17`, and so
  does a `Binomial` quantile whose search meets such a point, as `median` does; one standard deviation away takes
  microseconds. `pdf`, `pmf`, `cdf` and `sf` are the
  exponentials of their logs, as for `Gamma`: `Beta`'s density holds `5e-13` relative over random shapes to `1e9`, worst
  where it is near `1e-213`, and its tails `1e-13` within six standard deviations of the mean.

    The audited range is `Beta` shapes to `1e3`, plus `(1e6, 1e6)` and `(3e5, 7e5)` for the density and tails, and
    `Binomial`'s `n` to `1e6`.
* **`Binomial(n, p)` reads it at `x = p`**: `sf` is `I_p(k + 1, n - k)` and `cdf` its complement, both keyed on `p`
  itself. `pmf` is Loader's saddle-point form, Stirling's formula with the `n ln n`-sized terms cancelled: it holds
  `3e-13` relative over random `n` to `1e12`, worst where `pmf` is near `1e-228`. `scipy`'s `binom.cdf` is `9.2e-9`
  relative off at `n = 1e9, p = 0.3`, and its `isf` is `ppf(1 - q)`: `binom(100, 0.5).isf(1e-17)` is `100` there and
  `90` here. As for `Poisson`, past `n = 2 ** 53` the tails' shapes round to neighbouring floats; `pmf`
  keeps `n` and `n - k` exact.
* **`NegativeBinomial(r, p)` reads that incomplete beta at `x = p`**: `cdf` is `I_p(r, k + 1)` and `sf` its complement,
  both keyed on `p` itself, and `pmf` is its prefactor at shapes `(r, k)` over `k`. `scipy`'s `logpmf` is a `gammaln`
  difference, `7.3e-11` absolute off at `r = 300, p = 0.01`, so parity against it is looser than the oracle there. As
  for `Poisson`, past `2 ** 53` the shape `k + 1` of an integer `k` rounds to a neighbouring float. The audited range
  is `r` in `1e-8` to `1e3` against `p` in `1e-8` to `1 - 1e-8`, and `r` of `1e6` and `1e8` at `p = 0.3` and
  `1 - 1e-8`: elsewhere at those `r` the oracle's hypergeometric series does not return. `entropy` raises
  `NotImplementedError`: it has no closed form, and the support sum costs `O(sd)` terms a row.
* **`UInt64` range, for a discrete sample**: `Geometric.sample` draws a trial count, which averages
  `1 / p`, so a small enough `p` puts the draw past `u64::MAX`, where it saturates. A single draw
  does so with probability `exp(-u64::MAX * p)`: negligible at `p = 1e-18`, 16% at `1e-19` and 83%
  at `1e-20`. `mean()` and the other moments are `Float64` and stay exact far past that.
  `Poisson.sample` / `samples` raise `ComputeError` for a `rate` above `1.844e19` instead: a draw averages
  `rate`, so past it nearly every draw would saturate to the same count, while the value-keyed methods
  still answer there. `NegativeBinomial.sample` / `samples` draw a Poisson count at a Gamma rate, so they refuse a
  mean `r (1 - p) / p` above `1.844e19` the same way, and raise `ComputeError` if a single draw's rate still passes
  it, which a small `r` makes possible below that mean: at `r = 1e-3` and a mean of `1e17`, about one draw in 780.
  No draw saturates. No other sampler has a reachable limit: `Bernoulli` is `Boolean` and
  `Binomial`'s count is bounded by `n`.

### Inherited from `statrs` 0.19, tracked upstream

The defects below live in the `statrs` 0.19 routines this release binds. Each is being reported
upstream: filed reports are linked, and the remaining links are added here as each one is filed. Per
the contract at the bottom of this page, a bullet comes out of this list when a fix lands.

* **`Beta.ppf` / `isf` in the extreme lower tail**: the `statrs` inverse
  ([`inv_beta_reg`](https://github.com/statrs-dev/statrs/blob/v0.19.1/src/function/beta.rs#L269), an
  implementation of [AS 64](https://www.jstor.org/stable/2346798)) has an unguarded Newton step and an
  unbounded step-halving loop, which costs three regimes. Below `q ~ 1e-165` it **panics**, and a panic
  inside the plugin aborts the whole query, not just the row. For `q` in roughly `[1e-150, 1e-60]` at
  some shapes below 1 it **does not return** in reasonable time (over 15 s for a *single* row at
  `(a, b) = (200, 2)`). And its convergence floor is absolute rather than
  relative, so results **saturate** to one constant across decades: `Beta(0.05, 0.05).ppf(q)` returns
  the same value from `q = 1e-40` all the way down to `1e-160`. `q >= ~1e-40` at ordinary shapes is
  well-behaved. At shapes of about `0.1` and below, everyday quantiles can be wrong too:
  `Beta(0.1, 10.0).ppf(0.005)` returns `1.3e-18` instead of `6.2e-25`, so `interval(0.99)` holds `0.974` of the mass,
  and `Beta(0.05, 5.0).isf(0.4995)` returns `8.1e-8` instead of `1.25e-7`. `isf` composes `ppf(1 - q)`, so it shares
  all of this on top of the complement quantisation above. Filed upstream:
  [statrs#435](https://github.com/statrs-dev/statrs/issues/435).
* **`Beta.ppf` / `isf`, `median` and `entropy` at very large shapes**: the inverse reads `statrs`' regularized
  incomplete-beta continued fraction
  ([`beta_reg`](https://github.com/statrs-dev/statrs/blob/v0.19.1/src/function/beta.rs#L130)), which
  stops at 141 terms and truncates silently from shapes between `1e4` and `1e5`: `Beta(s, s).median()` is `0.5` by
  symmetry, and is `0.4999946` at `s = 1e6` and `0.500009` at `1e7`, with `0.494` and `0.532` of the mass below it.
  Filed upstream: [statrs#434](https://github.com/statrs-dev/statrs/issues/434). `entropy` is a difference of log-gamma and digamma
  terms that cancels: `3.5e-10` relative at `Beta(1e6, 1e6)`, `2.4e-9` at `Beta(3e5, 9.7e6)`. The
  audited range of the inverses and `median` is shapes to `1e3`.
* **`LogNormal.pdf` underflows in a left-tail band**: it returns `0.0` across up to 49 decades where
  the density is finite and representable: `LogNormal(0, 5).pdf(1.38e-87)` is `0.0` against a true
  `2.11e-262`. `log_pdf` is exact there (`-602.55` at that point) and is the workaround.

## What to do if you find a defect

Two acceptable outcomes and no third: the algorithm gets fixed, or the caveat gets documented here
with a regime and a magnitude. A runtime warning is never the fix, because it cannot fire per-row
from inside the engine. See [Contributing > Numerical stability](../contributing.md#numerical-stability)
for the rules a new distribution has to satisfy.
