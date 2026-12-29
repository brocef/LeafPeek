//! A game that is a recording. It goes on by the clock, whether or not somebody looks: who asks for a picture gets what the screen shows at that moment, after
//! the time that a system takes to hand it over.

use std::io;
use std::path::Path;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::time::{Duration, Instant};

use engine::observation::reason_named;
use files::Files;
use frames::recording::{UNCHANGED, read_entries};
use frames::replay::{load_pixels, window_of};
use picture::Pixels;
use system::{CaptureFailure, CaptureReason, Clock, Frame, FrameSource, GameWindow, Peeked, Permissions, WindowFinder};
use types::Json;

/// Seconds for which the first picture stands still, so that the plugins have started when the game goes on. What is read meanwhile is not counted.
pub const LEAD: f64 = 2.0;
/// Seconds for which the last picture stays, so that it is read too.
pub const TAIL: f64 = 1.0;
/// Two sums of seconds that differ by less are the same.
const SAME: f64 = 1e-9;
/// Milliseconds that a Mac takes to hand over a picture, at least and at most (design section 5.5).
const MAC: (f64, f64) = (60.0, 110.0);

pub struct Picture {
    pub pixels: Arc<Pixels>,
    pub window: GameWindow,
}

/// What there is to see from a moment on.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Shows {
    /// The number of a picture.
    Picture(usize),
    /// The window is there, and no picture of it could be taken.
    Nothing(CaptureReason),
    Gone,
}

/// A recording in memory.
pub struct Film {
    pub pictures: Vec<Picture>,
    /// In the order of their times, the first at 0. A picture that stayed on the screen can be there several times.
    pub shows: Vec<(f64, Shows)>,
    /// Seconds that each picture took when it was recorded, where the recording says so.
    pub took: Vec<f64>,
}

fn number(entry: &Json, name: &str) -> Option<f64> {
    entry.get(name).and_then(Json::number)
}

impl Film {
    /// The recording with all its pictures unpacked. `room`: how many bytes they may take. The errors name no file: its name may say something of a player.
    pub fn read(files: &dyn Files, path: &Path, room: u64) -> Result<Self, String> {
        let entries = read_entries(files, path).collect::<Result<Vec<_>, _>>().map_err(|problem| problem.to_string())?;
        let kind = |entry: &Json| entry.get("type").and_then(Json::text).unwrap_or_default().to_owned();
        let frames: Vec<&Json> = entries.iter().filter(|entry| kind(entry) == "frame").collect();
        let side = |entry: &Json, name| entry.get("drawing").and_then(|drawing| drawing.get(name)).and_then(Json::whole).and_then(|side| u64::try_from(side).ok()).unwrap_or(0);
        let needed: u64 = frames.iter().map(|entry| 3 * side(entry, "width") * side(entry, "height")).sum();
        if needed > room {
            let (needed, room) = (needed as f64 / 1e9, room as f64 / 1e9);
            return Err(format!(
                "Its pictures take {needed:.1} GB of memory, and {room:.1} GB, half of what is free, may be used. Cut a part out of it first (docs/recordings.md)."
            ));
        }
        let pictures = unpacked(files, path, &frames)?;
        let (mut shows, mut at, mut last): (Vec<(f64, Shows)>, usize, Option<Shows>) = (Vec::new(), 0, None);
        for entry in &entries {
            let now = match kind(entry).as_str() {
                "frame" => {
                    at += 1;
                    Shows::Picture(at - 1)
                }
                kind if kind == UNCHANGED => match last {
                    Some(last) => last,
                    None => continue, // a part that was cut out behind the picture itself
                },
                "capture_failure" => Shows::Nothing(entry.get("reason").and_then(Json::text).and_then(reason_named).unwrap_or(CaptureReason::Failed)),
                "window_lost" => Shows::Gone,
                _ => continue,
            };
            // When the screen showed it. A picture is never shown before the one before it
            let time = number(entry, "t").unwrap_or_default() - number(entry, "age").unwrap_or_default();
            let before = shows.last().map_or(f64::NEG_INFINITY, |(time, _)| *time);
            shows.push((time.max(before), now));
            last = Some(now);
        }
        let first = shows.iter().position(|(_, shows)| matches!(shows, Shows::Picture(_))).ok_or("It has no pictures.")?;
        shows.drain(..first); // the game begins with a picture
        let begins = shows.first().map_or(0.0, |(time, _)| *time);
        shows.iter_mut().for_each(|(time, _)| *time -= begins);
        Ok(Self { pictures, shows, took: frames.iter().filter_map(|entry| number(entry, "took")).collect() })
    }

