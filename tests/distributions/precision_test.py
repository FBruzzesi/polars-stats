"""Numerical-regime facts that no shared contract and no scipy oracle reaches.

Each one is a single distribution in a single regime: a saturation zone where the linear form has
rounded away, an integer point past the `Float64` grid, or a corner where scipy is not a trustworthy
reference. They survive the per-distribution folders because they are genuinely per distribution, not
because a shared version has not been written yet.

Two neighbours: `tests/scipy_parity/<name>_test.py` owns the facts that *do* have a scipy oracle,
including its own "Regressions from `make audit`" sections, and
[`identities_test.py`](identities_test.py) owns the algebraic reductions between distributions.
"""

from __future__ import annotations

import math
import statistics
import subprocess
import sys
from fractions import Fraction
from typing import TYPE_CHECKING, Literal, NamedTuple, TypedDict, TypeVar

import numpy as np
import polars as pl
import pytest
from scipy.stats import binom as scipy_binom
from scipy.stats import cauchy as scipy_cauchy
from scipy.stats import laplace as scipy_laplace

from polars_stats import (
    Beta,
    Binomial,
    Cauchy,
    Chi,
    ChiSquared,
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
    Weibull,
)
from tests._polars_compat import available_dtypes
from tests._registry import DRIVER_REGIMES, MOMENTS, SPECS_BY_NAME

if TYPE_CHECKING:
    from pathlib import Path

    from polars_stats.distributions._base import _UnivariateDistribution
    from tests._registry import Fit, Method, Moment, Regime

DistT = TypeVar("DistT", bound="_UnivariateDistribution")


def _spelled(cls: type[DistT], regime: Regime, *params: float) -> DistT:
    """`cls` with every parameter spelled in `regime`, so a test runs both Rust drivers."""
    dist = SPECS_BY_NAME[cls._distribution_name].build(regime, params=params)
    assert isinstance(dist, cls)
    return dist


def _assert_answers(
    dist: _UnivariateDistribution, method: Method, point: float, expected: float, *, rel: float = 1e-12
) -> None:
    """`dist.<method>(point)` is `expected` to `rel`, on more than one row so column parameters reach the row driver."""
    got = pl.DataFrame({"x": [point] * 4}).select(r=getattr(dist, method)("x"))["r"].to_list()
    assert got == pytest.approx([expected] * 4, rel=rel, abs=0.0)


# --------------------------------------------------------------------------------------------------
# Beta: the corner where a shape below 1 makes the density diverge and the sf approach 1.
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("shapes", "x", "expected"),
    [
        ((0.05, 0.05), 1e-16, 0.920450956743064),
        ((0.05, 0.05), 1e-20, 0.9498079469106636),
        ((0.05, 0.95), 1e-20, 0.9004107264756439),
    ],
    ids=["a=b=0.05, x=1e-16", "a=b=0.05, x=1e-20", "a=0.05 b=0.95, x=1e-20"],
)
def test_beta_sf_keeps_the_lower_corner_for_shapes_below_one(
    shapes: tuple[float, float], x: float, expected: float
) -> None:
    """`sf` near `0` for a shape below `1`, where the parity grid stops at `0.01`."""
    a, b = shapes
    result = pl.DataFrame({"x": [x]}).select(r=Beta(a=a, b=b).sf(pl.col("x")))["r"].item()
    assert result == pytest.approx(expected, rel=1e-14, abs=0.0)


@pytest.mark.parametrize("opposite", [0.5, 2.0, 100.0])
def test_beta_density_diverges_at_the_boundary_of_a_shape_below_one(opposite: float) -> None:
    """`pdf(0)` is `+inf` for `a < 1`, and `log_pdf` reports the same `inf` rather than a finite log."""
    df = pl.DataFrame({"x": [0.0]})
    got = df.select(pdf=Beta(a=0.5, b=opposite).pdf(pl.col("x")), log_pdf=Beta(a=0.5, b=opposite).log_pdf(pl.col("x")))
    assert got["pdf"].item() == math.inf
    assert got["log_pdf"].item() == math.inf


def test_beta_log_pdf_is_finite_in_the_upper_1e9_band() -> None:
    """The log-density is finite right up to the endpoint, so no value below 1 may return `-inf`.

    The expectation is the closed form rather than a recorded number, so this stays a live check.
    """
    x = 1.0 - 1e-9
    df = pl.DataFrame({"x": [x]})
    for a, b in [(2.0, 3.0), (0.05, 0.05), (5.0, 1e-3)]:
        ln_beta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
        expected = (a - 1.0) * math.log(x) + (b - 1.0) * math.log(1.0 - x) - ln_beta
        result = df.select(r=Beta(a=a, b=b).log_pdf(pl.col("x")))["r"].item()
        assert result == pytest.approx(expected, rel=1e-13, abs=0.0)


@pytest.mark.parametrize("shape", [1e4, 1e6, 1e8], ids=lambda s: f"s={s:.0e}")
def test_beta_tails_are_one_half_at_the_centre_of_large_equal_shapes(shape: float) -> None:
    """`I_0.5(s, s) = 1/2` by symmetry, at shapes where a continued fraction needs hundreds of terms."""
    dist = Beta(a=shape, b=shape)
    got = pl.DataFrame({"x": [0.5]}).select(cdf=dist.cdf(pl.col("x")), sf=dist.sf(pl.col("x"))).row(0)
    assert got == pytest.approx((0.5, 0.5), rel=1e-12, abs=0.0)


def test_beta_cdf_at_large_unequal_shapes_matches_the_oracle() -> None:
    """The mean of `Beta(3e5, 9.7e6)`, against a 50-digit mpmath value."""
    got = pl.DataFrame({"x": [0.03]}).select(r=Beta(a=300_000.0, b=9_700_000.0).cdf(pl.col("x")))["r"].item()
    assert got == pytest.approx(0.50023172355574788, rel=1e-12, abs=0.0)


@pytest.mark.parametrize(
    ("shape", "expected"), [(1e4, 112.8365062444084), (1e6, 1128.3790260481255), (1e8, 11283.791656850386)]
)
def test_beta_density_keeps_its_digits_at_large_shapes(shape: float, expected: float) -> None:
    """The peak of `Beta(s, s)`, where `ln B(s, s)` as a difference of `ln_gamma` values cancels."""
    dist = Beta(a=shape, b=shape)
    got = pl.DataFrame({"x": [0.5]}).select(pdf=dist.pdf(pl.col("x")), log_pdf=dist.log_pdf(pl.col("x"))).row(0)
    assert got == pytest.approx((expected, math.log(expected)), rel=1e-12, abs=0.0)


@pytest.mark.parametrize(
    ("a", "b", "x", "pdf", "tail", "expected"),
    [
        (
            845314628.3085071,
            710562481.8864381,
            0.543254262036979,
            12.552837982783564734,
            "cdf",
            3.7878579295501810941e-5,
        ),
        (349694397.63226366, 928005280.0885836, 0.2736261967181508, 0.051804775051560514, "cdf", 1.2087437126362346e-7),
        (269666009.01005614, 438602697.7996283, 0.3806459806100604, 0.040836932734108588, "cdf", 1.4008477962557401e-7),
        (996761409.1740303, 160154022.8510352, 0.8616261375245481, 0.0031140346305939624, "sf", 5.3722556539132084e-9),
    ],
)
def test_beta_keeps_the_rounding_of_its_shape_sum(
    a: float, b: float, x: float, pdf: float, tail: Literal["cdf", "sf"], expected: float
) -> None:
    """`a + b` is not a float here, and its rounding alone moves these by `1e-11`. Values are 60-digit mpmath."""
    dist = Beta(a=a, b=b)
    got = pl.DataFrame({"x": [x]}).select(
        pdf=dist.pdf(pl.col("x")),
        tail=getattr(dist, tail)(pl.col("x")),
        log_tail=getattr(dist, f"log_{tail}")(pl.col("x")),
    )
    assert got["pdf"].item() == pytest.approx(pdf, rel=1e-12, abs=0.0)
    assert got["tail"].item() == pytest.approx(expected, rel=1e-12, abs=0.0)
    assert got["log_tail"].item() == pytest.approx(math.log(expected), rel=1e-13, abs=0.0)


_BETA_FAR_SHAPES = [(200.0, 2.0), (50.0, 1.0), (20.0, 5.0), (5.0, 5.0), (0.5, 200.0), (0.05, 0.05), (0.001, 1.0)]
_BETA_FAR_QS = [1e-300, 1e-200, 1e-165, 1e-100, 1e-80, 1e-60, 0.01, 0.475]
_BETA_FAR_PROBE = f"""
import polars as pl
import polars_stats as ps
frame = pl.DataFrame({{"q": {_BETA_FAR_QS!r}}})
for a, b in {_BETA_FAR_SHAPES!r}:
    dist = ps.Beta(a=a, b=b)
    got = frame.select(ppf=dist.ppf(pl.col("q")), isf=dist.isf(pl.col("q")))
    print(*map(repr, got["ppf"]), *map(repr, got["isf"]), flush=True)
"""
# 60-digit mpmath roots of `I_x(200, 2) = q`.
_BETA_FAR_ORACLE = {1e-60: 0.48970503636005449, 1e-100: 0.30851785276305558, 1e-200: 0.097432861208931752}
_BETA_INVERTED_TAIL: dict[Method, Literal["cdf", "sf"]] = {"ppf": "cdf", "isf": "sf"}


def test_beta_inverses_answer_in_the_far_tails(tmp_path: Path) -> None:
    """`ppf` and `isf` return a value in `[0, 1]` at every level, invert their tail wherever that value is a normal
    float, and `Beta(200, 2).ppf` matches the oracle.

    In a subprocess with a timeout, so a solver that never returns fails the test instead of hanging the suite; run
    outside the checkout so it imports the installed build. The round trip allows `1e-10 q` plus what four ulps of `x`
    move the tail, which next to `1` is far more than `q` itself.
    """
    proc = subprocess.run(  # noqa: S603
        [sys.executable, "-c", _BETA_FAR_PROBE], cwd=tmp_path, capture_output=True, text=True, timeout=60, check=False
    )
    assert proc.returncode == 0, proc.stderr[-400:]
    rows = [list(map(float, line.split())) for line in proc.stdout.splitlines()]
    for shapes, row in zip(_BETA_FAR_SHAPES, rows, strict=True):
        assert all(0.0 <= value <= 1.0 for value in row), f"{shapes}: {row}"
        dist = Beta(*shapes)
        halves = (row[: len(_BETA_FAR_QS)], row[len(_BETA_FAR_QS) :])
        for (method, tail), values in zip(_BETA_INVERTED_TAIL.items(), halves, strict=True):
            for q, x in zip(_BETA_FAR_QS, values, strict=True):
                if not sys.float_info.min <= x < 1.0:
                    continue
                mass, density = pl.select(t=getattr(dist, tail)(x), d=dist.pdf(x)).row(0)
                assert abs(mass - q) <= 1e-10 * q + 4 * math.ulp(x) * density, f"{shapes}.{method}({q}) = {x}"
    by_shape = dict(zip(_BETA_FAR_SHAPES, rows, strict=True))
    ppf = dict(zip(_BETA_FAR_QS, by_shape[200.0, 2.0][: len(_BETA_FAR_QS)], strict=True))
    for q, expected in _BETA_FAR_ORACLE.items():
        assert ppf[q] == pytest.approx(expected, rel=1e-12, abs=0.0), f"q={q}"


_BETA_POWER_SHAPES = [0.001, 0.1, 1.0, 30.0, 1e6]
_BETA_POWER_QS = [1e-300, 1e-20, 0.01, 0.3, 0.7, 0.999]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize("shape", _BETA_POWER_SHAPES, ids=lambda s: f"s={s:g}")
def test_beta_inverses_match_the_power_law_closed_forms(regime: Regime, shape: float) -> None:
    """`Beta(s, 1)` has `cdf = x^s` and `Beta(1, s)` has `sf = (1 - x)^s`, so each inverse has a closed form.

    `Beta(0.001, 1).ppf(0.7)` is `0.7^1000 ~ 1e-155`, against a lower end no variable built on `ln(1 - x)` reaches.
    `1 - q^(1 / s)` cancels at a large `s`; `-expm1(ln q / s)` does not. Where the closed form underflows, the
    inverse answers below the smallest normal float.
    """
    frame = pl.DataFrame({"q": _BETA_POWER_QS})
    left, right = _spelled(Beta, regime, shape, 1.0), _spelled(Beta, regime, 1.0, shape)
    got = frame.select(
        left_ppf=left.ppf(pl.col("q")),
        left_isf=left.isf(pl.col("q")),
        right_ppf=right.ppf(pl.col("q")),
        right_isf=right.isf(pl.col("q")),
    )
    expected = {
        "left_ppf": [math.exp(math.log(q) / shape) for q in _BETA_POWER_QS],
        "left_isf": [math.exp(math.log1p(-q) / shape) for q in _BETA_POWER_QS],
        "right_ppf": [-math.expm1(math.log1p(-q) / shape) for q in _BETA_POWER_QS],
        "right_isf": [-math.expm1(math.log(q) / shape) for q in _BETA_POWER_QS],
    }
    for name, values in expected.items():
        for q, value, closed_form in zip(_BETA_POWER_QS, got[name], values, strict=True):
            if closed_form < sys.float_info.min:
                assert 0.0 <= value < sys.float_info.min, f"{name} at q={q}: {value}"
            else:
                assert value == pytest.approx(closed_form, rel=1e-10, abs=0.0), f"{name} at q={q}"


@pytest.mark.parametrize(
    ("shapes", "method", "q"), [((0.1, 10.0), "ppf", 0.005), ((0.05, 5.0), "isf", 0.4995)], ids=["ppf", "isf"]
)
def test_beta_inverses_at_small_shapes_invert_their_tail(shapes: tuple[float, float], method: Method, q: float) -> None:
    """At a shape below `1` the quantile sits many decades below the mode: `Beta(0.1, 10).ppf(0.005)` is `6.2e-25`."""
    dist = Beta(*shapes)
    x = pl.select(getattr(dist, method)(q)).item()
    assert pl.select(getattr(dist, _BETA_INVERTED_TAIL[method])(x)).item() == pytest.approx(q, rel=1e-10, abs=0.0)


def test_beta_interval_holds_its_confidence_at_a_small_shape() -> None:
    """Both ends of `Beta(0.1, 10).interval(0.99)` leave `0.005` outside, so the interval holds `0.99` of the mass."""
    dist = Beta(a=0.1, b=10.0)
    lower, upper = pl.select(*dist.interval(0.99)).row(0)
    mass = pl.select(dist.cdf(upper) - dist.cdf(lower)).item()
    assert mass == pytest.approx(0.99, rel=1e-10, abs=0.0)


