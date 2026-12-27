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

#[cfg(test)]
mod tests {
    use super::*;

    /// After `test_the_running_sums_of_messages_are_the_sums`: messages in and out of order, some brought forward, against a plain list of them.
    #[test]
    fn the_running_sums_of_messages_are_the_sums() {
        let mut seed: u64 = 1;
        // Python's own test draws with its `random`; any numbers do
        let mut draw = |most: u64| {
            seed = seed.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
            (seed >> 33) % most
        };
        for _ in 0..200 {
            let (mut told, mut plain, mut now) = (Told::default(), Vec::<(f64, i64, i64)>::new(), 0.0);
            for _ in 0..draw(31) {
                now += [0.0, 0.5, 1.0, 7.0].get(draw(4) as usize).copied().unwrap_or_default();
                let time = f64::max(0.0, now - [0.0, 0.0, 0.0, 1.0, 2.5].get(draw(5) as usize).copied().unwrap_or_default());
                let count = if draw(3) == 0 { 15 } else { 1 };
                let again = if draw(10) < 3 { count } else { 0 };
                told.add(time, count, again);
                plain.push((time, count, again));
                if draw(5) == 0 {
                    let (to, most) = (now - 0.5 * (1 + draw(5)) as f64, 1 + draw(20) as i64);
                    let mut later: Vec<usize> = (0..plain.len()).filter(|&i| plain.get(i).is_some_and(|one| to < one.0 && one.0 <= now)).collect();
                    later.sort_by(|a, b| plain.get(*a).map(|one| one.0).partial_cmp(&plain.get(*b).map(|one| one.0)).unwrap_or(std::cmp::Ordering::Equal));
                    let mut moved = 0;
                    for i in later {
                        let Some(one) = plain.get_mut(i) else { continue };
                        let take = one.1.min(most - moved);
                        let its = one.2.min(take);
                        moved += take;
                        (one.1, one.2) = (one.1 - take, one.2 - its);
                        plain.push((to, take, its));
                    }
                    assert_eq!(told.bring_forward(to, now, most), moved);
                }
            }
            let (one, other) = (draw(1000) as f64 / 1000.0 * (now + 2.0) - 1.0, draw(1000) as f64 / 1000.0 * (now + 2.0) - 1.0);
            let (after, by) = (one.min(other), one.max(other));
            let between = plain.iter().filter(|one| after < one.0 && one.0 <= by).fold((0, 0), |sum, one| (sum.0 + one.1, sum.1 + one.2));
            assert_eq!(told.between(after, by), between);
            assert!(told.between(by, after) == (0, 0));
        }
    }
}
