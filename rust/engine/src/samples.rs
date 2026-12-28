//! Samples of the bold letters of names (bold14) and of equipment's stat values (bold12), kept in development mode, from which the letters of the
//! Windows set are learned. Follows `leafpeek/engine/samples.py`, which says why only the white ink is kept.

use std::collections::BTreeSet;
use std::io;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::thread::{self, JoinHandle};
use std::time::Duration;

use picture::{LetterSet, Mask, Pixels};
use python::sha256;
use reader::analysis::NOT_NEEDED;
use reader::descriptions;
use reader::panels::Fault;
use types::{Json, Object};

use crate::learning::{Areas, Readings};
use crate::log::Level;
use crate::png_files;
use crate::seen::{Around, indented};
use crate::subscriptions::{ended_within, locked};

/// Samples kept at most, of each size of letters; they stay until a person deletes them.
const MOST: usize = 500;

/// One sample: its key, its ink and what else its file says before the time and the key.
struct Sample {
    key: String,
    ink: Mask,
    about: Object,
}

/// What the writing thread leaves for the next one.
#[derive(Default)]
struct Left {
    /// The keys of the samples kept, read from the folder at the first sample.
    keys: Option<BTreeSet<String>>,
    /// A write failed: no more are tried this run.
    failed: bool,
    /// An unexpected error, a defect in LeafPeek, has been logged in full.
    defect_said: bool,
}

/// The thread that writes a kind of samples, if one does. Whoever stops the engine waits for it.
#[derive(Clone, Default)]
pub struct Writer(Arc<Mutex<Option<JoinHandle<()>>>>);

impl Writer {
    /// Waits for the sample being written, if any.
    pub fn wait(&self, patience: Duration) {
        let thread = locked(&self.0).take(); // in a line of its own, so that the lock is not held while waiting
        ended_within(thread.into_iter().collect(), patience);
    }
}

/// What both kinds of samples share: their folder, the keys of those kept, and the one thread that writes them. Follows `_Kept`.
struct Writing {
    folder: PathBuf,
    /// What an error says could not be kept.
    what: &'static str,
    around: Around,
    left: Arc<Mutex<Left>>,
    thread: Writer,
}

impl Writing {
    fn new(folder: &Path, size: &str, what: &'static str, around: Around) -> Self {
        Self { folder: folder.join(size), what, around: around.of("engine.samples"), left: Arc::default(), thread: Writer::default() }
    }

    /// Whether this sample is known to be kept, or no more are.
    fn has(&self, key: &str) -> bool {
        locked(&self.left).keys.as_ref().is_some_and(|keys| keys.contains(key))
    }

    fn is_full(&self) -> bool {
        locked(&self.left).keys.as_ref().is_some_and(|keys| keys.len() >= MOST)
    }

    /// Starts writing on a thread of its own, unless the one before is still writing: then this is dropped, never waited for. After a write failed, nothing
    /// more is tried until LeafPeek starts again. Follows `_start` and `_writing_all`.
    fn start(&mut self, samples: Vec<Sample>) -> bool {
        if locked(&self.left).failed || locked(&self.thread.0).as_ref().is_some_and(|thread| !thread.is_finished()) {
            return false;
        }
        let (folder, what, around, left) = (self.folder.clone(), self.what, self.around.clone(), self.left.clone());
        let write = move || {
            let (log, shown) = (&around.log, folder.display());
            match catch_unwind(AssertUnwindSafe(|| written(&folder, &around, &left, &samples))) {
                Ok(Ok(())) => {}
                Ok(Err(why)) => {
                    log.error(&format!("a sample of {what} could not be kept in {shown}; no more are tried until LeafPeek starts again: {why}"));
                    locked(&left).failed = true;
                }
                Err(_) if std::mem::replace(&mut locked(&left).defect_said, true) => {
                    log.write(Level::Debug, &format!("a sample of {what} was not kept, again because of a defect in LeafPeek"));
                }
                Err(_) => log.error(&format!("a sample of {what} was not kept because of a defect in LeafPeek (not a problem with {shown}); samples go on being kept")),
            }
        };
        let thread = thread::Builder::new().name("leafpeek-sample".to_owned()).spawn(write).ok();
        let begun = thread.is_some();
        *locked(&self.thread.0) = thread;
        begun
    }
}