@pytest.mark.parametrize(("q", "rel"), [(1e-17, 1e-9), (1e-12, 1e-11)], ids=["q=1e-17", "q=1e-12"])
def test_beta_isf_solves_on_its_level_rather_than_one_minus_it(q: float, rel: float) -> None:
    """`isf(1e-17)` is below `1`, where `ppf(1 - q)` reads `ppf(1) = 1`. The rounding of `x` next to `1` sets `rel`."""
    dist = Beta(a=2.0, b=3.0)
    x = pl.select(dist.isf(q)).item()
    assert x < 1.0
    assert pl.select(dist.sf(x)).item() == pytest.approx(q, rel=rel, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_beta_tails_answer_at_a_shape_near_the_float_ceiling(regime: Regime) -> None:
    """`Beta(1e10, 9.1e307)` has its mean at `1.1e-298`; `Beta(2, b)` there is `Gamma(2)` in `b x`, bulk included."""
    dist = _spelled(Beta, regime, 1e10, 9.1e307)
    _assert_answers(dist, "cdf", 1e-300, 0.0)
    _assert_answers(dist, "sf", 1e-300, 1.0)
    _assert_answers(_spelled(Beta, regime, 2.0, 1.7e308), "cdf", 1e-308, 0.5067544850576163)


_BETA_ENTROPY = [
    (1e6, 1e6, -6.528537766617507),
    (3e5, 9.7e6, -8.408618906819797),
    (1e12, 1e12, -13.436292795599769),
    (1e15, 1e15, -16.89017043509059),
    (2.0, 1e10, -21.448635265288925),
    (1e-20, 1e160, -1e20),
    (1e300, 1e300, -345.0085461867421),
    (9.8235, 9.7104, -0.7872310257650804),
    (9.99, 9.99, -0.7978713044343914),
    (9.99, 10.01, -0.7983445416612716),
    (10.01, 10.01, -0.7988161930394369),
    (0.5, 10.01, -2.2394238782064524),
    (1e-300, 1e-300, -1e300),
    (1e-308, 1e-308, -1e308),
    (6e-309, 1.2e-308, -1.3888888888888887e308),
    (5e-309, 1.2e-308, -1.6568627450980394e308),
    (9.99e-21, 3.0, -1.001001001001001e20),
    (1.01e-20, 3.0, -9.900990099009901e19),
    (1e-309, 1e-309, -math.inf),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("a", "b", "entropy"), _BETA_ENTROPY, ids=lambda v: f"{v:g}")
def test_beta_entropy_keeps_its_digits_at_every_shape(regime: Regime, a: float, b: float, entropy: float) -> None:
    """Rows sit either side of each switch of form and at the ends of `f64`; values are 900-digit mpmath."""
    got = pl.DataFrame({"_": range(4)}).select(
        entropy=_spelled(Beta, regime, a, b).entropy(), swapped=_spelled(Beta, regime, b, a).entropy()
    )
    assert got["entropy"][0] == pytest.approx(entropy, rel=1e-12, abs=0.0)
    assert got["swapped"][0] == got["entropy"][0]


# --------------------------------------------------------------------------------------------------
# Binomial: trial counts past the parity grid, the far upper tail, and the point-mass parameters.
# --------------------------------------------------------------------------------------------------


def test_binomial_pmf_does_not_round_a_near_one_p_to_the_degenerate_case() -> None:
    """`p = 1 - 1e-10` at `n = 10**6`: `pmf(n)` is below `1`, not the `p == 1` point mass."""
    n, p = 10**6, 1 - 1e-10
    result = pl.DataFrame({"_": [0]}).select(v=Binomial(n, p).pmf(float(n))).item(0, "v")
    assert result < 1.0
    assert result == pytest.approx((1 - 1e-10) ** n, rel=1e-14)


@pytest.mark.parametrize("n", [10**6, 10**7, 10**8, 10**9])
def test_binomial_median_is_the_centre_at_large_even_counts(n: int) -> None:
    """`Binomial(n, 1/2)` is symmetric about `n / 2`, a support point at an even `n`."""
    got = pl.DataFrame({"_": [0]}).select(v=Binomial(n, 0.5).median()).item(0, "v")
    assert got == n / 2


@pytest.mark.parametrize(
    ("n", "p", "k", "expected"),
    [
        (10**5, 0.3, 30_000, 0.50156000591726729),
        (10**7, 0.3, 2_998_000, 0.08381985294099624),
        (10**7, 0.5, 5 * 10**6, 0.50012615662294709),
        (10**7, 1e-4, 1000, 0.50840936717901861),
        (10**9, 0.3, 299_980_000, 0.083777808973122564),
        (10**9, 0.5, 5 * 10**8, 0.50001261566260695),
    ],
)
def test_binomial_tails_match_the_oracle_at_large_counts(n: int, p: float, k: int, expected: float) -> None:
    """Against 40-digit mpmath values, not scipy, whose own `cdf` is `9.2e-9` off at `(10**9, 0.3)`."""
    dist = Binomial(n, p)
    got = pl.DataFrame({"k": [k]}).select(cdf=dist.cdf(pl.col("k")), sf=dist.sf(pl.col("k"))).row(0)
    assert got == pytest.approx((expected, 1.0 - expected), rel=1e-12, abs=0.0)


@pytest.mark.parametrize(
    ("n", "p", "k", "expected"),
    [
        (10**4, 0.5, 5000, 0.0079786461393821538),
        (10**6, 0.5, 500_000, 0.00079788436133175009),
        (10**8, 0.5, 5 * 10**7, 7.9788455880815396e-5),
        (10**9, 0.5, 5 * 10**8, 2.5231325213893769e-5),
        (14, 0.3, 6, 0.12620227406786998799),
        (1000, 0.3, 300, 0.027521003821268385527),
        (1000, 0.3, 450, 5.8531363237781291181e-24),
        (20_000, 0.001, 25, 0.044587636084938079809),
        (10**6, 0.9997, 999_710, 0.019789152226049959323),
        (145_373_342, 6.745992701991171e-06, 2150, 6.4089963751856565771e-228),
    ],
)
def test_binomial_mass_matches_the_oracle(n: int, p: float, k: int, expected: float) -> None:
    """Against 60-digit mpmath values: the peak, both tails, and a small `p`, where `ln n!`-sized terms would cancel."""
    dist = Binomial(n, p)
    got = pl.DataFrame({"k": [k]}).select(pmf=dist.pmf(pl.col("k")), log_pmf=dist.log_pmf(pl.col("k"))).row(0)
    assert got[0] == pytest.approx(expected, rel=1e-12, abs=0.0)
    assert got[1] == pytest.approx(math.log(expected), rel=1e-14, abs=0.0)


@pytest.mark.parametrize(
    ("n", "p", "k", "expected"),
    [
        (2**53 + 1, 0.3, 2702159656422297, -22.313493955746049075),
        (2**56 + 7, 0.7, 50440316226549552, -24.833511906310187294),
        (2**60 + 127, 0.5, 576460750303423488, -27.959101113970084284),
    ],
)
def test_binomial_mass_keeps_counts_past_the_float_mantissa(n: int, p: float, k: int, expected: float) -> None:
    """A few standard deviations off the mean, where `n` rounded to a float would move the log by `4e-7`. 60-digit
    mpmath values."""
    got = pl.DataFrame({"k": [float(k)]}).select(r=Binomial(n, p).log_pmf(pl.col("k")))["r"].item()
    assert got == pytest.approx(expected, rel=1e-14, abs=0.0)


def test_binomial_log_mass_at_a_subnormal_probability() -> None:
    """`n p / k` is subnormal there and has lost digits; the value is mpmath's."""
    got = pl.DataFrame({"k": [2]}).select(r=Binomial(3, 5e-324).log_pmf(pl.col("k")))["r"].item()
    assert got == pytest.approx(-1487.7815315540944, rel=1e-14, abs=0.0)


def test_binomial_isf_resolves_a_level_below_the_float_spacing_at_one() -> None:
    """`sf(89)` is `1.53e-17` and `sf(90)` is `1.66e-18`. scipy answers `n` here: `1 - 1e-17` is `1`."""
    got = pl.DataFrame({"q": [1e-17]}).select(r=Binomial(100, 0.5).isf(pl.col("q")))["r"]
    assert got.to_list() == [90.0]


def test_binomial_median_is_nan_not_n_where_the_tails_are_unresolved() -> None:
    """At `n = 10**17` the tail at the mean is `NaN`, and so is the median, not the support bound `n`."""
    n = 10**17
    frame = pl.DataFrame({"n": [n]}, schema={"n": pl.UInt64})
    got = frame.select(median=Binomial(pl.col("n"), 0.5).median(), log_cdf=Binomial(pl.col("n"), 0.5).log_cdf(n / 2))
    assert math.isnan(got["log_cdf"].item())
    assert math.isnan(got["median"].item())


@pytest.mark.parametrize(
    ("n", "p", "mass_at"),
    [(0, 0.0, 0), (0, 0.3, 0), (0, 1.0, 0), (7, 0.0, 0), (7, 1.0, 7), (100, 0.0, 0), (100, 1.0, 100)],
)
def test_binomial_point_masses_answer_exactly(n: int, p: float, mass_at: int) -> None:
    """`n = 0`, `p = 0` and `p = 1` leave one support point. The outermost quantiles stay the support bounds."""
    points = [-1.0, 0.0, 0.5, float(n // 2), float(n), n + 1.0]
    dist = Binomial(n, p)
    values = pl.DataFrame({"k": points}).select(
        **{name: getattr(dist, name)(pl.col("k")) for name in ("pmf", "cdf", "sf", "log_pmf", "log_cdf", "log_sf")}
    )
    expected = {
        "pmf": [float(k == mass_at) for k in points],
        "cdf": [float(k >= mass_at) for k in points],
        "sf": [float(k < mass_at) for k in points],
    }
    for name, linear in expected.items():
        assert values[name].to_list() == linear
        assert values[f"log_{name}"].to_list() == [0.0 if v == 1.0 else -math.inf for v in linear]

    quantiles = pl.DataFrame({"q": [0.0, 0.3, 1.0]}).select(ppf=dist.ppf(pl.col("q")), isf=dist.isf(pl.col("q")))
    assert quantiles["ppf"].to_list() == [0.0, mass_at, n]
    assert quantiles["isf"].to_list() == [n, mass_at, 0.0]


def test_binomial_quantile_never_passes_a_count_that_rounds_down() -> None:
    """`2**60 + 1` is `2**60` as a float, and no float lies between it and the next one up, which is past `n`."""
    n = 2**60 + 1
    got = pl.DataFrame({"q": [0.3, 1.0]}).select(ppf=Binomial(n, 1.0).ppf(pl.col("q")))["ppf"]
    assert got.to_list() == [2.0**60, 2.0**60]


# --------------------------------------------------------------------------------------------------
# Exponential and Geometric: log-scale saturation, where the linear form has already rounded to 1.
# --------------------------------------------------------------------------------------------------


def test_exponential_log_cdf_stable_in_deep_right_tail() -> None:
    """At `rate * x = 40`, `1 - exp(-rate * x)` rounds to exactly `1.0` and a naive `log(cdf)` is `0.0`.

    The `log1p(-sf)` form keeps the true value `log(1 - exp(-40)) ~= -exp(-40)`.
    """
    result = pl.DataFrame({"x": [40.0]}).select(r=Exponential(rate=1.0).log_cdf(pl.col("x")))["r"].item()
    assert result < 0.0
    assert result == pytest.approx(-math.exp(-40.0), rel=1e-6)


def test_geometric_log_cdf_tiny_p_keeps_full_precision() -> None:
    """The cdf sits a hair below 1 for a tiny `p`, so its linear log collapses to `0.0`.

    Entering through `log1p(-p)` keeps the whole regime: here `log_cdf` reads `log(k * p)`.
    """
    result = pl.DataFrame({"_": [0]}).select(v=Geometric(p=1e-17).log_cdf(1000)).item(0, "v")
    assert result == pytest.approx(math.log(1000 * 1e-17), rel=1e-12)


def test_geometric_log_pmf_tiny_p_keeps_full_precision() -> None:
    """`log(1 - p)` collapses to `0.0` for a tiny `p`; `log1p(-p)` keeps the whole small-`p` regime."""
    result = pl.DataFrame({"_": [0]}).select(v=Geometric(p=1e-17).log_pmf(1000)).item(0, "v")
    assert result == pytest.approx(math.log(1e-17))


@pytest.mark.parametrize("value", [100, 10_000, 1_000_000])
def test_geometric_log_cdf_deep_tail_does_not_underflow(value: int) -> None:
    """`cdf = 1 - (1-p)**k` rounds to exactly `1.0` long before here, so a naive log would answer `0`."""
    p = 0.001
    result = pl.DataFrame({"_": [0]}).select(v=Geometric(p=p).log_cdf(value)).item(0, "v")
    assert result == pytest.approx(math.log1p(-math.exp(value * math.log1p(-p))))


# --------------------------------------------------------------------------------------------------
# DiscreteUniform: an integer support past the `Float64` grid, and the `N * (1 / N) != 1` counts.
#
# `N = 49, 98, 103, 107` are the first four support counts where `N * (1 / N) != 1.0`, so the curated
# pairs below fail if `cdf(max)` is a clamped product rather than an explicit `1.0` branch.
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("lo", "hi"), [(1, 6), (-5, 9), (0, 100), (3, 3), (0, 48), (0, 97), (0, 102), (0, 106)])
def test_discreteuniform_cdf_max_is_exactly_one(lo: int, hi: int) -> None:
    """`cdf(max)` is exactly 1, the visible difference from scipy's exclusive upper bound."""
    got = pl.DataFrame({"x": [float(hi)]}).select(r=DiscreteUniform(min=lo, max=hi).cdf("x"))["r"][0]
    assert got == 1.0


def test_discreteuniform_cdf_max_is_exactly_one_for_every_support_count_up_to_4000() -> None:
    """The column-routed sweep behind the curated pairs, covering all 483 counts that lose the product."""
    counts = range(1, 4001)
    df = pl.DataFrame(
        {"lo": [0] * len(counts), "hi": [c - 1 for c in counts], "x": [float(c - 1) for c in counts]},
        schema_overrides={"lo": pl.Int64, "hi": pl.Int64},
    )
    result = df.select(r=DiscreteUniform(min=pl.col("lo"), max=pl.col("hi")).cdf("x"))["r"]
    assert result.to_list() == [1.0] * len(counts)


def test_discreteuniform_sf_below_min_is_exactly_one_for_every_support_count_up_to_4000() -> None:
    """The `cdf(max) == 1` mirror: below the support the survival mass is exactly 1, not `N * (1/N)`."""
    counts = range(1, 4001)
    df = pl.DataFrame(
        {"lo": [0] * len(counts), "hi": [c - 1 for c in counts], "x": [-1.0] * len(counts)},
        schema_overrides={"lo": pl.Int64, "hi": pl.Int64},
    )
    result = df.select(r=DiscreteUniform(min=pl.col("lo"), max=pl.col("hi")).sf("x"))["r"]
    assert result.to_list() == [1.0] * len(counts)


@pytest.mark.parametrize("method", ["cdf", "log_cdf"])
def test_discreteuniform_saturates_for_an_int_value_past_int64_half(method: Method) -> None:
    """The `value >= max` branch discards a wrapped count, so the `int` and `float` spellings agree."""
    dist = DiscreteUniform(min=0, max=10)
    point = 2**63 - 1
    unit = pl.DataFrame({"_": [0]})
    from_int = unit.select(v=getattr(dist, method)(point)).item(0, "v")
    from_float = unit.select(v=getattr(dist, method)(float(point))).item(0, "v")
    assert from_int == (1.0 if method == "cdf" else 0.0)
    assert from_int == from_float


@pytest.mark.parametrize("offset", [0, 1, 5, 9, 10])
def test_discreteuniform_is_exact_for_an_int_value_in_a_narrow_support_past_the_float_grid(offset: int) -> None:
    """An `int` evaluation point resolves every support point where a `Float64` one cannot.

    `cdf` accumulates `floor(value) - min + 1` and `sf` subtracts `max - floor(value)`, both in
    `Int64`, so both stay exact where the point itself is not representable as a distinct `Float64`.
    """
    lo = 2**62
    hi = lo + 10
    n = hi - lo + 1
    dist = DiscreteUniform(min=lo, max=hi)
    unit = pl.DataFrame({"_": [0]})

    assert unit.select(v=dist.cdf(lo + offset)).item(0, "v") == pytest.approx(float(Fraction(offset + 1, n)), rel=1e-15)
    assert unit.select(v=dist.sf(lo + offset)).item(0, "v") == pytest.approx(
        float(Fraction(hi - lo - offset, n)), rel=1e-15
    )


@pytest.mark.parametrize("n", [10_001, 10**5, 10**7, 10**9])
@pytest.mark.parametrize("method", ["log_cdf", "log_sf"])
def test_discreteuniform_log_saturation_zone_reads_the_tail(method: Method, n: int) -> None:
    """One step inside each end, the log reads `log1p(-1/N)` rather than the log of a ratio rounded to 1."""
    lo, hi = 0, n - 1
    point = float(hi - 1) if method == "log_cdf" else float(lo)
    got = pl.DataFrame({"x": [point]}).select(r=getattr(DiscreteUniform(min=lo, max=hi), method)("x"))["r"][0]
    assert got == pytest.approx(math.log1p(-1.0 / n), rel=1e-15)


def _discreteuniform_oracle(method: Method, lo: int, hi: int, point: int) -> float:
    """`method` at `point` from Python integers, so no point is ever narrowed."""
    n = hi - lo + 1
    cdf = Fraction(min(max(point - lo + 1, 0), n), n)
    probabilities = {"pmf": Fraction(int(lo <= point <= hi), n), "cdf": cdf, "sf": 1 - cdf}
    probability = probabilities[method.removeprefix("log_")]
    if not method.startswith("log_"):
        return float(probability)
    return math.log(probability) if probability else -math.inf


_POINTS_128_BIT: dict[str, list[tuple[int, int, list[int | None]]]] = {
    "Int128": [
        (1, 6, [-(2**70), 0, 1, 6, 7, 2**63 - 1, 2**70, None]),
        (2**63 - 3, 2**63 - 1, [2**63 - 1, 2**63]),
        (-5, 6, [-(2**127), 2**127 - 1]),
        (-(2**63), -(2**63) + 2, [-(2**127), -(2**63) - 1, -(2**63)]),
    ],
    "UInt128": [
        (1, 6, [0, 1, 6, 2**70, 2**128 - 1, None]),
        (-5, 6, [0, 2**128 - 1]),
    ],
}


@pytest.mark.parametrize("method", ["pmf", "log_pmf", "cdf", "log_cdf", "sf", "log_sf"])
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("dtype", "lo", "hi", "points"),
    [
        pytest.param(dtype, lo, hi, points, id=f"{dtype}-[{lo}, {hi}]")
        for dtype_name, cases in _POINTS_128_BIT.items()
        for dtype in available_dtypes(dtype_name)
        for lo, hi, points in cases
    ],
)
def test_discreteuniform_answers_every_128_bit_point(
    dtype: pl.DataType, lo: int, hi: int, points: list[int | None], regime: Regime, method: Method
) -> None:
    """A 128-bit point beyond `Int64` answers exactly; only a missing point gives `null`."""
    dist = _spelled(DiscreteUniform, regime, lo, hi)
    got = pl.DataFrame({"x": pl.Series(points, dtype=dtype)}).select(r=getattr(dist, method)("x"))["r"].to_list()
    assert [v is None for v in got] == [p is None for p in points]
    expected = [_discreteuniform_oracle(method, lo, hi, p) for p in points if p is not None]
    assert [v for v in got if v is not None] == pytest.approx(expected, rel=1e-15, abs=0.0)


# --------------------------------------------------------------------------------------------------
# The discrete inverses at a step boundary, where the tie-break is the platform's `exp` and `log1p`
# rather than the rule. Pinned rather than fixed; see docs/explanation/accuracy.md,
# "Discrete `ppf` / `isf` at a step boundary".
# --------------------------------------------------------------------------------------------------


def _smallest_geometric_point(p: float, quantile: float) -> int:
    """Smallest `k >= 1` with `cdf(k) >= quantile`, evaluated without rounding.

    `1 - (1 - p)**k >= q` over `Fraction`s, so this is the definition itself rather than a second
    floating-point implementation of it to compare against.
    """
    failure, target = 1 - Fraction(p), Fraction(quantile)
    k, tail = 1, failure
    while 1 - tail < target:
        k += 1
        tail *= failure
    return k


def test_geometric_ppf_matches_the_closed_form_for_a_small_p() -> None:
    """An interior quantile where a naive `log(1 - q) / log(1 - p)` loses digits on both sides."""
    p, q = 1e-13, 1e-11
    expected = math.ceil(math.log1p(-q) / math.log1p(-p))
    got = pl.DataFrame({"_": [0]}).select(v=Geometric(p=p).ppf(q)).item(0, "v")
    assert got == expected


@pytest.mark.parametrize(("p", "step"), [(0.1, 10), (0.3, 4), (0.5, 20), (0.05, 13)])
@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_geometric_ppf_at_an_exact_step_boundary_can_miss_by_one(p: float, step: int, offset: int) -> None:
    """On a step the answer is the definition's support point or a neighbour, and no further.

    The tie-break compares `k * log1p(-p)` against `log1p(-q)` rather than re-deriving `cdf(k)`.
    That is deliberate (1997 boundary probes: 357 disagreements with exact arithmetic against 490 for
    the alternative), and the price is that `ppf` and `cdf` are not exact mutual inverses on a step:
    the two roundings decide the last bit there. Which side they fall on is the platform's `exp` and
    `log1p`, not the rule, so only the bound is portable and only the bound is pinned. At `p = 0.1`
    one ulp above `cdf(10)`, Apple's libm answers `10` and glibc `11`, because their `exp` puts
    `cdf(10)` itself an ulp apart.
    """
    unit = pl.DataFrame({"_": [0]})
    cdf_at_step = unit.select(v=Geometric(p=p).cdf(float(step))).item(0, "v")
    quantile = cdf_at_step if offset == 0 else math.nextafter(cdf_at_step, float(offset > 0))

    got = unit.select(v=Geometric(p=p).ppf(quantile)).item(0, "v")
    assert abs(got - _smallest_geometric_point(p, quantile)) <= 1


@pytest.mark.parametrize(("p", "step"), [(0.1, 10), (0.3, 4), (0.5, 20), (0.05, 13)])
def test_geometric_ppf_at_a_step_boundary_agrees_across_routings(p: float, step: int) -> None:
    """A column `p` takes the same tie-break as a Python-float `p`, on a frame longer than one row.

    A one-row frame is the one length at which a Polars expression on a literal `p` folds like a
    column one, so a scalar-only probe cannot see the two routings drift apart at a step.
    """
    unit = pl.DataFrame({"_": [0]})
    cdf_at_step = unit.select(v=Geometric(p=p).cdf(float(step))).item(0, "v")
    quantiles = [math.nextafter(cdf_at_step, 0.0), cdf_at_step, math.nextafter(cdf_at_step, 1.0)]
    frame = pl.DataFrame({"q": quantiles, "p": [p] * len(quantiles)})

    got = frame.select(scalar=Geometric(p=p).ppf(pl.col("q")), column=Geometric(p=pl.col("p")).ppf(pl.col("q")))
    assert got["scalar"].to_list() == got["column"].to_list()
    for quantile, k in zip(quantiles, got["scalar"].to_list(), strict=True):
        assert abs(k - _smallest_geometric_point(p, quantile)) <= 1


def test_geometric_isf_deep_tail_keeps_full_precision() -> None:
    """`ppf(1 - q)` would quantise the tail mass to the spacing of `1.0` before the inverse runs."""
    p, q = 0.5, 1e-300
    expected = math.ceil(math.log(q) / math.log1p(-p))
    got = pl.DataFrame({"_": [0]}).select(v=Geometric(p=p).isf(q)).item(0, "v")
    assert got == expected


def test_geometric_isf_inverts_sf() -> None:
    """`sf(isf(q)) <= q < sf(isf(q) - 1)`, the definition, at quantiles the parity grid never reaches."""
    unit = pl.DataFrame({"_": [0]})
    for p, q in [(0.1, 1e-4), (0.3, 1e-8), (0.7, 0.9)]:
        k = unit.select(v=Geometric(p=p).isf(q)).item(0, "v")
        assert unit.select(v=Geometric(p=p).sf(k)).item(0, "v") <= q
        assert unit.select(v=Geometric(p=p).sf(k - 1)).item(0, "v") > q


def test_geometric_isf_overshoots_by_one_at_an_exact_step_boundary() -> None:
    """At `q = sf(1)` the answer is `2`, where `sf(1) <= q` already makes `1` the definition's answer.

    The direction is pinnable here, unlike on the `ppf` twin. `sf(1)` sits so close to `1` that the
    `log` back out of it is quantised to the spacing of `1.0`, which is `1e-8` *relative* at this
    `p`: the ratio misses the integer by `5e-9` rather than by a last bit, so every libm agrees on
    which side it falls. One ulp above the boundary the answer is `1` as expected, so the miss is
    one-sided in `q`, not a shifted support. The column routing takes the same tie-break.
    """
    p, support_floor, next_point = 1e-8, 1.0, 2.0
    unit = pl.DataFrame({"_": [0]})
    sf_at_floor = unit.select(v=Geometric(p=p).sf(support_floor)).item(0, "v")
    quantiles = [sf_at_floor, math.nextafter(sf_at_floor, 0.0), math.nextafter(sf_at_floor, 1.0)]
    want = [next_point, next_point, support_floor]

    frame = pl.DataFrame({"q": quantiles, "p": [p] * len(quantiles)})
    got = frame.select(scalar=Geometric(p=p).isf(pl.col("q")), column=Geometric(p=pl.col("p")).isf(pl.col("q")))
    assert got["scalar"].to_list() == want
    assert got["column"].to_list() == want


# The grid below displaces every step edge by half an ulp, where the rational answer is unambiguous
# and a bare `floor` of the rounded product loses a support point. The exactly representable edges are
# excluded deliberately: there `q` is the nearest float to `k / N` rather than `k / N` itself, so the
# rational contract and inverting this library's own `sf` disagree.
@pytest.mark.parametrize(("lo", "hi"), [(1, 6), (0, 7), (-5, 9), (0, 100), (0, 999)])
def test_discreteuniform_isf_matches_the_exact_closed_form_off_the_representable_edges(lo: int, hi: int) -> None:
    """Exact agreement with rational `max - floor(q * N)` on both sides of every step."""
    n = hi - lo + 1
    edges = [k / n for k in range(1, n)]
    quantiles = sorted({e - 2**-53 for e in edges} | {e + 2**-53 for e in edges})
    got = pl.DataFrame({"q": quantiles}).select(r=DiscreteUniform(min=lo, max=hi).isf("q"))["r"]
    expected = [float(min(max(hi - math.floor(Fraction(q) * n), lo), hi)) for q in quantiles]
    assert got.to_list() == expected


@pytest.mark.parametrize(("lo", "hi"), [(1, 6), (0, 7), (-5, 9), (0, 100), (-20, -10), (3, 3), (0, 999)])
def test_discreteuniform_isf_round_trips_every_support_point_to_within_one_step(lo: int, hi: int) -> None:
    """`isf(sf(x))` is `x` or the point above it, where `_sf`'s rounded `1 / N` and the probe's division disagree."""
    d = DiscreteUniform(min=lo, max=hi)
    points = pl.DataFrame({"x": [float(p) for p in range(lo, hi + 1)]})
    round_trip = points.select(x=pl.col("x"), rt=d.isf(d.sf("x")))
    assert round_trip.select(((pl.col("rt") == pl.col("x")) | (pl.col("rt") == pl.col("x") + 1)).all()).item()
    # The survival contract too; alone it is vacuous, since `sf(max) == 0` satisfies it for every `q`.
    quantiles = points.select(q=d.sf("x"))
    assert quantiles.select((d.sf(d.isf("q")) <= pl.col("q")).all()).item()


# --------------------------------------------------------------------------------------------------
# The moments at the edges of their own arithmetic: an `Int64` midpoint that must not wrap, a mass
# term that underflows out of a support sum, and two deliberate divergences from scipy.
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("moment", ["mean", "median"])
@pytest.mark.parametrize(("lo", "hi"), [(2**62, 2**62 + 10), (2**62, 2**63 - 1), (-(2**61), 2**61 + 1)])
def test_discreteuniform_midpoint_does_not_wrap_near_the_int64_ceiling(moment: Moment, lo: int, hi: int) -> None:
    """`min + max` overflows `Int64` well inside the validated range; the oracle is the exact midpoint.

    `mean` and `median` compute it independently, so both are probed.
    """
    got = pl.DataFrame({"_": [0]}).select(v=getattr(DiscreteUniform(min=lo, max=hi), moment)()).item(0, "v")
    assert got == float(Fraction(lo + hi, 2))


@pytest.mark.parametrize(
    ("lo", "hi"),
    [(-4409513171799557951, 4409659924503471479), (-(2**61), 2**61 + 1), (-(2**62) + 3, 2**62 - 7)],
)
def test_discreteuniform_mean_is_exact_for_bounds_straddling_zero(lo: int, hi: int) -> None:
    """Summing the bounds in `Float64` rounds both before they cancel; the `Int64` midpoint does not."""
    exact = Fraction(lo + hi, 2)
    # Each midpoint is representable, so any inequality below is the cancellation defect, not rounding.
    assert Fraction(float(exact)) == exact
    got = pl.DataFrame({"_": [0]}).select(v=DiscreteUniform(min=lo, max=hi).mean()).item(0, "v")
    assert got == float(exact)


@pytest.mark.parametrize(("lo", "hi", "midpoint", "ppf_half"), [(1, 6, 3.5, 3.0), (1, 8, 4.5, 4.0)])
def test_discreteuniform_median_is_the_midpoint_not_ppf_half(
    lo: int, hi: int, midpoint: float, ppf_half: float
) -> None:
    """A documented divergence from scipy, which reports the support point `ppf(0.5)` answers."""
    dist = DiscreteUniform(min=lo, max=hi)
    got = pl.DataFrame({"_": [0]}).select(median=dist.median(), ppf=dist.ppf(0.5))
    assert got["median"][0] == midpoint
    assert got["ppf"][0] == ppf_half


def test_binomial_median_disagrees_with_floor_np_where_scipy_does() -> None:
    """Guard the convention choice: `floor(10 * 0.75)` is `7`, but the scipy / `ppf(0.5)` median is `8`."""
    scipy_median = 8.0
    got = pl.DataFrame({"_": [0]}).select(v=Binomial(10, 0.75).median()).item(0, "v")
    assert got == scipy_median


@pytest.mark.parametrize(("n", "p"), [(50, 1e-8), (1000, 0.999)])
def test_binomial_entropy_survives_an_underflowing_mass_term(n: int, p: float) -> None:
    """The Rust support sum drops a term whose `pmf` underflows, and still totals the right entropy.

    A parameter regime the parity `_NS` / `_PROBS` grid never reaches, so it is oracled here against
    scipy directly rather than through `scipy_parity/_harness.py`.
    """
    got = pl.DataFrame({"_": [0]}).select(v=Binomial(n, p).entropy()).item(0, "v")
    assert got == pytest.approx(float(scipy_binom.entropy(n, p)), rel=1e-8)


# 40-digit mpmath support sums. The last three have a variance below `20` at an `n` in the millions.
@pytest.mark.parametrize(
    ("n", "p", "expected"),
    [
        (10_000, 0.5, 5.3309615377993187),
        (100_000, 0.3, 6.3950767566133665),
        (10**6, 1e-4, 3.7206363205978773),
        (10**6, 0.5, 7.6335466316267812),
        (10**7, 0.5, 8.7848391781238865),
        (2 * 10**7, 1e-7, 1.7048826093505606),
        (2 * 10**6, 4e-6, 2.4474308984566900),
        (2 * 10**6, 1e-5, 2.9125215274209364),
    ],
)
def test_binomial_entropy_matches_the_oracle(n: int, p: float, expected: float) -> None:
    got = pl.DataFrame({"_": [0]}).select(v=Binomial(n, p).entropy()).item(0, "v")
    assert got == pytest.approx(expected, rel=1e-14, abs=0.0)


# 50-digit mpmath support sums at a variance of `999` and of about `1001`, where the sum hands over to the series.
@pytest.mark.parametrize(
    ("n", "p", "expected"),
    [
        (3_996, 0.5, 4.8723159173075698),
        (4_004, 0.5, 4.8733159176617523),
        (11_100, 0.1, 4.872262508382349),
        (11_123, 0.1, 4.8732975830339109),
        (1_000_000, 1e-3, 4.872232797476059),
        (1_002_100, 1e-3, 4.8732818708011101),
    ],
)
def test_binomial_entropy_matches_the_oracle_either_side_of_the_series(n: int, p: float, expected: float) -> None:
    got = pl.DataFrame({"_": [0]}).select(v=Binomial(n, p).entropy()).item(0, "v")
    assert got == pytest.approx(expected, rel=1e-14, abs=0.0)


@pytest.mark.parametrize("n", [10, 10**4, 10**8])
def test_binomial_entropy_is_symmetric_in_p(n: int) -> None:
    got = pl.DataFrame({"_": [0]}).select(low=Binomial(n, 0.25).entropy(), high=Binomial(n, 0.75).entropy())
    assert got["low"].item() == got["high"].item()


@pytest.mark.parametrize(("n", "p"), [(0, 0.3), (10, 0.0), (10, 1.0)])
def test_binomial_entropy_of_a_point_mass_is_zero(n: int, p: float) -> None:
    assert pl.DataFrame({"_": [0]}).select(v=Binomial(n, p).entropy()).item(0, "v") == 0.0


_BINOMIAL_ENTROPY_FAR_PARAMS = [
    (10**9, 0.5),
    (10**12, 0.5),
    (2**64 - 1, 0.5),
    (2**64 - 1, 1e-18),
    (10**17, 1 - 2**-53),
    (2**64 - 1, 1 - 2**-53),
]
_BINOMIAL_ENTROPY_FAR_PROBE = f"""
import polars as pl
import polars_stats as ps
n, p = zip(*{_BINOMIAL_ENTROPY_FAR_PARAMS!r})
frame = pl.DataFrame({{"n": n, "p": p}}, schema={{"n": pl.UInt64, "p": pl.Float64}})
print(*map(repr, frame.select(ps.Binomial(pl.col("n"), pl.col("p")).entropy()).to_series()), flush=True)
"""


def test_binomial_entropy_answers_at_any_trial_count(tmp_path: Path) -> None:
    """Every row is finite, and three match the mpmath oracle: a support sum at `n = 2**64 - 1`, and both rows at
    `p = 1 - 2**-53`, whose mode is next to `n`.

    In a subprocess with a timeout, so a sum that never returns fails the test instead of hanging the suite; run
    outside the checkout so it imports the installed build. `n` goes in as a `UInt64` column, since a Python `int`
    parameter stops at `2**63 - 1`.
    """
    proc = subprocess.run(  # noqa: S603
        [sys.executable, "-c", _BINOMIAL_ENTROPY_FAR_PROBE],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr[-400:]
    got = dict(zip(_BINOMIAL_ENTROPY_FAR_PARAMS, map(float, proc.stdout.split()), strict=True))
    assert all(map(math.isfinite, got.values())), got
    assert got[2**64 - 1, 1e-18] == pytest.approx(2.8717329288348033, rel=1e-14, abs=0.0)
    assert got[10**17, 1 - 2**-53] == pytest.approx(2.6146177939438804, rel=1e-14, abs=0.0)
    assert got[2**64 - 1, 1 - 2**-53] == pytest.approx(5.2312073262399472, rel=1e-14, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("r", "p", "variance"),
    [(1e-300, 1e-300, 1e300), (1e-20, 1e-160, 1e300), (1.0, 1e-160, math.inf), (3.0, 0.25, 36.0)],
    ids=lambda v: f"{v:g}",
)
def test_negative_binomial_variance_is_infinite_only_past_float64(
    regime: Regime, r: float, p: float, variance: float
) -> None:
    dist = _spelled(NegativeBinomial, regime, r, p)
    got = pl.DataFrame({"_": range(4)}).select(variance=dist.variance(), std=dist.std())
    assert got["variance"][0] == pytest.approx(variance, rel=1e-15, abs=0.0)
    assert got["std"][0] == pytest.approx(math.sqrt(r * (1.0 - p)) / p, rel=1e-15, abs=0.0)


# --------------------------------------------------------------------------------------------------
# Cauchy: the tails where `0.5 - atan(z) / pi` cancels and `tan(pi (q - 1/2))` loses a small `q`.
#
# scipy spells `sf` as `0.5 - arctan(z) / pi` and `logsf` as its log: absolute error `~1e-17` on a
# value `~1 / (pi z)`, so `3e-10` relative at `z = 1e6` and worse beyond. `cauchy.rs` reads the tail
# through `atan2(1, z)`, and the oracle here is that identity in plain `math`, exact wherever `1 / z`
# is. The inverses are oracled against `cot(pi q) = 1 / (pi q) - pi q / 3 + ...`, whose dropped term
# is below `1e-16` relative for every quantile here.
# --------------------------------------------------------------------------------------------------

_CAUCHY_TAIL_PARAMS = [(0.0, 1.0), (1.5, 2.0), (100.0, 1e-3)]


@pytest.mark.parametrize(("loc", "scale"), _CAUCHY_TAIL_PARAMS, ids=str)
@pytest.mark.parametrize("z", [1e6, 1e12, 1e100, 1e300], ids=lambda z: f"z={z}")
def test_cauchy_tail_methods_keep_relative_precision_where_the_arctangent_cancels(
    loc: float, scale: float, z: float
) -> None:
    """`sf`, `log_sf` far right and `cdf`, `log_cdf` far left hold `1e-14` relative; the near-certain
    side of each log method reads `log1p` of the far tail rather than the log of a value rounded to `1`."""
    dist = Cauchy(loc=loc, scale=scale)
    frame = pl.DataFrame({"upper": [loc + z * scale], "lower": [loc - z * scale]})
    got = frame.select(
        sf=dist.sf("upper"),
        cdf=dist.cdf("lower"),
        log_sf=dist.log_sf("upper"),
        log_cdf=dist.log_cdf("lower"),
        log_cdf_near_one=dist.log_cdf("upper"),
        log_sf_near_one=dist.log_sf("lower"),
    )
    tail = math.atan(1.0 / z) / math.pi
    assert got["sf"].item() == pytest.approx(tail, rel=1e-14, abs=0.0)
    assert got["cdf"].item() == pytest.approx(tail, rel=1e-14, abs=0.0)
    assert got["log_sf"].item() == pytest.approx(math.log(tail), rel=1e-14, abs=0.0)
    assert got["log_cdf"].item() == pytest.approx(math.log(tail), rel=1e-14, abs=0.0)
    assert got["log_cdf_near_one"].item() == pytest.approx(math.log1p(-tail), rel=1e-14, abs=0.0)
    assert got["log_sf_near_one"].item() == pytest.approx(math.log1p(-tail), rel=1e-14, abs=0.0)


@pytest.mark.parametrize(("loc", "scale"), _CAUCHY_TAIL_PARAMS, ids=str)
@pytest.mark.parametrize("q", [1e-300, 1e-100, 1e-20, 1e-9], ids=lambda q: f"q={q}")
def test_cauchy_inverses_keep_relative_precision_in_the_tails(loc: float, scale: float, q: float) -> None:
    """`ppf(q)` is `loc - scale / (pi q)` and `isf(q)` its mirror, to `1e-14` relative, down to the smallest `q`.

    The textbook `loc + scale * tan(pi (q - 1/2))`, which is scipy's, forms `q - 1/2` first: that drops
    the low bits of a small `q`, and the tangent near `-pi / 2` magnifies what was dropped by
    `1 / (pi q)^2`, to `7e-8` relative at `q = 1e-9`.
    """
    dist = Cauchy(loc=loc, scale=scale)
    got = pl.DataFrame({"q": [q]}).select(ppf=dist.ppf("q"), isf=dist.isf("q"))
    tail_distance = scale / (math.pi * q)
    assert got["ppf"].item() == pytest.approx(loc - tail_distance, rel=1e-14, abs=0.0)
    assert got["isf"].item() == pytest.approx(loc + tail_distance, rel=1e-14, abs=0.0)


# `scale` far enough out that an intermediate leaves `float64` range while the density does not. Each
# id names the intermediate: the oracles divide stepwise so the reference never forms it either.
_CAUCHY_EXTREME_SCALES = [
    # `pi * scale` overflows above `scale ~ 5.7e307`, taking the peak to `0` and `ln(pi scale)` to `inf`.
    pytest.param(1e308, 0.0, 1.0 / math.pi / 1e308, -(math.log(math.pi) + math.log(1e308)), id="pi-times-scale"),
    # The peak `1 / (pi scale)` is unrepresentable below `scale ~ 1.77e-309`, and the standardised
    # point has overflowed too, so the density comes off the raw distance.
    pytest.param(1e-310, 1.0, 1e-310 / math.pi, math.log(1e-310) - math.log(math.pi), id="the-peak-and-z"),
    # The peak alone: `z` is finite here, and the true density is an ordinary number.
    pytest.param(1e-310, 1e-156, 1.0 / math.pi / (1.0 + 1e308) / 1e-310, None, id="the-peak-alone"),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("scale", "point", "pdf", "log_pdf"), _CAUCHY_EXTREME_SCALES)
def test_cauchy_density_survives_an_intermediate_leaving_float64_range(
    regime: Regime, scale: float, point: float, pdf: float, log_pdf: float | None
) -> None:
    """Only a density outside `float64` range is lost; no intermediate takes one with it.

    Each row overflows a different intermediate while the answer stays representable. The third is
    the widest: with the peak overflowed and `z` finite, a single `peak / (1 + z^2)` reads `inf` for
    every point inside `|z| ~ 1.3e154`, however small its density.
    """
    dist = _spelled(Cauchy, regime, 0.0, scale)
    got = pl.DataFrame({"x": [point] * 4}).select(pdf=dist.pdf("x"), log_pdf=dist.log_pdf("x"))
    assert got["pdf"][0] == pytest.approx(pdf, rel=1e-13, abs=0.0)
    if log_pdf is not None:
        assert got["log_pdf"][0] == pytest.approx(log_pdf, rel=1e-14)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize("distance", [1e24, 1e100, 1e300], ids=lambda d: f"d={d}")
def test_cauchy_log_tails_survive_the_tail_mass_itself_underflowing(regime: Regime, distance: float) -> None:
    """`scale / |d|` below the smallest subnormal makes the tail mass `0`, but its log is ordinary.

    `Cauchy(0, 1e-300).log_cdf(-1e24)` is `-747.18`, not `-inf`: below the smallest normal the tail is
    `scale / (pi |d|)` to far beyond `float64`, so the log is read off the three factors instead.
    `cdf` genuinely has no answer in this regime and stays `0.0`.
    """
    scale = 1e-300
    dist = _spelled(Cauchy, regime, 0.0, scale)
    frame = pl.DataFrame({"lower": [-distance] * 4, "upper": [distance] * 4})
    got = frame.select(log_cdf=dist.log_cdf("lower"), log_sf=dist.log_sf("upper"), cdf=dist.cdf("lower"))
    want = math.log(scale) - math.log(distance) - math.log(math.pi)
    assert got["log_cdf"][0] == pytest.approx(want, rel=1e-14)
    assert got["log_sf"][0] == pytest.approx(want, rel=1e-14)
    assert got["cdf"][0] == 0.0


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_cauchy_tails_survive_a_scale_that_cannot_standardise_the_point(regime: Regime) -> None:
    """A `scale` small enough that `(value - loc) / scale` overflows still answers on every method.

    `Cauchy(0, 1e-300)` reaches that at `|value| > 1.8e8`, far inside the range where the true tail
    (`3.18e-311` here) is an ordinary subnormal. Standardising first would lose all four tail methods
    to a saturated `0.0` / `1.0` / `-inf`, and would make `pdf` `inf / inf`, a `NaN` the contract
    reserves for a `NaN` evaluation point.
    """
    scale = 1e-300
    dist = _spelled(Cauchy, regime, 0.0, scale)
    # Four rows: on a height-1 frame the `column` parameter is length 1 and `params_are_constant`
    # routes it back to the scalar path.
    frame = pl.DataFrame({"upper": [1e10] * 4, "lower": [-1e10] * 4})
    got = frame.select(
        sf=dist.sf("upper"),
        cdf=dist.cdf("lower"),
        log_sf=dist.log_sf("upper"),
        log_cdf=dist.log_cdf("lower"),
        pdf=dist.pdf("upper"),
        log_pdf=dist.log_pdf("upper"),
    )
    # `tail` is subnormal (3.18e-311, ~6.4e12 ulps above zero), so `rel=1e-14` would be six times
    # below one ulp of a libm `atan2` that only owes one; an ulp of the tail moves its log by 2e-16.
    tail = scale / (math.pi * 1e10)
    assert got["sf"][0] == pytest.approx(tail, rel=1e-12, abs=0.0)
    assert got["cdf"][0] == pytest.approx(tail, rel=1e-12, abs=0.0)
    assert got["log_sf"][0] == pytest.approx(math.log(tail), rel=1e-14, abs=0.0)
    assert got["log_cdf"][0] == pytest.approx(math.log(tail), rel=1e-14, abs=0.0)
    assert got["pdf"][0] == pytest.approx(scale / (math.pi * 1e20), rel=1e-13, abs=0.0)
    assert got["log_pdf"][0] == pytest.approx(math.log(scale) - math.log(math.pi) - 2.0 * math.log(1e10), rel=1e-14)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_cauchy_entropy_survives_a_scale_whose_four_pi_multiple_overflows(regime: Regime) -> None:
    """`log(4 pi scale)` is `inf` above `scale ~ 1.43e307`; summed as `log(4 pi) + log(scale)` it is not.

    The true entropy never exceeds `712.3` anywhere in `float64` range, so the overflow was purely in
    the intermediate. This is also how scipy spells it, which is why parity holds at both ends.
    """
    scale = 1e308
    dist = _spelled(Cauchy, regime, 0.0, scale)
    got = pl.DataFrame({"_": range(4)}).select(entropy=dist.entropy())["entropy"][0]
    assert got == pytest.approx(float(scipy_cauchy(loc=0.0, scale=scale).entropy()), rel=1e-14)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_cauchy_inverses_keep_a_negative_zero_quantile_on_the_negative_side(regime: Regime) -> None:
    """`-0.0` is inside `[0, 1]` for the range gate, so it reaches the quantile and must still mean `q = 0`.

    Without the `abs()` in `standard_quantile`, `PI * -0.0` is `-0.0`, its tangent is `-0.0`, and
    `-1.0 / -0.0` is `+inf`: `ppf(-0.0)` would return the upper support bound instead of the lower.
    A user column reaches `-0.0` through any `0.0 * -1` or a negated aggregate.
    """
    dist = _spelled(Cauchy, regime, 1.5, 2.0)
    got = pl.DataFrame({"q": [-0.0, 0.0]}).select(ppf=dist.ppf("q"), isf=dist.isf("q"))
    assert got["ppf"].to_list() == [-math.inf, -math.inf]
    assert got["isf"].to_list() == [math.inf, math.inf]


# Two scales below `loc`, where `value - loc = -2e308` overflows. `mpmath` at 60 digits.
_CAUCHY_OVERFLOWING_DISTANCE: list[tuple[Method, float]] = [
    ("cdf", 0.14758361765043327),
    ("sf", 0.85241638234956673),
    ("log_cdf", -1.9133603645040103),
    ("log_sf", -0.15968015985558459),
    ("pdf", 6.3661977236758134e-310),
    ("log_pdf", -711.95037644044957),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("method", "expected"), _CAUCHY_OVERFLOWING_DISTANCE)
def test_cauchy_answers_where_the_distance_from_loc_overflows(regime: Regime, method: Method, expected: float) -> None:
    """`Cauchy(1e308, 1e308)` at `-1e308`, and its mirror image."""
    _assert_answers(_spelled(Cauchy, regime, 1e308, 1e308), method, -1e308, expected)
    mirrored: dict[Method, Method] = {"cdf": "sf", "sf": "cdf", "log_cdf": "log_sf", "log_sf": "log_cdf"}
    _assert_answers(_spelled(Cauchy, regime, -1e308, 1e308), mirrored.get(method, method), 1e308, expected)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_cauchy_logs_keep_the_smallest_scale_where_the_distance_overflows(regime: Regime) -> None:
    """Half of `scale = 5e-324` is `0`, so the logs read the undivided `scale`."""
    dist = _spelled(Cauchy, regime, 1.5e308, 5e-324)
    _assert_answers(dist, "log_cdf", -1.5e308, -1455.8796227380648)
    _assert_answers(dist, "log_pdf", -1.5e308, -2166.174443668899)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_cauchy_quantile_survives_an_offset_that_loc_brings_back(regime: Regime) -> None:
    """`scale * z` is `3.2e308` in magnitude, the quantile itself is representable."""
    _assert_answers(_spelled(Cauchy, regime, -1.5e308, 5e307), "ppf", 0.95, 1.6568757573375187e308)
    _assert_answers(_spelled(Cauchy, regime, 1.5e308, 5e307), "isf", 0.95, -1.6568757573375187e308)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("q", "expected"), [(1e-310, 3183098861.8379165), (5e-324, 6.4426638213592816e22)])
def test_cauchy_quantile_survives_an_overflowing_standard_quantile(regime: Regime, q: float, expected: float) -> None:
    """`1 / (pi q)` overflows below `q ~ 1.8e-309`, where `scale = 1e-300` brings it back. `mpmath` at 60 digits."""
    for dist in (_spelled(Cauchy, regime, 0.0, 1e-300), _spelled(StudentsT, regime, 1.0, 0.0, 1e-300)):
        _assert_answers(dist, "ppf", q, -expected)
        _assert_answers(dist, "isf", q, expected)
        _assert_answers(dist, "ppf", 0.0, -math.inf)
        _assert_answers(dist, "ppf", 1.0, math.inf)


@pytest.mark.parametrize("cls", [Cauchy, Normal], ids=["cauchy", "normal"])
@pytest.mark.parametrize("params", [(1e308, 0.1), (0.0, 1.5e308), (-1e308, 1e308)], ids=str)
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_an_infinite_point_is_the_support_end_at_an_extreme_parameter(
    regime: Regime, params: tuple[float, float], cls: type[Cauchy | Normal]
) -> None:
    """The limits, never `NaN`: an infinite distance is no overflow to split or halve."""
    dist = _spelled(cls, regime, *params)
    got = pl.DataFrame({"x": [-math.inf, math.inf]}).select(
        cdf=dist.cdf("x"), sf=dist.sf("x"), pdf=dist.pdf("x"), log_pdf=dist.log_pdf("x")
    )
    assert got["cdf"].to_list() == [0.0, 1.0]
    assert got["sf"].to_list() == [1.0, 0.0]
    assert got["pdf"].to_list() == [0.0, 0.0]
    assert got["log_pdf"].to_list() == [-math.inf, -math.inf]


# --------------------------------------------------------------------------------------------------
# Normal and LogNormal: a parameter or a density factor outside `float64` beside an answer inside it.
# `mpmath` at 60 digits.
# --------------------------------------------------------------------------------------------------


def _rel_tolerance(method: Method) -> float:
    """The tails hold `statrs`' `erfc`, `1e-10` relative at any `sigma`; the other methods do not read it."""
    return 2e-10 if method in {"cdf", "sf", "log_cdf", "log_sf"} else 1e-12


class _ExtremeCase(NamedTuple):
    mu: float
    sigma: float
    method: Method
    point: float
    expected: float


_NORMAL_EXTREME = [
    # `sigma * sqrt(2)` overflows.
    _ExtremeCase(0.0, 1.5e308, "ppf", 0.5, 0.0),
    _ExtremeCase(0.0, 1.5e308, "isf", 0.5, 0.0),
    _ExtremeCase(0.0, 1.5e308, "ppf", 0.6, 3.8002065470369962e307),
    _ExtremeCase(0.0, 1.5e308, "cdf", 1.5e308, 0.84134474606854295),
    _ExtremeCase(0.0, 1.5e308, "sf", 1.5e308, 0.15865525393145705),
    _ExtremeCase(0.0, 1.5e308, "log_cdf", 1.5e308, -0.17275377902344989),
    _ExtremeCase(0.0, 1.5e308, "pdf", 0.0, 2.6596152026762178e-309),
    # `sigma * z` overflows, and `mu` brings it back.
    _ExtremeCase(-1.5e308, 5e307, "ppf", 0.9999999, 1.0996687911453306e308),
    _ExtremeCase(1.5e308, 5e307, "isf", 0.9999999, -1.0996687911453306e308),
    # `sigma * sqrt(2)` is subnormal.
    _ExtremeCase(0.0, 5e-324, "cdf", 5e-324, 0.84134474606854295),
    _ExtremeCase(0.0, 5e-324, "log_sf", 5e-324, -1.8410216450092635),
    # `x - mu` overflows.
    _ExtremeCase(1e308, 1e308, "cdf", -1e308, 0.022750131948179207),
    _ExtremeCase(1e308, 1e308, "log_sf", -1e308, -0.023012909328963488),
    _ExtremeCase(1e308, 1e308, "log_pdf", -1e308, -712.11514717537074),
    _ExtremeCase(1e308, 1e308, "pdf", -1e308, 5.3990966513188051e-310),
    # `exp(-z^2 / 2)` underflows.
    _ExtremeCase(0.0, 1e-300, "pdf", 39e-300, 2.0890872494294786e-31),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize("case", _NORMAL_EXTREME, ids=str)
def test_normal_answers_where_an_intermediate_leaves_float64(regime: Regime, case: _ExtremeCase) -> None:
    """The answer is representable in every row; only the quantity its comment names is not."""
    dist = _spelled(Normal, regime, case.mu, case.sigma)
    _assert_answers(dist, case.method, case.point, case.expected, rel=_rel_tolerance(case.method))


_LOGNORMAL_EXTREME = [
    _ExtremeCase(0.0, 1.5e308, "ppf", 0.5, 1.0),
    _ExtremeCase(0.0, 1.5e308, "isf", 0.5, 1.0),
    _ExtremeCase(-1.5e308, 1.5e308, "cdf", 1.0, 0.84134474606854295),
    _ExtremeCase(-1.5e308, 1.5e308, "sf", 1.0, 0.15865525393145705),
    _ExtremeCase(-1.5e308, 1.5e308, "log_cdf", 1.0, -0.17275377902344989),
    _ExtremeCase(-1.5e308, 1.5e308, "log_sf", 1.0, -1.8410216450092635),
    _ExtremeCase(0.0, 1.5e308, "pdf", 2.0, 1.3298076013381089e-309),
    # `x * sigma` underflows, then overflows.
    _ExtremeCase(0.0, 1e-300, "pdf", 1e-300, 0.0),
    _ExtremeCase(0.0, 1e-300, "log_pdf", 1e-300, -math.inf),
    _ExtremeCase(0.0, 1e200, "log_pdf", 1e200, -921.95297573082295),
    # `exp(-z^2 / 2)` underflows.
    _ExtremeCase(0.0, 5.0, "pdf", 1.38e-87, 2.0733810257863552e-262),
    # `x * sqrt(2 pi)` is subnormal beside a normal `x * sqrt(2 pi) * sigma`.
    _ExtremeCase(0.0, 1e20, "pdf", 1e-320, 3.9894672180240572e299),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize("case", _LOGNORMAL_EXTREME, ids=str)
def test_lognormal_answers_where_an_intermediate_leaves_float64(regime: Regime, case: _ExtremeCase) -> None:
    """`0` and `-inf` only where the answer itself leaves `float64`."""
    dist = _spelled(LogNormal, regime, case.mu, case.sigma)
    _assert_answers(dist, case.method, case.point, case.expected, rel=_rel_tolerance(case.method))


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("sigma", "entropy"),
    [
        (1e155, 358.31962794728173),
        (1e-162, -371.59984653183074),
        (1.7e308, 711.1457754264329),
        (5e-324, -743.0211333881766),
        (1e-200, -459.09808006560445),
    ],
    ids=lambda v: f"{v:g}",
)
def test_normal_and_lognormal_entropy_survive_a_sigma_whose_square_leaves_float64(
    regime: Regime, sigma: float, entropy: float
) -> None:
    """`ln(sigma) + ln(2 pi e) / 2`, finite at every positive `sigma`, plus `mu` for `LogNormal`."""
    got = pl.DataFrame({"_": range(4)}).select(
        normal=_spelled(Normal, regime, 3.0, sigma).entropy(),
        lognormal=_spelled(LogNormal, regime, 3.0, sigma).entropy(),
    )
    assert got["normal"][0] == pytest.approx(entropy, rel=1e-15, abs=0.0)
    assert got["lognormal"][0] == pytest.approx(3.0 + entropy, rel=1e-15, abs=0.0)


# --------------------------------------------------------------------------------------------------
# Laplace: a point and a location of opposite signs near `f64::MAX`, whose distance overflows while the
# number of scales between them is ordinary.
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_laplace_standardises_a_point_whose_distance_from_loc_overflows(regime: Regime) -> None:
    """`Laplace(-1e308, 1e308)` at `1e308` is two scales out: `(x - loc) / scale` is `inf / 1e308`, so the point is
    standardised as `x / scale - loc / scale` instead, and every method answers as it would at `z = 2`."""
    loc, scale = -1e308, 1e308
    dist = _spelled(Laplace, regime, loc, scale)
    got = pl.DataFrame({"x": [1e308] * 4}).select(
        log_pdf=dist.log_pdf("x"), cdf=dist.cdf("x"), sf=dist.sf("x"), log_sf=dist.log_sf("x")
    )
    assert got["log_pdf"][0] == pytest.approx(-2.0 - math.log(2.0) - math.log(scale), rel=1e-15, abs=0.0)
    assert got["cdf"][0] == pytest.approx(1.0 - math.exp(-2.0) / 2.0, rel=1e-15, abs=0.0)
    assert got["sf"][0] == pytest.approx(math.exp(-2.0) / 2.0, rel=1e-15, abs=0.0)
    assert got["log_sf"][0] == -2.0 - math.log(2.0)


@pytest.mark.parametrize("loc", [1e308, -1e308], ids=lambda loc: f"loc={loc:.0e}")
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_laplace_keeps_an_infinite_point_at_the_support_end(regime: Regime, loc: float) -> None:
    """An infinite point overflows its distance from `loc` like the case above, but `loc / scale` overflows too at
    `scale = 0.1`, so the split form would read `inf - inf`. It keeps the direct form and lands on the support end."""
    dist = _spelled(Laplace, regime, loc, 0.1)
    got = pl.DataFrame({"x": [math.inf, -math.inf] * 2}).select(
        pdf=dist.pdf("x"),
        log_pdf=dist.log_pdf("x"),
        cdf=dist.cdf("x"),
        log_cdf=dist.log_cdf("x"),
        sf=dist.sf("x"),
        log_sf=dist.log_sf("x"),
    )
    assert got.row(0, named=True) == {
        "pdf": 0.0,
        "log_pdf": -math.inf,
        "cdf": 1.0,
        "log_cdf": 0.0,
        "sf": 0.0,
        "log_sf": -math.inf,
    }
    assert got.row(1, named=True) == {
        "pdf": 0.0,
        "log_pdf": -math.inf,
        "cdf": 0.0,
        "log_cdf": -math.inf,
        "sf": 1.0,
        "log_sf": 0.0,
    }


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_laplace_inverses_answer_where_the_offset_from_loc_overflows(regime: Regime) -> None:
    """`ppf` at `k = ln(2 q) ~ -2.5` scales out of `Laplace(1e308, 1e308)` is `-1.5e308`, but `scale * k` alone is
    `-inf`; the inverse splits as `scale * (loc / scale + k)` there, as the forward methods do."""
    q = math.exp(-2.5) / 2.0
    k = math.log(2.0 * q)
    got = pl.DataFrame({"q": [q] * 4}).select(
        ppf=_spelled(Laplace, regime, 1e308, 1e308).ppf("q"),
        isf=_spelled(Laplace, regime, -1e308, 1e308).isf("q"),
    )
    assert got["ppf"][0] == pytest.approx(1e308 * (1.0 + k), rel=1e-15, abs=0.0)
    assert got["isf"][0] == pytest.approx(1e308 * (-1.0 - k), rel=1e-15, abs=0.0)


@pytest.mark.parametrize("loc", [1e308, -1e308], ids=lambda loc: f"loc={loc:.0e}")
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_laplace_inverses_keep_the_infinite_endpoints(regime: Regime, loc: float) -> None:
    """At `scale = 0.1` the endpoint offset `scale * -+inf` and `loc / scale` both overflow, so the split form would
    read `inf - inf`; the endpoints keep the direct form and land on the support ends."""
    dist = _spelled(Laplace, regime, loc, 0.1)
    got = pl.DataFrame({"q": [0.0, 1.0] * 2}).select(ppf=dist.ppf("q"), isf=dist.isf("q"))
    assert got["ppf"].to_list()[:2] == [-math.inf, math.inf]
    assert got["isf"].to_list()[:2] == [math.inf, -math.inf]


@pytest.mark.parametrize(
    ("scale", "z"), [(1e-300, 0.0), (1e300, 1.0), (1.0, 30.0), (1.0, 700.0)], ids=lambda v: f"{v:g}"
)
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_laplace_pdf_keeps_the_mass_precision(regime: Regime, scale: float, z: float) -> None:
    """`exp(-z) / (2 scale)` to an ulp or two. Exponentiating `-(z + ln(2 scale))` instead turns the absolute rounding
    of that sum into up to ~300 ulp of relative error at these points."""
    got = pl.DataFrame({"x": [z * scale] * 4}).select(r=_spelled(Laplace, regime, 0.0, scale).pdf("x"))["r"][0]
    assert got == pytest.approx(math.exp(-z) / (2.0 * scale), rel=4e-16, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_laplace_inverses_keep_a_negative_zero_quantile_on_the_negative_side(regime: Regime) -> None:
    """`-0.0` is inside `[0, 1]` for the range gate and must still mean `q = 0`: `ln(2 * -0.0)` is `-inf`."""
    dist = _spelled(Laplace, regime, 1.5, 2.0)
    got = pl.DataFrame({"q": [-0.0, 0.0]}).select(ppf=dist.ppf("q"), isf=dist.isf("q"))
    assert got["ppf"].to_list() == [-math.inf, -math.inf]
    assert got["isf"].to_list() == [math.inf, math.inf]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_laplace_log_pdf_keeps_relative_precision_at_the_mode_near_a_half_scale(regime: Regime) -> None:
    """At `scale = 1/2 + 1e-12` the log-density at the mode is `-ln(2 scale) ~ -2e-12`; `ln 2 + ln(scale)` would leave
    it with only the `1e-16` absolute rounding of each term, `5e-5` relative."""
    scale = 0.5 + 1e-12
    got = pl.DataFrame({"x": [0.0] * 4}).select(r=_spelled(Laplace, regime, 0.0, scale).log_pdf("x"))["r"][0]
    assert got == pytest.approx(-math.log1p(2.0 * scale - 1.0), rel=1e-15, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_laplace_entropy_survives_a_scale_whose_two_e_multiple_overflows(regime: Regime) -> None:
    """`log(2 e scale)` is `inf` above `scale ~ 3.3e307`; summed as `log(2 e) + log(scale)` it is not, as in scipy."""
    scale = 1e308
    dist = _spelled(Laplace, regime, 0.0, scale)
    got = pl.DataFrame({"_": range(4)}).select(entropy=dist.entropy())["entropy"][0]
    assert got == pytest.approx(float(scipy_laplace(loc=0.0, scale=scale).entropy()), rel=1e-14)


# --------------------------------------------------------------------------------------------------
# Gumbel: the location-scale overflow cases Laplace pins, and the density's precision where the
# exponentiated log-density loses digits.
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gumbel_standardises_a_point_whose_distance_from_loc_overflows(regime: Regime) -> None:
    """`Gumbel(-1e308, 1e308)` at `1e308` is two scales out: `(x - loc) / scale` is `inf / 1e308`, so the point is
    standardised as `x / scale - loc / scale` instead, and every method answers as it would at `z = 2`."""
    w = math.exp(-2.0)
    dist = _spelled(Gumbel, regime, -1e308, 1e308)
    got = pl.DataFrame({"x": [1e308] * 4}).select(
        log_pdf=dist.log_pdf("x"), cdf=dist.cdf("x"), sf=dist.sf("x"), log_sf=dist.log_sf("x")
    )
    assert got["log_pdf"][0] == pytest.approx(-(2.0 + w) - math.log(1e308), rel=1e-15, abs=0.0)
    assert got["cdf"][0] == pytest.approx(math.exp(-w), rel=1e-15, abs=0.0)
    assert got["sf"][0] == pytest.approx(-math.expm1(-w), rel=1e-15, abs=0.0)
    assert got["log_sf"][0] == pytest.approx(math.log(-math.expm1(-w)), rel=1e-15, abs=0.0)


@pytest.mark.parametrize("loc", [1e308, -1e308], ids=lambda loc: f"loc={loc:.0e}")
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gumbel_keeps_an_infinite_point_at_the_support_end(regime: Regime, loc: float) -> None:
    """An infinite point lands on the support end. At `-inf`, `exp(-z)` is `inf` too, so the log-density reads `-inf`
    outright rather than `-z - exp(-z) = inf - inf`, and the density follows it rather than `inf * 0`."""
    dist = _spelled(Gumbel, regime, loc, 0.1)
    got = pl.DataFrame({"x": [math.inf, -math.inf] * 2}).select(
        pdf=dist.pdf("x"),
        log_pdf=dist.log_pdf("x"),
        cdf=dist.cdf("x"),
        log_cdf=dist.log_cdf("x"),
        sf=dist.sf("x"),
        log_sf=dist.log_sf("x"),
    )
    assert got.row(0, named=True) == {
        "pdf": 0.0,
        "log_pdf": -math.inf,
        "cdf": 1.0,
        "log_cdf": 0.0,
        "sf": 0.0,
        "log_sf": -math.inf,
    }
    assert got.row(1, named=True) == {
        "pdf": 0.0,
        "log_pdf": -math.inf,
        "cdf": 0.0,
        "log_cdf": -math.inf,
        "sf": 1.0,
        "log_sf": 0.0,
    }


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gumbel_inverses_answer_where_the_offset_from_loc_overflows(regime: Regime) -> None:
    """`ppf` at `z = -2.5` scales out of `Gumbel(1e308, 1e308)` is `-1.5e308`, but `scale * z` alone is `-inf`; the
    inverse splits as `scale * (loc / scale + z)` there, as the forward methods do."""
    q = math.exp(-math.exp(2.5))
    z = -math.log(-math.log(q))
    tail = -math.expm1(-math.exp(-2.5))
    z_tail = -math.log(-math.log1p(-tail))
    got = pl.DataFrame({"q": [q] * 4, "tail": [tail] * 4}).select(
        ppf=_spelled(Gumbel, regime, 1e308, 1e308).ppf("q"),
        isf=_spelled(Gumbel, regime, -1e308, 1e308).isf("tail"),
    )
    assert got["ppf"][0] == pytest.approx(1e308 * (1.0 + z), rel=1e-15, abs=0.0)
    assert got["isf"][0] == pytest.approx(1e308 * (z_tail - 1.0), rel=1e-15, abs=0.0)


@pytest.mark.parametrize("loc", [1e308, -1e308], ids=lambda loc: f"loc={loc:.0e}")
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gumbel_inverses_keep_the_infinite_endpoints(regime: Regime, loc: float) -> None:
    """At `scale = 0.1` the endpoint offset `scale * -+inf` and `loc / scale` both overflow, so the split form would
    read `inf - inf`; the endpoints keep the direct form and land on the support ends."""
    dist = _spelled(Gumbel, regime, loc, 0.1)
    got = pl.DataFrame({"q": [0.0, 1.0] * 2}).select(ppf=dist.ppf("q"), isf=dist.isf("q"))
    assert got["ppf"].to_list()[:2] == [-math.inf, math.inf]
    assert got["isf"].to_list()[:2] == [math.inf, -math.inf]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gumbel_inverses_keep_a_negative_zero_quantile_on_the_zero_side(regime: Regime) -> None:
    """`-0.0` is inside `[0, 1]` for the range gate and must still mean `q = 0`: `ln(-0.0)` is `-inf`."""
    dist = _spelled(Gumbel, regime, 1.5, 2.0)
    got = pl.DataFrame({"q": [-0.0, 0.0]}).select(ppf=dist.ppf("q"), isf=dist.isf("q"))
    assert got["ppf"].to_list() == [-math.inf, -math.inf]
    assert got["isf"].to_list() == [math.inf, math.inf]


@pytest.mark.parametrize(("scale", "z"), [(1e-300, 0.0), (1e300, 1.0), (1.0, 30.0)], ids=lambda v: f"{v:g}")
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gumbel_pdf_keeps_the_mass_precision(regime: Regime, scale: float, z: float) -> None:
    """`w exp(-w) / scale` to an ulp or two where `w <= 1`. Exponentiating `-(z + w) - ln scale` instead turns the
    absolute rounding of that sum into tens to hundreds of ulp of relative error at these points."""
    w = math.exp(-z)
    got = pl.DataFrame({"x": [z * scale] * 4}).select(r=_spelled(Gumbel, regime, 0.0, scale).pdf("x"))["r"][0]
    assert got == pytest.approx(w * math.exp(-w) / scale, rel=4e-16, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gumbel_pdf_exponentiates_the_log_density_where_the_mass_is_subnormal(regime: Regime) -> None:
    """At `x = -6.58`, `w ~ 720` and `w exp(-w) ~ 8.5e-311` is subnormal: the direct product is `1.9e-11` off, the
    exponentiated log-density `1.1e-14`. Oracle: `mpmath` at 50 digits."""
    got = pl.DataFrame({"x": [-6.58] * 4}).select(r=_spelled(Gumbel, regime, 0.0, 1.0).pdf("x"))["r"][0]
    assert got == pytest.approx(8.538921160312e-311, rel=1e-12, abs=0.0)


# `(q, ppf(q))` and `(q, isf(q))` of `Gumbel(0, 1)` around the `q` where the quantile crosses `0`: an ulp either side,
# on it, and `1e-9` and `1e-6` relative away. `mpmath` at 50 digits.
_GUMBEL_PPF_NEAR_ZERO = [
    (0.3678794411714423, -1.1711009840963588e-16),
    (0.36787944117144233, 3.3784855259134224e-17),
    (0.3678794411714424, 1.8467980892790434e-16),
    (0.3678794408035629, -9.999999878372002e-10),
    (0.36787980905088347, 9.999999999271335e-07),
]
_GUMBEL_ISF_NEAR_ZERO = [
    (0.6321205588285576, 3.3557476259667444e-16),
    (0.6321205588285577, 3.3784855259134224e-17),
    (0.6321205588285578, -2.68005052078406e-16),
    (0.6321205581964371, 1.7182819146385383e-09),
    (0.6321211909491165, -1.7182818283092999e-06),
]


@pytest.mark.parametrize("method", ["ppf", "isf"])
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gumbel_inverses_keep_relative_digits_where_the_quantile_crosses_zero(regime: Regime, method: Method) -> None:
    """`-ln(-ln q)` near `q = 1/e` takes the `ln` of a number within an ulp of `1` and keeps no relative digits (`9e-2`
    off at `q = 1/e - 1 ulp`); reading `z` off `e q - 1` keeps them to an ulp or two."""
    cases = _GUMBEL_PPF_NEAR_ZERO if method == "ppf" else _GUMBEL_ISF_NEAR_ZERO
    dist = _spelled(Gumbel, regime, 0.0, 1.0)
    got = pl.DataFrame({"q": [q for q, _ in cases]}).select(r=getattr(dist, method)("q"))["r"].to_list()
    assert got == pytest.approx([want for _, want in cases], rel=1e-15, abs=0.0)


# --------------------------------------------------------------------------------------------------
# Pareto: a point just above `scale`, where `ln(x / scale)` has few digits left, and the regimes past
# where the survival mass, a single `exp`, the literal power, the excess `(x - scale) / scale` or the
# leading `shape / x` leaves `float64`. The oracles spell `pareto.rs`'s `ln_1p((x - scale) / scale)`
# through `math`.
# --------------------------------------------------------------------------------------------------

_PARETO_NEAR_SCALE = [(3.0, 0.5), (7.5, 3.0), (1e5, 50.0)]


@pytest.mark.parametrize(("scale", "shape"), _PARETO_NEAR_SCALE, ids=str)
@pytest.mark.parametrize("eps", [1e-8, 1e-12, 1e-14], ids=lambda e: f"eps={e}")
def test_pareto_cumulative_methods_keep_relative_precision_just_above_the_scale(
    scale: float, shape: float, eps: float
) -> None:
    """`cdf(scale (1 + eps))` is `shape eps` to first order and holds `1e-14` relative down to `eps = 1e-14`.

    The literal `1 - (scale / x) ** shape` rounds the ratio to `1 - eps` plus a few ulps of `1` before
    the power: `1.3e-8` relative at `eps = 1e-8` and `1.5e-2` at `1e-14` against a 50-digit reference.
    """
    dist = Pareto(scale=scale, shape=shape)
    x = scale * (1.0 + eps)
    t = math.log1p((x - scale) / scale)
    got = pl.DataFrame({"x": [x]}).select(
        cdf=dist.cdf("x"), log_cdf=dist.log_cdf("x"), sf=dist.sf("x"), log_sf=dist.log_sf("x")
    )
    assert got["cdf"].item() == pytest.approx(-math.expm1(-shape * t), rel=1e-14, abs=0.0)
    assert got["log_cdf"].item() == pytest.approx(math.log(-math.expm1(-shape * t)), rel=1e-14, abs=0.0)
    assert got["sf"].item() == pytest.approx(math.exp(-shape * t), rel=1e-14, abs=0.0)
    assert got["log_sf"].item() == pytest.approx(-shape * t, rel=1e-14, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_pareto_log_tails_survive_the_survival_mass_underflowing(regime: Regime) -> None:
    """`Pareto(1, 100).log_sf(1e4)` is `-921.03` where `sf` is `1e-400`, below the smallest subnormal.

    `log_sf` is `-shape ln(x / scale)` exactly, with no linear value to underflow. `log_cdf` on the
    same row is `ln_1p(-sf)`, which rounds to `0` because the true `-1e-400` does.
    """
    dist = _spelled(Pareto, regime, 1.0, 100.0)
    frame = pl.DataFrame({"x": [1e4] * 4})
    got = frame.select(sf=dist.sf("x"), log_sf=dist.log_sf("x"), cdf=dist.cdf("x"), log_cdf=dist.log_cdf("x"))
    assert got["sf"][0] == 0.0
    assert got["log_sf"][0] == pytest.approx(-100.0 * math.log(1e4), rel=1e-15)
    assert got["cdf"][0] == 1.0
    assert got["log_cdf"][0] == 0.0


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_pareto_inverses_survive_an_exponent_a_single_exp_cannot_hold(regime: Regime) -> None:
    """`Pareto(1e-300, 1).isf(1e-310)` is `1e10`: `exp(713.8)` alone is `inf`, `scale exp(t / 2) exp(t / 2)` is not.

    Both inverses are `scale exp(t)` with `t` the exponential quantile, which passes `709.8` long
    before the answer under a small `scale` leaves `float64`.
    """
    dist = _spelled(Pareto, regime, 1e-300, 1.0)
    got = pl.DataFrame({"q": [1e-310] * 4}).select(isf=dist.isf("q"))
    assert got["isf"][0] == pytest.approx(1e10, rel=1e-12, abs=0.0)

    dist = _spelled(Pareto, regime, 1e-300, 0.05)
    q = 1.0 - 1e-16
    t = -math.log1p(-q) / 0.05
    got = pl.DataFrame({"q": [q] * 4}).select(ppf=dist.ppf("q"))
    assert got["ppf"][0] == pytest.approx(math.exp(t + math.log(1e-300)), rel=1e-12, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_pareto_density_survives_a_subnormal_survival_factor(regime: Regime) -> None:
    """`Pareto(1e-16, 100).pdf(x)` where `(scale / x) ** shape = e^-740` is an ordinary `2.6e-307`.

    A single `exp(-740)` is a subnormal with two digits left, and `shape / x` cannot restore what it
    dropped; the two half exponents never leave the normal range. The literal power answers `NaN`:
    `scale ** shape` and `x ** (shape + 1)` are both `0`.
    """
    scale, shape = 1e-16, 100.0
    x = scale * math.exp(7.4)
    dist = _spelled(Pareto, regime, scale, shape)
    got = pl.DataFrame({"x": [x] * 4}).select(pdf=dist.pdf("x"), log_pdf=dist.log_pdf("x"))
    log_pdf = math.log(shape) - math.log(x) - shape * math.log1p((x - scale) / scale)
    assert got["log_pdf"][0] == pytest.approx(log_pdf, rel=1e-14)
    assert got["pdf"][0] == pytest.approx(math.exp(log_pdf), rel=1e-12, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_pareto_median_survives_an_exponent_a_single_exp_cannot_hold(regime: Regime) -> None:
    """`Pareto(1e-300, 7e-4).median()` is `1.1e130`, where `scale * exp(ln(2) / shape)` alone is `+inf`.

    `median` is the base class' `ppf(0.5)`, so it inherits that inverse's split exponent rather than
    spelling the closed form a second time in Polars arithmetic.
    """
    scale, shape = 1e-300, 7e-4
    got = pl.DataFrame({"_": range(4)}).select(median=_spelled(Pareto, regime, scale, shape).median())
    want = math.exp(math.log(2.0) / shape + math.log(scale))
    assert got["median"][0] == pytest.approx(want, rel=1e-12, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_pareto_density_survives_a_shape_over_scale_ratio_past_float64(regime: Regime) -> None:
    """`Pareto(1e-300, 1e10).pdf(scale (1 + 1e-9))` is `4.5e305`, where the leading `shape / x` is `+inf`.

    The survival factor is applied to `shape` before the division, and it never exceeds `1` on the
    support, so the intermediate stays inside `float64` wherever the density itself does.
    """
    scale, shape = 1e-300, 1e10
    x = scale * (1.0 + 1e-9)
    dist = _spelled(Pareto, regime, scale, shape)
    got = pl.DataFrame({"x": [x] * 4}).select(pdf=dist.pdf("x"), log_pdf=dist.log_pdf("x"))
    log_pdf = math.log(shape) - math.log(x) - shape * math.log1p((x - scale) / scale)
    assert got["log_pdf"][0] == pytest.approx(log_pdf, rel=1e-14)
    assert got["pdf"][0] == pytest.approx(math.exp(log_pdf), rel=1e-12, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_pareto_log_ratio_falls_back_to_a_difference_of_logs_when_the_excess_overflows(regime: Regime) -> None:
    """`Pareto(1e-300, 1).log_sf(1e10)` is `-713.8`: `(x - scale) / scale` is `+inf`, `ln(x) - ln(scale)` is not.

    Without the fallback `ln_1p(+inf)` would carry `+inf` into every method, so `log_sf` would be
    `-inf` and the density `0` where both are ordinary.
    """
    scale, shape = 1e-300, 1.0
    t = math.log(1e10) - math.log(scale)
    dist = _spelled(Pareto, regime, scale, shape)
    got = pl.DataFrame({"x": [1e10] * 4}).select(
        log_sf=dist.log_sf("x"), log_pdf=dist.log_pdf("x"), sf=dist.sf("x"), cdf=dist.cdf("x")
    )
    assert got["log_sf"][0] == pytest.approx(-shape * t, rel=1e-15, abs=0.0)
    assert got["log_pdf"][0] == pytest.approx(math.log(shape) - math.log(1e10) - shape * t, rel=1e-15, abs=0.0)
    assert got["sf"][0] > 0.0
    assert got["cdf"][0] == 1.0


# --------------------------------------------------------------------------------------------------
# Weibull: a point beside `scale` at a large shape, where the power magnifies the ratio's rounding;
# the regimes where the survival mass, a single `exp`, or the power leaves `float64`; the density at
# the origin; and the variance at a large shape, where the two gammas cancel.
# --------------------------------------------------------------------------------------------------

_WEIBULL_LARGE_SHAPE = [(1e4, 3.0), (1e6, 0.7), (1e8, 3.0)]


@pytest.mark.parametrize(("shape", "scale"), _WEIBULL_LARGE_SHAPE, ids=str)
@pytest.mark.parametrize("eps", [1e-9, 1e-12, 1e-14], ids=lambda e: f"eps={e}")
def test_weibull_cumulative_methods_keep_relative_precision_beside_the_scale(
    shape: float, scale: float, eps: float
) -> None:
    """`sf(scale (1 + eps))` is `exp(-exp(shape log1p(eps)))` and holds `1e-13` relative at `shape = 1e8`.

    The literal `(x / scale) ** shape` rounds the ratio before the power, which the exponent
    magnifies into `shape * 1.1e-16` relative: `1.1e-8` at `shape = 1e8`.
    """
    dist = Weibull(shape=shape, scale=scale)
    x = scale * (1.0 + eps)
    t = math.exp(shape * math.log1p((x - scale) / scale))
    got = pl.DataFrame({"x": [x]}).select(
        cdf=dist.cdf("x"), log_cdf=dist.log_cdf("x"), sf=dist.sf("x"), log_sf=dist.log_sf("x")
    )
    assert got["cdf"].item() == pytest.approx(-math.expm1(-t), rel=1e-13, abs=0.0)
    assert got["log_cdf"].item() == pytest.approx(math.log(-math.expm1(-t)), rel=1e-13, abs=0.0)
    assert got["sf"].item() == pytest.approx(math.exp(-t), rel=1e-13, abs=0.0)
    assert got["log_sf"].item() == pytest.approx(-t, rel=1e-13, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_weibull_log_tails_survive_the_survival_mass_underflowing(regime: Regime) -> None:
    """`Weibull(2, 1).log_sf(30)` is `-900` where `sf` is `e ** -900`, below the smallest subnormal.

    `log_sf` is the power itself, with no linear value to underflow. `log_cdf` on the same row is
    `ln_1p(-sf)`, which rounds to `0` because the true `-e ** -900` does.
    """
    dist = _spelled(Weibull, regime, 2.0, 1.0)
    frame = pl.DataFrame({"x": [30.0] * 4})
    got = frame.select(sf=dist.sf("x"), log_sf=dist.log_sf("x"), cdf=dist.cdf("x"), log_cdf=dist.log_cdf("x"))
    assert got["sf"][0] == 0.0
    assert got["log_sf"][0] == pytest.approx(-900.0, rel=1e-15)
    assert got["cdf"][0] == 1.0
    assert got["log_cdf"][0] == 0.0


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_weibull_log_cdf_survives_the_power_underflowing(regime: Regime) -> None:
    """`Weibull(100, 1e-5).log_cdf(1e-9)` is `100 ln(1e-4) = -921.03` where the power, and so `cdf`, is `1e-400`.

    Below `t = 2^-53` the log of the cdf is the log of the power to the last bit, and the power is
    never formed; `ln(-expm1(-t))` would be `ln(0) = -inf` from `t ~ 1e-308` down.
    """
    dist = _spelled(Weibull, regime, 100.0, 1e-5)
    got = pl.DataFrame({"x": [1e-9] * 4}).select(cdf=dist.cdf("x"), log_cdf=dist.log_cdf("x"), sf=dist.sf("x"))
    assert got["cdf"][0] == 0.0
    assert got["log_cdf"][0] == pytest.approx(100.0 * math.log(1e-4), rel=1e-15)
    assert got["sf"][0] == 1.0


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_weibull_inverses_survive_an_exponent_a_single_exp_cannot_hold(regime: Regime) -> None:
    """`Weibull(0.004, 1e-300).isf(1e-10)` is `3.6e40`, where `(-ln q) ** 250` alone is `inf`.

    Both inverses are `scale exp(ln(t) / shape)` with `t` the unit exponential quantile, and at a
    small `shape` that exponent passes `709.8` long before the answer under a small `scale` leaves
    `float64`. Oracle: `mpmath` at 50 digits.
    """
    dist = _spelled(Weibull, regime, 0.004, 1e-300)
    got = pl.DataFrame({"q": [1e-10] * 4}).select(isf=dist.isf("q"), ppf=dist.ppf(1.0 - pl.col("q")))
    assert got["isf"][0] == pytest.approx(3.5803227233069835e40, rel=1e-12, abs=0.0)
    assert math.isfinite(got["ppf"][0])


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_weibull_density_survives_a_subnormal_power(regime: Regime) -> None:
    """`Weibull(2, 1).pdf(1e-160)` is `2e-160`, where the power `x ** 2 = 1e-320` is a subnormal with four digits left.

    With the power's log folded into the exponent the subnormal `t` only enters as `exp(-t) = 1`;
    formed as `shape t exp(-t) / x` it would carry the subnormal's missing digits into an ordinary
    case. The exponent route costs `|(shape - 1) ln(x / scale)| * 1.1e-16` relative, `4e-14` here.
    """
    dist = _spelled(Weibull, regime, 2.0, 1.0)
    got = pl.DataFrame({"x": [1e-160] * 4}).select(pdf=dist.pdf("x"), log_pdf=dist.log_pdf("x"))
    assert got["pdf"][0] == pytest.approx(2e-160, rel=1e-13, abs=0.0)
    assert got["log_pdf"][0] == pytest.approx(math.log(2.0) + math.log(1e-160), rel=1e-15)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("shape", "pdf", "log_pdf"),
    [(0.5, math.inf, math.inf), (1.0, 0.25, math.log(0.25)), (1.5, 0.0, -math.inf)],
    ids=["shape<1", "shape=1", "shape>1"],
)
def test_weibull_density_at_the_origin_follows_the_shape(
    regime: Regime, shape: float, pdf: float, log_pdf: float
) -> None:
    """`pdf(0)` is infinite below `shape = 1`, `1 / scale` at it and `0` above it, as `scipy.stats.weibull_min`.

    The origin is the one point where `(shape - 1) ln(x / scale)` is `0 * -inf`, so it is answered
    before the formula runs.
    """
    dist = _spelled(Weibull, regime, shape, 4.0)
    got = pl.DataFrame({"x": [0.0] * 4}).select(pdf=dist.pdf("x"), log_pdf=dist.log_pdf("x"))
    assert got["pdf"][0] == pdf
    assert got["log_pdf"][0] == pytest.approx(log_pdf, rel=1e-15)


# `mpmath` at 50 digits; the literal difference of gammas in `float64` is `1e-7` relative off at
# `shape = 1e4`, `12%` at `1e7` and `3.7x` at `1e8`.
_WEIBULL_UNIT_VARIANCE = [
    (100.0, 0.00016030491620026111),
    (1e4, 1.6445038762822376e-08),
    (1e6, 1.6449297637827162e-12),
    (1e8, 1.6449340238174553e-16),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "unit_variance"), _WEIBULL_UNIT_VARIANCE, ids=lambda v: f"{v:.0e}")
def test_weibull_variance_keeps_its_digits_at_a_large_shape(regime: Regime, shape: float, unit_variance: float) -> None:
    """`Weibull(shape, 3).variance()` holds `1e-13` relative up to `shape = 1e8`.

    Both gammas tend to `1` and their difference to `pi ** 2 / (6 shape ** 2)`, so the literal
    subtraction loses `2 log10(shape)` digits; the log-gamma ratio is a series in `1 / shape` there.
    """
    dist = _spelled(Weibull, regime, shape, 3.0)
    got = pl.DataFrame({"_": range(4)}).select(variance=dist.variance(), std=dist.std())
    assert got["variance"][0] == pytest.approx(9.0 * unit_variance, rel=1e-13, abs=0.0)
    assert got["std"][0] == pytest.approx(3.0 * math.sqrt(unit_variance), rel=1e-13, abs=0.0)


# `mpmath` at 50 digits. `Gamma(1 + 1 / shape)` leaves `float64` at `shape ~ 5.9e-3` and
# `exp(ln Gamma(1 + 2 / shape) / 2)` at `shape ~ 3.3e-3`, both far above the `shape` where the moment
# itself does; a small enough `scale` is what keeps the product ordinary.
_WEIBULL_SMALL_SHAPE = [
    (0.004, 1e-300, 3.2328562609090149e192, 1.1045980381980728e267),
    (0.006, 1e-200, 2.7286180109907209e99, 8.4663490529360535e148),
    (0.01, 1e-40, 9.332621544394325e117, 2.8083053027845334e147),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "scale", "mean", "std"), _WEIBULL_SMALL_SHAPE, ids=lambda v: f"{v:.0e}")
def test_weibull_gamma_moments_survive_a_shape_a_single_gamma_cannot_hold(
    regime: Regime, shape: float, scale: float, mean: float, std: float
) -> None:
    """`Weibull(0.004, 1e-300).mean()` is `3.23e192`, where `Gamma(251)` alone is `inf`.

    Both moments are `scale exp(t)` with `t` a log-gamma, so they saturate where the answer does
    rather than where the gamma function does, as `ppf` and `isf` do on the same parameterisation.
    At `1e-12` rather than the `1e-13` of the ordinary range: `exp` carries `|t| * 1.1e-16` relative,
    and `t` reaches `364` here, which is the price of the range.
    """
    dist = _spelled(Weibull, regime, shape, scale)
    got = pl.DataFrame({"_": range(4)}).select(mean=dist.mean(), std=dist.std())
    assert got["mean"][0] == pytest.approx(mean, rel=1e-12, abs=0.0)
    assert got["std"][0] == pytest.approx(std, rel=1e-12, abs=0.0)


# `mpmath` at 50 digits, straddling the `a = 1 / shape < 0.125` crossover at `shape = 8` where
# `variance` swaps the difference of log-gammas for its own series.
_WEIBULL_ACROSS_SERIES_CROSSOVER = [
    (7.9, 0.17966693964636126),
    (8.0, 0.17570847901744918),
    (8.1, 0.17188098654015858),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "variance"), _WEIBULL_ACROSS_SERIES_CROSSOVER, ids=lambda v: f"{v:.2f}")
def test_weibull_variance_agrees_across_the_series_crossover(regime: Regime, shape: float, variance: float) -> None:
    """Both branches of the log-gamma ratio hold `1e-13` at `shape = 8`, so the seam has no step.

    `shape = 8` and below take the difference of log-gammas, which the cancellation leaves `5.3e-14`
    off here; `8.1` and above take the series, at `1.5e-15`. The crossover sits where the direct form
    still carries the digits the series keeps, and moving it down would widen that gap.
    """
    dist = _spelled(Weibull, regime, shape, 3.0)
    got = pl.DataFrame({"_": range(4)}).select(variance=dist.variance(), std=dist.std())
    assert got["variance"][0] == pytest.approx(variance, rel=1e-13, abs=0.0)
    assert got["std"][0] == pytest.approx(math.sqrt(variance), rel=1e-13, abs=0.0)


# --------------------------------------------------------------------------------------------------
# Gamma: the regularized incomplete gamma at the shapes where its textbook prefactor cancels (large)
# or its complement does (small), in the tails past `float64` range, and the entropy at a large shape.
# Every expected value is `mpmath` at 50 digits.
# --------------------------------------------------------------------------------------------------

# `(shape, x, cdf, sf)` five standard deviations either side of the mean. The textbook prefactor
# `shape ln t - t - ln Gamma(shape)` rounds terms of order `shape ln shape` that cancel to `ln(shape) / 2`,
# `1e-7` relative at `shape = 1e8`.
_GAMMA_LARGE_SHAPE = [
    (1e6, 995000.0, 2.7495803592700708e-7, 0.99999972504196407),
    (1e6, 1005000.0, 0.99999970125098599, 2.9874901401146349e-7),
    (1e8, 99950000.0, 2.8546421399586261e-7, 0.999999714535786),
    (1e8, 100050000.0, 0.99999971215703131, 2.8784296868527811e-7),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "x", "cdf", "sf"), _GAMMA_LARGE_SHAPE, ids=lambda v: f"{v:.6g}")
def test_gamma_cumulative_methods_keep_their_digits_at_a_large_shape(
    regime: Regime, shape: float, x: float, cdf: float, sf: float
) -> None:
    """Five standard deviations from the mean, `cdf` and `sf` hold `1e-13` relative up to `shape = 1e8`.

    From `shape = 10` the prefactor is `shape (ln(t / shape) - t / shape + 1)` less Stirling's remainder,
    with the bracket read off `(t - shape) / shape`, so no term of order `shape ln shape` is rounded.
    """
    dist = _spelled(Gamma, regime, shape, 1.0)
    got = pl.DataFrame({"x": [x] * 4}).select(cdf=dist.cdf("x"), sf=dist.sf("x"), log_cdf=dist.log_cdf("x"))
    assert got["cdf"][0] == pytest.approx(cdf, rel=1e-13, abs=0.0)
    assert got["sf"][0] == pytest.approx(sf, rel=1e-13, abs=0.0)
    assert got["log_cdf"][0] == pytest.approx(math.log1p(-sf) if sf < cdf else math.log(cdf), rel=1e-13, abs=0.0)


# `(shape, x, sf, log_sf)`: `1 - P` would carry `P`'s `1.1e-16` absolute into an upper tail of `1e-8` and below.
_GAMMA_SMALL_SHAPE = [
    (1e-8, 0.5, 5.5977359770995871e-9, -19.000903610756109),
    (1e-6, 1e-3, 6.33152014144515e-6, -11.969970201911767),
    (1e-8, 3.0, 1.3048381341654404e-10, -22.75977193198106),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "x", "sf", "log_sf"), _GAMMA_SMALL_SHAPE, ids=lambda v: f"{v:.3g}")
def test_gamma_upper_tail_keeps_its_digits_at_a_small_shape(
    regime: Regime, shape: float, x: float, sf: float, log_sf: float
) -> None:
    """At a small shape nearly all the mass sits at `0`, so `sf` is the small tail at every ordinary point.

    Below `x = 1.1` it is DLMF 8.7.3, whose leading `1 - x ** shape / Gamma(1 + shape)` is `-expm1` of a
    log formed from `ln Gamma(1 + shape)`'s own Taylor series: statrs' `ln_gamma(1.0 + shape)` rounds
    `1 + shape` first, which alone is `5e-8` relative on the tail at `shape = 1e-8`.
    """
    dist = _spelled(Gamma, regime, shape, 1.0)
    got = pl.DataFrame({"x": [x] * 4}).select(sf=dist.sf("x"), log_sf=dist.log_sf("x"))
    assert got["sf"][0] == pytest.approx(sf, rel=1e-14, abs=0.0)
    assert got["log_sf"][0] == pytest.approx(log_sf, rel=1e-14, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("shape", "rate", "x", "log_sf"),
    [(2.5, 1.0, 1e3, -989.92155032737345), (0.3, 4.0, 5e2, -2006.4167794805587), (1e4, 1.0, 2e4, -3074.0525113731376)],
    ids=["shape=2.5", "shape=0.3", "shape=1e4"],
)
def test_gamma_log_sf_survives_the_survival_mass_underflowing(
    regime: Regime, shape: float, rate: float, x: float, log_sf: float
) -> None:
    """`log_sf` is the log prefactor plus the log of the continued fraction, finite where `sf` is `e ** -3074`.

    `cdf` on the same row is exactly `1`: its complement's `-expm1` would be `0 * inf` past `|ln sf| ~ 1420`,
    so a small enough tail is subtracted from `1` directly.
    """
    dist = _spelled(Gamma, regime, shape, rate)
    got = pl.DataFrame({"x": [x] * 4}).select(
        sf=dist.sf("x"), log_sf=dist.log_sf("x"), cdf=dist.cdf("x"), log_cdf=dist.log_cdf("x")
    )
    assert got["sf"][0] == 0.0
    assert got["log_sf"][0] == pytest.approx(log_sf, rel=1e-14, abs=0.0)
    assert got["cdf"][0] == 1.0
    assert got["log_cdf"][0] == 0.0


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("shape", "rate", "x", "log_cdf"),
    [
        (2.5, 1.0, 1e-200, -1152.4935200993699),
        (50.0, 1.0, 1e-3, -493.8665112928519),
        (1e4, 1.0, 5e3, -1936.3029753315976),
    ],
    ids=["shape=2.5", "shape=50", "shape=1e4"],
)
def test_gamma_log_cdf_survives_the_lower_mass_underflowing(
    regime: Regime, shape: float, rate: float, x: float, log_cdf: float
) -> None:
    """`log_cdf` is the log prefactor plus the log of the series, finite where `cdf` is `e ** -1936`."""
    dist = _spelled(Gamma, regime, shape, rate)
    got = pl.DataFrame({"x": [x] * 4}).select(log_cdf=dist.log_cdf("x"), sf=dist.sf("x"))
    assert got["log_cdf"][0] == pytest.approx(log_cdf, rel=1e-14, abs=0.0)
    assert got["sf"][0] == 1.0


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gamma_log_cdf_keeps_a_point_whose_scaled_value_underflows(regime: Regime) -> None:
    """`Gamma(2, 0.3).log_cdf(1e-320)` is `2 ln(0.3e-320) - ln 2`, though `rate x` rounds to a subnormal.

    Below the normal range the point's log is `ln rate + ln x`, not `ln(rate x)`: the subnormal product has
    lost enough digits to move its log by `4.5e-7` relative. `pdf` on the same row is `rate ** 2 x` to one
    subnormal ulp.
    """
    x, rate = 1e-320, 0.3
    dist = _spelled(Gamma, regime, 2.0, rate)
    got = pl.DataFrame({"x": [x] * 4}).select(log_cdf=dist.log_cdf("x"), pdf=dist.pdf("x"))
    expected = 2.0 * (math.log(rate) + math.log(x)) - math.log(2.0)
    assert got["log_cdf"][0] == pytest.approx(expected, rel=1e-15, abs=0.0)
    assert got["pdf"][0] == pytest.approx(rate**2 * x, rel=0.0, abs=5e-324)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("shape", "x", "sf"), [(2.5, 715.0, 4.3468944051673152e-307), (0.5, 730.0, 1.9252843911342151e-319)], ids=str
)
def test_gamma_sf_answers_below_the_exp_underflow_threshold(regime: Regime, shape: float, x: float, sf: float) -> None:
    """`sf` stays nonzero down to the smallest subnormal, past the `e ** -709.78` where statrs returns `0`.

    A linear tail is the `exp` of its log, so its relative error is the log's absolute error: `1.3e-13` at
    `e ** -705`. The subnormal row holds to two of its ulps, all the precision a `1.9e-319` has.
    """
    dist = _spelled(Gamma, regime, shape, 1.0)
    got = pl.DataFrame({"x": [x] * 4}).select(sf=dist.sf("x"))
    assert got["sf"][0] == pytest.approx(sf, rel=1e-12, abs=2 * 5e-324)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gamma_density_survives_a_power_leaving_float64(regime: Regime) -> None:
    """`Gamma(80, 1e-5).pdf(8e6)` is `4.46e-7`, where `rate ** shape` alone is `1e-400`.

    The density is the exponential of its log, so no single factor of
    `rate ** shape x ** (shape - 1) e ** (-rate x) / Gamma(shape)` is ever formed; statrs forms them
    and returns `NaN` here.
    """
    dist = _spelled(Gamma, regime, 80.0, 1e-5)
    got = pl.DataFrame({"x": [8e6] * 4}).select(pdf=dist.pdf("x"))
    assert got["pdf"][0] == pytest.approx(4.4556665770350952e-7, rel=1e-14, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("shape", "pdf", "log_pdf"),
    [(0.5, math.inf, math.inf), (1.0, 4.0, math.log(4.0)), (1.5, 0.0, -math.inf)],
    ids=["shape<1", "shape=1", "shape>1"],
)
def test_gamma_density_at_the_origin_follows_the_shape(
    regime: Regime, shape: float, pdf: float, log_pdf: float
) -> None:
    """`pdf(0)` is infinite below `shape = 1`, `rate` at it and `0` above it, as `scipy.stats.gamma`."""
    dist = _spelled(Gamma, regime, shape, 4.0)
    got = pl.DataFrame({"x": [0.0] * 4}).select(pdf=dist.pdf("x"), log_pdf=dist.log_pdf("x"))
    assert got["pdf"][0] == pdf
    assert got["log_pdf"][0] == pytest.approx(log_pdf, rel=1e-15)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_gamma_log_pdf_keeps_the_linear_term_at_unit_shape(regime: Regime) -> None:
    """`Gamma(1, 1).log_pdf(1e-79)` is `-1e-79`: at `shape = 1` the log density is `-t` and nothing else.

    `ln Gamma(shape)` is `0` exactly there, and the `(shape - 1) ln t` term vanishes rather than
    cancelling a `shape ln t`, which would round the `-t` away.
    """
    x = 1e-79
    dist = _spelled(Gamma, regime, 1.0, 1.0)
    got = pl.DataFrame({"x": [x] * 4}).select(log_pdf=dist.log_pdf("x"))
    assert got["log_pdf"][0] == -x


# `(shape, rate, x, log_pdf, pdf)` at and just off `rate x = shape`, and one point in the bulk, below `shape = 0.2`.
_GAMMA_SMALL_SHAPE_DENSITY = [
    (1e-8, 1.0, 1e-8, -1.8843465087275504e-07, 0.9999998115653669),
    (1e-8, 1.0, 9.99999999e-09, -1.8743465088847987e-07, 0.99999981256536668),
    (1e-3, 2.0, 5e-4, 0.6858158188792466, 1.9853908943923007),
    (0.1, 1.0, 3.0, -6.241463711535505, 0.0019470035845404411),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "rate", "x", "log_pdf", "pdf"), _GAMMA_SMALL_SHAPE_DENSITY, ids=lambda v: f"{v:.3g}")
def test_gamma_log_pdf_keeps_its_digits_at_a_small_shape(
    regime: Regime, shape: float, rate: float, x: float, log_pdf: float, pdf: float
) -> None:
    """`Gamma(1e-8, 1).log_pdf(1e-8)` is `-1.88e-7`, where `ln Gamma(shape)` and `-ln t` are both `18.4`.

    Below `shape = 0.2` the pair is read as `ln(shape / t)`, from the exact difference `shape - t` near
    `t = shape`: written term by term the two cancel to `2e-8` relative here, and a rounded `shape / t`
    alone leaves `5e-10` at `x = 9.99999999e-9`.
    """
    dist = _spelled(Gamma, regime, shape, rate)
    got = pl.DataFrame({"x": [x] * 4}).select(log_pdf=dist.log_pdf("x"), pdf=dist.pdf("x"))
    assert got["log_pdf"][0] == pytest.approx(log_pdf, rel=1e-14, abs=0.0)
    assert got["pdf"][0] == pytest.approx(pdf, rel=1e-15, abs=0.0)


# `(shape, rate, q, isf)`: the survival targets `ppf(1 - q)` cannot express at all, and one at a small shape.
_GAMMA_DEEP_ISF = [
    (2.0, 1.5, 1e-300, 464.88280758623506),
    (0.05, 1.0, 1e-300, 681.60702731455832),
    (100.0, 0.5, 1e-200, 1515.9084648225578),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "rate", "q", "isf"), _GAMMA_DEEP_ISF, ids=lambda v: f"{v:.3g}")
def test_gamma_isf_resolves_a_survival_target_below_the_complement_floor(
    regime: Regime, shape: float, rate: float, q: float, isf: float
) -> None:
    """`isf(1e-300)` solves `ln Q(shape, t) = ln q` itself, where `1 - q` is exactly `1`."""
    dist = _spelled(Gamma, regime, shape, rate)
    got = pl.DataFrame({"q": [q] * 4}).select(isf=dist.isf("q"))
    assert got["isf"][0] == pytest.approx(isf, rel=1e-13, abs=0.0)


# `(shape, rate, q, ppf)`: the left tail, where the quantile is `(q Gamma(shape + 1)) ** (1 / shape) / rate`
# to leading order and a linear-scale Newton iteration on the cdf stalls on the vanishing density.
_GAMMA_DEEP_PPF = [
    (2.0, 1.5, 1e-300, 9.4280904158206338e-151),
    (1e-3, 1.0, 0.5, 5.2442064082779784e-302),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "rate", "q", "ppf"), _GAMMA_DEEP_PPF, ids=lambda v: f"{v:.3g}")
