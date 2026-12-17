"""Tail-accuracy audit of the shipped distributions against an `mpmath` oracle at 50 digits.

    make audit                                                        # full sweep + report
    uv run --group tools -m tools.accuracy.audit beta binomial        # a subset of distributions
    uv run --group tools -m tools.accuracy.audit --samples 200        # deeper random sampling

The test suite cannot find what this looks for, by construction: parity grids are finite and
"reasonable", `scipy` is not a valid oracle in the tails (its own `logcdf` / `logsf` are naive for
the incomplete-beta family, so parity *passes* while both libraries return `-inf`), and the property
suite asserts shape rather than accuracy. So the oracle here is `mpmath` at `dps = 50`, and every
`log_*` oracle takes its logarithm **inside** the high-precision context, which is what lets the
audit see a `-inf` that should have been `-1376`.

Each probe is classified, not just measured: a single relative-error number is not actionable, and
it is meaningless in the case that matters most:

| Category | Meaning |
| --- | --- |
| `OK` | within the tolerance the method claims |
| `UNDERFLOW` | we saturate to `-inf` / `0.0` where the oracle is finite and representable |
| `DEGRADED` | both finite, relative error exceeds the claimed tolerance |
| `SIGN` / `NAN` | wrong sign, or `NaN` / null where the oracle is finite |
| `ORACLE_UNAVAILABLE` | mpmath did not converge; never silently a pass |

Probes are the a priori danger points, plus log-uniform random sampling spanning the representable
range of the input, plus the parameter sweep. The random spread is not decoration: it is the
mechanism that caught the `Gamma` `ppf` defect at `q ~ 1e-6`, a point no curated grid contained.
The RNG is seeded from a constant, so a finding can be re-probed.

Two self-tests calibrate the instrument and run on every invocation (`--no-controls` to skip):
a **positive control** that must be reported as a defect (if the tool cannot see one we already
know exists, every clean result it produces is worthless) and a **negative control** on a path that
was hardened and must therefore read `OK`.

Probes are constructed in units of the distribution's own scale (`mu + k * sigma`, `exp(mu + k *
sigma)`, `t / rate`), so the evaluation point is representable at full precision and the audit
measures the library's arithmetic rather than the rounding of a badly-chosen literal.
"""

# ruff: noqa: T201, S311

from __future__ import annotations

import inspect
import math
import random
import sys
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Concatenate, Literal, NamedTuple, ParamSpec, TypeVar, cast

import mpmath as mp
import polars as pl
from cyclopts import App, Parameter
from rich.console import Console
from rich.table import Table

