# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "altair",
#     "marimo",
#     "polars-stats",
#     "scipy",
# ]
# ///

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import timeit

    import altair as alt
    import marimo as mo
    import polars as pl
    from scipy import stats

    import polars_stats as ps

    return alt, mo, pl, ps, stats, timeit


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Explore polars-stats

    `polars-stats` gives you `scipy.stats`-style distributions as Polars expressions, with parameters that can be
    columns. This notebook is a tour: each section answers one question in a few lines and links the docs page that
    holds the detail.

    The running example is a fleet of sensors, each with its own baseline and noise level, read once a day. The
    dataset is generated below by `polars-stats` itself: every sampler draws from its own row's distribution, seeded,
    so the numbers here are the same on every machine.
    """)


@app.cell
def _(pl, ps):
    n_sensors = 500
    n_days = 30
    drifting = 317

    sensors = (
        pl.LazyFrame({"sensor": pl.int_range(n_sensors, eager=True)})
        .with_columns(
            baseline=ps.Normal(mu=20.0, sigma=3.0).sample(seed=1),
            noise=ps.Gamma(shape=4.0, rate=8.0).sample(seed=2),
            alarm_rate=ps.Gamma(shape=2.0, rate=1.0).sample(seed=3),
            fail_p=ps.Beta(a=1.0, b=40.0).sample(seed=4),
        )
        .collect()
    )

    # Readings pushed far into the tail: a few moderate outliers and four beyond 38 standard deviations.
    anomalies = pl.LazyFrame(
        {
            "sensor": [12, 88, 203, 371, 455, 64],
            "day": [5, 17, 9, 22, 14, 28],
            "shift": [6.0, 9.0, 40.0, 45.0, 52.0, 61.0],
        }
    )
    days = pl.LazyFrame({"day": pl.int_range(1, n_days + 1, eager=True)})

    readings = (
        sensors.lazy()
        .join(days, how="cross", maintain_order="left_right")
        .with_columns(
            reading=ps.Normal(mu="baseline", sigma="noise").sample(seed=5),
            alarms=ps.Poisson(rate="alarm_rate").sample(seed=6),
            failed=ps.Bernoulli(p="fail_p").sample(seed=7),
        )
        .join(anomalies, on=["sensor", "day"], how="left", maintain_order="left")
        .with_columns(
            reading=pl.when(pl.col("shift").is_not_null())
            .then(pl.col("baseline") + pl.col("shift") * pl.col("noise"))
            .when(pl.col("sensor") == drifting)
            .then(pl.col("reading") + 0.3 * (pl.col("day") - 1) * pl.col("noise"))
            .otherwise("reading")
        )
        .drop("shift")
        .collect()
    )
    readings
    return drifting, n_days, n_sensors, readings, sensors


@app.cell(hide_code=True)
def _(mo, n_days, n_sensors, readings):
    mo.md(f"""
    That is {readings.height:,} readings: {n_sensors} sensors over {n_days} days, with no NumPy in sight.

    ## 1. Every row its own distribution

    Pass a column name where a number would go, and each row is scored against its own distribution. The same method
    with literal parameters scores every row against one fleet-wide distribution: scalars and columns are one API.
    See [Use column-valued parameters](https://fbruzzesi.github.io/polars-stats/how-to/column-parameters/).
    """)


@app.cell
def _(pl, ps, readings):
    readings.lazy().select(
        "sensor",
        "day",
        "reading",
        own_sensor=ps.Normal(mu="baseline", sigma="noise").pdf("reading"),
        whole_fleet=ps.Normal(mu=20.0, sigma=3.0).pdf("reading"),
    ).head(5).collect().with_columns(pl.col("own_sensor", "whole_fleet").round(6))


@app.cell(hide_code=True)
def _(mo, pl, readings, stats):
    def _scipy_version():
        frame = readings.lazy().select("sensor", "day", "reading", "baseline", "noise").collect()
        density = stats.norm(loc=frame["baseline"].to_numpy(), scale=frame["noise"].to_numpy()).pdf(
            frame["reading"].to_numpy()
        )
        return frame.with_columns(pl.Series("own_sensor", density)).head(5)

    mo.accordion({"The same score with scipy.stats": mo.show_code(_scipy_version())})


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 2. How unusual is this reading?

    A two-sided p-value is `2 * min(cdf, sf)`: one expression per row, against that row's sensor. Move `alpha` and
    the flagged rows follow.
    """)


