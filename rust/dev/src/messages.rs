//! `cargo dev messages`: how many of the game's messages for EXP, mesos and items LeafPeek misses, by a fast recording.
//!
//! First the reference: every picture is read by itself, and each line is followed from picture to picture by its place and its strength (`reference`). Then
//! LeafPeek's own engine gets the same recording at fewer looks a second, each time from several starting points, and what it tells is held against the
//! reference (`lost`). Both use LeafPeek's reader, so what that never reads, or always misreads, is missed by both. Only the EXP has a check beside it, the
//! status bar.
//! What is printed are numbers alone, never an item or a name.

mod lost;
mod reference;

use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

use commands::arguments::Given;
use commands::around::Around;
use frames::replay::made_on;
use picture::LetterSet;
use reader::panels::Panel;
use reader::{Asked, analyse_in_steps};
use system::System;
use types::{GainKind, Value};

use crate::making::Done;
use crate::replay_live::game::{Film, Shows};
use lost::Told;
use reference::{Message, Read, What};

/// Looks a second. LeafPeek has 5, and had 4 up to 0.3. The slower ones show how much there is to spare.
const RATES: [u32; 6] = [1, 2, 4, 5, 10, 15];
/// So many starting points for each, evenly spread over the time between two looks.
const STARTS: u32 = 8;
/// With fewer pictures a second a line cannot be followed from one to the next.
const LEAST: f64 = 30.0;
/// Messages that come within this time stand in one new picture at 5 looks a second.
const TOGETHER: f64 = 0.2;

pub fn run(given: &Given, around: &Around) -> Done {
    let path = around.recording_there(given.text("recording").unwrap_or_default()).map_err(|ended| ended.0)?;
    let files = &*around.shelf.files;
    let system = made_on(files, &path).map_err(|_| "There is no recording of this name.".to_owned())?;
    around.out.line("Unpacking the pictures …");
    let film = Film::read(files, &path, crate::replay_live::here::free_memory().map_or(u64::MAX, |free| free / 2))?;
    let shown: Vec<(f64, usize)> = film.shows.iter().filter_map(|(time, shows)| if let Shows::Picture(number) = shows { Some((*time, *number)) } else { None }).collect();
    let rate = shown.len() as f64 / film.length().max(0.001);
    if rate < LEAST {
        return Err(format!("This recording has {rate:.1} pictures a second. To follow each message, it needs {LEAST:.0} or more (cargo dev record-fast)."));
    }
    around.out.line("Reading each of them …");
    let letters = if system == Some(System::Windows) { LetterSet::Windows } else { LetterSet::Crossover };
    let once = in_parallel(&film.pictures, |picture| read(&picture.pixels, letters))?;
    let reads: Vec<(f64, &Read)> = shown.iter().filter_map(|(time, number)| Some((*time, once.get(*number)?))).collect();
    let followed = reference::followed(&reads);
    around.out.line(reference::told(&followed, &reads, film.length()));
    around.out.line("\nReading it again as LeafPeek does …");
    let mut runs: Vec<(u32, f64)> = RATES.iter().flat_map(|rate| (0..STARTS).map(move |start| (*rate, f64::from(start) / f64::from(STARTS * rate)))).collect();
    runs.push((0, 0.0)); // every picture
    let told = in_parallel(&runs, |(rate, start)| {
        let pictures = if *rate == 0 { shown.clone() } else { lost::looks(&shown, *rate, *start) };
        lost::run(&film, &pictures, letters).map(|told| lost::compared(&followed.messages, &told, &pictures))
    })?;
    let told = told.into_iter().collect::<Result<Vec<Told>, String>>()?;
    around.out.line(lost::table(&runs.iter().map(|(rate, _)| *rate).zip(told).collect::<Vec<_>>()));
    Ok(0)
}

/// The answers in the order of what was asked: all of them, or an error.
fn in_parallel<T: Sync, A: Send>(all: &[T], answer: impl Fn(&T) -> A + Sync) -> Result<Vec<A>, String> {
    let threads = std::thread::available_parallelism().map_or(1, |all| (all.get() / 2).clamp(1, 8));
    let next = AtomicUsize::new(0);
    let mut answers: Vec<(usize, A)> = std::thread::scope(|scope| {
        let work = || {
            let mut own = Vec::new();
            loop {
                let number = next.fetch_add(1, Ordering::Relaxed);
                let Some(one) = all.get(number) else { return own };
                own.push((number, answer(one)));
            }
        };
        let running: Vec<_> = (0..threads).map(|_| scope.spawn(work)).collect();
        running.into_iter().flat_map(|thread| thread.join().unwrap_or_default()).collect()
    });
    if answers.len() != all.len() {
        return Err("the reading broke off".to_owned());
    }
    answers.sort_by_key(|(number, _)| *number);
    Ok(answers.into_iter().map(|(_, answer)| answer).collect())
}