import polars_stats as ps
from polars_stats import (
    Bernoulli,
    Beta,
    Binomial,
    Cauchy,
    Chi,
    ChiSquared,
    ContinuousDistribution,
    DiscreteDistribution,
    DiscreteUniform,
    Exponential,
    Gamma,
    Geometric,
    Gumbel,
    InverseGamma,
    Laplace,
    LogNormal,
    NegativeBinomial,
    Normal,
    Pareto,
    Poisson,
    StudentsT,
    Triangular,
    Uniform,
    Weibull,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping, Sequence

DPS = 50
"""Oracle working precision. Every reference value, and every logarithm of one, is computed here."""

mp.mp.dps = DPS

SMALLEST_SUBNORMAL = mp.mpf(2) ** -1074
"""Below this an oracle value has no `float64` representation, so returning `0.0` is correct."""

SMALLEST_NORMAL = mp.mpf(sys.float_info.min)
"""Below this `float64` degrades gradually, so a *relative* tolerance is not achievable; see
[`classify`]."""

LARGEST_FINITE = mp.mpf(sys.float_info.max)
"""Above this an oracle value has no finite `float64`, so returning `inf` is correct."""

LN_LARGEST_FINITE = math.log(sys.float_info.max)
"""The largest exponent `math.exp` returns a finite value for."""

SUBNORMAL_ULPS = 2
"""Slack allowed on a subnormal result, in units of the one spacing it has left."""

DEFAULT_SEED = 20260807
DEFAULT_SAMPLES = 40
DEFAULT_OUTPUT = Path("audit-findings.md")

CLOSED_FORM_RTOL = 1e-12
"""Elementary closed forms: arithmetic, `exp` / `log` of a well-scaled argument."""

SPECIAL_RTOL = 1e-10
"""Special-function methods: incomplete beta, `erfc_inv`, digamma."""

ERF_RTOL = 2e-10
"""`erfc`-backed methods. Measured, not aspirational: `statrs`' `erfc` holds `1.02e-10` relative at
the worst probe in the sweep, so a `1e-10` claim is the one thing that would be wrong here."""

LOG_RTOL = 1e-9
"""Log-scale methods, where a log-gamma prefactor sets the achievable number of digits."""

ENTROPY_SUM_RTOL = 1e-8
"""Binomial's support-sum entropy. `statrs`' `ln_pmf` composes `ln_binomial` with `(n - k) * (1 - p).ln()`,
measured at `5.0e-9`, and the entropy accumulates `n + 1` such terms."""

DISCRETE_PPF_RTOL = 1e-6
"""Discrete `ppf`: a binary search resolved to the cdf's own precision at a step boundary."""

Category = Literal["OK", "UNDERFLOW", "DEGRADED", "SIGN", "NAN", "PANIC", "ORACLE_UNAVAILABLE"]
CATEGORIES: tuple[Category, ...] = ("OK", "PANIC", "UNDERFLOW", "SIGN", "NAN", "DEGRADED", "ORACLE_UNAVAILABLE")
"""`PANIC` is not in the audit's original category table: a probe that aborts the whole query is
materially worse than one that returns a wrong number, so it does not belong under `NAN`."""

Params = tuple[float, ...]
AuditedMethodName = Literal[
    "pdf",
    "log_pdf",
    "pmf",
    "log_pmf",
    "cdf",
    "log_cdf",
    "sf",
    "log_sf",
    "ppf",
    "isf",
    "mean",
    "variance",
    "std",
    "median",
    "entropy",
]
"""Every method the audit can probe: the value-keyed ones and the moments, each a public method name."""
Origin = Literal["danger", "random", "moment"]
"""Why a probe exists: a curated danger point, a random sample, or a method with no point at all."""

Point = tuple[float, Origin]
Oracle = Callable[[Params, float], mp.mpf]
SeededOracle = Callable[[Params, float, float], mp.mpf]
"""An inverse with no closed form, refined from the library's own answer; see [`solve_monotone`]."""
Points = Callable[[Params, random.Random, int], list[Point]]


class OracleUnavailableError(Exception):
    """The oracle cannot produce a trustworthy value for this probe.

    Raised rather than returned so an unavailable oracle can never be mistaken for a pass; the
    caller records the reason in the report.
    """


# Small mpmath helpers.


def ln(value: mp.mpf) -> mp.mpf:
    """Natural log with `ln(0) = -inf`, the limit every `log_*` method returns there."""
    return mp.ninf if value == 0 else mp.log(value)


def real(value: mp.mpf) -> mp.mpf:
    """Drop the negligible imaginary residue `betainc` or a root-finder can leave on a real value."""
    if not isinstance(value, mp.mpc):
        return value
    if abs(value.imag) > abs(value.real) * mp.mpf(10) ** -30:
        msg = f"oracle returned a genuinely complex value ({mp.nstr(value, 8)})"
        raise OracleUnavailableError(msg)
    return value.real


EXP_STALLS_ABOVE = mp.mpf(10) ** 6
"""Past this `t`, `exp(-t)` has a million-digit exponent and `mpmath` stalls on it; it is `0` for every
classification the audit makes, since anything below the smallest subnormal reads the same."""


def exp_neg(t: mp.mpf) -> mp.mpf:
    """`exp(-t)`, cut to `0` past [`EXP_STALLS_ABOVE`]."""
    return mp.mpf(0) if t > EXP_STALLS_ABOVE else mp.e ** (-t)


def z_score(params: Params, x: float) -> mp.mpf:
    """`(x - location) / scale` at oracle precision, for any `(location, scale)` parameter pair."""
    location, scale = params
    return (mp.mpf(x) - mp.mpf(location)) / mp.mpf(scale)


def one_minus_exp_neg(t: mp.mpf) -> mp.mpf:
    """`-expm1(-t)`, cut to `1` past [`EXP_STALLS_ABOVE`]; never `1 - exp(-t)`, which cancels at 50 digits too."""
    return mp.mpf(1) if t > EXP_STALLS_ABOVE else -mp.expm1(-t)


def solve_monotone(residual: Callable[[mp.mpf], mp.mpf], seed: float) -> mp.mpf:
    """Root of a strictly monotone `residual`, refined from `seed` by the secant method.

    The seed is the library's own answer, which makes this fast, and safe to seed that way: on a
    strictly monotone function the root is unique, so a converged root is the true one no matter
    how bad the seed was. Convergence is verified rather than assumed.
    """
    if not math.isfinite(seed):
        msg = f"no finite seed to refine (library returned {seed})"
        raise OracleUnavailableError(msg)
    try:
        root = real(mp.findroot(residual, mp.mpf(seed), solver="secant", tol=mp.mpf(10) ** -40))
        if abs(real(residual(root))) > mp.mpf(10) ** -20:
            msg = "secant converged to a point that is not a root"
            raise OracleUnavailableError(msg)  # noqa: TRY301
    except OracleUnavailableError:
        raise
    except Exception as exc:
        msg = f"secant did not converge ({type(exc).__name__})"
        raise OracleUnavailableError(msg) from exc
    return root


def smallest_satisfying(n: int, holds: Callable[[int], bool], *, lo: int = 0) -> mp.mpf:
    """Smallest `k` in `[lo, n]` where a monotone `holds` turns true: the discrete [`solve_monotone`].

    Shared by `ppf` and `isf`, which differ only in the predicate. A discrete inverse is where no
    tolerance absorbs an off-by-one (see [`bernoulli_ppf`]), so the index arithmetic exists once.
    """
    hi = n
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if holds(mid):
            hi = mid
        else:
            lo = mid + 1
    return mp.mpf(lo)


def smallest_from(start: int, holds: Callable[[int], bool]) -> mp.mpf:
    """[`smallest_satisfying`] over `k >= 0` with no upper bound, bracketed by galloping outward from `start`.

    Seeded from the library's answer, a correct one costs two evaluations, at it and at its predecessor. Python
    integers keep the search exact at any `k`, where the library's own search runs in `float64`.
    """
    step = 1
    if holds(start):
        hi = start
        while hi - step >= 0 and holds(hi - step):
            hi -= step
            step *= 2
        return smallest_satisfying(hi, holds, lo=max(hi - step + 1, 0))
    lo = start
    while not holds(lo + step):
        lo += step
        step *= 2
    return smallest_satisfying(lo + step, holds, lo=lo + 1)


# Normal and LogNormal oracles.


def std_normal_quantile(q: mp.mpf) -> mp.mpf:
    """`sqrt(2) * erfinv(2q - 1)`, at enough working precision for a deep-tail `q`.

    At the audit's own 50 digits `2q - 1` rounds to exactly `-1` for `q` below ~1e-50 and `erfinv`
    returns `-inf`, so the working precision tracks the tail's depth. Widening precision is the
    documented response to an oracle that cannot resolve a probe.
    """
    if q <= 0:
        return mp.ninf
    if q >= 1:
        return mp.inf
    tail = min(q, 1 - q)
    extra = max(0, int(-mp.log10(tail)) + 10)
    with mp.workdps(DPS + extra):
        return mp.sqrt(2) * mp.erfinv(2 * q - 1)


def normal_cdf(params: Params, x: float) -> mp.mpf:
    """`0.5 * erfc(-z / sqrt(2))`."""
    return mp.erfc(-z_score(params, x) / mp.sqrt(2)) / 2


def normal_sf(params: Params, x: float) -> mp.mpf:
    """`0.5 * erfc(z / sqrt(2))`."""
    return mp.erfc(z_score(params, x) / mp.sqrt(2)) / 2


def normal_pdf(params: Params, x: float) -> mp.mpf:
    """`exp(-z^2 / 2) / (sigma * sqrt(2 pi))`."""
    z = z_score(params, x)
    return mp.e ** (-z * z / 2) / (mp.mpf(params[1]) * mp.sqrt(2 * mp.pi))


def normal_log_pdf(params: Params, x: float) -> mp.mpf:
    """`-z^2 / 2 - ln(sigma) - ln(2 pi) / 2`."""
    z = z_score(params, x)
    return -z * z / 2 - mp.log(mp.mpf(params[1])) - mp.log(2 * mp.pi) / 2


def normal_ppf(params: Params, q: float) -> mp.mpf:
    """`mu + sigma * Phi^-1(q)`."""
    mu, sigma = params
    return mp.mpf(mu) + mp.mpf(sigma) * std_normal_quantile(mp.mpf(q))


def normal_isf(params: Params, q: float) -> mp.mpf:
    """`mu - sigma * Phi^-1(q)`, the exact inverse survival function.

    Deliberately *not* the library's `ppf(1 - q)` composition: the audit measures that composition
    against the true value, which is how the complement's rounding floor gets a number.
    """
    mu, sigma = params
    return mp.mpf(mu) - mp.mpf(sigma) * std_normal_quantile(mp.mpf(q))


def normal_entropy(params: Params, _x: float) -> mp.mpf:
    """`0.5 * ln(2 pi e sigma^2)`."""
    return mp.log(2 * mp.pi * mp.e * mp.mpf(params[1]) ** 2) / 2


def logz_score(params: Params, x: float) -> mp.mpf:
    """Standardised `(ln x - mu) / sigma`; the caller guards `x > 0`."""
    mu, sigma = params
    return (mp.log(mp.mpf(x)) - mp.mpf(mu)) / mp.mpf(sigma)


def lognormal_cdf(params: Params, x: float) -> mp.mpf:
    """`0` at/below the support, else the underlying normal's cdf at `ln x`."""
    return mp.mpf(0) if x <= 0 else mp.erfc(-logz_score(params, x) / mp.sqrt(2)) / 2


def lognormal_sf(params: Params, x: float) -> mp.mpf:
    """`1` at/below the support, else the underlying normal's sf at `ln x`."""
    return mp.mpf(1) if x <= 0 else mp.erfc(logz_score(params, x) / mp.sqrt(2)) / 2


def lognormal_pdf(params: Params, x: float) -> mp.mpf:
    """`exp(-z^2 / 2) / (x sigma sqrt(2 pi))`, `0` at/below the support."""
    if x <= 0:
        return mp.mpf(0)
    z = logz_score(params, x)
    return mp.e ** (-z * z / 2) / (mp.mpf(x) * mp.mpf(params[1]) * mp.sqrt(2 * mp.pi))


def lognormal_log_pdf(params: Params, x: float) -> mp.mpf:
    """`-z^2 / 2 - ln x - ln(sigma) - ln(2 pi) / 2`, `-inf` at/below the support."""
    if x <= 0:
        return mp.ninf
    z = logz_score(params, x)
    return -z * z / 2 - mp.log(mp.mpf(x)) - mp.log(mp.mpf(params[1])) - mp.log(2 * mp.pi) / 2


def lognormal_ppf(params: Params, q: float) -> mp.mpf:
    """`exp(mu + sigma Phi^-1(q))`."""
    mu, sigma = params
    return mp.e ** (mp.mpf(mu) + mp.mpf(sigma) * std_normal_quantile(mp.mpf(q)))


def lognormal_isf(params: Params, q: float) -> mp.mpf:
    """`exp(mu - sigma Phi^-1(q))`; see [`normal_isf`] for why the exact form is the oracle."""
    mu, sigma = params
    return mp.e ** (mp.mpf(mu) - mp.mpf(sigma) * std_normal_quantile(mp.mpf(q)))


# Exponential and Uniform oracles. These two are the elementary controls and should come back clean.


def exponential_cdf(params: Params, x: float) -> mp.mpf:
    """`-expm1(-rate x)` on the support, `0` below it."""
    return mp.mpf(0) if x < 0 else -mp.expm1(-mp.mpf(params[0]) * mp.mpf(x))


def exponential_sf(params: Params, x: float) -> mp.mpf:
    """`exp(-rate x)` on the support, `1` below it."""
    return mp.mpf(1) if x < 0 else mp.e ** (-mp.mpf(params[0]) * mp.mpf(x))


def exponential_pdf(params: Params, x: float) -> mp.mpf:
    """`rate exp(-rate x)` on the support, `0` below it."""
    return mp.mpf(0) if x < 0 else mp.mpf(params[0]) * mp.e ** (-mp.mpf(params[0]) * mp.mpf(x))


def exponential_log_pdf(params: Params, x: float) -> mp.mpf:
    """`ln(rate) - rate x` on the support, `-inf` below it."""
    return mp.ninf if x < 0 else mp.log(mp.mpf(params[0])) - mp.mpf(params[0]) * mp.mpf(x)


def exponential_log_sf(params: Params, x: float) -> mp.mpf:
    """`-rate x` on the support, `0` below it."""
    return mp.mpf(0) if x < 0 else -mp.mpf(params[0]) * mp.mpf(x)


def exponential_ppf(params: Params, q: float) -> mp.mpf:
    """`-log1p(-q) / rate`."""
    return mp.inf if q >= 1 else -mp.log1p(-mp.mpf(q)) / mp.mpf(params[0])


def exponential_isf(params: Params, q: float) -> mp.mpf:
    """`-ln(q) / rate`, the exact inverse survival function."""
    return -ln(mp.mpf(q)) / mp.mpf(params[0])


def uniform_span(params: Params) -> tuple[mp.mpf, mp.mpf, mp.mpf]:
    """`(lo, hi, width)` at oracle precision."""
    lo, hi = mp.mpf(params[0]), mp.mpf(params[1])
    return lo, hi, hi - lo


def uniform_cdf(params: Params, x: float) -> mp.mpf:
    """`(x - lo) / width`, clamped; `1` at/above `hi`, matching the closed-form hook."""
    lo, hi, width = uniform_span(params)
    if x < lo:
        return mp.mpf(0)
    return mp.mpf(1) if x >= hi else (mp.mpf(x) - lo) / width


def uniform_sf(params: Params, x: float) -> mp.mpf:
    """`(hi - x) / width`, clamped; `0` at/above `hi`."""
    lo, hi, width = uniform_span(params)
    if x < lo:
        return mp.mpf(1)
    return mp.mpf(0) if x >= hi else (hi - mp.mpf(x)) / width


def uniform_pdf(params: Params, x: float) -> mp.mpf:
    """`1 / width` on the closed support, `0` outside."""
    lo, hi, width = uniform_span(params)
    return 1 / width if lo <= x <= hi else mp.mpf(0)


def uniform_log_pdf(params: Params, x: float) -> mp.mpf:
    """`-ln(width)` on the closed support, `-inf` outside."""
    lo, hi, width = uniform_span(params)
    return -mp.log(width) if lo <= x <= hi else mp.ninf


def uniform_ppf(params: Params, q: float) -> mp.mpf:
    """`lo + q * width`."""
    lo, _, width = uniform_span(params)
    return lo + mp.mpf(q) * width


def uniform_isf(params: Params, q: float) -> mp.mpf:
    """`hi - q * width`, the exact inverse survival function."""
    _, hi, width = uniform_span(params)
    return hi - mp.mpf(q) * width


# Triangular oracles. Every method is elementary, so this is a control like Uniform. `params` is `(min, mode, max)`;
# each mass is its tail from the near end or a sum of non-negative terms, never `1 -` the other, and each quantile is
# read from its own end, since `1 - sqrt(1 - q)` is `0` at 50 digits for `q = 1e-300`.


class TriangleSpans(NamedTuple):
    """`(min, mode, max)` and the widths `max - min`, `mode - min`, `max - mode`, at oracle precision."""

    lo: mp.mpf
    mode: mp.mpf
    hi: mp.mpf
    width: mp.mpf
    below: mp.mpf
    above: mp.mpf


def triangular_span(params: Params) -> TriangleSpans:
    """[`TriangleSpans`] of `params`."""
    lo, mode, hi = (mp.mpf(v) for v in params)
    return TriangleSpans(lo, mode, hi, hi - lo, mode - lo, hi - mode)


def triangular_pdf(params: Params, x: float) -> mp.mpf:
    """`2 (x - min) / (width below)` up to the mode, `2 (max - x) / (width above)` past it, `2 / width` on it."""
    lo, mode, hi, width, below, above = triangular_span(params)
    if x < lo or x > hi:
        return mp.mpf(0)
    if x == mode:
        return cast("mp.mpf", 2 / width)
    rise = (mp.mpf(x) - lo) / below if x < mode else (hi - mp.mpf(x)) / above
    return cast("mp.mpf", 2 * rise / width)


def triangular_log_pdf(params: Params, x: float) -> mp.mpf:
    """`ln` of [`triangular_pdf`] at oracle precision."""
    return ln(triangular_pdf(params, x))


def triangular_cdf(params: Params, x: float) -> mp.mpf:
    """The mass below `x`.

    `(x - min)^2 / (width below)` up to the mode, `below / width + (x - mode) (above + max - x) / (width above)` on.
    """
    lo, mode, hi, width, below, above = triangular_span(params)
    if x <= lo:
        return mp.mpf(0)
    if x >= hi:
        return mp.mpf(1)
    if x <= mode:
        return (mp.mpf(x) - lo) ** 2 / (width * below)
    return below / width + (mp.mpf(x) - mode) * (above + hi - mp.mpf(x)) / (width * above)


def triangular_sf(params: Params, x: float) -> mp.mpf:
    """The mirror of [`triangular_cdf`]."""
    lo, mode, hi, width, below, above = triangular_span(params)
    if x <= lo:
        return mp.mpf(1)
    if x >= hi:
        return mp.mpf(0)
    if x >= mode:
        return (hi - mp.mpf(x)) ** 2 / (width * above)
    return above / width + (mode - mp.mpf(x)) * (below + mp.mpf(x) - lo) / (width * below)


def _triangular_quantile(near: mp.mpf, sign: int, width: mp.mpf, span: mp.mpf, other_span: mp.mpf, q: float) -> mp.mpf:
    """The point `q` of mass in from `near`.

    `near + sign sqrt(q width span)` on the near piece; on the far one, the far end's `far - sign sqrt((1 - q) width
    other_span)` rewritten as a distance from `near`.
    """
    q_mp = mp.mpf(q)
    if q_mp * width <= span:
        return near + sign * mp.sqrt(q_mp * width * span)
    return near + sign * width * (span + q_mp * other_span) / (width + mp.sqrt((1 - q_mp) * width * other_span))


def triangular_ppf(params: Params, q: float) -> mp.mpf:
    """The point with mass `q` below it."""
    t = triangular_span(params)
    return _triangular_quantile(t.lo, 1, t.width, t.below, t.above, q)


def triangular_isf(params: Params, q: float) -> mp.mpf:
    """The point with mass `q` above it, solved on `q` itself."""
    t = triangular_span(params)
    return _triangular_quantile(t.hi, -1, t.width, t.above, t.below, q)


def triangular_variance(params: Params, _x: float) -> mp.mpf:
    """`(width^2 - below above) / 18`."""
    t = triangular_span(params)
    return (t.width**2 - t.below * t.above) / 18


def triangular_median(params: Params, _x: float) -> mp.mpf:
    """`min + sqrt(width below / 2)` with the mode in the upper half, else `max - sqrt(width above / 2)`."""
    t = triangular_span(params)
    if 2 * t.below >= t.width:
        return t.lo + mp.sqrt(t.width * t.below / 2)
    return t.hi - mp.sqrt(t.width * t.above / 2)


def triangular_entropy(params: Params, _x: float) -> mp.mpf:
    """`1/2 + ln(width / 2)`."""
    return cast("mp.mpf", mp.mpf(0.5) + mp.log(triangular_span(params).width / 2))


# Cauchy oracles. Every method is elementary, so this is a control like Exponential and Uniform. Its
# one regime of its own is that the tail never underflows (`sf ~ 1 / (pi z)` is representable to
# `z ~ 1e307`), so every decade of `z` is a live probe of the arctangent cancellation.


def cauchy_pdf(params: Params, x: float) -> mp.mpf:
    """`1 / (pi scale (1 + z^2))`."""
    z = z_score(params, x)
    return 1 / (mp.pi * mp.mpf(params[1]) * (1 + z * z))


def cauchy_log_pdf(params: Params, x: float) -> mp.mpf:
    """`-(ln(pi scale) + log1p(z^2))`."""
    z = z_score(params, x)
    return -(mp.log(mp.pi * mp.mpf(params[1])) + mp.log1p(z * z))


def cauchy_cdf(params: Params, x: float) -> mp.mpf:
    """`1/2 + atan(z) / pi`, as `atan2(1, -z) / pi` so the lower tail keeps relative precision at 50 digits too."""
    return mp.atan2(1, -z_score(params, x)) / mp.pi


def cauchy_sf(params: Params, x: float) -> mp.mpf:
    """`1/2 - atan(z) / pi`, as `atan2(1, z) / pi`; see [`cauchy_cdf`]."""
    return mp.atan2(1, z_score(params, x)) / mp.pi


def cauchy_ppf(params: Params, q: float) -> mp.mpf:
    """`loc + scale tan(pi (q - 1/2))`, as `-cot(pi q)` below the median and `cot(pi (1 - q))` above it.

    The literal form loses `q` entirely below `q ~ 1e-50` at the oracle's own precision, the same
    cancellation the library avoids at 16 digits. `1 - q` is exact for a float64 `q` above `1/2`.
    """
    loc, scale = mp.mpf(params[0]), mp.mpf(params[1])
    if q <= 0:
        return mp.ninf
    if q >= 1:
        return mp.inf
    quantile, half = mp.mpf(q), mp.mpf(0.5)
    if quantile == half:
        # `cot(pi / 2)` at 50 digits is `~5e-52`, not `0`; the median is `loc` exactly.
        return loc
    if quantile < half:
        return loc - scale * mp.cot(mp.pi * quantile)
    return loc + scale * mp.cot(mp.pi * (1 - quantile))


def cauchy_isf(params: Params, q: float) -> mp.mpf:
    """`2 loc - ppf(q)`, the exact inverse survival function (see [`normal_isf`])."""
    ppf = cauchy_ppf(params, q)
    return 2 * mp.mpf(params[0]) - ppf if mp.isfinite(ppf) else -ppf


def undefined_moment(_params: Params, _x: float) -> mp.mpf:
    """`nan`, which [`classify`] reads as "only a null is acceptable here"."""
    return mp.nan


def cauchy_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """`loc +- scale k`, `k` on a grid to `1e300` and log-uniform over the whole representable range.

    The tail never underflows, so unlike the Normal sweep there is no point past which `cdf` / `sf`
    stop answering; `pdf` still leaves range near `|k| ~ 3.6e161`, where only `log_pdf` answers.
    Every decade of `k` probes the `0.5 - atan(k) / pi` cancellation, and past `k ~ 1.3e154` the
    squared standardised point overflowing inside `pdf` / `log_pdf`. A probe whose `scale * k`
    overflows the point itself is dropped.
    """
    loc, scale = params
    points: list[Point] = [(loc, "danger")]
    for k in (*SIGMA_GRID[1:], 1e4, 1e8, 1e12, 1e16, 1e100, 1e154, 1e200, 1e300):
        points.extend(((loc + scale * k, "danger"), (loc - scale * k, "danger")))
    for _ in range(count):
        k = 10.0 ** rng.uniform(-8.0, 300.0)
        points.extend(((loc + scale * k, "random"), (loc - scale * k, "random")))
    return [(x, origin) for x, origin in points if math.isfinite(x)]


# Laplace oracles. Every method is elementary, so this is a control like Cauchy. The tail is `exp(-|z|) / 2`, so
# past `|z| ~ 745` only the log methods still answer, and the oracles read their exponent rather than logging the mass.


def laplace_pdf(params: Params, x: float) -> mp.mpf:
    """`exp(-|z|) / (2 scale)`."""
    return exp_neg(abs(z_score(params, x))) / (2 * mp.mpf(params[1]))


def laplace_log_pdf(params: Params, x: float) -> mp.mpf:
    """`-|z| - ln(2 scale)`."""
    return -abs(z_score(params, x)) - mp.log(2 * mp.mpf(params[1]))


def laplace_cdf(params: Params, x: float) -> mp.mpf:
    """`exp(z) / 2` up to the median, `1 - exp(-z) / 2` above it."""
    z = z_score(params, x)
    return exp_neg(-z) / 2 if z <= 0 else 1 - exp_neg(z) / 2


def laplace_sf(params: Params, x: float) -> mp.mpf:
    """[`laplace_cdf`] mirrored about `loc`; negating `loc` and `x` is exact, so the oracle stays exact."""
    return laplace_cdf((-params[0], params[1]), -x)


def laplace_log_cdf(params: Params, x: float) -> mp.mpf:
    """`z - ln 2` up to the median, `log1p(-exp(-z) / 2)` above it: never the log of a mass that has left range."""
    z = z_score(params, x)
    return z - mp.log(2) if z <= 0 else mp.log1p(-exp_neg(z) / 2)


def laplace_log_sf(params: Params, x: float) -> mp.mpf:
    """[`laplace_log_cdf`] mirrored about `loc`."""
    return laplace_log_cdf((-params[0], params[1]), -x)


def laplace_ppf(params: Params, q: float) -> mp.mpf:
    """`loc + scale ln(2 q)` up to the median, `loc - scale ln(2 (1 - q))` above it."""
    loc, scale = mp.mpf(params[0]), mp.mpf(params[1])
    if q <= 0:
        return mp.ninf
    if q >= 1:
        return mp.inf
    quantile = mp.mpf(q)
    if quantile <= mp.mpf(0.5):
        return loc + scale * mp.log(2 * quantile)
    return loc - scale * mp.log(2 * (1 - quantile))


def laplace_isf(params: Params, q: float) -> mp.mpf:
    """`2 loc - ppf(q)`, the exact inverse survival function (see [`normal_isf`])."""
    ppf = laplace_ppf(params, q)
    return 2 * mp.mpf(params[0]) - ppf if mp.isfinite(ppf) else -ppf


# Gumbel oracles. Every method is elementary in `w = exp(-z)`, so this is a control like Laplace. `w` overflows
# below `z ~ -709`, where only `log_cdf` and `log_pdf` still carry a finite magnitude, and underflows above `z ~ 745`,
# where only `log_sf` and `log_pdf` do; the oracles read `-z` there rather than logging a mass that has left range.


def gumbel_w(params: Params, x: float) -> mp.mpf:
    """`exp(-z)`, `inf` past [`EXP_STALLS_ABOVE`] on the left, where `mpmath` would stall, and `0` on the right."""
    z = z_score(params, x)
    return mp.inf if -z > EXP_STALLS_ABOVE else exp_neg(z)


def gumbel_pdf(params: Params, x: float) -> mp.mpf:
    """`w exp(-w) / scale`."""
    w = gumbel_w(params, x)
    return mp.mpf(0) if mp.isinf(w) else w * exp_neg(w) / mp.mpf(params[1])


def gumbel_log_pdf(params: Params, x: float) -> mp.mpf:
    """`-z - w - ln(scale)`."""
    return -z_score(params, x) - gumbel_w(params, x) - mp.log(mp.mpf(params[1]))


def gumbel_cdf(params: Params, x: float) -> mp.mpf:
    """`exp(-w)`."""
    return exp_neg(gumbel_w(params, x))


def gumbel_log_cdf(params: Params, x: float) -> mp.mpf:
    """`-w`."""
    return -gumbel_w(params, x)


def gumbel_sf(params: Params, x: float) -> mp.mpf:
    """`-expm1(-w)`."""
    return one_minus_exp_neg(gumbel_w(params, x))


def gumbel_log_sf(params: Params, x: float) -> mp.mpf:
    """`log1p(-exp(-w))` above `w = 1`, `ln(-expm1(-w))` below, and `-z` once `w` is cut to `0`.

    Not `ln(-expm1(-w))` throughout: `1 - exp(-w)` rounds to `1` at 50 digits too, from `w ~ 115`.
    """
    w = gumbel_w(params, x)
    if w > 1:
        return mp.log1p(-exp_neg(w))
    return -z_score(params, x) if w == 0 else mp.log(-mp.expm1(-w))


def gumbel_ppf(params: Params, q: float) -> mp.mpf:
    """`loc - scale ln(-ln q)`."""
    if q <= 0:
        return mp.ninf
    if q >= 1:
        return mp.inf
    return mp.mpf(params[0]) - mp.mpf(params[1]) * mp.log(-mp.log(mp.mpf(q)))


def gumbel_isf(params: Params, q: float) -> mp.mpf:
    """`loc - scale ln(-log1p(-q))`; `log1p`, since `1 - q` rounds to `1` at 50 digits from `q ~ 1e-50`."""
    if q <= 0:
        return mp.inf
    if q >= 1:
        return mp.ninf
    return mp.mpf(params[0]) - mp.mpf(params[1]) * mp.log(-mp.log1p(-mp.mpf(q)))


# Pareto oracles: the exponential oracles read at `t = ln(x / scale)`, which `mpmath` forms exactly.


def pareto_log_ratio(params: Params, x: float) -> mp.mpf:
    """`ln(x / scale)` at oracle precision."""
    return mp.log(mp.mpf(x) / mp.mpf(params[0]))


def pareto_pdf(params: Params, x: float) -> mp.mpf:
    """`shape / x * (scale / x)^shape` on the support, `0` below it."""
    scale, shape = params
    if x < scale:
        return mp.mpf(0)
    return mp.mpf(shape) / mp.mpf(x) * mp.e ** (-mp.mpf(shape) * pareto_log_ratio(params, x))


def pareto_log_pdf(params: Params, x: float) -> mp.mpf:
    """`ln(shape) - ln(x) - shape ln(x / scale)` on the support, `-inf` below it."""
    scale, shape = params
    if x < scale:
        return mp.ninf
    return mp.log(mp.mpf(shape)) - mp.log(mp.mpf(x)) - mp.mpf(shape) * pareto_log_ratio(params, x)


def pareto_cdf(params: Params, x: float) -> mp.mpf:
    """`-expm1(-shape ln(x / scale))` on the support, `0` below it."""
    scale, shape = params
    return mp.mpf(0) if x < scale else -mp.expm1(-mp.mpf(shape) * pareto_log_ratio(params, x))


def pareto_sf(params: Params, x: float) -> mp.mpf:
    """`(scale / x)^shape` on the support, `1` below it."""
    scale, shape = params
    return mp.mpf(1) if x < scale else mp.e ** (-mp.mpf(shape) * pareto_log_ratio(params, x))


def pareto_log_sf(params: Params, x: float) -> mp.mpf:
    """`-shape ln(x / scale)` on the support, `0` below it."""
    scale, shape = params
    return mp.mpf(0) if x < scale else -mp.mpf(shape) * pareto_log_ratio(params, x)


def pareto_ppf(params: Params, q: float) -> mp.mpf:
    """`scale (1 - q)^(-1 / shape)`, as `scale exp(-log1p(-q) / shape)`."""
    scale, shape = params
    return mp.inf if q >= 1 else mp.mpf(scale) * mp.e ** (-mp.log1p(-mp.mpf(q)) / mp.mpf(shape))


def pareto_isf(params: Params, q: float) -> mp.mpf:
    """`scale q^(-1 / shape)`; `inf` at `q = 0`."""
    scale, shape = params
    return mp.mpf(scale) * mp.e ** (-ln(mp.mpf(q)) / mp.mpf(shape))


MEAN_DIVERGES_AT_SHAPE = 1
VARIANCE_DIVERGES_AT_SHAPE = 2
"""Largest `shape` at which the mean, respectively the variance, integral still diverges."""


def pareto_mean(params: Params, _x: float) -> mp.mpf:
    """`shape scale / (shape - 1)` for `shape > 1`, else `+inf`."""
    scale, shape = mp.mpf(params[0]), mp.mpf(params[1])
    return shape * scale / (shape - 1) if shape > MEAN_DIVERGES_AT_SHAPE else mp.inf


def pareto_variance(params: Params, _x: float) -> mp.mpf:
    """`scale^2 shape / ((shape - 1)^2 (shape - 2))` for `shape > 2`, else `+inf`."""
    scale, shape = mp.mpf(params[0]), mp.mpf(params[1])
    return scale**2 * shape / ((shape - 1) ** 2 * (shape - 2)) if shape > VARIANCE_DIVERGES_AT_SHAPE else mp.inf


# Weibull oracles: the unit exponential oracles read at `t = (x / scale)^shape`, which `mpmath` forms exactly.


def weibull_power(params: Params, x: float) -> mp.mpf:
    """`(x / scale)^shape` at oracle precision."""
    shape, scale = params
    return (mp.mpf(x) / mp.mpf(scale)) ** mp.mpf(shape)


def weibull_pdf_at_origin(params: Params) -> mp.mpf:
    """`inf` below `shape = 1`, `1 / scale` at it, `0` above it, as `scipy.stats.weibull_min`."""
    shape, scale = params
    if shape < 1:
        return mp.inf
    return 1 / mp.mpf(scale) if shape == 1 else mp.mpf(0)


def weibull_pdf(params: Params, x: float) -> mp.mpf:
    """`(shape / scale) (x / scale)^(shape - 1) exp(-t)` on the support, `0` below it."""
    shape, scale = params
    if x < 0:
        return mp.mpf(0)
    if x == 0:
        return weibull_pdf_at_origin(params)
    ratio = mp.mpf(x) / mp.mpf(scale)
    return mp.mpf(shape) / mp.mpf(scale) * ratio ** (mp.mpf(shape) - 1) * exp_neg(weibull_power(params, x))


def weibull_log_pdf(params: Params, x: float) -> mp.mpf:
    """`ln(shape / scale) + (shape - 1) ln(x / scale) - t` on the support, `-inf` below it."""
    shape, scale = params
    if x < 0:
        return mp.ninf
    if x == 0:
        return ln(weibull_pdf_at_origin(params))
    ratio = mp.mpf(x) / mp.mpf(scale)
    return mp.log(mp.mpf(shape) / mp.mpf(scale)) + (mp.mpf(shape) - 1) * mp.log(ratio) - weibull_power(params, x)


def weibull_cdf(params: Params, x: float) -> mp.mpf:
    """`-expm1(-t)` on the support, `0` below it."""
    return mp.mpf(0) if x < 0 else one_minus_exp_neg(weibull_power(params, x))


def weibull_sf(params: Params, x: float) -> mp.mpf:
    """`exp(-t)` on the support, `1` below it."""
    return mp.mpf(1) if x < 0 else exp_neg(weibull_power(params, x))


def weibull_log_sf(params: Params, x: float) -> mp.mpf:
    """`-t` on the support, `0` below it."""
    return mp.mpf(0) if x < 0 else -weibull_power(params, x)


def weibull_ppf(params: Params, q: float) -> mp.mpf:
    """`scale (-log1p(-q))^(1 / shape)`."""
    shape, scale = params
    return mp.inf if q >= 1 else mp.mpf(scale) * (-mp.log1p(-mp.mpf(q))) ** (1 / mp.mpf(shape))


def weibull_isf(params: Params, q: float) -> mp.mpf:
    """`scale (-ln q)^(1 / shape)`."""
    shape, scale = params
    return mp.mpf(scale) * (-ln(mp.mpf(q))) ** (1 / mp.mpf(shape))


def weibull_median(params: Params, _x: float) -> mp.mpf:
    """`scale (ln 2)^(1 / shape)`."""
    shape, scale = params
    return mp.mpf(scale) * mp.log(2) ** (1 / mp.mpf(shape))


def weibull_mean(params: Params, _x: float) -> mp.mpf:
    """`scale Gamma(1 + 1 / shape)`."""
    shape, scale = params
    return mp.mpf(scale) * mp.gamma(1 + 1 / mp.mpf(shape))


def weibull_variance(params: Params, _x: float) -> mp.mpf:
    """`scale^2 (Gamma(1 + 2 / shape) - Gamma(1 + 1 / shape)^2)`, which 50 digits carry through the cancellation."""
    shape, scale = params
    a = 1 / mp.mpf(shape)
    return mp.mpf(scale) ** 2 * (mp.gamma(1 + 2 * a) - mp.gamma(1 + a) ** 2)


def weibull_entropy(params: Params, _x: float) -> mp.mpf:
    """`euler (1 - 1 / shape) + ln(scale / shape) + 1`."""
    shape, scale = params
    return mp.euler * (1 - 1 / mp.mpf(shape)) + mp.log(mp.mpf(scale) / mp.mpf(shape)) + 1


# Gamma oracles: the regularized incomplete gamma at `t = rate x`, whose smaller tail is computed directly and
# whose other tail is its complement at 50 digits. `mpmath.gammainc(a, 0, t)` does not converge at `a = 1e8`
# within its default term budget, so the lower tail is Kummer's `t^a e^-t / Gamma(a + 1) 1F1(1; a + 1; t)`.

GammaTail = Literal["P", "Q"]
"""The lower regularized incomplete gamma `P` or the upper `Q = 1 - P`."""

GAMMA_HYP1F1_MAXTERMS = 10**8
"""Enough for the `~sqrt(a)` significant terms of `1F1(1; a + 1; t)` near `t = a`, at `a = 1e8` and 50 digits."""


def gamma_ln_standard_tail(shape: mp.mpf, t: mp.mpf, tail: GammaTail) -> mp.mpf:
    """`ln P(shape, t)` or `ln Q(shape, t)` for `t > 0`: the smaller tail directly, the other as `log1p(-small)`."""
    if t < shape:
        ln_prefactor = shape * mp.log(t) - t - mp.loggamma(shape + 1)
        small, ln_small = "P", ln_prefactor + mp.log(mp.hyp1f1(1, shape + 1, t, maxterms=GAMMA_HYP1F1_MAXTERMS))
    else:
        small, ln_small = "Q", mp.log(mp.gammainc(shape, t, mp.inf, regularized=True))
    if small == tail:
        return ln_small
    return -exp_neg(-ln_small) if ln_small < -EXP_STALLS_ABOVE else mp.log1p(-(mp.e**ln_small))


def gamma_ln_tail(params: Params, x: float, tail: GammaTail) -> mp.mpf:
    """`ln P(shape, rate x)` or `ln Q(shape, rate x)`, with the support edges' limits."""
    if x <= 0:
        return mp.ninf if tail == "P" else mp.mpf(0)
    if math.isinf(x):
        return mp.mpf(0) if tail == "P" else mp.ninf
    return gamma_ln_standard_tail(mp.mpf(params[0]), mp.mpf(params[1]) * mp.mpf(x), tail)


def gamma_log_cdf(params: Params, x: float) -> mp.mpf:
    """`ln P(shape, rate x)`."""
    return gamma_ln_tail(params, x, "P")


def gamma_log_sf(params: Params, x: float) -> mp.mpf:
    """`ln Q(shape, rate x)`."""
    return gamma_ln_tail(params, x, "Q")


def gamma_cdf(params: Params, x: float) -> mp.mpf:
    """`P(shape, rate x)`, `0` at and below the origin."""
    return exp_neg(-gamma_log_cdf(params, x))


def gamma_sf(params: Params, x: float) -> mp.mpf:
    """`Q(shape, rate x)`, `1` at and below the origin."""
    return exp_neg(-gamma_log_sf(params, x))


def gamma_log_pdf(params: Params, x: float) -> mp.mpf:
    """`ln rate + (shape - 1) ln t - t - ln Gamma(shape)`; at the origin `+inf`, `ln rate` or `-inf` by the shape."""
    shape, rate = mp.mpf(params[0]), mp.mpf(params[1])
    if x < 0:
        return mp.ninf
    if x == 0:
        if shape < 1:
            return mp.inf
        return mp.log(rate) if shape == 1 else mp.ninf
    t = rate * mp.mpf(x)
    return mp.log(rate) + (shape - 1) * mp.log(t) - t - mp.loggamma(shape)


def gamma_pdf(params: Params, x: float) -> mp.mpf:
    """`exp` of [`gamma_log_pdf`], `+inf` where the density diverges at the origin."""
    log_density = gamma_log_pdf(params, x)
    return mp.inf if log_density == mp.inf else exp_neg(-log_density)


def gamma_root(params: Params, tail: GammaTail, target: mp.mpf, seed: float) -> mp.mpf:
    """`x` with `ln tail(shape, rate x) = target`, solved in `u = ln(rate x)` to keep `1e-300` well-scaled.

    Seeded from the library's answer, or where that has underflowed to `0` from the lower tail's leading term
    `t^shape / Gamma(shape + 1) = P`, which is where every such quantile sits.
    """
    shape, rate = mp.mpf(params[0]), mp.mpf(params[1])
    if seed > 0 and math.isfinite(seed):
        u_seed = mp.log(mp.mpf(seed) * rate)
    else:
        ln_p = target if tail == "P" else mp.log1p(-(mp.e**target))
        u_seed = (ln_p + mp.loggamma(shape + 1)) / shape
    root = solve_monotone(lambda u: gamma_ln_standard_tail(shape, mp.e**u, tail) - target, float(u_seed))
    return cast("mp.mpf", mp.e**root / rate)


def gamma_ppf(params: Params, q: float, seed: float) -> mp.mpf:
    """`P^-1(shape, q) / rate`, refined from the library's answer on whichever side of the median is small."""
    if q <= 0:
        return mp.mpf(0)
    if q >= 1:
        return mp.inf
    if mp.mpf(q) <= mp.mpf(0.5):
        return gamma_root(params, "P", mp.log(mp.mpf(q)), seed)
    return gamma_root(params, "Q", mp.log1p(-mp.mpf(q)), seed)


def gamma_isf(params: Params, q: float, seed: float) -> mp.mpf:
    """`Q^-1(shape, q) / rate`, with the complement taken at oracle precision (see [`normal_isf`])."""
    if q <= 0:
        return mp.inf
    if q >= 1:
        return mp.mpf(0)
    if mp.mpf(q) <= mp.mpf(0.5):
        return gamma_root(params, "Q", mp.log(mp.mpf(q)), seed)
    return gamma_root(params, "P", mp.log1p(-mp.mpf(q)), seed)


def gamma_entropy(params: Params, _x: float) -> mp.mpf:
    """`shape - ln rate + ln Gamma(shape) + (1 - shape) psi(shape)`, which 50 digits carry through the cancellation."""
    shape, rate = mp.mpf(params[0]), mp.mpf(params[1])
    return shape - mp.log(rate) + mp.loggamma(shape) + (1 - shape) * mp.digamma(shape)


# ChiSquared oracles: `ChiSquared(dof)` is `Gamma(dof / 2, 1 / 2)`, so every oracle and probe set is the gamma's there.

_P = ParamSpec("_P")
_T = TypeVar("_T")


def at_half_dof(function: Callable[Concatenate[Params, _P], _T]) -> Callable[Concatenate[Params, _P], _T]:
    """`function` of `Gamma(dof / 2, 1 / 2)` for the parameters `(dof,)`."""

    def wrapped(params: Params, /, *args: _P.args, **kwargs: _P.kwargs) -> _T:
        return function((params[0] / 2, 0.5), *args, **kwargs)

    return wrapped


# InverseGamma oracles: `scale / Y` for `Y ~ Gamma(shape, 1)`, so every oracle is the gamma's at the exact
# `t = scale / x` with the two tails swapped: `P(X <= x) = Q(shape, t)`.


def inverse_gamma_ln_tail(params: Params, x: float, tail: GammaTail) -> mp.mpf:
    """`ln P(shape, scale / x)` or `ln Q(shape, scale / x)`, with the support edges' limits."""
    if x <= 0:
        return mp.ninf if tail == "Q" else mp.mpf(0)
    if math.isinf(x):
        return mp.mpf(0) if tail == "Q" else mp.ninf
    return gamma_ln_standard_tail(mp.mpf(params[0]), mp.mpf(params[1]) / mp.mpf(x), tail)


def inverse_gamma_log_cdf(params: Params, x: float) -> mp.mpf:
    """`ln Q(shape, scale / x)`."""
    return inverse_gamma_ln_tail(params, x, "Q")


def inverse_gamma_log_sf(params: Params, x: float) -> mp.mpf:
    """`ln P(shape, scale / x)`."""
    return inverse_gamma_ln_tail(params, x, "P")


def inverse_gamma_cdf(params: Params, x: float) -> mp.mpf:
    """`Q(shape, scale / x)`, `0` at and below the origin."""
    return exp_neg(-inverse_gamma_log_cdf(params, x))


def inverse_gamma_sf(params: Params, x: float) -> mp.mpf:
    """`P(shape, scale / x)`, `1` at and below the origin."""
    return exp_neg(-inverse_gamma_log_sf(params, x))


def inverse_gamma_log_pdf(params: Params, x: float) -> mp.mpf:
    """`shape ln scale - ln Gamma(shape) - (shape + 1) ln x - scale / x`; `-inf` off the open support."""
    if x <= 0 or math.isinf(x):
        return mp.ninf
    shape, scale, value = mp.mpf(params[0]), mp.mpf(params[1]), mp.mpf(x)
    return shape * mp.log(scale) - mp.loggamma(shape) - (shape + 1) * mp.log(value) - scale / value


def inverse_gamma_pdf(params: Params, x: float) -> mp.mpf:
    """`exp` of [`inverse_gamma_log_pdf`]."""
    return exp_neg(-inverse_gamma_log_pdf(params, x))


def inverse_gamma_quantile(gamma_quantile: SeededOracle, params: Params, q: float, seed: float) -> mp.mpf:
    """`scale / gamma_quantile(q)` on `Gamma(shape, 1)`, seeded at `scale / seed`; `0` where the gamma's is `+inf`."""
    scale = params[1]
    gamma_seed = scale / seed if 0 < seed < math.inf else math.inf
    t = gamma_quantile((params[0], 1.0), q, gamma_seed)
    if t == 0:
        return mp.inf
    return mp.mpf(scale) / t


def inverse_gamma_ppf(params: Params, q: float, seed: float) -> mp.mpf:
    """`scale / Q^-1(shape, q)`."""
    return inverse_gamma_quantile(gamma_isf, params, q, seed)


def inverse_gamma_isf(params: Params, q: float, seed: float) -> mp.mpf:
    """`scale / P^-1(shape, q)`."""
    return inverse_gamma_quantile(gamma_ppf, params, q, seed)


def inverse_gamma_mean(params: Params, _x: float) -> mp.mpf:
    """`scale / (shape - 1)` for `shape > 1`, else `+inf`."""
    shape, scale = mp.mpf(params[0]), mp.mpf(params[1])
    return scale / (shape - 1) if shape > MEAN_DIVERGES_AT_SHAPE else mp.inf


def inverse_gamma_variance(params: Params, _x: float) -> mp.mpf:
    """`scale^2 / ((shape - 1)^2 (shape - 2))` for `shape > 2`, else `+inf`."""
    shape, scale = mp.mpf(params[0]), mp.mpf(params[1])
    return scale**2 / ((shape - 1) ** 2 * (shape - 2)) if shape > VARIANCE_DIVERGES_AT_SHAPE else mp.inf


def inverse_gamma_entropy(params: Params, _x: float) -> mp.mpf:
    """`shape + ln scale + ln Gamma(shape) - (1 + shape) psi(shape)`."""
    shape, scale = mp.mpf(params[0]), mp.mpf(params[1])
    return shape + mp.log(scale) + mp.loggamma(shape) - (1 + shape) * mp.digamma(shape)


# Chi oracles: `sqrt(2 T)` for `T ~ Gamma(dof / 2, 1)`, so every value-keyed oracle is the gamma's at the exact
# `t = x^2 / 2`. The moments are differences of `ln Gamma` at `dof / 2`, of size `dof ln dof`, read to `1 / dof` of
# `dof`, so the working precision grows with `dof`.


def chi_tail_digits(dof: float) -> int:
    """50 digits past the `-log10(dof)` a tiny `dof` needs.

    The larger tail is then about `1 - dof ln(1 / t) / 2`, so at `dof = 1e-300` its log is `~1e-298`, which Kummer's
    prefactor sums `0.2%` off at 50 digits, and the inverses' secant does not converge there.
    """
    return 50 + max(0, math.ceil(-math.log10(dof)))


def chi_ln_tail(params: Params, x: float, tail: GammaTail) -> mp.mpf:
    """`ln P(dof / 2, x^2 / 2)` or `ln Q(dof / 2, x^2 / 2)`, with the support edges' limits."""
    if x <= 0:
        return mp.ninf if tail == "P" else mp.mpf(0)
    if math.isinf(x):
        return mp.mpf(0) if tail == "P" else mp.ninf
    with mp.workdps(chi_tail_digits(params[0])):
        value = mp.mpf(x)
        return gamma_ln_standard_tail(mp.mpf(params[0]) / 2, value * value / 2, tail)


def chi_log_cdf(params: Params, x: float) -> mp.mpf:
    """`ln P(dof / 2, x^2 / 2)`."""
    return chi_ln_tail(params, x, "P")


def chi_log_sf(params: Params, x: float) -> mp.mpf:
    """`ln Q(dof / 2, x^2 / 2)`."""
    return chi_ln_tail(params, x, "Q")


def chi_cdf(params: Params, x: float) -> mp.mpf:
    """`P(dof / 2, x^2 / 2)`, `0` at and below the origin."""
    return exp_neg(-chi_log_cdf(params, x))


def chi_sf(params: Params, x: float) -> mp.mpf:
    """`Q(dof / 2, x^2 / 2)`, `1` at and below the origin."""
    return exp_neg(-chi_log_sf(params, x))


def chi_log_pdf(params: Params, x: float) -> mp.mpf:
    """`(1 - dof / 2) ln 2 - ln Gamma(dof / 2) + (dof - 1) ln x - x^2 / 2`, by `dof` at the origin.

    There it is `+inf` below `dof = 1`, `ln sqrt(2 / pi)` at it and `-inf` above it.
    """
    dof = mp.mpf(params[0])
    if x < 0 or math.isinf(x):
        return mp.ninf
    if x == 0:
        if dof < 1:
            return mp.inf
        return mp.log(2 / mp.pi) / 2 if dof == 1 else mp.ninf
    value = mp.mpf(x)
    return (1 - dof / 2) * mp.log(2) - mp.loggamma(dof / 2) + (dof - 1) * mp.log(value) - value * value / 2


def chi_pdf(params: Params, x: float) -> mp.mpf:
    """`exp` of [`chi_log_pdf`], `+inf` where the density diverges at the origin."""
    log_density = chi_log_pdf(params, x)
    return mp.inf if log_density == mp.inf else exp_neg(-log_density)


def chi_quantile(gamma_quantile: SeededOracle, params: Params, q: float, seed: float) -> mp.mpf:
    """`sqrt(2 t)` at `gamma_quantile(q)` on `Gamma(dof / 2, 1)`, seeded at `seed^2 / 2`."""
    with mp.workdps(chi_tail_digits(params[0])):
        t = gamma_quantile((params[0] / 2, 1.0), q, seed * seed / 2)
        return cast("mp.mpf", mp.sqrt(2 * t))


def chi_ppf(params: Params, q: float, seed: float) -> mp.mpf:
    """`sqrt(2 P^-1(dof / 2, q))`."""
    return chi_quantile(gamma_ppf, params, q, seed)


def chi_isf(params: Params, q: float, seed: float) -> mp.mpf:
    """`sqrt(2 Q^-1(dof / 2, q))`."""
    return chi_quantile(gamma_isf, params, q, seed)


def chi_moment_digits(dof: float) -> int:
    """50 digits past the `2 log10(dof)` that `dof - mean^2` and `ln Gamma(dof / 2)` cancel between them."""
    return 50 + 2 * max(0, math.ceil(math.log10(dof)))


def chi_mean(params: Params, _x: float) -> mp.mpf:
    """`sqrt(2) Gamma((dof + 1) / 2) / Gamma(dof / 2)`."""
    with mp.workdps(chi_moment_digits(params[0])):
        dof = mp.mpf(params[0])
        return cast("mp.mpf", mp.sqrt(2) * mp.exp(mp.loggamma((dof + 1) / 2) - mp.loggamma(dof / 2)))


def chi_variance(params: Params, x: float) -> mp.mpf:
    """`dof - mean^2`."""
    with mp.workdps(chi_moment_digits(params[0])):
        return mp.mpf(params[0]) - chi_mean(params, x) ** 2


def chi_entropy(params: Params, _x: float) -> mp.mpf:
    """`ln Gamma(dof / 2) + (dof - ln 2 - (dof - 1) psi(dof / 2)) / 2`."""
    with mp.workdps(chi_moment_digits(params[0])):
        dof = mp.mpf(params[0])
        return mp.loggamma(dof / 2) + (dof - mp.log(2) - (dof - 1) * mp.digamma(dof / 2)) / 2


# Bernoulli oracles.


def bernoulli_pmf(params: Params, x: float) -> mp.mpf:
    """`1 - p` at `0`, `p` at `1`, `0` off the support."""
    p = mp.mpf(params[0])
    if x == 0:
        return 1 - p
    return p if x == 1 else mp.mpf(0)


def bernoulli_cdf(params: Params, x: float) -> mp.mpf:
    """`0` below `0`, `1 - p` on `[0, 1)`, `1` at/above `1`."""
    p = mp.mpf(params[0])
    if x < 0:
        return mp.mpf(0)
    return 1 - p if x < 1 else mp.mpf(1)


def bernoulli_sf(params: Params, x: float) -> mp.mpf:
    """`1` below `0`, `p` on `[0, 1)`, `0` at/above `1`."""
    p = mp.mpf(params[0])
    if x < 0:
        return mp.mpf(1)
    return p if x < 1 else mp.mpf(0)


def bernoulli_ppf(params: Params, q: float) -> mp.mpf:
    """Smallest support point with `cdf >= q`: `0` while `q + p <= 1`, else `1`.

    In exact rationals rather than at 50 digits. `q` and `p` are float64s spanning 600 decades
    between them, and *any* spelling that forms `1 - p` or `1 - q` collapses to exactly `1` at one
    end of that range: `q <= 1 - p` reported a false defect at `p = 1e-300`, and `1 - q >= p` did the
    same at `p = 1` for a tiny `q`. Widening the working precision also works, but only if it tracks
    both arguments; `Fraction` needs no such reasoning.

    This bit `ppf` and not `cdf`, whose oracle forms the same `1 - p`, because a rounded linear value
    agrees with the correctly-rounded float64 the library returns and the error cancels out of the
    comparison. A **discrete** inverse turns that same rounding into a jump between support points,
    which no tolerance absorbs. Oracles for discrete inverses need exact arithmetic.
    """
    return mp.mpf(0) if Fraction(q) + Fraction(params[0]) <= 1 else mp.mpf(1)


def bernoulli_isf(params: Params, q: float) -> mp.mpf:
    """Smallest support point with `sf <= q`: `1` while `q < p`, else `0`."""
    return mp.mpf(1) if mp.mpf(q) < mp.mpf(params[0]) else mp.mpf(0)


def bernoulli_entropy(params: Params, _x: float) -> mp.mpf:
    """`-p ln p - (1 - p) ln(1 - p)`, with the `0 ln 0 = 0` limit at the endpoints."""
    p = mp.mpf(params[0])
    if p in (0, 1):
        return mp.mpf(0)
    return -p * mp.log(p) - (1 - p) * mp.log1p(-p)


# Beta oracles.


def ln_beta_fn(a: mp.mpf, b: mp.mpf) -> mp.mpf:
    """`ln B(a, b)` via log-gamma, so a large shape does not overflow the Beta function itself."""
    return mp.loggamma(a) + mp.loggamma(b) - mp.loggamma(a + b)


BETAINC_SHAPES = 1000.0
"""`mp.betainc` serves the Beta oracles up to this shape; past it at balanced shapes it stops returning in useful time
(2.9 s at 5000, no return at 50000), and [`beta_tails_by_series`] takes over."""


class BetaTails(NamedTuple):
    """`I_x(a, b)` and its complement."""

    lower: mp.mpf
    upper: mp.mpf


def beta_tails_by_series(a: mp.mpf, b: mp.mpf, x: mp.mpf) -> BetaTails:
    """The smaller tail summed by [`ln_beta_small_tail`], the other as its complement: milliseconds at shapes of `1e6`.

    Past [`DIRECT_SERIES_ABOVE`], `x` below the mean or `1 - x` above it, only modest integer shapes return.
    """
    y = 1 - x
    if x * (a + b) <= a:
        lower = cast("mp.mpf", mp.e ** ln_beta_small_tail(a, b, x, y))
        return BetaTails(lower, 1 - lower)
    upper = cast("mp.mpf", mp.e ** ln_beta_small_tail(b, a, y, x))
    return BetaTails(1 - upper, upper)


def beta_cdf(params: Params, x: float) -> mp.mpf:
    """`I_x(a, b)`, clamped outside the support."""
    a, b = params
    if x <= 0:
        return mp.mpf(0)
    if x >= 1:
        return mp.mpf(1)
    if min(a, b) > BETAINC_SHAPES:
        return beta_tails_by_series(mp.mpf(a), mp.mpf(b), mp.mpf(x)).lower
    return mp.betainc(a, b, 0, x, regularized=True)


def beta_sf(params: Params, x: float) -> mp.mpf:
    """`1 - I_x(a, b)`, via the reflection `I_{1-x}(b, a)`.

    **Not** `betainc(a, b, x, 1, regularized=True)`, which is the obvious spelling and is wrong in
    exactly the corner this audit exists to probe: at `(a, b) = (2, 200)`, `x = 1 - 1e-3` it returns
    `0.0` and at `(90, 80)`, `x = 1 - 1e-4` a *negative* `-1.8e-54`, against true values of `2.0e-598`
    and `3.6e-271`. mpmath integrates from `x` to `1` by differencing two near-equal quantities, so
    the whole result is cancellation. The reflection has no such subtraction, and is also ~1000x
    faster at large shapes.
    """
    a, b = params
    if x <= 0:
        return mp.mpf(1)
    if x >= 1:
        return mp.mpf(0)
    if min(a, b) > BETAINC_SHAPES:
        return beta_tails_by_series(mp.mpf(a), mp.mpf(b), mp.mpf(x)).upper
    # `1 - x` is the argument, so the oracle needs enough digits to hold `x` *below* the leading 1:
    # at 50 digits `1 - 3.2e-57` is exactly `1` and the reflection returns a flat `1.0`, which then
    # reads as a library defect. Same widening as `std_normal_quantile`.
    with mp.workdps(DPS + max(0, int(-mp.log10(x)) + 10)):
        return mp.betainc(b, a, 0, 1 - mp.mpf(x), regularized=True)


def beta_log_pdf(params: Params, x: float) -> mp.mpf:
    """`(a - 1) ln x + (b - 1) ln(1 - x) - ln B(a, b)`, with the boundary limits."""
    a, b = mp.mpf(params[0]), mp.mpf(params[1])
    if x < 0 or x > 1:
        return mp.ninf
    if x == 0:
        return mp.inf if a < 1 else (-ln_beta_fn(a, b) if a == 1 else mp.ninf)
    if x == 1:
        return mp.inf if b < 1 else (-ln_beta_fn(a, b) if b == 1 else mp.ninf)
    return (a - 1) * mp.log(mp.mpf(x)) + (b - 1) * mp.log1p(-mp.mpf(x)) - ln_beta_fn(a, b)


def beta_pdf(params: Params, x: float) -> mp.mpf:
    """`exp` of [`beta_log_pdf`], which keeps the large-shape prefactor out of the linear domain."""
    log_density = beta_log_pdf(params, x)
    if log_density == mp.ninf:
        return mp.mpf(0)
    return mp.inf if log_density == mp.inf else mp.e**log_density


FALLBACK_LOG_SEED = math.log(1e-8)
"""Seed used when the library's own answer is saturated at a support bound and cannot be
transformed. The root of a strictly monotone function is unique, so any finite seed converges to
it; only the iteration count suffers."""


def ln_seed(x: float) -> float:
    """`ln(x)` as a secant seed, falling back when the value under test is not in the open support."""
    return math.log(x) if x > 0 else FALLBACK_LOG_SEED


def ln1p_seed(x: float) -> float:
    """`ln(1 - x)` as a secant seed, with the same fallback as [`ln_seed`]."""
    return math.log1p(-x) if x < 1 else FALLBACK_LOG_SEED


def beta_lower_root(params: Params, target: mp.mpf, seed: float) -> mp.mpf:
    """`x` with `ln I_x(a, b) = target`, solved in `ln x` so a deep left corner stays well-scaled."""
    a, b = params
    root = solve_monotone(lambda u: ln(mp.betainc(a, b, 0, mp.e**u, regularized=True)) - target, ln_seed(seed))
    return mp.e**root


def beta_upper_root(params: Params, target: mp.mpf, seed: float) -> mp.mpf:
    """`x` with `ln(1 - I_x(a, b)) = target`, solved in `y = ln(1 - x)` for the same reason.

    The residual is the reflection `I_{e^y}(b, a)`, never the `x`-to-`1` integral; see [`beta_sf`].
    """
    a, b = params
    root = solve_monotone(lambda y: ln(mp.betainc(b, a, 0, mp.e**y, regularized=True)) - target, ln1p_seed(seed))
    return cast("mp.mpf", 1 - mp.e**root)


def beta_ppf(params: Params, q: float, seed: float) -> mp.mpf:
    """`I^-1_q(a, b)`, refined from the library's own answer on whichever side of the median is small.

    Seeding from the value under test is safe on a strictly monotone cdf (the root is unique, so a
    converged root is the true quantile however bad the seed), and it is what makes a 50-digit
    inverse cheap enough to run over the whole sweep.
    """
    if q <= 0:
        return mp.mpf(0)
    if q >= 1:
        return mp.mpf(1)
    if mp.mpf(q) <= mp.mpf(0.5):
        return beta_lower_root(params, mp.log(mp.mpf(q)), seed)
    return beta_upper_root(params, mp.log1p(-mp.mpf(q)), seed)


def beta_isf(params: Params, q: float, seed: float) -> mp.mpf:
    """`I^-1_{1-q}(a, b)`, with the complement taken at oracle precision (see [`normal_isf`])."""
    if q <= 0:
        return mp.mpf(1)
    if q >= 1:
        return mp.mpf(0)
    if mp.mpf(q) <= mp.mpf(0.5):
        return beta_upper_root(params, mp.log(mp.mpf(q)), seed)
    return beta_lower_root(params, mp.log1p(-mp.mpf(q)), seed)


def beta_entropy(params: Params, _x: float) -> mp.mpf:
    """`ln B(a, b) - (a-1) psi(a) - (b-1) psi(b) + (a+b-2) psi(a+b)`."""
    a, b = mp.mpf(params[0]), mp.mpf(params[1])
    return ln_beta_fn(a, b) - (a - 1) * mp.digamma(a) - (b - 1) * mp.digamma(b) + (a + b - 2) * mp.digamma(a + b)


# StudentsT oracles: the far tail is `I_x(dof / 2, 1 / 2) / 2` at `x = dof / (dof + t^2)`, formed in mpf from the
# exact `t`. mpmath's `betainc` is a `2F1` whose `c - a - b` is `1/2` here, never the integer where its `z -> 1`
# transform fails, so it holds next to the center too, up to a large `dof`; from there the tail is a quadrature.


def students_t_standard(params: Params, x: float) -> mp.mpf:
    """`t = (x - loc) / scale` at oracle precision."""
    _dof, loc, scale = params
    return (mp.mpf(x) - mp.mpf(loc)) / mp.mpf(scale)


def students_t_ln_standard_density(dof: mp.mpf, t: mp.mpf) -> mp.mpf:
    """`ln Gamma((dof + 1) / 2) - ln Gamma(dof / 2) - ln(dof pi) / 2 - (dof + 1) / 2 ln(1 + t^2 / dof)`."""
    return (
        mp.loggamma((dof + 1) / 2)
        - mp.loggamma(dof / 2)
        - mp.log(dof * mp.pi) / 2
        - (dof + 1) / 2 * mp.log1p(t * t / dof)
    )


STUDENTS_T_QUAD_FROM = 1e4
"""From this `dof` the far tail is [`students_t_far_by_quadrature`]: `betainc`'s `z -> 1` transform then sums two
terms of size `x^-(dof / 2)` that cancel, past any working precision it will raise to (it gives up at `dof = 1e6`).
The two oracles agree to `2e-28` at `dof = 1e3` and `1e4` from `|t| = 1e-8` to `1e300`."""


def students_t_far_by_quadrature(dof: mp.mpf, t: mp.mpf) -> mp.mpf:
    """`f(t) int_0^inf (1 + u (2t + u) / (dof + t^2))^(-(dof + 1) / 2) du` for `t > 0`: the density ratio
    `f(t + u) / f(t)` is in `(0, 1]`, so the integral has nothing to cancel, and the split points at its decay width
    (`(dof + t^2) / ((dof + 1) t)` in the far tail, `sqrt((dof + t^2) / (dof + 1))` near the center) let tanh-sinh
    resolve it at every `t`.
    """  # noqa: D205
    spread = dof + t * t
    power = (dof + 1) / 2
    width = min(spread / ((dof + 1) * t), mp.sqrt(spread / (dof + 1)))
    integral = mp.quad(
        lambda u: mp.e ** (-power * mp.log1p(u * (2 * t + u) / spread)), [0, *(width * 4**k for k in range(4)), mp.inf]
    )
    return mp.e ** students_t_ln_standard_density(dof, t) * integral


def students_t_far(dof: mp.mpf, t: mp.mpf) -> mp.mpf:
    """`P(T < -|t|)`, the tail beyond `|t|`."""
    if mp.isinf(t):
        return mp.mpf(0)
    if t == 0:
        return mp.mpf(1) / 2
    if dof >= STUDENTS_T_QUAD_FROM:
        return students_t_far_by_quadrature(dof, abs(t))
    return mp.betainc(dof / 2, mp.mpf(1) / 2, 0, dof / (dof + t * t), regularized=True) / 2


def students_t_cdf(params: Params, x: float) -> mp.mpf:
    """The far tail below the center, its complement above it."""
    t = students_t_standard(params, x)
    far = students_t_far(mp.mpf(params[0]), t)
    return far if t < 0 else 1 - far


def students_t_sf(params: Params, x: float) -> mp.mpf:
    """[`students_t_cdf`] mirrored."""
    t = students_t_standard(params, x)
    far = students_t_far(mp.mpf(params[0]), t)
    return far if t > 0 else 1 - far


def students_t_log_pdf(params: Params, x: float) -> mp.mpf:
    """The standard log density at `t`, less `ln scale`."""
    t = students_t_standard(params, x)
    if mp.isinf(t):
        return mp.ninf
    return students_t_ln_standard_density(mp.mpf(params[0]), t) - mp.log(mp.mpf(params[2]))


def students_t_pdf(params: Params, x: float) -> mp.mpf:
    """`exp` of [`students_t_log_pdf`]."""
    return exp_neg(-students_t_log_pdf(params, x))


def students_t_central(dof: mp.mpf, t: mp.mpf) -> mp.mpf:
    """`1 - 2 P(T < -|t|) = I_y(1 / 2, dof / 2)` at `y = t^2 / (dof + t^2)`.

    Read directly up to `y = 1/2`, where `1 - 2P` would cancel, and off [`students_t_far`] past it, where `betainc`
    at `y -> 1` would not converge.
    """
    y = t * t / (dof + t * t)
    if y <= mp.mpf(1) / 2:
        return mp.betainc(mp.mpf(1) / 2, dof / 2, 0, y, regularized=True)
    return cast("mp.mpf", 1 - 2 * students_t_far(dof, t))


STUDENTS_T_CENTRAL_FROM = mp.mpf(1) / 4
"""From this `p` on the inverse is solved on the central mass `1 - 2p`, which stays resolved as `|t| -> 0`."""


def students_t_root(params: Params, p: mp.mpf, seed: float) -> mp.mpf:
    """`|t|` with `P(T < -|t|) = p`, solved in `ln|t|` on `ln P` in the tail and on `ln(1 - 2P)` at the center.

    Seeded from the library's `|t|`, or where that has saturated from a leading term: the far tail's
    `x^(dof / 2) / ((dof / 2) B(dof / 2, 1 / 2)) = 2p`, with `|t| ~ sqrt(dof / x)`, or the center's
    `|t| f(0) = 1/2 - p`.
    """
    dof = mp.mpf(params[0])
    half = dof / 2
    ln_beta = ln_beta_fn(half, mp.mpf(1) / 2)
    central = p > STUDENTS_T_CENTRAL_FROM
    if seed != 0 and math.isfinite(seed):
        u_seed = mp.log(abs(mp.mpf(seed)))
    elif central:
        u_seed = mp.log(mp.mpf(1) / 2 - p) + mp.log(dof) / 2 + ln_beta
    else:
        ln_x = (mp.log(2 * p) + mp.log(half) + ln_beta) / half
        u_seed = (mp.log(dof) - min(ln_x, mp.mpf(0))) / 2
    ln_target = mp.log(1 - 2 * p) if central else mp.log(p)

    def residual(u: mp.mpf) -> mp.mpf:
        t = mp.e**u
        return mp.log(students_t_central(dof, t) if central else students_t_far(dof, t)) - ln_target

    return cast("mp.mpf", mp.e ** solve_monotone(residual, float(u_seed)))


def students_t_offset(params: Params, q: float, seed: float) -> mp.mpf:
    """`ppf(q) - loc`, solved on the smaller of `q` and `1 - q`; `seed` is the library's `ppf(q)`."""
    loc, scale = mp.mpf(params[1]), mp.mpf(params[2])
    quantile = mp.mpf(q)
    if quantile == mp.mpf(0.5):
        return mp.mpf(0)
    standard_seed = float((mp.mpf(seed) - loc) / scale) if math.isfinite(seed) else seed
    if quantile < mp.mpf(0.5):
        return -scale * students_t_root(params, quantile, standard_seed)
    return scale * students_t_root(params, 1 - quantile, standard_seed)


def students_t_ppf(params: Params, q: float, seed: float) -> mp.mpf:
    """`loc + offset(q)`, with the closed endpoints."""
    if q <= 0:
        return mp.ninf
    if q >= 1:
        return mp.inf
    return mp.mpf(params[1]) + students_t_offset(params, q, seed)


def students_t_isf(params: Params, q: float, seed: float) -> mp.mpf:
    """`loc - offset(q)`: `isf(q)` is `ppf(q)` reflected about `loc`, so the seed is reflected too."""
    if q <= 0:
        return mp.inf
    if q >= 1:
        return mp.ninf
    loc = mp.mpf(params[1])
    return loc - students_t_offset(params, q, float(2 * loc - mp.mpf(seed)) if math.isfinite(seed) else -seed)


STUDENTS_T_MEAN_DOF = 1
STUDENTS_T_VARIANCE_DOF = 2
"""Largest `dof` with no mean, respectively a divergent variance."""


def students_t_mean(params: Params, _x: float) -> mp.mpf:
    """`loc` past `dof = 1`; no value up to it."""
    return mp.mpf(params[1]) if params[0] > STUDENTS_T_MEAN_DOF else mp.nan


def students_t_variance(params: Params, _x: float) -> mp.mpf:
    """`scale^2 dof / (dof - 2)` past `dof = 2`, `+inf` past `1`, no value up to it."""
    dof, scale = mp.mpf(params[0]), mp.mpf(params[2])
    if params[0] > STUDENTS_T_VARIANCE_DOF:
        return scale**2 * dof / (dof - 2)
    return mp.inf if params[0] > STUDENTS_T_MEAN_DOF else mp.nan


def students_t_entropy(params: Params, _x: float) -> mp.mpf:
    """`ln scale + (dof + 1) / 2 (psi((dof + 1) / 2) - psi(dof / 2)) + ln(sqrt(dof) B(dof / 2, 1 / 2))`.

    The digamma difference is `~1 / dof`; 50 digits carry it through the cancellation at `dof = 1e8`.
    """
    dof, scale = mp.mpf(params[0]), mp.mpf(params[2])
    half = dof / 2
    return (
        mp.log(scale)
        + (half + mp.mpf(1) / 2) * (mp.digamma(half + mp.mpf(1) / 2) - mp.digamma(half))
        + mp.log(dof) / 2
        + ln_beta_fn(half, mp.mpf(1) / 2)
    )


STUDENTS_T_FAR_FROM_LN_RATIO = 690.0  # keep in sync with `FAR_FROM_LN_RATIO` in `src/distributions/students_t.rs`
"""Past `ln(t^2 / dof) = 690` the tails are read off the leading term."""


def students_t_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """[`cauchy_points`] at `(loc, scale)`, plus both sides of the switch to the far tail's leading term.

    The decades reach past `|t| = 1.3e154`, where `t^2` overflows and scipy's tail is `0`.
    """
    dof, loc, scale = params
    points = cauchy_points((loc, scale), rng, count)
    switch = math.sqrt(dof) * math.exp(STUDENTS_T_FAR_FROM_LN_RATIO / 2)
    for k in (switch * (1 - 1e-6), switch * (1 + 1e-6)):
        points.extend(((loc + scale * k, "danger"), (loc - scale * k, "danger")))
    return [(x, origin) for x, origin in points if math.isfinite(x)]


STUDENTS_T_NEAR_HALF = tuple(0.5 + sign * offset for offset in (1e-15, 1e-10, 1e-6) for sign in (-1, 1))
"""Levels next to the median, where `ppf - loc` is `O(q - 1/2)` and must stay relatively exact."""


def students_t_quantile_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """[`quantile_points`] plus [`STUDENTS_T_NEAR_HALF`]."""
    return [*quantile_points(params, rng, count), *((q, "danger") for q in STUDENTS_T_NEAR_HALF)]


def students_t_survival_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """[`survival_points`] plus [`STUDENTS_T_NEAR_HALF`]."""
    return [*survival_points(params, rng, count), *((q, "danger") for q in STUDENTS_T_NEAR_HALF)]


# Binomial oracles.


def binomial_pmf(params: Params, x: float) -> mp.mpf:
    """`C(n, k) p^k (1-p)^(n-k)` on the integer support, `0` off it."""
    n, p = int(params[0]), mp.mpf(params[1])
    if x < 0 or x > n or not x.is_integer():
        return mp.mpf(0)
    k = int(x)
    return mp.binomial(n, k) * p**k * (1 - p) ** (n - k)


def binomial_log_pmf(params: Params, x: float) -> mp.mpf:
    """`ln` of [`binomial_pmf`], taken at oracle precision."""
    return ln(binomial_pmf(params, x))


def binomial_cdf(params: Params, x: float) -> mp.mpf:
    """`P(X <= floor(x)) = 1 - I_p(k + 1, n - k)`."""
    n, p = int(params[0]), mp.mpf(params[1])
    if x < 0:
        return mp.mpf(0)
    k = min(math.floor(x), n)
    return mp.mpf(1) if k >= n else beta_tails_by_series(mp.mpf(k + 1), mp.mpf(n - k), p).upper


def binomial_sf(params: Params, x: float) -> mp.mpf:
    """`P(X > floor(x)) = I_p(k + 1, n - k)`."""
    n, p = int(params[0]), mp.mpf(params[1])
    if x < 0:
        return mp.mpf(1)
    k = min(math.floor(x), n)
    return mp.mpf(0) if k >= n else beta_tails_by_series(mp.mpf(k + 1), mp.mpf(n - k), p).lower


def binomial_ppf(params: Params, q: float) -> mp.mpf:
    """Smallest support point with `cdf(k) >= q`, by exact binary search over the oracle cdf."""
    n = int(params[0])
    if q <= 0:
        return mp.mpf(0)
    if q >= 1:
        return mp.mpf(n)
    target = mp.mpf(q)
    return smallest_satisfying(n, lambda k: binomial_cdf(params, float(k)) >= target)


def binomial_isf(params: Params, q: float) -> mp.mpf:
    """Smallest support point with `sf(k) <= q`, the exact inverse survival function."""
    n = int(params[0])
    if q <= 0:
        return mp.mpf(n)
    if q >= 1:
        return mp.mpf(0)
    target = mp.mpf(q)
    return smallest_satisfying(n, lambda k: binomial_sf(params, float(k)) <= target)


def binomial_entropy(params: Params, _x: float) -> mp.mpf:
    """`-sum_k pmf(k) ln pmf(k)` over the whole support, the sum statrs evaluates."""
    n = int(params[0])
    total = mp.mpf(0)
    for k in range(n + 1):
        mass = binomial_pmf(params, float(k))
        if mass > 0:
            total -= mass * mp.log(mass)
    return total


# Geometric oracles.


def geometric_pmf(params: Params, x: float) -> mp.mpf:
    """`p (1 - p)**(k - 1)` on the positive integers, `0` off them."""
    p = mp.mpf(params[0])
    if x < 1 or not x.is_integer():
        return mp.mpf(0)
    k = int(x)
    return p * (1 - p) ** (k - 1)


def geometric_log_pmf(params: Params, x: float) -> mp.mpf:
    """`ln` of [`geometric_pmf`], taken at oracle precision."""
    return ln(geometric_pmf(params, x))


def geometric_cdf(params: Params, x: float) -> mp.mpf:
    """`1 - (1 - p)**floor(x)` from the support floor up, `0` below it."""
    p = mp.mpf(params[0])
    if x < 1:
        return mp.mpf(0)
    k = math.floor(x)
    return mp.mpf(1) - (1 - p) ** k


def geometric_sf(params: Params, x: float) -> mp.mpf:
    """`(1 - p)**floor(x)`, the memoryless tail above the floor of `x`."""
    p = mp.mpf(params[0])
    if x < 1:
        return mp.mpf(1)
    k = math.floor(x)
    return (1 - p) ** k


def _geometric_search_limit(params: Params) -> int:
    """Support point past which the tail mass `(1 - p)**k` has sunk below `1e-320`.

    Bounds the discrete inverse searches ([`smallest_satisfying`] wants a finite bracket): the
    smallest probed quantile is `1e-300`, so a bracket this deep always contains the answer while
    staying inside float64's exact-integer range for every audited `p`.
    """
    p = params[0]
    if p >= 1.0:
        return 1
    return max(2, math.ceil(math.log(1e-320) / math.log1p(-p)))


def geometric_ppf(params: Params, q: float) -> mp.mpf:
    """Smallest support point with `cdf(k) >= q`, by exact binary search over the oracle cdf."""
    if q <= 0:
        return mp.mpf(1)
    if q >= 1:
        # Below the degenerate `p = 1` point mass no finite `k` accumulates all the mass; at it,
        # every quantile inverts to the support floor.
        return mp.mpf(1) if params[0] >= 1.0 else mp.inf
    target = mp.mpf(q)
    limit = _geometric_search_limit(params)
    return smallest_satisfying(limit, lambda k: geometric_cdf(params, float(k)) >= target)


def geometric_isf(params: Params, q: float) -> mp.mpf:
    """Smallest support point with `sf(k) <= q`, the exact inverse survival function."""
    if q >= 1:
        return mp.mpf(1)
    if q <= 0:
        # At the `p = 1` point mass `sf(1) = 0` already satisfies the inequality; below it the tail
        # never reaches zero.
        return mp.mpf(1) if params[0] >= 1.0 else mp.inf
    target = mp.mpf(q)
    limit = _geometric_search_limit(params)
    return smallest_satisfying(limit, lambda k: geometric_sf(params, float(k)) <= target)


def geometric_entropy(params: Params, _x: float) -> mp.mpf:
    """`(-p ln p - (1 - p) ln(1 - p)) / p`, the elementary closed form."""
    p = mp.mpf(params[0])
    if p == 1:
        return mp.mpf(0)
    q = 1 - p
    return -(q * mp.log(q) + p * mp.log(p)) / p


LOG_SMALLEST_SUBNORMAL = float(mp.log(SMALLEST_SUBNORMAL))
"""`ln(2**-1074)`, about -744.4: the point `k * log1p(-p)` crosses on its way to a zero linear tail."""


def geometric_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """The first few support points and their gaps, random support integers, and the deep tail.

    `k_underflow = ln(2**-1074) / log1p(-p)` is where `(1 - p)**k` reaches `0.0` and only the log
    methods can still answer. Probing both sides of it is what auditing a geometric tail means:
    below it every method is finite, above it `sf` / `cdf` are expected to read `UNDERFLOW`
    while `log_sf` / `log_cdf` must stay `OK`. The random probes are capped well short of that at a
    small `p` (`50 / p` is 5e9 at `p = 1e-8`), so without these the sweep never gets there.
    """
    points: list[Point] = [(v, "danger") for v in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0)]
    # `p = 1` puts the whole mass on `k = 1`: the tail is exactly zero from `k = 2`, `log1p(-p)` has
    # no value, and there is no underflow point to straddle.
    if params[0] < 1.0:
        underflow = LOG_SMALLEST_SUBNORMAL / math.log1p(-params[0])
        points.extend((float(math.ceil(underflow * fraction)), "danger") for fraction in (0.5, 1.0, 4.0))
    max_probe = int(min(max(50.0, 50.0 / params[0]), 2_000_000))
    points.extend((float(rng.randint(1, max_probe)), "random") for _ in range(count))
    return points