    pub fn length(&self) -> f64 {
        self.shows.last().map_or(0.0, |(time, _)| *time)
    }

    /// The place in `shows` of what there is to see so many seconds after its beginning.
    pub fn at(&self, moment: f64) -> usize {
        self.shows.partition_point(|(time, _)| *time <= moment + SAME).saturating_sub(1)
    }

    pub fn shown(&self, place: usize) -> (f64, Shows) {
        self.shows.get(place).copied().unwrap_or((0.0, Shows::Gone))
    }
}

fn unpacked(files: &dyn Files, path: &Path, frames: &[&Json]) -> Result<Vec<Picture>, String> {
    let at_once = std::thread::available_parallelism().map_or(1, |all| (all.get() / 2).clamp(1, 8));
    let one = |entry: &Json| {
        let window = window_of(entry, "", "").map_err(|problem| problem.to_string())?;
        let pixels = load_pixels(files, path, entry).map_err(|_| "One of its pictures cannot be read.".to_owned())?;
        Ok(Picture { window, pixels: Arc::new(pixels) })
    };
    let mut found = Vec::with_capacity(frames.len());
    for some in frames.chunks(at_once) {
        let read: Vec<Result<Picture, String>> = std::thread::scope(|scope| {
            let threads: Vec<_> = some.iter().map(|entry| scope.spawn(|| one(entry))).collect();
            threads.into_iter().map(|thread| thread.join().unwrap_or_else(|_| Err("One of its pictures cannot be read.".to_owned()))).collect()
        });
        for picture in read {
            found.push(picture?);
        }
    }
    Ok(found)
}

/// How long the system takes from the question to the picture, in seconds, one after the other and then from the beginning.
#[derive(Debug, Clone, PartialEq)]
pub struct Handover(Vec<f64>);

impl Handover {
    pub fn none() -> Self {
        Self(Vec::new())
    }

    pub fn fixed(seconds: f64) -> Self {
        Self(vec![seconds])
    }

    /// As long as the recording's own pictures took. Where it does not say, as on a Mac.
    pub fn measured(film: &Film) -> Self {
        if film.took.is_empty() { Self::mac() } else { Self(film.took.clone()) }
    }

    /// What is known of a Mac, spread evenly in an order that jumps.
    pub fn mac() -> Self {
        Self((0..100).map(|number| (MAC.0 + (MAC.1 - MAC.0) * f64::from(number * 37 % 100) / 99.0) / 1000.0).collect())
    }

    fn of(&self, number: usize) -> f64 {
        self.0.get(number % self.0.len().max(1)).copied().unwrap_or_default()
    }

    pub fn text(&self) -> String {
        let (least, most) = self.0.iter().fold((f64::INFINITY, 0.0_f64), |(least, most), one| (least.min(*one), most.max(*one)));
        match self.0.len() {
            0 => "none".to_owned(),
            1 => format!("{:.0} ms", 1000.0 * most),
            _ => format!("{:.0} to {:.0} ms", 1000.0 * least, 1000.0 * most),
        }
    }
}

/// How the game's time goes.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Goes {
    /// By the clock, so many times as fast.
    On(f64),
    /// From one look to the next by the time that is meant to lie between them, however long LeafPeek takes. So every run sees the same pictures.
    AtLeisure,
}

