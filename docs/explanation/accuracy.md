---
icon: lucide/ruler
description: >-
  How polars-stats checks numerical accuracy, when to use the log methods in the distribution tails, and the known
  limits, including those from statrs.
---

# Numerical accuracy

Part of the maths runs on [`statrs`](https://docs.rs/statrs). `Normal` and `LogNormal` read its `erfc` and `erfc_inv`,
so they inherit its accuracy, and any known defect of `statrs` 0.19 in those functions. This page gives the checks, the
tolerances, and every known limit.

## How it is checked

`make audit` (`tools/accuracy/audit.py`) sweeps every distribution, every public method and every parameter regime
against an [`mpmath`](https://mpmath.org) oracle at 50 digits. The inputs go many decades past the point where `scipy`
saturates. The audit *classifies* each probe, because one relative-error number does not show the most important case. A
method that returns `-inf` or `0.0` where the true value is finite and representable has a different kind of failure
from a method that is off in the last few digits.

The tolerance of a method depends on how it is computed: `1e-12` for elementary closed forms, `1e-10` for
special-function methods, `1e-9` for log-scale results, and `1e-6` or integer equality for a discrete `ppf` resolved by
binary search.

## Use the log methods in the tails, where they are log methods

`cdf` and `sf` return `0.0` when the true value is below ~`1e-308`. This is a `float64` range limit, and no algorithm
can remove it. `log_cdf` and `log_sf` stay finite far past that point, so use them to score tails. This applies to
`Normal`, `LogNormal`, `Gamma`, `ChiSquared`, `InverseGamma`, `Chi`, `StudentsT`, `Beta`, `Binomial`, `Poisson`,
`NegativeBinomial` and the closed-form distributions (`Uniform`, `Triangular`, `Exponential`, `Cauchy`, `Gumbel`,
`Laplace`, `Pareto`, `Weibull`, `Bernoulli`, `Geometric`, `DiscreteUniform`).

On all of those, use `isf(q)` and not `ppf(1 - q)`. The complement quantises the tail mass to `1.1e-16` absolute before
any inverse runs.

## Known limits

### Structural

* **Discrete `ppf` / `isf` at a step boundary**: `Binomial`, `Poisson` and `NegativeBinomial` search for the support
  point. They compare the smaller tail at the quantile, in log space, so a quantile within `1e-12` *relative* of a step
  in that tail may return the neighbouring support point. `ppf(cdf(k))` is `k` wherever `1 - q` still resolves the tail
  it is compared against, and can be `k + 1` past that: `Binomial(100, 0.5).ppf(cdf(75))` is `76`, where `sf(75)` is
  `9.1e-8`. `isf(sf(k))` is `k` in the upper tail until `sf(k)` is subnormal.

    `Geometric.ppf` / `isf` decide the same tie in the log domain. They test `k * log1p(-p)` against `log1p(-q)` and do
    not re-derive `cdf(k)`. This is deliberate: across 1997 probes on and either side of exact step boundaries, it
    disagrees with exact rational arithmetic 357 times, against 490 for the alternative. As a result, `ppf` and `cdf`
    are not exact mutual inverses there. The miss goes both ways, by at most one support point: at `p = 1e-8` with
    `q = sf(1)`, `isf(q)` is `2` where `1` is the answer.

    On a step, the two roundings decide the last bit. So the platform's `exp` and `log1p` also decide the side that a
    quantile falls on. At `p = 0.1` with `q` one ulp above `cdf(10)`, `ppf(q)` is `10` on Apple's libm and `11` on
    glibc, because their `exp` puts `cdf(10)` itself an ulp apart. Neither libm is
    [correctly rounded](https://core-math.gitlabpages.inria.fr/), and a last-bit difference is well inside
    [the error glibc documents](https://www.gnu.org/software/libc/manual/html_node/Errors-in-Math-Functions.html)
    for it. Only the one-support-point bound is portable, so the tests pin only that bound.

    `scipy`'s [`geom._ppf`](https://github.com/scipy/scipy/blob/main/scipy/stats/_discrete_distns.py) makes the opposite
    trade: it tests against its own `_cdf`, so `ppf(cdf(k))` round-trips to `k` there. `Geometric(0.3).ppf(0.51)` shows
    where the two rules differ. The double nearest `0.51` is `8.9e-18` above the exact `cdf(2) = 0.51`, so the input has
    two readings with different answers: `2` for the decimal `0.51`, `3` for the stored double. Both libraries form the
    same ratio, `log1p(-0.51) / log1p(-0.3) = 2.0000000000000004`, and ceil it to `3`. The step-back then decides. scipy
    re-derives `cdf(2)` in the linear domain, where its `expm1` lands exactly on `0.51`, so `cdf(2) >= q` is true and it
    steps back to `2`. This library compares `2 * log1p(-0.3)` against `log1p(-0.51)`, where the two sides differ by one
    ulp, and answers `3`. `isf(0.49)` mirrors it (`3` here, `2` in scipy, whose `isf` is `ppf(1 - q)`). The parity tests
    check integer equality and not a float tolerance.

    `DiscreteUniform.ppf` / `isf` are closed forms, not searches, and `ppf` carries scipy's own rounding, bit for bit.
    In a one-ulp quantile window above each cdf step edge, `q * N` rounds down across the integer boundary. The answer
    is then one support point below the exact rational one, so there `cdf(ppf(q)) < q`. Outside that window both
    inverses agree with exact rational arithmetic, checked on `N = 6, 8, 15, 101` and `1000`.

    **On** an exactly representable edge the two contracts diverge, and this library inverts its own `sf`, not the exact
    rational. `isf` probes both neighbours of its candidate and keeps the smallest point whose survival quotient still
    satisfies the quantile. So `isf(sf(x)) == x` holds for 5/6, 15/15 and 101/101 support points on `(1,6)`, `(-5,9)`
    and `(0,100)`, against 2/6, 7/15 and 58/101 under the rational rule. The one remaining miss comes from `sf`, not
    from the inverse. The reciprocal multiply in `sf` lands an ulp below the exact `k / N`, so the original point no
    longer satisfies the survival contract at that quantile. The portable bound stays one support point.

* **A `float` evaluation point cannot address a support narrower than one float step**: at `2**62` one float step is
  1024 wide, so all 11 points of `{min, ..., min + 10}` are the same `float64`. `cdf`, `sf` and their logs then answer
  for the whole support at once, because `value >= max` is true for each point. `pmf` / `log_pmf` test membership and
  not a count, so they are unaffected. If you pass the point as a Python `int`, the arithmetic stays exact, because the
  count is subtracted in `Int64` inside the support: `cdf(min + 5)` on `DiscreteUniform(2**62, 2**62 + 10)` is `6/11`
  from an `int` and `1.0` from the equal `float`. This applies to any support whose width is below `2**-52` of its
  magnitude.
* **`DiscreteUniform.ppf` / `isf` return fewer distinct points than such a support has**: this is the same regime on the
  *output* side, and an `int` does not help here. The candidate is formed as `min + ceil(q * N) - 1` in `Float64`, where
  `min + 1 - 1` is not `min` above `2**53`. `DiscreteUniform(2**60, 2**60 + 4).ppf(q)` answers `min` for every `q`, and
  `DiscreteUniform(2**53 + 2, 2**53 + 12)` resolves 3 of its 11 points. Both inverses are exact for bounds inside
  `±2**53`, which includes every support that a `float64` quantile can address.
* **A moment can be correctly rounded and still land outside the support**: `mean` and `median` form the midpoint as
  `min + (max - min) // 2` in `Int64` and round once, so they are exact for bounds inside `±2**53` and within one ulp
  everywhere else. A sum of the two bounds in `Float64` would round each before they cancel, which costs up to `1.2e-13`
  relative for bounds on both sides of zero.

    For a support narrower than one float step near the `Int64` extremes, the midpoint can still be up to half a step
    outside `[min, max]` when compared in exact integers. This happens for about 99% of random supports of width `< 20`
    drawn from `[2**62, 2**63)`, because the bounds themselves are not representable there. It never happens for a
    support wider than one float step, nor anywhere inside `±2**53`.

* **A constant parameter and a column parameter can differ in the last bit**: polars divides a column by a scalar as a
  multiply by the scalar's reciprocal, which rounds twice. It divides by another column exactly. So a closed form
  evaluated as a polars expression can round differently when different parameters are columns. For this reason, almost
  every moment that divides by a parameter is computed in Rust, where one body serves every routing. The exceptions are
  `Geometric.std` / `.entropy` and `Triangular.std`, evaluated as polars expressions, at or below `1e-15` relative,
  roughly 4x a double's ULP. Everything else runs the same Rust body either way and stays bit-identical.

    `Geometric`'s two are narrower than the rest. Both divide by `p`, and only a `pl.repeat(p, n=pl.len())` parameter
    moves the last bit, because polars keeps that spelling scalar-backed and divides by it with a reciprocal multiply. A
    materialised `p` column matches the constant bit for bit.

* **`float64` range, not algorithm**: some quantities are larger than the type can hold. `LogNormal`'s variance
  overflows above `sigma ~ 18.8`. `Exponential.pdf` is in the subnormal range when `rate * x` passes ~708, where only
  one or two significant digits remain. `log_pdf` is exact well past that.

    `Cauchy` has one such quantity, at the small end of `scale`. Its peak density is `1 / (pi scale)`, which exceeds
    `float64` below `scale ~ 1.77e-309`, so `Cauchy(0, 1e-310).pdf(0.0)` is `+inf`. The density itself leaves the type
    here, not an intermediate value: the same object answers `pdf(1e-156)` as `31.8` and `pdf(1.0)` as `3.18e-311`.
    `log_pdf` is exact throughout (`708.04` at the point where `pdf` reports `3.15e307`). `entropy` has no range limit
    anywhere in `scale`. `ppf` and `isf` overflow to an infinity exactly where the quantile itself leaves the type:
    `Cauchy(0, 1e308).ppf(0.1)` is `-inf` because the true `-3.08e308` is past `float64`'s largest value. The audited
    range is `scale` in `1e-8` to `1e8`.

    `Pareto` has the same kind of limit at both ends of its quantile functions. `ppf` and `isf` are `scale * exp(t)`
    with `t` the exponential quantile, and they overflow to `+inf` exactly where the answer does.
    `Pareto(1e-300, 1.0).isf(1e-310)` is `1e10` although a single `exp(713.8)` is not representable, while
    `Pareto(1.0, 1e-8).median()` is `+inf` because the true `2 ** 1e8` is. `median` is the base `ppf(0.5)`, so it has
    that guard too.

    The other `Pareto` methods read the exponential's closed form at `ln(x / scale)`, formed from the exact excess
    `(x - scale) / scale`. So `cdf` keeps full relative precision at `x = scale (1 + 1e-14)`, where the literal
    `1 - (scale / x) ** shape` is off by `1.5e-2`. Where the excess itself overflows, with a tiny `scale` and an
    ordinary `x`, the methods use a difference of logs. The audited range is `shape` in `1e-8` to `1e8` and `scale` in
    `1e-8` to `1e8`.

    `Weibull` reads the unit exponential at the power `(x / scale) ** shape`, formed as `exp(shape ln(x / scale))` with
    the log ratio taken from the exact excess `(x - scale) / scale` near `scale`. The literal power rounds the ratio
    first, and the exponent magnifies that rounding into `shape * 1.1e-16` relative. `log_cdf` is the log of the power
    itself below `t = 2^-53`, so it stays finite where `cdf` has underflowed: `Weibull(100, 1e-5).log_cdf(1e-9)` is
    `-921.03`.

    `Weibull`'s `variance` and `std` do **not** form `Gamma(1 + 2 / shape) - Gamma(1 + 1 / shape) ** 2` literally. The
    two gammas tend to `1` and the difference to `pi ** 2 / (6 shape ** 2)`, so the subtraction is `1e-7` relative off
    at `shape = 1e4` and `3.7x` at `1e8`, in `statrs` and `scipy` alike. Above `shape = 8` the log-gamma ratio is a
    series in `1 / shape` instead, and the variance holds `1e-13` relative to `shape = 1e8`. The gamma-function moments
    otherwise hold `~1e-14`, which is the accuracy of `statrs`' Lanczos `gamma` and `ln_gamma` near `1` and `2`.

    `Weibull`'s `mean` and `std` are `scale * exp(t)` with `t` a log-gamma, so they saturate where the moment does, not
    where the gamma function does: `Weibull(0.004, 1e-300).mean()` is `3.23e192` although `Gamma(251)` is not
    representable. `variance` is the square of `std`. That range costs a few ulps of the log-gamma times `|t|`, so where
    `t` reaches the hundreds (`shape = 0.01`) the two moments ease to `2e-13` and do not saturate. The audited range is
    `shape` in `1e-8` to `1e8` and `scale` in `1e-8` to `1e8`, plus a `shape` of `1e-35` and `1e-30` under a `scale` of
    `1e300` and `1e308`. Past `shape ~ 6.7e153` the series argument `1 / shape ** 2` underflows, and `variance` and
    `std` collapse to `0`, as they do in `scipy`.

* **`Gamma` evaluates its own regularized incomplete gamma**: every value-keyed method is `P(shape, rate x)`, its
  complement or an inverse, computed in log space. The form depends on the regime:

    * the power series below the mean;
    * Legendre's continued fraction above it;
    * DLMF 8.7.3 where the point and the shape are both small;
    * from `shape = 100`, Temme's uniform expansion (DLMF 8.12) within `0.3 shape` of the mean, where the series would
      need about `9 sqrt(shape)` terms. The expansion uses its own scaled `erfcx` and not `statrs`' `erfc`: a Taylor
      polynomial below `2` and Laplace's continued fraction above.

    Four smaller limits hold inside the audited range:

    * `pdf`, `cdf` and `sf` are the exponentials of their logs, so their relative error is the log's absolute
      error: `1.3e-13` at `sf = e ** -705`. Where `rate x` is not exact, the slope of the log tail magnifies its
      rounding, by about `37 sqrt(shape)` at the edge of `float64` range: `1.4e-11` relative at `Gamma(1e8, 3)`.
    * Below `shape = 10` the prefactor's `ln Gamma(shape + 1)` is `statrs`' `ln_gamma`, whose `~1e-14` absolute
      error the logs carry: `log_cdf` at the mean of `Gamma(9.999999999999998, 1)` is `2.4e-14` relative off,
      against `1.6e-15` at `shape = 10`.
    * `log_pdf` holds `~1e-15` absolute, not relative, where it crosses `0` because `ln rate` cancels
      `(shape - 1) ln(rate x)`: `Gamma(2, 1e8).log_pdf(1e-16)` is `-1.0000004e-8` against a true
      `-1.0000000021e-8`.
    * `entropy` is `statrs`' closed form below `shape = 30`, which holds `1e-13` there. Above, it is its own asymptotic
      series, because the closed form cancels to `2.3e-8` relative at `shape = 1e8`.

    `scipy`'s `gammainc` stops its power series at 2000 terms. So 5 standard deviations below the mean, it returns the
    lower tail `4.3e-6` relative off at `shape = 1e6` and `35%` off at `1e8`. Parity against `scipy` is only meaningful
    below `shape ~ 1e4`. The audited range is `shape` in `1e-8` to `1e8` and `rate` in `1e-8` to `1e8`.

* **`ChiSquared(dof)` runs `Gamma(dof / 2, 1 / 2)`'s code**, so every limit above holds at `shape = dof / 2`. The
  audited range is `dof` in `2e-8` to `2e8`.
* **`InverseGamma(shape, scale)` reads `Gamma`'s incomplete gamma at `t = scale / x`** with the tails swapped, so
  every limit above holds there, the rounding of `t` included. `scale / x` always rounds. That is `2.3e-13` relative
  on `pdf` and `log_sf` five standard deviations from the mean of `InverseGamma(1e6, 1e6)`, where `scipy`'s `pdf`
  and `logsf` are `6.4e-10` and `3.0e-7` off. `scipy`'s `gammaincinv` is `5.5e-10` relative off on the same
  distribution's `isf(1e-7)`.

    `entropy` is the closed form below `shape = 30`. It holds `1e-15` relative below `shape = 1`, where it grows as
    `1 / shape`, and `2.6e-13` absolute from there to `30`. So it loses its relative digits where it crosses `0` (near
    `shape = 3` at `scale = 1`). Above `30` it is `Gamma`'s series, which holds `1e-14` absolute. The audited range is
    `shape` in `1e-8` to `1e8` and `scale` in `1e-8` to `1e8`.

* **`Chi(dof)` reads `Gamma`'s incomplete gamma at `t = x^2 / 2`**, so every limit above holds at `shape = dof / 2`,
  the rounding of `t` included. `x^2` always rounds. That is `1.1e-13` absolute on `log_pdf` six standard deviations
  from the mean of `Chi(1e6)`, where `scipy`'s `logpdf` is `1.2e-9` off.

    From `dof = 30`, `variance` is an asymptotic series in `1 / dof` and `mean` is `sqrt(dof - variance)`. Below it,
    both recur down from `dof + 2` with no cancellation. The two hold `8e-16` relative from `dof = 1e-300` to `1e300`.
    `scipy`'s `var` is `dof - mean^2`, `6.1e-12` absolute off at `dof = 100` and `1.1e-5` relative at `dof = 1e10`.

    `entropy` is its direct form below `dof = 30`, `1.7e-13` relative worst near `dof = 28`, and an asymptotic series
    from it, `2e-16`. It crosses `0` near `dof = 0.4546`, where it loses its relative digits. The audited range is `dof`
    in `1e-300` to `2e8` for the value-keyed methods, to `1e300` for the moments.

* **`StudentsT` reads the same log-space incomplete beta as `Beta`'s log tails**, at `x = dof / (dof + t^2)`. It forms
  `y = t^2 / (dof + t^2)` separately and not as `1 - x`, and solves its own inverse. `statrs`' `StudentsT` switches to
  the normal from `dof = 1e8` and squares the standardised point, and `scipy` does the latter too: `t(1).sf(1e200)` is
  `0.0` there and `StudentsT(1.0).sf(1e200)` is `3.18e-201` here. Past `ln(t^2 / dof) = 690` the tail is the leading
  term of its power series, exact to `O(x)` with `x < 1e-300`. Three limits hold inside the audited range:

    * `pdf`, `cdf` and `sf` are the exponentials of their logs, as for `Gamma`: `1.6e-13` relative at
      `StudentsT(1e-3).pdf(2.3e243)`, which is `1.2e-247`.
    * `ppf` and `isf` are closed forms at `dof` `1`, `2` and `4`. Elsewhere they are a bracketed Newton iteration,
      finished by one step in `t` itself: `1.6e-13` relative at worst. The iteration solves on the log tail out to
      `q = 1/4`, and on the central mass `1 - 2q` from there, which keeps `StudentsT(3.0).ppf(0.5 + 1e-15)` relatively
      exact; `scipy`'s `t(3).ppf` is `5.8e-7` relative off at that `q`. `StudentsT(5.0).ppf(1e-300)` is `-1.57e60`;
      `scipy`'s `t(5).ppf(1e-300)` is `+inf`.
    * `entropy` is the digamma form below `dof = 20`, whose digamma difference cancels to `4.3e-15` relative just
      below it, and its asymptotic series in `1 / dof` from there.

    From `dof = 1e270` the quantile is the normal's. At a very large `dof`, `t^2 / dof` is subnormal next to the median
    and `cdf` loses digits: at `dof = 1.7e308`, `cdf(1e-8)` is `0.5`, `4e-9` below its value.

    The audited range is `dof` in `1e-3` to `1e18` and `scale` in `1e-8` to `1e8`.

* **`Poisson` reads `Gamma`'s incomplete gamma at `t = rate`**: `cdf` and `sf` are its upper and lower tails at shape
  `floor(k) + 1`. `pmf` is its prefactor at shape `k`, Stirling's form of `-rate + k ln(rate) - ln(k!)`. Written out,
  that difference cancels: `scipy`'s `logpmf` and `statrs`' `ln_pmf` are `1.1e-12` absolute off at `rate = 1e3` and
  `2.5e-7` at `rate = 1e8`. So parity against `scipy` is only meaningful below `rate ~ 1e3`. Two limits hold inside the
  audited range:

    * `pmf`, `cdf` and `sf` are the exponentials of their logs, as for `Gamma`: `1.5e-13` relative at
      `Poisson(1000).pmf(2247)`, which is `2.7e-251`.
    * Up to `k = 8`, `cdf` and `sf` read `ln Gamma(k + 2)` off `statrs`' `ln_gamma`, as `Gamma` does at those shapes:
      `4.2e-14` relative at `Poisson(0.01).sf(6)`. `pmf` reads `ln(k!)` from an exact table there instead.

    Past `2 ** 53` the shape `k + 1` of an integer `k` rounds to a neighbouring float (to `k` itself from `2 ** 54` on).
    So `cdf` / `sf` answer for a neighbouring point, off by about `pmf / cdf ~ 1 / sqrt(2 pi rate)`:
    `Poisson(1e20).cdf(1e20)` is `1.3e-11` below one half where the exact value is above it. `pmf` reads the shape
    `k` itself and is unaffected; `scipy`'s `poisson.cdf` rounds the same way. The audited range is `rate` in `1e-8`
    to `1e8`.

* **`Beta`'s density, tails and quantiles, `Binomial`'s tails and quantiles, and every value-keyed `NegativeBinomial`
  method read a log-space regularized incomplete beta**. It uses DLMF 8.17.7's power series where the first shape is at
  most `1`, and DiDonato and Morris' continued fraction (TOMS 708 `bfrac`) otherwise. From shapes of `10`, the prefactor
  is in Stirling's form, which has no `ln_gamma`-sized terms to cancel. The log probes agree with the oracle to `2e-14`
  relative.

    Its one cost is next to the mean, `x = a / (a + b)`, where the continued fraction runs longest and its rounding
    grows with the shapes: `0.2 ms` a row at `a = b = 1e12`, and `1.9 ms` and `1.5e-13` relative at `1e15`. From `a + b
    ~ 2e16` it stops at a million terms and answers `NaN` there, within `0.01` standard deviations of the mean at
    `1e17`. A quantile whose solve or search meets such a point is also `NaN`: `Beta(1e16, 1e16).median()` and a
    `Binomial` `median` there. One standard deviation away, a row takes microseconds.

    `pdf`, `pmf`, `cdf` and `sf` are the exponentials of their logs, as for `Gamma`. `Beta`'s density holds `5e-13`
    relative over random shapes to `1e9`, worst where it is near `1e-213`, and its tails `1e-13` within six standard
    deviations of the mean.

    `Beta.ppf` and `isf` are a bracketed Halley iteration in the log-odds `ln(x / (1 - x))` on the log of the smaller
    tail, finished by one Newton step in `x` itself. They hold `8.1e-14` relative at worst where the quantile is a
    normal float. The exception is shapes of about `1e-3` and below, where the rounding of `q` alone moves the quantile
    by `1.1e-16 / a`. A quantile below the smallest normal float is the root of the tail's leading term, accurate there
    for any other shape below about `1e290`.

    `Beta.entropy` is within about `3e-13` of an `mpmath` oracle over shapes from `1e-300` to `1e300`, absolute below
    magnitude `1` and relative above.

    Every `Beta` method reads `a + b`, so none is meaningful where that sum overflows: `Beta(1.5e308, 1.5e308).mean()`
    is `0`.

    The audited range is `Beta` shapes to `1e3`, plus `(1e6, 1e6)` and `(3e5, 7e5)` for the density and tails,
    `(1e8, 1e8)`, `(1e12, 1e12)` and `(2, 1e10)` for `entropy`, and `Binomial`'s `n` to `1e6`.

* **`Binomial(n, p)` reads it at `x = p`**: `sf` is `I_p(k + 1, n - k)` and `cdf` its complement, both keyed on `p`
  itself. `pmf` is Loader's saddle-point form, Stirling's formula with the `n ln n`-sized terms cancelled: it holds
  `3e-13` relative over random `n` to `1e12`, worst where `pmf` is near `1e-228`. `scipy`'s `binom.cdf` is `9.2e-9`
  relative off at `n = 1e9, p = 0.3`, and its `isf` is `ppf(1 - q)`: `binom(100, 0.5).isf(1e-17)` is `100` there and
  `90` here. As for `Poisson`, past `n = 2 ** 53` the tails' shapes round to neighbouring floats; `pmf`
  keeps `n` and `n - k` exact.

    `entropy` is read at the smaller of `p` and `1 - p`. Below a variance `v = n p (1 - p)` of `1000`, it is the support
    sum from the mode outward. From there it is the asymptotic series in `1 / v` to four terms, truncated `7e-17`
    relative at the switch. Both meet an `mpmath` oracle to `1e-14` relative on every pinned row, either side of the
    switch and out to `n = 2 ** 64 - 1`.

* **`NegativeBinomial(r, p)` reads that incomplete beta at `x = p`**: `cdf` is `I_p(r, k + 1)` and `sf` its complement,
  both keyed on `p` itself, and `pmf` is its prefactor at shapes `(r, k)` over `k`. `scipy`'s `logpmf` is a `gammaln`
  difference, `7.3e-11` absolute off at `r = 300, p = 0.01`, so parity against it is looser than the oracle there. As
  for `Poisson`, past `2 ** 53` the shape `k + 1` of an integer `k` rounds to a neighbouring float.

    The audited range is `r` in `1e-8` to `1e3` against `p` in `1e-8` to `1 - 1e-8`, and `r` of `1e6` and `1e8` at
    `p = 0.3` and `1 - 1e-8`: elsewhere at those `r` the oracle's hypergeometric series does not return. `entropy`
    raises `NotImplementedError`: it has no closed form, and the support sum costs `O(sd)` terms a row.

* **`UInt64` range, for a discrete sample**: `Geometric.sample` draws a trial count, which averages `1 / p`. A small
  enough `p` puts the draw past `u64::MAX`, where it saturates. A single draw does so with probability
  `exp(-u64::MAX * p)`: negligible at `p = 1e-18`, 16% at `1e-19` and 83% at `1e-20`. `mean()` and the other moments are
  `Float64` and stay exact far past that.

    `Poisson.sample` / `samples` raise `ComputeError` for a `rate` above `1.844e19` instead. A draw averages `rate`, so
    past it nearly every draw would saturate to the same count. The value-keyed methods still answer there.

    `NegativeBinomial.sample` / `samples` draw a Poisson count at a Gamma rate, so they refuse a mean `r (1 - p) / p`
    above `1.844e19` the same way. They also raise `ComputeError` if a single draw's rate still passes that limit, which
    a small `r` makes possible below that mean: at `r = 1e-3` and a mean of `1e17`, about one draw in 780. No draw
    saturates.

    No other sampler has a reachable limit: `Bernoulli` is `Boolean` and `Binomial`'s count is bounded by `n`.

* **`fit` on nearly constant data, for `Beta`, `Gamma` and `InverseGamma`**: the shapes grow as the inverse square of
  the relative spread. They stay within `1e-14` relative of a 60-digit solve on the same doubles, up to shapes of `1e12`,
  because `fit` averages `d - ln(1 + d)` over the relative deviations `d` instead of subtracting `mean(ln(x))` from
  `ln(mean(x))`. The rounding of the data itself is not recoverable: at a shape of `1e12` the values differ from each
  other only in their last ten digits.

* **`fit` for `LogNormal` with a fixed `mu`, on values next to `exp(mu)`**: `exp(mu)` is rounded, so `ln(x) - mu` has few
  correct digits there, and a group of copies of it can have a `sigma` near `1e-16` instead of no estimate.

* **`fit` for `Gumbel` with a fixed `scale` much larger than the spread of the sample**: `loc` is exact to about `1e-16`
  of the `scale`, not of itself. On the values 1, 2 and 4 its relative error is `3e-11` at a `scale` of `1e6`. Likewise,
  the relative error of `scale` for `Weibull` with a fixed `shape` is about `1e-16 / shape`.

* **`fit` for `Beta` with a fixed shape below about `1e-7`, on values next to the end that this shape governs**: on
  `1 - 1e-12` and `1 - 3e-12`, the relative error of `a` is `1e-8` at `b = 1e-12` and `7e-13` at `b = 1e-9`.

* **`fit` for `StudentsT` can miss a narrow local maximum**: it looks for them on a grid of `dof`, with 64 equal steps of
  `1 / dof` above `dof = 1` and steps of 2% below it, and then solves inside one step. A maximum and a minimum inside
  the same step stay unseen. Against a grid with 1024 steps and 0.5%, 1 of 40,000 samples gave another estimate.

* **`fit` for `Cauchy` and `StudentsT` on two distant halves**: the likelihood is nearly flat between two groups of equal
  size, so the estimate loses digits as their distance grows next to the spread inside each. Relative to the scale, the
  largest error seen for `Cauchy` is `1e-11` at a ratio of `1e3`, `2e-9` at `1e6`, `9e-6` at `1e9` and `3e-3` at `1e12`.
  Past `1e14`, both can raise that the solve did not converge.
  `StudentsT` with a fixed `dof` has the same limit where a share of `dof / (dof + 1)` of the values is in one of the
  groups: `9e-11` at `1e6`, `1e-7` at `1e9` and `2e-4` at `1e12`. It does not raise farther apart: the `scale` is then
  too small, by up to half at a ratio of `1e15` and by a factor of 2 to 6 at `1e16`.

* **`fit` for `StudentsT` on values that span tens of orders of magnitude**: the estimate has a `dof` near `0.03` and a
  `scale` that is tiny next to most of the values, whose rounding it then feels. On log-normal samples with `sigma = 16`,
  `loc` and `scale` were typically `4e-5` of the scale away from a 60-digit solve at the same `dof`, and at most `2e-2`.

* **`fit` for `Triangular` on values closer to an end of the sample than about `1e-308` of its range**: the fit counts them
  as that end. At the upper end, the density at the largest value can then be `0`, and the `log_likelihood` of
  `diagnostics=True` is `-inf`.

* **`fit` for `NegativeBinomial` next to its `Poisson` limit**: `r` depends on the small excess of the variance over the
  mean, so its relative error grows to about `3e-16 * r / mean`.

## What to do if you find a defect

Fix the algorithm, or document the caveat here with a regime and a magnitude. Do not add a runtime warning, because it
cannot fire per-row from inside the engine. See
[Contributing > Numerical stability](../contributing.md#numerical-stability) for the rules that a new distribution must
satisfy.
