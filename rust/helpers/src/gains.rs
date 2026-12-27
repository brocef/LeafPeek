//! EXP, mesos and items from the game's messages, each told once. Follows `leafpeek/helpers/gains.py`, where the reasons for the numbers are.
//!
//! The same message often appears several times in a row, so what counts is how far the stack of lines moved since the last observation: that many lines
//! are new.

use engine::{Data, Datum, Emit, Helper, Now};
use picture::LetterSet;
use reader::gain_messages::alike;
use reader::tables::items::{self, Category};
use types::{GainKind, GainLine, Value};

use crate::numbers::{least, median, most};

/// The share of its strength a line can lose in a second.
const FASTEST: f64 = 1.3;
/// The share it loses at least.
const SLOWEST: f64 = 0.1;
/// The share it normally loses at most.
const USUAL: f64 = 0.2;
/// How far a measured strength can be off.
const SHAKE: f64 = 0.02;
const GONE: f64 = 0.25;
/// A line this strong is normally read.
const CLEAR: f64 = 0.6;
/// The speed of fading taken before any was seen: that of slow play, so that a line which hardly fades is not taken for a new one.
const START: f64 = 0.2;
/// A speed counts as at least this: below it, the fading in one picture is no more than `SHAKE`.
const LEAST: f64 = 0.15;
/// A new line has seldom faded by more than this many times the speed since the last picture.
const LIKELY: f64 = 1.5;
/// How much brighter than before something behind it can make a line look.
const BRIGHTER: f64 = 0.06;
/// Lines that lost less than this share of what the speed says hardly faded.
const HARDLY: f64 = 0.2;
/// What it costs to say that lines stayed which hardly faded.
const STILL: f64 = 1.8;

/// What was read in a place, and when.
type Seen = Option<(GainLine, f64)>;

/// An item the table lacks: its name, how many, and its category.
type Unknown = (String, i64, String);

#[derive(Debug, Clone)]
pub struct Gains {
    /// What was last read in each place, newest first. None before the first look.
    lines: Option<Vec<Seen>>,
    told: Vec<bool>,
    /// An item the table lacks, read once.
    item: Vec<Option<Unknown>>,
    time: f64,
    /// The lines last read, to tell a picture that stands still.
    seen: Vec<Option<GainLine>>,
    /// The share of their strength that the lines lost in a second when last seen.
    speed: f64,
}

impl Default for Gains {
    fn default() -> Self {
        Self { lines: None, told: Vec::new(), item: Vec::new(), time: -1.0, seen: Vec::new(), speed: START }
    }
}

/// `moved` new ones before the old ones, as many as there are places.
fn pushed<T: Clone>(new: T, moved: usize, old: &[T], places: usize) -> Vec<T> {
    std::iter::repeat_n(new, moved).chain(old.iter().cloned()).take(places).collect()
}

impl Helper for Gains {
    fn on_observation(&mut self, now: &Now, emit: &mut Emit) -> Result<(), String> {
        if now.events.iter().any(|event| event.kind == "stint_started") {
            *self = Self::default();
        }
        match now.state.get("gain_lines") {
            // Not read yet, or not any more, since nobody needs them: lines from before are not compared with later ones
            None => *self = Self::default(),
            Some(accepted) if accepted.visible => match &accepted.value {
                Value::Gains(lines) => self.look(lines, accepted.read_at, now.letters, emit),
                _ => return Err("gain_lines holds something else than lines".to_owned()),
            },
            Some(_) => {}
        }
        Ok(())
    }
}

impl Gains {
    fn look(&mut self, lines: &[Option<GainLine>], time: f64, letters: LetterSet, emit: &mut Emit) {
        if time == self.time {
            return; // not read again, for example during an identity check
        }
        let Some(before) = &mut self.lines else {
            self.seen = lines.to_vec();
            self.lines = Some(lines.iter().map(|line| line.clone().map(|line| (line, time))).collect());
            (self.told, self.item) = (lines.iter().map(Option::is_some).collect(), vec![None; lines.len()]);
            self.time = time;
            return;
        };
        if lines.iter().any(Option::is_some) && self.seen == lines {
            // Exactly the lines of the last picture: the picture stands still, as when the browser share sends its last one again while the game's window
            // does not change. Nothing is new, and the time kept for each line moves on with the clock, so that the next picture is compared with these
            // lines as they were just now.
            let step = time - self.time;
            for (_, read_at) in before.iter_mut().flatten() {
                *read_at += step;
            }
            self.time = time;
            return;
        }
        self.seen = lines.to_vec();
        let (moved, speed) = moved(before, lines, time, self.time, self.speed, letters);
        let size = lines.len();
        let old = pushed(None, moved, before, size);
        self.told = pushed(false, moved, &self.told, size);
        self.item = pushed(None, moved, &self.item, size);
        let kept = lines.iter().zip(old).map(|(line, old)| line.clone().map(|line| (line, time)).or(old.filter(|old| is_kept(old, time))));
        self.lines = Some(kept.collect());
        (self.speed, self.time) = (speed, time);
        // The oldest first
        for ((line, told), item) in lines.iter().zip(&mut self.told).zip(&mut self.item).rev() {
            if let Some(line) = line.as_ref().filter(|_| !*told) {
                *told = tell(line, item, emit);
            }
        }
    }
}

