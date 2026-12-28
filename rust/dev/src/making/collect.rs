//! `leafpeek-dev collect`: collecting pictures step by step, as a guide says (`guides/example.yaml` shows every field). Follows `leafpeek/tools/collect.py`.
//!
//! For each step it shows the instructions, waits until the game's window has the size asked for, asks the player to confirm the settings that it cannot see, and
//! then records for the step's time with a countdown. While a step records, Return ends it early, `r` then Return redoes it and `s` then Return skips it. One
//! guide gives one recording, written as `leafpeek record` does.
//!
//! The pictures to label are chosen as they arrive, and those of an attempt count only when it is kept. After the last step, or Ctrl+C, it writes
//! `samples.jsonl`, begins each chosen picture's label with the step's display settings, lists the recording in the data folder's `collection.yaml` under the
//! guide's set, and prints a summary.

use std::path::Path;
use std::sync::mpsc::Receiver;

use commands::arguments::Given;
use commands::around::{Around, Ended};
use commands::recordings::{Capturing, printed, stamp, tools, typed};
use frames::Problem;
use frames::guide::{Guide, Step, Wrong, load};
use frames::recording::{Folder, Writer};
use frames::{labels, sampling::Sampler};
use system::Platform;
use types::{Json, Object};
use yaml::{Data, Id, Item};

use super::Done;

const DRAFTED_BY: &str = "leafpeek collect";
/// Seconds between two looks at what was typed.
const POLL: f64 = 0.1;
/// Seconds between two looks for the game's window.
const LOOK: f64 = 0.5;

/// The player asked LeafPeek to stop.
struct Stopped;

/// Why a step does not go on.
enum End {
    Stopped,
    Wrong(String),
}

impl From<Stopped> for End {
    fn from(_: Stopped) -> Self {
        Self::Stopped
    }
}

impl From<Problem> for End {
    fn from(problem: Problem) -> Self {
        Self::Wrong(problem.to_string())
    }
}

/// What came of the steps so far.
#[derive(Default)]
struct Outcome {
    /// The pictures chosen, by step; of attempts that were kept.
    samples: Vec<(String, Vec<String>)>,
    skipped: Vec<String>,
    redone: Vec<String>,
    /// The step that was being recorded when the player asked to stop.
    interrupted: Option<String>,
    /// Captures that failed, in every attempt, kept or not.
    failures: usize,
}

struct Collecting<'a> {
    around: &'a Around,
    platform: &'a Platform,
    guide: &'a Guide,
    typed: &'a Receiver<String>,
    outcome: Outcome,
}

/// Python's `:g`, for the numbers of a guide.
fn short(number: f64) -> String {
    let digits = if number == 0.0 { 0 } else { number.abs().log10().floor() as i32 };
    if !(-4..6).contains(&digits) {
        return format!("{number:e}");
    }
    let text = format!("{number:.*}", usize::try_from(5 - digits).unwrap_or_default());
    if text.contains('.') { text.trim_end_matches('0').trim_end_matches('.').to_owned() } else { text }
}

fn settings(step: &Step) -> String {
    let size = step.settings.get("ui_size").and_then(Json::text).unwrap_or_default();
    let size = size.chars().next().map(|first| first.to_uppercase().chain(size.chars().skip(1)).collect::<String>()).unwrap_or_default();
    let filter = match step.settings.get("filter") {
        None | Some(Json::Null) => "either",
        Some(Json::Bool(false)) => "off",
        Some(filter) if filter.number() == Some(0.0) => "either", // as Python takes a 0
        Some(_) => "on",
    };
    format!("UI Size {size}, filter {filter}")
}

