//! The collector, asked one thing after the other, with stand-ins for what records and for the files' errors. Follows
//! `tools/answers_host_collecting.py`, which explains the steps.

use std::collections::VecDeque;
use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use files::{About, Files, Memory};
use host::collecting::tasks::Sort;
use host::collecting::{Clips, Hears, Kept, Local, Pictures, Readings, TaskCollector, Tools};
use host::core::{Reporting, locked};
use host::given::{CoreLog, Level, Line};
use host::plugins::Collector;
use types::{Json, Object};

const ROOT: &str = "/data";

/// The files in memory, of which `replace` can fail.
#[derive(Debug)]
struct Failing {
    files: Memory,
    faults: Mutex<VecDeque<String>>,
}

impl Files for Failing {
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        self.files.read(path)
    }
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.files.write(path, data)
    }
    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.files.write_new_private(path, data)
    }
    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.files.append(path, data)
    }
    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn files::Open>> {
        self.files.open(path, anew)
    }
    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()> {
        self.files.append_line(path, line)
    }
    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        let fault = locked(&self.faults).pop_front();
        match fault.as_deref() {
            Some("denied") => Err(ErrorKind::PermissionDenied.into()),
            Some("gone") => Err(ErrorKind::NotFound.into()),
            Some("exists") => Err(ErrorKind::AlreadyExists.into()),
            Some("no folder") => Err(ErrorKind::NotADirectory.into()),
            _ => self.files.replace(from, to),
        }
    }
    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.files.move_new(from, to)
    }
    fn remove(&self, path: &Path) -> io::Result<()> {
        self.files.remove(path)
    }
    fn make_folders(&self, path: &Path) -> io::Result<()> {
        self.files.make_folders(path)
    }
    fn make_folder(&self, path: &Path) -> io::Result<()> {
        self.files.make_folder(path)
    }
    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        self.files.remove_folder(path)
    }
    fn remove_all(&self, path: &Path) -> io::Result<()> {
        self.files.remove_all(path)
    }
    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        self.files.list(path)
    }
    fn sync(&self, path: &Path) -> io::Result<()> {
        self.files.sync(path)
    }
    fn about(&self, path: &Path) -> io::Result<About> {
        self.files.about(path)
    }
}

#[derive(Default)]
pub struct Lines(Mutex<Vec<Json>>);

impl Lines {
    /// What was said since it was last asked.
    pub fn taken(&self) -> Vec<Json> {
        std::mem::take(&mut *locked(&self.0))
    }
}

impl CoreLog for Lines {
    fn take(&self, line: Line) {
        let level = match line.level {
            Level::Debug => return,
            Level::Info => "INFO",
            Level::Warning => "WARNING",
            Level::Error => "ERROR",
            Level::Critical => "CRITICAL",
        };
        locked(&self.0).push(vec![Json::from(level), line.text.into()].into());
    }
}

struct Recorder {
    files: Arc<Failing>,
    step: Mutex<Json>,
    told: Mutex<Vec<Hears>>,
    asked: Mutex<Vec<Json>>,
}

fn recording(notes: &str, frames: i64) -> String {
    let header = Object::new().with("type", "header").with("format", 1).with("notes", notes);
    let frame = Object::new().with("type", "frame");
    std::iter::once(header).chain((0..frames).map(|_| frame.clone())).map(|one| Json::Object(one).written() + "\n").collect()
}

fn text<'a>(json: &'a Json, name: &str) -> Option<&'a str> {
    json.get(name).and_then(Json::text)
}

impl Recorder {
    fn begin(&self, path: &Path, notes: &str, told: Hears) -> Result<String, String> {
        let step = locked(&self.step).clone();
        if let Some(why) = text(&step, "raise") {
            return Err(why.to_owned());
        }
        if let Some(why) = text(&step, "refuse") {
            return Ok(why.to_owned());
        }
        let said = |error: io::Error| files::said(&error, path);
        self.files.make_folder(path).map_err(said)?;
        let frames = step.get("frames").and_then(Json::whole).unwrap_or(1);
        self.files.write(&path.join("recording.jsonl"), recording(notes, frames).as_bytes()).map_err(said)?;
        locked(&self.told).push(told.clone());
        if let Some([status, line]) = step.get("at_once").and_then(Json::list) {
            told(status.text().unwrap_or_default(), line.text().unwrap_or_default());
        }
        Ok(String::new())
    }

    fn note(&self, asked: Vec<Json>) {
        locked(&self.asked).push(Json::List(asked));
    }
}

impl Clips for Recorder {
    fn capture_to(&self, path: &Path, notes: &str, told: Hears) -> Result<String, String> {
        self.note(vec!["capture".into(), path.display().to_string().into(), notes.into()]);
        self.begin(path, notes, told)
    }

