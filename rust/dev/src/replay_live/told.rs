//! How fast a run was, in words: numbers and times alone.

use std::collections::BTreeSet;

use super::game::{Asked, Film, Gave, Shows};
use super::{Played, Seen};

/// So many of the slowest looks are named.
const SLOWEST: usize = 3;

/// A recording with fewer pictures a second does not show how old what is shown really is.
const FEW: f64 = 30.0;

/// What the run was given.
pub struct Set<'a> {
    pub setting: &'a str,
    pub handover: String,
    pub speed: f64,
}

/// A picture that was read.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Read {
    /// The game's second at which it was asked for.
    moment: f64,
    number: usize,
    look: bool,
    /// Seconds from when the screen showed it to when what was read stood in the engine's state. When a page or the overlay drew it is not known.
    age: f64,
    /// Seconds from when LeafPeek had it to then.
    reading: f64,
}

/// Each picture that was read while the game went on. The engine names a picture by when it was asked for, which is a moment before the game hears of it.
fn read(film: &Film, played: &Played, speed: f64) -> Vec<Read> {
    let begun = played.asked.first().map_or(0.0, |first| first.at);
    let one = |seen: &Seen| {
        let asked: &Asked = played.asked.get(played.asked.partition_point(|asked| asked.at < seen.picture))?;
        let (since, shows) = film.shown(asked.place);
        let Shows::Picture(number) = shows else { return None };
        let on_screen = begun + super::game::LEAD + since / speed;
        let counts = asked.gave == Gave::Picture && (0.0..=film.length()).contains(&asked.moment);
        counts.then_some(Read { moment: asked.moment, number, look: seen.look, age: seen.at - on_screen, reading: seen.at - asked.answered })
    };
    played.seen.iter().filter_map(one).collect()
}

/// Of a hundred of these, so many are not longer than this one. They are in order.
fn within(all: &[f64], of_hundred: usize) -> f64 {
    all.get((all.len() * of_hundred).div_ceil(100).max(1) - 1).copied().unwrap_or_default()
}

fn milliseconds(mut all: Vec<f64>) -> String {
    all.sort_by(f64::total_cmp);
    let [middle, most, longest] = [50, 95, 100].map(|part| 1000.0 * within(&all, part));
    format!("middle {middle:.0} ms, 95 of 100 within {most:.0} ms, longest {longest:.0} ms")
}

pub fn speed(film: &Film, played: &Played, set: &Set) -> String {
    let read = read(film, played, set.speed);
    let looks = read.iter().filter(|one| one.look).count();
    let seconds = film.length() / set.speed;
    let a_second = |many: usize| if seconds > 0.0 { many as f64 / seconds } else { 0.0 };
    let recorded = film.shows.iter().filter(|(_, shows)| matches!(shows, Shows::Picture(_))).count();
    let numbers: BTreeSet<usize> = read.iter().map(|one| one.number).collect();
    let mut lines = vec![
        format!("The recording: {} different pictures in {:.1} s, and {:.1} a second came.", film.pictures.len(), film.length(), recorded as f64 / film.length().max(0.001)),
        format!("Setting {}, handover {}, speed {}", set.setting, set.handover, set.speed),
        format!("  Read: {:.1} pictures a second ({}), of them {:.1} looks a second ({looks})", a_second(read.len()), read.len(), a_second(looks)),
    ];
    let counts = |asked: &&Asked| (0.0..=film.length()).contains(&asked.moment);
    let gave = |wanted| played.asked.iter().filter(counts).filter(|asked| asked.gave == wanted).count();
    lines.push(format!("  Other questions: {} with nothing new, {} too late, {} without a picture", gave(Gave::Same), gave(Gave::TooLate), gave(Gave::Nothing)));
    if (recorded as f64) < FEW * film.length() {
        lines.push(
            "  This recording holds few pictures a second. LeafPeek reads some of them twice, and the times to the engine's state also hold the wait for the next one.".to_owned(),
        );
    }
    if !read.is_empty() {
        lines.push(format!(
            "  From the screen to the engine's state: {}. Drawing it on the page or over the game comes on top, and is not measured",
            milliseconds(read.iter().map(|one| one.age).collect())
        ));
        lines.push(format!("  Of that, reading: {}", milliseconds(read.iter().map(|one| one.reading).collect())));
        let mut slowest: Vec<&Read> = read.iter().filter(|one| one.look).collect();
        slowest.sort_by(|one, other| other.reading.total_cmp(&one.reading));
        let slowest: Vec<String> = slowest.iter().take(SLOWEST).map(|one| format!("{:.0} ms at {:.1} s", 1000.0 * one.reading, one.moment)).collect();
        lines.push(format!("  The slowest looks: {}", slowest.join(", ")));
    }
    let edges = std::iter::once(0.0).chain(read.iter().map(|one| one.moment)).chain([film.length()]);
    let gap = edges.clone().zip(edges.skip(1)).map(|(one, next)| next - one).fold(0.0, f64::max);
    let missed = film.pictures.len() - numbers.len();
    lines.push(format!("  Missed: {missed} of {} pictures; the longest time in the game without a picture that was read: {:.0} ms", film.pictures.len(), 1000.0 * gap));
    let share = |worked: Option<f64>| worked.map_or("not measured on this system".to_owned(), |worked| format!("{:.0}% of one core", 100.0 * worked / played.span.max(0.001)));
    lines.push(format!("  Processor: {} for LeafPeek, {} for its plugins with their start", share(played.worked), share(played.plugins)));
    let memory = played
        .memory
        .map_or("not measured on this system".to_owned(), |bytes| format!("{:.0} MB at most, without the recording's own pictures and the plugins", bytes as f64 / 1e6));
    lines.push(format!("  Memory: {memory}"));
    if played.errors > 0 {
        lines.push(format!("  LeafPeek printed {} errors or warnings, which are not shown here, since they can hold names", played.errors));
    }
    lines.join("\n")
}

