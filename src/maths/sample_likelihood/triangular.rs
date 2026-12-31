use std::cell::Cell;
use std::ops::Range;

use super::{ln_product, settled, sums, Estimate, Unsettled};
use crate::maths::elementary::bracketed_newton_within;

/// Two log-likelihoods closer than this, per value of the sample, are a tie: rounding alone separates symmetric modes.
const LIKELIHOOD_TIE: f64 = 4.0 * f64::EPSILON;

/// The precision of `ln(width)` that ranks the modes: at the best ends the log-likelihood is flat, so this moves it by
/// less than [`LIKELIHOOD_TIE`].
const RANKING_PRECISION: f64 = 1e-8;

/// The solves for the two ends feed the one for the width, so they are this much more precise.
const REACH_PRECISION_RATIO: f64 = 1.0 / 64.0;

/// `[min, mode, max]`, with the lowest mode on a tie. The mode is always a value of the sample.
///
/// The likelihood can have several local maxima over the mode, so the search is global: it keeps blocks of modes with an
/// upper bound each, and splits the block with the highest one until that block is a single mode.
pub(crate) fn triangular(sample: &[f64]) -> Estimate<3> {
    let mut values = sample.to_vec();
    values.sort_unstable_by(f64::total_cmp);
    let (min, max) = (values[0], values[values.len() - 1]);
    let range = max - min;
    if !(range > 0.0 && range.is_finite()) {
        return Ok(None);
    }
    let scaled = TriangularSample::new(&values, range);
    let tie = LIKELIHOOD_TIE * values.len() as f64;
    let mut blocks = vec![scaled.block(0, scaled.starts.len() - 2, TriangularEnds::default())];
    let mut best: Option<ModeBlock> = None;
    let mut lowest_tie = f64::NEG_INFINITY;
    loop {
        if best.is_none() {
            let bounds = blocks.iter().map(|block| block.ends.likelihood);
            let highest = bounds.max_by(f64::total_cmp).unwrap_or(f64::NAN);
            lowest_tie = settled(highest)? - tie;
        }
        // The lowest of the blocks that tie. Without this order, a sample whose likelihood is flat in the mode up to
        // rounding would be split into all of its modes.
        let next = (0..blocks.len())
            .filter(|&i| blocks[i].ends.likelihood >= lowest_tie)
            .filter(|&i| best.is_none_or(|best| blocks[i].first < best.first))
            .min_by_key(|&i| blocks[i].first);
        let Some(next) = next else {
            break;
        };
        let block = blocks.swap_remove(next);
        if block.first == block.last {
            best = Some(block);
        } else {
            let middle = block.first + (block.last - block.first) / 2;
            blocks.push(scaled.block(block.first, middle, block.ends));
            blocks.push(scaled.block(middle + 1, block.last, block.ends));
        }
    }
    let ModeBlock { first, ends, .. } = best.ok_or(Unsettled)?;
    let mode = scaled.starts[first];
    let ends = scaled.best_ends(f64::EPSILON, mode..scaled.starts[first + 1], mode, ends);
    settled(ends.likelihood)?;
    let (mut low, mut high) = (min - range * ends.below, max + range * ends.above);
    // An end past the sample can round onto its outermost value, where the density is zero.
    if ends.below > 0.0 {
        low = low.min(min.next_down());
    }
    if ends.above > 0.0 {
        high = high.max(max.next_up());
    }
    Ok((high - low)
        .is_finite()
        .then_some([low, values[mode], high]))
}

/// A sorted sample in units of its range.
struct TriangularSample {
    /// The distance of each value from the smallest one.
    from_min: Vec<f64>,
    /// The distance of each value from the largest one.
    from_max: Vec<f64>,
    /// Where each distinct value starts, then the size of the sample.
    starts: Vec<usize>,
}

/// The modes from one distinct value to another, both included, by their positions in [`TriangularSample::starts`].
#[derive(Clone, Copy)]
struct ModeBlock {
    first: usize,
    last: usize,
    /// For a single mode its best ends, and for more an upper bound on the likelihood of each.
    ends: TriangularEnds,
}

/// How far the support reaches past the smallest and the largest value, and the log-likelihood there.
#[derive(Clone, Copy, Default)]
struct TriangularEnds {
    below: f64,
    above: f64,
    likelihood: f64,
}

impl TriangularSample {
    fn new(values: &[f64], range: f64) -> Self {
        let (min, max) = (values[0], values[values.len() - 1]);
        let from_min: Vec<f64> = values.iter().map(|x| (x - min) / range).collect();
        let from_max: Vec<f64> = values.iter().map(|x| (max - x) / range).collect();
        // A value whose distance from an end underflows counts as that end.
        let is_start = |&i: &usize| {
            values[i - 1] < values[i]
                && from_min[i] >= f64::MIN_POSITIVE
                && from_max[i - 1] >= f64::MIN_POSITIVE
        };
        let mut starts = vec![0];
        starts.extend((1..values.len()).filter(is_start));
        starts.push(values.len());
        Self {
            from_min,
            from_max,
            starts,
        }
    }