/// One question for a picture, or for the window where there was none.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Asked {
    /// On the clock: when it was asked, and when there was an answer.
    pub at: f64,
    pub answered: f64,
    /// Seconds since the game's beginning; below 0 while the first picture stands still.
    pub moment: f64,
    /// The place in the film of what was to see then.
    pub place: usize,
    pub look: bool,
    pub gave: Gave,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Gave {
    Picture,
    /// Nothing had changed since the last one.
    Same,
    Nothing,
    TooLate,
}

#[derive(Default)]
struct Going {
    /// When the first question came, on the clock.
    begun: Option<f64>,
    asked: Vec<Asked>,
    /// The picture that LeafPeek had last.
    given: Option<usize>,
    /// At leisure: when the last look was, on the clock and in the game.
    look: Option<(f64, f64, bool)>,
    /// One that was not waited for to its end is still under way until then.
    busy: f64,
}

pub struct Game {
    film: Arc<Film>,
    handover: Handover,
    goes: Goes,
    clock: Clock,
    /// Waits so many seconds.
    wait: Box<dyn Fn(f64) + Send + Sync>,
    closed: AtomicBool,
    going: Mutex<Going>,
}

/// Seconds between two looks: as usual, while the channels before play are shown, and after a look without a window (`engine::inputs`).
const LOOKS: [f64; 2] = [0.2, 0.125];
const SEARCH: f64 = 2.0;

impl Game {
    pub fn new(film: Arc<Film>, handover: Handover, goes: Goes, clock: Clock, wait: Box<dyn Fn(f64) + Send + Sync>) -> Self {
        Self { film, handover, goes, clock, wait, closed: AtomicBool::new(false), going: Mutex::default() }
    }

    fn going(&self) -> MutexGuard<'_, Going> {
        self.going.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Every question so far.
    pub fn asked(&self) -> Vec<Asked> {
        self.going().asked.clone()
    }

    /// Seconds since the game's beginning, below 0 while the first picture stands still; None before the first question.
    pub fn moment(&self) -> Option<f64> {
        let going = self.going();
        match self.goes {
            Goes::On(speed) => going.begun.map(|begun| ((self.clock)() - begun - LEAD) * speed),
            Goes::AtLeisure => going.look.map(|(_, moment, _)| moment),
        }
    }

    /// The moment that a question at this time is for. Never one before the last.
    fn asks(&self, going: &mut Going, now: f64, look: bool) -> f64 {
        let begun = *going.begun.get_or_insert(now);
        match self.goes {
            Goes::On(speed) => (now - begun - LEAD) * speed,
            Goes::AtLeisure => {
                let (at, before, gone) = going.look.unwrap_or((now, -LEAD, false));
                if !look {
                    return before;
                }
                let since = now - at;
                let [usual, hurried] = LOOKS;
                let step = match going.look {
                    None => 0.0,
                    Some(_) if gone => SEARCH,
                    Some(_) if since < f64::midpoint(usual, hurried) => hurried,
                    Some(_) => usual,
                };
                let moment = before + step;
                let gone = matches!(self.film.shown(self.film.at(moment)).1, Shows::Gone);
                going.look = Some((now, moment, gone));
                moment
            }
        }
    }

    fn note(going: &mut Going, at: f64, answered: f64, (moment, place): (f64, usize), look: bool, gave: Gave) {
        going.asked.push(Asked { at, answered, moment, place, look, gave });
    }

    /// The window before a look. Where there is none, that is the look.
    fn window(&self) -> Option<GameWindow> {
        let now = (self.clock)();
        let mut going = self.going();
        let there = match self.goes {
            Goes::On(speed) => {
                let begun = *going.begun.get_or_insert(now);
                self.film.at((now - begun - LEAD) * speed)
            }
            // The look itself is counted in `grab`, unless there is no window to ask for one
            Goes::AtLeisure => {
                let before = going.look;
                let moment = self.asks(&mut going, now, true);
                let place = self.film.at(moment);
                if !matches!(self.film.shown(place).1, Shows::Gone) {
                    going.look = before;
                }
                place
            }
        };
        match self.film.shown(there).1 {
            Shows::Gone => {
                let moment = self.film.shown(there).0;
                Self::note(&mut going, now, now, (moment, there), true, Gave::Nothing);
                None
            }
            Shows::Picture(number) => self.film.pictures.get(number).map(|picture| picture.window.clone()),
            Shows::Nothing(_) => self.last_window(&going),
        }
    }

