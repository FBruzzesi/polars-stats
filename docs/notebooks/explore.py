# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "altair",
#     "great-tables",
#     "marimo",
#     "polars",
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
    import great_tables as gt
    import marimo as mo
    import polars as pl
    import wigglystuff as wiggly
    from scipy import stats

    import polars_stats as ps

    return alt, gt, math, mo, pl, ps, stats, timeit, wiggly


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Explore polars-stats

    [`polars-stats`](https://github.com/FBruzzesi/polars-stats) puts probability distributions inside Polars queries.

    Build a distribution, such as `ps.Normal(mu=0.0, sigma=1.0)`. Its methods return Polars expressions, so you can
    use them anywhere an expression goes: `select`, `with_columns`, `filter`, eager or lazy.
    Any parameter can be a number, a column name or an expression, so each row can have its own distribution.

    | You want | Method |
    |:---|:---|
    | how likely a value is | `pdf(x)` (continuous), `pmf(k)` (discrete) |
    | the probability of a value at most `x`, or above it | `cdf(x)`, `sf(x)` |
    | the value below which a fraction `q` falls, or above which | `ppf(q)`, `isf(q)` |
    | the logarithm of these, accurate far in the tails | `log_{pdf,pmf,cdf,sf}` |
    | random draws | `sample(seed)`, `samples(size, seed)` |
    | summaries | `mean()`, `variance()`, `std()`, `median()`, `entropy()` |

    This tour has eleven short sections. Each section answers one day-one question in a few lines of code, and links
    to the docs page with the details. Everything is live: when you change a widget, every cell that uses it runs
    again.
    """)


@app.cell(hide_code=True)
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
    readings_seed = mo.ui.number(start=0, stop=10_000, step=1, value=1, label="seed")
    mo.vstack(
        [
            mo.md(r"""
    ## The running example: a fleet of sensors

    Eight sensors each send one reading a day. Each row of the table describes one sensor. You can edit any number
    in it:
    * `baseline`: the mean reading of a healthy sensor.
    * `noise`: how far its readings scatter around the baseline (the standard deviation).
    * `alarm_rate`: the mean number of alarms it raises in a day.
    * `fail_rate`: the probability that its daily self-test fails.
    """),
            fleet_editor,
            mo.hstack([n_days, readings_seed], justify="start", gap=2),
        ]
    )
    return fleet_editor, n_days, readings_seed, sensor_names


@app.cell(hide_code=True)
def _(fleet_editor, mo, pl):
    fleet = fleet_editor.value.filter(
        (pl.col("noise") > 0) & (pl.col("alarm_rate") > 0) & pl.col("fail_rate").is_between(0, 1)
    )
    _quarantined = fleet_editor.value.join(fleet, on="sensor", how="anti")["sensor"].to_list()
    mo.callout(
        mo.md(
            f"Left out: {', '.join(_quarantined)}. `noise` and `alarm_rate` must be positive, and `fail_rate` must be "
            "between 0 and 1. An invalid parameter makes the whole query raise an error (section 9), so the notebook "
            "drops these rows first."
        ),
        kind="warn",
    ) if _quarantined else None
    return (fleet,)


@app.cell(hide_code=True)
def _(mo, sensor_names, wiggly):
    drift_sensor = mo.ui.dropdown(sensor_names, value="lab", label="drifting sensor")
    drift_shape = mo.ui.radio(["step", "ramp", "fouling"], value="ramp", inline=True, label="shape")
    drift_start = mo.ui.anywidget(wiggly.TangleSlider(amount=10, min_value=1, max_value=90, step=1, digits=0))
    drift_size = mo.ui.anywidget(wiggly.TangleSlider(amount=6, min_value=1, max_value=12, step=0.5, digits=1))
    spike_size = mo.ui.anywidget(wiggly.TangleSlider(amount=12, min_value=0, max_value=80, step=1, digits=0))
    spike_day = mo.ui.anywidget(wiggly.TangleSlider(amount=12, min_value=1, max_value=90, step=1, digits=0))
    spike_sensor = mo.ui.anywidget(wiggly.TangleChoice(choices=sensor_names))
    mo.vstack(
        [
            mo.md(r"""
    ### Plant two anomalies

    A healthy fleet gives the later sections nothing to find, so plant two faults.

    The first fault is a **drift**. From a start day on, the readings of one sensor move away from its baseline. The
    offset is in standard deviations: 6 means six times the `noise` of that sensor. Pick one of three shapes:

    * **step**: the full offset arrives on the start day and stays, as after a knock or a wrong recalibration.
    * **ramp**: the offset grows by the same amount each day and reaches its full size on the last day, like a sensor
      that ages at a constant rate.
    * **fouling**: the offset grows for a week, goes back to zero when someone cleans the sensor, and then grows
      again, like a sensor whose surface collects dirt between weekly cleanings.
    """),
            mo.hstack([drift_sensor, drift_shape], justify="start", gap=2),
            mo.md(
                f"The drift starts on day {drift_start} and reaches {drift_size} standard deviations. The second fault "
                f"is a one-day **spike** of {spike_size} standard deviations on day {spike_day} at the {spike_sensor} "
                "sensor. Drag a number to change it. Click the name to change the sensor."
            ),
        ]
    )
    return drift_sensor, drift_shape, drift_size, drift_start, spike_day, spike_sensor, spike_size


@app.cell(hide_code=True)
def _(alt, drift_sensor, drift_shape, drift_size, drift_start, mo, n_days, pl):
    _start, _size, _last = int(drift_start.value["amount"]), drift_size.value["amount"], n_days.value
    _cleaning_every = 7
    _since_start = pl.col("day") - _start
    _growth = {
        "step": pl.lit(1.0),
        "ramp": (_since_start / max(_last - _start, 1)).clip(upper_bound=1.0),
        "fouling": (_since_start % _cleaning_every) / (_cleaning_every - 1),
    }
    drift = pl.when(_since_start >= 0).then(_size * _growth[drift_shape.value]).otherwise(0.0)

    _shape_story = {
        "step": f"jumps by {_size:g} standard deviations on day {_start} and stays there",
        "ramp": f"starts drifting on day {_start} and reaches {_size:g} standard deviations on day {_last}",
        "fouling": (
            f"starts fouling on day {_start}, reaches {_size:g} standard deviations after {_cleaning_every - 1} days "
            "and drops back to zero at each weekly cleaning"
        ),
    }
    _story = (
        f"**{drift_sensor.value}** {_shape_story[drift_shape.value]}."
        if _start <= _last
        else f"**{drift_sensor.value}** would start drifting on day {_start}, after the last day ({_last}): no drift."
    )
    _preview = pl.select(day=pl.int_range(1, _last + 1)).with_columns(drift=drift)
    mo.vstack(
        [
            mo.md(_story),
            alt.Chart(_preview)
            .mark_line(interpolate="step-after" if drift_shape.value == "step" else "linear")
            .encode(
                x=alt.X("day:Q", scale=alt.Scale(domain=[1, _last])),
                y=alt.Y("drift:Q", title="offset (standard deviations)"),
            )
            .properties(width="container", height=120),
        ]
    )
    return (drift,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Simulate the readings

    The next cell has the first polars-stats code. `ps.Normal(mu="baseline", sigma="noise").sample(seed=...)` draws
    one reading per row. The parameters are column names, so each row draws from the `Normal` of its own sensor.

    In the same way, `Poisson` draws the daily alarm counts and `Bernoulli` draws the self-test results. Then plain
    Polars adds the two faults. `drift` is the offset that you set above, as an expression of `day`.
    """)


