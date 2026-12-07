"""Bit-equality of the constant-parameter moment fast path against the per-row path.

The parameter-only moments (`mean`, `variance`, `std`, `entropy`) validate their parameters in Rust so an invalid
parameterisation raises consistently with the value-keyed methods.

With constant scalar parameters that validation runs **once** (the validating plugin is called on length-1 `pl.lit`
inputs); with column parameters it runs per row. The two paths differ in *shape* and must agree in *value*: constant
parameters make the whole expression a scalar column, length 1 on its own and broadcast wherever it meets a longer
column, while column parameters give a length-n one. Gating the same closed form, they must agree on every row.

A divergence (a parameter-order swap in the length-1 lit args, a non-bit-identical width recompute on the scalar path,
or a scalar path that stopped being a scalar) must fail here. `fast_path_context_test.py` pins the same equality in the
contexts where the broadcast target is not the whole frame.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl
import pytest
from hypothesis import given
from hypothesis import strategies as st

from tests._polars_compat import assert_series_equal
from tests._registry import ALL_SPECS, ULP_ABS_TOL, ULP_REL_TOL, compares_bit_exactly, moment_is_unimplemented

if TYPE_CHECKING:
    from tests._registry import DistSpec, Moment, Regime

_N_ROWS = 64

# Every distribution exposes these as closed forms (or, for Binomial entropy, a Rust support sum)
# derived from the validated parameters; `median` is excluded as it routes through `ppf` for the
# discrete families (covered by the value-keyed suite) rather than the moment validator.
_MOMENTS: tuple[Moment, ...] = ("mean", "variance", "std", "entropy")
_IMPLEMENTED_PAIRS = [
    pytest.param(spec, moment, id=f"{moment}-{spec.name}")
    for moment in _MOMENTS
    for spec in ALL_SPECS
    if not moment_is_unimplemented(spec.name, moment)
]


@pytest.mark.parametrize(("spec", "moment"), _IMPLEMENTED_PAIRS)
@given(data=st.data())
def test_moment_scalar_fast_path_matches_per_row(spec: DistSpec, moment: Moment, data: st.DataObject) -> None:
    """Constant scalar parameters and the equivalent per-row columns evaluate each moment identically."""
    params = data.draw(spec.param_strategy)
    frame = pl.DataFrame({"_": range(_N_ROWS)})

    fast = getattr(spec.build("scalar", params), moment)()
    per_row = getattr(spec.build("column", params), moment)()

    # The scalar path is a scalar column: length 1 on its own, whatever the frame height.
    assert frame.select(r=fast).height == 1
    # Selected beside the per-row column, polars broadcasts it, and then every row must agree.
    both = frame.select(fast=fast, per_row=per_row)
    assert both.height == _N_ROWS
    exact = compares_bit_exactly(spec.name, moment)
    assert_series_equal(
        both["fast"], both["per_row"], check_names=False, check_exact=exact, rel_tol=ULP_REL_TOL, abs_tol=ULP_ABS_TOL
    )


_MIXED_HEIGHTS = (1, 100, 5_000)
"""Frame heights to evaluate a mixed routing at: whether polars divides a column by a scalar exactly or as a multiply
by its reciprocal depends on the engine and on how it chunks the column."""

_MIXED_PAIRS = [
    pytest.param(spec, moment, id=f"{moment}-{spec.name}")
    for moment in _MOMENTS
    for spec in ALL_SPECS
    if len(spec.parameters) > 1 and not moment_is_unimplemented(spec.name, moment)
]


@pytest.mark.parametrize(("spec", "moment"), _MIXED_PAIRS)
@given(data=st.data())
def test_moment_mixed_routing_matches_the_scalar_one(spec: DistSpec, moment: Moment, data: st.DataObject) -> None:
    """Some parameters Python scalars and the rest frame columns evaluates each moment bit for bit as all scalars do.

    The columns are materialised, as a user's are: a `pl.repeat` one stays scalar-backed in polars and hides the case.
    """
    params = data.draw(spec.param_strategy)
    n_params = len(spec.parameters)
    as_column = data.draw(
        st.lists(st.booleans(), min_size=n_params, max_size=n_params).filter(lambda c: any(c) and not all(c))
    )
    height = data.draw(st.sampled_from(_MIXED_HEIGHTS))
    frame = pl.DataFrame(
        [
            pl.Series(p.column, [p.cast(v)] * height, dtype=p.dtype)
            for (p, v), column in zip(spec.pairs(params), as_column, strict=True)
            if column
        ]
    )

    regimes: tuple[Regime, ...] = tuple("name" if column else "scalar" for column in as_column)
    mixed = getattr(spec.build(regimes, params), moment)()
    scalar = getattr(spec.build("scalar", params), moment)()
    got = frame.select(mixed=mixed, scalar=scalar)
    assert_series_equal(got["mixed"], got["scalar"], check_names=False, check_exact=True)