def test_gamma_ppf_keeps_relative_precision_in_the_left_tail(
    regime: Regime, shape: float, rate: float, q: float, ppf: float
) -> None:
    """The inverse iterates on `ln t`, so a quantile of `5e-302` keeps relative precision.

    `1e-13` rather than tighter: the log-scale solve carries `|ln t| * 1.1e-16` relative, `7.7e-14` at
    `t = 5e-302`.
    """
    dist = _spelled(Gamma, regime, shape, rate)
    got = pl.DataFrame({"q": [q] * 4}).select(ppf=dist.ppf("q"))
    assert got["ppf"][0] == pytest.approx(ppf, rel=1e-13, abs=0.0)


# `(shape, entropy)` at `rate = 2.5`, straddling the switch to the asymptotic series at `shape = 30`.
_GAMMA_ENTROPY = [
    (29.9, 2.1903351514886984),
    (29.999, 2.1920253438735657),
    (30.0, 2.1920423874136325),
    (30.1, 2.1937438146103469),
    (1e4, 5.1077846531519313),
    (1e8, 9.7129881699733671),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "entropy"), _GAMMA_ENTROPY, ids=lambda v: f"{v:.4g}")
def test_gamma_entropy_keeps_its_digits_at_a_large_shape(regime: Regime, shape: float, entropy: float) -> None:
    """`Gamma(1e8, 2.5).entropy()` holds `1e-13` relative, where statrs' closed form is `2.3e-8` off.

    `shape + ln Gamma(shape) + (1 - shape) psi(shape)` cancels terms of order `shape ln shape` down to
    `ln(shape) / 2`; from `shape = 30` the entropy is its asymptotic series, and below it the closed form
    holds `1e-13`.
    """
    dist = _spelled(Gamma, regime, shape, 2.5)
    got = pl.DataFrame({"_": range(4)}).select(entropy=dist.entropy())
    assert got["entropy"][0] == pytest.approx(entropy, rel=1e-13, abs=0.0)


