# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "altair",
#     "marimo",
#     "polars-stats",
#     "scipy",
#     "wigglystuff",
# ]
# ///

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import math
    import timeit

    import altair as alt
    import marimo as mo
    import polars as pl
    import wigglystuff as wiggly
    from scipy import stats

    import polars_stats as ps

    return (
        alt,
        math,
        mo,
        pl,
        ps,
        stats,
        timeit,
        wiggly,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Explore polars-stats

    `polars-stats` gives you `scipy.stats`-style distributions as Polars expressions, with parameters that can be
    columns. This notebook is a tour: each section answers one question, and every widget re-runs the cells that
    depend on it.

    The running example is a small fleet of sensors read once a day. **You own the fleet**: edit any parameter in the
    table below, change the period or the seed, draw a drift, inject a spike, and every section follows.
    """)


@app.cell
def _(mo, pl):
    sensor_names = [
        "boiler",
        "freezer",
        "greenhouse",
        "server-room",
        "attic",
        "cellar",
        "lab",
        "garage",
    ]
    fleet_editor = mo.ui.data_editor(
        pl.DataFrame(
            {
                "sensor": sensor_names,
                "baseline": [65.0, -18.0, 24.0, 21.0, 28.0, 12.0, 20.0, 15.0],
                "noise": [1.5, 0.8, 2.0, 0.5, 3.0, 0.7, 0.3, 2.5],
                "alarm_rate": [2.0, 0.5, 1.5, 4.0, 1.0, 0.3, 0.8, 2.5],
                "fail_rate": [0.05, 0.02, 0.08, 0.01, 0.15, 0.03, 0.01, 0.10],
            }
        ),
        editable_columns=["baseline", "noise", "alarm_rate", "fail_rate"],
        label="The fleet: one row per sensor",
    )
    n_days = mo.ui.slider(start=7, stop=90, value=30, label="days", show_value=True)
    seed = mo.ui.number(start=0, stop=10_000, value=1, label="seed")
    mo.vstack([fleet_editor, mo.hstack([n_days, seed], justify="start", gap=2)])
    return fleet_editor, n_days, seed, sensor_names


@app.cell(hide_code=True)
def _(fleet_editor, mo, pl):
    fleet = fleet_editor.value.filter(
        (pl.col("noise") > 0) & (pl.col("alarm_rate") > 0) & pl.col("fail_rate").is_between(0, 1)
    )
    _quarantined = fleet_editor.value.join(fleet, on="sensor", how="anti")["sensor"].to_list()
    mo.callout(
        mo.md(
            f"Quarantined {', '.join(_quarantined)}: an invalid parameter raises for the whole query (section 9), "
            "so those rows are filtered out before scoring."
        ),
        kind="warn",
    ) if _quarantined else None
    return (fleet,)


@app.cell
def _(mo, n_days, sensor_names, wiggly):
    drift_sensor = mo.ui.dropdown(sensor_names, value="lab", label="drifting sensor")
    drift_curve = mo.ui.anywidget(
        wiggly.CurveEditor(
            points=[
                {"x": 1.0, "y": 0.0},
                {"x": n_days.value / 2, "y": 0.5},
                {"x": float(n_days.value), "y": 6.0},
            ],
            curve="monotone_x",
            x_bounds=(1.0, float(n_days.value)),
            y_bounds=(-8.0, 8.0),
            show_axes=True,
            width=600,
            height=220,
        )
    )
    mo.vstack(
        [
            mo.md("Drag the knots to draw how far one sensor drifts, in standard deviations, day by day."),
            drift_sensor,
            drift_curve,
        ]
    )
    return drift_curve, drift_sensor


@app.cell
def _(mo, n_days, sensor_names, wiggly):
    spike_size = mo.ui.anywidget(wiggly.TangleSlider(amount=12, min_value=0, max_value=80, step=1, digits=0))
    spike_day = mo.ui.anywidget(wiggly.TangleSlider(amount=12, min_value=1, max_value=n_days.value, step=1, digits=0))
    spike_sensor = mo.ui.anywidget(wiggly.TangleChoice(choices=sensor_names))
    mo.md(
        f"Inject a spike of {spike_size} standard deviations on day {spike_day} at the {spike_sensor} sensor "
        "(drag the numbers, click the name)."
    )
    return spike_day, spike_sensor, spike_size


@app.cell
def _(
    drift_curve,
    drift_sensor,
    fleet,
    n_days,
    pl,
    ps,
    seed,
    spike_day,
    spike_sensor,
    spike_size,
):
    _knots = drift_curve.value["samples"] or drift_curve.value["points"]
    drift = (
        pl.LazyFrame({"day": pl.int_range(1, n_days.value + 1, eager=True)})
        .with_columns(at=pl.col("day").cast(pl.Float64))
        .join_asof(
            pl.LazyFrame(_knots).select(at=pl.col("x"), drift=pl.col("y")).sort("at"),
            on="at",
            strategy="nearest",
        )
        .select("day", "drift")
    )

    readings = (
        fleet.lazy()
        .join(drift, how="cross", maintain_order="left_right")
        .with_columns(
            reading=ps.Normal(mu="baseline", sigma="noise").sample(seed=seed.value),
            alarms=ps.Poisson(rate="alarm_rate").sample(seed=seed.value + 1),
            failed=ps.Bernoulli(p="fail_rate").sample(seed=seed.value + 2),
        )
        .with_columns(
            reading=pl.when(
                (pl.col("sensor") == spike_sensor.value["choice"]) & (pl.col("day") == spike_day.value["amount"])
            )
            .then(pl.col("baseline") + spike_size.value["amount"] * pl.col("noise"))
            .when(pl.col("sensor") == drift_sensor.value)
            .then(pl.col("reading") + pl.col("drift") * pl.col("noise"))
            .otherwise("reading")
        )
        .drop("drift")
        .collect()
    )
    readings
    return (readings,)


@app.cell(hide_code=True)
def _(fleet, mo, readings):
    mo.md(f"""
    {readings.height} readings: {fleet.height} sensors, {readings["day"].n_unique()} days each, every one drawn
    from its own row's `Normal(mu="baseline", sigma="noise")`, with no NumPy in sight.

    ## 1. Every row its own distribution

    Pass a column name where a number would go, and each row gets its own distribution. Below, each sensor's density
    is drawn from its own parameters, with that sensor's readings as ticks underneath. See
    [Use column-valued parameters](https://fbruzzesi.github.io/polars-stats/how-to/column-parameters/).
    """)


@app.cell
def _(alt, fleet, pl, ps, readings):
    _curves = (
        fleet.lazy()
        .join(pl.LazyFrame({"t": pl.linear_space(-4.0, 4.0, 81, eager=True)}), how="cross")
        .with_columns(x=pl.col("baseline") + pl.col("t") * pl.col("noise"))
        .select("sensor", "x", density=ps.Normal(mu="baseline", sigma="noise").pdf("x"))
    )
    _ticks = readings.lazy().select("sensor", x="reading")
    _frame = pl.concat([_curves, _ticks], how="diagonal").collect()
    _base = alt.Chart().encode(x=alt.X("x:Q", title=None, scale=alt.Scale(zero=False)))
    (
        alt.layer(
            _base.mark_line().encode(y=alt.Y("density:Q", title="density")).transform_filter("isValid(datum.density)"),
            _base.mark_tick(color="firebrick", thickness=1)
            .encode(y=alt.value(110))
            .transform_filter("!isValid(datum.density)"),
            data=_frame,
        )
        .properties(width=170, height=110)
        .facet(facet=alt.Facet("sensor:N", title=None), columns=4)
        .resolve_scale(x="independent", y="independent")
    )


@app.cell
def _(pl, ps, readings):
    readings.lazy().select(
        "sensor",
        "day",
        "reading",
        own_sensor=ps.Normal(mu="baseline", sigma="noise").pdf("reading"),
        whole_fleet=ps.Normal(mu=pl.col("reading").mean(), sigma=pl.col("reading").std()).pdf("reading"),
    ).head(4).collect()


@app.cell(hide_code=True)
def _(mo, pl, readings, stats):
    def _scipy_version():
        frame = readings.lazy().select("sensor", "day", "reading", "baseline", "noise").collect()
        density = stats.norm(loc=frame["baseline"].to_numpy(), scale=frame["noise"].to_numpy()).pdf(
            frame["reading"].to_numpy()
        )
        return frame.with_columns(pl.Series("own_sensor", density)).head(4)

    mo.vstack(
        [
            mo.md(
                "`own_sensor` uses column parameters, `whole_fleet` one distribution fitted with two Polars "
                "aggregations: same API, scalar or column."
            ),
            mo.accordion({"The same score with scipy.stats": mo.show_code(_scipy_version())}),
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 2. How unusual is this reading?

    A two-sided p-value is `2 * min(cdf, sf)`. The heatmap colours every reading by how surprising it is, and outlines
    those below `alpha`. Click cells to inspect them.
    """)


@app.cell
def _(math, pl, ps, readings):
    own = ps.Normal(mu="baseline", sigma="noise")
    scored = readings.lazy().with_columns(
        p_value=2 * pl.min_horizontal(own.cdf("reading"), own.sf("reading")),
        surprise=-(math.log(2) + pl.min_horizontal(own.log_cdf("reading"), own.log_sf("reading"))) / math.log(10),
    )
    return own, scored


@app.cell
def _(mo):
    alpha = mo.ui.slider(steps=[1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 0.05, 0.1], value=1e-3, label="alpha", show_value=True)
    alpha
    return (alpha,)


@app.cell
def _(alpha, alt, mo, pl, scored):
    _frame = scored.with_columns(flagged=pl.col("p_value") < alpha.value).collect()
    heatmap = mo.ui.altair_chart(
        alt.Chart(_frame)
        .mark_rect()
        .encode(
            x=alt.X("day:O"),
            y=alt.Y("sensor:N", title=None),
            color=alt.Color(
                "surprise:Q", title="-log10 p", scale=alt.Scale(scheme="oranges", domain=[0, 8], clamp=True)
            ),
            stroke=alt.condition("datum.flagged", alt.value("black"), alt.value(None)),
            strokeWidth=alt.value(2),
            tooltip=["sensor", "day", "reading", "p_value"],
        )
        .properties(width="container", height=220),
    )
    mo.vstack(
        [
            mo.md(
                f"At `alpha = {alpha.value:g}`, **{_frame['flagged'].sum()}** of {_frame.height} readings are flagged."
            ),
            heatmap,
        ]
    )
    return (heatmap,)


@app.cell
def _(heatmap, mo):
    _picked = heatmap.value
    _picked.select("sensor", "day", "reading", "baseline", "noise", "p_value", "surprise") if len(_picked) else mo.md(
        "_Click a cell, or shift-click several, to list them here._"
    )


@app.cell(hide_code=True)
def _(mo, wiggly):
    distance = mo.ui.anywidget(wiggly.TangleSlider(amount=30, min_value=0, max_value=60, step=0.5, digits=1))
    return (distance,)


@app.cell(hide_code=True)
def _(distance, mo):
    mo.md(f"""
    ## 3. When the probability underflows

    Take three readings at {distance}, that plus 5 and that plus 10 standard deviations above their baseline (drag
    the number). Far enough out, `sf` is smaller than the smallest positive double, so it rounds to `0.0` and ranking
    by it ties. `log_sf` computes the logarithm directly and keeps them apart.
    """)


@app.cell
def _(distance, mo, pl, ps):
    _z = distance.value["amount"]
    standard = ps.Normal(mu=0.0, sigma=1.0)
    _ranked = (
        pl.LazyFrame({"z": [_z, _z + 5.0, _z + 10.0]})
        .with_columns(sf=standard.sf("z"), log_sf=standard.log_sf("z"))
        .with_columns(
            rank_by_sf=pl.col("sf").rank("min"),
            rank_by_log_sf=pl.col("log_sf").rank("min"),
        )
        .collect()
    )
    mo.ui.table(
        _ranked,
        format_mapping={"sf": "{:.3e}", "log_sf": "{:.1f}"},
        selection=None,
    )
    return (standard,)


@app.cell
def _(alt, distance, math, pl, standard):
    _curve = (
        pl.LazyFrame({"z": pl.linear_space(0.0, 70.0, 281, eager=True)})
        .select(
            "z",
            log10_of_sf=standard.sf("z").log10(),
            log_sf_over_ln10=standard.log_sf("z") / math.log(10),
        )
        .unpivot(index="z", variable_name="computed as")
        .filter(pl.col("value").is_finite())
        .collect()
    )
    (
        alt.Chart(_curve)
        .mark_line()
        .encode(x=alt.X("z:Q", title="standard deviations above baseline"), y=alt.Y("value:Q", title="log10 of sf"))
        .encode(color="computed as:N", strokeDash="computed as:N")
        + alt.Chart(pl.DataFrame({"z": [distance.value["amount"]]})).mark_rule(color="gray").encode(x="z:Q")
    ).properties(width="container", height=220)


@app.cell(hide_code=True)
def _(mo, pl, standard):
    _first_zero = (
        pl.LazyFrame({"z": pl.linear_space(30.0, 40.0, 10_001, eager=True)})
        .filter(standard.sf("z") == 0.0)
        .select(pl.col("z").min())
        .collect()
        .item()
    )
    mo.md(f"""
    `log10(sf)` stops at {_first_zero:.2f} standard deviations, where `sf` first returns `0.0`; `log_sf` carries on.
    **Use the `log_*` methods for anything you rank, sum or multiply.** See
    [Numerical accuracy](https://fbruzzesi.github.io/polars-stats/explanation/accuracy/).
    """)


@app.cell(hide_code=True)
def _(drift_sensor, mo, sensor_names):
    focus = mo.ui.radio(sensor_names, value=drift_sensor.value, inline=True, label="sensor")
    band_q = mo.ui.range_slider(
        steps=[
            0.001,
            0.005,
            0.01,
            0.025,
            0.05,
            0.1,
            0.25,
            0.5,
            0.75,
            0.9,
            0.95,
            0.975,
            0.99,
            0.995,
            0.999,
        ],
        value=[0.025, 0.975],
        label="band quantiles",
        show_value=True,
    )
    mo.vstack(
        [
            mo.md(r"""
    ## 4. Where should each sensor's alert threshold be?

    The quantile functions turn a probability back into a reading, per sensor: `ppf(q)` gives the band edges, and
    `isf(alpha / 2)` the upper edge of the test in section 2. The drifting sensor walks out of its band.
    """),
            focus,
            band_q,
        ]
    )
    return band_q, focus


@app.cell(hide_code=True)
def _(fleet, focus, mo, pl):
    _rows = fleet.filter(pl.col("sensor") == focus.value)
    mo.stop(
        _rows.is_empty(),
        mo.callout(
            mo.md(f"**{focus.value}** is quarantined: fix its row in the fleet table."),
            kind="warn",
        ),
    )
    focus_row = _rows.row(0, named=True)
    return (focus_row,)


@app.cell
def _(alpha, alt, band_q, focus_row, mo, own, pl, readings):
    _low, _high = band_q.value
    _band = (
        readings.lazy()
        .filter(pl.col("sensor") == focus_row["sensor"])
        .select(
            "day",
            "reading",
            lower=own.ppf(_low),
            upper=own.ppf(_high),
            threshold=own.isf(alpha.value / 2),
        )
        .collect()
    )
    _outside = _band.select(
        ((pl.col("reading") < pl.col("lower")) | (pl.col("reading") > pl.col("upper"))).sum()
    ).item()
    _base = alt.Chart(_band).encode(x=alt.X("day:Q", title="day"))
    mo.vstack(
        [
            mo.md(
                f"**{focus_row['sensor']}**: {_outside} of {_band.height} days outside the {_high - _low:.1%} band, "
                f"where {(1 - _high + _low) * _band.height:.1f} are expected by chance."
            ),
            (
                _base.mark_area(opacity=0.2).encode(
                    y=alt.Y("lower:Q", title="reading", scale=alt.Scale(zero=False)),
                    y2="upper:Q",
                )
                + alt.Chart(_band).mark_rule(strokeDash=[4, 4], color="firebrick").encode(y="mean(threshold):Q")
                + _base.mark_line(point=True).encode(y="reading:Q", tooltip=["day", "reading"])
            ).properties(width="container", height=240),
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    count = mo.ui.slider(start=0, stop=15, value=3, label="k", show_value=True)
    mo.vstack(
        [
            mo.md(r"""
    ## 5. Counting events

    Each sensor raises alarms at its own `alarm_rate`, a `Poisson` count. The discrete half of the API has one trap:
    `sf(k)` is P(X > k), so "at least k" is `sf(k - 1)`. Move `k` and compare.
    """),
            count,
        ]
    )
    return (count,)


@app.cell
def _(alt, count, focus_row, mo, pl, ps):
    _rate = focus_row["alarm_rate"]
    _alarms = ps.Poisson(rate=_rate)
    _k = count.value
    _bars = (
        pl.LazyFrame({"k": pl.int_range(0, 16, eager=True)})
        .with_columns(
            pmf=_alarms.pmf("k"),
            side=pl.when(pl.col("k") > _k)
            .then(pl.lit("more than k"))
            .when(pl.col("k") == _k)
            .then(pl.lit("exactly k"))
            .otherwise(pl.lit("fewer")),
        )
        .collect()
    )
    _tails = pl.select(
        more_than=_alarms.sf(pl.lit(_k)),
        at_least=_alarms.sf(pl.lit(_k - 1)),
        threshold_99=_alarms.ppf(0.99),
    ).row(0, named=True)
    mo.vstack(
        [
            mo.md(
                f"**{focus_row['sensor']}** (`alarm_rate = {_rate}`): "
                f"P(X > {_k}) = `sf({_k})` = {_tails['more_than']:.4f}, "
                f"P(X ≥ {_k}) = `sf({_k - 1})` = {_tails['at_least']:.4f}. A 99% count threshold is "
                f"`ppf(0.99)` = {_tails['threshold_99']:.0f}: alert on `>`, since P(X ≥ it) can exceed 1%."
            ),
            alt.Chart(_bars)
            .mark_bar()
            .encode(
                x=alt.X("k:O", title="alarms in a day"),
                y=alt.Y("pmf:Q"),
                color=alt.Color(
                    "side:N",
                    scale=alt.Scale(
                        domain=["fewer", "exactly k", "more than k"],
                        range=["#cbd5e1", "#f59e0b", "#b45309"],
                    ),
                ),
            )
            .properties(width="container", height=200),
        ]
    )


@app.cell(hide_code=True)
def _(mo, wiggly):
    pad = mo.ui.anywidget(
        wiggly.Slider2D(
            x=3.0,
            y=27.0,
            x_bounds=(0.0, 30.0),
            y_bounds=(0.0, 120.0),
            width=240,
            height=240,
        )
    )
    mo.md(r"""
    ## 6. How sure are we about a failure rate?

    Each sensor runs a daily self-test. With a flat prior, `f` failures and `n` passes give the posterior failure rate
    `Beta(1 + f, 1 + n)`. Drag the dot: right for more failures, up for more passes.
    """)
    return (pad,)


@app.cell
def _(alt, mo, pad, pl, ps):
    _failures, _passes = round(pad.value["x"]), round(pad.value["y"])
    _posterior = ps.Beta(a=1.0 + _failures, b=1.0 + _passes)
    _summary = pl.select(
        mean=_posterior.mean(),
        lower=_posterior.ppf(0.05),
        upper=_posterior.ppf(0.95),
        edge=_posterior.ppf(0.9999),
    ).row(0, named=True)
    _curve = (
        pl.LazyFrame({"rate": pl.linear_space(0.0, _summary["edge"], 401, eager=True)})
        .with_columns(density=_posterior.pdf("rate"))
        .with_columns(inside=pl.col("rate").is_between(_summary["lower"], _summary["upper"]))
        .collect()
    )
    _base = alt.Chart(_curve).encode(x=alt.X("rate:Q", title="failure rate"))
    _chart = (
        _base.mark_area(opacity=0.3).encode(y="density:Q").transform_filter("datum.inside")
        + _base.mark_line().encode(y=alt.Y("density:Q", title="posterior density"))
    ).properties(width=420, height=200)
    _text = mo.md(
        f"**{_failures}** failures, **{_passes}** passes: mean {_summary['mean']:.3f}, 90% interval "
        f"[{_summary['lower']:.3f}, {_summary['upper']:.3f}]."
    )
    mo.hstack([pad, mo.vstack([_text, _chart])], justify="start", gap=2)


@app.cell
def _(pl, ps, readings):
    _counts = (
        readings.lazy()
        .group_by("sensor")
        .agg(
            pl.col("fail_rate").first(),
            failures=pl.col("failed").sum(),
            passes=(~pl.col("failed")).sum(),
        )
    )
    _posterior = ps.Beta(a=1.0 + pl.col("failures"), b=1.0 + pl.col("passes"))
    _counts.with_columns(
        mean=_posterior.mean(),
        lower=_posterior.ppf(0.05),
        upper=_posterior.ppf(0.95),
    ).sort("lower", "sensor", descending=[True, False]).collect()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The same posterior for the whole fleet, from its simulated self-tests, sorted by the lower bound: the sensors we
    are surest are bad come first, and `fail_rate` is the truth you set in the table.

    **polars-stats does not fit distributions.** Polars aggregations compute the parameters, and that is usually all
    fitting needs.
    """)


@app.cell(hide_code=True)
def _(mo, sensor_names):
    plan_sensor = mo.ui.dropdown(sensor_names, value=sensor_names[0], label="keep sensor")
    engine = mo.ui.radio(
        ["in-memory", "streaming"],
        value="streaming",
        inline=True,
        label="engine",
    )
    mo.vstack(
        [
            mo.md(r"""
    ## 7. Does it stay lazy?

    Every method returns a `pl.Expr`, so the optimiser sees through it. Score every reading, then keep one sensor:
    """),
            mo.hstack([plan_sensor, engine], justify="start", gap=2),
        ]
    )
    return engine, plan_sensor


@app.cell
def _(engine, pl, plan_sensor, scored):
    one_sensor = scored.filter(pl.col("sensor") == plan_sensor.value)
    plan = one_sensor.explain(engine=engine.value)
    kept = one_sensor.collect(engine=engine.value)
    assert kept.equals(one_sensor.collect(engine="in-memory" if engine.value == "streaming" else "streaming"))
    return kept, plan


@app.cell(hide_code=True)
def _(engine, kept, mo, plan):
    _below = plan.find("FILTER") > plan.find("WITH_COLUMNS") >= 0
    mo.vstack(
        [
            mo.plain_text(plan),
            mo.md(f"""
    The plan prints top-down, so the line nearer the bottom runs first: the `FILTER` sits
    **{"below" if _below else "above"}** the `WITH_COLUMNS` holding the plugin call, and only {kept.height} rows are
    scored. The `{engine.value}` engine and the other one return the same frame. See
    [Compose in lazy pipelines](https://fbruzzesi.github.io/polars-stats/how-to/lazy-pipelines/), and the post
    *Where the plan stops* on the [blog](https://fbruzzesi.github.io/polars-stats/blog/).
    """),
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    size = mo.ui.slider(start=1, stop=8, value=3, label="size", show_value=True)
    draw_seed = mo.ui.number(start=0, stop=10_000, value=42, label="seed")
    unseeded = mo.ui.switch(label="seed=None")
    redraw = mo.ui.button(label="draw again")
    mo.vstack(
        [
            mo.md(r"""
    ## 8. Simulate, reproducibly

    `samples(size, seed)` draws `size` values per row. Grow `size`: the earlier draws stay put. Change the seed:
    everything moves. Switch to `seed=None` and every redraw differs.
    """),
            mo.hstack([size, draw_seed, unseeded, redraw], justify="start", gap=2),
        ]
    )
    return draw_seed, redraw, size, unseeded


@app.cell
def _(draw_seed, fleet, own, pl, redraw, size, unseeded):
    _seed = None if unseeded.value else draw_seed.value
    _ = redraw.value
    fleet.lazy().select(
        "sensor", draws=own.samples(size.value, seed=_seed).arr.to_struct([f"draw_{i + 1}" for i in range(size.value)])
    ).unnest("draws").with_columns(pl.selectors.starts_with("draw_").round(2)).collect()


@app.cell(hide_code=True)
def _(mo, wiggly):
    n_draws = mo.ui.anywidget(
        wiggly.PlaySlider(value=10, min_value=10, max_value=2_000, step=10, interval_ms=150, width=500)
    )
    mo.vstack(
        [
            mo.md(
                "Press play: more draws for the focus sensor from section 4, and the histogram settles on its density."
            ),
            n_draws,
        ]
    )
    return (n_draws,)


@app.cell
def _(alt, focus_row, mo, n_draws, pl, ps):
    _params = focus_row
    _dist = ps.Normal(mu=_params["baseline"], sigma=_params["noise"])
    _n = int(n_draws.value["value"])
    _draws = pl.select(pl.repeat(None, n=_n, dtype=pl.Null()), eager=False).select(draw=_dist.sample(seed=7)).collect()
    _grid = (
        pl.LazyFrame({"x": pl.linear_space(-4.0, 4.0, 161, eager=True) * _params["noise"] + _params["baseline"]})
        .with_columns(density=_dist.pdf("x"))
        .collect()
    )
    mo.vstack(
        [
            mo.md(f"**{_n}** draws from {_params['sensor']}'s distribution."),
            (
                alt.Chart(_draws)
                .transform_bin(["start", "end"], "draw", bin=alt.Bin(maxbins=40))
                .transform_aggregate(count="count()", groupby=["start", "end"])
                .transform_joinaggregate(total="sum(count)")
                .transform_calculate(density="datum.count / datum.total / (datum.end - datum.start)")
                .mark_bar(opacity=0.5)
                .encode(
                    x=alt.X("start:Q", title="reading", scale=alt.Scale(zero=False)),
                    x2="end:Q",
                    y=alt.Y("density:Q"),
                )
                + alt.Chart(_grid).mark_line(color="firebrick").encode(x="x:Q", y="density:Q")
            ).properties(width="container", height=220),
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    bad_sigma = mo.ui.number(start=-5.0, stop=5.0, step=0.5, value=-1.0, label="sigma")
    null_mu = mo.ui.switch(label="null mu on the second row")
    mo.vstack(
        [
            mo.md(r"""
    ## 9. What goes wrong, loudly

    A null parameter or evaluation point gives `null` on that row only. An invalid value raises `ComputeError` for
    the whole query instead of a silent null. Try a positive, zero and negative `sigma`, and a null `mu`.
    """),
            mo.hstack([bad_sigma, null_mu], justify="start", gap=2),
        ]
    )
    return bad_sigma, null_mu


@app.cell
def _(bad_sigma, mo, null_mu, pl, ps):
    _frame = pl.LazyFrame(
        {"mu": [20.0, None if null_mu.value else 20.0, 20.0], "reading": [20.2, 20.2, None]},
        schema={"mu": pl.Float64, "reading": pl.Float64},
    )
    try:
        _outcome = _frame.with_columns(density=ps.Normal(mu="mu", sigma=bad_sigma.value).pdf("reading")).collect()
    except pl.exceptions.ComputeError as exc:
        _outcome = mo.callout(mo.md(f"`ComputeError`: {str(exc).splitlines()[0]}"), kind="danger")
    _outcome


@app.cell(hide_code=True)
def _(mo):
    bench_rows = mo.ui.dropdown(
        {"1 thousand": 1_000, "10 thousand": 10_000, "100 thousand": 100_000, "1 million": 1_000_000},
        value="1 million",
        label="rows",
    )
    run_benchmark = mo.ui.run_button(label="Run the benchmark")
    mo.vstack(
        [
            mo.md(r"""
    See [Handle nulls and errors](https://fbruzzesi.github.io/polars-stats/how-to/nulls-and-errors/) and
    [Parameters and contracts](https://fbruzzesi.github.io/polars-stats/reference/parameters-and-contracts/).

    ## 10. Is it fast?

    Your machine, your numbers: column parameters, `polars-stats` against scipy's frozen distributions, best of five
    runs. Try a small frame too. The full grid and its caveats are on the
    [Performance](https://fbruzzesi.github.io/polars-stats/performance/) page.
    """),
            mo.hstack([bench_rows, run_benchmark], justify="start", gap=2),
        ]
    )
    return bench_rows, run_benchmark


@app.cell
def _(bench_rows, mo, pl, ps, run_benchmark, stats, timeit):
    mo.stop(not run_benchmark.value, mo.md("_Press the button to time it on this machine._"))

    _frame = (
        pl.select(pl.repeat(None, n=bench_rows.value, dtype=pl.Null()), eager=False)
        .select(
            mu=ps.Normal(mu=20.0, sigma=3.0).sample(seed=21),
            sigma=ps.Gamma(shape=4.0, rate=8.0).sample(seed=22),
            x=ps.Normal(mu=20.0, sigma=3.0).sample(seed=23),
        )
        .collect()
    )
    _mu, _sigma, _x = (_frame[c].to_numpy() for c in ("mu", "sigma", "x"))
    _lazy = _frame.lazy()
    _dist = ps.Normal(mu="mu", sigma="sigma")
    _cases = {
        "cdf": (
            lambda: _lazy.select(_dist.cdf("x")).collect(),
            lambda: stats.norm(loc=_mu, scale=_sigma).cdf(_x),
        ),
        "sample": (
            lambda: _lazy.select(_dist.sample(seed=1)).collect(),
            lambda: stats.norm(loc=_mu, scale=_sigma).rvs(random_state=1),
        ),
    }
    _timings = pl.DataFrame(
        [
            {
                "method": method,
                "polars_stats_ms": 1e3 * min(timeit.repeat(ours, number=1, repeat=5)),
                "scipy_ms": 1e3 * min(timeit.repeat(theirs, number=1, repeat=5)),
            }
            for method, (ours, theirs) in _cases.items()
        ]
    ).with_columns(speedup=pl.col("scipy_ms") / pl.col("polars_stats_ms"))
    mo.vstack(
        [mo.md(f"{bench_rows.value:,} rows, Polars thread pool of **{pl.thread_pool_size()}** threads."), _timings]
    )


@app.cell(hide_code=True)
def _(mo, pl, ps):
    _empty_draws = pl.select(ps.Normal().samples(5, seed=1)).height
    mo.md(f"""
    ## 11. Where it stops

    * **No fitting (MLE).** Aggregate with Polars and pass the result in, as in section 6.
    * **No categorical or multivariate distributions.**
    * **A sampler draws once per row.** `pl.select(ps.Normal().samples(5, seed=1))` returns {_empty_draws} rows:
      start from a frame with one row per draw, as section 8 does. See
      [Sample reproducibly](https://fbruzzesi.github.io/polars-stats/how-to/sampling/#draw-without-a-frame).
    """)


if __name__ == "__main__":
    app.run()