    /// The bound leaves out the values inside the block, whose terms are never positive. What is left is convex in the
    /// mode, so its largest value is at one of the two ends of the block.
    fn block(&self, first: usize, last: usize, seed: TriangularEnds) -> ModeBlock {
        let inside = self.starts[first]..self.starts[last + 1];
        let ends = self.best_ends(RANKING_PRECISION, inside.clone(), self.starts[first], seed);
        if first == last {
            return ModeBlock { first, last, ends };
        }
        let at_last = self.best_ends(RANKING_PRECISION, inside, self.starts[last], ends);
        let is_higher = at_last.likelihood.total_cmp(&ends.likelihood).is_gt();
        ModeBlock {
            first,
            last,
            ends: if is_higher { at_last } else { ends },
        }
    }

    /// The best ends for the mode at one index, from the values that are not `inside` the block.
    ///
    /// With the values `x`, the ends `a` and `b` and the mode `c`, the log-likelihood is
    /// `-n ln(b - a) + sum of ln((x - a) / (c - a)) on the left + sum of ln((b - x) / (b - c)) on the right`. At its
    /// maximum the derivative of each sum equals `n / (b - a)`, so the width decides both ends and is the one unknown.
    fn best_ends(
        &self,
        precision: f64,
        inside: Range<usize>,
        mode: usize,
        seed: TriangularEnds,
    ) -> TriangularEnds {
        let size = self.from_min.len() as f64;
        let seed_width = 1.0 + seed.below + seed.above;
        let side = |distances, to_mode, reach: f64| TriangularSide {
            distances,
            to_mode,
            last: Cell::new(SolvedReach {
                pull: size / seed_width,
                ln_reach: reach.ln(),
                slope: 0.0,
            }),
        };
        let left = side(
            &self.from_min[..inside.start],
            self.from_min[mode],
            seed.below,
        );
        let right = side(
            &self.from_max[inside.end..],
            self.from_max[mode],
            seed.above,
        );
        let reach_precision = (precision * REACH_PRECISION_RATIO).max(f64::EPSILON);
        let ends_at = |ln_width: f64| {
            let pull = size / ln_width.exp();
            (
                left.reach(reach_precision, pull),
                right.reach(reach_precision, pull),
            )
        };
        let largest = (size / inside.len() as f64).ln();
        let ln_width =
            bracketed_newton_within(precision, seed_width.ln(), 0.0, largest, |ln_width| {
                let ((below, by_below), (above, by_above)) = ends_at(ln_width);
                let width = 1.0 + below + above;
                (ln_width - width.ln(), 1.0 - (by_below + by_above) / width)
            });
        let ((below, _), (above, _)) = ends_at(ln_width);
        TriangularEnds {
            below,
            above,
            likelihood: left.log_likelihood(below) + right.log_likelihood(above)
                - size * (below + above).ln_1p(),
        }
    }
}

/// The values on one side of the mode, by their distance from the outermost one.
struct TriangularSide<'a> {
    distances: &'a [f64],
    to_mode: f64,
    /// The seed of the next solve.
    last: Cell<SolvedReach>,
}

/// A solution of [`TriangularSide::reach`].
#[derive(Clone, Copy)]
struct SolvedReach {
    pull: f64,
    ln_reach: f64,
    /// The derivative of `ln_reach` in `-ln(pull)`.
    slope: f64,
}

impl TriangularSide<'_> {
    /// The `reach` at which the derivative of [`Self::log_likelihood`] is `pull`, and the derivative of that `reach` in
    /// `-ln(pull)`. With no value on this side, the end is the mode.
    fn reach(&self, precision: f64, pull: f64) -> (f64, f64) {
        if self.distances.is_empty() {
            return (0.0, 0.0);
        }
        // The outermost value alone gives the lowest derivative, and every value in its place the highest.
        let reach_of_ties = |count: f64| {
            let product = count * self.to_mode / pull;
            2.0 * product / (self.to_mode + (self.to_mode * self.to_mode + 4.0 * product).sqrt())
        };
        let (lo, hi) = (
            reach_of_ties(1.0).ln(),
            reach_of_ties(self.distances.len() as f64).ln(),
        );
        let last = self.last.get();
        let seed = last.ln_reach + last.slope * (last.pull / pull).ln();
        let fall = Cell::new(1.0);
        let ln_reach = bracketed_newton_within(precision, seed, lo, hi, |ln_reach| {
            let (derivative, slope) = self.derivative(ln_reach.exp());
            fall.set(slope);
            ((pull / derivative).ln(), slope)
        });
        let slope = fall.get().recip();
        self.last.set(SolvedReach {
            pull,
            ln_reach,
            slope,
        });
        let reach = ln_reach.exp();
        (reach, reach * slope)
    }

    /// The derivative of [`Self::log_likelihood`], and how fast its logarithm falls in `ln(reach)`.
    fn derivative(&self, reach: f64) -> (f64, f64) {
        let width = reach + self.to_mode;
        let [first, second] = sums(self.distances, |distance| {
            let reciprocal = (reach + distance).recip();
            let term = (self.to_mode - distance) * reciprocal;
            [term, term * reciprocal]
        });
        (first / width, reach * (second / first + width.recip()))
    }

    /// `sum of ln((reach + distance) / (reach + to_mode))`.
    fn log_likelihood(&self, reach: f64) -> f64 {
        let width = reach + self.to_mode;
        ln_product(self.distances, |distance| (reach + distance) / width)
    }
}