@app.cell
def _(
    drift,
    drift_sensor,
    fleet,
    n_days,
    pl,
    ps,
    readings_seed,
    spike_day,
    spike_sensor,
    spike_size,
):
    _seed = int(readings_seed.value or 0)
    readings = (
        fleet.lazy()
        .join(
            pl.LazyFrame({"day": pl.int_range(1, n_days.value + 1, eager=True)}),
            how="cross",
            maintain_order="left_right",
        )
        .with_columns(
            reading=ps.Normal(mu="baseline", sigma="noise").sample(seed=_seed),
            alarms=ps.Poisson(rate="alarm_rate").sample(seed=_seed + 1),
            failed=ps.Bernoulli(p="fail_rate").sample(seed=_seed + 2),
        )
        .with_columns(
            reading=pl.when(
                (pl.col("sensor") == spike_sensor.value["choice"]) & (pl.col("day") == spike_day.value["amount"])
            )
            .then(pl.col("baseline") + spike_size.value["amount"] * pl.col("noise"))
            .when(pl.col("sensor") == drift_sensor.value)
            .then(pl.col("reading") + drift * pl.col("noise"))
            .otherwise("reading")
        )
        .collect()
    )
    readings
    return (readings,)


@app.cell(hide_code=True)
def _(
    drift_sensor,
    drift_shape,
    fleet,
    mo,
    n_days,
    readings,
    spike_day,
    spike_sensor,
    spike_size,
):
    _spike_day = int(spike_day.value["amount"])
    _spike = (
        f"a {spike_size.value['amount']:.0f} standard deviation spike at {spike_sensor.value['choice']} on day "
        f"{_spike_day}"
        if _spike_day <= n_days.value
        else f"no spike, since day {_spike_day} comes after the last day ({n_days.value})"
    )
    mo.md(f"""
    {readings.height} readings ({fleet.height} sensors over {n_days.value} days), with {drift_sensor.value} drifting
    ({drift_shape.value}) and {_spike}.

    ## 1. Every row its own distribution

    Pass a column name instead of a number, and each row gets its own distribution. Each chart shows the density of
    one sensor, `Normal(mu="baseline", sigma="noise").pdf(x)`, with the readings of that sensor as red ticks below.
    See
    [Use column-valued parameters](https://fbruzzesi.github.io/polars-stats/how-to/column-parameters/).
    """)


