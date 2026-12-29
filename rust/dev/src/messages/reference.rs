//! The reference: every message of a fast recording that LeafPeek's reader can read in at least one of all its pictures.
//!
//! It is no proof of what the game said. A line that the reader reads in no picture, or misreads in the same way in all, is missing or wrong here as it is in
//! LeafPeek. For EXP the status bar would show that. For mesos and items nothing does but looking at the pictures.
//!
//! A new message takes the lowest place and moves the others up. All fade slowly: at 60 pictures a second a line loses about 0.004 of its strength from one picture
//! to the next, and at most 0.01 was seen, while a new line with the same text is brighter than the one that stood there by 0.1 or more, unless it comes
//! less than 0.2 s behind it. So the true move is one that makes no line brighter; of several, the one that
//! leaves the fewest lines without a reason, and then the smallest. No speed of fading has to be known.

use reader::tables::items::{self, Category};
use types::{GainKind, GainLine};

use super::{KINDS, TOGETHER, of_kind};

/// A line that is brighter than in the picture before by more than this is another one.
const BRIGHTER: f64 = 0.03;
/// A line can lose no more than this share of its strength in a second (`helpers::gains`), and be measured wrong by so much.
const FASTEST: f64 = 1.3;
const SHAKE: f64 = 0.04;

/// A new line is at least this strong in its first picture.
const FRESH: f64 = 0.9;

/// What a message says. An item by its whole name, where the tables know it.
#[derive(Debug, Clone, PartialEq)]
pub struct What {
    pub kind: GainKind,
    pub amount: i64,
    pub item: String,
}

impl What {
    pub fn of(line: &GainLine) -> Self {
        let kind = line.kind.known().unwrap_or(GainKind::Exp);
        let found = Category::named(&line.category).and_then(|category| items::identify(&line.item, category));
        Self { kind, amount: line.amount, item: found.map_or_else(|| line.item.clone(), |found| found.name.to_owned()) }
    }
}