    fn last_window(&self, going: &Going) -> Option<GameWindow> {
        going.given.and_then(|number| self.film.pictures.get(number)).or(self.film.pictures.first()).map(|picture| picture.window.clone())
    }

    fn frame(&self, number: usize) -> Result<Frame, CaptureFailure> {
        let failed = |why: String| CaptureFailure::new(CaptureReason::Failed, why);
        let picture = self.film.pictures.get(number).ok_or_else(|| failed("the recording has no such picture".to_owned()))?;
        Frame::new((*picture.pixels).clone(), (self.clock)(), picture.window.clone()).map_err(|why| failed(why.to_string()))
    }
}

impl WindowFinder for Game {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        Ok(self.window())
    }

    fn refresh(&self, _: &GameWindow) -> io::Result<Option<GameWindow>> {
        Ok(self.window())
    }
}

impl FrameSource for Game {
    fn grab(&self, _: &GameWindow, timeout: Duration) -> Result<Frame, CaptureFailure> {
        let at = (self.clock)();
        let (moment, place, takes) = {
            let mut going = self.going();
            let moment = self.asks(&mut going, at, true);
            // The system finishes what it is still at work on first
            (moment, self.film.at(moment), self.handover.of(going.asked.len()) + (going.busy - at).max(0.0))
        };
        (self.wait)(takes.min(timeout.as_secs_f64()));
        let answer = match self.film.shown(place).1 {
            _ if takes > timeout.as_secs_f64() => Err(CaptureFailure::new(CaptureReason::TimedOut, "")),
            Shows::Picture(number) => self.frame(number).map(|frame| (number, frame)),
            Shows::Nothing(reason) => Err(CaptureFailure::new(reason, "")),
            Shows::Gone => Err(CaptureFailure::new(CaptureReason::WindowGone, "")),
        };
        let mut going = self.going();
        Self::note(&mut going, at, (self.clock)(), (moment, place), true, if answer.is_ok() { Gave::Picture } else { Gave::Nothing });
        answer.map(|(number, frame)| {
            going.given = Some(number);
            frame
        })
    }

    fn peek(&self, window: &GameWindow, until: Instant) -> Peeked {
        let at = (self.clock)();
        let left = until.saturating_duration_since(Instant::now()).as_secs_f64();
        let (moment, place, takes) = {
            let mut going = self.going();
            if going.busy > at || self.closed.load(Ordering::SeqCst) {
                return Peeked::Failed;
            }
            let moment = self.asks(&mut going, at, false);
            (moment, self.film.at(moment), self.handover.of(going.asked.len()))
        };
        (self.wait)(takes.min(left));
        let mut going = self.going();
        let (answer, gave) = match self.film.shown(place).1 {
            _ if takes > left => {
                going.busy = at + takes;
                (Peeked::TooLate, Gave::TooLate)
            }
            Shows::Picture(number) if going.given == Some(number) => (Peeked::Same, Gave::Same),
            Shows::Picture(number) => match self.frame(number) {
                Ok(frame) if frame.window().drawing == window.drawing => {
                    going.given = Some(number);
                    (Peeked::Picture(frame), Gave::Picture)
                }
                _ => (Peeked::Failed, Gave::Nothing),
            },
            Shows::Nothing(_) | Shows::Gone => (Peeked::Failed, Gave::Nothing),
        };
        Self::note(&mut going, at, (self.clock)(), (moment, place), false, gave);
        answer
    }

    fn close(&self) {
        self.closed.store(true, Ordering::SeqCst);
    }
}

/// Nobody has to be asked before a recording is played.
pub struct Allowed;

impl Permissions for Allowed {
    fn missing(&self) -> Option<String> {
        None
    }
}

#[cfg(test)]
mod tests;