#[cfg(test)]
#[allow(clippy::indexing_slicing)]
mod tests {
    use std::sync::Arc;

    use picture::Pixels;
    use system::{GameWindow, Rect, Size};

    use super::super::game::{LEAD, Picture};
    use super::*;

    /// Ten pictures a second for a second, and the same one still at its end.
    fn film() -> Film {
        let screen = Rect { x: 0.0, y: 0.0, width: 1.0, height: 1.0 };
        let window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen, drawing: Size { width: 1, height: 1 }, frame: None };
        let picture = || Picture { pixels: Arc::new(Pixels::by_rows(1, 1, |_, _| ())), window: window.clone() };
        let mut shows: Vec<_> = (0..10).map(|number| (number as f64 / 10.0, Shows::Picture(number))).collect();
        shows.push((1.0, Shows::Picture(9)));
        Film { pictures: (0..10).map(|_| picture()).collect(), shows, took: Vec::new() }
    }

    /// The first question is at 100, so the game begins at 102. `at`: seconds of the game.
    fn asked(at: f64, place: usize, look: bool, gave: Gave) -> Asked {
        Asked { at: 100.0 + LEAD + at, answered: 100.0 + LEAD + at + 0.05, moment: at, place, look, gave }
    }

    fn played() -> Played {
        let first = Asked { at: 100.0, ..asked(-LEAD, 0, true, Gave::Picture) };
        let all = [
            asked(0.22, 2, true, Gave::Picture),
            asked(0.31, 3, false, Gave::Picture),
            asked(0.33, 3, false, Gave::Same),
            asked(0.42, 4, true, Gave::Picture),
            asked(0.52, 5, false, Gave::TooLate),
        ];
        let seen = |at: f64, after: f64, look| Seen { at: 100.0 + LEAD + at + 0.05 + after, picture: 100.0 + LEAD + at - 1e-5, look };
        let seen = vec![Seen { at: 100.2, picture: 99.999, look: true }, seen(0.22, 0.01, true), seen(0.31, 0.02, false), seen(0.42, 0.03, true)];
        Played { asked: [first].into_iter().chain(all).collect(), seen, span: 2.0, worked: Some(0.5), plugins: Some(0.1), memory: Some(300_000_000), ..Played::default() }
    }

    #[test]
    fn each_picture_that_was_read_is_told_with_its_age() {
        let read = read(&film(), &played(), 1.0);
        let told: Vec<_> = read.iter().map(|one| (one.number, one.look, (1000.0 * one.age).round(), (1000.0 * one.reading).round())).collect();
        // The first was read before the game went on. The age counts from when the screen showed the picture, not from the question
        assert_eq!(told, [(2, true, 80.0, 10.0), (3, false, 80.0, 20.0), (4, true, 100.0, 30.0)]);
    }

    #[test]
    fn at_twice_the_speed_a_picture_was_on_the_screen_sooner() {
        let film = film();
        let read = read(&film, &played(), 2.0);
        assert!((read[0].age - (0.28 - 0.1)).abs() < 1e-6, "{read:?}");
    }

    #[test]
    fn a_run_is_told_in_numbers() {
        let told = speed(&film(), &played(), &Set { setting: "10", handover: "50 ms".to_owned(), speed: 1.0 });
        for words in [
            "10 different pictures in 1.0 s, and 11.0 a second came",
            "Read: 3.0 pictures a second (3), of them 2.0 looks a second (2)",
            "1 with nothing new, 1 too late, 0 without",
            "From the screen to the engine's state: middle 80 ms, 95 of 100 within 100 ms, longest 100 ms. Drawing it",
            "The slowest looks: 30 ms at 0.4 s, 10 ms at 0.2 s",
            "Missed: 7 of 10 pictures; the longest time in the game without a picture that was read: 580 ms",
            "25% of one core for LeafPeek, 5% of one core for its plugins",
            "Memory: 300 MB",
        ] {
            assert!(told.contains(words), "{words} is not in:\n{told}");
        }
    }

    #[test]
    fn a_run_without_a_picture_says_so() {
        let told = speed(&film(), &Played::default(), &Set { setting: "10", handover: "none".to_owned(), speed: 1.0 });
        assert!(told.contains("Read: 0.0 pictures a second (0)") && told.contains("Missed: 10 of 10") && told.contains("1000 ms"), "{told}");
    }
}
