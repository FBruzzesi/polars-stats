"""Seeded output is frozen across releases: `sample` and `samples` against a committed golden file.

`docs/how-to/sampling.md` promises that seeded output stays the same from one release to the next, and
that changing a draw algorithm is a breaking change. This test enforces it: a change to any distribution's
seeded output fails here, in the pull request that makes it. Regenerating the golden file is the explicit
step that accepts the break, and the next release's notes lead with it:

    POLARS_STATS_UPDATE_SEEDED_DRAWS=1 uv run pytest tests/distributions/seeded_draws_test.py

A new distribution fails here too, until the regenerated file records its draws; that is not a break.

Each distribution draws at its registry `example` parameters, in the scalar spelling only:
`tests/property/sample_test.py` already holds the column spelling bit-equal to it.

Integers and booleans compare exactly, floats to a relative `1e-12`. A sampler that calls a transcendental function
goes through the platform's libm, which rounds the last bit differently on Linux and macOS, and Cauchy's
`loc + scale * tan(...)` can cancel that bit into dozens of ulps of a smaller result (measured: a relative
`1e-14`). A changed draw algorithm moves a draw by orders of magnitude more.
"""

from __future__ import annotations

import ast
import math
import os
from pathlib import Path

import polars as pl

from tests._registry import ALL_SPECS

GOLDEN = Path(__file__).with_name("seeded_draws.txt")
_UPDATE_ENV = "POLARS_STATS_UPDATE_SEEDED_DRAWS"
_SEED = 42
_ROWS = 16
_SIZE = 3
_REL_TOL = 1e-12


def _draws() -> dict[str, str]:
    """`repr` round-trips a float exactly, so the file records each draw as it was."""
    frame = pl.DataFrame({"row": range(_ROWS)})
    drawn: dict[str, str] = {}
    for spec in ALL_SPECS:
        dist = spec.build("scalar")
        out = frame.select(one=dist.sample(seed=_SEED), many=dist.samples(_SIZE, seed=_SEED))
        drawn[f"{spec.cls.__name__}.sample"] = repr(out["one"].to_list())
        drawn[f"{spec.cls.__name__}.samples"] = repr(out["many"].to_list())
    return drawn


def _same(recorded: object, drawn: object) -> bool:
    if isinstance(recorded, list) and isinstance(drawn, list):
        return len(recorded) == len(drawn) and all(map(_same, recorded, drawn))
    if isinstance(recorded, float) and isinstance(drawn, float):
        return math.isclose(recorded, drawn, rel_tol=_REL_TOL, abs_tol=0.0)
    return type(recorded) is type(drawn) and recorded == drawn


def test_seeded_draws_match_the_golden_file() -> None:
    drawn = _draws()
    if os.environ.get(_UPDATE_ENV):
        GOLDEN.write_text("".join(f"{key}: {value}\n" for key, value in drawn.items()))
    golden = {key: value for key, _, value in (line.partition(": ") for line in GOLDEN.read_text().splitlines())}

    changed = [
        key
        for key in golden.keys() & drawn.keys()
        if not _same(ast.literal_eval(golden[key]), ast.literal_eval(drawn[key]))
    ]
    assert not changed, f"seeded draws changed, a breaking change: {sorted(changed)}; see this module's docstring"
    assert drawn.keys() == golden.keys(), (
        f"not in {GOLDEN.name}: {sorted(drawn.keys() - golden.keys())}; "
        f"recorded but no longer drawn: {sorted(golden.keys() - drawn.keys())}"
    )
