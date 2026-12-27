//! Stretches of time that do not count, such as a pause, or the time while the game was minimised. Follows `leafpeek/helpers/stretches.py`.

use python::sum;

use crate::numbers::{least, most};

/// Each second is left out once, whatever it is left out for: stretches that touch or overlap are one. Times are in seconds, as in an event's `time`.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Stretches {
    /// In order of time, and none touches another.
    closed: Vec<(f64, f64)>,
    /// Those that go on, by their reason, with their beginnings.
    open: Vec<(String, f64)>,
}

impl Stretches {
    /// Since when no time counts, or None while it does.
    pub fn since(&self) -> Option<f64> {
        let mut starts = self.open.iter().map(|(_, start)| *start);
        starts.next().map(|first| least(first, starts))
    }

    /// Since when the one with this reason goes on, or None.
    pub fn begun(&self, reason: &str) -> Option<f64> {
        self.open.iter().find(|(its, _)| its == reason).map(|(_, start)| *start)
    }

    pub fn goes_on(&self, reason: &str) -> bool {
        self.begun(reason).is_some()
    }

    /// Leaves out a stretch that is over. It can be told late.
    pub fn add(&mut self, start: f64, end: f64) {
        if end <= start {
            return;
        }
        let (touching, mut apart): (Vec<_>, Vec<_>) = self.closed.iter().copied().partition(|one| one.0 <= end && one.1 >= start);
        apart.push((least(start, touching.iter().map(|one| one.0)), most(end, touching.iter().map(|one| one.1))));
        apart.sort_by(|one, other| one.0.total_cmp(&other.0));
        self.closed = apart;
    }

    /// No time counts from here on, until `end` with the same reason. A second beginning says nothing new.
    pub fn begin(&mut self, reason: &str, time: f64) {
        if !self.goes_on(reason) {
            self.open.push((reason.to_owned(), time));
        }
    }

    /// Nothing where it did not begin. Time goes on counting only once no other reason is open.
    pub fn end(&mut self, reason: &str, time: f64) {
        if let Some(start) = self.taken(reason) {
            self.add(start, time);
        }
    }

    /// This stretch was none: its time counts after all.
    pub fn cancel(&mut self, reason: &str) {
        self.taken(reason);
    }

    fn taken(&mut self, reason: &str) -> Option<f64> {
        let place = self.open.iter().position(|(its, _)| its == reason)?;
        Some(self.open.remove(place).1)
    }

    /// Drops the stretches that were over by then.
    pub fn forget(&mut self, before: f64) {
        self.closed.retain(|one| one.1 > before);
    }

    /// In order of time, none touching another. One that goes on has no end (infinity).
    pub fn all(&self) -> Vec<(f64, f64)> {
        let Some(since) = self.since() else { return self.closed.clone() };
        let (mut joined, later): (Vec<_>, Vec<_>) = self.closed.iter().copied().partition(|one| one.1 < since);
        joined.push((least(since, later.iter().map(|one| one.0)), f64::INFINITY));
        joined
    }

    /// How much of the time between these two is left out.
    pub fn seconds(&self, start: f64, end: f64) -> f64 {
        sum(self.all().into_iter().map(|(first, last)| most(0.0, [least(last, [end]) - most(first, [start])])))
    }
}
