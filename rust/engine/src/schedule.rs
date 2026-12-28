//! When a look is due, and when a picture between two looks fits. It has no clock of its own.

use std::collections::VecDeque;

/// Looks a second at most, whatever the player chose, but for `inputs::CHANNEL_RATE`: the rules that ask for a second look were tried up to here.
pub const LOOKS: f64 = 5.0;
/// Seconds from one asking to the next picture between, at least: a screen seldom shows more pictures.
const APART: f64 = 1.0 / 60.0;
/// Seconds that must be left before the next look when a picture between has been taken and read.
const RESERVE: f64 = 0.01;
/// The slowest of so many tells how long the next one may take.
const REMEMBERED: usize = 5;
/// Two sums of seconds that differ by less are the same.
const SAME: f64 = 1e-9;

/// Seconds from one look to the next, for the pictures a second that the player chose. A number below 0 is no limit.
pub fn between_looks(rate: f64) -> f64 {
    if rate < 0.0 { 1.0 / LOOKS } else { 1.0 / rate.min(LOOKS) }
}

/// Says when to take the pictures between two looks. When a look is due is only told to it: nothing here can move one.
///
/// How long taking and reading last is learned from the looks too. So one slow picture is forgotten after five others, also while none between fits.
#[derive(Debug, Default)]
pub struct Schedule {
    /// The pictures a second that the player chose; below 0 for no limit. At `LOOKS` and below there is none between.
    rate: f64,
    /// The part of a picture between that the gaps up to now still owe: at 6 a second each gap owes a fifth of one.
    owed: f64,
    gap: Option<Gap>,
    taking: Slowest,
    reading: Slowest,
    /// When a picture was last asked for.
    asked: f64,
    /// When the picture that is being read now was handed over.
    handed: Option<f64>,
    /// No picture between before this: after reading comes a rest as long, so that it takes half of one processor core at most.
    rested: f64,
}

/// The time from one look to the next.
#[derive(Debug, Clone, Copy)]
struct Gap {
    look: f64,
    due: f64,
    /// How many pictures belong in it; None for as many as fit.
    most: Option<u32>,
    /// How many were asked for.
    asked: u32,
}

/// The last few times that something lasted.
#[derive(Debug, Default)]
struct Slowest(VecDeque<f64>);

impl Slowest {
    fn note(&mut self, seconds: f64) {
        self.0.truncate(REMEMBERED - 1);
        self.0.push_front(seconds.max(0.0));
    }

    fn get(&self) -> f64 {
        self.0.iter().copied().fold(0.0, f64::max)
    }
}

impl Schedule {
    /// More pictures come from the next look on. With no more than looks, none between comes from now on.
    pub fn set_rate(&mut self, rate: f64) {
        self.rate = rate;
        if !self.has_between() {
            self.gap = None;
        }
    }

    /// Whether the player chose more pictures than looks.
    pub fn has_between(&self) -> bool {
        self.rate < 0.0 || self.rate > LOOKS
    }

    /// A look was asked for at `asked` and its picture is there `now`, to be read. The next look is due at `due`.
    pub fn looked(&mut self, asked: f64, now: f64, due: f64) {
        self.taking.note(now - asked);
        (self.asked, self.handed, self.gap) = (asked, Some(now), None);
        if !self.has_between() {
            return;
        }
        let most = (self.rate > 0.0).then(|| {
            self.owed += self.rate / LOOKS - 1.0;
            let whole = (self.owed + SAME).floor();
            self.owed -= whole;
            whole as u32
        });
        self.gap = Some(Gap { look: asked, due, most, asked: 0 });
    }

    /// Whoever reads the pictures is back for more. The first call after a picture was handed over tells how long reading it took.
    pub fn back(&mut self, now: f64) {
        if let Some(handed) = self.handed.take() {
            self.reading.note(now - handed);
            self.rested = now + (now - handed);
        }
    }

    /// No more pictures until the next look: this one failed, or the look did.
    pub fn end(&mut self) {
        self.gap = None;
    }

    /// When to ask for the next picture between; None when none fits any more before the next look. They lie evenly between the looks, but one that would
    /// not fit at its place comes sooner, and one whose place has passed comes at once.
    pub fn next(&self, now: f64) -> Option<f64> {
        let gap = self.gap?;
        let place = match gap.most {
            None => gap.look,
            Some(most) if gap.asked < most => gap.look + (gap.due - gap.look) * f64::from(gap.asked + 1) / f64::from(most + 1),
            Some(_) => return None,
        };
        let needed = self.taking.get() + self.reading.get() + RESERVE;
        let at = place.min(gap.due - needed).max(now).max(self.asked + APART).max(self.rested);
        (at + needed <= gap.due + SAME).then_some(at)
    }

    /// Asks for it now: the moment at which it must be there, so that it can be read before the look. None when the wait before it lasted too long.
    pub fn ask(&mut self, now: f64) -> Option<f64> {
        let reading = self.reading.get();
        let gap = self.gap.as_mut()?;
        if now + self.taking.get() + reading > gap.due + SAME {
            self.gap = None;
            return None;
        }
        gap.asked += 1;
        self.asked = now;
        Some(gap.due - reading)
    }

    /// The picture asked for last is there. Whether it can still be read before the look; if not, there is none until then.
    pub fn came(&mut self, now: f64) -> bool {
        self.taking.note(now - self.asked);
        let fits = self.gap.is_some_and(|gap| now + self.reading.get() <= gap.due + SAME);
        if !fits {
            self.gap = None;
        }
        fits
    }

    /// The picture that came is handed over, to be read.
    pub fn hand_over(&mut self, now: f64) {
        self.handed = Some(now);
    }
}

#[cfg(test)]
mod tests {
    use super::between_looks;

    #[test]
    fn looks_are_never_closer_than_at_five_a_second() {
        assert_eq!([1.0, 4.0, 5.0, 6.0, 20.0, -1.0].map(between_looks), [1.0, 0.25, 0.2, 0.2, 0.2, 0.2]);
    }
}
