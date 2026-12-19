"""The contracts that hold between the moments, which comparing each one to scipy cannot state.

`tests/scipy_parity` pins every moment's *value* at a tolerance and
`tests/property/moment_test.py` pins the constant-parameter path against the per-row one bit for bit.
Neither says anything about how two moments relate, and a `std` and a `variance` can both sit inside
their tolerances while disagreeing with each other.

The null and invalid-parameter behaviour of the moments is `validation_test.py`'s;
`fast_path_test.py` owns the routing.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import polars as pl
import pytest

from tests._polars_compat import assert_series_equal
from tests._registry import (
    DRIVER_REGIMES,
    MOMENTS,
    SPECS_BY_NAME,
    ULP_ABS_TOL,
    ULP_REL_TOL,
    UNDEFINED_MOMENTS,
    UNIMPLEMENTED_MOMENTS,
    compares_bit_exactly,
    implemented_moments,
    moment_is_undefined,
)

if TYPE_CHECKING:
    from polars_stats._typing import DistributionName
    from tests._registry import DistSpec, Moment, Regime

_UNDEFINED_PAIRS = [
    (spec_name, moment) for spec_name, moments in UNDEFINED_MOMENTS.items() for moment in sorted(moments)
]
"""`UNDEFINED_MOMENTS` flattened, so the dtype contract below has one node per pair rather than a skip per spec."""

_UNIMPLEMENTED_PAIRS = [
    (spec_name, moment) for spec_name, moments in UNIMPLEMENTED_MOMENTS.items() for moment in sorted(moments)
]


_STD_IS_NOT_THE_ROOT: frozenset[DistributionName] = frozenset({"negativebinomial", "triangular", "inversegamma"})
"""The specs whose `std` is a direct form that `variance().sqrt()` rounds differently in the last bit, so the two
compare to `ULP_REL_TOL`. Each direct form is kept because the variance's square over- or underflows first.

