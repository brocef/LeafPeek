//! Writing and reading recordings (docs/design.md, section 14.2). Follows `leafpeek/frames/recording.py`.
//!
//! A recording is a folder holding `recording.jsonl` (one JSON object per line, in time order) and `frames/` (one PNG for each whole picture). The writer
//! writes each PNG before its line, and each line at once, so a recording cut short by a crash is good up to its last whole line; the reader leaves out
//! a last line that is not finished.

use std::path::{Path, PathBuf};
use std::sync::{Mutex, PoisonError};

use files::{Files, Open, as_text, read_text};
use picture::Pixels;
use system::{CaptureReason, GameWindow, WrongSize};
use types::{Json, Object};

use crate::{Problem, Tools, pictures};

/// The form of a recording that this version writes and reads.
pub const FORMAT: i64 = 1;
pub const ENTRIES_FILE: &str = "recording.jsonl";
pub const FRAMES_FOLDER: &str = "frames";
/// The kind of entry for a picture that equals the one before.
pub const UNCHANGED: &str = "unchanged";
/// What was said about the recording later; it takes the place of those parts of the header.
pub const ABOUT_FILE: &str = "about.json";

/// Whether the folder of a new recording is there.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Folder {
    /// It must not be there, and is made with the folders above it.
    New,
    /// The caller has just made it, and it is empty.
    Made,
}

/// A number as Python's windows have it: a whole one without a fraction.
fn side(number: f64) -> Json {
    if number.fract() == 0.0 && number.abs() < 1e15 { Json::Whole(number as i64) } else { Json::Fraction(number) }
}

/// `platform` is the program's.
fn with_geometry(entry: Object, window: &GameWindow, platform: &str) -> Object {
    let (screen, drawing) = (window.screen, window.drawing);
    // macOS tells a window's place in fractions, and Python writes 100.0; every other system in whole numbers. A picture from
    // a browser, which has no frame, has its place at a whole 0 on a Mac too
    let place = |number: f64| if platform == "mac" && window.frame.is_some() { Json::Fraction(number) } else { side(number) };
    let geometry = Object::new().with("x", place(screen.x)).with("y", place(screen.y)).with("width", side(screen.width)).with("height", side(screen.height));
    let drawing = Object::new().with("width", i64::from(drawing.width)).with("height", i64::from(drawing.height));
    entry.with("window", i64::try_from(window.id).unwrap_or(i64::MAX)).with("geometry", geometry).with("drawing", drawing)
}

/// Writes a recording of one picture, taken at this time and of this window. After an error something half-made can be there, as with `Writer::new`.
pub fn single(tools: &Tools, path: &Path, notes: &str, folder: Folder, (pixels, time, window): (&Pixels, f64, &GameWindow)) -> Result<(), Problem> {
    let mut writer = Writer::new(tools, path, notes, Some(time), folder)?;
    let written = writer.frame(pixels, time, window, None);
    let closed = writer.close();
    written.map(drop).and(closed)
}

/// Writes one recording. Times are seconds, counted from the header's moment. Follows `RecordingWriter`.
pub struct Writer {
    tools: Tools,
    path: PathBuf,
    start: f64,
    frames: usize,
    /// Those whose entry is written too.
    saved: usize,
    /// `recording.jsonl`, which stays open as in Python: opened anew for each line, another program could be in the way in between (Windows).
    entries: Mutex<Box<dyn Open>>,
}