def test_gamma_holds_the_bulk_at_a_shape_past_any_series_budget() -> None:
    """At `shape = 2e12` the bulk is Temme's expansion, where the series would need `~1.3e7` terms.

    `P(shape, shape) = 1/2 + 1 / (3 sqrt(2 pi shape))` and the median is `shape - 1/3 + 8 / (405 shape)`,
    both to `O(shape ** -3/2)`: the median holds `5e-16` relative, inside the `|ln t| * 1.1e-16` the log-scale
    inverse carries.
    """
    shape = 2e12
    dist = Gamma(shape=shape, rate=1.0)
    got = pl.DataFrame({"x": [shape]}).select(cdf=dist.cdf("x"), median=dist.median())
    assert got["cdf"][0] == pytest.approx(0.5 + 1.0 / (3.0 * math.sqrt(2.0 * math.pi * shape)), rel=1e-14, abs=0.0)
    assert got["median"][0] == pytest.approx(shape - 1.0 / 3.0 + 8.0 / (405.0 * shape), rel=1e-15, abs=0.0)


# `(seam, shape, x, log_cdf, log_sf)` on both sides of every switch between the incomplete gamma's regions,
# at `rate = 1` so `t = x`: Cephes' split at `t = 0.5`, `t = 1.1` and `shape ln t = -0.4`, the Stirling
# prefactor from `shape = 10`, Temme's expansion from `shape = 100` and inside `0.3 shape` of the mean, and
# its `erfcx` switching from a Taylor polynomial to a continued fraction at `w = 2`.
_GAMMA_SEAMS = [
    ("t=0.5", 0.56, 0.49999999999999994, -0.43979002563659664, -1.0333068734729631),
    ("t=0.5", 0.56, 0.5, -0.4397900256365966, -1.0333068734729631),
    ("t=0.5", 0.56, 0.5000000000000001, -0.43979002563659647, -1.0333068734729633),
    ("t=1.1", 1.15, 1.0999999999999999, -0.5012941373879154, -0.9307604993385232),
    ("t=1.1", 1.15, 1.1, -0.5012941373879153, -0.9307604993385235),
    ("t=1.1", 1.15, 1.1000000000000003, -0.5012941373879152, -0.9307604993385237),
    ("shape*ln(t)=-0.4", 0.4, 0.3678794411714423, -0.37992156645103786, -1.1517442692242488),
    ("shape*ln(t)=-0.4", 0.4, 0.36787944117144233, -0.3799215664510378, -1.1517442692242488),
    ("shape*ln(t)=-0.4", 0.4, 0.3678794411714424, -0.37992156645103775, -1.151744269224249),
    ("shape=10", 9.999999999999998, 10.0, -0.6123596078537543, -0.7810395684962785),
    ("shape=10", 9.999999999999998, 25.0, -0.0002215011678213132, -8.415193444701625),
    ("shape=10", 10.0, 10.0, -0.6123596078537547, -0.781039568496278),
    ("shape=10", 10.0, 25.0, -0.0002215011678213136, -8.415193444701623),
    ("shape=100", 99.99999999999999, 110.0, -0.17230628158645353, -1.8433980649510182),
    ("shape=100", 100.0, 110.0, -0.17230628158645392, -1.843398064951016),
    ("|t-shape|=0.3*shape", 1000.0, 699.9999999999999, -59.85147851292529, -1.0158583345332718e-26),
    ("|t-shape|=0.3*shape", 1000.0, 700.0, -59.85147851292524, -1.0158583345333217e-26),
    ("|t-shape|=0.3*shape", 1000.0, 700.0000000000001, -59.85147851292519, -1.0158583345333715e-26),
    ("|t-shape|=0.3*shape", 1000.0, 1299.9999999999998, -1.8736155715786546e-18, -40.81866164901851),
    ("|t-shape|=0.3*shape", 1000.0, 1300.0, -1.8736155715785553e-18, -40.818661649018566),
    ("|t-shape|=0.3*shape", 1000.0, 1300.0000000000002, -1.8736155715784555e-18, -40.818661649018615),
    ("erfcx w=2", 1000.0, 1092.1290262434488, -0.0022661064301416566, -6.09082498843765),
    ("erfcx w=2", 1000.0, 1092.129026243449, -0.0022661064301416085, -6.090824988437672),
    ("erfcx w=2", 1000.0, 1092.1290262434493, -0.0022661064301415603, -6.090824988437693),
]

