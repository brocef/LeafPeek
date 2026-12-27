//! Rates per hour (design section 8.4). Follows `leafpeek/helpers/rates.py`.

use std::collections::VecDeque;

use crate::Stretches;
use crate::numbers::sum;

/// Seconds; a rate over less says little.
const SHORTEST: f64 = 30.0;

/// How fast something grows, over the last minutes that count: a stretch that is left out neither fills them nor empties them, so after a break the
/// rate goes on from where it stood. Times are in seconds, as in an event's `time`.
///
/// In Python a program can hand in the stretches that it keeps itself, for several rates or for a length too (`left_out`). Two owners of one thing are
/// awkward in Rust, so there they are handed in each time: `add_without` and `per_hour_without`, in place of `add`, `skip` and `per_hour`.
#[derive(Debug, Clone)]
pub struct RateTracker {
    window: f64,
    start: Option<f64>,
    amounts: VecDeque<(f64, f64)>,
    own: Stretches,
}

impl Default for RateTracker {
    fn default() -> Self {
        Self::new(10.0)
    }
}

impl RateTracker {
    pub fn new(window_minutes: f64) -> Self {
        Self { window: window_minutes * 60.0, start: None, amounts: VecDeque::new(), own: Stretches::default() }
    }

    /// The first amount only starts the clock: how long it took to gain is not known.
    pub fn add(&mut self, time: f64, amount: f64) {
        if let Some(oldest) = took(&mut self.start, &mut self.amounts, self.window, &self.own, time, amount) {
            self.own.forget(oldest);
        }
    }

    /// Leaves out a stretch of time, for example while the game was minimised. It can be told late, after amounts in it: they still count.
    pub fn skip(&mut self, start: f64, end: f64) {
        self.own.add(start, end);
    }

    /// The rate at this time, or None when there is too little to work it out from.
    pub fn per_hour(&self, time: f64) -> Option<f64> {
        self.per_hour_without(&self.own, time)
    }

    /// As `add`, where a program keeps the stretches itself. None of them is forgotten.
    pub fn add_without(&mut self, left_out: &Stretches, time: f64, amount: f64) {
        took(&mut self.start, &mut self.amounts, self.window, left_out, time, amount);
    }

    /// As `per_hour`, where a program keeps the stretches itself. The rate stands still while one goes on.
    pub fn per_hour_without(&self, left_out: &Stretches, time: f64) -> Option<f64> {
        let since = f64::max(self.start?, back_from(left_out, time, self.window));
        let seconds = time - since - left_out.seconds(since, time);
        let counted = self.amounts.iter().filter(|(at, _)| since < *at && *at <= time);
        (seconds >= SHORTEST).then(|| sum(counted.map(|(_, amount)| *amount)) * 3600.0 / seconds)
    }
}

/// Takes in an amount, and gives the time before which nothing is needed any more; None for the first one. Seen from the gain before, and twice the
/// window, since a stretch can be told late: after the gain that ends it, or by up to a window.
fn took(start: &mut Option<f64>, amounts: &mut VecDeque<(f64, f64)>, window: f64, left_out: &Stretches, time: f64, amount: f64) -> Option<f64> {
    let Some(first) = *start else {
        *start = Some(time);
        return None;
    };
    let oldest = back_from(left_out, amounts.back().map_or(first, |(at, _)| *at), 2.0 * window);
    amounts.push_back((time, amount));
    while amounts.front().is_some_and(|(at, _)| *at <= oldest) {
        amounts.pop_front();
    }
    Some(oldest)
}

/// The time from which on, up to `time`, so many seconds count.
fn back_from(left_out: &Stretches, time: f64, seconds: f64) -> f64 {
    let mut since = time - seconds;
    for (start, end) in left_out.all().into_iter().rev() {
        if end <= since {
            break;
        }
        since -= f64::max(0.0, f64::min(end, time) - start);
    }
    since
}
