//! Reads and writes recordings for the commands: `leafpeek record`, a recording that `read` and `events` follow, and `doctor --save`. Follows
//! `leafpeek/tools/record.py` and `leafpeek/tools/capture_loop.py`. The package `frames` has what a recording is.

use std::io::BufRead;
use std::path::Path;
use std::sync::Arc;
use std::sync::mpsc::{Receiver, channel};
use std::time::Duration;

use engine::inputs::Replay;
use engine::{CaptureReason, Level, Log};
use frames::recording::{Folder, Writer};
use frames::{Local, Problem, Program, Tools, replay};
use system::{Frame, GameWindow, Platform};

use crate::arguments::Given;
use crate::around::{Around, Done, Ended, Print};
use crate::program::VERSION;

/// The most pictures a second.
const FASTEST: f64 = 10.0;
/// Seconds between two lines that say how it goes.
const TOLD: f64 = 1.0;
/// How long one picture may take.
const PATIENCE: Duration = Duration::from_secs(1);

/// `20261208-140312`, from `2026-12-08T14:03:12-05:00`.
pub fn stamp(iso: &str) -> String {
    let digits: String = iso.chars().take(19).filter(char::is_ascii_digit).collect();
    let (day, time) = digits.split_at_checked(8).unwrap_or((&digits, ""));
    format!("{day}-{time}")
}

/// What the writing of recordings is handed. `log`: where it says what goes wrong.
pub fn tools(around: &Around, log: Log) -> Tools {
    let now = around.now.clone();
    let local = move || {
        let (now, written) = (now(), now().iso());
        Local { stamp: stamp(&written), written, microsecond: ((now.seconds - now.seconds.floor()) * 1e6) as u32 }
    };
    let program = Program { version: VERSION.to_owned(), platform: around.system.name().to_owned(), os: around.details.clone() };
    Tools { files: around.shelf.files.clone(), log, clock: around.clock.clone(), local: Arc::new(local), program: Arc::new(program) }
}

/// A log for a command that keeps none: warnings and errors are printed.
pub fn printed(errors: &Print) -> Log {
    let errors = errors.clone();
    Log::to(move |level, line| {
        if matches!(level, Level::Warning | Level::Error) {
            errors.line(line);
        }
    })
}

/// What is wrong with a recording. Python prints it when it has an error of its own for that, and else stops with a traceback, of which LeafPeek now says the
/// last line.
pub fn wrong(problem: Problem, around: &Around) -> Done {
    if matches!(problem, Problem::Recording(_)) || problem.is_exists() {
        around.out.line(format!("error: {problem}"));
        return Ok(1);
    }
    Err(Ended(match problem {
        Problem::Fault(why) => format!("the recording cannot be used: {why}"),
        other => other.to_string(),
    }))
}

/// The recording's observations, as fast as they can be read. The error is what `leafpeek read` prints behind "error: ".
pub fn replay(path: &Path, around: &Around) -> Result<Replay, String> {
    replay::input(around.shelf.files.clone(), path, None).map_err(|problem| problem.to_string())
}

/// Writes a recording of one picture, for `leafpeek doctor --save`. `started`: just before the picture was taken, which is the recording's time 0.
pub fn save_one(path: &Path, window: &GameWindow, frame: &Frame, started: f64, around: &Around) -> Result<(), Problem> {
    let mut writer = Writer::new(&tools(around, printed(&around.errors)), path, "leafpeek doctor", Some(started), Folder::New)?;
    let written = writer.window_found(window, Some(started)).and_then(|()| writer.frame(frame.pixels(), frame.time(), window, None));
    writer.close()?;
    written.map(drop)
}

/// Finds the window, takes pictures at a steady rate, and writes them, the captures that failed and what happens to the window to a recording. Follows
/// `CaptureLoop`.
pub struct Capturing<'a> {
    pub around: &'a Around,
    pub platform: &'a Platform,
    pub writer: Writer,
    /// Seconds between two pictures.
    every: f64,
    window: Option<GameWindow>,
    /// The window was there once.
    seen: bool,
    frames: usize,
    failures: usize,
    /// Why the last capture gave no picture.
    reason: Option<CaptureReason>,
    /// When the next pass is due.
    next: Option<f64>,
}

impl<'a> Capturing<'a> {
    /// `rate`: pictures a second. None for one that is not above 0 and at most 10.
    pub fn new(around: &'a Around, platform: &'a Platform, writer: Writer, rate: f64) -> Option<Self> {
        let fits = rate > 0.0 && rate <= FASTEST;
        fits.then(|| Self { around, platform, writer, every: 1.0 / rate, window: None, seen: false, frames: 0, failures: 0, reason: None, next: None })
    }

    fn failed(&mut self, reason: CaptureReason, detail: &str) -> Result<(), Problem> {
        self.writer.capture_failure(reason, detail, Some((self.around.clock)()))?;
        self.failures += 1;
        self.reason = Some(reason);
        Ok(())
    }