# `(shape, x, log_pdf)` either side of the density's switches at `shape = 0.2` and `shape = 10`.
_GAMMA_DENSITY_SEAMS = [
    (0.19999999999999998, 0.2, -0.43651349248350435),
    (0.2, 0.2, -0.43651349248350424),
    (0.19999999999999998, 1.5, -3.348435908917316),
    (0.2, 1.5, -3.348435908917316),
    (9.999999999999998, 10.0, -2.0785616431350586),
    (10.0, 10.0, -2.0785616431350586),
]

# Below `shape = 10` the prefactor's `ln Gamma(shape + 1)` is statrs', whose `~1e-14` absolute error the logs
# carry: `2.4e-14` relative on `log_cdf` at the mean of `Gamma(9.999999999999998, 1)`, `1.6e-15` at `shape = 10`.
_GAMMA_SEAM_RTOL = 3e-14


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("shape", "x", "log_cdf", "log_sf"), [pytest.param(*row, id=f"{seam}:x={row[1]!r}") for seam, *row in _GAMMA_SEAMS]
)
def test_gamma_tails_hold_on_both_sides_of_every_region_seam(
    regime: Regime, shape: float, x: float, log_cdf: float, log_sf: float
) -> None:
    """Both logs match mpmath at a seam, one ulp below it and one above it, so a branch that breaks shows up here."""
    dist = _spelled(Gamma, regime, shape, 1.0)
    got = pl.DataFrame({"x": [x] * 4}).select(log_cdf=dist.log_cdf("x"), log_sf=dist.log_sf("x"))
    assert got["log_cdf"][0] == pytest.approx(log_cdf, rel=_GAMMA_SEAM_RTOL, abs=0.0)
    assert got["log_sf"][0] == pytest.approx(log_sf, rel=_GAMMA_SEAM_RTOL, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "x", "log_pdf"), _GAMMA_DENSITY_SEAMS, ids=repr)