impl Writer {
    /// `start` is the reading of the tools' clock that time 0 stands for, when that is earlier than now. After an error something half-made can be
    /// there, unless the folder was in the way.
    pub fn new(tools: &Tools, path: &Path, notes: &str, start: Option<f64>, folder: Folder) -> Result<Self, Problem> {
        let (files, frames) = (&tools.files, path.join(FRAMES_FOLDER));
        if folder == Folder::Made {
            if !files.is_folder(path) {
                return Err(Problem::Exists(format!("the folder for this recording was not made: {}", path.display())));
            }
            if !files.list(path).map_err(Problem::with(path))?.is_empty() {
                return Err(Problem::Exists(format!("the folder for this recording is not empty: {}", path.display())));
            }
            files.make_folder(&frames).map_err(Problem::with(&frames))?;
        } else {
            if files.exists(path) {
                return Err(Problem::Exists(format!("a recording already exists at {}; choose another name", path.display())));
            }
            files.make_folders(path).map_err(Problem::with(path))?;
            // Another program can have begun one of the same name since: then this folder is there
            files.make_folder(&frames).map_err(Problem::with(&frames))?;
        }
        let file = path.join(ENTRIES_FILE);
        let entries = Mutex::new(files.open(&file, false).map_err(Problem::with(&file))?);
        let writer = Self { tools: tools.clone(), path: path.to_path_buf(), start: start.unwrap_or_else(|| (tools.clock)()), frames: 0, saved: 0, entries };
        let program = &tools.program;
        let header = Object::new().with("type", "header").with("format", FORMAT).with("created", (tools.local)().written).with("clock", "monotonic");
        let header = header.with("leafpeek", program.version.as_str()).with("platform", program.platform.as_str()).with("os", program.os.as_str());
        writer.write(header.with("notes", notes))?;
        Ok(writer)
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    /// The clock's reading that time 0 of the recording stands for.
    pub fn start(&self) -> f64 {
        self.start
    }

    pub fn frame_count(&self) -> usize {
        self.frames
    }

    /// How many pictures the recording holds with their entries: one that could not be written does not count.
    pub fn saved(&self) -> usize {
        self.saved
    }

    pub fn now(&self) -> f64 {
        self.time(None)
    }

    /// A time of the recording from a reading of the clock, or now.
    fn time(&self, at: Option<f64>) -> f64 {
        python::rounded(at.unwrap_or_else(|| (self.tools.clock)()) - self.start, 4)
    }

    fn write(&self, entry: Object) -> Result<(), Problem> {
        let mut entries = self.entries.lock().unwrap_or_else(PoisonError::into_inner);
        entries.add(&as_text(&(Json::from(entry).written_in_letters() + "\n"))).map_err(Problem::with(&self.path.join(ENTRIES_FILE)))
    }

    /// Saves a picture taken at this reading of the clock, then its entry. `took` is how many seconds the capture took, when it was timed. Gives the
    /// picture's name in the recording.
    pub fn frame(&mut self, pixels: &Pixels, time: f64, window: &GameWindow, took: Option<f64>) -> Result<String, Problem> {
        let name = self.next_name();
        self.picture(&name, pixels, window)?;
        self.framed(&name, time, window, took)?;
        Ok(name)
    }

    /// Saves a picture that is a PNG already, made by `engine::png_files::encoded` from one of the window's drawing size: several can be made at once, and are
    /// then written in their order. `age` is how many seconds before `time` the screen showed it, where the system tells.
    pub fn packed(&mut self, png: Result<Vec<u8>, String>, time: f64, window: &GameWindow, age: Option<f64>) -> Result<(), Problem> {
        let name = self.next_name();
        self.frames += 1;
        pictures::write_packed(&*self.tools.files, &self.path.join(&name), || png)?;
        self.entry_of(&name, time, window, ("age", age))
    }

    /// Says that a picture came which equals the one before. It has no file, and whoever plays the recording passes over it.
    pub fn unchanged(&self, time: f64, age: Option<f64>) -> Result<(), Problem> {
        let fields = age.map_or_else(Object::new, |age| Object::new().with("age", python::rounded(age, 4)));
        self.entry(UNCHANGED, fields, Some(time))
    }

    /// The first half of `frame`: the picture's file. Its name is used up by it, also when it fails.
    pub(crate) fn picture(&mut self, name: &str, pixels: &Pixels, window: &GameWindow) -> Result<(), Problem> {
        let (height, width) = (pixels.height(), pixels.width());
        if (height, width) != (window.drawing.height as usize, window.drawing.width as usize) {
            return Err(Problem::Value(WrongSize { height, width, needed: window.drawing }.to_string()));
        }
        self.frames += 1;
        pictures::write(&*self.tools.files, &self.path.join(name), pixels)
    }

    /// What the next picture is called in the recording.
    pub(crate) fn next_name(&self) -> String {
        format!("{FRAMES_FOLDER}/{:06}.png", self.frames + 1)
    }

    /// The second half of `frame`: the entry of a picture that is written.
    pub(crate) fn framed(&mut self, name: &str, time: f64, window: &GameWindow, took: Option<f64>) -> Result<(), Problem> {
        self.entry_of(name, time, window, ("took", took))
    }

    fn entry_of(&mut self, name: &str, time: f64, window: &GameWindow, (what, seconds): (&str, Option<f64>)) -> Result<(), Problem> {
        let entry =
            with_geometry(Object::new().with("type", "frame").with("t", self.time(Some(time))), window, &self.tools.program.platform).with("format", "png").with("file", name);
        self.write(if let Some(seconds) = seconds { entry.with(what, python::rounded(seconds, 4)) } else { entry })?;
        self.saved += 1;
        Ok(())
    }

    /// `at` is a reading of the clock, None for now, as for all that follow.
    pub fn capture_failure(&self, reason: CaptureReason, detail: &str, at: Option<f64>) -> Result<(), Problem> {
        self.write(Object::new().with("type", "capture_failure").with("t", self.time(at)).with("reason", reason.word()).with("detail", detail))
    }

    pub fn window_found(&self, window: &GameWindow, at: Option<f64>) -> Result<(), Problem> {
        self.write(with_geometry(Object::new().with("type", "window_found").with("t", self.time(at)), window, &self.tools.program.platform))
    }

    pub fn window_lost(&self, window: &GameWindow, at: Option<f64>) -> Result<(), Problem> {
        self.write(with_geometry(Object::new().with("type", "window_lost").with("t", self.time(at)), window, &self.tools.program.platform))
    }

    pub fn note(&self, text: &str, at: Option<f64>) -> Result<(), Problem> {
        self.entry("note", Object::new().with("text", text), at)
    }

    /// Any other kind of entry (a guided collection's `step` and `step_end`), with the time before its own fields.
    pub fn entry(&self, kind: &str, fields: Object, at: Option<f64>) -> Result<(), Problem> {
        let mut entry = Object::new().with("type", kind).with("t", self.time(at));
        entry.update(fields);
        self.write(entry)
    }

    /// Afterwards every entry is on the disk. A recording that was deleted meanwhile is no error, as in Python, which holds the file open.
    pub fn close(self) -> Result<(), Problem> {
        self.entries.into_inner().unwrap_or_else(PoisonError::into_inner).sync().map_err(Problem::with(&self.path.join(ENTRIES_FILE)))
    }
}

/// The entries of a recording, one after the other, the header first. After an error there is no other. An entry is an object unless somebody changed
/// the file. Follows `read_entries`.
pub struct Entries {
    /// None when the recording could not be read, and `failed` says why.
    file: PathBuf,
    lines: std::vec::IntoIter<String>,
    number: usize,
    about: Option<Result<Object, Problem>>,
    failed: Option<Problem>,
}

pub fn read_entries(files: &dyn Files, path: &Path) -> Entries {
    let file = path.join(ENTRIES_FILE);
    let read = || {
        if !files.exists(&file) {
            return Err(Problem::Recording(format!("{} is not a recording: it has no {ENTRIES_FILE}", path.display())));
        }
        let text = read_text(&files.read(&file).map_err(Problem::with(&file))?).map_err(Problem::Value)?;
        Ok(text.split('\n').map(str::to_owned).collect::<Vec<_>>())
    };
    let (lines, failed) = read().map_or_else(|why| (Vec::new(), Some(why)), |lines| (lines, None));
    Entries { file, lines: lines.into_iter(), number: 0, about: failed.is_none().then(|| read_about(files, path)), failed }
}

impl Entries {
    fn entry(&mut self, line: &str) -> Option<Result<Json, Problem>> {
        let (place, number) = (self.file.display(), self.number);
        let finished = self.lines.len() > 0; // text after the last end of a line is a line that is not finished
        let entry = match Json::parse(line) {
            Ok(entry) => entry,
            Err(why) => return finished.then(|| Err(Problem::Recording(format!("{place}: line {number} is not valid JSON ({why})")))),
        };
        if !finished {
            return None;
        }
        if number != 1 {
            return Some(Ok(entry));
        }
        let Json::Object(mut header) = entry else { return Some(Err(Problem::Fault(format!("{place}: line 1 is no object")))) };
        if header.get("type").and_then(Json::text) != Some("header") {
            return Some(Err(Problem::Recording(format!("{place}: line 1 is not a header"))));
        }
        let format = header.get("format");
        if format.and_then(Json::number) != Some(FORMAT as f64) && format != Some(&Json::Bool(true)) {
            let format = format.map_or_else(|| "None".to_owned(), said);
            return Some(Err(Problem::Recording(format!("{place}: format {format} is not one this version reads ({FORMAT})"))));
        }
        Some(self.about.take().unwrap_or(Ok(Object::new())).map(|about| {
            header.update(about);
            header.into()
        }))
    }
}

/// `str(value)`
pub(crate) fn said(value: &Json) -> String {
    value.text().map_or_else(|| value.repr(), str::to_owned)
}

impl Iterator for Entries {
    type Item = Result<Json, Problem>;