impl Collecting<'_> {
    fn say(&self, text: impl std::fmt::Display) {
        self.around.out.line(text);
    }

    /// A line that was typed, in small letters.
    fn line(&self) -> Option<String> {
        self.typed.try_recv().ok().map(|line| line.trim_matches(python::is_space).to_lowercase())
    }

    fn sleep(&self, seconds: f64) -> Result<(), Stopped> {
        (self.around.pause)(seconds);
        if self.around.is_asked() { Err(Stopped) } else { Ok(()) }
    }

    fn wait_for_a_line(&self) -> Result<String, Stopped> {
        loop {
            if let Some(line) = self.line() {
                return Ok(line);
            }
            self.sleep(POLL)?;
        }
    }

    fn wait_for_the_window(&self, step: &Step) -> Result<(), End> {
        let mut said = String::new();
        loop {
            let found = self.platform.windows.find_game_window().map_err(|error| End::Wrong(files::reason(&error)))?;
            let message = match (found.map(|window| (i64::from(window.drawing.width), i64::from(window.drawing.height))), step.window) {
                (None, _) => "waiting for the game window: open the game".to_owned(),
                (Some((width, height)), Some(needed)) if (width, height) != needed => {
                    format!("the game window is {width} × {height}; set it to {} × {}", needed.0, needed.1)
                }
                (Some((width, height)), _) => {
                    self.say(format!("the game window is {width} × {height}: good")); // at every step, also when it is right already
                    return Ok(());
                }
            };
            if message != said {
                self.say(&message);
                said = message;
            }
            self.sleep(LOOK)?;
        }
    }

    /// One attempt after the other, until one is kept or the step is skipped. Gives the writer back.
    fn step(&mut self, mut writer: Writer, step: &Step, number: usize) -> (Writer, Result<(), End>) {
        for attempt in 1.. {
            match self.ready(step, number) {
                Ok(true) => {}
                Ok(false) => return (writer, Ok(())),
                Err(end) => return (writer, Err(end)),
            }
            let Some(mut capturing) = Capturing::new(self.around, self.platform, writer, step.rate) else { unreachable!("a guide's rate fits") };
            let recorded = self.attempt(&mut capturing, step, attempt);
            writer = capturing.writer;
            match recorded {
                Ok(true) => {}
                Ok(false) => break,
                Err(end) => return (writer, Err(end)),
            }
        }
        (writer, Ok(()))
    }

    /// Whether the player wants the step.
    fn ready(&mut self, step: &Step, number: usize) -> Result<bool, End> {
        self.say(format!("\n=== step {number} of {}: {} ===", self.guide.steps.len(), step.id));
        self.say(&step.instructions);
        let size = step.window.map_or_else(|| "any size".to_owned(), |(width, height)| format!("{width} × {height}"));
        let full = if step.full_screen { ", full screen" } else { "" };
        self.say(format!("window: {size}{full}; settings: {}; {} s at {} per second", settings(step), short(step.duration), short(step.rate)));
        self.wait_for_the_window(step)?;
        while self.line().is_some() {}
        self.say("Check the settings above in the game, then press Return to start (s then Return skips this step).");
        let wanted = self.wait_for_a_line()? != "s";
        if !wanted {
            self.skip(step);
        }
        Ok(wanted)
    }

    fn skip(&mut self, step: &Step) {
        self.outcome.skipped.push(step.id.clone());
        self.say(format!("skipped {}", step.id));
    }

    /// Records one attempt. Whether the step is to be done again.
    fn attempt(&mut self, capturing: &mut Capturing, step: &Step, attempt: i64) -> Result<bool, End> {
        let clock = &self.around.clock;
        let mut sampler = Sampler::new(&step.sample, self.guide.threshold);
        let mut kept = Vec::new();
        let about = |fields: Object| {
            let mut about = Object::new().with("id", step.id.as_str()).with("attempt", attempt);
            about.update(fields);
            about
        };
        let begun = about(Object::new().with("settings", step.settings.clone()).with("instructions", step.instructions.as_str()));
        capturing.writer.entry("step", begun, Some(clock()))?;
        let ended = |discarded: bool, how: &str| about(Object::new().with("discarded", discarded).with("ended", how));
        let (started, mut typed, mut shown) = (clock(), None, None);
        self.say("recording. Return ends early, r then Return redoes, s then Return skips.");
        while clock() - started < step.duration {
            typed = self.line();
            if typed.is_some() {
                break;
            }
            let taken = capturing.step()?;
            if self.around.is_asked() {
                self.outcome.failures += capturing.failures();
                capturing.writer.entry("step_end", ended(true, "interrupted"), Some(clock()))?;
                self.outcome.interrupted = Some(step.id.clone());
                return Err(End::Stopped);
            }
            if let Some((frame, name)) = taken
                && sampler.offer(frame.pixels())
            {
                kept.push(name);
            }
            let left = (step.duration - (clock() - started) + 0.999) as i64;
            if shown != Some(left) {
                self.say(format!("  {left:3} s left  {}", capturing.status()));
                shown = Some(left);
            }
        }
        self.outcome.failures += capturing.failures();
        let how = match typed.as_deref() {
            None => "time",
            Some("r") => "redo",
            Some("s") => "skip",
            Some(_) => "early",
        };
        capturing.writer.entry("step_end", ended(["redo", "skip"].contains(&how), how), Some(clock()))?;
        match how {
            "redo" => {
                self.outcome.redone.push(step.id.clone());
                self.say(format!("redoing {}", step.id));
                return Ok(true);
            }
            "skip" => self.skip(step),
            _ => {
                self.say(format!("step {} done: {} samples", step.id, kept.len()));
                self.outcome.samples.push((step.id.clone(), kept));
            }
        }
        Ok(false)
    }
}