/// Writes each sample that is not kept yet. The folder is read once. The error says which file could not be written.
fn written(folder: &Path, around: &Around, left: &Mutex<Left>, samples: &[Sample]) -> Result<(), String> {
    let said = |error: io::Error, path: &Path| files::said(&error, path);
    let keys = locked(left).keys.clone();
    let mut keys = match keys {
        Some(keys) => keys,
        None => kept(folder, around).map_err(|error| said(error, folder))?,
    };
    let mut done = Ok(());
    for sample in samples {
        if keys.contains(&sample.key) || keys.len() >= MOST {
            continue;
        }
        done = one(folder, around, sample);
        if done.is_err() {
            break;
        }
        keys.insert(sample.key.clone());
    }
    locked(left).keys = Some(keys);
    done
}

/// Whether the path is one of a sample's descriptions.
fn is_about(path: &Path) -> bool {
    path.extension().is_some_and(|ending| ending == "json")
}

/// The keys of the samples in the folder. A description that cannot be read (cut short, say) is skipped and said once. Follows `_kept`.
fn kept(folder: &Path, around: &Around) -> io::Result<BTreeSet<String>> {
    around.files.make_folders(folder)?;
    let mut keys = BTreeSet::new();
    for path in around.files.list(folder)?.into_iter().filter(|path| is_about(path)) {
        let about = around.files.read(&path).ok().and_then(|data| Json::parse(&String::from_utf8(data).ok()?).ok()).filter(|about| about.object().is_some());
        match about {
            Some(about) => drop(keys.insert(about.get("key").and_then(Json::text).unwrap_or_default().to_owned())),
            None => around.log.warning(&format!("the sample {} cannot be read and is skipped; delete it, or its picture with it", path.display())),
        }
    }
    Ok(keys)
}

/// Writes one sample under the next number: its picture first, and what it shows last, renamed once whole, so that a crash never leaves half of one.
/// Follows `_one`.
fn one(folder: &Path, around: &Around, sample: &Sample) -> Result<(), String> {
    let list = around.files.list(folder).map_err(|error| files::said(&error, folder))?;
    let number = |path: &PathBuf| path.file_stem()?.to_str().filter(|stem| stem.bytes().all(|digit| digit.is_ascii_digit()))?.parse::<u64>().ok();
    let next = 1 + list.iter().filter(|path| is_about(path)).filter_map(number).max().unwrap_or(0);
    let ink = sample.ink.view();
    let shown = Pixels::by_rows(ink.height(), ink.width(), |row, into| into.iter_mut().zip(ink.row(row)).for_each(|(pixel, [set])| *pixel = [if *set > 0 { 255 } else { 0 }; 3]));
    let write = |path: &Path, data: &[u8]| around.files.write(path, data).map_err(|error| files::said(&error, path));
    write(&folder.join(format!("{next}.png")), &png_files::encoded(&shown)?)?;
    let about = sample.about.clone().with("time", (around.now)()).with("key", sample.key.as_str());
    let mut text = String::new();
    indented(&about.into(), Json::written, 0, &mut text);
    text.push('\n');
    let (path, part) = (folder.join(format!("{next}.json")), folder.join(format!("{next}.json.part")));
    write(&part, text.as_bytes())?;
    around.files.replace(&part, &path).map_err(|error| files::said(&error, &part))
}

/// The SHA-256 of what a sample shows, and of its ink, eight pixels to a byte.
fn key(mut shows: Vec<Json>, ink: &Mask) -> String {
    shows.insert(0, Json::List(vec![Json::Whole(ink.height() as i64), Json::Whole(ink.width() as i64)]));
    let mut data = Json::List(shows).written().into_bytes();
    let pixels: Vec<bool> = ink.view().rows().flatten().map(|[set]| *set > 0).collect();
    data.extend(pixels.chunks(8).map(|eight| eight.iter().enumerate().fold(0u8, |byte, (at, set)| byte | u8::from(*set) << (7 - at))));
    sha256::of(&data)
}

fn list<T: Clone + Into<Json>>(all: &[T]) -> Json {
    all.iter().cloned().map(Into::into).collect()
}