    fn next(&mut self) -> Option<Self::Item> {
        if let Some(why) = self.failed.take() {
            return Some(Err(why));
        }
        while let Some(line) = self.lines.next() {
            self.number += 1;
            if line.is_empty() {
                continue;
            }
            let found = self.entry(&line);
            if !matches!(found, Some(Ok(_))) {
                self.lines = Vec::new().into_iter();
            }
            return found;
        }
        None
    }
}

/// What was said about a recording later; nothing when nothing was. Python stops with an error of its own when the file is broken; here the recording is
/// a damaged one, as with any other of its files.
pub fn read_about(files: &dyn Files, path: &Path) -> Result<Object, Problem> {
    let file = path.join(ABOUT_FILE);
    if !files.exists(&file) {
        return Ok(Object::new());
    }
    let broken = |why: String| Problem::Recording(format!("{} is not a recording: its {ABOUT_FILE} cannot be read ({why})", path.display()));
    let text = read_text(&files.read(&file).map_err(Problem::with(&file))?).map_err(broken)?;
    match Json::parse(&text).map_err(broken)? {
        Json::Object(about) => Ok(about),
        _ => Err(broken("it is not an object".to_owned())),
    }
}

/// `entry[name]`
pub(crate) fn field<'a>(entry: &'a Json, name: &str) -> Result<&'a Json, Problem> {
    entry.get(name).ok_or_else(|| Problem::Fault(format!("'{name}'")))
}

/// `entry[name]`, a text.
pub(crate) fn text<'a>(entry: &'a Json, name: &str) -> Result<&'a str, Problem> {
    let found = field(entry, name)?;
    found.text().ok_or_else(|| Problem::Fault(format!("'{name}' is {}, and no text", found.repr())))
}

/// `entry[name]`, a number.
pub(crate) fn number(entry: &Json, name: &str) -> Result<f64, Problem> {
    let found = field(entry, name)?;
    found.number().ok_or_else(|| Problem::Fault(format!("'{name}' is {}, and no number", found.repr())))
}