fn read(pixels: &Arc<picture::Pixels>, letters: LetterSet) -> Read {
    let panels: Vec<&dyn Panel> = reader::analysis::ALL.iter().copied().filter(|panel| ["status_bar", "gain_messages"].contains(&panel.name())).collect();
    let analysis = analyse_in_steps(pixels, &Asked { browser: false, letters, kept: None, panels: &panels }, &mut |_| ());
    let value = |name| analysis.readings.get(name).and_then(|reading| reading.value.as_ref());
    let whole = |name| if let Some(Value::Whole(number)) = value(name) { Some(*number) } else { None };
    let lines = if let Some(Value::Gains(lines)) = value("gain_lines") { lines.clone() } else { Vec::new() };
    let unread = if let Some(Value::Places(places)) = value("gain_unread") { places.len() } else { 0 };
    Read { lines: lines.into_iter().map(|line| line.map(|line| (What::of(&line), line.strength))).collect(), unread, exp: whole("exp"), level: whole("level") }
}

/// The three kinds that are counted apart. A party's bonus is EXP too.
const KINDS: [(&str, &[GainKind]); 3] = [("EXP", &[GainKind::Exp, GainKind::PartyExp]), ("mesos", &[GainKind::Mesos]), ("items", &[GainKind::Item])];

fn of_kind<'a>(messages: impl Iterator<Item = &'a Message>, kinds: &[GainKind]) -> usize {
    messages.filter(|message| kinds.contains(&message.what.kind)).count()
}

#[cfg(test)]
#[path = "../tests/pictures_between/scenes.rs"]
#[allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing, dead_code)]
mod scenes;

#[cfg(test)]
#[allow(clippy::unwrap_used, clippy::indexing_slicing)]
mod tests {
    use system::{GameWindow, Rect, Size};

    use super::*;
    use crate::replay_live::game::Picture;
    use lost::Count;
    use scenes::{BAR, HEIGHT, Scene, WIDTH};

    /// Three seconds with 60 pictures a second. Each message stands there alone, from the first of these seconds to the second.
    fn film(messages: &[(f64, f64, &'static str)]) -> Film {
        let screen = Rect { x: 0.0, y: 0.0, width: WIDTH as f64, height: HEIGHT as f64 };
        let window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen, drawing: Size { width: WIDTH as u32, height: HEIGHT as u32 }, frame: None };
        let scenes = std::iter::once(Vec::new()).chain(messages.iter().map(|(.., text)| vec![(*text, 1000)]));
        let picture = |messages| Picture { pixels: Scene { bar: Some(BAR), messages, ..Scene::default() }.pixels(), window: window.clone() };
        let shows = |number: u32| {
            let time = f64::from(number) / 60.0;
            (time, Shows::Picture(messages.iter().position(|(from, to, _)| (*from..*to).contains(&time)).map_or(0, |place| place + 1)))
        };
        Film { pictures: scenes.map(picture).collect(), shows: (0..180).map(shows).collect(), took: Vec::new() }
    }

    /// The reference by all pictures, and what LeafPeek's own engine tells of them at so many looks a second.
    fn counted(film: &Film, rate: u32) -> Told {
        let shown: Vec<_> = film.shows.iter().filter_map(|(time, shows)| if let Shows::Picture(number) = shows { Some((*time, *number)) } else { None }).collect();
        let once: Vec<Read> = film.pictures.iter().map(|picture| read(&picture.pixels, LetterSet::Windows)).collect();
        let reads: Vec<_> = shown.iter().map(|(time, number)| (*time, &once[*number])).collect();
        let looks = lost::looks(&shown, rate, 0.0);
        lost::compared(&reference::followed(&reads).messages, &lost::run(film, &looks, LetterSet::Windows).unwrap(), &looks)
    }

    /// The mesos and the item stand there for less than a tenth of a second, between two of 2 looks a second. The EXP is there at the look after 0.5 s.
    #[test]
    fn a_meso_and_an_item_message_between_two_looks_are_counted_as_missed() {
        let film = film(&[(0.45, 0.8, "You received EXP (+100)"), (1.12, 1.21, "You have gained mesos (+1380)"), (1.62, 1.71, "Orange Potion x1 earned. (Use)")]);
        let (told, missed) = (Count { there: 1, told: 1, more: 0 }, Count { there: 1, told: 0, more: 0 });
        assert_eq!(counted(&film, 2), [told, missed, missed]);
        assert_eq!(counted(&film, 20), [told, told, told]);
    }
}