    fn record_to(&self, path: &Path, notes: &str, longest: f64, told: Hears) -> Result<String, String> {
        self.note(vec!["record".into(), path.display().to_string().into(), notes.into(), longest.into()]);
        self.begin(path, notes, told)
    }

    fn stop_recording(&self) -> Result<bool, String> {
        self.note(vec!["stop".into()]);
        let step = locked(&self.step);
        text(&step, "raise").map_or_else(|| Ok(step.get("stopped") == Some(&Json::Bool(true))), |why| Err(why.to_owned()))
    }

    fn pictures_from(&self) -> Option<String> {
        Some("mac".to_owned())
    }
}

/// The engine of the steps: whether it keeps a picture, and how old the newest one is.
struct Newest {
    kept: bool,
    age: Option<f64>,
    files: Arc<Failing>,
    recorder: Arc<Recorder>,
}

struct Picture {
    files: Arc<Failing>,
    broken: Option<String>,
}

impl Pictures for Newest {
    fn kept(&self) -> Option<Box<dyn Kept>> {
        let broken = text(&locked(&self.recorder.step), "broken").map(str::to_owned);
        self.kept.then(|| Box::new(Picture { files: self.files.clone(), broken }) as Box<dyn Kept>)
    }

    fn newest_age(&self) -> Option<f64> {
        self.age
    }
}

impl Kept for Picture {
    fn write(&self, folder: &Path, notes: &str) -> Result<(), String> {
        self.files.write(&folder.join("recording.jsonl"), recording(notes, 1).as_bytes()).map_err(|error| files::said(&error, folder))?;
        self.broken.clone().map_or(Ok(()), Err)
    }

    fn readings(&self, about: &str, _: Sort, readers: &[String], plugins: &[(String, Json)]) -> Readings {
        let plugins: Object = plugins.iter().cloned().collect();
        let dump = Object::new().with("about", about).with("readers", readers.to_vec()).with("plugins", plugins);
        Readings { text: spread(&dump.into(), 0) + "\n", counted: (3, readers.len()) }
    }
}

/// `json.dumps(value, ensure_ascii=False, indent=1)`
fn spread(value: &Json, depth: usize) -> String {
    let (inner, outer) = ("\n".to_owned() + &" ".repeat(depth + 1), "\n".to_owned() + &" ".repeat(depth));
    match value {
        Json::List(values) if !values.is_empty() => {
            let values: Vec<String> = values.iter().map(|value| spread(value, depth + 1)).collect();
            format!("[{inner}{}{outer}]", values.join(&format!(",{inner}")))
        }
        Json::Object(fields) if !fields.is_empty() => {
            let fields: Vec<String> = fields.iter().map(|(name, value)| format!("{}: {}", Json::from(name).written_in_letters(), spread(value, depth + 1))).collect();
            format!("{{{inner}{}{outer}}}", fields.join(&format!(",{inner}")))
        }
        other => other.written_in_letters(),
    }
}

/// Every path below the folder, as Python's `rglob("*")` finds them.
pub fn below(files: &dyn Files, folder: &Path) -> Vec<PathBuf> {
    let mut found = Vec::new();
    for path in files.list(folder).unwrap_or_default() {
        if files.is_folder(&path) {
            found.extend(below(files, &path));
        }
        found.push(path);
    }
    found
}

/// `2026-12-08T14:03:12-05:00` and later.
fn time_after(seconds: i64) -> Local {
    let (days, rest) = ((14 * 3600 + 3 * 60 + 12 + seconds) / 86400, (14 * 3600 + 3 * 60 + 12 + seconds) % 86400);
    let (day, hour, minute, second) = (8 + days, rest / 3600, rest / 60 % 60, rest % 60);
    Local { written: format!("2026-12-{day:02}T{hour:02}:{minute:02}:{second:02}-05:00"), stamp: format!("202612{day:02}-{hour:02}{minute:02}{second:02}") }
}

fn taken(from: &Mutex<Vec<Json>>) -> Json {
    Json::List(std::mem::take(&mut *locked(from)))
}