/// What one picture says.
#[derive(Debug, Clone, Default)]
pub struct Read {
    /// The newest first; None for a place without a line that could be read.
    pub lines: Vec<Option<(What, f64)>>,
    /// Fresh lines that could not be read.
    pub unread: usize,
    pub exp: Option<i64>,
    pub level: Option<i64>,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Message {
    pub what: What,
    /// The first and the last picture in which it could be read, in seconds.
    pub first: f64,
    pub last: f64,
    /// In so many pictures it was read, and in so many between those two it was not.
    pub read: usize,
    pub not_read: usize,
    /// Its strength when it was read first: near 1, unless something covered it.
    pub strength: f64,
    /// It stood there already in the first picture, or still in the last.
    pub cut: bool,
}

/// What following the lines gave.
#[derive(Debug, Default)]
pub struct Followed {
    /// In the order in which they came.
    pub messages: Vec<Message>,
    /// So many pictures had the same message in every place. One more of it changes nothing there but the strength, and that too little when it comes at once.
    pub alike: usize,
}

struct Standing {
    message: usize,
    strength: f64,
    at: f64,
}

/// How many lines came between two pictures.
fn moved(standing: &[Option<Standing>], lines: &[Option<(What, f64)>], messages: &[Message], time: f64) -> usize {
    let stays = |moved: usize| {
        lines.iter().skip(moved).zip(standing).all(|(line, before)| {
            let (Some((what, strength)), Some(before)) = (line, before) else { return true };
            let lost = before.strength - strength;
            messages.get(before.message).is_some_and(|message| message.what == *what) && lost >= -BRIGHTER && lost <= FASTEST * (time - before.at) + SHAKE
        })
    };
    // What a move leaves without a reason: an old line where none stood, a new one that is not fresh, or, less so, a new one that cannot be read
    let odd = |moved: usize| -> usize {
        let new = lines.iter().take(moved).map(|line| line.as_ref().map_or(1, |(_, strength)| if *strength < FRESH { 2 } else { 0 }));
        let old = lines.iter().skip(moved).enumerate().map(|(place, line)| if line.is_some() && standing.get(place).is_none_or(Option::is_none) { 2 } else { 0 });
        new.chain(old).sum()
    };
    (0..=lines.len()).filter(|moved| stays(*moved)).min_by_key(|moved| odd(*moved)).unwrap_or(lines.len())
}

pub fn followed(pictures: &[(f64, &Read)]) -> Followed {
    let (mut messages, mut alike): (Vec<Message>, usize) = (Vec::new(), 0);
    let mut standing: Vec<Option<Standing>> = Vec::new();
    for (picture, (time, read)) in pictures.iter().enumerate() {
        let moved = moved(&standing, &read.lines, &messages, *time);
        let places = read.lines.len();
        standing = std::iter::repeat_with(|| None).take(moved).chain(standing).take(places).collect();
        standing.resize_with(places, || None);
        // The oldest first
        for (line, place) in read.lines.iter().zip(&mut standing).rev() {
            let Some((what, strength)) = line else { continue };
            match place.as_ref().and_then(|before| messages.get_mut(before.message)) {
                Some(message) => {
                    message.last = *time;
                    message.read += 1;
                }
                None => {
                    messages.push(Message { what: what.clone(), first: *time, last: *time, read: 1, not_read: 0, strength: *strength, cut: picture == 0 });
                    *place = Some(Standing { message: messages.len() - 1, strength: *strength, at: *time });
                }
            }
            if let Some(place) = place {
                (place.strength, place.at) = (*strength, *time);
            }
        }
        let mut says = standing.iter().map(|place| Some(&messages.get(place.as_ref()?.message)?.what));
        let newest = says.next().flatten();
        alike += usize::from(newest.is_some() && says.all(|what| what == newest));
    }
    let end = pictures.last().map_or(0.0, |(time, _)| *time);
    for message in &mut messages {
        let between = pictures.iter().filter(|(time, _)| (message.first..=message.last).contains(time)).count();
        message.not_read = between.saturating_sub(message.read);
        message.cut |= message.last >= end;
    }
    Followed { messages, alike }
}

/// What the status bar's EXP rose by, and over how many steps. None when the level changed or it was never read.
fn risen(pictures: &[(f64, &Read)]) -> Option<(i64, usize)> {
    let seen: Vec<(i64, Option<i64>)> = pictures.iter().filter_map(|(_, read)| Some((read.exp?, read.level))).collect();
    let (first, last) = (seen.first()?, seen.last()?);
    let steps = seen.iter().zip(seen.iter().skip(1)).filter(|(one, next)| one.0 != next.0).count();
    (first.1 == last.1).then_some((last.0 - first.0, steps))
}

pub fn told(Followed { messages, alike }: &Followed, pictures: &[(f64, &Read)], length: f64) -> String {
    let new: Vec<&Message> = messages.iter().filter(|message| message.first > pictures.first().map_or(0.0, |(time, _)| *time)).collect();
    let kinds: Vec<String> = KINDS.iter().map(|(name, kinds)| format!("{name} {}", of_kind(new.iter().copied(), kinds))).collect();
    let mut lines = vec![format!(
        "What the reader can read in at least one of {} pictures in {length:.1} s: {} messages ({}). This is the reference.",
        pictures.len(),
        new.len(),
        kinds.join(", ")
    )];
    let exp: i64 = new.iter().filter(|message| message.what.kind != GainKind::Mesos && message.what.kind != GainKind::Item).map(|message| message.what.amount).sum();
    lines.push(match risen(pictures) {
        Some((risen, steps)) if risen == exp => format!("  EXP: the messages say {exp}, and so does the status bar, in {steps} steps"),
        Some((risen, steps)) => format!("  EXP: DIFFERS: the messages say {exp}, and the status bar rose by {risen} in {steps} steps"),
        None => format!("  EXP: the messages say {exp}; the status bar cannot tell, since the level changed or it could not be read"),
    });
    lines.push("  Mesos and items: nothing checks them. One that the reader reads in no picture, or always misreads, is missing or wrong here and in the numbers below".to_owned());
    if *alike > 0 {
        lines.push(format!(
            "  WARNING: {alike} pictures have the same message in every place. More of it that came at once there would not be seen, so the reference can lack some"
        ));
    }
    let mut seconds: Vec<f64> = new.iter().filter(|message| !message.cut).map(|message| message.last - message.first).collect();
    seconds.sort_by(f64::total_cmp);
    if let (Some(least), Some(middle), Some(most)) = (seconds.first(), seconds.get(seconds.len() / 2), seconds.last()) {
        lines.push(format!("  A message can be read for {least:.2} s at the shortest, {middle:.2} s in the middle, {most:.2} s at the longest ({} whole ones)", seconds.len()));
    }
    let one_look = |rate: f64| seconds.iter().filter(|seconds| **seconds < 1.0 / rate).count();
    lines.push(format!("  Readable for less than one look: {} at 5 looks a second, {} at 4, {} at 2", one_look(5.0), one_look(4.0), one_look(2.0)));
    let late = new.iter().filter(|message| message.strength < 0.95).count();
    let gaps = new.iter().filter(|message| message.not_read > 0).count();
    lines.push(format!("  Not read in the picture in which they came: {late}; read, then not, then read again: {gaps}"));
    let most = pictures.iter().map(|(_, read)| read.lines.iter().flatten().count()).max().unwrap_or(0);
    let together = new.iter().map(|one| new.iter().filter(|other| (one.first..one.first + TOGETHER).contains(&other.first)).count()).max().unwrap_or(0);
    lines.push(format!("  At once: up to {most} lines to read; up to {together} came within {TOGETHER} s"));
    let unread = pictures.iter().filter(|(_, read)| read.unread > 0).count();
    lines.push(format!("  Pictures with a fresh line that could not be read, although its closing bracket could: {unread}"));
    lines.join("\n")
}

#[cfg(test)]
#[allow(clippy::unwrap_used, clippy::indexing_slicing)]
mod tests {
    use super::*;