/// Whether a picture can give samples: one of the Windows letters, and not from a browser, whose colours are near the game's, never exact.
fn fits(areas: &Areas, letters: LetterSet) -> bool {
    letters == LetterSet::Windows && !areas.values().any(|area| area.browser)
}

/// Samples of the bold letters of names. Follows `Samples`.
///
/// A description follows the pointer one picture late, so a line is kept only when the picture before showed the same line over the same row's text.
pub struct Samples {
    writing: Writing,
    /// The line and the row's text of the picture before, when it had them.
    last: Option<(Mask, String)>,
}

impl Samples {
    pub fn new(folder: &Path, around: Around) -> Self {
        Self { writing: Writing::new(folder, "bold14", "the bold letters", around), last: None }
    }

    pub fn folder(&self) -> &Path {
        &self.writing.folder
    }

    /// Keeps this picture's name line when its description was not read, the row under the mouse names it, and the picture before showed the same line over
    /// the same text: whether it is being written.
    pub fn keep(&mut self, pixels: &Pixels, readings: &Readings, areas: &Areas, letters: LetterSet) -> Result<bool, Fault> {
        let unreadable = readings.get("descriptions").is_some_and(|reading| reading.reason == "unreadable");
        let found = if unreadable && fits(areas, letters) { descriptions::name_line(pixels, readings, areas, letters)? } else { None };
        let before = std::mem::replace(&mut self.last, found);
        let Some((ink, text)) = self.last.as_ref().filter(|_| self.last == before) else { return Ok(false) };
        let names = descriptions::candidates(text);
        if names.is_empty() {
            return Ok(false);
        }
        let key = key(vec![list(&names)], ink);
        if self.writing.has(&key) || self.writing.is_full() {
            return Ok(false);
        }
        let about = Object::new().with("text", text.as_str()).with("candidates", list(&names));
        let sample = Sample { key, ink: ink.clone(), about };
        Ok(self.writing.start(vec![sample]))
    }

    /// An observation without a picture: the next line is not compared with the one before it.
    pub fn no_picture(&mut self) {
        self.last = None;
    }

    pub fn wait(&self, patience: Duration) {
        self.writing.thread.wait(patience);
    }

    pub fn writer(&self) -> Writer {
        self.writing.thread.clone()
    }
}

/// Samples of the small bold letters of equipment's stat values: each stat line that labels itself, of a description whose stats cannot be read in full.
/// Follows `ValueSamples`.
pub struct ValueSamples(Writing);

impl ValueSamples {
    pub fn new(folder: &Path, around: Around) -> Self {
        Self(Writing::new(folder, "bold12", "the stat values' letters", around))
    }

    pub fn folder(&self) -> &Path {
        &self.0.folder
    }

    /// Starts writing this picture's new value lines: whether it did. Those of a picture that comes while the one before is still being written are dropped.
    pub fn keep(&mut self, pixels: &Pixels, readings: &Readings, areas: &Areas, letters: LetterSet) -> Result<bool, Fault> {
        // A description that nobody needs is not read here either.
        if readings.get("descriptions").is_none_or(|reading| reading.reason == NOT_NEEDED) || !fits(areas, letters) {
            return Ok(false);
        }
        let boxes = descriptions::value_boxes(pixels, areas, letters)?;
        let mut new = Vec::new();
        for one in boxes.into_iter().filter(|one| !one.read).flat_map(|one| one.lines).filter(|one| !one.texts.is_empty()) {
            let (texts, item): (_, Json) = (list(&one.texts), one.item.iter().map(|id| Json::Whole(i64::from(*id))).collect());
            let key = key(vec![texts.clone(), one.table.into(), item.clone()], &one.line.ink);
            if !self.0.has(&key) {
                let about = Object::new().with("label", one.line.label).with("texts", texts).with("table", one.table).with("item", item);
                new.push(Sample { key, ink: one.line.ink, about });
            }
        }
        Ok(!new.is_empty() && !self.0.is_full() && self.0.start(new))
    }

    pub fn wait(&self, patience: Duration) {
        self.0.thread.wait(patience);
    }

    pub fn writer(&self) -> Writer {
        self.0.thread.clone()
    }
}