# Poisson oracles. `P(X <= k)` and `P(X > k)` are the gamma oracles' upper and lower tails at shape `floor(k) + 1`
# and `t = rate`, so the Kummer form carries the lower tail at `rate = 1e8` here too; the mass is `exp` of its 50-digit
# log.


def poisson_log_pmf(params: Params, x: float) -> mp.mpf:
    """`-rate + k ln(rate) - ln(k!)` on the non-negative integers, `-inf` off them and at `+inf`."""
    if x < 0 or not math.isfinite(x) or not x.is_integer():
        return mp.ninf
    rate = mp.mpf(params[0])
    return -rate + int(x) * mp.log(rate) - mp.loggamma(int(x) + 1)


def poisson_pmf(params: Params, x: float) -> mp.mpf:
    """`exp` of [`poisson_log_pmf`]."""
    return exp_neg(-poisson_log_pmf(params, x))


def poisson_ln_tail(params: Params, x: float, tail: GammaTail) -> mp.mpf:
    """`ln Q(floor(x) + 1, rate) = ln P(X <= x)` or `ln P(floor(x) + 1, rate) = ln P(X > x)`, with support limits."""
    if x < 0:
        return mp.ninf if tail == "Q" else mp.mpf(0)
    if math.isinf(x):
        return mp.mpf(0) if tail == "Q" else mp.ninf
    return gamma_ln_standard_tail(mp.mpf(math.floor(x) + 1), mp.mpf(params[0]), tail)