def test_gamma_log_pdf_holds_on_both_sides_of_its_shape_seams(
    regime: Regime, shape: float, x: float, log_pdf: float
) -> None:
    """`log_pdf` matches mpmath one ulp either side of `shape = 0.2` and `shape = 10`."""
    dist = _spelled(Gamma, regime, shape, 1.0)
    got = pl.DataFrame({"x": [x] * 4}).select(log_pdf=dist.log_pdf("x"))
    assert got["log_pdf"][0] == pytest.approx(log_pdf, rel=_GAMMA_SEAM_RTOL, abs=0.0)


# --------------------------------------------------------------------------------------------------
# Poisson: points too far up the support for any gamma shape, the inverses at the largest rate, and the entropy's two
# forms.
# --------------------------------------------------------------------------------------------------

_POISSON_RATE = 4.5
_POISSON_LOG_MASS_AT_1E300 = 1e300 * (math.log(_POISSON_RATE) - math.log(1e300) + 1.0)
"""Stirling's leading terms of `ln(rate ** k e ** -rate / k!)` at `k = 1e300`; the rest is below `1e-297` of it."""


class _ValueKeyedResults(TypedDict):
    pmf: float
    log_pmf: float
    cdf: float
    log_cdf: float
    sf: float
    log_sf: float


_POISSON_FAR_POINTS: dict[str, _ValueKeyedResults] = {
    "1e300": {
        "pmf": 0.0,
        "log_pmf": _POISSON_LOG_MASS_AT_1E300,
        "cdf": 1.0,
        "log_cdf": 0.0,
        "sf": 0.0,
        "log_sf": _POISSON_LOG_MASS_AT_1E300,
    },
    "1e308": {"pmf": 0.0, "log_pmf": -math.inf, "cdf": 1.0, "log_cdf": 0.0, "sf": 0.0, "log_sf": -math.inf},
    "inf": {"pmf": 0.0, "log_pmf": -math.inf, "cdf": 1.0, "log_cdf": 0.0, "sf": 0.0, "log_sf": -math.inf},
}


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("point", "expected"), _POISSON_FAR_POINTS.items(), ids=list(_POISSON_FAR_POINTS))
def test_poisson_far_points_saturate_without_nan(regime: Regime, point: str, expected: _ValueKeyedResults) -> None:
    """Every value-keyed method answers far up the support.

    At `1e300` the log mass and `log_sf` are a finite `-6.9e302`; at `1e308` they are past `f64` and round to `-inf`;
    `+inf`, which no gamma shape stands for, answers the limit.
    """
    dist = _spelled(Poisson, regime, _POISSON_RATE)
    got = pl.DataFrame({"k": [float(point)] * 4}).select(
        pmf=dist.pmf("k"),
        log_pmf=dist.log_pmf("k"),
        cdf=dist.cdf("k"),
        log_cdf=dist.log_cdf("k"),
        sf=dist.sf("k"),
        log_sf=dist.log_sf("k"),
    )
    assert got.row(0, named=True) == pytest.approx(expected, rel=1e-12)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_poisson_inverses_at_the_largest_rate_are_the_neighbouring_floats(regime: Regime) -> None:
    """Each quantile at `rate = 1e308` is `rate` itself or the float above it.

    A standard deviation there is far below one float spacing, so the answer is the first of the two whose tail has
    reached `q`.
    """
    rate = 1e308
    above = math.nextafter(rate, math.inf)
    dist = _spelled(Poisson, regime, rate)
    got = pl.DataFrame({"q": [0.1, 0.9]}).select(ppf=dist.ppf("q"), isf=dist.isf("q"))
    assert got.to_dict(as_series=False) == {"ppf": [rate, above], "isf": [above, rate]}


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_poisson_entropy_is_finite_at_the_largest_rate(regime: Regime) -> None:
    """`ln(2 pi e rate) / 2` is read as `(ln(2 pi e) + ln(rate)) / 2`: the product itself overflows past `1.05e307`."""
    got = pl.DataFrame({"i": [0] * 4}).select(entropy=_spelled(Poisson, regime, 1e308).entropy())["entropy"][0]
    assert got == pytest.approx(0.5 * (math.log(2.0 * math.pi * math.e) + math.log(1e308)), rel=1e-15)


def test_poisson_entropy_is_continuous_where_the_sum_gives_way_to_the_series() -> None:
    """One ulp below `rate = 100` is the support sum, `100` itself the asymptotic series, truncated `8e-17` there.

    Both sit within `1e-15` of an `mpmath` support sum, so they meet to a few ulps.
    """
    below, at = math.nextafter(100.0, 0.0), 100.0
    got = pl.DataFrame({"rate": [below, at]}).select(entropy=Poisson(pl.col("rate")).entropy())["entropy"]
    assert got[0] == pytest.approx(got[1], rel=2e-15)


# --------------------------------------------------------------------------------------------------
# StudentsT: the far tail past where scipy's inverse leaves it.
# --------------------------------------------------------------------------------------------------

_FAR_TAIL_DOFS = [0.5, 1.0, 3.0, 4.0, 4.5, 30.0]
_FAR_TAIL_Q = 1e-300
_FAR_TAIL_PROBE = f"""
import polars as pl
import polars_stats as ps
for dof in {_FAR_TAIL_DOFS!r}:
    dist = ps.StudentsT(dof=dof)
    print(pl.select(dist.ppf({_FAR_TAIL_Q!r})).item(), pl.select(dist.isf({_FAR_TAIL_Q!r})).item(), flush=True)
"""


def _leading_term_ln_quantile(dof: float, q: float) -> float:
    """`ln|t|` where the far tail's leading term `x^a / (2 a B(a, 1/2))`, `a = dof / 2`, is `q`, with `x ~ dof / t^2`.

    The tail is that term times `1 + O(x)`, and `x < 1e-20` at `q = 1e-300` for every `dof` here.
    """
    a = dof / 2
    ln_a_beta = math.log(a) + math.lgamma(a) + math.lgamma(0.5) - math.lgamma(a + 0.5)
    ln_x = (math.log(2 * q) + ln_a_beta) / a
    return 0.5 * (math.log(dof) - ln_x)


def _leading_term_quantile(dof: float, q: float) -> float:
    ln_t = _leading_term_ln_quantile(dof, q)
    return math.exp(ln_t) if ln_t < math.log(sys.float_info.max) else math.inf


def test_students_t_inverses_answer_at_1e_300(tmp_path: Path) -> None:
    """`ppf(1e-300)` and `isf(1e-300)` return, within `1e-13` of the leading term, `-inf` / `+inf` where it overflows.

    scipy's `t(5).ppf(1e-300)` is `+inf`. In a subprocess with a timeout, so a solver that never returns fails the test
    instead of hanging the suite; run outside the checkout so it imports the installed build.
    """
    proc = subprocess.run(  # noqa: S603
        [sys.executable, "-c", _FAR_TAIL_PROBE], cwd=tmp_path, capture_output=True, text=True, timeout=60, check=False
    )
    assert proc.returncode == 0, proc.stderr[-400:]
    for dof, line in zip(_FAR_TAIL_DOFS, proc.stdout.splitlines(), strict=True):
        ppf, isf = map(float, line.split())
        expected = _leading_term_quantile(dof, _FAR_TAIL_Q)
        assert isf == -ppf, f"dof={dof}: {ppf}, {isf}"
        assert isf == pytest.approx(expected, rel=1e-13), f"dof={dof}: {isf} against {expected}"


def test_students_t_entropy_is_continuous_where_the_digamma_form_gives_way_to_the_series() -> None:
    """Either side of `dof = 20` agrees to the digamma form's own `4.3e-15` cancellation."""
    below, at = math.nextafter(20.0, 0.0), 20.0
    got = pl.DataFrame({"dof": [below, at]}).select(entropy=StudentsT(dof=pl.col("dof")).entropy())["entropy"]
    assert got[0] == pytest.approx(got[1], rel=1e-14)


_FAR_FROM_LN_RATIO = 690.0  # keep in sync with `FAR_FROM_LN_RATIO` in `src/distributions/students_t.rs`


@pytest.mark.parametrize("dof", [0.5, 5.0], ids=lambda dof: f"dof={dof}")
def test_students_t_far_tail_is_continuous_where_it_switches_to_the_leading_term(dof: float) -> None:
    """Across `ln(t^2 / dof) = 690`, `log_pdf` and `log_cdf` move by the power laws `-(dof + 1)` and `-dof` in `ln|t|`.

    The two points sit `2e-6` either side of the switch in `ln(t^2 / dof)`, where both forms are exact to `O(e^-690)`,
    so a jump between them shows as a residual above the `~1e-13` rounding of the logs themselves.
    """
    center = math.sqrt(dof) * math.exp(_FAR_FROM_LN_RATIO / 2)
    ts = [-center * (1 - 1e-6), -center * (1 + 1e-6)]
    dist = StudentsT(dof=dof)
    got = pl.DataFrame({"t": ts}).select(log_pdf=dist.log_pdf(pl.col("t")), log_cdf=dist.log_cdf(pl.col("t")))
    ln_step = math.log1p(1e-6) - math.log1p(-1e-6)
    assert got["log_pdf"][1] - got["log_pdf"][0] == pytest.approx(-(dof + 1) * ln_step, abs=1e-11)
    assert got["log_cdf"][1] - got["log_cdf"][0] == pytest.approx(-dof * ln_step, abs=1e-11)


def test_students_t_quantile_past_the_largest_float_is_rescaled_by_a_tiny_scale() -> None:
    """At `dof = 0.5` the standard quantile at `1e-300` is `e^1380`, past `f64`, yet `1e-300` times it is `~1e299`.

    The allowance is the `~1400` ulps both sides spend exponentiating a logarithm that large.
    """
    dof, scale = 0.5, 1e-300
    got = pl.select(StudentsT(dof=dof, scale=scale).ppf(_FAR_TAIL_Q)).item()
    expected = -math.exp(math.log(scale) + _leading_term_ln_quantile(dof, _FAR_TAIL_Q))
    assert got == pytest.approx(expected, rel=2e-12, abs=0.0)


@pytest.mark.parametrize("dof", [0.5, 3.0, 4.5, 10.0], ids=lambda dof: f"dof={dof}")
def test_students_t_quantile_next_to_the_median_keeps_its_relative_precision(dof: float) -> None:
    """`ppf(q)` at `loc = 0` keeps every digit as `q -> 1/2`, where it is `O(q - 1/2)`.

    Read back through the central mass `I_y(1/2, dof / 2) = |2q - 1|`, `y = t^2 / (dof + t^2)`, which is exact on
    the right and relatively exact on the left for a small `t`; the mass is `O(t)` there, so its relative error is
    the quantile's. The allowance is the `~|ln(1 - 2q)| eps` the log-space solve keeps, `6.4e-15`, plus as much again
    for `Beta.cdf` itself. scipy is no oracle here: `t(3).ppf(0.5 + 1e-15)` is `5.8e-7` relative off.
    """
    offsets = [1e-15, 1e-10, 1e-6, 1e-3, 0.1]
    qs = [q for offset in offsets for q in (0.5 - offset, 0.5 + offset)]
    ts = pl.DataFrame({"q": qs}).select(t=StudentsT(dof=dof).ppf(pl.col("q")))["t"].to_list()
    ys = [t * t / (dof + t * t) for t in ts]
    masses = pl.DataFrame({"y": ys}).select(m=Beta(a=0.5, b=dof / 2).cdf(pl.col("y")))["m"].to_list()
    for q, t, mass in zip(qs, ts, masses, strict=True):
        assert math.copysign(1.0, t) == math.copysign(1.0, q - 0.5), f"q={q}: {t}"
        assert mass == pytest.approx(abs(2 * q - 1), rel=2e-14, abs=0.0), f"q={q}: t={t}"


class _LargeDof(NamedTuple):
    dof: float
    cdf_at_minus_8: float
    cdf_at_minus_5: float
    log_cdf_at_minus_40: float
    ppf_at_1e_10: float