`negativebinomial`'s is `sqrt(r (1 - p)) / p` against a `variance` over `p**2`. `triangular`'s is
`width sqrt(1 - below above / width**2) / sqrt(18)`, whose `variance` squares the spans either side of the mode.
`inversegamma`'s is `scale / (shape - 1) / sqrt(shape - 2)` against a `variance` that squares `scale / (shape - 1)`.
"""


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_std_is_the_square_root_of_variance(spec: DistSpec, regime: Regime) -> None:
    """`std()` is `variance().sqrt()`, which the base class composes and a subclass may override.

    `Geometric` does override it, precisely because the composition saturates where the direct form
    does not, so this is the assertion that its override still agrees in the ordinary range.
    """
    frame = pl.DataFrame({"_": range(4)})
    dist = spec.build(regime)

    got = frame.select(std=dist.std(), root=dist.variance().sqrt())
    exact = compares_bit_exactly(spec.name, "std") and spec.name not in _STD_IS_NOT_THE_ROOT
    assert_series_equal(
        got["std"], got["root"], check_names=False, check_exact=exact, rel_tol=ULP_REL_TOL, abs_tol=ULP_ABS_TOL
    )


def test_the_median_agrees_across_parameter_routings(spec: DistSpec) -> None:
    """The one moment with no other link between the two routings.

    `tests/scipy_parity` pins `median` on the scalar routing only, and `property/moment_test.py`
    excludes it because the discrete families solve it through `ppf`. That left the continuous closed
    forms (`(min + max) / 2`, `log(2) / rate`, `exp(mu)`) asserted on one routing and not the other,
    which is what the deleted per-distribution column tests used to cover.

    Not parametrised over `DRIVER_REGIMES`: the comparison *is* the two regimes, so sweeping them
    would compare the scalar routing against itself for half the nodes.
    """
    frame = pl.DataFrame({"_": range(4)})
    got = frame.select(scalar=spec.build("scalar").median(), column=spec.build("column").median())
    exact = compares_bit_exactly(spec.name, "median")
    assert_series_equal(
        got["scalar"], got["column"], check_names=False, check_exact=exact, rel_tol=ULP_REL_TOL, abs_tol=ULP_ABS_TOL
    )


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_the_mean_lies_inside_the_support(spec: DistSpec, regime: Regime) -> None:
    """A mean outside the bounds is a swapped or misread parameter, which no tolerance would catch.

    Finiteness is asserted alongside, since `Normal`'s bounds are the whole line and the containment
    claim alone would be vacuous for it.

    A mean recorded in `UNDEFINED_MOMENTS` is pinned to **null** instead, on both routings: `Cauchy` has
    no mean, and `null` (not `NaN`, not a raise) is the contract for that.
    """
    lo, hi = spec.bounds
    got = pl.DataFrame({"_": range(4)}).select(m=spec.build(regime).mean())["m"][0]
    if moment_is_undefined(spec.name, "mean"):
        assert got is None, f"{spec.name}: mean is recorded undefined but answered {got}"
        return
    assert math.isfinite(got), f"{spec.name}: mean is {got}"
    assert lo <= got <= hi, f"{spec.name}: mean {got} is outside {spec.bounds}"


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
def test_the_variance_is_non_negative(spec: DistSpec, regime: Regime) -> None:
    """A negative variance is a sign error; `std` would then be `NaN` rather than obviously wrong.

    A variance recorded in `UNDEFINED_MOMENTS` is pinned to **null** instead, as the mean above.
    """
    got = pl.DataFrame({"_": range(4)}).select(v=spec.build(regime).variance())["v"][0]
    if moment_is_undefined(spec.name, "variance"):
        assert got is None, f"{spec.name}: variance is recorded undefined but answered {got}"
        return
    assert got >= 0.0, f"{spec.name}: variance {got} is negative"


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("spec_name", "moment"), _UNIMPLEMENTED_PAIRS, ids=str)
def test_an_unimplemented_moment_raises_when_built(spec_name: DistributionName, moment: Moment, regime: Regime) -> None:
    """An unimplemented moment raises `NotImplementedError` as the expression is built, on both routings.

    Not a null, which would read as "undefined" (`UNDEFINED_MOMENTS`), and not an error deferred to evaluation, which
    a lazy query would only meet at `collect`.
    """
    with pytest.raises(NotImplementedError, match=moment):
        getattr(SPECS_BY_NAME[spec_name].build(regime), moment)()


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("spec_name", "moment"), _UNDEFINED_PAIRS, ids=str)
def test_an_undefined_moment_is_a_typed_null_not_a_null_column(
    spec_name: DistributionName, moment: Moment, regime: Regime
) -> None:
    """An undefined moment is a `Float64` null, not a `Null`-typed column.

    A `Null` column widens the schema of whatever it is concatenated, joined or written into, where a
    typed null does not. No value assertion sees the difference, so nothing else pins the dtype that
    `_base.py`'s `UNDEFINED_MOMENT` sets.
    """
    expr = getattr(SPECS_BY_NAME[spec_name].build(regime), moment)()
    got = pl.DataFrame({"_": range(4)}).select(m=expr)["m"]
    assert got.dtype == pl.Float64, f"{spec_name}.{moment}() is {got.dtype}, want Float64"
    assert got[0] is None


# The other half of `UNDEFINED_MOMENTS`: a divergent moment is `+inf`. Both thresholds are closed,
# as in `scipy.stats.pareto` and `scipy.stats.invgamma`: `shape = 1` has no mean, `shape = 2` no variance.
_DIVERGENT_MOMENTS_BY_SHAPE = [
    pytest.param(0.5, ("mean", "variance", "std"), id="shape=0.5"),
    pytest.param(1.0, ("mean", "variance", "std"), id="shape=1"),
    pytest.param(1.5, ("variance", "std"), id="shape=1.5"),
    pytest.param(2.0, ("variance", "std"), id="shape=2"),
    pytest.param(2.5, (), id="shape=2.5"),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("shape", "divergent"), _DIVERGENT_MOMENTS_BY_SHAPE)
@pytest.mark.parametrize("spec_name", ["pareto", "inversegamma"])
def test_a_divergent_moment_is_positive_infinity(
    spec_name: DistributionName, regime: Regime, shape: float, divergent: tuple[Moment, ...]
) -> None:
    """`+inf` where the integral diverges, finite elsewhere, on both routings.

    Null is reserved for a moment with no value at all (`Cauchy`) and a raise for an invalid
    parameterisation, which `shape = 0.5` is not; `median` and `entropy` stay finite on every row.
    """
    spec = SPECS_BY_NAME[spec_name]
    dist = spec.build(regime, params=tuple(shape if p.name == "shape" else 1.5 for p in spec.parameters))
    got = pl.DataFrame({"_": range(4)}).select(**{moment: getattr(dist, moment)() for moment in MOMENTS})
    for moment in MOMENTS:
        value = got[moment][0]
        if moment in divergent:
            assert value == math.inf, f"{moment} at shape={shape}: {value}"
        else:
            assert math.isfinite(value), f"{moment} at shape={shape}: {value}"


# StudentsT's regimes by `dof`: the mean has no value up to `1` and the variance none either, then the variance
# diverges up to `2`. Both thresholds are closed, as in `scipy.stats.t`. `UNDEFINED_MOMENTS` is per distribution, not
# per parameter value, so it cannot hold these.
_STUDENTS_T_MOMENTS_BY_DOF = [
    pytest.param(0.5, ("mean", "variance", "std"), (), id="dof=0.5"),
    pytest.param(1.0, ("mean", "variance", "std"), (), id="dof=1"),
    pytest.param(1.5, (), ("variance", "std"), id="dof=1.5"),
    pytest.param(2.0, (), ("variance", "std"), id="dof=2"),
    pytest.param(3.0, (), (), id="dof=3"),
]


@pytest.mark.parametrize("regime", DRIVER_REGIMES)
@pytest.mark.parametrize(("dof", "undefined", "divergent"), _STUDENTS_T_MOMENTS_BY_DOF)
def test_a_students_t_moment_is_null_infinite_or_finite_by_dof(
    regime: Regime, dof: float, undefined: tuple[Moment, ...], divergent: tuple[Moment, ...]
) -> None:
    """A typed `Float64` null where the moment has no value, `+inf` where its integral diverges, finite elsewhere, on
    both routings.

    `median` and `entropy` are finite at every `dof`.
    """
    dist = SPECS_BY_NAME["studentst"].build(regime, params=(dof, 1.5, 2.0))
    got = pl.DataFrame({"_": range(4)}).select(**{moment: getattr(dist, moment)() for moment in MOMENTS})
    for moment in MOMENTS:
        value = got[moment][0]
        if moment in undefined:
            assert value is None, f"{moment} at dof={dof}: {value}"
        elif moment in divergent:
            assert value == math.inf, f"{moment} at dof={dof}: {value}"
        else:
            assert math.isfinite(value), f"{moment} at dof={dof}: {value}"
    assert all(dtype == pl.Float64 for dtype in got.dtypes), got.schema


_NARROW_DTYPES = (pl.Int8(), pl.Int32(), pl.Int64(), pl.UInt8(), pl.UInt64(), pl.Decimal(10, 2), pl.Float32())

_NARROW_ROWS: dict[DistributionName, tuple[tuple[float, ...], ...]] = {
    "bernoulli": ((1,),),
    "binomial": ((7, 0.33), (7, 1)),
    "geometric": ((1,),),
    "poisson": ((4,),),
    "negativebinomial": ((3, 1),),
    "normal": ((0, 50_000), (0, 20)),
    "cauchy": ((1, 20),),
    "laplace": ((0, 50_000), (0, 20)),
    "gumbel": ((0, 50_000), (0, 20)),
    "studentst": ((5, 0, 50_000), (5, 0, 20)),
    "uniform": ((1, 9),),
    "triangular": ((1, 9, 10), (-100, 0, 100)),
    "lognormal": ((1, 12), (100, 1)),
    "exponential": ((3,),),
    "pareto": ((3, 7),),
    "weibull": ((3, 7),),
    "gamma": ((3, 7),),
    "beta": ((5, 6), (2000, 3000), (2_000_000, 3_000_000)),
}
"""Rows beside each `example`, sized to overflow a narrow integer and to round at a `Decimal` scale.