def poisson_log_cdf(params: Params, x: float) -> mp.mpf:
    """`ln P(X <= x)`, the upper incomplete gamma: the roles flip against the gamma's own."""
    return poisson_ln_tail(params, x, "Q")


def poisson_log_sf(params: Params, x: float) -> mp.mpf:
    """`ln P(X > x)`, the lower incomplete gamma."""
    return poisson_ln_tail(params, x, "P")


def poisson_cdf(params: Params, x: float) -> mp.mpf:
    """`P(X <= x)`."""
    return exp_neg(-poisson_log_cdf(params, x))


def poisson_sf(params: Params, x: float) -> mp.mpf:
    """`P(X > x)`."""
    return exp_neg(-poisson_log_sf(params, x))


def poisson_quantile(params: Params, q: float, seed: float, tail: GammaTail) -> mp.mpf:
    """The smallest `k` with `P(X <= k) >= q` (`tail = "Q"`) or `P(X > k) <= q` (`tail = "P"`), compared in logs.

    `q` is a double, so a 50-digit tail decides every comparison exactly unless it agrees with `q` to 50 digits.
    """
    if q <= 0:
        return mp.mpf(0) if tail == "Q" else mp.inf
    if q >= 1:
        return mp.inf if tail == "Q" else mp.mpf(0)
    target = mp.log(mp.mpf(q))
    start = int(seed) if math.isfinite(seed) and seed >= 0 else math.floor(params[0])
    if tail == "Q":
        return smallest_from(start, lambda k: poisson_log_cdf(params, float(k)) >= target)
    return smallest_from(start, lambda k: poisson_log_sf(params, float(k)) <= target)


def poisson_ppf(params: Params, q: float, seed: float) -> mp.mpf:
    """Smallest support point with `cdf(k) >= q`."""
    return poisson_quantile(params, q, seed, "Q")


def poisson_isf(params: Params, q: float, seed: float) -> mp.mpf:
    """Smallest support point with `sf(k) <= q`."""
    return poisson_quantile(params, q, seed, "P")


def poisson_entropy(params: Params, _x: float) -> mp.mpf:
    """`-sum_k pmf(k) ln pmf(k)` outward from the mode, until a term is below `1e-45` of the sum."""
    rate = mp.mpf(params[0])
    ln_rate = mp.log(rate)

    def term(k: int) -> mp.mpf:
        ln_mass = -rate + k * ln_rate - mp.loggamma(k + 1)
        return -(mp.e**ln_mass) * ln_mass

    mode = math.floor(params[0])
    total = term(mode)
    for direction in (-1, 1):
        k = mode + direction
        while k >= 0:
            step = term(k)
            total += step
            if k != 1 and step < mp.mpf(10) ** -45 * total:
                break
            k += direction
    return total


def _poisson_ln_mass(rate: float, k: int) -> float:
    """`ln pmf(k)` in `float64`, to place probes only: its cancellation at a large `rate` moves a probe, no result."""
    return -rate + k * math.log(rate) - math.lgamma(k + 1)


def _poisson_underflow_points(rate: float) -> list[float]:
    """The support points where the mass crosses `2**-1074` above the mean and, where it does, below it.

    Past them the linear tail is `0.0` and only `log_cdf` / `log_sf` still answer, so the audit straddles each.
    """

    def underflows(k: int) -> bool:
        return _poisson_ln_mass(rate, k) < LOG_SMALLEST_SUBNORMAL

    mode = math.floor(rate)
    crossings = [int(smallest_from(mode, underflows))]
    if underflows(0):
        crossings.append(int(smallest_satisfying(mode, lambda k: not underflows(k))) - 1)
    return [float(k) for crossing in crossings for k in (crossing - 1, crossing, crossing + 1) if k >= 0]


def count_points(
    mean: float,
    sd: float,
    rng: random.Random,
    count: int,
    *,
    snap: Callable[[float], int],
    extra: Iterable[float] = (),
) -> list[Point]:
    """Support probes for a count distribution: off the support, the mode, `extra`, and far up to `+inf`.

    Around the mean in steps of `sd` out to `30`, each snapped to the support by `snap`, plus random support points
    around the mean and log-uniform above it, out to `100 mean`.
    """
    mode = math.floor(mean)
    danger = {-1.0, -0.5, 0.0, 0.5, 1.0, 2.5, float(mode), float(mode + 1), *extra}
    danger |= {float(max(0, snap(mean + c * sd))) for c in (-30, -10, -5, -1, 1, 5, 10, 30)}
    danger |= {float(math.ceil(10 * mean + 1000)), 1e300, math.inf}
    points: list[Point] = [(v, "danger") for v in sorted(danger)]
    points.extend((float(max(0, snap(mean + sd * rng.gauss(0.0, 3.0)))), "random") for _ in range(count))
    top = math.log10(100.0 * max(mean, 1.0))
    points.extend((float(round(10.0 ** rng.uniform(0.0, top))), "random") for _ in range(count))
    return points


def poisson_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """Poisson support probes, with the point below the mode and both underflow crossings."""
    rate = params[0]
    extra = [float(max(math.floor(rate) - 1, 0)), *_poisson_underflow_points(rate)]
    return count_points(rate, math.sqrt(rate), rng, count, snap=round, extra=extra)


# NegativeBinomial oracles. `params` is `(r, p)`; `P(X <= k)` is `I_p(r, k + 1)` and `P(X > k)` its complement.

NegativeBinomialTail = Literal["cdf", "sf"]

HYP2F1_MAXTERMS = 10**8
"""Room for the `2F1` below near the mean, where its terms fall by `(a + b) x / (a + 1)` per step, close to `1`."""

DIRECT_SERIES_ABOVE = 0.8
"""Past this argument mpmath's `hyp2f1` leaves its direct series for a `1 - z` transform, which does not return when
`c - a - b`, here `-b`, is an integer."""

BINOMIAL_SUM_TERMS = 200_000
"""The longest finite binomial sum the oracle runs in place of a `2F1` past [`DIRECT_SERIES_ABOVE`]."""


def ln_beta_small_tail(a: mp.mpf, b: mp.mpf, x: mp.mpf, y: mp.mpf) -> mp.mpf:
    """`ln I_x(a, b)` for `x <= a / (a + b)`, by DLMF 8.17.8: `x^a y^b / (a B(a, b)) 2F1(a + b, 1; a + 1; x)`.

    Every term of that `2F1` is positive, so it has nothing to cancel, unlike `betainc`'s, which differences near-equal
    quantities near `x = 1` and does not return at balanced huge shapes (see [`beta_sf`]).
    """
    ln_prefactor = a * mp.log(x) + b * mp.log(y) - ln_beta_fn(a, b) - mp.log(a)
    direct = x > DIRECT_SERIES_ABOVE and mp.isint(b)
    try:
        series = mp.hyp2f1(a + b, 1, a + 1, x, maxterms=HYP2F1_MAXTERMS, force_series=direct)
    except Exception as exc:
        msg = f"hyp2f1 did not converge ({type(exc).__name__})"
        raise OracleUnavailableError(msg) from exc
    return ln_prefactor + mp.log(series)


def ln_binomial_sum(n: int, p: mp.mpf, q: mp.mpf, js: range) -> mp.mpf:
    """`ln sum_{j in js} C(n, j) p^j q^(n - j)`, every term positive."""
    return mp.log(mp.fsum(mp.binomial(n, j) * p**j * q ** (n - j) for j in js))


def negative_binomial_ln_tail(params: Params, x: float, tail: NegativeBinomialTail) -> mp.mpf:
    """`ln P(X <= x)` or `ln P(X > x)`, with `1 - p` at oracle precision.

    The smaller of `I_p(r, k + 1)` and `I_{1-p}(k + 1, r)` directly, the other as `log1p(-small)`. Where the `2F1`'s
    argument passes [`DIRECT_SERIES_ABOVE`] at an integer `r`, its terms fall too slowly to sum, and the smaller tail is
    the finite sum `P(Binomial(r + k, p) >= r)` or its complement instead.
    """
    if x < 0:
        return mp.ninf if tail == "cdf" else mp.mpf(0)
    if math.isinf(x):
        return mp.mpf(0) if tail == "cdf" else mp.ninf
    r, k = mp.mpf(params[0]), math.floor(x)
    p = mp.mpf(params[1])
    q = 1 - p
    if q == 0:
        return mp.mpf(0) if tail == "cdf" else mp.ninf
    small: NegativeBinomialTail = "cdf" if p * (r + k + 1) <= r else "sf"
    argument = p if small == "cdf" else q
    terms = k + 1 if small == "cdf" else int(r)
    if mp.isint(r) and argument > DIRECT_SERIES_ABOVE and terms <= BINOMIAL_SUM_TERMS:
        n = int(r) + k
        js = range(int(r), n + 1) if small == "cdf" else range(int(r))
        ln_small = ln_binomial_sum(n, p, q, js)
    elif small == "cdf":
        ln_small = ln_beta_small_tail(r, mp.mpf(k + 1), p, q)
    else:
        ln_small = ln_beta_small_tail(mp.mpf(k + 1), r, q, p)
    if small == tail:
        return ln_small
    return -exp_neg(-ln_small) if ln_small < -EXP_STALLS_ABOVE else mp.log1p(-(mp.e**ln_small))


def negative_binomial_log_cdf(params: Params, x: float) -> mp.mpf:
    """`ln I_p(r, floor(x) + 1)`."""
    return negative_binomial_ln_tail(params, x, "cdf")


def negative_binomial_log_sf(params: Params, x: float) -> mp.mpf:
    """`ln I_{1-p}(floor(x) + 1, r)`."""
    return negative_binomial_ln_tail(params, x, "sf")


