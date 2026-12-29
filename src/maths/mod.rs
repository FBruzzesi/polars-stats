//! The special functions and numeric helpers the distributions share. Nothing here knows about polars or plugins.

pub(crate) mod elementary;
pub(crate) mod incomplete_beta;
pub(crate) mod incomplete_gamma;
pub(crate) mod likelihood;
pub(crate) mod sample_likelihood;
pub(crate) mod stirling;
pub(crate) mod tails;