Each dtype keeps only the rows it holds exactly, so every distribution needs one integer row that fits
`Int8` and `UInt8`.
"""

_PASS_THROUGH_MOMENTS: frozenset[tuple[DistributionName, Moment]] = frozenset(
    {
        ("normal", "mean"),
        ("normal", "std"),
        ("normal", "median"),
        ("laplace", "mean"),
        ("laplace", "median"),
        ("cauchy", "median"),
        ("studentst", "median"),
    }
)
"""The moments that return a parameter unchanged, and so keep its column's dtype."""


def _narrow_frame(spec: DistSpec, dtype: pl.DataType) -> pl.DataFrame:
    """Every row of `spec`'s table that `dtype` holds exactly, in `dtype`, then a row of nulls.

    An integer-only parameter takes `dtype` only when it is an integer dtype, and its own otherwise.
    """
    rows = (spec.example, *_NARROW_ROWS.get(spec.name, ()))
    wide = pl.DataFrame({p.column: [float(row[i]) for row in rows] for i, p in enumerate(spec.parameters)})
    narrow = wide.cast(
        {p.column: dtype if dtype.is_integer() or not p.integer else p.dtype for p in spec.parameters}, strict=False
    )
    exact = (narrow.cast(pl.Float64) == wide).select(pl.all_horizontal(pl.all()).fill_null(value=False)).to_series()
    return pl.concat([narrow.filter(exact), narrow.clear(1)])


@pytest.mark.parametrize("dtype", _NARROW_DTYPES, ids=str)
def test_a_narrow_parameter_column_answers_as_its_float64_cast(spec: DistSpec, dtype: pl.DataType) -> None:
    """Every moment on an integer, `Decimal` or `Float32` column is the moment on the same column cast to `Float64`.

    The answer is `Float64` unless the moment returns a parameter unchanged, and a null parameter row answers null.
    """
    narrow = _narrow_frame(spec, dtype)
    assert narrow.height > 1, f"{spec.name}: no row is exact in {dtype}"
    wide = narrow.cast({p.column: p.dtype for p in spec.parameters})
    dist = spec.cls(**{p.name: p.column for p in spec.parameters})
    for moment in implemented_moments(spec.name):
        got = narrow.select(r=getattr(dist, moment)())["r"]
        want = wide.select(r=getattr(dist, moment)())["r"]
        assert got.dtype == (dtype if (spec.name, moment) in _PASS_THROUGH_MOMENTS else pl.Float64), moment
        assert got[-1] is None, moment
        assert_series_equal(got.cast(pl.Float64), want, check_names=False, check_exact=True)