def negative_binomial_cdf(params: Params, x: float) -> mp.mpf:
    """`P(X <= x)`."""
    return exp_neg(-negative_binomial_log_cdf(params, x))


def negative_binomial_sf(params: Params, x: float) -> mp.mpf:
    """`P(X > x)`."""
    return exp_neg(-negative_binomial_log_sf(params, x))


def negative_binomial_log_pmf(params: Params, x: float) -> mp.mpf:
    """`ln Gamma(r + k) - ln Gamma(r) - ln k! + r ln p + k ln(1 - p)`, `-inf` off the support and at `+inf`."""
    if x < 0 or not math.isfinite(x) or not x.is_integer():
        return mp.ninf
    r, p, k = mp.mpf(params[0]), mp.mpf(params[1]), int(x)
    if p == 1:
        return mp.mpf(0) if k == 0 else mp.ninf
    return mp.loggamma(r + k) - mp.loggamma(r) - mp.loggamma(k + 1) + r * mp.log(p) + k * mp.log1p(-p)


def negative_binomial_pmf(params: Params, x: float) -> mp.mpf:
    """`exp` of [`negative_binomial_log_pmf`]."""
    return exp_neg(-negative_binomial_log_pmf(params, x))


SMALLER_TAIL_SWITCH = 0.5
"""Past this level the library compares the other tail, at `ln(1 - q)`."""

QUANTILE_TIE = mp.mpf(10) ** -12
"""A smaller tail within this of its log target reaches it: the library's search compares with the same absolute slack
(`STEP_TOLERANCE` in `src/distributions/mod.rs`), its documented step-boundary contract. At a step boundary such as
`NegativeBinomial(1, 1e-3).isf(0.999)`, where `sf(0) = 1 - p` and `q` differ only by the rounding of the two literals,
the answer is the step's own `k`."""


def negative_binomial_quantile(params: Params, q: float, seed: float, tail: NegativeBinomialTail) -> mp.mpf:
    """The smallest `k` with `P(X <= k) >= q` (`cdf`) or `P(X > k) <= q` (`sf`), exact on the integer support.

    Compared in logs on the smaller tail, as the library compares: past `q = 1/2` the other tail against `ln(1 - q)`,
    so [`QUANTILE_TIE`] is the same slack relative to the same tail. `p = 1` is the point mass at `0`.
    """
    if params[1] == 1:
        return mp.mpf(0)
    if q <= 0:
        return mp.mpf(0) if tail == "cdf" else mp.inf
    if q >= 1:
        return mp.inf if tail == "cdf" else mp.mpf(0)
    level = mp.mpf(q)
    compared: NegativeBinomialTail = tail if q <= SMALLER_TAIL_SWITCH else ("sf" if tail == "cdf" else "cdf")
    target = mp.log(level) if q <= SMALLER_TAIL_SWITCH else mp.log1p(-level)
    mean = params[0] * (1 - params[1]) / params[1]
    start = int(seed) if math.isfinite(seed) and seed >= 0 else math.floor(mean)
    if compared == "cdf":
        return smallest_from(start, lambda k: negative_binomial_log_cdf(params, float(k)) >= target - QUANTILE_TIE)
    return smallest_from(start, lambda k: negative_binomial_log_sf(params, float(k)) <= target + QUANTILE_TIE)


def negative_binomial_ppf(params: Params, q: float, seed: float) -> mp.mpf:
    """Smallest support point with `cdf(k) >= q`."""
    return negative_binomial_quantile(params, q, seed, "cdf")


def negative_binomial_isf(params: Params, q: float, seed: float) -> mp.mpf:
    """Smallest support point with `sf(k) <= q`."""
    return negative_binomial_quantile(params, q, seed, "sf")


def negative_binomial_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """NegativeBinomial support probes."""
    r, p = params
    return count_points(r * (1 - p) / p, math.sqrt(r * (1 - p)) / p, rng, count, snap=math.floor)


# DiscreteUniform oracles. `params` is `(min, max)`, both bounds inclusive.


def _discrete_uniform_n(params: Params) -> int:
    """The support count `max - min + 1`, as a Python int."""
    return int(params[1]) - int(params[0]) + 1


def discrete_uniform_midpoint(params: Params, _x: float) -> mp.mpf:
    """`(min + max) / 2` in exact arithmetic: the mean and the median alike."""
    return (mp.mpf(int(params[0])) + mp.mpf(int(params[1]))) / 2


def discrete_uniform_pmf(params: Params, x: float) -> mp.mpf:
    """`1 / N` on the inclusive integer support `{min, ..., max}`, `0` off it."""
    lo, hi = int(params[0]), int(params[1])
    if x < lo or x > hi or not x.is_integer():
        return mp.mpf(0)
    return 1 / mp.mpf(_discrete_uniform_n(params))


def discrete_uniform_log_pmf(params: Params, x: float) -> mp.mpf:
    """`ln` of [`discrete_uniform_pmf`], taken at oracle precision."""
    return ln(discrete_uniform_pmf(params, x))


def discrete_uniform_cdf(params: Params, x: float) -> mp.mpf:
    """`(clamp(floor(x) - min + 1, 0, N)) / N`, so `cdf(max)` is exactly `1`."""
    n = _discrete_uniform_n(params)
    k = math.floor(x) - int(params[0]) + 1
    k = max(0, min(k, n))
    return mp.mpf(k) / n


def discrete_uniform_sf(params: Params, x: float) -> mp.mpf:
    """`(N - clamp(floor(x) - min + 1, 0, N)) / N`, the exact complement of [`discrete_uniform_cdf`]."""
    n = _discrete_uniform_n(params)
    k = math.floor(x) - int(params[0]) + 1
    k = max(0, min(k, n))
    return mp.mpf(n - k) / n


def discrete_uniform_ppf(params: Params, q: float) -> mp.mpf:
    """Smallest support point with `cdf(k) >= q`, by exact binary search over the oracle cdf."""
    if q <= 0:
        return mp.mpf(int(params[0]))
    if q >= 1:
        return mp.mpf(int(params[1]))
    target = mp.mpf(q)
    lo = int(params[0])
    found = smallest_satisfying(_discrete_uniform_n(params), lambda k: discrete_uniform_cdf(params, lo + k) >= target)
    return mp.mpf(lo + int(found))


def discrete_uniform_isf(params: Params, q: float) -> mp.mpf:
    """Smallest support point with `sf(k) <= q`, by exact binary search over the oracle sf."""
    if q >= 1:
        return mp.mpf(int(params[0]))
    if q <= 0:
        # `sf(max) = 0` already satisfies the inequality at the top support point.
        return mp.mpf(int(params[1]))
    target = mp.mpf(q)
    lo = int(params[0])
    found = smallest_satisfying(_discrete_uniform_n(params), lambda k: discrete_uniform_sf(params, lo + k) <= target)
    return mp.mpf(lo + int(found))


def discrete_uniform_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """Both bounds and their outside, half-integers between them, and random support integers."""
    lo, hi = int(params[0]), int(params[1])
    points: list[Point] = [
        (v, "danger")
        for v in (lo - 2.5, lo - 1.0, lo - 0.5, float(lo), lo + 0.5, (lo + hi) / 2, hi - 0.5, float(hi), hi + 1.5)
    ]
    points.extend((float(rng.randint(lo, hi)), "random") for _ in range(count))
    return points


# Shared moment oracles. A parameter-only closed form is spelled `lambda p, _x: ...` inline.


def sqrt_of(oracle: Oracle) -> Oracle:
    """`sqrt` of another oracle, for `std` over `variance`."""

    def wrapped(params: Params, x: float) -> mp.mpf:
        return cast("mp.mpf", mp.sqrt(oracle(params, x)))

    return wrapped


def at_median(oracle: Oracle) -> Oracle:
    """An oracle evaluated at `q = 0.5`, for `median` over `ppf`."""

    def wrapped(params: Params, _x: float) -> mp.mpf:
        return oracle(params, 0.5)

    return wrapped


def at_median_seeded(oracle: SeededOracle) -> SeededOracle:
    """[`at_median`] for an inverse that refines the library's answer (Beta has no closed-form median)."""

    def wrapped(params: Params, _x: float, seed: float) -> mp.mpf:
        return oracle(params, 0.5, seed)

    return wrapped


CHI_TAILS_UP_TO = 2e8
"""The largest `dof` whose tails the Kummer oracle reaches: past it, at the `1e300` that only the moments read, it
does not converge."""

# Probe generators, one per support shape.

SIGMA_GRID = (0.0, 0.5, 1.0, 2.0, 5.0, 8.3, 15.0, 26.0, 37.5, 40.0, 60.0, 120.0, 300.0)
"""Standardised offsets in units of the scale, straddling every `erfc` / naive-log threshold."""

QUANTILE_GRID = (0.0, 1e-300, 1e-100, 1e-16, 1e-8, 1e-4, 0.001, 0.1, 0.5, 0.9, 0.999, 1 - 1e-8, 1 - 1e-15, 1.0)
"""Quantile danger points, including both closed endpoints."""

SURVIVAL_GRID = (
    1e-300,
    1e-100,
    1e-16,
    1e-9,
    1e-6,
    1e-4,
    0.001,
    0.1,
    0.5,
    0.9,
    0.999,
    1 - 1e-6,
    1 - 1e-9,
)
"""`isf` probes, spanning the same decades as [`QUANTILE_GRID`].

This grid used to stop at `1e-9`, on the reasoning that `1 - q` has no `float64` resolution left
below it, so the audit could not usefully re-measure a documented limitation per point. That floor
was the defect's own shape used as a bound on the instrument: `isf` no longer forms `1 - q` at all,
and had the grid gone deeper it would have shown a limit that grew without end rather than one that
stopped at `1e-8`. **A sweep must not be bounded by what the current implementation is known to be
bad at.** The near-certain end still stops at `1 - 1e-9`, which is a real float64 limit rather than
an algorithmic one: past it the *input* has no resolution left."""


def symmetric_points(centre: float, scale: float, rng: random.Random, count: int) -> list[Point]:
    """Danger and log-uniform probes at `centre +- scale * k`, both tails."""
    points: list[Point] = []
    for k in SIGMA_GRID:
        points.extend(((centre + scale * k, "danger"), (centre - scale * k, "danger")))
    for _ in range(count):
        magnitude = 10.0 ** rng.uniform(-8.0, 2.5)
        points.extend(((centre + scale * magnitude, "random"), (centre - scale * magnitude, "random")))
    return points


def normal_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """Evaluation points spanning the representable tails of `Normal(mu, sigma)`."""
    return symmetric_points(params[0], params[1], rng, count)


def lognormal_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """`exp` of the underlying normal's probes, plus the support edges."""
    points: list[Point] = [(0.0, "danger"), (-1.0, "danger")]
    for value, origin in symmetric_points(params[0], params[1], rng, count):
        try:
            x = math.exp(value)
        except OverflowError:
            continue
        if x > 0 and math.isfinite(x):
            points.append((x, origin))
    return points


EXPONENT_GRID = (0.0, 1e-300, 1e-16, 1e-8, 0.01, 0.6931471805599453, 1.0, 10.0, 100.0, 700.0, 745.0, 800.0, 1e4)
"""Danger points for a method that is `exp(-t)` of its argument, from the median to past `exp`'s underflow."""


def exponential_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """Probes at `t / rate`, so the exponent `rate * x` sweeps the whole `exp` range."""
    rate = params[0]
    points: list[Point] = [(-1.0, "danger")]
    points.extend((t / rate, "danger") for t in EXPONENT_GRID)
    points.extend((10.0 ** rng.uniform(-16.0, 4.0) / rate, "random") for _ in range(count))
    return points


def laplace_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """[`cauchy_points`] plus `loc +- scale t` over [`EXPONENT_GRID`], where the tail `exp(-|z|) / 2` underflows.

    The Cauchy sweep jumps from `|z| = 300` to `1e4`, past the whole band where the linear methods leave range.
    """
    loc, scale = params
    points = cauchy_points(params, rng, count)
    for t in EXPONENT_GRID:
        points.extend(((loc + scale * t, "danger"), (loc - scale * t, "danger")))
    return points


GUMBEL_SWITCHES = (
    -math.log(math.log(2.0)),
    52.0 * math.log(2.0),
    -math.log(745.0),
    -math.log(1420.0),
    -709.0,
    -710.0,
)
"""Standardised points where a Gumbel body switches form (`w = ln 2`, `w = 2^-52`, `sinh(w / 2)` overflowing at
`w ~ 1420`) or a quantity leaves range (`exp(-w)` underflowing at `w ~ 745`, `w` overflowing at `z ~ -709.8`)."""


def gumbel_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """[`laplace_points`] plus `loc + scale t` at each of [`GUMBEL_SWITCHES`]."""
    loc, scale = params
    points = laplace_points(params, rng, count)
    points.extend((loc + scale * t, "danger") for t in GUMBEL_SWITCHES)
    return points


def pareto_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """`scale exp(t / shape)` over [`EXPONENT_GRID`], both sides of the support edge, and a log-uniform far tail.

    Spreading `x / scale` out to `1e300` reaches the far tail of a small `shape`.
    """
    scale, shape = params
    points: list[Point] = [(0.5 * scale, "danger"), (math.nextafter(scale, 0.0), "danger"), (scale, "danger")]
    exponents: list[Point] = [(t, "danger") for t in EXPONENT_GRID]
    exponents.extend((10.0 ** rng.uniform(-16.0, 4.0), "random") for _ in range(count))
    points.extend((scale * math.exp(t / shape), origin) for t, origin in exponents if t / shape < LN_LARGEST_FINITE)
    points.extend((scale * 10.0 ** rng.uniform(0.0, 300.0), "random") for _ in range(count))
    return [(x, origin) for x, origin in points if math.isfinite(x)]


def weibull_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """`scale t^(1 / shape)` over [`EXPONENT_GRID`], both sides of the origin, and a log-uniform sweep of `x / scale`.

    The wide ratio sweep is what reaches a subnormal or overflowing power at an ordinary point.
    """
    shape, scale = params
    points: list[Point] = [(-scale, "danger"), (-0.0, "danger"), (0.0, "danger"), (math.nextafter(0.0, 1.0), "danger")]
    powers: list[Point] = [(t, "danger") for t in EXPONENT_GRID if t > 0.0]
    powers.extend((10.0 ** rng.uniform(-16.0, 4.0), "random") for _ in range(count))
    log_ratios: list[Point] = [(math.log(t) / shape, origin) for t, origin in powers]
    points.extend((scale * math.exp(r), origin) for r, origin in log_ratios if r < LN_LARGEST_FINITE)
    points.extend((scale * 10.0 ** rng.uniform(-300.0, 300.0), "random") for _ in range(count))
    return [(x, origin) for x, origin in points if math.isfinite(x)]


GAMMA_SERIES_SEAMS = (0.5, 1.1)
"""The two `t` where the incomplete gamma's region split changes expansion at a small shape."""

GAMMA_TEMME_WITHIN = 0.3
"""The relative distance from the mean inside which a large shape's tails are Temme's expansion."""


def gamma_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """`t / rate` around the mean `t = shape` in standard deviations, at every region seam, and log-uniform over `t`.

    The bulk grid is where the series and the continued fraction need the most terms and where the
    textbook prefactor cancels at a large shape; the log-uniform sweep reaches both tails past `float64`.
    """
    shape, rate = params
    points: list[Point] = [
        (-1.0 / rate, "danger"),
        (-0.0, "danger"),
        (0.0, "danger"),
        (math.nextafter(0.0, 1.0), "danger"),
    ]
    scaled: list[Point] = [(shape, "danger"), (shape * (1 - 1e-9), "danger"), (shape * (1 + 1e-9), "danger")]
    scaled.extend((shape + sign * k * math.sqrt(shape), "danger") for k in SIGMA_GRID[1:] for sign in (-1.0, 1.0))
    scaled.extend((shape * fraction, "danger") for fraction in (0.5, 2.0))
    for edge in (shape * (1 - GAMMA_TEMME_WITHIN), shape * (1 + GAMMA_TEMME_WITHIN)):
        scaled.extend((t, "danger") for t in (math.nextafter(edge, 0.0), edge, math.nextafter(edge, math.inf)))
    for seam in GAMMA_SERIES_SEAMS:
        scaled.extend(((seam, "danger"), (math.nextafter(seam, 0.0), "danger"), (math.nextafter(seam, 2.0), "danger")))
    scaled.extend((t, "danger") for t in (1e-300, 1e-100, 1e-16, 1e-8, 700.0, 745.0, 1e4, 1e300))
    scaled.extend((10.0 ** rng.uniform(-300.0, 300.0), "random") for _ in range(count))
    scaled.extend((shape * 10.0 ** rng.uniform(-2.0, 1.0), "random") for _ in range(count))
    points.extend((t / rate, origin) for t, origin in scaled if t > 0)
    return [(x, origin) for x, origin in points if math.isfinite(x)]


def inverse_gamma_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """`scale / t` at every [`gamma_points`] `t` of `Gamma(shape, 1)`, plus both sides of the origin.

    The gamma's log-uniform sweep over `t` puts `x / scale` log-uniform from `1e-300` to `1e300`.
    """
    shape, scale = params
    points: list[Point] = [(-scale, "danger"), (-0.0, "danger"), (0.0, "danger"), (math.nextafter(0.0, 1.0), "danger")]
    points.extend((scale / t, origin) for t, origin in gamma_points((shape, 1.0), rng, count) if t > 0)
    return [(x, origin) for x, origin in points if math.isfinite(x)]


def chi_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """`sqrt(2 t)` at every [`gamma_points`] `t` of `Gamma(dof / 2, 1)`, and `x` log-uniform from `1e-300` to `1e300`.

    Plus both sides of the origin and the `x` where `x^2 / 2` turns subnormal, underflows to `0` or overflows, with
    `1.5e154` between `x^2` overflowing and `x^2 / 2` doing so.
    """
    dof = params[0]
    points: list[Point] = [
        (-1.0, "danger"),
        (-0.0, "danger"),
        (0.0, "danger"),
        (math.nextafter(0.0, 1.0), "danger"),
        (1e-160, "danger"),
        (1e-170, "danger"),
        (1e154, "danger"),
        (1.5e154, "danger"),
        (1e155, "danger"),
    ]
    points.extend((math.sqrt(2.0 * t), origin) for t, origin in gamma_points((dof / 2, 1.0), rng, count) if t > 0)
    points.extend((10.0 ** rng.uniform(-300.0, 300.0), "random") for _ in range(count))
    return [(x, origin) for x, origin in points if math.isfinite(x)]


def uniform_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """Probes hugging both support edges, where the comparison chains live."""
    lo, hi = params
    width = hi - lo
    points: list[Point] = [(lo - width, "danger"), (lo, "danger"), (hi, "danger"), (hi + width, "danger")]
    for fraction in (1e-16, 1e-8, 1e-4, 0.5):
        points.extend(((lo + width * fraction, "danger"), (hi - width * fraction, "danger")))
    for _ in range(count):
        fraction = 10.0 ** rng.uniform(-16.0, -0.31)
        points.extend(((lo + width * fraction, "random"), (hi - width * fraction, "random")))
        points.append((lo + width * rng.random(), "random"))
    return points


def triangular_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """[`uniform_points`] on `(min, max)`, plus each end's neighbourhood and the mode's.

    An ulp and `1e-300` widths inside each end, and points hugging the mode from both sides, where the cdf switches
    piece.
    """
    lo, mode, hi = params
    width = hi - lo
    points = uniform_points((lo, hi), rng, count)
    points.extend(((math.nextafter(lo, math.inf), "danger"), (math.nextafter(hi, -math.inf), "danger")))
    points.extend(((lo + width * 1e-300, "danger"), (hi - width * 1e-300, "danger")))
    points.extend((v, "danger") for v in (math.nextafter(mode, -math.inf), mode, math.nextafter(mode, math.inf)))
    for _ in range(count):
        offset = width * 10.0 ** rng.uniform(-16.0, -0.31)
        points.extend(((mode - offset, "random"), (mode + offset, "random")))
    return points


def _around_the_mode(mode_mass: float, rng: random.Random, count: int) -> list[Point]:
    """`q` at the mass on the near side of the mode and an ulp either side, plus log-uniform offsets from it."""
    neighbours = (math.nextafter(mode_mass, -math.inf), mode_mass, math.nextafter(mode_mass, math.inf))
    points: list[Point] = [(q, "danger") for q in neighbours]
    for _ in range(count):
        offset = 10.0 ** rng.uniform(-16.0, -2.0)
        points.extend(((mode_mass - offset, "random"), (mode_mass + offset, "random")))
    return [(q, kind) for q, kind in points if 0.0 <= q <= 1.0]


def triangular_quantile_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """[`quantile_points`] plus `q` around `(mode - min) / (max - min)`, where the answer crosses the mode."""
    lo, mode, hi = params
    return [*quantile_points(params, rng, count), *_around_the_mode((mode - lo) / (hi - lo), rng, count)]


def triangular_survival_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """[`survival_points`] plus `q` around `(max - mode) / (max - min)`, where the answer crosses the mode."""
    lo, mode, hi = params
    return [*survival_points(params, rng, count), *_around_the_mode((hi - mode) / (hi - lo), rng, count)]


def bernoulli_points(_params: Params, rng: random.Random, count: int) -> list[Point]:
    """The two support points, the gaps between them, and off-support values."""
    points: list[Point] = [(v, "danger") for v in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0)]
    points.extend((rng.uniform(-1.0, 2.0), "random") for _ in range(count))
    return points


def unit_interval_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """Beta evaluation points: both corners to the representable floor, the support edges, and around the mean.

    The mean is where a large pair of shapes holds all of its mass.
    """
    a, b = params
    mean = a / (a + b)
    sd = math.sqrt(mean * (1.0 - mean) / (a + b + 1.0))
    danger = (-0.5, 0.0, 1e-300, 1e-100, 1e-16, 1e-8, 1e-4, 0.001, 0.1, 0.3, 0.5, 0.7, 0.9, 0.99)
    points: list[Point] = [(v, "danger") for v in danger]
    points.extend(((1 - 1e-8, "danger"), (1 - 1e-15, "danger"), (1.0, "danger"), (1.5, "danger")))
    points.extend((mean + c * sd, "danger") for c in (-3, -1, 0, 1, 3))
    for _ in range(count):
        points.append((10.0 ** rng.uniform(-300.0, -0.31), "random"))
        points.append((1.0 - 10.0 ** rng.uniform(-15.0, -0.31), "random"))
    return points


def quantile_points(_params: Params, rng: random.Random, count: int) -> list[Point]:
    """`ppf` probes: both closed endpoints, both corners, and a log-uniform spread."""
    points: list[Point] = [(q, "danger") for q in QUANTILE_GRID]
    for _ in range(count):
        points.append((10.0 ** rng.uniform(-300.0, -0.31), "random"))
        points.append((1.0 - 10.0 ** rng.uniform(-15.0, -0.31), "random"))
        points.append((rng.random(), "random"))
    return points


def survival_points(_params: Params, rng: random.Random, count: int) -> list[Point]:
    """`isf` probes: the danger grid, plus log-uniform sampling over both ends.

    The small end spans 300 decades (see [`SURVIVAL_GRID`]); the near-certain end stops where
    `1 - q` stops resolving, because there the *input* has run out, not the algorithm.
    """
    points: list[Point] = [(q, "danger") for q in SURVIVAL_GRID]
    points.extend((10.0 ** rng.uniform(-300.0, -0.31), "random") for _ in range(count))
    points.extend((1.0 - 10.0 ** rng.uniform(-9.0, -0.31), "random") for _ in range(count))
    return points


def discrete_points(params: Params, rng: random.Random, count: int) -> list[Point]:
    """Binomial support probes: both ends, the mode, the step boundaries, and off-support values."""
    n, p = int(params[0]), params[1]
    mode = int(n * p)
    candidates = {-1.0, -0.5, 0.0, 0.5, 1.0, float(mode), float(max(mode - 1, 0)), float(mode + 1), float(n - 1)}
    candidates |= {float(n), float(n + 1), n / 2.0}
    points: list[Point] = [(v, "danger") for v in sorted(candidates)]
    points.extend((float(rng.randint(0, n)), "random") for _ in range(count))
    return points


