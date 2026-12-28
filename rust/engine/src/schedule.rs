//! When a look is due, and when a picture between two looks fits. It has no clock of its own.

use std::collections::VecDeque;

/// Looks a second at most, whatever the player or a program chose, but for `inputs::CHANNEL_RATE`: the rules that ask for a second look were tried up to here.
pub const LOOKS: f64 = 5.0;
/// Seconds from one asking to the next picture between, at least: a screen seldom shows more pictures.
const APART: f64 = 1.0 / 60.0;
/// Seconds kept free before the next look, at least, beside those for reading. The system is not waited for in them, so that a picture which came at the
/// last moment can still be copied. Where copying takes longer, as a large window's on a Mac, it is as long as that.
const RESERVE: f64 = 0.01;
/// One that has to come sooner than its place is asked for so many seconds sooner still, since a wait may last a little longer than it should.
const WAKING: f64 = 0.002;
/// After a picture between that ran out of its time there is none until so many looks have come. The system may still be at work on it, and then the look has
/// to wait: that must not happen look after look. The same holds for one that was still being read when the look was due.
const LOOKS_ALONE: usize = 5;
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
    /// So many looks have to come before there are pictures between again.
    alone: usize,
    /// How long the system takes to answer.
    answering: Slowest,
    /// How long copying the picture, cutting it and comparing it take after that. A look tells it too, so it is known before the first picture between.
    copying: Slowest,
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

    /// A look was asked for at `asked`, the system had its picture at `answered`, and it is there `now`, to be read. The next look is due at `due`.
    pub fn looked(&mut self, asked: f64, answered: f64, now: f64, due: f64) {
        self.took(asked, answered, now);
        (self.asked, self.handed, self.gap) = (asked, Some(now), None);
        self.alone = self.alone.saturating_sub(1);
        if !self.has_between() || self.alone > 0 {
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
            // It was one between when one was asked for since the look
            if self.gap.is_some_and(|gap| gap.asked > 0 && now > gap.due + SAME) {
                self.too_late();
            }
        }
    }

    /// The one asked for last shows what the last picture showed. To find that out it was copied and compared, so a rest as long as that takes comes after it too.
    pub fn unchanged(&mut self, now: f64) {
        self.rested = now + self.copying.get();
    }

    /// No more pictures until the next look: this one failed, or the look did.
    pub fn end(&mut self) {
        self.gap = None;
    }

    /// The one asked for last ran out of its time.
    pub fn too_late(&mut self) {
        (self.gap, self.alone) = (None, LOOKS_ALONE);
    }

    /// A picture that the system had before it was asked for, as Windows may, took nothing but copying.
    fn took(&mut self, asked: f64, answered: f64, now: f64) {
        let answered = answered.max(asked).min(now);
        self.answering.note(answered - asked);
        self.copying.note(now - answered);
    }

    /// How long before a look the system is waited for at most: what comes then can still be copied, and be read if it was copied in no time.
    fn kept_free(&self) -> f64 {
        self.reading.get() + self.copying.get().max(RESERVE)
    }

    /// How long before a look a picture between must be asked for, at the latest.
    fn needed(&self) -> f64 {
        self.answering.get() + self.kept_free()
    }

    /// When to ask for the next picture between; None when none fits any more before the next look. They lie evenly between the looks, but one that would
    /// hardly fit at its place comes sooner, and one whose place has passed comes at once.
    pub fn next(&self, now: f64) -> Option<f64> {
        let gap = self.gap?;
        let place = match gap.most {
            None => gap.look,
            Some(most) if gap.asked < most => gap.look + (gap.due - gap.look) * f64::from(gap.asked + 1) / f64::from(most + 1),
            Some(_) => return None,
        };
        let needed = self.needed();
        // Sooner by the copying too, where there is room: then one that the system gives a little later than the others is still in time
        let at = place.min(gap.due - needed - self.copying.get() - WAKING).max(now).max(self.asked + APART).max(self.rested);
        (at + needed <= gap.due + SAME).then_some(at)
    }

    /// Asks for it now: the moment until which the system may be waited for, so that the picture can be copied and read before the look. None when the wait
    /// before it lasted too long.
    pub fn ask(&mut self, now: f64) -> Option<f64> {
        let (needed, kept_free) = (self.needed(), self.kept_free());
        let gap = self.gap.as_mut()?;
        if now + needed > gap.due + SAME {
            self.gap = None;
            return None;
        }
        gap.asked += 1;
        self.asked = now;
        Some(gap.due - kept_free)
    }

    /// The picture asked for last is there, a new one, which the system had at `answered`. Whether it can still be read before the look, for which it is then
    /// handed over; if not, there is none until that look.
    pub fn came(&mut self, answered: f64, now: f64) -> bool {
        self.took(self.asked, answered, now);
        let Some(gap) = self.gap else { return false };
        if now > gap.due + SAME {
            self.too_late();
            return false;
        }
        let fits = now + self.reading.get() <= gap.due + SAME;
        if fits {
            self.handed = Some(now);
        } else {
            self.gap = None;
        }
        fits
    }
}

#[cfg(test)]
mod tests {
    use super::{RESERVE, Schedule, between_looks};

    #[test]
    fn a_picture_that_the_system_had_before_it_was_asked_for_took_only_its_copying() {
        let mut schedule = Schedule::default();
        schedule.set_rate(10.0);
        schedule.looked(1.0, 0.2, 1.003, 1.2); // as on Windows, where nothing had changed for 0.8 seconds
        schedule.back(1.007);
        assert!(schedule.next(1.007).is_some_and(|at| (at - 1.1).abs() < 1e-9));
        assert!(schedule.ask(1.1).is_some_and(|until| (until - (1.2 - 0.004 - RESERVE)).abs() < 1e-9));
        assert!(schedule.came(0.9, 1.103));
        assert!((schedule.copying.get() - 0.003).abs() < 1e-9 && schedule.answering.get() == 0.0);
    }

    #[test]
    fn looks_are_never_closer_than_at_five_a_second() {
        assert_eq!([1.0, 4.0, 5.0, 6.0, 20.0, -1.0].map(between_looks), [1.0, 0.25, 0.2, 0.2, 0.2, 0.2]);
    }
}