@app.cell
def _(alt, fleet, pl, ps, readings):
    _curves = (
        fleet.lazy()
        .join(
            pl.LazyFrame({"t": pl.linear_space(-4.0, 4.0, 81, eager=True)}),
            how="cross",
        )
        .with_columns(x=pl.col("baseline") + pl.col("t") * pl.col("noise"))
        .select(
            "sensor",
            "x",
            density=ps.Normal(mu="baseline", sigma="noise").pdf("x"),
        )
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
        density_own_sensor=ps.Normal(mu="baseline", sigma="noise").pdf("reading"),
        density_whole_fleet=ps.Normal(mu=pl.col("reading").mean(), sigma=pl.col("reading").std()).pdf("reading"),
    ).head(4).collect()


@app.cell(hide_code=True)
def _(mo, pl, readings, stats):
    _frame = readings.select("sensor", "day", "reading", "baseline", "noise")
    _density = stats.norm(loc=_frame["baseline"].to_numpy(), scale=_frame["noise"].to_numpy()).pdf(
        _frame["reading"].to_numpy()
    )
    scipy_view = mo.show_code(_frame.with_columns(pl.Series("density_own_sensor", _density)).head(4))
    return (scipy_view,)


@app.cell(hide_code=True)
def _(mo, scipy_view):
    mo.vstack(
        [
            mo.md(r"""
    `density_own_sensor` scores each reading against the distribution of its own sensor. `density_whole_fleet` scores
    it against one Normal fitted to all readings. The parameters of that Normal are two Polars aggregations, `mean()`
    and `std()`. The API is the same for a number, a column or an expression.

    With `scipy.stats`, the same score must leave the query: you collect, convert to NumPy, compute, and attach the
    result again.
    See [Migrate from scipy.stats](https://fbruzzesi.github.io/polars-stats/how-to/migrate-from-scipy/).
    """),
            mo.accordion({"The same score with scipy.stats": scipy_view}),
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 2. How unusual is this reading?

    Start from an assumption, the null hypothesis: the sensor is healthy. Then its readings follow
    `Normal(mu=baseline, sigma=noise)`, with the values from the fleet table. The **p-value** of a reading is the
    probability of a reading at least as far from the baseline as the observed one, in either direction. You compute
    it under that assumption.

    `cdf(x)` is the probability of a reading at most `x`. `sf(x)`, the survival function, is the probability of a
    reading above `x`. The smaller of the two is the tail on the side of the reading. A Normal is symmetric, so the
    tail on the other side has the same probability. So the p-value is `2 * min(cdf, sf)`.

    Three cautions:

    * **It is not the probability that the sensor is healthy**, and not the probability that the reading is a fluke.
      Its calculation assumes that the sensor is healthy, so it cannot measure that assumption. A small p-value says
      that the reading would be rare if the sensor were healthy. The probability that the sensor is faulty also
      depends on how common faults are.
    * **Small p-values occur by chance when you test many readings.** If you flag each reading with a p-value below
      `alpha`, you flag each healthy reading with probability `alpha`. Out of `N` healthy readings, you flag about
      `alpha * N`. The text above the heatmap shows this number next to the number of flagged readings.
    * **It is only as good as the model.** Here it is exact for the healthy readings, because the notebook drew them
      from these Normals with known parameters. On real data, the p-value is approximate when you estimate the
      parameters, or when the tails are heavier than those of a Normal.

    The heatmap colours each reading by `-log10(p)`: 2 means p = 0.01, and 6 means p = 0.000001. A reading with a
    p-value below `alpha` gets a black outline. Click cells to list them below the chart. The colour comes from
    `log_cdf` and `log_sf`. Section 3 shows why.
    """)


@app.cell
def _(math, pl, ps, readings):
    sensor_normal = ps.Normal(mu="baseline", sigma="noise")
    scored = readings.lazy().with_columns(
        p_value=2 * pl.min_horizontal(sensor_normal.cdf("reading"), sensor_normal.sf("reading")),
        surprise=-(
            math.log(2)
            + pl.min_horizontal(
                sensor_normal.log_cdf("reading"),
                sensor_normal.log_sf("reading"),
            )
        )
        / math.log(10),
    )
    return scored, sensor_normal


@app.cell
def _(mo):
    alpha = mo.ui.slider(
        steps=[1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 0.05, 0.1],
        value=1e-3,
        label="alpha",
        show_value=True,
    )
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
                "surprise:Q",
                title="-log10 p",
                scale=alt.Scale(scheme="oranges", domain=[0, 8], clamp=True),
            ),
            stroke=alt.condition("datum.flagged", alt.value("black"), alt.value(None)),
            strokeWidth=alt.value(2),
            tooltip=["sensor", "day", "reading", "p_value"],
        )
        .properties(width="container", height=220),
        chart_selection="point",
        legend_selection=False,
    )
    mo.vstack(
        [
            mo.md(
                f"At `alpha = {alpha.value:g}`, the test flags **{_frame['flagged'].sum()}** of {_frame.height} "
                f"readings. If all sensors were healthy, it would flag about {alpha.value * _frame.height:.2g} by "
                "chance."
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
    z_distance = mo.ui.anywidget(wiggly.TangleSlider(amount=34, min_value=0, max_value=60, step=0.5, digits=1))
    mo.md(f"""
    ## 3. When the probability underflows

    Take three readings: {z_distance} standard deviations above their baseline, then 5 and 10 more (drag the number).
    Rank them from the most extreme: rank 1 has the smallest tail probability. Far enough out, `sf` drops below the
    smallest positive double (about `5e-324`) and rounds to `0.0`. Two readings that both round to `0.0` tie.
    `log_sf` computes the logarithm directly, so it keeps them apart.
    """)
    return (z_distance,)


@app.cell
def _(mo, pl, ps, z_distance):
    _z = z_distance.value["amount"]
    standard_normal = ps.Normal(mu=0.0, sigma=1.0)
    ranked = (
        pl.LazyFrame({"z": [_z, _z + 5.0, _z + 10.0]})
        .with_columns(sf=standard_normal.sf("z"), log_sf=standard_normal.log_sf("z"))
        .with_columns(
            rank_by_sf=pl.col("sf").rank("min"),
            rank_by_log_sf=pl.col("log_sf").rank("min"),
        )
        .collect()
    )
    mo.ui.table(
        ranked,
        format_mapping={"sf": "{:.3e}", "log_sf": "{:.1f}"},
        selection=None,
    )
    return ranked, standard_normal


@app.cell(hide_code=True)
def _(mo, pl, ranked, standard_normal):
    sf_underflow_z = (
        pl.LazyFrame({"z": pl.linear_space(30.0, 40.0, 10_001, eager=True)})
        .filter(standard_normal.sf("z") == 0.0)
        .select(pl.col("z").min())
        .collect()
        .item()
    )
    _zeros = int((ranked["sf"] == 0.0).sum())
    _ties = {
        0: "No reading reaches that far yet, so both rankings agree.",
        1: "Only the farthest reading rounds to `0.0`. It still ranks first, so both rankings agree.",
    }
    mo.md(
        _ties.get(
            _zeros,
            f"**{_zeros}** readings round to `0.0`, so `rank_by_sf` ties them at rank 1, but `rank_by_log_sf` still "
            "puts them in order.",
        )
        + f" `sf` returns `0.0` from about {sf_underflow_z:.2f} standard deviations."
    )
    return (sf_underflow_z,)


@app.cell
def _(alt, math, pl, standard_normal, z_distance):
    _curve = (
        pl.LazyFrame({"z": pl.linear_space(0.0, 70.0, 281, eager=True)})
        .select(
            "z",
            log10_of_sf=standard_normal.sf("z").log10(),
            log_sf_over_ln10=standard_normal.log_sf("z") / math.log(10),
        )
        .unpivot(index="z", variable_name="computed as")
        .filter(pl.col("value").is_finite())
        .collect()
    )
    (
        alt.Chart(_curve)
        .mark_line()
        .encode(
            x=alt.X("z:Q", title="standard deviations above baseline"),
            y=alt.Y("value:Q", title="log10 of sf"),
        )
        .encode(color="computed as:N", strokeDash="computed as:N")
        + alt.Chart(pl.DataFrame({"z": [z_distance.value["amount"]]})).mark_rule(color="gray").encode(x="z:Q")
    ).properties(width="container", height=220)


@app.cell(hide_code=True)
def _(mo, sf_underflow_z):
    # molab's preview shows a cell that is only `mo.md(f"...")` as source text, with its placeholders unfilled.
    _text = f"""
    The chart draws the same curve in two ways. `log10(sf)` stops at {sf_underflow_z:.2f} standard deviations, where
    `sf` first returns `0.0`. `log_sf` continues. **Use the `log_*` methods for all values that you rank, sum or
    multiply.** See
    [Numerical accuracy](https://fbruzzesi.github.io/polars-stats/explanation/accuracy/).
    """
    mo.md(_text)


@app.cell(hide_code=True)
def _(drift_sensor, mo, n_days, spike_day, spike_sensor):
    _spike_day = int(spike_day.value["amount"])
    _spike = (
        f", and **{spike_sensor.value['choice']}** jump out on day {_spike_day}" if _spike_day <= n_days.value else ""
    )
    mo.md(f"""
    ## 4. Where should each sensor's alert threshold be?

    The quantile functions go the other way, from a probability back to a reading. `ppf(q)`, the inverse of `cdf`,
    returns the reading that a sensor stays below with probability `q`. So `ppf(0.025)` and `ppf(0.975)` are the
    limits of a 95% band. `isf(q)`, the inverse of `sf`, returns the reading that a sensor stays above with
    probability `q`.

    Section 2 flags a reading when its p-value is below `alpha`. This happens exactly when the reading is below
    `ppf(alpha / 2)` or above `isf(alpha / 2)`. These two values are the alert thresholds of each sensor: the two
    dashed lines. Watch **{drift_sensor.value}**, the drifting sensor, walk out of its band{_spike}.
    """)


@app.cell(hide_code=True)
def _(mo):
    band_quantiles = mo.ui.range_slider(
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
    band_quantiles
    return (band_quantiles,)


@app.cell
def _(alpha, alt, band_quantiles, mo, n_days, pl, readings, sensor_normal):
    _low, _high = band_quantiles.value
    _band = (
        readings.lazy()
        .select(
            "sensor",
            "day",
            "reading",
            lower=sensor_normal.ppf(_low),
            upper=sensor_normal.ppf(_high),
            alert_low=sensor_normal.ppf(alpha.value / 2),
            alert_high=sensor_normal.isf(alpha.value / 2),
        )
        .with_columns(outside=~pl.col("reading").is_between("lower", "upper"))
        .with_columns(
            panel=pl.format(
                "{}: outside on {} of {} days",
                "sensor",
                pl.col("outside").sum().over("sensor"),
                pl.len().over("sensor"),
            ),
        )
        .collect()
    )
    _base = alt.Chart().encode(x=alt.X("day:Q", title=None))
    _alert = alt.Chart().mark_rule(strokeDash=[4, 4], color="firebrick")
    mo.vstack(
        [
            mo.md(
                f"Shaded: from `ppf({_low:g})` to `ppf({_high:g})`, the central {_high - _low:.1%} band. A healthy "
                f"sensor spends about {(1 - _high + _low) * n_days.value:.1f} of its {n_days.value} days outside it by "
                f"chance. Dashed: `ppf({alpha.value / 2:g})` and `isf({alpha.value / 2:g})`, at `alpha = "
                f"{alpha.value:g}`. Red points are outside the band."
            ),
            alt.layer(
                _base.mark_area(opacity=0.2).encode(
                    y=alt.Y("lower:Q", title="reading", scale=alt.Scale(zero=False)),
                    y2="upper:Q",
                ),
                _alert.encode(y="mean(alert_low):Q"),
                _alert.encode(y="mean(alert_high):Q"),
                _base.mark_line(color="gray").encode(y="reading:Q"),
                _base.mark_point(filled=True, color="firebrick", size=20).encode(
                    y="reading:Q",
                    opacity=alt.condition("datum.outside", alt.value(1.0), alt.value(0.0)),
                    tooltip=["day", "reading"],
                ),
                data=_band,
            )
            .properties(width=170, height=110)
            .facet(facet=alt.Facet("panel:N", title=None), columns=4)
            .resolve_scale(y="independent"),
        ]
    )


@app.cell(hide_code=True)
def _(mo, sensor_names):
    focus_sensor = mo.ui.radio(sensor_names, value="server-room", inline=True, label="sensor")
    alarm_count = mo.ui.slider(start=0, stop=15, value=3, label="k", show_value=True)
    mo.vstack(
        [
            mo.md(r"""
    ## 5. Counting events

    Alarm counts are whole numbers, so they follow a discrete distribution. The daily alarms of each sensor follow
    `Poisson(rate="alarm_rate")`, and `pmf(k)` is the probability of exactly `k` alarms. Discrete distributions hide
    one trap: `sf(k)` is P(X > k), strictly greater. So "at least `k`" is `sf(k - 1)`. Pick a sensor, move `k`, and
    compare the two.
    """),
            focus_sensor,
            alarm_count,
        ]
    )
    return alarm_count, focus_sensor


@app.cell(hide_code=True)
def _(fleet, focus_sensor, mo, pl):
    _focus_rows = fleet.filter(pl.col("sensor") == focus_sensor.value)
    mo.stop(
        _focus_rows.is_empty(),
        mo.callout(
            mo.md(f"**{focus_sensor.value}** was left out: fix its row in the fleet table."),
            kind="warn",
        ),
    )
    focus_row = _focus_rows.row(0, named=True)
    return (focus_row,)


@app.cell
def _(alarm_count, alt, focus_row, mo, pl, ps):
    _rate = focus_row["alarm_rate"]
    _daily_alarms = ps.Poisson(rate=_rate)
    _k = alarm_count.value
    _bars = (
        pl.LazyFrame({"k": pl.int_range(0, 16, eager=True)})
        .with_columns(
            pmf=_daily_alarms.pmf("k"),
            side=pl.when(pl.col("k") > _k)
            .then(pl.lit("more than k"))
            .when(pl.col("k") == _k)
            .then(pl.lit("exactly k"))
            .otherwise(pl.lit("fewer")),
        )
        .collect()
    )
    _tails = pl.select(
        more_than=_daily_alarms.sf(pl.lit(_k)),
        at_least=_daily_alarms.sf(pl.lit(_k - 1)),
        threshold_99=_daily_alarms.ppf(0.99),
    ).row(0, named=True)
    mo.vstack(
        [
            mo.md(
                f"**{focus_row['sensor']}** (`alarm_rate = {_rate}`): "
                f"P(X > {_k}) = `sf({_k})` = {_tails['more_than']:.4f}, "
                f"P(X ≥ {_k}) = `sf({_k - 1})` = {_tails['at_least']:.4f}. The 99% count threshold is "
                f"`ppf(0.99)` = {_tails['threshold_99']:.0f}. Alert only when the count is above it, because "
                f"P(X ≥ {_tails['threshold_99']:.0f}) can be more than 1%."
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
    self_test_pad = mo.ui.anywidget(
        wiggly.Slider2D(
            x=3.0,
            y=27.0,
            x_bounds=(0.0, 30.0),
            y_bounds=(0.0, 120.0),
            width=240,
            height=240,
        )
    )
    labelled_pad = mo.hstack(
        [
            mo.Html('<div style="writing-mode: vertical-rl; transform: rotate(180deg)">passes, 0 to 120 &rarr;</div>'),
            mo.vstack(
                [
                    self_test_pad,
                    mo.Html('<div style="width: 240px; text-align: center">failures, 0 to 30 &rarr;</div>'),
                ],
                gap=0.25,
            ),
        ],
        justify="start",
        align="center",
        gap=0.5,
    )
    mo.md(r"""
    ## 6. How sure are we about a failure rate?

    Each sensor runs a daily self-test. After `f` failures and `n` passes, which failure rates are plausible? If you
    start from "all rates are equally likely", the answer is the distribution `Beta(1 + f, 1 + n)`, the posterior. Its
    `mean()` is the best single guess. `ppf(0.05)` and `ppf(0.95)` are the limits of a 90% interval. Drag the dot:
    right for more failures, up for more passes. The interval gets narrower as the number of tests increases.
    """)
    return labelled_pad, self_test_pad


@app.cell
def _(alt, labelled_pad, mo, pl, ps, self_test_pad):
    _failures, _passes = (
        round(self_test_pad.value["x"]),
        round(self_test_pad.value["y"]),
    )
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
    mo.hstack([labelled_pad, mo.vstack([_text, _chart])], justify="start", gap=2)


@app.cell(hide_code=True)
def _(mo, n_days):
    # molab's preview shows a cell that is only `mo.md(f"...")` as source text, with its placeholders unfilled.
    _text = f"""
    Below is the same posterior for all sensors at once, from the {n_days.value} simulated self-tests of each sensor.
    A Polars `group_by` counts `failures` and `passes`. The counts go directly into `ps.Beta` as columns. The table is
    sorted by the lower bound, so the sensors that most surely have a high failure rate come first. `fail_rate` is
    the true rate that you set in the fleet table.
    """
    mo.md(_text)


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
    ### Fit a distribution to each sensor

    Here, Polars aggregations computed the parameters of `ps.Beta`.
    [`fit`](https://fbruzzesi.github.io/polars-stats/reference/#fit) computes them for you: it returns the
    maximum-likelihood estimate as a struct with one field per parameter. It is an aggregation too, so one `group_by`
    fits every sensor.

    Compare `mu` and `sigma` with `baseline` and `noise`, and `rate` with `alarm_rate`. For a healthy sensor they are
    close. The drift and the spike that you planted move `mu` and increase `sigma`. The table is sorted by
    `sigma / noise`, so the sensors whose readings scatter more than they should come first.
    """)


@app.cell
def _(pl, ps, readings):
    (
        readings.lazy()
        .group_by("sensor")
        .agg(
            pl.col("baseline", "noise", "alarm_rate").first(),
            ps.Normal.fit("reading"),
            ps.Poisson.fit("alarms"),
        )
        .unnest("reading", "alarms")
        .select("sensor", "baseline", "mu", "noise", "sigma", "alarm_rate", "rate")
        .sort(pl.col("sigma") / pl.col("noise"), descending=True)
        .collect()
    )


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

    Every method returns a `pl.Expr`, so the query optimiser sees through it, as with any other expression. The query
    below scores all readings from section 2, then keeps one sensor. `explain()` prints the plan that Polars runs:
    """),
            mo.hstack([plan_sensor, engine], justify="start", gap=2),
        ]
    )
    return engine, plan_sensor


@app.cell
def _(engine, pl, plan_sensor, scored):
    one_sensor_query = scored.filter(pl.col("sensor") == plan_sensor.value)
    plan = one_sensor_query.explain(engine=engine.value)
    one_sensor_rows = one_sensor_query.collect(engine=engine.value)
    assert one_sensor_rows.equals(
        one_sensor_query.collect(engine="in-memory" if engine.value == "streaming" else "streaming")
    )
    return one_sensor_rows, plan


@app.cell(hide_code=True)
def _(mo, one_sensor_rows, plan, readings):
    _filter_below = plan.find("FILTER") > plan.find("WITH_COLUMNS") >= 0
    mo.vstack(
        [
            mo.plain_text(plan),
            mo.md(f"""
    Polars prints the plan from the top down, but runs the bottom line first. The `FILTER` is
    **{"below" if _filter_below else "above"}** the `WITH_COLUMNS` with the polars-stats calls, so polars-stats
    scores {one_sensor_rows.height if _filter_below else readings.height} of {readings.height} readings. The cell
    above also checks that both engines return the same frame. See
    [Compose in lazy pipelines](https://fbruzzesi.github.io/polars-stats/how-to/lazy-pipelines/), and the post
    *Where the plan stops* on the [blog](https://fbruzzesi.github.io/polars-stats/blog/).
    """),
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    draws_per_sensor = mo.ui.slider(start=1, stop=8, value=3, label="size", show_value=True)
    draw_seed = mo.ui.number(start=0, stop=10_000, step=1, value=42, label="seed")
    unseeded = mo.ui.switch(label="seed=None")
    redraw = mo.ui.button(label="draw again")
    mo.vstack(
        [
            mo.md(r"""
    ## 8. Simulate, reproducibly

    `sample(seed)` draws one value per row. `samples(size, seed)` draws `size` values per row as an array column. The
    table below splits the array into columns. The same seed gives the same draws. If you increase `size`, the
    earlier draws stay the same. If you change the seed, all draws change. Switch on `seed=None`, and each click on
    "draw again" gives new draws.
    """),
            mo.hstack(
                [draws_per_sensor, draw_seed, unseeded, redraw],
                justify="start",
                gap=2,
            ),
        ]
    )
    return draw_seed, draws_per_sensor, redraw, unseeded


@app.cell
def _(draw_seed, draws_per_sensor, fleet, pl, redraw, sensor_normal, unseeded):
    _seed = None if unseeded.value else int(draw_seed.value or 0)
    _ = redraw.value
    fleet.lazy().select(
        "sensor",
        draws=sensor_normal.samples(draws_per_sensor.value, seed=_seed).arr.to_struct(
            [f"draw_{i + 1}" for i in range(draws_per_sensor.value)]
        ),
    ).unnest("draws").with_columns(pl.selectors.starts_with("draw_").round(2)).collect()


@app.cell(hide_code=True)
def _(mo, wiggly):
    n_draws = mo.ui.anywidget(
        wiggly.PlaySlider(
            value=10,
            min_value=10,
            max_value=2_000,
            step=10,
            interval_ms=150,
            width=500,
        )
    )
    mo.vstack(
        [
            mo.md(
                "Press play to draw more and more readings for the sensor that you picked in section 5. The histogram "
                "gets closer to the density curve of that sensor."
            ),
            n_draws,
        ]
    )
    return (n_draws,)


@app.cell
def _(alt, focus_row, mo, n_draws, pl, ps):
    _focus_normal = ps.Normal(mu=focus_row["baseline"], sigma=focus_row["noise"])
    _n = int(n_draws.value["value"])
    _draws = (
        pl.select(pl.repeat(None, n=_n, dtype=pl.Null()), eager=False)
        .select(draw=_focus_normal.sample(seed=7))
        .collect()
    )
    _grid = (
        pl.LazyFrame({"x": pl.linear_space(-4.0, 4.0, 161, eager=True) * focus_row["noise"] + focus_row["baseline"]})
        .with_columns(density=_focus_normal.pdf("x"))
        .collect()
    )
    mo.vstack(
        [
            mo.md(f"**{_n}** draws from {focus_row['sensor']}'s distribution."),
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
    trial_sigma = mo.ui.number(start=-5.0, stop=5.0, step=0.5, value=-1.0, label="sigma")
    null_mu = mo.ui.switch(label="null mu on the second row")
    mo.vstack(
        [
            mo.md(r"""
    ## 9. What goes wrong, loudly

    A null parameter or a null evaluation point gives `null` on that row only. An invalid parameter, such as a zero
    or negative `sigma`, makes the whole query raise `ComputeError`, instead of a quiet null that you might
    miss. Try a positive, a zero and a negative `sigma`. Then switch on a null `mu`. See
    [Handle nulls and errors](https://fbruzzesi.github.io/polars-stats/how-to/nulls-and-errors/) and
    [Parameters and contracts](https://fbruzzesi.github.io/polars-stats/reference/parameters-and-contracts/).
    """),
            mo.hstack([trial_sigma, null_mu], justify="start", gap=2),
        ]
    )
    return null_mu, trial_sigma


@app.cell
def _(mo, null_mu, pl, ps, trial_sigma):
    _frame = pl.LazyFrame(
        {
            "mu": [20.0, None if null_mu.value else 20.0, 20.0],
            "reading": [20.2, 20.2, None],
        },
        schema={"mu": pl.Float64, "reading": pl.Float64},
    )
    try:
        _outcome = _frame.with_columns(density=ps.Normal(mu="mu", sigma=trial_sigma.value).pdf("reading")).collect()
    except pl.exceptions.ComputeError as exc:
        _outcome = mo.callout(mo.md(f"`ComputeError`: {str(exc).splitlines()[0]}"), kind="danger")
    _outcome


@app.cell(hide_code=True)
def _(mo):
    bench_rows = mo.ui.dropdown(
        {
            "1 thousand": 1_000,
            "10 thousand": 10_000,
            "100 thousand": 100_000,
            "1 million": 1_000_000,
        },
        value="1 million",
        label="rows",
    )
    run_benchmark = mo.ui.run_button(label="Run the benchmark")
    mo.vstack(
        [
            mo.md(r"""
    ## 10. Is it fast?

    Your machine, your numbers. The benchmark times `cdf` and `sample` with column parameters, for `polars-stats` and
    for the frozen distributions of scipy, and keeps the best of five runs. The speedup is the scipy time divided by
    the polars-stats time. Blue means that polars-stats is faster, orange means that scipy is faster, and white means
    that they are equal. Try a small frame too. The
    [Performance](https://fbruzzesi.github.io/polars-stats/performance/) page has the full grid and its caveats.
    """),
            mo.hstack([bench_rows, run_benchmark], justify="start", gap=2),
        ]
    )
    return bench_rows, run_benchmark


@app.cell
def _(bench_rows, gt, mo, pl, ps, run_benchmark, stats, timeit):
    mo.stop(
        not run_benchmark.value,
        mo.md("_Press the button to time it on this machine._"),
    )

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
    _column_normal = ps.Normal(mu="mu", sigma="sigma")
    _cases = {
        "cdf": (
            lambda: _lazy.select(_column_normal.cdf("x")).collect(),
            lambda: stats.norm(loc=_mu, scale=_sigma).cdf(_x),
        ),
        "sample": (
            lambda: _lazy.select(_column_normal.sample(seed=1)).collect(),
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
    ).with_columns(log_speedup=(pl.col("scipy_ms") / pl.col("polars_stats_ms")).log10())
    _reach = max(2.0, _timings["log_speedup"].abs().max())
    (
        gt.GT(_timings, rowname_col="method")
        .tab_header(
            title=f"polars-stats vs scipy, {bench_rows.value:,} rows",
            subtitle=f"best of five runs, Polars thread pool of {pl.thread_pool_size()} threads",
        )
        .cols_label(polars_stats_ms="polars-stats (ms)", scipy_ms="scipy (ms)", log_speedup="speedup")
        .fmt_number(columns=["polars_stats_ms", "scipy_ms"], decimals=2)
        .fmt(lambda log_speedup: f"{10**log_speedup:.2g}x", columns="log_speedup")
        .data_color(
            columns="log_speedup",
            palette=["#c2410c", "#fdba74", "#ffffff", "#93c5fd", "#1d4ed8"],
            domain=[-_reach, _reach],
        )
    )


@app.cell(hide_code=True)
def _(mo, pl, ps):
    _rows_without_frame = pl.select(ps.Normal().samples(5, seed=1)).height
    mo.md(f"""
    ## 11. Where it stops

    * **`fit` is maximum likelihood only.** For another estimator, aggregate with Polars and pass the result in, as in
      section 6.
    * **No categorical or multivariate distributions.**
    * **A sampler draws once per row.** `pl.select(ps.Normal().samples(5, seed=1))` returns {_rows_without_frame} rows.
      For more draws, start from a frame with one row per draw, as section 8 does. See
      [Sample reproducibly](https://fbruzzesi.github.io/polars-stats/how-to/sampling/#draw-without-a-frame).

    ## Where next

    * The [Tutorial](https://fbruzzesi.github.io/polars-stats/tutorial/) builds a sensor monitor step by step.
    * The [How-to guides](https://fbruzzesi.github.io/polars-stats/how-to/) solve one task each.
    * The [API reference](https://fbruzzesi.github.io/polars-stats/reference/) lists every distribution and method.
    """)


if __name__ == "__main__":
    app.run()