    fn follow_window(&mut self) -> Result<Option<GameWindow>, Problem> {
        let (windows, at) = (&self.platform.windows, Some((self.around.clock)()));
        let refused = |error| Problem::Value(files::reason(&error));
        if let Some(window) = &self.window {
            let now = windows.refresh(window).map_err(refused)?;
            if now.is_none() {
                self.writer.window_lost(window, at)?;
                self.failed(CaptureReason::WindowGone, "")?;
            }
            self.window = now;
            return Ok(self.window.clone());
        }
        match windows.find_game_window().map_err(refused)? {
            Some(found) => {
                self.writer.window_found(&found, at)?;
                (self.window, self.seen) = (Some(found), true);
            }
            None if self.seen => self.failed(CaptureReason::WindowGone, "")?,
            None => {}
        }
        Ok(self.window.clone())
    }

    /// One pass: follows the window, finding it again if it was lost, takes a picture or notes why there is none, and waits until the next pass is due. After
    /// a late one the next begins at once and nothing is caught up. Gives the picture with its name in the recording. When LeafPeek is asked to stop during it,
    /// its picture is not written any more.
    pub fn step(&mut self) -> Result<Option<(Frame, String)>, Problem> {
        let due = *self.next.get_or_insert_with(|| (self.around.clock)());
        let mut taken = None;
        if let Some(window) = self.follow_window()? {
            let started = (self.around.clock)();
            let found = self.platform.frames.grab(&window, PATIENCE);
            let took = (self.around.clock)() - started;
            if self.around.is_asked() {
                return Ok(None);
            }
            match found {
                Ok(frame) => {
                    let name = self.writer.frame(frame.pixels(), frame.time(), frame.window(), Some(took))?;
                    self.frames += 1;
                    self.reason = None;
                    taken = Some((frame, name));
                }
                Err(failure) => self.failed(failure.reason, &failure.detail)?,
            }
        }
        let now = (self.around.clock)();
        let next = (due + self.every).max(now);
        self.next = Some(next);
        (self.around.pause)(next - now);
        Ok(taken)
    }

    /// Captures that gave no picture.
    pub fn failures(&self) -> usize {
        self.failures
    }

    pub fn status(&self) -> String {
        let place = match (&self.window, self.reason) {
            (None, _) if self.seen => "the game window is gone; waiting for it".to_owned(),
            (None, _) => "waiting for the game window".to_owned(),
            (Some(window), reason) => {
                let why = reason.map(|reason| format!(", no picture: {}", reason.word())).unwrap_or_default();
                format!("drawing size {} × {}{why}", window.drawing.width, window.drawing.height)
            }
        };
        format!("frames: {}  failures: {}  {place}", self.frames, self.failures)
    }
}

/// Each line that is typed, read on a thread of its own, which goes on until the program ends.
pub fn typed(around: &Around) -> Receiver<String> {
    let (send, lines) = channel();
    let input = (around.input)();
    let read = move || {
        for line in input.split(b'\n').map_while(Result::ok) {
            if send.send(String::from_utf8_lossy(&line).trim_matches(python::is_space).to_owned()).is_err() {
                break;
            }
        }
    };
    _ = std::thread::Builder::new().name("leafpeek typed notes".to_owned()).spawn(read); // without it there are no notes, and the pictures still come
    lines
}

/// Takes pictures until the time is over or LeafPeek is asked to stop.
fn until_it_ends(capturing: &mut Capturing, duration: Option<f64>, typed: &Receiver<String>, around: &Around) -> Result<(), Problem> {
    let (started, mut told) = ((around.clock)(), None);
    while duration.is_none_or(|duration| (around.clock)() - started < duration) {
        for text in typed.try_iter().filter(|text| !text.is_empty()) {
            capturing.writer.note(&text, Some((around.clock)()))?;
        }
        capturing.step()?;
        if around.is_asked() {
            around.out.line("\nstopped.");
            break;
        }
        let now = (around.clock)();
        if told.is_none_or(|told| now - told >= TOLD) {
            around.out.line(capturing.status());
            told = Some(now);
        }
    }
    Ok(())
}

pub fn record(given: &Given, around: &Around) -> Done {
    let platform = match (around.platform)() {
        Ok(platform) => platform,
        Err(why) => {
            around.out.line(format!("error: {why}"));
            return Ok(1);
        }
    };
    if let Some(missing) = platform.permissions.missing() {
        around.out.line(missing);
        return Ok(1);
    }
    let path = around.recording_path(given.text("name").unwrap_or_default())?;
    let rate = given.number("rate").or(given.whole("rate").map(|rate| rate as f64)).unwrap_or(4.0);
    let writer = match Writer::new(&tools(around, printed(&around.errors)), &path, given.text("note").unwrap_or_default(), None, Folder::New) {
        Ok(writer) => writer,
        Err(problem) => return wrong(problem, around),
    };
    let mut capturing = Capturing::new(around, &platform, writer, rate).ok_or_else(|| Ended("the capture rate must be above 0 and at most 10 frames per second".to_owned()))?;
    around.hear_stops();
    around.out.line(format!("recording to {}. Type a note and press Return to mark a moment; Ctrl+C stops.", path.display()));
    let done = until_it_ends(&mut capturing, given.number("duration"), &typed(around), around);
    around.ignore_stops();
    let status = capturing.status();
    let closed = capturing.writer.close();
    if let Err(problem) = done.and(closed) {
        return wrong(problem, around);
    }
    around.out.line(status);
    around.out.line(format!("saved {}", path.display()));
    Ok(0)
}