/// Lists the recording under its set in `collection.yaml`, and no more under the other.
fn list(around: &Around, name: &str, set: &str) -> Result<(), String> {
    let path = around.data_folder(true).map_err(|ended| ended.0)?.join("collection.yaml");
    let files = &around.shelf.files;
    let refused = |error: std::io::Error| files::said(&error, &path);
    let text = if files.exists(&path) { files::read_text(&files.read(&path).map_err(refused)?)? } else { String::new() };
    let mut data = yaml::load(&text).map_err(|error| format!("{}: {error}", path.display()))?;
    let mut sets: Vec<(String, Id, Id)> = Vec::new();
    match data.root() {
        Item::Map(pairs) => {
            for (own, value) in pairs {
                let Item::Text(text) = data.get(*own) else { return Err(format!("{} has a set whose name is no text", path.display())) };
                sets.push((text.clone(), *own, *value));
            }
        }
        Item::Null => {}
        _ => return Err(format!("{} holds something other than sets", path.display())),
    }
    let is_name = |data: &Data, id: &Id| matches!(data.get(*id), Item::Text(text) if text == name);
    for (own, _, value) in &mut sets {
        let mut names = if let Item::List(names) = data.get(*value) { names.clone() } else { Vec::new() };
        let at = names.iter().position(|id| is_name(&data, id));
        match (own == set, at) {
            (true, None) => names.push(data.add(Item::Text(name.to_owned()))),
            (false, Some(at)) if ["building", "checking"].contains(&own.as_str()) => _ = names.remove(at),
            _ => continue,
        }
        *value = data.add(Item::List(names));
    }
    if !sets.iter().any(|(own, ..)| own == set) {
        let names = vec![data.add(Item::Text(name.to_owned()))];
        sets.push((set.to_owned(), data.add(Item::Text(set.to_owned())), data.add(Item::List(names))));
    }
    sets.sort_by(|(one, ..), (other, ..)| one.cmp(other));
    let all = data.add(Item::Map(sets.into_iter().map(|(_, own, value)| (own, value)).collect()));
    files.write(&path, &files::as_text(&yaml::dump(&data, all, 80))).map_err(refused)
}

/// Collects as the guide says. `set`: the collection's set, instead of the guide's.
pub fn collect(around: &Around, platform: &Platform, guide: &Path, name: Option<&str>, set: Option<&str>, typed: &Receiver<String>) -> Done {
    let files = &*around.shelf.files;
    let read = match load(files, guide) {
        Ok(read) => read,
        Err(Wrong::Guide(why)) => {
            around.out.line(format!("error: {why}"));
            return Ok(1);
        }
        Err(Wrong::Fault(why)) => return Err(why),
    };
    let set = set.unwrap_or(&read.set);
    let part = |part: Option<&std::ffi::OsStr>| part.unwrap_or_default().to_string_lossy().into_owned();
    let name = name.map_or_else(|| format!("{}-{}", part(guide.file_stem()), stamp(&(around.now)().iso())), str::to_owned);
    let path = around.recording_path(&name).map_err(|ended| ended.0)?;
    let notes = format!("guide {}: {}", part(guide.file_name()), read.purpose);
    let mut writer = match Writer::new(&tools(around, printed(&around.errors)), &path, &notes, None, Folder::New) {
        Ok(writer) => writer,
        Err(problem) => return commands::recordings::wrong(problem, around).map_err(|Ended(why)| why),
    };
    let mut collecting = Collecting { around, platform, guide: &read, typed, outcome: Outcome::default() };
    collecting.say(format!("guide: {}\nrecording to {} (set: {set})", read.purpose, path.display()));
    let mut wrong = None;
    for (number, step) in read.steps.iter().enumerate() {
        let done;
        (writer, done) = collecting.step(writer, step, number + 1);
        match done {
            Ok(()) => continue,
            Err(End::Stopped) => {
                let during = collecting.outcome.interrupted.as_deref().unwrap_or("a step");
                collecting.say(format!("\nstopped during {during}; finished steps are kept."));
            }
            Err(End::Wrong(why)) => wrong = Some(why),
        }
        break;
    }
    around.ignore_stops();
    let taken = writer.frame_count();
    writer.close().map_err(|problem| problem.to_string())?;
    if let Some(why) = wrong {
        return Err(why);
    }
    let outcome = &collecting.outcome;
    let lines = outcome.samples.iter().flat_map(|(step, frames)| frames.iter().map(move |frame| Object::new().with("frame", frame.as_str()).with("step", step.as_str())));
    let lines: String = lines.map(|line| Json::from(line).written() + "\n").collect();
    let samples = path.join("samples.jsonl");
    files.write(&samples, &files::as_text(&lines)).map_err(|error| files::said(&error, &samples))?;
    for (id, frames) in &outcome.samples {
        let Some(step) = read.steps.iter().find(|step| step.id == *id) else { continue };
        let frames: Vec<&str> = frames.iter().map(String::as_str).collect();
        labels::prefill(files, &path, &frames, &step.settings, DRAFTED_BY).map_err(|problem| problem.to_string())?;
    }
    if set != "none" {
        list(around, &name, set)?;
    }
    collecting.say(format!("\nsummary for {name}\nframes: {taken}\ncapture failures: {}", outcome.failures));
    for step in &read.steps {
        if let Some((id, frames)) = outcome.samples.iter().find(|(id, _)| *id == step.id) {
            collecting.say(format!("  {id}: {} samples", frames.len()));
        }
    }
    for (what, steps) in [("skipped", &outcome.skipped), ("redone", &outcome.redone)] {
        if !steps.is_empty() {
            collecting.say(format!("{what}: {}", steps.join(", ")));
        }
    }
    if set != "none" {
        collecting.say(format!("listed in collection.yaml under {set}"));
    }
    Ok(0)
}

pub fn run(given: &Given, around: &Around) -> Done {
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
    around.hear_stops();
    collect(around, &platform, Path::new(given.text("guide").unwrap_or_default()), given.text("name"), given.text("set"), &typed(around))
}