    const EVERY: f64 = 1.0 / 60.0;

    fn exp(amount: i64) -> What {
        What { kind: GainKind::Exp, amount, item: String::new() }
    }

    /// The game's messages, each with when it comes, played at 60 pictures a second with this speed of fading. A place in `covered` is not read in these seconds.
    fn play(come: &[(f64, What)], fades: f64, covered: Option<(usize, f64, f64)>, seconds: f64) -> Vec<(f64, Read)> {
        let picture = |number: usize| {
            let time = number as f64 * EVERY;
            let mut lines: Vec<_> = come.iter().filter(|(at, _)| *at <= time).rev().take(6).map(|(at, what)| Some((what.clone(), 1.0 - fades * (time - at)))).collect();
            lines.resize(6, None);
            for (place, line) in lines.iter_mut().enumerate() {
                let hidden = covered.is_some_and(|(hidden, from, to)| hidden == place && (from..to).contains(&time));
                if hidden || line.as_ref().is_some_and(|(_, strength)| *strength < 0.45) {
                    *line = None;
                }
            }
            (time, Read { lines, unread: 0, exp: Some(come.iter().filter(|(at, _)| *at <= time).map(|(_, what)| what.amount).sum()), level: Some(5) })
        };
        (0..(seconds / EVERY) as usize).map(picture).collect()
    }

    fn found_in(pictures: &[(f64, Read)]) -> Vec<Message> {
        followed(&pictures.iter().map(|(time, read)| (*time, read)).collect::<Vec<_>>()).messages
    }

