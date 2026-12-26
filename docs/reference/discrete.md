---
icon: lucide/chart-column
description: >-
  API reference for the discrete distributions in polars-stats, such as Poisson and Binomial: pmf, cdf, ppf, sampling
  and moments as Polars expressions.
---

# Discrete distributions

Every discrete distribution inherits the shared methods from `DiscreteDistribution`, which comes first on this page. The
concrete classes follow in alphabetical order, and list only what they define or override.

## Base class

::: polars_stats.distributions._base.DiscreteDistribution
    options:
      inherited_members: true
      show_bases: false

## Distributions

::: polars_stats.Bernoulli

::: polars_stats.Binomial

::: polars_stats.DiscreteUniform

::: polars_stats.Geometric

::: polars_stats.NegativeBinomial

::: polars_stats.Poisson