/// Tells of a line, and gives whether it did. Follows `Gains._tell`.
fn tell(line: &GainLine, item: &mut Option<Unknown>, emit: &mut Emit) -> bool {
    let category = Category::named(&line.category);
    let amount = Datum::from(line.amount);
    match line.kind {
        // One message in six is read in one picture only, so a name the table has is told at its first reading. A name the table lacks is often a
        // misreading, such as the end of a name whose beginning was not found, and is told when it is read twice.
        GainKind::Item if !category.is_some_and(|category| items::known(&line.item, Some(category))) => {
            let name = (line.item.clone(), line.amount, line.category.clone());
            if item.as_ref() != Some(&name) {
                *item = Some(name);
                return false;
            }
            emit("item_not_in_table", Data::from([("item", line.item.as_str().into()), ("count", amount), ("category", line.category.as_str().into())]));
        }
        GainKind::Item => {
            let found = category.and_then(|category| items::identify(&line.item, category));
            let ids: Vec<i64> = found.map(|found| found.ids.iter().copied().map(i64::from).collect()).unwrap_or_default();
            let data = [
                ("item", found.map_or(line.item.as_str(), |found| found.name).into()),
                ("count", amount),
                ("category", line.category.as_str().into()),
                ("id", found.and_then(items::Item::id).map(i64::from).into()),
                ("ids", ids.into()),
            ];
            emit("item_gained", Data::from(data));
        }
        GainKind::Mesos => emit("mesos_gained", Data::from([("amount", amount)])),
        GainKind::Exp | GainKind::PartyExp => emit("exp_received", Data::from([("amount", amount), ("party_bonus", (line.kind == GainKind::PartyExp).into())])),
    }
    true
}

/// Whether a line that could not be read this time is kept: until it has probably faded away. Follows `_kept`.
fn is_kept((line, read_at): &(GainLine, f64), time: f64) -> bool {
    line.strength - (time - read_at) / 3.0 > 0.08
}

/// Whether two lines can be one message. Two items with the same count are two messages, unless their names are alike. Follows `_same`.
fn same(old: &GainLine, new: &GainLine, letters: LetterSet) -> bool {
    (old.kind, old.amount) == (new.kind, new.amount) && (old.kind != GainKind::Item || alike(old, new, letters))
}

/// A line that stayed: what it lost, in how many seconds, and its strength now.
struct Stayed {
    lost: f64,
    seconds: f64,
    strength: f64,
}

/// How many lines are new: the number of places the old ones moved up that explains best what is seen now. `since` is the time of the last observation,
/// and `speed` how fast the lines faded then. Also gives how fast they fade now. Follows `_moved`.
fn moved(old: &[Seen], new: &[Option<GainLine>], time: f64, since: f64, speed: f64, letters: LetterSet) -> (usize, f64) {
    if new.iter().all(Option::is_none) {
        return (0, speed);
    }
    let expected = most(speed, [LEAST]);
    // A new line is at least `youngest` strong; at the speed of the moment, at least `likely`; and normally `fresh`
    let youngest = 1.0 - FASTEST * (time - since) - SHAKE;
    let likely = 1.0 - least(FASTEST, [LIKELY * expected]) * (time - since) - SHAKE;
    let fresh = 1.0 - USUAL * (time - since) - SHAKE;
    let mut best: Option<(f64, usize, Vec<Stayed>)> = None;
    for moved in 0..=new.len() {
        let mut score = -0.02 * moved as f64;
        let mut stayed: Vec<Stayed> = Vec::new();
        for line in new.iter().take(moved) {
            score += match line {
                None => -0.3,
                Some(line) if line.strength >= youngest => 0.5,
                Some(_) => -2.0,
            };
        }
        for (line, before) in new.iter().skip(moved).zip(old) {
            let Some((before, read_at)) = before else {
                score -= if line.is_some() { 0.4 } else { 0.0 };
                continue;
            };
            let seconds = time - read_at;
            let Some(line) = line else {
                if before.strength - FASTEST * seconds - SHAKE > CLEAR {
                    score -= 0.5; // it must still be here
                } else if before.strength - USUAL * seconds > CLEAR {
                    score -= GONE; // it should still be here, unless it faded quickly
                }
                continue;
            };
            let lost = before.strength - line.strength;
            if same(before, line, letters) && can_lose(lost, seconds, line.strength < likely) {
                // A line as strong as before is probably a new one, but only if it is strong: something bright behind a weaker one can hide the fading.
                score += if lost < SLOWEST * seconds && line.strength >= fresh { 0.3 } else { 1.0 };
                stayed.push(Stayed { lost, seconds, strength: line.strength });
            } else {
                score -= 2.0;
            }
        }
        // Lines that stop fading while play goes on are new ones with the same text. This is asked once for all lines and not for each, because they fade
        // together: when the game stands still for a moment, six different lines stop at once and are still the same six.
        let hardly = || median(stayed.iter().map(|line| line.lost - HARDLY * expected * line.seconds)).is_some_and(|lost| lost < -SHAKE);
        if stayed.first().is_some_and(|newest| newest.strength >= likely) && hardly() {
            score -= STILL;
        }
        if best.as_ref().is_none_or(|(most, ..)| score > *most) {
            best = Some((score, moved, stayed));
        }
    }
    let Some((_, moved, stayed)) = best else { return (0, speed) };
    (moved, median(stayed.iter().map(|line| line.lost / line.seconds)).unwrap_or(speed))
}

/// Whether one line can have lost this much strength. Only a line too weak to be a new one may look clearly brighter than before: a strong one that does
/// is a new message with the same text. Follows `_can_lose`.
fn can_lose(lost: f64, seconds: f64, weak: bool) -> bool {
    -(if weak { BRIGHTER } else { SHAKE }) <= lost && lost <= FASTEST * seconds + 2.0 * SHAKE
}