pub fn run(given: &Json) -> Result<Json, String> {
    let steps = given.get("steps").and_then(Json::list).ok_or("no steps")?;
    let top = PathBuf::from(ROOT);
    let files = Arc::new(Failing { files: Memory::new(|| 0.0), faults: Mutex::default() });
    let failed = |error: io::Error| format!("a step cannot be prepared: {error}");
    files.make_folders(&top).map_err(failed)?;
    let recorder = Arc::new(Recorder { files: files.clone(), step: Mutex::new(Json::Null), told: Mutex::default(), asked: Mutex::default() });
    let (lines, answers, waits, later) = (Arc::new(Lines::default()), Arc::new(Mutex::new(Vec::new())), Arc::new(Mutex::new(Vec::new())), Arc::new(Mutex::new(0)));
    let (waited, passed) = (waits.clone(), later.clone());
    let collector = TaskCollector::new(
        &top.join("tasks"),
        Tools {
            clips: recorder.clone(),
            files: files.clone(),
            log: lines.clone(),
            clock: Arc::new(|| 0.0),
            local: Arc::new(move || time_after(*locked(&passed))),
            pictures: Sort::Exact,
            alone: host::collecting::Alone::Assumed,
            pause: Arc::new(move |seconds| locked(&waited).push(Json::Fraction(seconds))),
        },
    );
    let mut written = 0;
    let mut outcome = Vec::new();
    for step in steps {
        *locked(&recorder.step) = step.clone();
        *locked(&files.faults) = step.get("faults").and_then(Json::list).unwrap_or_default().iter().filter_map(|fault| fault.text().map(str::to_owned)).collect();
        *locked(&later) += step.get("later").and_then(Json::whole).unwrap_or_default();
        for (name, content) in step.get("make").and_then(Json::object).into_iter().flat_map(Object::iter) {
            let path = top.join(name);
            match content.text() {
                None => files.make_folders(&path).map_err(failed)?,
                Some(content) => {
                    files.make_folders(path.parent().unwrap_or(&top)).map_err(failed)?;
                    files.write(&path, content.as_bytes()).map_err(failed)?;
                }
            }
        }
        if let Some(name) = text(step, "remove") {
            let path = top.join(name);
            if files.is_folder(&path) { files.remove_all(&path) } else { files.remove(&path) }.map_err(failed)?;
        }
        if let Some(engine) = step.get("engine") {
            let (kept, age) = (engine.get("kept") == Some(&Json::Bool(true)), engine.get("age").and_then(Json::number));
            collector.read_from(Arc::new(Newest { kept, age, files: files.clone(), recorder: recorder.clone() }));
        }
        if let Some(said) = step.get("plugins").and_then(Json::object).cloned() {
            collector.hear(Arc::new(move || said.iter().map(|(name, said)| (name.to_owned(), said.clone())).collect()));
        }
        if let Some([number, status, line]) = step.get("tell").and_then(Json::list) {
            let told = locked(&recorder.told).get(number.whole().unwrap_or_default() as usize).cloned();
            told.ok_or("nothing was begun that can be told of")?(status.text().unwrap_or_default(), line.text().unwrap_or_default());
        }
        if step.get("close").is_some() {
            collector.close();
        }
        if step.get("end").is_some() {
            collector.end();
        }
        if let Some(message) = step.get("ask") {
            let heard = answers.clone();
            collector.ask(message, Arc::new(move |answer| locked(&heard).push(answer)));
        }
        collector.join(20.0);
        let events = files.read(&top.join("tasks/events.jsonl")).ok().and_then(|data| String::from_utf8(data).ok()).unwrap_or_default();
        let events: Vec<&str> = events.lines().collect();
        let mut paths = below(files.as_ref(), &top);
        paths.sort();
        let named = |path: &Path| path.strip_prefix(&top).unwrap_or(path).display().to_string().replace(std::path::MAIN_SEPARATOR, "/"); // before they are sorted
        let mut names: Vec<String> = paths.iter().map(|path| named(path)).collect();
        names.sort();
        let small = paths.iter().filter(|path| (path.ends_with(".last") || path.ends_with("readings.json")) && files.is_file(path));
        let small: Object = small.map(|path| (named(path), Json::from(files::read_text(&files.read(path).unwrap_or_default()).unwrap_or_default()))).collect();
        let new = events.get(written..).unwrap_or_default().to_vec();
        written = events.len();
        let found = Object::new().with("answers", taken(&answers)).with("log", taken(&lines.0)).with("asked", taken(&recorder.asked)).with("events", new);
        outcome.push(found.with("waits", taken(&waits)).with("files", names).with("small", small).into());
    }
    without_numbers(&Json::List(outcome))
}

/// The numbers of errors differ from system to system, and in a browser.
pub fn without_numbers(outcome: &Json) -> Result<Json, String> {
    let written = outcome.written();
    let mut pieces = written.split("[Errno ");
    let mut found = pieces.next().unwrap_or_default().to_owned();
    for piece in pieces {
        found += "[Errno";
        found += piece.trim_start_matches(|letter: char| letter.is_ascii_digit());
    }
    Json::parse(&found)
}