# `mpmath` quadrature of the density at 40 digits.
_STUDENTS_T_LARGE_DOF = [
    _LargeDof(1e17, 6.2209605742718498e-16, 2.8665157187919439e-7, -804.60844201375, -6.3613409024040569),
    _LargeDof(1e18, 6.2209605742717907e-16, 2.8665157187919396e-7, -804.60844201375, -6.3613409024040563),
    _LargeDof(1e20, 6.2209605742717842e-16, 2.8665157187919391e-7, -804.60844201375378, -6.3613409024040562),
    _LargeDof(1e30, 6.2209605742717841e-16, 2.8665157187919391e-7, -804.60844201375378, -6.3613409024040562),
    _LargeDof(1.7e308, 6.2209605742717841e-16, 2.8665157187919391e-7, -804.60844201375378, -6.3613409024040562),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize("expected", _STUDENTS_T_LARGE_DOF, ids=lambda row: f"dof={row.dof:g}")
def test_students_t_reaches_the_normal_at_a_large_dof(regime: Regime, expected: _LargeDof) -> None:
    """`x = dof / (dof + t^2)` rounds to `1` from `dof ~ 1e17`, so the side of the mean is read off `y = 1 - x`."""
    dist = _spelled(StudentsT, regime, expected.dof, 0.0, 1.0)
    _assert_answers(dist, "cdf", -8.0, expected.cdf_at_minus_8)
    _assert_answers(dist, "sf", 8.0, expected.cdf_at_minus_8)
    _assert_answers(dist, "cdf", -5.0, expected.cdf_at_minus_5)
    _assert_answers(dist, "log_cdf", -40.0, expected.log_cdf_at_minus_40)
    _assert_answers(dist, "ppf", 1e-10, expected.ppf_at_1e_10)
    _assert_answers(dist, "isf", 1e-10, -expected.ppf_at_1e_10)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize("dof", [0.99e270, 1e270, 1e300, 1.7e308])
def test_students_t_quantile_next_to_the_median_is_the_normal_one_at_a_huge_dof(regime: Regime, dof: float) -> None:
    """`t^2 / dof` is subnormal there, down to `0`. `mpmath` at 60 digits."""
    dist = _spelled(StudentsT, regime, dof, 0.0, 1.0)
    _assert_answers(dist, "ppf", 0.5 - 2.0**-54, -1.3914582123358835e-16)
    _assert_answers(dist, "isf", 0.4999999, 2.5066282747031065e-07)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_students_t_quantile_survives_an_offset_that_loc_brings_back(regime: Regime) -> None:
    """`scale * |t|` overflows, with `|t|` representable and, at a small `dof`, only its logarithm so."""
    _assert_answers(_spelled(StudentsT, regime, 3.0, -1e308, 1e308), "ppf", 0.95, 1.3533634348018229e308)
    _assert_answers(_spelled(StudentsT, regime, 3.0, 1e308, 1e308), "isf", 0.95, -1.3533634348018229e308)
    _assert_answers(_spelled(StudentsT, regime, 0.01, 1.5e308, 0.9), "ppf", 4e-4, -7.1812915324984975e307)


# `StudentsT(3)` two scales below `loc`, where `value - loc = -2e308` overflows. `mpmath` at 60 digits.
_STUDENTS_T_OVERFLOWING_DISTANCE: list[tuple[Method, float]] = [
    ("cdf", 0.069662984279421588),
    ("sf", 0.93033701572057841),
    ("log_cdf", -2.6640861743156115),
    ("log_sf", -0.072208375984267748),
    ("pdf", 6.7509660663892903e-310),
    ("log_pdf", -711.89169321256399),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("method", "expected"), _STUDENTS_T_OVERFLOWING_DISTANCE)
def test_students_t_answers_where_the_distance_from_loc_overflows(
    regime: Regime, method: Method, expected: float
) -> None:
    """`StudentsT(3, 1e308, 1e308)` at `-1e308`; the density keeps the log of the undivided `scale`."""
    _assert_answers(_spelled(StudentsT, regime, 3.0, 1e308, 1e308), method, -1e308, expected)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_students_t_keeps_the_smallest_scale_and_an_infinite_point_where_the_distance_overflows(regime: Regime) -> None:
    """Half of `scale = 5e-324` is `0`, so the far tail reads the log of the undivided `scale`; an infinite point is
    the support end."""
    dist = _spelled(StudentsT, regime, 3.0, 1.5e308, 5e-324)
    _assert_answers(dist, "log_cdf", -1.5e308, -4364.1069551176017)
    _assert_answers(dist, "cdf", -math.inf, 0.0)
    _assert_answers(dist, "cdf", math.inf, 1.0)
    _assert_answers(dist, "pdf", math.inf, 0.0)


# --------------------------------------------------------------------------------------------------
# Triangular: distances from a support end, kept relatively exact where a difference from the far end
# or a mass rounded past the representable range would lose them.
# --------------------------------------------------------------------------------------------------

# `(params, method, q, quantile)`. `mpmath` at 50 digits: `sqrt(q width (mode - min))` below the mode, and
# `q / (1 + sqrt(1 - q))` for a unit width with the mode on the near end.
_TRIANGULAR_QUANTILES = [
    pytest.param((0.0, 0.5, 1.0), "ppf", 1e-300, 7.071067811865476e-151, id="ppf-near-min"),
    pytest.param((-1.0, -0.5, 0.0), "isf", 1e-300, -7.071067811865476e-151, id="isf-near-max"),
    pytest.param((0.0, 0.0, 1.0), "ppf", 1e-300, 5e-301, id="ppf-mode-on-min"),
    pytest.param((0.0, 0.0, 1.0), "ppf", 1e-12, 5.00000000000125e-13, id="ppf-mode-on-min-moderate"),
    pytest.param((-1.0, 0.0, 0.0), "isf", 1e-300, -5e-301, id="isf-mode-on-max"),
    pytest.param((-1.0, 0.0, 0.0), "ppf", 1 - 1e-12, -4.999889391400643e-13, id="ppf-mode-on-max-near-one"),
]


@pytest.mark.parametrize(("params", "method", "q", "quantile"), _TRIANGULAR_QUANTILES)
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_triangular_quantiles_keep_their_distance_from_the_nearer_end(
    regime: Regime, params: tuple[float, float, float], method: Method, q: float, quantile: float
) -> None:
    """An answer near an end of `[0, 1]`-wide support sitting on zero is read off that end, never as `far - (width -
    distance)`: `1 - sqrt(1 - q)` is `0` at `q = 1e-300` and `1.1e-4` off at `q = 1e-12`."""
    dist = _spelled(Triangular, regime, *params)
    got = pl.DataFrame({"q": [q] * 4}).select(r=getattr(dist, method)("q"))["r"][0]
    assert got == pytest.approx(quantile, rel=1e-15, abs=0.0)


# `(params, method, q, quantile)` with the answer next to a mode on `0`. `mpmath` at 60 digits.
_TRIANGULAR_QUANTILES_NEAR_THE_MODE = [
    pytest.param((-1.0, 0.0, 1.0), "ppf", 0.5 + 1e-14, 9.99200722162646e-15, id="ppf-above"),
    pytest.param((-1.0, 0.0, 1.0), "isf", 0.5 + 1e-14, -9.99200722162646e-15, id="isf-below"),
    pytest.param((-1.0, 0.0, 1.0), "ppf", 0.5 - 1e-12, -9.999778782803785e-13, id="ppf-below"),
    pytest.param((-1e8, 0.0, 1e8), "ppf", 0.5 + 1e-10, 0.01000000082790371, id="ppf-wide"),
    pytest.param((-2.0, 0.0, 1.0), "ppf", 2 / 3, -5.551115123125783e-17, id="ppf-skewed"),
    pytest.param((-2.0, 0.0, 1.0), "isf", 1 / 3, 2.7755575615628914e-17, id="isf-skewed"),
]


@pytest.mark.parametrize(("params", "method", "q", "quantile"), _TRIANGULAR_QUANTILES_NEAR_THE_MODE)
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_triangular_quantiles_keep_their_distance_from_the_mode(
    regime: Regime, params: tuple[float, float, float], method: Method, q: float, quantile: float
) -> None:
    """An answer nearer the mode than either end is read off the mode: from an end, `ppf(0.5 + 1e-14)` on
    `Triangular(-1, 0, 1)` is `1 - sqrt(1 - 2e-14)`, `1.1e-2` off."""
    dist = _spelled(Triangular, regime, *params)
    got = pl.DataFrame({"q": [q] * 4}).select(r=getattr(dist, method)("q"))["r"][0]
    assert got == pytest.approx(quantile, rel=1e-15, abs=0.0)


# From `k = 27` on, `x^2` needs more than 53 bits, so `1 - cdf` is not exact by accident.
@pytest.mark.parametrize("k", [27, 30, 40])
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_triangular_survival_beside_a_mode_on_max_is_a_sum_not_a_complement(regime: Regime, k: int) -> None:
    """`Triangular(0, 1, 1).sf(1 - 2^-k)` is `1 - x^2 = 2^-k (2 - 2^-k)` exactly, read as `(1 - x) (1 + x)`; `1 -
    cdf` is `3.7e-9` off at `k = 27`. `log_sf` is its log, `log_cdf` the `log1p` of its negation."""
    eps = 2.0**-k
    sf = eps * (2.0 - eps)
    dist = _spelled(Triangular, regime, 0.0, 1.0, 1.0)
    got = pl.DataFrame({"x": [1.0 - eps] * 4}).select(
        sf=dist.sf("x"), log_sf=dist.log_sf("x"), log_cdf=dist.log_cdf("x")
    )
    assert got["sf"][0] == pytest.approx(sf, rel=4e-16, abs=0.0)
    assert got["log_sf"][0] == pytest.approx(math.log(sf), rel=4e-16, abs=0.0)
    assert got["log_cdf"][0] == pytest.approx(math.log1p(-sf), rel=4e-16, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_triangular_log_tails_read_the_factors_where_the_mass_underflows(regime: Regime) -> None:
    """`2e-400` of mass lies within `1e-200` of `0` on `Triangular(0, 0.5, 1)` and `Triangular(-1, -0.5, 0)`: `log_cdf`
    and `log_sf` are `2 ln(1e-200) + ln 2` from the logs of the factors, not `ln(0) = -inf`."""
    frame = pl.DataFrame({"lo": [1e-200] * 4, "hi": [-1e-200] * 4})
    got = frame.select(
        log_cdf=_spelled(Triangular, regime, 0.0, 0.5, 1.0).log_cdf("lo"),
        log_sf=_spelled(Triangular, regime, -1.0, -0.5, 0.0).log_sf("hi"),
    )
    want = 2.0 * math.log(1e-200) + math.log(2.0)
    assert got["log_cdf"][0] == pytest.approx(want, rel=1e-15, abs=0.0)
    assert got["log_sf"][0] == pytest.approx(want, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_triangular_log_pdf_reads_the_factors_where_the_density_is_subnormal(regime: Regime) -> None:
    """`Triangular(0, 0.3, 1).pdf(1e-315)` is a subnormal `6.7e-315` rounded to its spacing, `3.7e-10` relative; the
    log density is read off `ln 2 + ln x - ln 0.3` instead. Oracle: `mpmath` at 50 digits."""
    dist = _spelled(Triangular, regime, 0.0, 0.3, 1.0)
    got = pl.DataFrame({"x": [1e-315] * 4}).select(r=dist.log_pdf("x"))["r"][0]
    assert got == pytest.approx(-723.4171843097569, rel=1e-15, abs=0.0)


# `(params, x, log_pdf)` where the density is within `1e-9` of `1`, inside a piece and at an end the mode sits on.
# `mpmath` at 50 digits.
_TRIANGULAR_LOG_PDF_NEAR_ZERO = [
    pytest.param((0.0, 1.0 - 1e-9, 1.0), 0.5, 9.999999722180686e-10, id="inside"),
    pytest.param((0.0, 0.0, 2.0 + 2.0**-40), 0.0, -4.547473508863607e-13, id="peak-on-min"),
]


@pytest.mark.parametrize(("params", "x", "log_pdf"), _TRIANGULAR_LOG_PDF_NEAR_ZERO)
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_triangular_log_pdf_keeps_relative_digits_where_the_density_crosses_one(
    regime: Regime, params: tuple[float, float, float], x: float, log_pdf: float
) -> None:
    """`ln` of a density rounded to within an ulp of `1` is `1.1e-7` off at `1e-9`; the excess over `1` is formed in one
    rounding and read through `log1p`."""
    got = pl.DataFrame({"x": [x] * 4}).select(r=_spelled(Triangular, regime, *params).log_pdf("x"))["r"][0]
    assert got == pytest.approx(log_pdf, rel=1e-15, abs=0.0)


# `(params, x, log_pdf)` with a subnormal piece span, where `span * width` keeps a few bits. `mpmath` at 60 digits.
_TRIANGULAR_LOG_PDF_SUBNORMAL_SPAN = [
    pytest.param((0.0, 7 * 2.0**-1074, 1.3), 3 * 2.0**-1074, -0.4165149442947494, id="lower-normal-width"),
    pytest.param((-1.3, -7 * 2.0**-1074, 0.0), -3 * 2.0**-1074, -0.4165149442947494, id="upper-normal-width"),
    pytest.param((0.0, 1e-161, 2e-161), 1e-322, -0.011939703744561122, id="lower-tiny-width"),
    pytest.param((-2e-161, -1e-161, 0.0), -1e-322, -0.011939703744561122, id="upper-tiny-width"),
]


@pytest.mark.parametrize(("params", "x", "log_pdf"), _TRIANGULAR_LOG_PDF_SUBNORMAL_SPAN)
@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_triangular_log_pdf_keeps_its_digits_where_the_span_is_subnormal(
    regime: Regime, params: tuple[float, float, float], x: float, log_pdf: float
) -> None:
    """A density near `1` on a piece whose `span * width` is subnormal keeps its relative digits."""
    got = pl.DataFrame({"x": [x] * 4}).select(r=_spelled(Triangular, regime, *params).log_pdf("x"))["r"][0]
    assert got == pytest.approx(log_pdf, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_triangular_mean_of_a_symmetric_triangle_is_its_mode_exactly(regime: Regime) -> None:
    """`(-1e8 + 0 + 1e8) / 3` is `0`, where summing `min` with thirds of the widths gives `-3.7e-9`."""
    got = pl.DataFrame({"z": [0.0] * 4}).select(
        zero=_spelled(Triangular, regime, -1e8, 0.0, 1e8).mean(),
        one=_spelled(Triangular, regime, -3.0, 1.0, 5.0).mean(),
    )
    assert got["zero"][0] == 0.0
    assert got["one"][0] == 1.0


@pytest.mark.parametrize("moment", MOMENTS)
def test_triangular_moments_round_alike_with_literal_ends_and_a_column_mode(moment: Moment) -> None:
    """`Triangular(0.0, pl.col("mode"), 3.0)` matches the all-column spelling bit for bit: polars divides a column by a
    literal as a reciprocal multiply, which rounds `mode / 3` differently on a third of these rows."""
    rows = 10_000
    frame = pl.DataFrame({"lo": [0.0] * rows, "mode": [3.0 * k / rows for k in range(rows)], "hi": [3.0] * rows})
    got = frame.select(
        mixed=getattr(Triangular(min=0.0, mode="mode", max=3.0), moment)(),
        column=getattr(Triangular(min="lo", mode="mode", max="hi"), moment)(),
    )
    assert got["mixed"].to_list() == got["column"].to_list()


@pytest.mark.parametrize("moment", ["variance", "std"])
def test_triangular_variance_and_std_stay_finite_at_a_subnormal_width(moment: Moment) -> None:
    """At width `1e-310` the reciprocal of the width is `inf`, where `0 * inf` would make the variance of a mode on
    `min` `NaN`."""
    frame = pl.DataFrame({"mode": [0.0, 5e-311, 1e-310]})
    got = frame.select(r=getattr(Triangular(min=0.0, mode="mode", max=1e-310), moment)())["r"]
    assert all(math.isfinite(v) for v in got)


def test_triangular_entropy_at_the_smallest_width_is_finite() -> None:
    """`5e-324 / 2` rounds to `0`; the entropy is `ln(width) + 1/2 - ln 2` instead. `mpmath` at 50 digits."""
    got = pl.DataFrame({"z": [0.0]}).select(r=Triangular(min=0.0, mode=0.0, max=5e-324).entropy())["r"][0]
    assert got == pytest.approx(-744.6332191019412, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_triangular_tails_stay_finite_across_a_width_near_the_float_ceiling(regime: Regime) -> None:
    """On `Triangular(-8e307, 9e307, 9e307)` at `0`, the survival sum's `(mode - x) (span + from_min) / span` would
    form `span + from_min = 2.5e308`; read as `1 + from_min / span` it stays finite. The masses are `64 / 289` and
    `225 / 289`.
    """
    dist = _spelled(Triangular, regime, -8e307, 9e307, 9e307)
    got = pl.DataFrame({"x": [0.0] * 4}).select(cdf=dist.cdf("x"), sf=dist.sf("x"), log_sf=dist.log_sf("x"))
    assert got["cdf"][0] == pytest.approx(64.0 / 289.0, rel=1e-15, abs=0.0)
    assert got["sf"][0] == pytest.approx(225.0 / 289.0, rel=1e-15, abs=0.0)
    assert got["log_sf"][0] == pytest.approx(math.log(225.0 / 289.0), rel=1e-15, abs=0.0)


# --------------------------------------------------------------------------------------------------
# InverseGamma: the gamma's tails read at `t = scale / x`, in the tails past `float64` range and at a shape where
# scipy's own `logpdf`, `logsf` and `gammaincinv` cancel. Every expected value is `mpmath` at 50 digits, with Kummer's
# series for the gamma's lower tail where `mp.gammainc` fails at `shape = 1e6`.
# --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("shape", "scale", "x", "log_sf"),
    [
        (2.0, 1.0, 1e300, -1382.2442029769874),
        (10.0, 1.0, 1e100, -2317.6895055671212),
        (2.0, 1e-30, 1e300, -1520.3993085566301),
        (2.0, 1e-20, 1e300, -1474.3476066967492),
        (50.0, 1e-30, 1e300, -38141.13180135353),
        (50.0, 1e-20, 1e300, -36989.8392548565),
    ],
    ids=["shape=2", "shape=10", "t=0", "t=subnormal", "stirling,t=0", "stirling,t=subnormal"],
)
def test_inverse_gamma_log_sf_survives_the_survival_mass_underflowing(
    regime: Regime, shape: float, scale: float, x: float, log_sf: float
) -> None:
    """`log_sf` is the gamma's lower tail at `ln t`, finite where `t = 1e-300` and `sf` is `e ** -1382`. scipy's
    `logsf` is `log(sf)` there, `-inf`.

    Where `scale / x` is subnormal or underflows to `0`, `ln t` is `ln(scale) - ln(x)`, which keeps the tail's digits,
    on both sides of the gamma's Stirling prefactor at `shape = 10`.
    """
    dist = _spelled(InverseGamma, regime, shape, scale)
    got = pl.DataFrame({"x": [x] * 4}).select(sf=dist.sf("x"), log_sf=dist.log_sf("x"), cdf=dist.cdf("x"))
    assert got["sf"][0] == 0.0
    assert got["log_sf"][0] == pytest.approx(log_sf, rel=1e-15, abs=0.0)
    assert got["cdf"][0] == 1.0


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("shape", "x", "log_cdf"),
    [(2.0, 1e-3, -993.09124522068476), (50.0, 1e-3, -806.03554811842437)],
    ids=["shape=2", "shape=50"],
)
def test_inverse_gamma_log_cdf_survives_the_lower_mass_underflowing(
    regime: Regime, shape: float, x: float, log_cdf: float
) -> None:
    """`log_cdf` is the gamma's upper tail at `t = 1e3`, finite where `cdf` is `e ** -993`."""
    dist = _spelled(InverseGamma, regime, shape, 1.0)
    got = pl.DataFrame({"x": [x] * 4}).select(cdf=dist.cdf("x"), log_cdf=dist.log_cdf("x"), sf=dist.sf("x"))
    assert got["cdf"][0] == 0.0
    assert got["log_cdf"][0] == pytest.approx(log_cdf, rel=1e-15, abs=0.0)
    assert got["sf"][0] == 1.0


# `(x, pdf, log_pdf, log_sf)` for `InverseGamma(1e6, 1e6)`, at the mode and five standard deviations either side.
_INVERSE_GAMMA_LARGE_SHAPE = [
    (0.995, 0.0013740737762013049, -6.5899753921538217, -2.6233261763088375e-7),
    (1.0, 398.94224715624403, 5.988816662444131, -0.69288125439969593),
    (1.005, 0.0016071323958015276, -6.4333038086872562, -14.9773065181665),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("x", "pdf", "log_pdf", "log_sf"), _INVERSE_GAMMA_LARGE_SHAPE, ids=lambda v: f"{v:.6g}")
def test_inverse_gamma_density_and_log_sf_keep_their_digits_at_a_large_shape(
    regime: Regime, x: float, pdf: float, log_pdf: float, log_sf: float
) -> None:
    """At `shape = 1e6` the density and `log_sf` hold `1e-12` relative, where scipy's are `6.4e-10` and `3.0e-7` off.

    `1e-12`, not `1e-15`: the rounding of `t = scale / x` is amplified by `|t - shape| ~ 5e3` five standard deviations
    out, which is `2.3e-13` there, the same as a one-ulp change in `x` itself would make.
    """
    dist = _spelled(InverseGamma, regime, 1e6, 1e6)
    got = pl.DataFrame({"x": [x] * 4}).select(pdf=dist.pdf("x"), log_pdf=dist.log_pdf("x"), log_sf=dist.log_sf("x"))
    assert got["pdf"][0] == pytest.approx(pdf, rel=1e-12, abs=0.0)
    assert got["log_pdf"][0] == pytest.approx(log_pdf, rel=1e-12, abs=0.0)
    assert got["log_sf"][0] == pytest.approx(log_sf, rel=1e-12, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("method", "expected"),
    [("isf", 1.0052177463363291e-6), ("ppf", 9.9481896474941569e-7)],
)
def test_inverse_gamma_inverses_keep_their_digits_at_a_large_shape(
    regime: Regime, method: Method, expected: float
) -> None:
    """At `shape = 1e6` both inverses hold `1e-15` relative at `q = 1e-7`, where scipy's `isf` is `5.5e-10` off."""
    dist = _spelled(InverseGamma, regime, 1e6, 1.0)
    got = pl.DataFrame({"q": [1e-7] * 4}).select(r=getattr(dist, method)("q"))["r"][0]
    assert got == pytest.approx(expected, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("x", "edge"),
    [
        (5e-324, {"pdf": 0.0, "log_pdf": -math.inf, "cdf": 0.0, "log_cdf": -math.inf, "sf": 1.0, "log_sf": 0.0}),
        (math.inf, {"pdf": 0.0, "log_pdf": -math.inf, "cdf": 1.0, "log_cdf": 0.0, "sf": 0.0, "log_sf": -math.inf}),
    ],
    ids=["t=inf", "x=inf"],
)
def test_inverse_gamma_reads_the_support_edges_where_t_leaves_float64(
    regime: Regime, x: float, edge: dict[Method, float]
) -> None:
    """Where `scale / x` overflows, `x` is below all of the mass; at `x = +inf`, `t = 0` is above all of it."""
    dist = _spelled(InverseGamma, regime, 2.0, 1.0)
    got = pl.DataFrame({"x": [x] * 4}).select(**{method: getattr(dist, method)("x") for method in edge})
    assert {method: got[method][0] for method in edge} == edge


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("shape", "entropy"),
    [
        (5e-324, math.inf),
        (1e-3, 1008.4843263891260),
        (3.003469115340417, 5.669076300895097e-17),
        (29.5, -3.6349526774222833),
        (30.0, -3.6605431460832621),
        (1e8, -26.212082576057209),
    ],
    ids=lambda v: f"{v:g}",
)
def test_inverse_gamma_entropy_keeps_its_digits_across_the_shape_range(
    regime: Regime, shape: float, entropy: float
) -> None:
    """Either side of the switch to `Gamma`'s series at `shape = 30`, at its zero, and `+inf`, not `inf - inf`, where
    `digamma(shape)` overflows.

    `1e-13`: below the switch the closed form sums `ln Gamma(shape)` and `(1 + shape) digamma(shape)`, each about
    thirty times the answer at `shape = 29.5`. Absolute where the entropy crosses `0`, which no relative bound holds.
    """
    got = pl.DataFrame({"_": [0] * 4}).select(r=_spelled(InverseGamma, regime, shape, 1.0).entropy())["r"][0]
    assert got == pytest.approx(entropy, rel=1e-13, abs=1e-13)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("x", "pdf", "log_pdf"),
    [(5e-301, 0.2706705664732254, -1.3068528194400546), (2e-300, 0.3032653298563167, -1.1931471805599454)],
    ids=["x=5e-301", "x=2e-300"],
)
def test_inverse_gamma_density_keeps_its_digits_at_a_vanishing_shape(
    regime: Regime, x: float, pdf: float, log_pdf: float
) -> None:
    """At `shape = scale = 1e-300` the Jacobian `shape / x` is read from the ratio: `ln(shape) - ln(x)` cancels two
    terms near `-690` and is `6e-14` off.
    """
    dist = _spelled(InverseGamma, regime, 1e-300, 1e-300)
    got = pl.DataFrame({"x": [x] * 4}).select(pdf=dist.pdf("x"), log_pdf=dist.log_pdf("x"))
    assert got["pdf"][0] == pytest.approx(pdf, rel=1e-15, abs=0.0)
    assert got["log_pdf"][0] == pytest.approx(log_pdf, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("scale", "expected"),
    [(1e-300, 2.3995077916726604e31), (1.0, math.inf)],
    ids=["rescaled", "overflows"],
)
@pytest.mark.parametrize(("method", "q"), [("isf", 2.0**-11), ("ppf", 1.0 - 2.0**-11)])
def test_inverse_gamma_inverses_rescale_a_quantile_whose_exponential_alone_overflows(
    regime: Regime, method: Method, q: float, scale: float, expected: float
) -> None:
    """At `shape = 0.01` the gamma's lower tail is `2 ** -11` at `ln t = -763`, so `scale / t` is `scale e ** 763`:
    finite under `scale = 1e-300`, where `e ** 763` alone overflows, and `+inf` under `scale = 1`.

    `1e-13`: `-ln t` is a `float64` near `763`, whose spacing `1.1e-13` is the relative error of its `exp`.
    """
    got = pl.DataFrame({"q": [q] * 4}).select(r=getattr(_spelled(InverseGamma, regime, 0.01, scale), method)("q"))
    assert got["r"][0] == pytest.approx(expected, rel=1e-13, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("shape", "scale", "variance"),
    [(1e140, 1e300, 9.9999999999999993e179), (2.0 + 2.0**-51, 1e-160, 2.2517998136852459e-305)],
    ids=["square-overflows", "square-subnormal"],
)
def test_inverse_gamma_variance_survives_a_squared_spread_leaving_float64(
    regime: Regime, shape: float, scale: float, variance: float
) -> None:
    """`(scale / (shape - 1)) ** 2` is `1e600` in the first row and a subnormal `1e-320` in the second, where the
    variance itself is a normal `float64`.
    """
    got = pl.DataFrame({"_": [0] * 4}).select(r=_spelled(InverseGamma, regime, shape, scale).variance())["r"][0]
    assert got == pytest.approx(variance, rel=1e-15, abs=0.0)


# --------------------------------------------------------------------------------------------------
# Chi: the moments past where scipy's `dof - mean ** 2` cancels and across their own series switches at `dof = 30`,
# the density at the origin, and the tails where `x ** 2` leaves `float64`. Every expected value is `mpmath` at 60
# digits.
# --------------------------------------------------------------------------------------------------

_CHI_SERIES_FROM = 30.0  # keep in sync with `MOMENT_SERIES_FROM` in `src/distributions/chi.rs`


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("dof", "mean", "variance", "entropy"),
    [
        (1e-300, 1.2533141373155002e-300, 1e-300, -9.999999999999999e299),
        (0.5, 0.477988797486125, 0.2715267094777682, 0.13458555107403844),
        (3.0, 1.5957691216057308, 0.45352091052967464, 0.9961541981062056),
        (math.nextafter(30.0, 0.0), 5.43178005408458, 0.495765444048916, 1.0666209983772001),
        (30.0, 5.43178005408458, 0.495765444048916, 1.0666209983772001),
        (31.0, 5.52305132043052, 0.49590411189069256, 1.0668122619801594),
        (40.0, 6.2851542079433615, 0.49683658237185246, 1.0680927481976148),
        (100.0, 9.975031639551052, 0.4987437899554739, 1.0706815213842495),
        (1e3, 31.61487189698008, 0.4998749375391523, 1.0721981095025448),
        (1e6, 999.9997500000312, 0.4999998749999375, 1.0723647762578667),
        (1e10, 99999.9999975, 0.4999999999875, 1.0723649429080335),
        (1e300, 1e150, 0.5, 1.0723649429247002),
    ],
    ids=[
        "dof=1e-300",
        "dof=0.5",
        "dof=3",
        "below-switch",
        "at-switch",
        "dof=31",
        "dof=40",
        "dof=100",
        "dof=1e3",
        "dof=1e6",
        "dof=1e10",
        "dof=1e300",
    ],
)
def test_chi_moments_hold_where_dof_minus_the_squared_mean_cancels(
    regime: Regime, dof: float, mean: float, variance: float, entropy: float
) -> None:
    """`mean`, `variance` and `std` hold `2e-15` relative at every `dof`, and `entropy` `1e-15` on its series from
    `dof = 30` and `1e-13` below it, where its direct form cancels.

    scipy's `var` is `dof - mean ** 2`, `6.1e-12` absolute off at `dof = 100` and `1.1e-5` relative at `1e10`.
    """
    dist = _spelled(Chi, regime, dof)
    got = pl.DataFrame({"_": [0] * 4}).select(
        mean=dist.mean(), variance=dist.variance(), std=dist.std(), entropy=dist.entropy()
    )
    assert got["mean"][0] == pytest.approx(mean, rel=2e-15, abs=0.0)
    assert got["variance"][0] == pytest.approx(variance, rel=2e-15, abs=0.0)
    assert got["std"][0] == pytest.approx(math.sqrt(variance), rel=2e-15, abs=0.0)
    entropy_tolerance = 1e-15 if dof >= _CHI_SERIES_FROM else 1e-13
    assert got["entropy"][0] == pytest.approx(entropy, rel=entropy_tolerance, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("dof", "pdf"),
    [(0.5, math.inf), (1.0, math.sqrt(2.0 / math.pi)), (1.5, 0.0)],
    ids=["diverges", "half-normal", "vanishes"],
)
def test_chi_density_at_the_origin_turns_on_dof_one(regime: Regime, dof: float, pdf: float) -> None:
    """`x ** (dof - 1)` at `x = 0`: `+inf` below `dof = 1`, the half-normal's `sqrt(2 / pi)` at it, `0` above it."""
    dist = _spelled(Chi, regime, dof)
    got = pl.DataFrame({"x": [0.0] * 4}).select(pdf=dist.pdf("x"), log_pdf=dist.log_pdf("x"))
    assert got["pdf"][0] == pdf
    assert got["log_pdf"][0] == (math.log(pdf) if pdf > 0 else -math.inf)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(
    ("dof", "x", "log_pdf", "log_cdf"),
    [
        (3.0, 1e-160, -737.0530211107393, -1106.5652482784549),
        (3.0, 1e-170, -783.1047229706203, -1175.6428010682762),
        (0.5, 1e-310, 356.132527274799, -356.97570437279524),
        (1e-3, 1e-200, 453.1486881299037, -0.4605751899233279),
    ],
    ids=["square-subnormal", "square-zero", "ratio-overflows", "small-dof"],
)
def test_chi_log_methods_survive_the_square_underflowing(
    regime: Regime, dof: float, x: float, log_pdf: float, log_cdf: float
) -> None:
    """`x ** 2 / 2` is subnormal in the first row and `0` in the others, so `ln t` is read as `2 ln x - ln 2`. In the
    third `dof / x` overflows too, so `ln(dof / x)` is `ln dof - ln x`.
    """
    dist = _spelled(Chi, regime, dof)
    got = pl.DataFrame({"x": [x] * 4}).select(log_pdf=dist.log_pdf("x"), log_cdf=dist.log_cdf("x"))
    assert got["log_pdf"][0] == pytest.approx(log_pdf, rel=1e-15, abs=0.0)
    assert got["log_cdf"][0] == pytest.approx(log_cdf, rel=1e-15, abs=0.0)


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_chi_density_holds_at_a_large_dof(regime: Regime) -> None:
    """At `dof = 1e6` scipy's `logpdf` subtracts `ln Gamma(dof / 2)` from terms of order `dof ln dof` and is
    `1.2e-9` absolute off. Here `log_pdf` holds `2e-13` absolute: `x ** 2 / 2` rounds, and the log density's slope in
    `t`, `(a - t) / t` at `a = dof / 2`, carries that rounding out to `1.1e-13` six standard deviations from the mean.
    """
    xs = [997.815, 1000.0, 1002.19, 1004.16]
    expected = [-5.347885654488923, -0.5723651095913668, -5.367157302624046, -17.85819400468496]
    dist = _spelled(Chi, regime, 1e6)
    got = pl.DataFrame({"x": xs}).select(log_pdf=dist.log_pdf("x"), pdf=dist.pdf("x"))
    assert got["log_pdf"].to_list() == pytest.approx(expected, rel=0.0, abs=2e-13)
    assert got["pdf"].to_list() == pytest.approx([math.exp(v) for v in expected], rel=2e-13, abs=0.0)