@app.cell
def _(pl, ps, readings):
    own = ps.Normal(mu="baseline", sigma="noise")
    scored = readings.lazy().with_columns(
        p_value=2 * pl.min_horizontal(own.cdf("reading"), own.sf("reading")),
        z=(pl.col("reading") - pl.col("baseline")) / pl.col("noise"),
    )
    return own, scored


@app.cell
def _(mo):
    alpha = mo.ui.slider(steps=[1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 0.05, 0.1], value=1e-4, label="alpha", show_value=True)
    alpha
    return (alpha,)


@app.cell
def _(alpha, pl, scored):
    flagged = scored.filter(pl.col("p_value") < alpha.value).collect()
    return (flagged,)


@app.cell(hide_code=True)
def _(alpha, drifting, flagged, mo, pl, readings):
    _drifting = flagged.filter(pl.col("sensor") == drifting).height
    mo.vstack(
        [
            mo.md(
                f"At `alpha = {alpha.value:g}`, **{flagged.height:,}** of {readings.height:,} readings are flagged, "
                f"across {flagged['sensor'].n_unique()} sensors. {_drifting} of them come from sensor {drifting}."
            ),
            flagged.plot.point(
                x="sensor",
                y="z",
                tooltip=["sensor", "day", "reading", "p_value"],
            ).properties(width="container", height=240, title="Flagged readings, in standard deviations"),
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3. When the probability underflows

    A few readings sit tens of standard deviations out. Their `sf` is smaller than the smallest positive double, so it
    rounds to `0.0` and they all tie. `log_sf` computes the logarithm directly and keeps them apart.
    """)


@app.cell
def _(own, pl, scored):
    tail = (
        scored.select(
            "sensor",
            "day",
            "z",
            sf=own.sf("reading"),
            log_sf=own.log_sf("reading"),
        )
        .sort("log_sf")
        .head(6)
        .with_columns(
            rank_by_sf=pl.col("sf").rank("min"),
            rank_by_log_sf=pl.col("log_sf").rank("min"),
        )
        .collect()
    )
    tail
    return (tail,)


@app.cell(hide_code=True)
def _(mo, pl, tail):
    _zero = tail.filter(pl.col("sf") == 0.0)
    _mildest = _zero.sort("z").row(0, named=True)
    mo.md(f"""
    {_zero.height} readings share `sf = 0.0`, and ranking by it ties them all at rank 1. The mildest of them is
    {_mildest["z"]:.1f} standard deviations out, where `log_sf` is still {_mildest["log_sf"]:.1f}.

    **Use the `log_*` methods for anything you rank, sum or multiply.** See
    [Numerical accuracy](https://fbruzzesi.github.io/polars-stats/explanation/accuracy/).
    """)


@app.cell(hide_code=True)
def _(drifting, mo):
    mo.md(f"""
    ## 4. Where should each sensor's alert threshold be?

    The quantile functions turn a probability back into a reading, per sensor: `isf(alpha / 2)` is the upper edge of
    the two-sided test above, and `ppf(0.025)` / `ppf(0.975)` give a 95% band. Sensor {drifting} is the one that
    drifts.
    """)


@app.cell
def _(drifting, mo, n_sensors):
    sensor_picker = mo.ui.dropdown(
        options=[str(s) for s in range(n_sensors)], value=str(drifting), label="sensor", searchable=True
    )
    sensor_picker
    return (sensor_picker,)


@app.cell
def _(alpha, own, pl, readings, sensor_picker):
    band = (
        readings.lazy()
        .filter(pl.col("sensor") == int(sensor_picker.value))
        .select(
            "day",
            "reading",
            lower=own.ppf(0.025),
            upper=own.ppf(0.975),
            threshold=own.isf(alpha.value / 2),
        )
        .collect()
    )
    return (band,)


@app.cell(hide_code=True)
def _(alpha, alt, band, mo, sensor_picker):
    _base = alt.Chart(band).encode(x=alt.X("day:Q", title="day"))
    mo.vstack(
        [
            mo.md(
                f"Sensor {sensor_picker.value}: {(band['reading'] > band['upper']).sum()} of {band.height} days above "
                f"the band, {(band['reading'] > band['threshold']).sum()} above the `alpha = {alpha.value:g}` "
                "threshold."
            ),
            (
                _base.mark_area(opacity=0.2).encode(
                    y=alt.Y("lower:Q", title="reading", scale=alt.Scale(zero=False)),
                    y2="upper:Q",
                )
                + alt.Chart(band).mark_rule(strokeDash=[4, 4], color="firebrick").encode(y="mean(threshold):Q")
                + _base.mark_line(point=True).encode(y="reading:Q", tooltip=["day", "reading"])
            ).properties(width="container", height=260),
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 5. Counting events

    Each sensor also raises a number of alarms a day, at its own `alarm_rate`. `Poisson` is the discrete half of the
    API, with one trap: `sf(k)` is P(X > k), so "at least k" is `sf(k - 1)`.
    """)


@app.cell
def _(pl, ps, readings):
    alarms = ps.Poisson(rate="alarm_rate")
    counts = readings.lazy().with_columns(
        pmf=alarms.pmf("alarms"),
        more_than=alarms.sf("alarms"),
        at_least=alarms.sf(pl.col("alarms").cast(pl.Int64) - 1),
        threshold=alarms.ppf(0.99),
    )
    counts.filter(pl.col("alarm_rate") == pl.col("alarm_rate").max()).select(
        "sensor", "day", "alarm_rate", "alarms", "pmf", "more_than", "at_least", "threshold"
    ).head(5).collect()
    return (counts,)


@app.cell(hide_code=True)
def _(counts, mo, pl):
    _summary = counts.select(
        above=(pl.col("alarms") > pl.col("threshold")).mean(),
        reaching=(pl.col("alarms") >= pl.col("threshold")).mean(),
    ).collect()
    mo.md(f"""
    `ppf(0.99)` is a count: the smallest `k` with `cdf(k) >= 0.99`. Across the fleet,
    {_summary["above"].item():.2%} of sensor-days are strictly above it, within the 1% budget, while
    {_summary["reaching"].item():.2%} reach it. On a discrete distribution, alert on `>`, not `>=`.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 6. How sure are we about each failure rate?

    Each sensor runs a daily self-test that either passes or fails. Count failures per sensor with an ordinary
    `group_by`, then score the counts: with a flat prior, the posterior failure rate is
    `Beta(1 + failures, 1 + passes)`, one per sensor. Sorting by the lower bound of the 90% interval ranks the
    sensors we are surest are bad.
    """)


@app.cell
def _(pl, ps, readings):
    _counts = (
        readings.lazy()
        .group_by("sensor")
        .agg(
            pl.col("fail_p").first(),
            failures=pl.col("failed").sum(),
            passes=(~pl.col("failed")).sum(),
        )
    )
    _posterior = ps.Beta(a=1.0 + pl.col("failures"), b=1.0 + pl.col("passes"))
    failure_rates = (
        _counts.with_columns(
            mean=_posterior.mean(),
            lower=_posterior.ppf(0.05),
            upper=_posterior.ppf(0.95),
        )
        .sort("lower", "sensor", descending=[True, False])
        .collect()
    )
    failure_rates.head(10)
    return (failure_rates,)


@app.cell(hide_code=True)
def _(failure_rates, mo, pl):
    _misses = failure_rates.select(
        covered=pl.col("fail_p").is_between("lower", "upper").mean(),
        below=(pl.col("fail_p") < pl.col("lower")).mean(),
        above=(pl.col("fail_p") > pl.col("upper")).mean(),
    ).row(0, named=True)
    mo.md(f"""
    The data are simulated, so the true rate is known (`fail_p`): the 90% interval covers it for
    {_misses["covered"]:.0%} of the {failure_rates.height} sensors. The true rate sits below the interval for
    {_misses["below"]:.0%} and above it for {_misses["above"]:.0%}: the flat prior expects higher failure rates than
    this fleet has, so a sensor that never failed still gets an interval that starts above zero.

    **polars-stats does not fit distributions.** Polars aggregations compute the parameters, and that is usually all
    fitting needs.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 7. Does it stay lazy?

    Every method returns a `pl.Expr`, so the optimiser sees through it. Score every reading, then keep one sensor:
    """)


@app.cell
def _(drifting, mo, pl, scored):
    one_sensor = scored.filter(pl.col("sensor") == drifting)
    plan = one_sensor.explain()
    mo.plain_text(plan)
    return one_sensor, plan


@app.cell
def _(one_sensor):
    in_memory = one_sensor.collect(engine="in-memory")
    assert in_memory.equals(one_sensor.collect(engine="streaming"))
    return (in_memory,)


@app.cell(hide_code=True)
def _(in_memory, mo, plan):
    _below = plan.index("FILTER") > plan.index("WITH_COLUMNS")
    mo.md(f"""
    The plan is printed top-down, so the line nearer the bottom runs first: the `FILTER` sits
    **{"below" if _below else "above"}** the `WITH_COLUMNS` holding the plugin call, and only
    {in_memory.height} rows are scored instead of all of them. The streaming engine returns the same frame.
    See [Compose in lazy pipelines](https://fbruzzesi.github.io/polars-stats/how-to/lazy-pipelines/), and the blog
    post *Where the plan stops* on the [blog](https://fbruzzesi.github.io/polars-stats/blog/).
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 8. Simulate, reproducibly

    A seed fixes every draw, on either engine, whatever the chunking. A sampler draws once per row, so to draw
    without data, start from a frame of the length you want; a `Null` column holds no data:
    """)


@app.cell
def _(pl, ps):
    _draws = pl.select(pl.repeat(None, n=100_000, dtype=pl.Null()), eager=False).select(
        draw=ps.Normal(mu=20.0, sigma=3.0).sample(seed=11)
    )
    _a = _draws.collect(engine="in-memory")
    _b = _draws.collect(engine="streaming")
    assert _a.equals(_b)
    _a.head(3)


@app.cell
def _(ps, sensors):
    _own = ps.Normal(mu="baseline", sigma="noise")
    sensors.lazy().select("sensor", sims=_own.samples(3, seed=12)).head(2).explode("sims").collect()


@app.cell
def _(pl, ps, sensors):
    _own = ps.Normal(mu="baseline", sigma="noise")
    _grown = sensors.lazy().select(
        three=_own.samples(3, seed=12),
        five=_own.samples(5, seed=12),
        unseeded=_own.sample(seed=None),
        unseeded_again=_own.sample(seed=None),
    )
    prefix_stable, unseeded_differs = (
        _grown.select(
            prefix_stable=(pl.col("five").arr.head(3) == pl.col("three")).all(),
            unseeded_differs=(pl.col("unseeded") != pl.col("unseeded_again")).any(),
        )
        .collect()
        .row(0)
    )
    assert prefix_stable
    return prefix_stable, unseeded_differs


@app.cell(hide_code=True)
def _(mo, prefix_stable, unseeded_differs):
    mo.md(f"""
    `samples(size, seed)` returns an `Array` column, and `.explode()` turns it into long format. Growing `size` keeps
    the earlier draws (prefix stable: `{prefix_stable}`). `seed=None` draws from OS entropy, so two unseeded calls
    differ (`{unseeded_differs}`). See [Sample reproducibly](https://fbruzzesi.github.io/polars-stats/how-to/sampling/).

    Simulate `n` days per sensor and keep each sensor's largest reading: the more days, the further out the maximum.
    """)


@app.cell
def _(mo):
    horizon = mo.ui.slider(start=1, stop=1000, value=30, label="simulated days per sensor", show_value=True)
    horizon
    return (horizon,)


@app.cell
def _(horizon, pl, ps, sensors):
    maxima = (
        sensors.lazy()
        .select(sims=ps.Normal(mu="baseline", sigma="noise").samples(horizon.value, seed=13), mu="baseline", s="noise")
        .select(z_max=(pl.col("sims").arr.max() - pl.col("mu")) / pl.col("s"))
        .collect()
    )
    return (maxima,)


@app.cell(hide_code=True)
def _(alt, horizon, maxima, mo):
    mo.vstack(
        [
            mo.md(
                f"Median of the {maxima.height} maxima over {horizon.value} days: "
                f"**{maxima['z_max'].median():.2f}** standard deviations."
            ),
            alt.Chart(maxima)
            .mark_bar()
            .encode(
                x=alt.X("z_max:Q", bin=alt.Bin(maxbins=40), title="largest simulated reading, standard deviations"),
                y=alt.Y("count():Q", title="sensors"),
            )
            .properties(width="container", height=220),
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 9. What goes wrong, loudly

    A null parameter or evaluation point gives `null` on that row only:
    """)


@app.cell
def _(pl, ps):
    pl.LazyFrame(
        {"baseline": [20.0, 20.0, 20.0], "noise": [0.5, None, 0.5], "reading": [20.2, 20.2, None]},
        schema={"baseline": pl.Float64, "noise": pl.Float64, "reading": pl.Float64},
    ).with_columns(density=ps.Normal(mu="baseline", sigma="noise").pdf("reading")).collect()


@app.cell
def _(mo, pl, ps, readings):
    try:
        readings.lazy().select(ps.Normal(mu="baseline", sigma=-1.0).pdf("reading")).collect()
        _outcome = mo.callout(mo.md("No error raised."), kind="warn")
    except pl.exceptions.ComputeError as exc:
        _outcome = mo.callout(mo.md(f"`ComputeError`: {str(exc).splitlines()[0]}"), kind="danger")
    _outcome


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    An invalid parameter value raises for the whole query instead of returning a silent null, so a bad estimate
    cannot hide in an aggregate. See
    [Handle nulls and errors](https://fbruzzesi.github.io/polars-stats/how-to/nulls-and-errors/) and
    [Parameters and contracts](https://fbruzzesi.github.io/polars-stats/reference/parameters-and-contracts/).

    ## 10. Is it fast?

    Your machine, your numbers: one million rows with column parameters, `polars-stats` against scipy's frozen
    distributions, best of five runs. The full grid and its caveats (small frames and scalar moments are slower than
    scipy) are on the [Performance](https://fbruzzesi.github.io/polars-stats/performance/) page.
    """)


@app.cell
def _(mo):
    run_benchmark = mo.ui.run_button(label="Run the benchmark")
    run_benchmark
    return (run_benchmark,)


@app.cell
def _(mo, pl, ps, run_benchmark, stats, timeit):
    mo.stop(not run_benchmark.value, mo.md("Press the button to time it on this machine."))

    _frame = (
        pl.select(pl.repeat(None, n=1_000_000, dtype=pl.Null()), eager=False)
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
    mo.vstack([mo.md(f"Polars thread pool: **{pl.thread_pool_size()}** threads."), _timings])


@app.cell(hide_code=True)
def _(pl, ps):
    empty_draws = pl.select(ps.Normal().samples(5, seed=1)).height
    return (empty_draws,)


@app.cell(hide_code=True)
def _(empty_draws, mo):
    mo.md(f"""
    ## 11. Where it stops

    * **No fitting (MLE).** Aggregate with Polars and pass the result in, as in section 6.
    * **No categorical or multivariate distributions.**
    * **A sampler draws once per row.** `pl.select(ps.Normal().samples(5, seed=1))` returns {empty_draws} rows: start
      from a frame with one row per draw, as in section 8. See
      [Sample reproducibly](https://fbruzzesi.github.io/polars-stats/how-to/sampling/#draw-without-a-frame).
    """)


if __name__ == "__main__":
    app.run()
