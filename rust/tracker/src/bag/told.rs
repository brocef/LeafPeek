//! The messages of one name, and what was seen to go. Follows `Told`, `Gone` and `_as_many` in `bag.py`.

use super::BACK;

/// A stack is picked up at once. Give or take a tenth: some can be used or gained in the same moment. Follows `_as_many`.
pub(super) fn as_many(told: i64, went: i64) -> bool {
    (told - went).abs() <= went.div_euclid(10)
}

/// How many of these times, which are in order, are not after this one. Python's `bisect_right`.
fn until(times: &[f64], time: f64) -> usize {
    times.partition_point(|&one| one <= time)
}

/// Some were seen to go, and the messages of picking them up again may still come. Follows `Gone`.
#[derive(Debug, Clone, Copy, PartialEq)]
pub(super) struct Gone {
    pub at: f64,
    pub count: i64,
    /// Before comparing began anew.
    pub earlier: bool,
    /// In the use tab: only a message of as many tells of them, since bundles are also dropped.
    pub stack: bool,
    /// How many more of the thing the places had when they left (`Bag::came`).
    pub came: i64,
}

impl Gone {
    pub fn new(at: f64, count: i64) -> Self {
        Self { at, count, earlier: false, stack: false, came: 0 }
    }

    /// How many of a message were these. Follows `Gone.of`.
    pub fn of(&self, count: i64) -> i64 {
        if self.stack {
            return if as_many(count, self.count) { count } else { 0 };
        }
        if (count > 1) == (self.count > 1) { count.min(self.count) } else { 0 }
    }

    /// Whether they still lay on the ground at this time.
    pub fn still_lies(&self, now: f64) -> bool {
        now <= self.at + BACK
    }
}

/// A message: when it was told, how many, and how many of them had been seen to go before, and so were picked up again.
#[derive(Debug, Clone, Copy)]
struct Message {
    count: i64,
    again: i64,
}

/// The messages of one name in the order of their times, with running sums, so that a long session takes no longer to ask than a short one.
/// Follows `Told`.
#[derive(Debug, Clone, Default)]
pub(super) struct Told {
    times: Vec<f64>,
    messages: Vec<Message>,
    /// The sums of the messages up to each one and with it: how many, and how many of them were picked up again.
    sums: Vec<(i64, i64)>,
}

impl Told {
    pub fn add(&mut self, time: f64, count: i64, again: i64) {
        let at = until(&self.times, time);
        self.times.insert(at, time);
        self.messages.insert(at, Message { count, again });
        self.sum_from(at);
    }

    /// The sum of the first so many messages.
    fn sum(&self, messages: usize) -> (i64, i64) {
        messages.checked_sub(1).and_then(|last| self.sums.get(last)).copied().unwrap_or_default()
    }

    /// Follows `_sum_from`.
    fn sum_from(&mut self, first: usize) {
        self.sums.truncate(first);
        let mut sum = self.sum(first);
        for message in self.messages.iter().skip(first) {
            sum = (sum.0 + message.count, sum.1 + message.again);
            self.sums.push(sum);
        }
    }

    /// How many were told after the one time and by the other, and how many of them had only been picked up again. Follows `between`.
    pub fn between(&self, after: f64, by: f64) -> (i64, i64) {
        let (first, end) = (until(&self.times, after), until(&self.times, by));
        if first >= end {
            return (0, 0);
        }
        let (before, all) = (self.sum(first), self.sum(end));
        (all.0 - before.0, all.1 - before.1)
    }

    /// Gives up to `most` of the gains told after `to` and by `by` the time `to`. Returns how many. Follows `bring_forward`.
    pub fn bring_forward(&mut self, to: f64, by: f64, most: i64) -> i64 {
        let (mut at, mut moved) = (until(&self.times, to), 0);
        while moved < most {
            let (Some(&time), Some(&Message { count, again })) = (self.times.get(at), self.messages.get(at)) else { break };
            if time > by {
                break;
            }
            let take = count.min(most - moved);
            if take == count {
                self.times.remove(at);
                self.messages.remove(at);
            } else if let Some(message) = self.messages.get_mut(at) {
                *message = Message { count: count - take, again: again - again.min(take) };
            }
            self.add(to, take, again.min(take));
            at += 1 + usize::from(take < count);
            moved += take;
        }
        moved
    }

    /// Finds the messages, by this time, that told of what went. Returns how many are still on the ground. Follows `pay_back`.
    pub fn pay_back(&mut self, gone: Gone, by: f64) -> i64 {
        let mut left = gone.count;
        for at in until(&self.times, gone.at)..until(&self.times, by.min(gone.at + BACK)) {
            let Some(message) = self.messages.get_mut(at) else { break };
            let back = if left == 0 { 0 } else { Gone { count: left, ..gone }.of(message.count - message.again) };
            if back != 0 {
                message.again += back;
                self.sum_from(at);
                left = if gone.stack { 0 } else { (left - back).max(0) };
            }
        }
        left
    }
}