def discrete_quantile_points(_params: Params, rng: random.Random, count: int) -> list[Point]:
    """Discrete `ppf` probes: the closed endpoints plus a spread over the whole unit interval."""
    points: list[Point] = [(q, "danger") for q in (0.0, 1e-300, 1e-16, 1e-8, 0.001, 0.1, 0.5, 0.9, 0.999, 1.0)]
    points.extend((rng.random(), "random") for _ in range(count))
    return points


# The registry itself.


@dataclass(frozen=True)
class AuditedMethod:
    """One audited method: how to probe it, what to compare against, and what it claims."""

    name: AuditedMethodName
    oracle: Oracle | SeededOracle
    tolerance: float
    points: Points | None = None
    """`None` marks a moment: no evaluation point, one probe per parameter set."""
    seeded_oracle: bool = False
    """The oracle is a [`SeededOracle`], refining the library's own answer."""
    max_first_param: float = math.inf
    """Skip parameter sets above this, for an oracle that is an `O(n)` sum (Binomial `entropy`) or one that stops
    returning (Beta `ppf`)."""


@dataclass(frozen=True)
class DistributionSpec:
    """One audited distribution: its constructor, its parameter sweep, and its methods."""

    name: str
    build: Callable[[Sequence[pl.Expr]], ContinuousDistribution | DiscreteDistribution]
    param_names: tuple[str, ...]
    params: tuple[Params, ...]
    methods: tuple[AuditedMethod, ...]


def moments(
    *, mean: Oracle, variance: Oracle, median: Oracle, entropy: Oracle, tolerance: float
) -> tuple[AuditedMethod, ...]:
    """The five parameter-only methods every distribution exposes; `std` derives from `variance`."""
    return (
        AuditedMethod("mean", mean, tolerance),
        AuditedMethod("variance", variance, tolerance),
        AuditedMethod("std", sqrt_of(variance), tolerance),
        AuditedMethod("median", median, tolerance),
        AuditedMethod("entropy", entropy, tolerance),
    )


def replacing(specs: tuple[AuditedMethod, ...], *replacements: AuditedMethod) -> tuple[AuditedMethod, ...]:
    """Replace entries of a [`moments`] tuple by name, keeping the order.

    Two distributions need it: Beta's `median` has no closed form (it inherits `ppf(0.5)`, so its
    oracle is the seeded inverse), and Binomial's `entropy` oracle is an `O(n)` support sum.
    """
    by_name = {spec.name: spec for spec in replacements}
    return tuple(by_name.get(spec.name, spec) for spec in specs)


def stable_log(value: Oracle, complement: Oracle) -> Oracle:
    """`ln(value)`, taken **inside** the 50-digit context, via `log1p(-complement)` when near `1`.

    The first half is why the audit exists: `ln` of the oracle value, never `ln` of a `float64` that
    has already rounded to zero. The second half is the oracle's own version of the same trap, and it
    bites at 50 digits exactly as it bites at 16: `1 - 2.5e-149` rounds to `1`,
    so a naive `ln` of the linear oracle collapses to `0` in precisely the regime where a library
    that carries the complement is *right*. Without this the audit reports its own precision loss
    as a library defect.
    """

    def wrapped(params: Params, x: float) -> mp.mpf:
        linear = value(params, x)
        if linear > mp.mpf(0.5):
            return mp.log1p(-complement(params, x))
        return ln(linear)

    return wrapped


def bernoulli_log_pmf(params: Params, x: float) -> mp.mpf:
    """`log1p(-p)` at `0`, `ln p` at `1`, `-inf` off the support.

    Spelled through `log1p` rather than `ln(1 - p)` for the same reason as [`stable_log`].
    """
    p = mp.mpf(params[0])
    if x == 0:
        return mp.log1p(-p)
    return ln(p) if x == 1 else mp.ninf


