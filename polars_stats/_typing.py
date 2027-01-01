from __future__ import annotations

from typing import TYPE_CHECKING, TypeAlias

if TYPE_CHECKING:
    from collections.abc import Mapping
    from typing import Literal, Protocol

    import polars as pl
    from polars.datatypes import DataType, DataTypeClass

    IntoExprColumn: TypeAlias = pl.Expr | str | pl.Series
    PolarsDataType: TypeAlias = DataType | DataTypeClass

    class NumpyInteger(Protocol):
        """An `np.integer` scalar, matched by shape because numpy is not a dependency."""

        def __index__(self) -> int: ...
        def item(self) -> int: ...

    class NumpyFloating(Protocol):
        """An `np.floating` scalar, matched by shape because numpy is not a dependency."""

        def __float__(self) -> float: ...
        def item(self) -> float: ...

    FixedInt: TypeAlias = int | NumpyInteger
    """What `fit` accepts for an integer parameter that is not estimated."""

    FixedFloat: TypeAlias = float | NumpyInteger | NumpyFloating
    """What `fit` accepts for a float parameter that is not estimated."""

    IntoIntExpr: TypeAlias = int | NumpyInteger | IntoExprColumn
    """What an integer parameter accepts."""

    IntoFloatExpr: TypeAlias = float | NumpyInteger | NumpyFloating | IntoExprColumn
    """What a float parameter or a method argument accepts."""

    DistributionName: TypeAlias = Literal[
        "bernoulli",
        "beta",
        "binomial",
        "cauchy",
        "chi",
        "chisquared",
        "discreteuniform",
        "exponential",
        "gamma",
        "geometric",
        "gumbel",
        "inversegamma",
        "laplace",
        "lognormal",
        "negativebinomial",
        "normal",
        "pareto",
        "poisson",
        "studentst",
        "triangular",
        "uniform",
        "weibull",
    ]
    """Prefix of one distribution's Rust plugins, `<name>_<function>`."""

    ValueFunction: TypeAlias = Literal["pdf", "ln_pdf", "pmf", "ln_pmf", "cdf", "ln_cdf", "sf", "ln_sf", "ppf", "isf"]
    """Value-keyed plugins `f(value, *params)`, each with a constant-parameter `_scalar` twin."""

    SamplerFunction: TypeAlias = Literal["sample", "samples"]
    """Samplers `f(*params, row_index)`, each with a `_scalar` twin over the row index alone."""

    ValidatorFunction: TypeAlias = Literal[
        "dof", "max", "p", "params", "proba", "range", "rate", "scale", "shape", "sigma"
    ]
    """Parameter-keyed validators `f(*params)`: raise on an invalid parameterisation, return a reusable quantity."""

    MomentFunction: TypeAlias = Literal["entropy", "mean", "std", "variance"]
    """Parameter-keyed moments `f(*params)` with no closed form, so the validation rides inside the moment."""

    ParamFunction: TypeAlias = ValidatorFunction | MomentFunction
    """Every parameter-keyed plugin. No `_scalar` twin: constant parameters run it once on length-1 literals."""

    PluginFunction: TypeAlias = ValueFunction | SamplerFunction | ParamFunction

    FitFunction: TypeAlias = Literal["checked_f64", "checked_i64", "checked_u64", "constant_n", "log_gap_term"]
    """Elementwise plugins that only `fit` calls, with no distribution prefix."""

    ParameterRule: TypeAlias = Literal["finite", "positive", "probability", "positive_probability"]
    """What a constructor accepts for one float parameter, named as the Rust `Rule`."""

    Estimates: TypeAlias = Mapping[str, tuple[pl.Expr, ParameterRule | None]]
    """One value per group for each constructor parameter, and the rule the constructor applies to it.

    Without a rule the value is returned as given, also beside a `NaN`.
    """

    EquationFamily: TypeAlias = Literal["beta", "beta_shape", "chi_squared", "digamma", "gamma"]
    """Likelihood equations that `fit_struct` solves, named as the Rust `EquationFamily`."""