@pytest.mark.parametrize(("loc", "scale"), [(1.7e9, 1.0), (1e12, 1e-2)])
def test_normal_fit_holds_where_the_mean_dwarfs_the_spread(loc: float, scale: float) -> None:
    """`x.std()` accumulates the rounding of the mean: under `agg` it leaves `sigma` with 3 to 8 digits here. The
    oracle is exact rational arithmetic.
    """
    x = np.random.default_rng(0).normal(loc, scale, size=500).tolist()
    expected = pytest.approx((statistics.fmean(x), statistics.pstdev(x)), rel=1e-14, abs=0.0)
    frame = pl.DataFrame({"g": 0, "x": x})
    assert frame.select(Normal.fit("x")).unnest("x").row(0) == expected
    assert frame.group_by("g").agg(Normal.fit("x")).unnest("x").row(0)[1:] == expected


@pytest.mark.parametrize(
    ("fit", "x", "expected"),
    [
        (Pareto.fit, [0.7, 0.700000000161, 0.700000000497, 0.700000000791], (0.7, 1932367109.1759567)),
        (LogNormal.fit, [1e6, 1000000.0001, 1000000.0004, 1000000.0009], (13.815510558314275, 3.5000000398996734e-10)),
        (Pareto.fit, [1e-200, 1e300, 1.0], (1e-200, 0.0018612620652996507)),
        (LogNormal.fit, [1e-200, 1e300, 1.0], (76.75283643313486, 473.13625967600393)),
    ],
    ids=["pareto-near-constant", "lognormal-near-constant", "pareto-ratio-overflows", "lognormal-ratio-overflows"],
)
def test_a_fit_on_logarithms_holds_at_both_ends(fit: Fit, x: list[float], expected: tuple[float, float]) -> None:
    """On nearly constant data, plain logarithms leave the second estimate with about seven digits; on the wide
    samples `x / min` overflows. Oracled by a 50-digit `mpmath` evaluation.
    """
    got = pl.DataFrame({"x": x}).select(fit("x")).unnest("x").row(0)
    assert got == pytest.approx(expected, rel=1e-14, abs=0.0)


@pytest.mark.parametrize(
    ("fit", "x", "expected"),
    [
        (Gamma.fit, [1e-90, 1e-35, 1e-08, 0.02, 3.0], (0.01540158386664277, 0.025499310953053227)),
        (Gamma.fit, [1.5, 0.25, 3.0, 2.0, 0.75], (1.8109837232660324, 1.207322482177355)),
        (Gamma.fit, [0.991, 1.004, 0.997, 1.012, 1.001], (20381.232268920652, 20360.87139752313)),
        (Gamma.fit, [0.99991, 1.00004, 0.99997, 1.00012, 1.00001], (203257716.15175527, 203255683.59491932)),
        (
            Gamma.fit,
            [0.9999991, 1.0000004, 0.9999997, 1.0000012, 1.0000001],
            (2032520893658.6738, 2032520690406.6047),
        ),
        (InverseGamma.fit, [1e90, 1e35, 100000000.0, 0.02, 3.0], (0.01500558715469609, 0.0014906212402365743)),
        (InverseGamma.fit, [1.5, 0.25, 3.0, 2.0, 0.75], (1.3411708396031283, 0.9813445167827768)),
        (InverseGamma.fit, [0.991, 1.004, 0.997, 1.012, 1.001], (20396.41613775256, 20415.811197392748)),
        (
            InverseGamma.fit,
            [0.99991, 1.00004, 0.99997, 1.00012, 1.00001],
            (203259334.54932955, 203261366.14266106),
        ),
        (
            InverseGamma.fit,
            [0.9999991, 1.0000004, 0.9999997, 1.0000012, 1.0000001],
            (2032521055598.3088, 2032521258849.4146),
        ),
        (ChiSquared.fit, [1e-90, 1e-35, 1e-08, 0.02, 3.0], (0.032282213958702614,)),
        (ChiSquared.fit, [1.5, 0.25, 3.0, 2.0, 0.75], (1.9863513566249,)),
        (ChiSquared.fit, [9910.0, 10040.0, 9970.0, 10120.0, 10010.0], (10010.754415296115,)),
        (ChiSquared.fit, [99991000.0, 100004000.0, 99997000.0, 100012000.0, 100001000.0], (100001000.75400442,)),
        (
            ChiSquared.fit,
            [999999100000.0, 1000000400000.0, 999999700000.0, 1000001200000.0, 1000000100000.0],
            (1000000100000.754,),
        ),
        (Chi.fit, [1e-90, 1e-35, 1e-08, 0.02, 3.0], (0.016161350135611135,)),
        (Chi.fit, [1.5, 0.25, 3.0, 2.0, 0.75], (2.1183840132294938,)),
        (Chi.fit, [99.1, 100.4, 99.7, 101.2, 100.1], (10020.51836215314,)),
        (Chi.fit, [9999.1, 10000.4, 9999.7, 10001.2, 10000.1], (100002000.51800393,)),
        (Chi.fit, [999999.1, 1000000.4, 999999.7, 1000001.2, 1000000.1], (1000000200000.518,)),
        (Beta.fit, [1e-90, 1e-35, 1e-08, 0.02, 0.9999], (0.013785296785709628, 0.08026753362133995)),
        (Beta.fit, [0.15, 0.4, 0.55, 0.8, 0.62], (2.2421561864338417, 2.265006642863385)),
        (Beta.fit, [0.4955, 0.502, 0.4985, 0.506, 0.5005], (10172.471818186934, 10152.146801132716)),
        (Beta.fit, [0.499955, 0.50002, 0.499985, 0.50006, 0.500005], (101627032.22809242, 101624999.70776908)),
        (
            Beta.fit,
            [0.49999955, 0.5000002, 0.49999985, 0.5000006, 0.50000005],
            (1016260264233.1144, 1016260060981.0818),
        ),
        (Beta.fit, [1e-90, 1e-35, 1e-20, 2e-14, 3e-12], (0.01862505561970996, 30836184699.182465)),
        (
            Beta.fit,
            [0.999999009, 0.999998996, 0.999999003, 0.999998988, 0.999998999],
            (20360830484.8124, 20381.211716900165),
        ),
        (
            Beta.fit,
            [0.9999999999957129, 0.9999999999967888, 0.9999999999988016, 0.9999999999975486, 0.9999999999978971],
            (2254927909147.3564, 5.97599005101218),
        ),
        (Beta.fit, [1 - 1e-14, 1 - 2e-14, 1 - 5e-14], (93755766979853.48, 2.49815546861825)),
        (Beta.fit, [1e-20, 2e-20, 5e-20], (2.49815546861831, 9.368083007318663e19)),
    ],
)
def test_a_solved_fit_satisfies_its_likelihood_equations(fit: Fit, x: list[float], expected: tuple[float, ...]) -> None:
    """At shapes from `1e-2` to `1e12`, and for `Beta` on samples next to `0` and `1`, where one of the means rounds to
    `1`. Oracled by a 60-digit `mpmath` solve on these literals.
    """
    got = pl.DataFrame({"x": x}).select(fit("x")).unnest("x").row(0)
    assert got == pytest.approx(expected, rel=1e-13, abs=0.0)


def test_beta_fit_holds_where_few_values_carry_the_mean() -> None:
    """`a / (a + b)` is then far from the mean. Oracled by an 80-digit solve."""
    a, b = 0.202873528529107, 5697.335103328721
    x = pl.DataFrame({"x": [2.0**-20] * 19_999 + [0.5]})
    assert x.select(Beta.fit("x")).unnest("x").row(0) == pytest.approx((a, b), rel=1e-13, abs=0.0)
    assert x.select(Beta.fit(pl.col("x") * -1 + 1)).unnest("x").row(0) == pytest.approx((b, a), rel=1e-13, abs=0.0)


@pytest.mark.parametrize(
    ("fit", "x", "expected"),
    [
        (Gumbel.fit, [1.5, -0.25, 3.0, 2.0, 0.75], (0.8469847585354098, 1.021049224378468)),
        (Gumbel.fit, [5 + 1e-12 * k for k in (0, 1, 3, 4, 9)], (5.000000000001977, 2.294118428493128e-12)),
        (Weibull.fit, [1.5, 0.25, 3.0, 2.0, 0.75], (1.5221795875316955, 1.6602212755652999)),
        (Weibull.fit, [1 + 1e-13 * k for k in (0, 1, 3, 4, 9)], (2979391898577.9375, 1.0000000000005076)),
        (Weibull.fit, [1e-90, 1e-35, 1e-08, 0.02, 3.0], (0.020100147859842574, 7.243300099460584e-13)),
        (Weibull.fit, [5e-324, 1.0, 1.7e308], (0.0019321049831896014, 4.683259455078011e122)),
        (Weibull.fit, [1e-300] * 9 + [1e300], (0.00167990317433751, 2.7121133926175853e-132)),
        (Cauchy.fit, [0.0, 0.0, 1.0, 2.0, 3.0], (0.8459188352949576, 0.8698734220095491)),
        (Cauchy.fit, [0.0, 0.1, 0.2, 50.0, 50.1], (0.10068639652162106, 0.17320315397751535)),
        (
            Cauchy.fit,
            [0.0] * 50 + [k / 10 for k in range(1, 52)],
            (0.004305444566017054, 0.07223903088063692),
        ),
        (NegativeBinomial.fit, [0.0, 1.0, 9.0], (0.5146349075812615, 0.13374198417472952)),
        (NegativeBinomial.fit, [0.0, 1.0, 9.0] * 4, (0.5146349075812615, 0.13374198417472952)),
        (NegativeBinomial.fit, [1e15, 1.2e15, 3e14], (3.3173544694143646, 3.980825363297221e-15)),
        (NegativeBinomial.fit, [1e19, 3e19, 9e19], (1.504678779482557525, 3.4723356449597481345e-20)),
        (NegativeBinomial.fit, [23.0, 36.0, 37.0, 38.0, 39.0], (24624.397602489258, 0.9985968610501625)),
        (
            StudentsT.fit,
            [0.0] * 5 + [1.0, 1.1, 0.9, 1.2, 4.0],
            (2.420791301396231, 0.47615489791712234, 0.6260963944237024),
        ),
        (
            StudentsT.fit,
            [-3.0, -1.0, -0.3, 0.2, 0.9, 4.678437426564527],
            (2.0, -0.12874308635341917, 1.3414631516418971),
        ),
        (StudentsT.fit, [-0.4, 0.0, 0.7, 3.4], (1.327399190725847, 0.1610228938993793, 0.6356357174837702)),
        (StudentsT.fit, [-1.8, -0.3, -0.2, 0.9], (0.4979142571100431, -0.24742954212803117, 0.09910832002899511)),
        (Triangular.fit, [1.5, -0.25, 3.0, 2.0, 0.75], (-1.3084343538704883, 3.0, 3.0)),
        (Triangular.fit, [0.0, 3.0, 4.0, 4.5, 5.0, 5.2, 7.0, 9.0], (-1.377645694257668, 5.0, 10.331788786640267)),
        (Triangular.fit, [1.0, 2.0, 2.5, 3.0, 3.2, 9.0], (1.0, 1.0, 10.558411733653605)),
        (Triangular.fit, [0.0, 0.0, 1.0, 2.0, 2.0], (0.0, 0.0, 2.8944271909999157)),
    ],
)
def test_a_fit_on_the_whole_sample_is_a_maximum(fit: Fit, x: list[float], expected: tuple[float, ...]) -> None:
    """The count sample `23, ..., 39` has the smallest variance above its mean that five integers up to `39` can have.
    Oracled by a 60-digit `mpmath` solve on these literals.
    """
    got = pl.DataFrame({"x": x}).select(fit("x")).unnest("x").row(0)
    assert got == pytest.approx(expected, rel=1e-12, abs=0.0)


@pytest.mark.parametrize(
    ("x", "expected", "rel"),
    [
        ([20.4, 20.3, 20.4, 1000000.7, 999999.7, 999998.0], (40598.6811603554124, 197309.064160049616), 1e-8),
        ([0.0, 0.1, 999999999.9, 1000000000.0], (499999940.39536234, 499999999.94999645), 1e-5),
        ([-0.6, -1.4, 999999999.85, 999999999.05], (499999976.8732592, 500000000.2249995), 1e-6),
        (
            [0.25, -0.25, -0.75, -0.25, -1.0, 1e11, 99999999999.0, 99999999999.0, 100000000001.5, 1e11],
            (32230721093.4950964, 46735989635.0416927),
            1e-4,
        ),
    ],
    ids=["1e6", "1e9", "1e9-rounding-cycle", "1e11"],
)
def test_cauchy_fit_holds_on_two_distant_halves(x: list[float], expected: tuple[float, float], rel: float) -> None:
    """The likelihood is nearly flat along an arc between the halves, and rounding moves the estimate along it.
    Oracled by a 60-digit solve.
    """
    got = pl.DataFrame({"x": x}).select(Cauchy.fit("x")).unnest("x").row(0)
    assert got == pytest.approx(expected, rel=rel, abs=0.0)


@pytest.mark.parametrize("sign", [1.0, -1.0], ids=["tight-low", "tight-high"])
@pytest.mark.parametrize(
    ("x", "loc", "scale"),
    [
        ([0.0, 1e-15, 3.5, 4.0], 7.999999999999984622e-15, 1.6733200530681475753e-7),
        ([100.0, 100.00000000000001, 300.0, 301.0], 100.0000000000028563818, 2.3901388234809798850e-5),
    ],
    ids=["near-zero", "away-from-zero"],
)
def test_cauchy_fit_keeps_a_tight_half(x: list[float], loc: float, scale: float, sign: float) -> None:
    """Seen from the other half, the two close values round to one. Oracled by the closed form for four values."""
    got = pl.DataFrame({"x": [sign * value for value in x]}).select(Cauchy.fit("x")).unnest("x").row(0)
    assert got == pytest.approx((sign * loc, scale), rel=1e-13, abs=0.0)


def test_students_t_fit_holds_between_balanced_outliers() -> None:
    """Between the outliers and the other values the likelihood is flat over many orders of magnitude of `scale`.
    Oracled by a 60-digit solve.
    """
    x = [i / 1500 for i in range(-1500, 1501)] + [-1e100, 1e100]
    dof, loc, scale = pl.DataFrame({"x": x}).select(StudentsT.fit("x")).unnest("x").row(0)
    assert (dof, scale) == pytest.approx((1.3509656639276987727, 0.45717450652650049498), rel=1e-12, abs=0.0)
    assert loc == pytest.approx(0.0, abs=1e-15)


def test_negative_binomial_fit_holds_where_the_first_score_is_zero() -> None:
    """Oracled by a 50-digit solve."""
    x = [99999989808789, 100000010191211]
    r, _ = pl.DataFrame({"x": x}).select(NegativeBinomial.fit("x")).unnest("x").row(0)
    assert r == pytest.approx(2590149072276869.5, rel=1e-10, abs=0.0)


def test_negative_binomial_fit_holds_next_to_the_poisson_limit() -> None:
    """At `r / mean = 1e4` the textbook score is a difference of sums that agree in 12 digits. Oracled by a 60-digit
    solve.
    """
    x = [1_000_000 + sign * d for d in (1700, 1100, 900, 280, 110) for sign in (-1, 1)]
    r, p = pl.DataFrame({"x": x}).select(NegativeBinomial.fit("x")).unnest("x").row(0)
    assert r == pytest.approx(9999993332.4471, rel=1e-10, abs=0.0)
    assert p == pytest.approx(0.999900009932338, rel=1e-15, abs=0.0)


@pytest.mark.parametrize(
    ("last", "expected"),
    [
        (2.35, (49.9873889659662351, 0.00156272875799375055, 1.02650229210426032)),
        (2.29, (348.780863608712444, -0.000966974927417082323, 1.03784596422508682)),
    ],
)
def test_students_t_fit_holds_next_to_the_normal_limit(last: float, expected: tuple[float, float, float]) -> None:
    """The likelihood is nearly flat in `dof` here. Oracled by a 60-digit solve."""
    x = [-2.31, -1.44, -1.15, -0.93, -0.76, -0.6, -0.45, -0.32, -0.19, -0.06]
    x += [0.06, 0.19, 0.32, 0.45, 0.6, 0.76, 0.93, 1.15, 1.44, last]
    assert pl.DataFrame({"x": x}).select(StudentsT.fit("x")).unnest("x").row(0) == pytest.approx(
        expected, rel=2e-12, abs=0.0
    )


def test_students_t_fit_holds_on_both_sides_of_one_degree_of_freedom() -> None:
    """The first sample is 50 draws at `dof = 0.5`, the second the 200 mid-point quantiles at `dof = 2`. Oracled by a
    60-digit solve on the rounded values.
    """
    # fmt: off
    heavy = [
        0.864, 0.077, 1.225, -0.798, -20.19, -1.761, -4.161, 0.464, -0.879, -5.731, 1.115, -0.055, -6.077, 2.547, 1.008,
        -0.704, -28.524, 6.542, -5.537, -2.779, 0.636, -2.784, 0.363, 0.746, 0.099, -1.841, -1.202, 3904.992, -0.127,
        -1.271, 0.23, -2.74, -0.665, 0.336, 79.481, 3.062, 1.246, -0.789, -2.071, -1.639, 0.261, 3.817, -1.545, 0.21,
        0.926, -0.409, -1.925, -15.875, 1.037, -0.667,
    ]
    # fmt: on
    got = pl.DataFrame({"x": heavy}).select(StudentsT.fit("x")).unnest("x").row(0)
    assert got == pytest.approx((0.785846414517489, -0.18302887445772464, 1.1667965289134214), rel=1e-12, abs=0.0)

    levels = [(2 * i + 1) / 400 for i in range(200)]
    quantiles = [round((2 * q - 1) * math.sqrt(2 / (4 * q * (1 - q))), 3) for q in levels]
    dof, loc, scale = pl.DataFrame({"x": quantiles}).select(StudentsT.fit("x")).unnest("x").row(0)
    assert (dof, scale) == pytest.approx((2.046541280272927, 1.007632637493308), rel=1e-12, abs=0.0)
    assert loc == pytest.approx(0.0, abs=1e-14)