    /// 12 equal ones in 12 pictures: only the six that fill the places are found, which is said. With another one among them there is nothing to warn of.
    #[test]
    fn a_reference_that_can_lack_equal_messages_says_so() {
        let mut come: Vec<_> = (0..12).map(|number| (0.5 + f64::from(number) * EVERY, exp(45))).collect();
        let told_of = |come: &[(f64, What)]| {
            let pictures = play(come, 0.25, None, 1.0);
            let all: Vec<_> = pictures.iter().map(|(time, read)| (*time, read)).collect();
            told(&followed(&all), &all, 1.0)
        };
        let equal = told_of(&come);
        assert!(equal.contains("6 messages (EXP 6") && equal.contains("WARNING: ") && equal.contains("DIFFERS"), "{equal}");
        come.truncate(5);
        come.push((0.7, exp(69)));
        let other = told_of(&come);
        assert!(other.contains("6 messages (EXP 6") && !other.contains("WARNING"), "{other}");
    }

    #[test]
    fn equal_messages_are_told_apart_at_every_speed_of_fading() {
        for fades in [0.1, 0.25, 1.2] {
            let come: Vec<_> = [0.5, 0.9, 1.4, 1.41, 1.42, 2.5].map(|at| (at, exp(45))).to_vec();
            let found = found_in(&play(&come, fades, None, 4.0));
            assert_eq!(found.len(), 6, "fading {fades}: {found:?}");
            assert!(found.iter().zip(&come).all(|(message, (at, _))| message.first - at < EVERY + 1e-9));
        }
    }

    /// They come so fast that no line is brighter than the one that stood there: only their text tells them apart.
    #[test]
    fn different_messages_that_come_at_once_are_told_apart() {
        let come: Vec<_> = (0..12).map(|number| (0.5 + f64::from(number) * EVERY, exp(40 + i64::from(number)))).collect();
        let found = found_in(&play(&come, 0.25, None, 2.0));
        assert_eq!(found.iter().map(|message| message.what.amount).collect::<Vec<_>>(), (40..52).collect::<Vec<_>>());
    }

    /// 0.55 of the strength is lost before a line cannot be read.
    #[test]
    fn a_message_is_there_from_its_first_picture_to_its_last() {
        let found = found_in(&play(&[(0.5, exp(45))], 1.1, None, 3.0));
        assert!((found[0].last - found[0].first - 0.5).abs() < 2.0 * EVERY && !found[0].cut && found[0].not_read == 0, "{found:?}");
        assert!(found_in(&play(&[(0.5, exp(45))], 0.1, None, 3.0))[0].cut); // it is still there at the end
    }

    #[test]
    fn a_line_that_is_covered_for_a_time_is_still_the_same() {
        let come = [(0.5, exp(45)), (0.9, exp(69))];
        let found = found_in(&play(&come, 0.25, Some((1, 1.0, 1.5)), 2.0));
        assert_eq!(found.len(), 2);
        assert_eq!((found[0].not_read, found[1].not_read), (30, 0));
    }

    #[test]
    fn what_stands_there_at_the_beginning_is_no_new_message() {
        let pictures = play(&[(0.0, exp(45)), (0.7, exp(45))], 0.25, None, 2.0);
        let all: Vec<_> = pictures.iter().map(|(time, read)| (*time, read)).collect();
        let told = told(&followed(&all), &all, 2.0);
        assert!(told.contains("1 messages (EXP 1, mesos 0, items 0)") && told.contains("messages say 45, and so does the status bar, in 1 steps"), "{told}");
    }

    #[test]
    fn a_message_that_was_never_read_shows_in_the_status_bar() {
        let pictures = play(&[(0.5, exp(45)), (0.9, exp(69))], 0.25, Some((0, 0.9, 9.0)), 2.0);
        let all: Vec<_> = pictures.iter().map(|(time, read)| (*time, read)).collect();
        let told = told(&followed(&all), &all, 2.0);
        assert!(told.contains("DIFFERS: the messages say 45, and the status bar rose by 114"), "{told}");
    }
}
