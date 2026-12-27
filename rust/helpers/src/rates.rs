//! Rates per hour (design section 8.4). Follows `leafpeek/helpers/rates.py`.

use std::collections::VecDeque;

use python::sum;

use crate::Stretches;
use crate::numbers::{least, most};

/// Seconds; a rate over less says little.
pub const SHORTEST: f64 = 30.0;

/// How fast something grows, over the last minutes that count: a stretch that is left out neither fills them nor empties them, so after a break the
/// rate goes on from where it stood, and it stands still while one goes on. Times are in seconds, as in an event's `time`.
///
/// The stretches that are left out belong to the caller, who can use them for several rates and for a length too, and are handed in at each call. This
/// is Python's `RateTracker(left_out=...)`; a rate that keeps its own is `OwnRate`.
#[derive(Debug, Clone)]
pub struct RateTracker {
    window: f64,
    start: Option<f64>,
    amounts: VecDeque<(f64, f64)>,
}

impl Default for RateTracker {
    fn default() -> Self {
        Self::new(10.0)
    }
}

impl RateTracker {
    pub fn new(window_minutes: f64) -> Self {
        Self { window: window_minutes * 60.0, start: None, amounts: VecDeque::new() }
    }

    /// Takes in an amount. Whole numbers and fractions may be mixed, but Python then rounds the sum in another way, and the rate can differ in its last
    /// bit. The first amount only starts the clock: how long it took to gain is not known. Gives the time before which no amount and no
    /// stretch is needed any more.
    pub fn add(&mut self, time: f64, amount: f64, left_out: &Stretches) -> Option<f64> {
        let Some(start) = self.start else {
            self.start = Some(time);
            return None;
        };
        // Seen from the gain before, and twice the window, since a stretch can be told late: after the gain that ends it, or by up to a window
        let oldest = back_from(self.amounts.back().map_or(start, |(at, _)| *at), 2.0 * self.window, left_out);
        self.amounts.push_back((time, amount));
        while self.amounts.front().is_some_and(|(at, _)| *at <= oldest) {
            self.amounts.pop_front();
        }
        Some(oldest)
    }

    /// The rate at this time, or None when there is too little to work it out from.
    pub fn per_hour(&self, time: f64, left_out: &Stretches) -> Option<f64> {
        let since = most(self.start?, [back_from(time, self.window, left_out)]);
        let seconds = time - since - left_out.seconds(since, time);
        let counted = self.amounts.iter().filter(|(at, _)| since < *at && *at <= time);
        (seconds >= SHORTEST).then(|| sum(counted.map(|(_, amount)| *amount)) * 3600.0 / seconds)
    }
}

/// A rate that keeps the stretches it leaves out itself, and forgets those that are long over.
#[derive(Debug, Clone, Default)]
pub struct OwnRate {
    rate: RateTracker,
    left_out: Stretches,
}

impl OwnRate {
    pub fn new(window_minutes: f64) -> Self {
        Self { rate: RateTracker::new(window_minutes), left_out: Stretches::default() }
    }

    pub fn add(&mut self, time: f64, amount: f64) {
        if let Some(oldest) = self.rate.add(time, amount, &self.left_out) {
            self.left_out.forget(oldest);
        }
    }

    /// Leaves out a stretch of time, for example while the game was minimised. It can be told late, after amounts in it: they still count.
    pub fn skip(&mut self, start: f64, end: f64) {
        self.left_out.add(start, end);
    }

    pub fn per_hour(&self, time: f64) -> Option<f64> {
        self.rate.per_hour(time, &self.left_out)
    }
}

/// The time from which on, up to `time`, so many seconds count. Follows `RateTracker._back_from`.
fn back_from(time: f64, seconds: f64, left_out: &Stretches) -> f64 {
    let mut since = time - seconds;
    for (start, end) in left_out.all().into_iter().rev() {
        if end <= since {
            break;
        }
        since -= most(0.0, [least(end, [time]) - start]);
    }
    since
}