def build_registry() -> tuple[DistributionSpec, ...]:
    """Every (distribution, method) pair the audit covers, with its oracle and claimed tolerance.

    A distribution missing from here is not audited, in exactly the same way a distribution missing
    from `tests/_registry.py` is silently untested.
    """
    # Shared between the DiscreteUniform spec and its Int64-edge twin below, which audits the same
    # closed forms at bounds where `min + max` overflows.
    discrete_uniform_moments = moments(
        mean=discrete_uniform_midpoint,
        variance=lambda p, _x: (mp.mpf(_discrete_uniform_n(p)) ** 2 - 1) / 12,
        median=discrete_uniform_midpoint,
        entropy=lambda p, _x: mp.log(_discrete_uniform_n(p)),
        tolerance=CLOSED_FORM_RTOL,
    )
    return (
        DistributionSpec(
            name="Normal",
            build=lambda p: Normal(mu=p[0], sigma=p[1]),
            param_names=("mu", "sigma"),
            params=((0.0, 1.0), (0.0, 1e-8), (0.0, 1e8), (5.0, 2.0), (-3.0, 0.5), (1e6, 1e3)),
            methods=(
                AuditedMethod("pdf", normal_pdf, SPECIAL_RTOL, normal_points),
                AuditedMethod("log_pdf", normal_log_pdf, LOG_RTOL, normal_points),
                AuditedMethod("cdf", normal_cdf, ERF_RTOL, normal_points),
                AuditedMethod("log_cdf", stable_log(normal_cdf, normal_sf), LOG_RTOL, normal_points),
                AuditedMethod("sf", normal_sf, ERF_RTOL, normal_points),
                AuditedMethod("log_sf", stable_log(normal_sf, normal_cdf), LOG_RTOL, normal_points),
                AuditedMethod("ppf", normal_ppf, SPECIAL_RTOL, quantile_points),
                AuditedMethod("isf", normal_isf, SPECIAL_RTOL, survival_points),
                *moments(
                    mean=lambda p, _x: mp.mpf(p[0]),
                    variance=lambda p, _x: mp.mpf(p[1]) ** 2,
                    median=lambda p, _x: mp.mpf(p[0]),
                    entropy=normal_entropy,
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="LogNormal",
            build=lambda p: LogNormal(mu=p[0], sigma=p[1]),
            param_names=("mu", "sigma"),
            # `(0.0, 1e-4)` is here because the moments cancel there, not because the tails do: the
            # literal `exp(sigma^2) - 1` in `variance` was only good to `1.1e-08` relative at that
            # sigma, and no parameter set in this list was small enough to see it. A sweep that only
            # probes interesting *inputs* still misses defects that need an extreme *parameter*.
            params=((0.0, 1.0), (0.0, 0.1), (0.0, 1e-4), (0.0, 5.0), (0.0, 20.0), (3.0, 2.0), (-5.0, 0.25)),
            methods=(
                AuditedMethod("pdf", lognormal_pdf, SPECIAL_RTOL, lognormal_points),
                AuditedMethod("log_pdf", lognormal_log_pdf, LOG_RTOL, lognormal_points),
                AuditedMethod("cdf", lognormal_cdf, ERF_RTOL, lognormal_points),
                AuditedMethod("log_cdf", stable_log(lognormal_cdf, lognormal_sf), LOG_RTOL, lognormal_points),
                AuditedMethod("sf", lognormal_sf, ERF_RTOL, lognormal_points),
                AuditedMethod("log_sf", stable_log(lognormal_sf, lognormal_cdf), LOG_RTOL, lognormal_points),
                AuditedMethod("ppf", lognormal_ppf, SPECIAL_RTOL, quantile_points),
                AuditedMethod("isf", lognormal_isf, SPECIAL_RTOL, survival_points),
                *moments(
                    mean=lambda p, _x: mp.e ** (mp.mpf(p[0]) + mp.mpf(p[1]) ** 2 / 2),
                    variance=lambda p, _x: (
                        (mp.e ** mp.mpf(p[1]) ** 2 - 1) * mp.e ** (2 * mp.mpf(p[0]) + mp.mpf(p[1]) ** 2)
                    ),
                    median=lambda p, _x: mp.e ** mp.mpf(p[0]),
                    entropy=lambda p, _x: mp.mpf(p[0]) + mp.log(2 * mp.pi * mp.e * mp.mpf(p[1]) ** 2) / 2,
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="Exponential",
            build=lambda p: Exponential(rate=p[0]),
            param_names=("rate",),
            params=((1.0,), (1e-8,), (1e8,), (0.3,), (100.0,)),
            methods=(
                AuditedMethod("pdf", exponential_pdf, CLOSED_FORM_RTOL, exponential_points),
                AuditedMethod("log_pdf", exponential_log_pdf, CLOSED_FORM_RTOL, exponential_points),
                AuditedMethod("cdf", exponential_cdf, CLOSED_FORM_RTOL, exponential_points),
                AuditedMethod("log_cdf", stable_log(exponential_cdf, exponential_sf), LOG_RTOL, exponential_points),
                AuditedMethod("sf", exponential_sf, CLOSED_FORM_RTOL, exponential_points),
                AuditedMethod("log_sf", exponential_log_sf, CLOSED_FORM_RTOL, exponential_points),
                AuditedMethod("ppf", exponential_ppf, CLOSED_FORM_RTOL, quantile_points),
                AuditedMethod("isf", exponential_isf, CLOSED_FORM_RTOL, survival_points),
                *moments(
                    mean=lambda p, _x: 1 / mp.mpf(p[0]),
                    variance=lambda p, _x: cast("mp.mpf", 1 / mp.mpf(p[0]) ** 2),
                    median=lambda p, _x: mp.log(2) / mp.mpf(p[0]),
                    entropy=lambda p, _x: 1 - mp.log(mp.mpf(p[0])),
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="Cauchy",
            build=lambda p: Cauchy(loc=p[0], scale=p[1]),
            param_names=("loc", "scale"),
            params=((0.0, 1.0), (0.0, 1e-8), (0.0, 1e8), (5.0, 2.0), (-3.0, 0.5), (1e6, 1e3)),
            methods=(
                AuditedMethod("pdf", cauchy_pdf, CLOSED_FORM_RTOL, cauchy_points),
                AuditedMethod("log_pdf", cauchy_log_pdf, CLOSED_FORM_RTOL, cauchy_points),
                AuditedMethod("cdf", cauchy_cdf, CLOSED_FORM_RTOL, cauchy_points),
                AuditedMethod("log_cdf", stable_log(cauchy_cdf, cauchy_sf), CLOSED_FORM_RTOL, cauchy_points),
                AuditedMethod("sf", cauchy_sf, CLOSED_FORM_RTOL, cauchy_points),
                AuditedMethod("log_sf", stable_log(cauchy_sf, cauchy_cdf), CLOSED_FORM_RTOL, cauchy_points),
                AuditedMethod("ppf", cauchy_ppf, CLOSED_FORM_RTOL, quantile_points),
                AuditedMethod("isf", cauchy_isf, CLOSED_FORM_RTOL, survival_points),
                *moments(
                    mean=undefined_moment,
                    variance=undefined_moment,
                    median=lambda p, _x: mp.mpf(p[0]),
                    entropy=lambda p, _x: mp.log(4 * mp.pi * mp.mpf(p[1])),
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="Pareto",
            build=lambda p: Pareto(scale=p[0], shape=p[1]),
            param_names=("scale", "shape"),
            # Eight decades of `shape` either side of 1: at `1e8` the mass sits within `1e-7` of `scale`,
            # at `1e-8` `sf` is still `0.9999` at the largest representable `x`.
            params=((1.0, 1.0), (1.0, 1e-8), (1.0, 1e8), (1e-8, 2.5), (1e8, 0.5), (3.0, 10.0), (1e-5, 100.0)),
            methods=(
                AuditedMethod("pdf", pareto_pdf, CLOSED_FORM_RTOL, pareto_points),
                AuditedMethod("log_pdf", pareto_log_pdf, CLOSED_FORM_RTOL, pareto_points),
                AuditedMethod("cdf", pareto_cdf, CLOSED_FORM_RTOL, pareto_points),
                AuditedMethod("log_cdf", stable_log(pareto_cdf, pareto_sf), LOG_RTOL, pareto_points),
                AuditedMethod("sf", pareto_sf, CLOSED_FORM_RTOL, pareto_points),
                AuditedMethod("log_sf", pareto_log_sf, CLOSED_FORM_RTOL, pareto_points),
                AuditedMethod("ppf", pareto_ppf, CLOSED_FORM_RTOL, quantile_points),
                AuditedMethod("isf", pareto_isf, CLOSED_FORM_RTOL, survival_points),
                *moments(
                    mean=pareto_mean,
                    variance=pareto_variance,
                    median=lambda p, _x: mp.mpf(p[0]) * mp.mpf(2) ** (1 / mp.mpf(p[1])),
                    entropy=lambda p, _x: mp.log(mp.mpf(p[0]) / mp.mpf(p[1])) + 1 / mp.mpf(p[1]) + 1,
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="Weibull",
            build=lambda p: Weibull(shape=p[0], scale=p[1]),
            param_names=("shape", "scale"),
            # Eight decades of `shape` either side of 1: at `1e8` the mass sits within `1e-7` of `scale`;
            # at `1e-8` every moment has left `float64`. `(100.0, 1e-5)` overflows `scale^-shape`. The last two put
            # `shape / scale` below the normal range while the density at `x << scale` is ordinary.
            params=(
                (1.0, 1.0),
                (0.5, 2.0),
                (3.0, 1.0),
                (1e-8, 1.0),
                (1e8, 3.0),
                (2.0, 1e-8),
                (2.0, 1e8),
                (100.0, 1e-5),
                (1e-35, 1e300),
                (1e-30, 1e308),
            ),
            methods=(
                AuditedMethod("pdf", weibull_pdf, CLOSED_FORM_RTOL, weibull_points),
                AuditedMethod("log_pdf", weibull_log_pdf, CLOSED_FORM_RTOL, weibull_points),
                AuditedMethod("cdf", weibull_cdf, CLOSED_FORM_RTOL, weibull_points),
                AuditedMethod("log_cdf", stable_log(weibull_cdf, weibull_sf), LOG_RTOL, weibull_points),
                AuditedMethod("sf", weibull_sf, CLOSED_FORM_RTOL, weibull_points),
                AuditedMethod("log_sf", weibull_log_sf, CLOSED_FORM_RTOL, weibull_points),
                AuditedMethod("ppf", weibull_ppf, CLOSED_FORM_RTOL, quantile_points),
                AuditedMethod("isf", weibull_isf, CLOSED_FORM_RTOL, survival_points),
                AuditedMethod("mean", weibull_mean, SPECIAL_RTOL),
                AuditedMethod("variance", weibull_variance, SPECIAL_RTOL),
                AuditedMethod("std", sqrt_of(weibull_variance), SPECIAL_RTOL),
                AuditedMethod("median", weibull_median, CLOSED_FORM_RTOL),
                AuditedMethod("entropy", weibull_entropy, CLOSED_FORM_RTOL),
            ),
        ),
        DistributionSpec(
            name="Gamma",
            build=lambda p: Gamma(shape=p[0], rate=p[1]),
            param_names=("shape", "rate"),
            # Eight decades of `shape` either side of 1: at `1e-8` all but `7e-6` of the mass sits below the
            # smallest positive double, at `1e8` the prefactor's textbook form cancels to `1e-7`. `10`, `30` and
            # `100` sit on the prefactor's, the entropy's and the tails' switch to their asymptotic expansions.
            params=(
                (1.0, 1.0),
                (0.5, 2.0),
                (2.0, 1.5),
                (1e-8, 1.0),
                (1e-3, 5.0),
                (10.0, 0.5),
                (30.0, 4.0),
                (100.0, 2.0),
                (1e4, 1.0),
                (1e8, 3.0),
                (2.0, 1e-8),
                (2.0, 1e8),
            ),
            methods=(
                AuditedMethod("pdf", gamma_pdf, SPECIAL_RTOL, gamma_points),
                AuditedMethod("log_pdf", gamma_log_pdf, LOG_RTOL, gamma_points),
                AuditedMethod("cdf", gamma_cdf, SPECIAL_RTOL, gamma_points),
                AuditedMethod("log_cdf", gamma_log_cdf, LOG_RTOL, gamma_points),
                AuditedMethod("sf", gamma_sf, SPECIAL_RTOL, gamma_points),
                AuditedMethod("log_sf", gamma_log_sf, LOG_RTOL, gamma_points),
                AuditedMethod("ppf", gamma_ppf, CLOSED_FORM_RTOL, quantile_points, seeded_oracle=True),
                AuditedMethod("isf", gamma_isf, CLOSED_FORM_RTOL, survival_points, seeded_oracle=True),
                AuditedMethod("mean", lambda p, _x: mp.mpf(p[0]) / mp.mpf(p[1]), CLOSED_FORM_RTOL),
                AuditedMethod("variance", lambda p, _x: mp.mpf(p[0]) / mp.mpf(p[1]) ** 2, CLOSED_FORM_RTOL),
                AuditedMethod("std", lambda p, _x: mp.sqrt(mp.mpf(p[0])) / mp.mpf(p[1]), CLOSED_FORM_RTOL),
                AuditedMethod("median", at_median_seeded(gamma_ppf), CLOSED_FORM_RTOL, seeded_oracle=True),
                AuditedMethod("entropy", gamma_entropy, SPECIAL_RTOL),
            ),
        ),
        DistributionSpec(
            name="ChiSquared",
            build=lambda p: ChiSquared(dof=p[0]),
            param_names=("dof",),
            # The Gamma sweep's eight decades of shape either side of `1`, at `dof = 2 shape`. `2`, `20`, `60` and
            # `200` put the shape on the exponential and on the prefactor's, the entropy's and the tails' switches.
            params=(
                (2e-8,),
                (2e-3,),
                (1.0,),
                (2.0,),
                (3.0,),
                (20.0,),
                (60.0,),
                (200.0,),
                (2e4,),
                (2e8,),
            ),
            methods=(
                AuditedMethod("pdf", at_half_dof(gamma_pdf), SPECIAL_RTOL, at_half_dof(gamma_points)),
                AuditedMethod("log_pdf", at_half_dof(gamma_log_pdf), LOG_RTOL, at_half_dof(gamma_points)),
                AuditedMethod("cdf", at_half_dof(gamma_cdf), SPECIAL_RTOL, at_half_dof(gamma_points)),
                AuditedMethod("log_cdf", at_half_dof(gamma_log_cdf), LOG_RTOL, at_half_dof(gamma_points)),
                AuditedMethod("sf", at_half_dof(gamma_sf), SPECIAL_RTOL, at_half_dof(gamma_points)),
                AuditedMethod("log_sf", at_half_dof(gamma_log_sf), LOG_RTOL, at_half_dof(gamma_points)),
                AuditedMethod("ppf", at_half_dof(gamma_ppf), CLOSED_FORM_RTOL, quantile_points, seeded_oracle=True),
                AuditedMethod("isf", at_half_dof(gamma_isf), CLOSED_FORM_RTOL, survival_points, seeded_oracle=True),
                AuditedMethod("mean", lambda p, _x: mp.mpf(p[0]), CLOSED_FORM_RTOL),
                AuditedMethod("variance", lambda p, _x: 2 * mp.mpf(p[0]), CLOSED_FORM_RTOL),
                AuditedMethod("std", sqrt_of(lambda p, _x: 2 * mp.mpf(p[0])), CLOSED_FORM_RTOL),
                AuditedMethod("median", at_median_seeded(at_half_dof(gamma_ppf)), CLOSED_FORM_RTOL, seeded_oracle=True),
                AuditedMethod("entropy", at_half_dof(gamma_entropy), SPECIAL_RTOL),
            ),
        ),
        DistributionSpec(
            name="Uniform",
            build=lambda p: Uniform(min=p[0], max=p[1]),
            param_names=("lo", "hi"),
            # `(-1.0, 0.0)` and `(-1e10, 1.0)` are here for `isf`, and only for `isf`: they are the
            # spans where the upper end of the answer sits at or near *zero*, so an absolutely
            # quantised quantile becomes a relatively wrong result. `Uniform(-1, 0).isf(1e-17)`
            # returned `0.0` against a true `-1e-17` and no span in the original list could see it.
            params=(
                (0.0, 1.0),
                (-1e8, 1e8),
                (0.0, 1e-8),
                (-3.0, 7.0),
                (1e6, 1e6 + 1.0),
                (-1.0, 0.0),
                (-1e10, 1.0),
            ),
            methods=(
                AuditedMethod("pdf", uniform_pdf, CLOSED_FORM_RTOL, uniform_points),
                AuditedMethod("log_pdf", uniform_log_pdf, CLOSED_FORM_RTOL, uniform_points),
                AuditedMethod("cdf", uniform_cdf, CLOSED_FORM_RTOL, uniform_points),
                AuditedMethod("log_cdf", stable_log(uniform_cdf, uniform_sf), LOG_RTOL, uniform_points),
                AuditedMethod("sf", uniform_sf, CLOSED_FORM_RTOL, uniform_points),
                AuditedMethod("log_sf", stable_log(uniform_sf, uniform_cdf), LOG_RTOL, uniform_points),
                AuditedMethod("ppf", uniform_ppf, CLOSED_FORM_RTOL, quantile_points),
                AuditedMethod("isf", uniform_isf, CLOSED_FORM_RTOL, survival_points),
                *moments(
                    mean=lambda p, _x: (mp.mpf(p[0]) + mp.mpf(p[1])) / 2,
                    variance=lambda p, _x: (mp.mpf(p[1]) - mp.mpf(p[0])) ** 2 / 12,
                    median=lambda p, _x: (mp.mpf(p[0]) + mp.mpf(p[1])) / 2,
                    entropy=lambda p, _x: mp.log(mp.mpf(p[1]) - mp.mpf(p[0])),
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="Bernoulli",
            build=lambda p: Bernoulli(p=p[0]),
            param_names=("p",),
            # `1e-17` sits in the one gap the rest of this list leaves: small enough that `1 - p`
            # rounds to exactly `1.0` (which `1e-16` does not), yet large enough that the quantile
            # grid can get *below* it (which `1e-300` does not). Both conditions are needed to see
            # the `isf` / `ppf(1)` defect, which is why a list spanning 300 decades still missed it.
            params=(
                (0.5,),
                (0.001,),
                (0.999,),
                (1e-16,),
                (1e-17,),
                (1 - 1e-16,),
                (1e-300,),
                (0.0,),
                (1.0,),
            ),
            methods=(
                AuditedMethod("pmf", bernoulli_pmf, CLOSED_FORM_RTOL, bernoulli_points),
                AuditedMethod("log_pmf", bernoulli_log_pmf, LOG_RTOL, bernoulli_points),
                AuditedMethod("cdf", bernoulli_cdf, CLOSED_FORM_RTOL, bernoulli_points),
                AuditedMethod("log_cdf", stable_log(bernoulli_cdf, bernoulli_sf), LOG_RTOL, bernoulli_points),
                AuditedMethod("sf", bernoulli_sf, CLOSED_FORM_RTOL, bernoulli_points),
                AuditedMethod("log_sf", stable_log(bernoulli_sf, bernoulli_cdf), LOG_RTOL, bernoulli_points),
                AuditedMethod("ppf", bernoulli_ppf, CLOSED_FORM_RTOL, quantile_points),
                AuditedMethod("isf", bernoulli_isf, CLOSED_FORM_RTOL, survival_points),
                *moments(
                    mean=lambda p, _x: mp.mpf(p[0]),
                    variance=lambda p, _x: mp.mpf(p[0]) * (1 - mp.mpf(p[0])),
                    median=at_median(bernoulli_ppf),
                    entropy=bernoulli_entropy,
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="Beta",
            build=lambda p: Beta(a=p[0], b=p[1]),
            param_names=("a", "b"),
            params=(
                (2.0, 3.0),
                (200.0, 2.0),
                (2.0, 200.0),
                (80.0, 90.0),
                (0.05, 0.05),
                (0.5, 0.5),
                (1.0, 1.0),
                (1000.0, 1000.0),
                (0.1, 500.0),
                # No inverse or `median` at the last two: their oracle refines through `mp.betainc`.
                (1e6, 1e6),
                (3e5, 7e5),
            ),
            methods=(
                AuditedMethod("pdf", beta_pdf, SPECIAL_RTOL, unit_interval_points),
                AuditedMethod("log_pdf", beta_log_pdf, LOG_RTOL, unit_interval_points),
                AuditedMethod("cdf", beta_cdf, SPECIAL_RTOL, unit_interval_points),
                AuditedMethod("log_cdf", stable_log(beta_cdf, beta_sf), LOG_RTOL, unit_interval_points),
                AuditedMethod("sf", beta_sf, SPECIAL_RTOL, unit_interval_points),
                AuditedMethod("log_sf", stable_log(beta_sf, beta_cdf), LOG_RTOL, unit_interval_points),
                AuditedMethod(
                    "ppf", beta_ppf, SPECIAL_RTOL, quantile_points, seeded_oracle=True, max_first_param=BETAINC_SHAPES
                ),
                AuditedMethod(
                    "isf", beta_isf, SPECIAL_RTOL, survival_points, seeded_oracle=True, max_first_param=BETAINC_SHAPES
                ),
                *replacing(
                    moments(
                        mean=lambda p, _x: mp.mpf(p[0]) / (mp.mpf(p[0]) + mp.mpf(p[1])),
                        variance=lambda p, _x: (
                            mp.mpf(p[0])
                            * mp.mpf(p[1])
                            / ((mp.mpf(p[0]) + mp.mpf(p[1])) ** 2 * (mp.mpf(p[0]) + mp.mpf(p[1]) + 1))
                        ),
                        median=lambda _p, _x: mp.mpf(0),
                        entropy=beta_entropy,
                        tolerance=SPECIAL_RTOL,
                    ),
                    AuditedMethod(
                        "median",
                        at_median_seeded(beta_ppf),
                        SPECIAL_RTOL,
                        seeded_oracle=True,
                        max_first_param=BETAINC_SHAPES,
                    ),
                ),
            ),
        ),
        DistributionSpec(
            name="Binomial",
            build=lambda p: Binomial(n=p[0], p=p[1]),
            param_names=("n", "p"),
            # `n` tops out at `1e6` because the inverses' tolerance is relative: past it, a support point one off
            # is inside `DISCRETE_PPF_RTOL`. Not at a `p` near `0` or `1`, where the oracle's series needs 100 times the
            # terms.
            params=(
                (10, 0.5),
                (1000, 0.5),
                (5000, 0.001),
                (50, 1e-8),
                (1000, 0.999),
                (10, 0.0),
                (10, 1.0),
                (5000, 0.5),
                (10**6, 0.5),
                (10**6, 0.3),
            ),
            methods=(
                AuditedMethod("pmf", binomial_pmf, SPECIAL_RTOL, discrete_points),
                AuditedMethod("log_pmf", binomial_log_pmf, LOG_RTOL, discrete_points),
                AuditedMethod("cdf", binomial_cdf, SPECIAL_RTOL, discrete_points),
                AuditedMethod("log_cdf", stable_log(binomial_cdf, binomial_sf), LOG_RTOL, discrete_points),
                AuditedMethod("sf", binomial_sf, SPECIAL_RTOL, discrete_points),
                AuditedMethod("log_sf", stable_log(binomial_sf, binomial_cdf), LOG_RTOL, discrete_points),
                AuditedMethod("ppf", binomial_ppf, DISCRETE_PPF_RTOL, discrete_quantile_points),
                AuditedMethod("isf", binomial_isf, DISCRETE_PPF_RTOL, survival_points),
                *replacing(
                    moments(
                        mean=lambda p, _x: mp.mpf(p[0]) * mp.mpf(p[1]),
                        variance=lambda p, _x: mp.mpf(p[0]) * mp.mpf(p[1]) * (1 - mp.mpf(p[1])),
                        median=at_median(binomial_ppf),
                        entropy=binomial_entropy,
                        tolerance=SPECIAL_RTOL,
                    ),
                    AuditedMethod("entropy", binomial_entropy, ENTROPY_SUM_RTOL, max_first_param=1000.0),
                ),
            ),
        ),
        DistributionSpec(
            name="Geometric",
            build=lambda p: Geometric(p=p[0]),
            param_names=("p",),
            # `0.5` makes every power-of-two quantile boundary (`q = 0.75` against `p = 0.5`) land
            # exactly at oracle precision, which is where a discrete inverse most wants to slip an
            # off-by-one; `1e-8` is the smallest audited `p` because smaller values push the inverse
            # search bracket past float64's exact-integer range.
            params=(
                (0.3,),
                (0.5,),
                (0.9,),
                (0.999,),
                (0.001,),
                (1e-8,),
                (1 - 1e-12,),
                (1.0,),
            ),
            methods=(
                AuditedMethod("pmf", geometric_pmf, CLOSED_FORM_RTOL, geometric_points),
                AuditedMethod("log_pmf", geometric_log_pmf, LOG_RTOL, geometric_points),
                AuditedMethod("cdf", geometric_cdf, CLOSED_FORM_RTOL, geometric_points),
                AuditedMethod("log_cdf", stable_log(geometric_cdf, geometric_sf), LOG_RTOL, geometric_points),
                AuditedMethod("sf", geometric_sf, CLOSED_FORM_RTOL, geometric_points),
                AuditedMethod("log_sf", stable_log(geometric_sf, geometric_cdf), LOG_RTOL, geometric_points),
                AuditedMethod("ppf", geometric_ppf, DISCRETE_PPF_RTOL, quantile_points),
                AuditedMethod("isf", geometric_isf, DISCRETE_PPF_RTOL, survival_points),
                *moments(
                    mean=lambda p, _x: 1 / mp.mpf(p[0]),
                    variance=lambda p, _x: (1 - mp.mpf(p[0])) / mp.mpf(p[0]) ** 2,
                    median=at_median(geometric_ppf),
                    entropy=geometric_entropy,
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="Poisson",
            build=lambda p: Poisson(rate=p[0]),
            param_names=("rate",),
            # `99.5` and `100` put the shapes near the mean on both sides of the incomplete gamma's switch to Temme's
            # expansion at `100`; `1e8` matches the Gamma sweep, past which the Kummer oracle stops converging.
            params=(
                (1e-8,),
                (1e-3,),
                (0.5,),
                (1.0,),
                (4.5,),
                (30.0,),
                (99.5,),
                (100.0,),
                (1e3,),
                (1e4,),
                (1e6,),
                (1e8,),
            ),
            methods=(
                AuditedMethod("pmf", poisson_pmf, SPECIAL_RTOL, poisson_points),
                AuditedMethod("log_pmf", poisson_log_pmf, LOG_RTOL, poisson_points),
                AuditedMethod("cdf", poisson_cdf, SPECIAL_RTOL, poisson_points),
                AuditedMethod("log_cdf", poisson_log_cdf, LOG_RTOL, poisson_points),
                AuditedMethod("sf", poisson_sf, SPECIAL_RTOL, poisson_points),
                AuditedMethod("log_sf", poisson_log_sf, LOG_RTOL, poisson_points),
                AuditedMethod("ppf", poisson_ppf, DISCRETE_PPF_RTOL, quantile_points, seeded_oracle=True),
                AuditedMethod("isf", poisson_isf, DISCRETE_PPF_RTOL, survival_points, seeded_oracle=True),
                AuditedMethod("mean", lambda p, _x: mp.mpf(p[0]), CLOSED_FORM_RTOL),
                AuditedMethod("variance", lambda p, _x: mp.mpf(p[0]), CLOSED_FORM_RTOL),
                AuditedMethod("std", sqrt_of(lambda p, _x: mp.mpf(p[0])), CLOSED_FORM_RTOL),
                AuditedMethod("median", at_median_seeded(poisson_ppf), DISCRETE_PPF_RTOL, seeded_oracle=True),
                # The sum costs `~20 sqrt(rate)` 50-digit log-gammas, so it stops at `1e5`; the asymptotic series the
                # library switches to at `100` only gains digits as `rate` grows.
                AuditedMethod("entropy", poisson_entropy, SPECIAL_RTOL, max_first_param=1e5),
            ),
        ),
        DistributionSpec(
            name="NegativeBinomial",
            build=lambda p: NegativeBinomial(r=p[0], p=p[1]),
            param_names=("r", "p"),
            # `r` from `1e-8` to `1e3` against `p` from `1e-8` to `1 - 1e-8`, then `r = 1e6` and `1e8` at `p = 0.3`
            # and `1 - 1e-8`: the oracle's `2F1` takes over 10 s a probe from `r = 1e4` at `p = 1e-6`, and at
            # `r = 1e6` it does not return for `p = 1e-3` or near the mean at `p = 0.9`. `(10, 1e-15)` puts the mean
            # past `2 ** 53`.
            params=(
                *((r, p) for r in (1e-8, 1e-3, 0.5, 1.0, 10.0, 1e3) for p in (1e-8, 1e-3, 0.3, 0.9, 1.0 - 1e-8)),
                *((r, p) for r in (1e6, 1e8) for p in (0.3, 1.0 - 1e-8)),
                (10.0, 1e-15),
            ),
            methods=(
                AuditedMethod("pmf", negative_binomial_pmf, SPECIAL_RTOL, negative_binomial_points),
                AuditedMethod("log_pmf", negative_binomial_log_pmf, LOG_RTOL, negative_binomial_points),
                AuditedMethod("cdf", negative_binomial_cdf, SPECIAL_RTOL, negative_binomial_points),
                AuditedMethod("log_cdf", negative_binomial_log_cdf, LOG_RTOL, negative_binomial_points),
                AuditedMethod("sf", negative_binomial_sf, SPECIAL_RTOL, negative_binomial_points),
                AuditedMethod("log_sf", negative_binomial_log_sf, LOG_RTOL, negative_binomial_points),
                AuditedMethod("ppf", negative_binomial_ppf, DISCRETE_PPF_RTOL, quantile_points, seeded_oracle=True),
                AuditedMethod("isf", negative_binomial_isf, DISCRETE_PPF_RTOL, survival_points, seeded_oracle=True),
                AuditedMethod("mean", lambda p, _x: mp.mpf(p[0]) * (1 - mp.mpf(p[1])) / mp.mpf(p[1]), CLOSED_FORM_RTOL),
                AuditedMethod(
                    "variance", lambda p, _x: mp.mpf(p[0]) * (1 - mp.mpf(p[1])) / mp.mpf(p[1]) ** 2, CLOSED_FORM_RTOL
                ),
                AuditedMethod(
                    "std", lambda p, _x: mp.sqrt(mp.mpf(p[0]) * (1 - mp.mpf(p[1]))) / mp.mpf(p[1]), CLOSED_FORM_RTOL
                ),
                AuditedMethod("median", at_median_seeded(negative_binomial_ppf), DISCRETE_PPF_RTOL, seeded_oracle=True),
            ),
        ),
        DistributionSpec(
            name="DiscreteUniform",
            build=lambda p: DiscreteUniform(min=p[0], max=p[1]),
            param_names=("min", "max"),
            # Both bounds inclusive. The regimes cover negative bounds, a one-point mass (`min ==
            # max`), a two-point support, a wide span that stresses the inverse searches, and a
            # support large enough that the log methods have a tail to lose (`1 / N ~ 1e-9`).
            params=(
                (0, 5),
                (-4, 4),
                (1, 2),
                (3, 3),
                (7, 60),
                (-20, -10),
                (-1000, 1000),
                (0, 10**6),
                (0, 10**9),
            ),
            methods=(
                AuditedMethod("pmf", discrete_uniform_pmf, CLOSED_FORM_RTOL, discrete_uniform_points),
                AuditedMethod("log_pmf", discrete_uniform_log_pmf, LOG_RTOL, discrete_uniform_points),
                AuditedMethod("cdf", discrete_uniform_cdf, CLOSED_FORM_RTOL, discrete_uniform_points),
                AuditedMethod(
                    "log_cdf",
                    stable_log(discrete_uniform_cdf, discrete_uniform_sf),
                    LOG_RTOL,
                    discrete_uniform_points,
                ),
                AuditedMethod("sf", discrete_uniform_sf, CLOSED_FORM_RTOL, discrete_uniform_points),
                AuditedMethod(
                    "log_sf",
                    stable_log(discrete_uniform_sf, discrete_uniform_cdf),
                    LOG_RTOL,
                    discrete_uniform_points,
                ),
                AuditedMethod("ppf", discrete_uniform_ppf, DISCRETE_PPF_RTOL, quantile_points),
                AuditedMethod("isf", discrete_uniform_isf, DISCRETE_PPF_RTOL, survival_points),
                *discrete_uniform_moments,
            ),
        ),
        DistributionSpec(
            # The moments only, at bounds where `min + max` overflows `Int64`: the regime that
            # catches an integer formula wrapping, which no span inside `10**6` can reach.
            #
            # The value-keyed methods are absent because a probe arrives as a `float` and a support
            # this narrow collapses onto one `Float64` (the step is 1024 wide at `2**62`), so no
            # answer can distinguish its points; `cdf_test.py` and `sf_test.py` pin the exact `int`
            # spelling instead. `ppf` / `isf` are absent for a different reason: they genuinely lose
            # points here, on the output side, and that limit is recorded in
            # `docs/explanation/accuracy.md` rather than audited.
            name="DiscreteUniformI64Edge",
            build=lambda p: DiscreteUniform(min=p[0], max=p[1]),
            param_names=("min", "max"),
            params=(
                # Narrow and wide on each side. Every pair overflows `min + max` while keeping the
                # width `max - min + 1` inside `i64::MAX`, which is what the validator itself checks:
                # a pair that overflows the width is a legitimate `ComputeError`, not a probe.
                (2**62, 2**62 + 10),
                (2**62, 2**63 - 1),
                (-(2**63) + 1, -(2**63) + 11),
                (-(2**63) + 1, -(2**62)),
            ),
            methods=discrete_uniform_moments,
        ),
        DistributionSpec(
            name="StudentsT",
            build=lambda p: StudentsT(dof=p[0], loc=p[1], scale=p[2]),
            param_names=("dof", "loc", "scale"),
            # Eleven decades of `dof`, the moment regimes at `1` and `2`, the closed-form quantiles at `1`, `2` and `4`,
            # the solver at `3`, and the entropy's switch to its series at `20`; `loc` and `scale` far from `(0, 1)`
            # on each side of the bulk.
            params=(
                (1e-3, 0.0, 1.0),
                (0.1, 0.0, 1.0),
                (0.1, -3.5, 1e8),
                (1.0, 0.0, 1.0),
                (1.0, -3.5, 1e-8),
                (2.0, 0.0, 1.0),
                (3.0, 0.0, 1.0),
                (3.0, -3.5, 1e-8),
                (3.0, 0.0, 1e8),
                (4.0, -3.5, 1.0),
                (10.0, 0.0, 1.0),
                (20.0, -3.5, 1e-8),
                (1e3, 0.0, 1.0),
                (1e6, -3.5, 1e8),
                (1e8, 0.0, 1.0),
            ),
            methods=(
                AuditedMethod("pdf", students_t_pdf, SPECIAL_RTOL, students_t_points),
                AuditedMethod("log_pdf", students_t_log_pdf, LOG_RTOL, students_t_points),
                AuditedMethod("cdf", students_t_cdf, SPECIAL_RTOL, students_t_points),
                AuditedMethod("log_cdf", stable_log(students_t_cdf, students_t_sf), LOG_RTOL, students_t_points),
                AuditedMethod("sf", students_t_sf, SPECIAL_RTOL, students_t_points),
                AuditedMethod("log_sf", stable_log(students_t_sf, students_t_cdf), LOG_RTOL, students_t_points),
                AuditedMethod("ppf", students_t_ppf, SPECIAL_RTOL, students_t_quantile_points, seeded_oracle=True),
                AuditedMethod("isf", students_t_isf, SPECIAL_RTOL, students_t_survival_points, seeded_oracle=True),
                *moments(
                    mean=students_t_mean,
                    variance=students_t_variance,
                    median=lambda p, _x: mp.mpf(p[1]),
                    entropy=students_t_entropy,
                    tolerance=SPECIAL_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="Laplace",
            build=lambda p: Laplace(loc=p[0], scale=p[1]),
            param_names=("loc", "scale"),
            params=((0.0, 1.0), (0.0, 1e-8), (0.0, 1e8), (5.0, 2.0), (-3.0, 0.5), (1e6, 1e3)),
            methods=(
                AuditedMethod("pdf", laplace_pdf, CLOSED_FORM_RTOL, laplace_points),
                AuditedMethod("log_pdf", laplace_log_pdf, CLOSED_FORM_RTOL, laplace_points),
                AuditedMethod("cdf", laplace_cdf, CLOSED_FORM_RTOL, laplace_points),
                AuditedMethod("log_cdf", laplace_log_cdf, CLOSED_FORM_RTOL, laplace_points),
                AuditedMethod("sf", laplace_sf, CLOSED_FORM_RTOL, laplace_points),
                AuditedMethod("log_sf", laplace_log_sf, CLOSED_FORM_RTOL, laplace_points),
                AuditedMethod("ppf", laplace_ppf, CLOSED_FORM_RTOL, quantile_points),
                AuditedMethod("isf", laplace_isf, CLOSED_FORM_RTOL, survival_points),
                *moments(
                    mean=lambda p, _x: mp.mpf(p[0]),
                    variance=lambda p, _x: cast("mp.mpf", 2 * mp.mpf(p[1]) ** 2),
                    median=lambda p, _x: mp.mpf(p[0]),
                    entropy=lambda p, _x: 1 + mp.log(2 * mp.mpf(p[1])),
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="Gumbel",
            build=lambda p: Gumbel(loc=p[0], scale=p[1]),
            param_names=("loc", "scale"),
            params=((0.0, 1.0), (0.0, 1e-8), (0.0, 1e8), (5.0, 2.0), (-3.0, 0.5), (1e6, 1e3)),
            methods=(
                AuditedMethod("pdf", gumbel_pdf, CLOSED_FORM_RTOL, gumbel_points),
                AuditedMethod("log_pdf", gumbel_log_pdf, CLOSED_FORM_RTOL, gumbel_points),
                AuditedMethod("cdf", gumbel_cdf, CLOSED_FORM_RTOL, gumbel_points),
                AuditedMethod("log_cdf", gumbel_log_cdf, CLOSED_FORM_RTOL, gumbel_points),
                AuditedMethod("sf", gumbel_sf, CLOSED_FORM_RTOL, gumbel_points),
                AuditedMethod("log_sf", gumbel_log_sf, CLOSED_FORM_RTOL, gumbel_points),
                AuditedMethod("ppf", gumbel_ppf, CLOSED_FORM_RTOL, quantile_points),
                AuditedMethod("isf", gumbel_isf, CLOSED_FORM_RTOL, survival_points),
                *moments(
                    mean=lambda p, _x: mp.mpf(p[0]) + mp.euler * mp.mpf(p[1]),
                    variance=lambda p, _x: cast("mp.mpf", mp.pi**2 / 6 * mp.mpf(p[1]) ** 2),
                    median=lambda p, _x: mp.mpf(p[0]) - mp.mpf(p[1]) * mp.log(mp.log(2)),
                    entropy=lambda p, _x: mp.log(mp.mpf(p[1])) + mp.euler + 1,
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="Triangular",
            build=lambda p: Triangular(min=p[0], mode=p[1], max=p[2]),
            param_names=("min", "mode", "max"),
            # An end on `0` makes a distance from it the whole answer, so a quantile read from the far end shows up as a
            # relative error; the mode on each end and next to one is where a piece's width is `0` or tiny.
            params=(
                (0.0, 0.5, 1.0),
                (0.0, 0.0, 1.0),
                (-1.0, 0.0, 0.0),
                (-1.0, -0.5, 0.0),
                (0.0, 1.0 - 1e-9, 1.0),
                (-3.0, 2.0, 7.0),
                (-2.0, 0.0, 1.0),
                (-1e8, 0.0, 1e8),
                (0.0, 2.5e-9, 1e-8),
                (1e6, 1e6 + 0.3, 1e6 + 1.0),
                (-1e10, 0.5, 1.0),
            ),
            methods=(
                AuditedMethod("pdf", triangular_pdf, CLOSED_FORM_RTOL, triangular_points),
                AuditedMethod("log_pdf", triangular_log_pdf, CLOSED_FORM_RTOL, triangular_points),
                AuditedMethod("cdf", triangular_cdf, CLOSED_FORM_RTOL, triangular_points),
                AuditedMethod(
                    "log_cdf", stable_log(triangular_cdf, triangular_sf), CLOSED_FORM_RTOL, triangular_points
                ),
                AuditedMethod("sf", triangular_sf, CLOSED_FORM_RTOL, triangular_points),
                AuditedMethod("log_sf", stable_log(triangular_sf, triangular_cdf), CLOSED_FORM_RTOL, triangular_points),
                AuditedMethod("ppf", triangular_ppf, CLOSED_FORM_RTOL, triangular_quantile_points),
                AuditedMethod("isf", triangular_isf, CLOSED_FORM_RTOL, triangular_survival_points),
                *moments(
                    mean=lambda p, _x: sum(map(mp.mpf, p)) / 3,
                    variance=triangular_variance,
                    median=triangular_median,
                    entropy=triangular_entropy,
                    tolerance=CLOSED_FORM_RTOL,
                ),
            ),
        ),
        DistributionSpec(
            name="InverseGamma",
            build=lambda p: InverseGamma(shape=p[0], scale=p[1]),
            param_names=("shape", "scale"),
            # The Gamma sweep's shapes, read at `t = scale / x`; `0.5`, `1.5` and `2` put the mean and the variance
            # on both sides of their divergence.
            params=(
                (1.0, 1.0),
                (0.5, 2.0),
                (1.5, 1.0),
                (2.0, 1.5),
                (3.0, 1.0),
                (1e-8, 1.0),
                (1e-3, 5.0),
                (10.0, 0.5),
                (30.0, 4.0),
                (100.0, 2.0),
                (1e4, 1.0),
                (1e8, 3.0),
                (2.0, 1e-8),
                (2.0, 1e8),
            ),
            methods=(
                AuditedMethod("pdf", inverse_gamma_pdf, SPECIAL_RTOL, inverse_gamma_points),
                AuditedMethod("log_pdf", inverse_gamma_log_pdf, LOG_RTOL, inverse_gamma_points),
                AuditedMethod("cdf", inverse_gamma_cdf, SPECIAL_RTOL, inverse_gamma_points),
                AuditedMethod("log_cdf", inverse_gamma_log_cdf, LOG_RTOL, inverse_gamma_points),
                AuditedMethod("sf", inverse_gamma_sf, SPECIAL_RTOL, inverse_gamma_points),
                AuditedMethod("log_sf", inverse_gamma_log_sf, LOG_RTOL, inverse_gamma_points),
                AuditedMethod("ppf", inverse_gamma_ppf, CLOSED_FORM_RTOL, quantile_points, seeded_oracle=True),
                AuditedMethod("isf", inverse_gamma_isf, CLOSED_FORM_RTOL, survival_points, seeded_oracle=True),
                AuditedMethod("mean", inverse_gamma_mean, CLOSED_FORM_RTOL),
                AuditedMethod("variance", inverse_gamma_variance, CLOSED_FORM_RTOL),
                AuditedMethod("std", sqrt_of(inverse_gamma_variance), CLOSED_FORM_RTOL),
                AuditedMethod("median", at_median_seeded(inverse_gamma_ppf), CLOSED_FORM_RTOL, seeded_oracle=True),
                AuditedMethod("entropy", inverse_gamma_entropy, SPECIAL_RTOL),
            ),
        ),
        DistributionSpec(
            name="Chi",
            build=lambda p: Chi(dof=p[0]),
            param_names=("dof",),
            # The ChiSquared sweep's `dof`, read at `t = x^2 / 2`; `1` puts the density at the origin on its switch,
            # `30` the moments on their series switch, and `1e-300` and `1e300` the moments at both ends.
            params=(
                (1e-300,),
                (2e-8,),
                (2e-3,),
                (0.5,),
                (1.0,),
                (2.0,),
                (3.0,),
                (20.0,),
                (math.nextafter(30.0, 0.0),),
                (30.0,),
                (200.0,),
                (2e4,),
                (2e8,),
                (1e300,),
            ),
            methods=(
                AuditedMethod("pdf", chi_pdf, SPECIAL_RTOL, chi_points, max_first_param=CHI_TAILS_UP_TO),
                AuditedMethod("log_pdf", chi_log_pdf, LOG_RTOL, chi_points, max_first_param=CHI_TAILS_UP_TO),
                AuditedMethod("cdf", chi_cdf, SPECIAL_RTOL, chi_points, max_first_param=CHI_TAILS_UP_TO),
                AuditedMethod("log_cdf", chi_log_cdf, LOG_RTOL, chi_points, max_first_param=CHI_TAILS_UP_TO),
                AuditedMethod("sf", chi_sf, SPECIAL_RTOL, chi_points, max_first_param=CHI_TAILS_UP_TO),
                AuditedMethod("log_sf", chi_log_sf, LOG_RTOL, chi_points, max_first_param=CHI_TAILS_UP_TO),
                AuditedMethod(
                    "ppf",
                    chi_ppf,
                    CLOSED_FORM_RTOL,
                    quantile_points,
                    seeded_oracle=True,
                    max_first_param=CHI_TAILS_UP_TO,
                ),
                AuditedMethod(
                    "isf",
                    chi_isf,
                    CLOSED_FORM_RTOL,
                    survival_points,
                    seeded_oracle=True,
                    max_first_param=CHI_TAILS_UP_TO,
                ),
                AuditedMethod("mean", chi_mean, CLOSED_FORM_RTOL),
                AuditedMethod("variance", chi_variance, CLOSED_FORM_RTOL),
                AuditedMethod("std", sqrt_of(chi_variance), CLOSED_FORM_RTOL),
                AuditedMethod(
                    "median",
                    at_median_seeded(chi_ppf),
                    CLOSED_FORM_RTOL,
                    seeded_oracle=True,
                    max_first_param=CHI_TAILS_UP_TO,
                ),
                AuditedMethod("entropy", chi_entropy, SPECIAL_RTOL),
            ),
        ),
    )


# Evaluation and classification.


@dataclass(frozen=True)
class Probe:
    """One evaluated (distribution, method, parameters, point) triple and its verdict."""

    distribution: str
    method: AuditedMethodName
    params: Params
    x: float | None
    origin: Origin
    observed: Observation
    expected: str
    category: Category
    rel_error: float
    excused: bool = False
    """`True` where the `OK` was earned by an absolute check, not by `rel_error`.

    Only ever set on an `OK` probe whose relative error is *worse* than the method's tolerance: a
    subnormal oracle, or an exactly-zero one. Those rows are correctly rounded and their relative
    number is meaningless, so [`summary_markdown`] must not let them set the worst-error column.
    """

    def row(self) -> str:
        """One markdown table row."""
        point = "-" if self.x is None else f"`{self.x!r}`"
        error = "-" if math.isnan(self.rel_error) else f"{self.rel_error:.3g}"
        return (
            f"| `{self.category}` | `{self.distribution}{self.params}` | `{self.method}` | {point} "
            f"| {self.observed.display()} | `{self.expected}` | {error} | {self.origin} |"
        )


def classify(value: float | None, expected: mp.mpf, tolerance: float) -> tuple[Category, float, bool]:  # noqa: C901, PLR0911
    """Bucket one probe; return its category, relative error, and whether it was excused absolutely.

    The order of the checks is the point: saturation is separated from mere inaccuracy, and both
    are separated from a value that is correctly saturated because the oracle itself has no
    `float64` representation.

    The third element is `True` only where an `OK` was earned by an absolute check *after* the
    relative one had already failed, so `rel_error` on that row describes nothing. See
    [`Probe.excused`].
    """
    if mp.isnan(expected):
        # No value exists (an undefined moment), so the one right answer is a null; a number where
        # the oracle has none is a defect, whatever its magnitude.
        return ("OK" if value is None else "DEGRADED"), math.nan, False
    if value is None or math.isnan(value):
        return "NAN", math.inf, False
    if math.isinf(value):
        if value > 0 and expected > LARGEST_FINITE:
            return "OK", 0.0, False
        if value < 0 and expected < -LARGEST_FINITE:
            return "OK", 0.0, False
        return ("UNDERFLOW" if value < 0 else "DEGRADED"), math.inf, False
    if mp.isinf(expected):
        return "DEGRADED", math.inf, False
    if value == 0.0:
        if expected == 0:
            return "OK", 0.0, False
        return ("OK", 0.0, False) if abs(expected) < SMALLEST_SUBNORMAL else ("UNDERFLOW", math.inf, False)
    if expected == 0:
        # An exactly-zero oracle admits no relative tolerance; every quantity audited here (a log,
        # an entropy, a probability) has a natural scale of 1, so the tolerance reads as absolute.
        within = abs(value) <= tolerance
        return ("OK" if within else "DEGRADED"), math.inf, within
    if (value > 0) != (expected > 0):
        return "SIGN", math.inf, False
    absolute = abs(mp.mpf(value) - expected)
    ratio = absolute / abs(expected)
    rel = float(ratio) if ratio < LARGEST_FINITE else math.inf
    if rel <= tolerance:
        return "OK", rel, False
    if abs(expected) < SMALLEST_NORMAL:
        # Gradual underflow: a subnormal has only the one spacing `2**-1074` left, so past the
        # relative check the correctly-rounded answer must still be allowed through absolutely.
        rounded = absolute <= SUBNORMAL_ULPS * SMALLEST_SUBNORMAL
        return ("OK" if rounded else "DEGRADED"), rel, rounded
    return "DEGRADED", rel, False


@dataclass(frozen=True)
class Observation:
    """What the library produced for one probe: a value, a null, or the error that aborted it."""

    value: float | None = None
    error: str | None = None

    def display(self) -> str:
        """The `Got` column of the report."""
        return f"**{self.error}**" if self.error is not None else repr(self.value)


def run_query(
    spec: DistributionSpec, method: AuditedMethod, params: Params, values: Sequence[float]
) -> list[float | None]:
    """One polars query for the whole probe batch, with column-valued parameters.

    Column-valued rather than scalar: it is one query per (method, parameter set), and the two
    paths are bit-identical by construction (they share the per-method body), which
    `value_keyed_test.py::test_value_keyed_scalar_fast_path_matches_per_row` pins.
    """
    rows = max(len(values), 1)
    # `pl.Series` infers `Int64` for an `int` parameter and `Float64` for a `float`, so the sweep spells
    # integer parameters (`Binomial.n`, the `DiscreteUniform` bounds) as `int`.
    columns = {name: pl.Series(name, [value] * rows) for name, value in zip(spec.param_names, params, strict=True)}
    dist = spec.build([pl.col(name) for name in spec.param_names])
    if method.points is None:
        return pl.DataFrame(columns).select(result=getattr(dist, method.name)())["result"].to_list()
    frame = pl.DataFrame({**columns, "x": pl.Series("x", list(values), dtype=pl.Float64())})
    return frame.select(result=getattr(dist, method.name)(pl.col("x")))["result"].to_list()


def evaluate(
    spec: DistributionSpec, method: AuditedMethod, params: Params, values: Sequence[float]
) -> list[Observation]:
    """Run one method over `values`, isolating a probe that aborts the query onto its own row.

    A `statrs` panic surfaces as an opaque `ComputeError` that kills the *whole batch*, so one bad
    probe would otherwise cost every other probe in its group and read as a crash of the instrument
    rather than a finding about the library. On failure the batch is retried one row at a time, which
    is slow and only ever runs on the error path.
    """
    try:
        return [Observation(value) for value in run_query(spec, method, params, values)]
    except Exception as batch_error:  # noqa: BLE001
        if method.points is None:
            return [Observation(error=summarise_error(batch_error))]
    observations: list[Observation] = []
    for x in values:
        try:
            observations.append(Observation(run_query(spec, method, params, [x])[0]))
        except Exception as row_error:  # noqa: BLE001, PERF203
            observations.append(Observation(error=summarise_error(row_error)))
    return observations


def summarise_error(error: Exception) -> str:
    """The first line of an exception, which is where the plugin panic message lands."""
    first = str(error).strip().splitlines()
    return f"{type(error).__name__}: {first[0]}" if first else type(error).__name__


def reference_value(method: AuditedMethod, params: Params, x: float, observed: float | None) -> mp.mpf:
    """The oracle value for one probe, feeding a seeded oracle the library's own answer.

    Coerced through [`real`]: `mpmath.betainc` returns an `mpc` with a negligible imaginary residue
    at some parameterisations, and a complex reference must become `ORACLE_UNAVAILABLE` rather than
    crash the sweep or silently compare as something else.
    """
    if not method.seeded_oracle:
        return real(method.oracle(params, x))  # type: ignore[call-arg]
    return real(method.oracle(params, x, math.nan if observed is None else observed))  # type: ignore[call-arg]


def audit_method(spec: DistributionSpec, method: AuditedMethod, rng: random.Random, samples: int) -> list[Probe]:
    """Probe one method across the whole parameter sweep."""
    probes: list[Probe] = []
    for params in spec.params:
        if params[0] > method.max_first_param:
            continue
        moment = method.points is None
        points: list[Point] = [(math.nan, "moment")] if moment else method.points(params, rng, samples)  # type: ignore[misc]
        observations = evaluate(spec, method, params, [] if moment else [x for x, _ in points])
        for (x, origin), observation in zip(points, observations, strict=True):
            point = None if moment else x
            if observation.error is not None:
                probes.append(Probe(spec.name, method.name, params, point, origin, observation, "-", "PANIC", math.nan))
                continue
            try:
                expected = reference_value(method, params, x, observation.value)
            except OracleUnavailableError as exc:
                probes.append(
                    Probe(
                        spec.name,
                        method.name,
                        params,
                        point,
                        origin,
                        observation,
                        str(exc),
                        "ORACLE_UNAVAILABLE",
                        math.nan,
                    )
                )
                continue
            category, rel, excused = classify(observation.value, expected, method.tolerance)
            probes.append(
                Probe(
                    spec.name,
                    method.name,
                    params,
                    point,
                    origin,
                    observation,
                    mp.nstr(expected, 17),
                    category,
                    rel,
                    excused,
                )
            )
    return probes


# Instrument controls.


@dataclass(frozen=True)
class ControlResult:
    """One instrument self-test and what it observed."""

    name: str
    expected_category: str
    observed: Category
    detail: str

    @property
    def passed(self) -> bool:
        """Whether the observed category is the one the control expects."""
        return self.observed == self.expected_category


def run_controls() -> list[ControlResult]:
    """Calibrate the instrument before trusting a single clean row from it.

    **Positive control**: at `Beta(200, 2)`, `x = 0.001` the oracle is a large finite negative and
    `log_cdf` saturated to `-inf` before Port B, so the instrument must call a `-inf` there
    `UNDERFLOW`. It is checked against a deliberately saturated value rather than the live library
    output, so the control keeps calibrating the tool *after* the library is fixed at exactly this
    point; the live category, reported alongside, is what flips from `UNDERFLOW` to `OK`.

    **Negative control**: `Normal.log_sf` at 40 sigma. That path was hardened with `ln_erfc`, so a
    flag there means the oracle or the comparison is wrong, not the library.
    """
    beta_params, beta_x = (200.0, 2.0), 0.001
    beta_oracle = ln(beta_cdf(beta_params, beta_x))
    saturated, _, _ = classify(-math.inf, beta_oracle, LOG_RTOL)
    beta_live = pl.DataFrame({"x": [beta_x]}).select(r=Beta(a=200.0, b=2.0).log_cdf(pl.col("x")))["r"].item()
    live_category, _, _ = classify(beta_live, beta_oracle, LOG_RTOL)

    normal_params, normal_x = (0.0, 1.0), 40.0
    normal_got = pl.DataFrame({"x": [normal_x]}).select(r=Normal(mu=0.0, sigma=1.0).log_sf(pl.col("x")))["r"].item()
    normal_oracle = ln(normal_sf(normal_params, normal_x))
    normal_category, normal_rel, _ = classify(normal_got, normal_oracle, LOG_RTOL)

    return [
        ControlResult(
            "positive: a `-inf` at Beta(200, 2).log_cdf(0.001) must read as a defect",
            "UNDERFLOW",
            saturated,
            f"oracle {mp.nstr(beta_oracle, 17)}; live library value {beta_live!r} reads `{live_category}`",
        ),
        ControlResult(
            "negative: Normal(0, 1).log_sf(40) was hardened with ln_erfc",
            "OK",
            normal_category,
            f"got {normal_got!r}, oracle {mp.nstr(normal_oracle, 17)}, rel {normal_rel:.3g}",
        ),
    ]


# Reporting.


def worst_relative(probes: Iterable[Probe]) -> str:
    """The worst finite relative error in a group, or `-` if the group has none."""
    finite = [p.rel_error for p in probes if math.isfinite(p.rel_error)]
    return f"{max(finite):.3g}" if finite else "-"


SUMMARY_HEADERS = ("Distribution", "Method", "Probes", "Worst rel. error", "Excused (worst)", *CATEGORIES)


def summary_rows(probes: Sequence[Probe]) -> list[tuple[str, ...]]:
    """One row per (distribution, method): probe count, worst relative error, excused count, category counts.

    The worst-error column counts only probes the *relative* check judged. A correctly-rounded
    subnormal keeps a huge relative number (a subnormal has one or two significant digits left), so
    letting it into this column reports `Exponential | log_cdf | 0.751` beside zero defect rows, and
    a reader scanning for trouble finds it in a method that is exact. Those probes get their own
    column instead, where the number means "excused, and here is how far off it looks".
    """
    rows: list[tuple[str, ...]] = []
    groups: dict[tuple[str, str], list[Probe]] = {}
    for probe in probes:
        groups.setdefault((probe.distribution, probe.method), []).append(probe)
    for (distribution, method), group in groups.items():
        excused = [p for p in group if p.excused]
        judged = worst_relative(p for p in group if not p.excused)
        absolved = f"{len(excused)} ({worst_relative(excused)})" if excused else "-"
        counts = tuple(str(sum(p.category == c for p in group)) for c in CATEGORIES)
        rows.append((distribution, method, str(len(group)), judged, absolved, *counts))
    return rows


def summary_markdown(probes: Sequence[Probe]) -> list[str]:
    """[`summary_rows`] as the report's markdown table."""
    lines = ["| " + " | ".join(SUMMARY_HEADERS), "| " + " | ".join("---" for _ in SUMMARY_HEADERS)]
    for distribution, method, *cells in summary_rows(probes):
        lines.append(f"| {distribution} | `{method}` | " + " | ".join(cells))
    return lines


_TERMINAL_HEADERS = (*SUMMARY_HEADERS[: SUMMARY_HEADERS.index("OK")], "Defects")


def print_summary(probes: Sequence[Probe]) -> None:
    """[`summary_rows`] on the terminal, defects in red. Nothing for an empty sweep.

    The seven per-category columns collapse into one here. Six of them read `0` on a clean sweep, and
    at twelve columns rich squeezes every cell to three characters on an 80-column terminal. The
    report on disk keeps the full matrix.
    """
    if not probes:
        return
    table = Table(title="Accuracy audit summary")
    table.add_column(_TERMINAL_HEADERS[0], style="magenta")
    table.add_column(_TERMINAL_HEADERS[1], style="bold cyan")
    for header in _TERMINAL_HEADERS[2:]:
        table.add_column(header, justify="right")
    first_count = SUMMARY_HEADERS.index("OK")
    for row in summary_rows(probes):
        defects = [
            f"{count} {name}"
            for name, count in zip(CATEGORIES, row[first_count:], strict=True)
            if name != "OK" and count != "0"
        ]
        table.add_row(*row[:first_count], f"[red]{', '.join(defects)}[/]" if defects else "-")
    Console().print(table)


def worst_per_category(probes: Sequence[Probe], limit: int) -> list[Probe]:
    """The `limit` worst defect rows per (distribution, method, category), so the report stays readable."""
    buckets: dict[tuple[str, str, str], list[Probe]] = {}
    for probe in probes:
        if probe.category != "OK":
            buckets.setdefault((probe.distribution, probe.method, probe.category), []).append(probe)
    selected: list[Probe] = []
    for group in buckets.values():
        group.sort(key=lambda p: (-p.rel_error if math.isfinite(p.rel_error) else -math.inf, str(p.x)))
        selected.extend(group[:limit])
    return selected


@dataclass(frozen=True)
class Findings:
    """One audit invocation: what it covered, and what it deliberately did not."""

    probes: list[Probe]
    controls: list[ControlResult]
    skipped: dict[str, str]
    seed: int
    samples: int


def write_report(path: Path, findings: Findings) -> int:
    """Write the findings report: the controls, what was skipped, the summary, then every defect row.

    Returns the non-`OK` count it recorded, which is also the caller's exit gate. Counted once so the
    number the report claims and the number the process exits on cannot drift apart.
    """
    probes = findings.probes
    defects = [p for p in probes if p.category != "OK"]
    lines = [
        "# Accuracy audit findings",
        "",
        f"Generated by `make audit` (`tools/accuracy/audit.py`), oracle `mpmath` at {DPS} digits, ",
        f"seed `{findings.seed}`, `{findings.samples}` random probes per (method, parameter set).",
        "",
        f"**{len(probes)} probes, {len(defects)} non-`OK`.**",
        "",
        "## Instrument controls",
        "",
        "| Control | Expected | Observed | Detail |",
        "| --- | --- | --- | --- |",
    ]
    lines.extend(f"| {c.name} | `{c.expected_category}` | `{c.observed}` | {c.detail} |" for c in findings.controls)
    if findings.skipped:
        lines.extend(["", "## Skipped, with reason", "", "| Method | Reason |", "| --- | --- |"])
        lines.extend(f"| `{name}` | {reason} |" for name, reason in sorted(findings.skipped.items()))
    lines.extend(["", "## Summary", "", *summary_markdown(probes), "", "## Defect rows", ""])
    if not defects:
        lines.append("None.")
    else:
        lines.extend(
            [
                "Worst 5 rows per (distribution, method, category).",
                "",
                "| Category | Distribution | Method | Point | Got | Oracle | Rel. error | Origin |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        lines.extend(p.row() for p in worst_per_category(defects, limit=5))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(defects)


def method_keys(registry: Sequence[DistributionSpec]) -> set[str]:
    """`<Distribution>.<method>` for every pair in `registry`, which is what `--skip` names."""
    return {f"{spec.name}.{method.name}" for spec in registry for method in spec.methods}


def audit_registry(
    registry: Sequence[DistributionSpec], skipped: Mapping[str, str], rng: random.Random, samples: int
) -> Iterator[Probe]:
    """Probe every method of every spec, announcing each one and its defect count as it finishes."""
    for spec in registry:
        for method in spec.methods:
            key = f"{spec.name}.{method.name}"
            if key in skipped:
                print(f"{spec.name:<12} {method.name:<9} SKIPPED: {skipped[key]}")
                continue
            found = audit_method(spec, method, rng, samples)
            defects = sum(p.category != "OK" for p in found)
            flag = f"  <-- {defects} defect rows" if defects else ""
            print(f"{spec.name:<12} {method.name:<9} {len(found):>5} probes{flag}")
            yield from found


_STATRS_435 = "statrs #435, inverse_cdf does not terminate in the deep tail"

# `beta.rs` still delegates to statrs' `ContinuousCDF::inverse_cdf`, which does not return for a
# deep-tail quantile at a large shape (`Beta(200, 2).ppf(1e-100)`, confirmed 2026-09-13 on `main`).
KNOWN_HANGS: dict[str, str] = {"Beta.ppf": _STATRS_435, "Beta.isf": _STATRS_435}
"""Probes the sweep cannot run because the *library* does not return, keyed `<Distribution>.<method>`.
Recorded in the report with their reason rather than dropped; `--skip` replaces them at the CLI."""


def unaudited_distributions(registry: tuple[DistributionSpec, ...]) -> list[str]:
    """Exported concrete distributions with no oracle in `registry`.

    The completeness guard for this tool's registry, and the reason it lives here rather than under
    `tests/`: the oracles need `mpmath`, which is in the `tools` dependency group and not `testing`,
    so a check from the test suite would degrade to a skip in CI and assert nothing. Here it fails
    `make audit`, which `docs/contributing.md` already requires for a new distribution.
    """
    audited = {spec.name for spec in registry}
    exported = {
        name
        for name in ps.__all__
        if isinstance(obj := getattr(ps, name), type)
        and issubclass(obj, (ContinuousDistribution, DiscreteDistribution))
        and not inspect.isabstract(obj)
    }
    return sorted(exported - audited)


app = App(name="audit", help="Tail-accuracy audit of the shipped distributions against an mpmath oracle.")

_MULTI_VALUE = Parameter(consume_multiple=True, negative_iterable="")
"""`--skip Beta.ppf Beta.isf`, not one flag per value, and no `--empty-skip` counterpart."""


@app.default
def main(
    distributions: list[str] | None = None,
    *,
    samples: int = DEFAULT_SAMPLES,
    seed: int = DEFAULT_SEED,
    output: Path = DEFAULT_OUTPUT,
    controls: bool = True,
    skip: Annotated[tuple[str, ...] | None, _MULTI_VALUE] = None,
) -> int:
    """Run the audit and write the report.

    Exits non-zero if a control misbehaved, if the sweep produced no probes at all, or if any probe
    came back non-`OK`. A gate that always exits `0` is not a gate: the README accuracy notes claim
    this sweep is clean, and that claim is only worth something if a defective run can fail a job.

    Arguments:
        distributions: Restrict the sweep to these distributions, case-insensitive. Defaults to all.
        samples: Random probes per (method, parameter set).
        seed: RNG seed, so a finding can be re-probed.
        output: Report path.
        controls: Run the two instrument self-tests first; `--no-controls` skips them.
        skip: `Dist.method` pairs to skip, replacing the `KNOWN_HANGS` defaults. A bare `--skip`
            replaces them with nothing, which runs the methods those defaults protect against.
    """
    control_results: list[ControlResult] = []
    if controls:
        control_results = run_controls()
        for control in control_results:
            status = "PASS" if control.passed else "FAIL"
            print(f"[{status}] control {control.name}: {control.observed} ({control.detail})")
        if not all(c.passed for c in control_results):
            print("\nThe instrument is not calibrated; every clean result below would be worthless.")
            return 1

    registry = build_registry()
    if unaudited := unaudited_distributions(registry):
        print(f"exported but absent from the audit registry: {', '.join(unaudited)}")
        return 1
    auditable = method_keys(registry)
    if distributions:
        wanted = {name.lower() for name in distributions}
        registry = tuple(spec for spec in registry if spec.name.lower() in wanted)
        if not registry:
            available = sorted({spec.name for spec in build_registry()})
            print(f"no distribution matched {sorted(wanted)}. Available: {', '.join(available)}")
            return 1

    skipped = KNOWN_HANGS if skip is None else dict.fromkeys(skip, "requested on the command line")
    # A typo here is silent otherwise: the key matches nothing, the method runs, and for the
    # `KNOWN_HANGS` pair that means the sweep never returns.
    if unknown := sorted(set(skipped) - auditable):
        print(f"--skip names no audited method: {', '.join(unknown)}. Expected `<Distribution>.<method>`.")
        return 1
    rng = random.Random(seed)
    # Against the *filtered* registry, so a narrowed run does not report a skip it never reached.
    covered = {key: reason for key, reason in skipped.items() if key in method_keys(registry)}
    probes: list[Probe] = []
    try:
        for probe in audit_registry(registry, skipped, rng, samples):
            probes.append(probe)  # noqa: PERF402 - an interrupt must leave the partial list intact
    finally:
        # `finally`, so an interrupt still reports the methods already probed. A full sweep runs for
        # minutes, and the benchmark harness makes the same guarantee.
        output.parent.mkdir(parents=True, exist_ok=True)
        total = write_report(output, Findings(probes, control_results, covered, seed, samples))
        print_summary(probes)
        note = f", {len(covered)} method(s) skipped" if covered else ""
        print(f"\n{len(probes)} probes, {total} non-OK{note}. Report written to {output}")
    if not probes:
        print("no probes ran, which is a broken sweep and not a clean one")
        return 1
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(app())
