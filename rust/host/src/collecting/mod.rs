//! Collecting recordings and pictures for collection tasks, and reports of what LeafPeek failed to read, as the Development plugin asks
//! (docs/recordings.md, "Collection tasks" and "Reports"). Follows `leafpeek/host/collecting.py`.
//!
//! Only `leafpeek run` in development mode makes a collector, and the host passes it requests only from the Development plugin.

pub mod board;
mod discard;
mod joined;
mod report;
pub mod results;
pub mod tasks;

pub use joined::{Asked, OfEngine};

use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use board::{Board, Results};
use files::{Files, Hold};
use tasks::Sort;
use types::broke::caught;
use types::{Json, Object};

use crate::core::{Reporting, Reports, Signal, locked};
use crate::given::{Clock, Level, Log, Pause, say};
use crate::plugins::Collector;

/// Seconds that one recording of a task may last: about 3.75 GB, at about 375 MB a minute.
pub const LONGEST: f64 = 600.0;
/// The most results that a task may ask for.
pub const MOST_AMOUNT: i64 = 50;
const KINDS: [&str; 5] = ["capture", "record", "stop", "report", "discard"];
/// In a task's results folder: the results discarded from the panel, never counted.
pub const DISCARDED: &str = "discarded";
/// In a task's results folder: the highest number that a result of it has been given.
const LAST: &str = ".last";
/// In the tasks folder: a line for each result, and for each task that reaches its amount, for agents to watch.
pub const EVENTS: &str = "events.jsonl";
/// In the tasks folder: held by whoever collects into it, since two could give the same number to two results. It stays there when its holder ends, and holds nothing then.
pub const LOCK: &str = "collecting.lock";
const ANOTHER: &str = "Another LeafPeek collects into this folder. This one can once that one has ended: then turn this plugin off and on again.";
const NO_LOCKS: &str = "The disk with the data folder knows no locks, so LeafPeek cannot tell whether another one collects there too, and collects nothing.";
/// Letters of a result's text that its line keeps, so that a line is written whole.
const LONGEST_TEXT: usize = 300;
/// Beside `tasks/` in the data folder: a folder for each report, kept until an agent deletes it.
pub const REPORTS: &str = "reports";
/// Reports that may wait there; about 3.5 GB at most.
pub const MOST_REPORTS: usize = 100;
/// Seconds: a report needs a picture at most this old. `KEPT_FOR` in `leafpeek/engine/loop.py`.
pub const FRESH: f64 = 2.0;
const MOST_READERS: usize = 20;
/// Seconds before each further try at what a virus scanner or an indexer can hold up for a moment.
const WAITS: [f64; 4] = [0.1, 0.2, 0.4, 0.8];
const PART: &str = "host.collecting";

/// Hears how a picture or a recording went: "started", "saved" or "failed", and a line of text.
pub type Hears = Arc<dyn Fn(&str, &str) + Send + Sync>;
/// Hears each `collected` message.
pub type Answer = Arc<dyn Fn(Json) + Send + Sync>;

/// What saves pictures and recordings of a task: `leafpeek.frames.clips.Clips`. The first two give why it was refused, or "" when it began. An error is
/// for what Python would raise, in its words.
pub trait Clips: Send + Sync {
    fn capture_to(&self, path: &Path, notes: &str, told: Hears) -> Result<String, String>;
    fn record_to(&self, path: &Path, notes: &str, longest: f64, told: Hears) -> Result<String, String>;
    /// Ends a task's recording at the next picture. Whether one was running.
    fn stop_recording(&self) -> Result<bool, String>;
    /// "mac" or "windows": the computer that the pictures come from, when it is known.
    fn pictures_from(&self) -> Option<String>;
}

/// The newest picture that the engine read, with everything read from it: `leafpeek.engine.loop.KeptPicture`.
pub trait Kept: Send {
    /// Writes it as a recording of one picture into this folder, which is there and empty. The error is in Python's words.
    fn write(&self, folder: &Path, notes: &str) -> Result<(), String>;
    /// `pictures`: of which sort the picture is.
    fn readings(&self, about: &str, pictures: Sort, readers: &[String], plugins: &[(String, Json)]) -> Readings;
}

/// What a report says was read: `leafpeek.host.readings_file`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Readings {
    /// The content of `readings.json`: `json.dumps(dump, ensure_ascii=False, indent=1)` and an end of the line.
    pub text: String,
    /// How many values were read, and how many were not.
    pub counted: (usize, usize),
}

/// The engine whose newest picture a report saves.
pub trait Pictures: Send + Sync {
    /// None also when it is older than `FRESH`.
    fn kept(&self) -> Option<Box<dyn Kept>>;
    /// How many seconds ago the newest picture was taken, however old it is.
    fn newest_age(&self) -> Option<f64>;
}

/// The present time where the player lives.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Local {
    /// `2026-12-08T14:03:12-05:00`
    pub written: String,
    /// `20261208-140312`
    pub stamp: String,
}

/// Whether the collector makes sure that no other program collects into its folder.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Alone {
    /// It holds the folder's lock, and refuses what would write something without it.
    MadeSure,
    /// Only for comparisons and tests, whose folder nobody else knows.
    Assumed,
}

/// What a collector is handed.
#[derive(Clone)]
pub struct Tools {
    pub clips: Arc<dyn Clips>,
    pub files: Arc<dyn Files>,
    pub log: Log,
    pub clock: Clock,
    pub local: Arc<dyn Fn() -> Local + Send + Sync>,
    /// For the tries on a thread of its own; it truly waits.
    pub pause: Pause,
    /// Of which sort the pictures are.
    pub pictures: Sort,
    pub alone: Alone,
}

/// Work on a thread of its own, at most one of a kind; the signal is set when it ends.
type Work = Option<Arc<Signal>>;

#[derive(Default)]
struct Moving {
    /// Which pictures each task needs, as its last request said; None for either sort.
    needed: BTreeMap<String, Option<Sort>>,
    /// Each task's count of results when last seen, to write "complete" only once.
    counted: BTreeMap<String, usize>,
    /// A line could not be written, and none has been since: so the warning is given once.
    unwritten: bool,
    saving: Work,
    discarding: Work,
    /// LeafPeek is stopping: nothing starts that nobody would wait for.
    closing: bool,
    /// The task and the name of each picture or recording that was started and is not yet answered.
    writing: BTreeSet<(String, String)>,
    /// The task whose discard is between its checks and its answer: no result of it is started meanwhile.
    discarding_task: Option<String>,
}

/// Who still gets the message `tasks`, each one of their own. One thread makes them one after the other, so an older one never comes after a newer one.
#[derive(Default)]
struct Telling {
    waiting: VecDeque<Answer>,
    /// The thread is there, and looks at `waiting` before it ends.
    going: bool,
    work: Work,
}

/// Whether this one may collect into the folder.
enum Writer {
    /// Nobody has looked yet.
    Unknown,
    /// Yes, for as long as this is kept.
    Alone(#[allow(dead_code, reason = "it is held, and let go with this")] Hold),
    /// Why not.
    Not(String),
}

struct Inner {
    tools: Tools,
    folder: PathBuf,
    /// Worked out once, so that a change of the data folder while it runs cannot move results.
    reports: PathBuf,
    moving: Mutex<Moving>,
    pictures: Mutex<Option<Arc<dyn Pictures>>>,
    plugins_say: Mutex<Option<Reports>>,
    /// None: nobody is told of the tasks.
    board: Mutex<Option<Arc<Board>>>,
    telling: Mutex<Telling>,
    writer: Mutex<Writer>,
}

/// Does what a task asks, with the result's path in `folder / <task>` and the notes `task <task>`.
#[derive(Clone)]
pub struct TaskCollector(Arc<Inner>);

/// A result of a task, for its line in `events.jsonl`.
struct Outcome<'a> {
    task: &'a str,
    kind: &'a str,
    status: &'a str,
    name: &'a str,
    text: &'a str,
    amount: Option<i64>,
    /// The result once it is answered: it leaves those being written in the same hold of the lock that writes its line.
    written: Option<&'a (String, String)>,
}

/// At most `LONGEST_TEXT` letters. Follows `_cut`.
fn cut(text: &str) -> String {
    if text.chars().count() <= LONGEST_TEXT { text.to_owned() } else { text.chars().take(LONGEST_TEXT - 1).chain(['…']).collect() }
}

/// What was asked, if it is a text, also one with half a letter; else an empty one.
fn if_text(asked: Option<&Json>) -> Json {
    asked.filter(|asked| matches!(asked, Json::Text(_) | Json::HalfLetter(_))).cloned().unwrap_or_else(|| "".into())
}

/// What was asked, as Python writes it into a line of the log.
fn shown(asked: Option<&Json>) -> String {
    match asked {
        Some(Json::Text(text)) => text.clone(),
        other => other.map_or_else(|| "None".to_owned(), Json::repr),
    }
}

fn answered(task: impl Into<Json>, kind: impl Into<Json>, status: &str, name: impl Into<Json>, text: &str) -> Json {
    let found = Object::new().with("type", "collected").with("task", task).with("kind", kind).with("status", status);
    found.with("name", name).with("text", text).into()
}

/// Python's `int(text)` for a small file that LeafPeek wrote itself, with 0 for a number below it; the error in its words.
fn whole(text: &str) -> Result<u128, String> {
    let below = text.starts_with('-');
    let digits = text.strip_prefix(['+', '-']).unwrap_or(text);
    let fits = digits.split('_').all(|part| !part.is_empty() && part.bytes().all(|digit| digit.is_ascii_digit()));
    let found = fits.then(|| digits.replace('_', "").parse().ok()).flatten();
    found.map(|number| if below { 0 } else { number }).ok_or_else(|| format!("invalid literal for int() with base 10: {}", python::json::repr_text(text)))
}

fn alive(work: &Work) -> bool {
    work.as_ref().is_some_and(|ended| !ended.is_set())
}

/// Runs work on a thread of its own. The signal is set when it ends, also when it breaks down.
fn in_background(name: &str, work: impl FnOnce() + Send + 'static) -> io::Result<Arc<Signal>> {
    struct Ends(Arc<Signal>);
    impl Drop for Ends {
        fn drop(&mut self) {
            self.0.set();
        }
    }
    #[cfg(test)]
    if tests::NO_THREADS.get() {
        return Err(io::Error::other("can't start new thread"));
    }
    let ended = Arc::new(Signal::default());
    let ends = Ends(ended.clone());
    std::thread::Builder::new().name(name.to_owned()).spawn(move || {
        let _ends = ends;
        work();
    })?;
    Ok(ended)
}

impl TaskCollector {
    /// `folder` is `<data folder>/tasks`.
    pub fn new(folder: &Path, tools: Tools) -> Self {
        let reports = folder.parent().unwrap_or(folder).join(REPORTS);
        let (folder, moving) = (folder.to_path_buf(), Mutex::default());
        Self(Arc::new(Inner {
            tools,
            folder,
            reports,
            moving,
            pictures: Mutex::default(),
            plugins_say: Mutex::default(),
            board: Mutex::default(),
            telling: Mutex::default(),
            writer: Mutex::new(Writer::Unknown),
        }))
    }

    /// The engine whose newest picture reports save.
    pub fn read_from(&self, pictures: Arc<dyn Pictures>) {
        *locked(&self.0.pictures) = Some(pictures);
    }

    /// The folder of the task files. From now on the message `tasks` comes to who asks for it, and after every `collected` but a stop's.
    pub fn tell_of(&self, task_files: PathBuf) {
        *locked(&self.0.board) = Some(Arc::new(Board::new(self.0.tools.files.clone(), task_files, self.0.tools.pictures)));
    }

    /// `<task>-<n>`, `n` one more than the largest of the highest number kept in `.last`, the highest result there and the highest in its
    /// `discarded/`: so the number of a deleted or discarded result is never used again.
    pub fn next_name(&self, task: &str) -> String {
        let folder = self.0.folder.join(task);
        let highest = |folder: &Path| results::numbered(self.0.files(), folder, task, false).last_key_value().map_or(0, |(number, _)| *number);
        let number = self.0.last(task).max(highest(&folder)).max(highest(&folder.join(DISCARDED)));
        format!("{task}-{}", number.saturating_add(1))
    }

    /// Does what the message (a `collect`) asks, and calls `answer` with each `collected`.
    pub fn ask(&self, message: &Json, answer: Answer) {
        let inner = &self.0;
        let (kind, tells) = (message.get("kind").and_then(Json::text), locked(&inner.board).is_some());
        if tells && kind == Some("tasks") {
            inner.look_for_others(true);
            return inner.tell_tasks(answer);
        }
        // What the plugin numbered its request with stands in every answer to it, so that an answer ends no other request's wait
        let (number, own) = (message.get("number").and_then(Json::whole), inner.clone());
        let tells = tells && kind != Some("stop"); // it changes nothing on the disk: what it ended gives an answer of its own
        let answer: Answer = Arc::new(move |collected| {
            answer(match (collected, number) {
                (Json::Object(collected), Some(number)) => collected.with("number", number).into(),
                (collected, _) => collected,
            });
            if tells {
                own.tell_tasks(answer.clone());
            }
        });
        let text = |name| message.get(name).and_then(Json::text).unwrap_or_default();
        let (kind, task, asked_task) = (text("kind"), text("task"), if_text(message.get("task")));
        if !KINDS.contains(&kind) {
            return answer(answered(asked_task, if_text(message.get("kind")), "refused", "", &format!("kind must be one of {}", KINDS.join(", "))));
        }
        // Nothing is written then, not even a line of the events: that is for who holds the folder
        if kind != "stop"
            && let Some(why) = inner.look_for_others(false)
        {
            return answer(answered(asked_task, kind, "refused", if_text(message.get("name")), &why));
        }
        if kind == "report" {
            return self.save_miss(message, answer); // it names no task, so the checks below do not apply
        }
        if kind == "stop" {
            // It names no task: there is one recording at most, and the plugin sends it when it starts, to end one left by a run of it that crashed
            return match inner.tools.clips.stop_recording() {
                Ok(true) => {} // the recording's own `saved` follows
                Ok(false) => answer(answered(asked_task, kind, "refused", "", "nothing is being recorded")),
                Err(why) => {
                    inner.say(Level::Error, format!("the request of the collection task {} could not be done", shown(message.get("task"))));
                    answer(answered(asked_task, kind, "failed", "", &format!("it could not be done: {why}")));
                }
            };
        }
        let discards = kind == "discard";
        let name = if discards { if_text(message.get("name")) } else { "".into() };
        if !results::is_task(task) {
            return answer(answered(asked_task, kind, "refused", name, "a task's id must be lowercase letters, digits and -, at most 60"));
        }
        let needed = match message.get("pictures").map(|pictures| pictures.text().unwrap_or_default()) {
            None => Ok(Some(Sort::Exact)),
            Some("any") => Ok(None),
            Some(word) => Sort::of(word).map(Some).ok_or("pictures must be exact, browser or any"),
        };
        if let Ok(needed) = needed {
            let mut moving = locked(&inner.moving);
            if moving.needed.insert(task.to_owned(), needed).is_some_and(|before| before != needed) {
                moving.counted.remove(task); // the task file was changed since, so the count of before is of something else
            }
        }
        let refuse = |amount: Option<i64>, text: &str| {
            if discards {
                inner.discard_line(task, "refused", &name, text, amount);
            } else {
                inner.note(&Outcome { task, kind, status: "refused", name: "", text, amount, written: None });
            }
            answer(answered(task, kind, "refused", name.clone(), text));
        };
        let Some(amount) = message.get("amount").and_then(Json::whole).filter(|amount| (1..=MOST_AMOUNT).contains(amount)) else {
            return refuse(None, &format!("amount must be a whole number from 1 to {MOST_AMOUNT}"));
        };
        if let Err(why) = needed {
            return refuse(Some(amount), why);
        }
        let seconds = message.get("seconds").and_then(Json::number).filter(|seconds| (1.0..=LONGEST).contains(seconds));
        if kind == "record" && seconds.is_none() {
            return refuse(Some(amount), &format!("seconds must be a number from 1 to {LONGEST}"));
        }
        if discards { self.start_discard(task, message.get("name"), amount, &answer) } else { self.start(task, kind, amount, seconds.unwrap_or_default(), &answer) }
    }

    /// Starts a picture or a recording of a task.
    fn start(&self, task: &str, kind: &str, amount: i64, seconds: f64, answer: &Answer) {
        let inner = &self.0;
        inner.count_before(task); // before this request's result, the first time the task is asked for since LeafPeek started
        let name = self.next_name(task);
        let written = {
            // So that it cannot be discarded while it is written, and none is started while its task is discarded
            let mut moving = locked(&inner.moving);
            let written = (moving.discarding_task.as_deref() != Some(task)).then(|| (task.to_owned(), name.clone()));
            moving.writing.extend(written.clone());
            written
        };
        let discarded_now = written.is_none();
        let tell = {
            let (inner, answer, task, kind) = (inner.clone(), answer.clone(), task.to_owned(), kind.to_owned());
            move |status: &str, name: &str, text: &str| {
                if matches!(status, "saved" | "failed" | "refused") {
                    inner.note(&Outcome { task: &task, kind: &kind, status, name, text, amount: Some(amount), written: written.as_ref() });
                }
                answer(answered(task.as_str(), kind.as_str(), status, name, text));
            }
        };
        if discarded_now {
            return tell("refused", "", &format!("a discard of {task} is being done; try again when it ends"));
        }
        // The number is kept before the result is started, so that it is never used again, even if LeafPeek stops part way
        let broken = |tell: &dyn Fn(&str, &str, &str), why: &str| {
            inner.say(Level::Error, format!("the request of the collection task {task} could not be done"));
            tell("failed", &name, &format!("it could not be done: {why}"));
        };
        let undo = match inner.keep(task, &name) {
            Ok(undo) => undo,
            Err(why) => return broken(&tell, &why),
        };
        let (path, notes) = (inner.folder.join(task).join(&name), inner.tools.pictures.noted(&format!("task {task}")));
        let tell = Arc::new(tell);
        let told: Hears = {
            let (tell, name) = (tell.clone(), name.clone());
            Arc::new(move |status, text| tell(status, &name, text))
        };
        let clips = &inner.tools.clips;
        let refused = if kind == "capture" { clips.capture_to(&path, &notes, told) } else { clips.record_to(&path, &notes, seconds, told) };
        match refused {
            Err(why) => broken(&*tell, &why),
            Ok(refused) if !refused.is_empty() => {
                inner.put_back(task, undo); // a refusal leaves nothing behind
                tell("refused", "", &refused);
            }
            Ok(_) => {}
        }
    }
}

/// What a refused request has to put back: the content of `.last` before, or the folders that were made for it, the innermost first.
enum Undo {
    Last(Vec<u8>),
    Folders(Vec<PathBuf>),
}

impl Inner {
    /// Why nothing may be collected into the folder; None when it is this one's. `again`: looks again when it was another's, as at each start of the plugin.
    fn look_for_others(&self, again: bool) -> Option<String> {
        if self.tools.alone == Alone::Assumed {
            return None;
        }
        let mut writer = locked(&self.writer);
        if matches!(*writer, Writer::Unknown) || again && matches!(*writer, Writer::Not(_)) {
            *writer = self.hold();
        }
        match &*writer {
            Writer::Not(why) => Some(why.clone()),
            _ => None,
        }
    }

    fn hold(&self) -> Writer {
        let (files, lock) = (self.files(), self.folder.join(LOCK));
        let held = files.make_folders(&self.folder).and_then(|()| match files.hold(&lock, true) {
            Err(error) if files::meant(&error) == io::ErrorKind::AlreadyExists => files.hold(&lock, false),
            held => held,
        });
        match held {
            Ok(held) => Writer::Alone(held),
            Err(error) if error.kind() == io::ErrorKind::WouldBlock => Writer::Not(ANOTHER.to_owned()),
            Err(error) if files::knows_no_locks(&error) => Writer::Not(NO_LOCKS.to_owned()),
            Err(error) => Writer::Not(format!("LeafPeek could not make sure that it alone collects here: {}", files::said(&error, &lock))),
        }
    }

    /// Sends the message `tasks`, made from the disk after this call, on a thread of its own: it reads many small files.
    fn tell_tasks(self: &Arc<Self>, answer: Answer) {
        let mut telling = locked(&self.telling);
        telling.waiting.push_back(answer);
        if telling.going {
            return;
        }
        let own = self.clone();
        match in_background("leafpeek tasks", move || own.tell_all()) {
            Ok(work) => (telling.going, telling.work) = (true, Some(work)),
            Err(error) => {
                telling.waiting.clear();
                self.say(Level::Error, format!("the collection tasks could not be read: {error}"));
            }
        }
    }

    fn tell_all(&self) {
        loop {
            let answer = {
                let mut telling = locked(&self.telling);
                let next = telling.waiting.pop_front();
                telling.going = next.is_some();
                next
            };
            let (Some(answer), Some(board)) = (answer, locked(&self.board).clone()) else { return };
            let made = caught(|| {
                let (written, why) = (|| locked(&self.moving).writing.clone(), self.look_for_others(false).unwrap_or_default());
                answer(board.message(Some(&Results { folder: &self.folder, written: &written }), &why));
            });
            if let Err(why) = made {
                self.say(Level::Error, format!("the collection tasks could not be read: {why}"));
            }
        }
    }

    fn say(&self, level: Level, text: impl Into<String>) {
        say(&self.tools.log, level, PART, text);
    }

    fn files(&self) -> &dyn Files {
        self.tools.files.as_ref()
    }

    /// A folder's path for a line, or "" when it is not there.
    fn if_there(&self, folder: &Path) -> String {
        if self.files().is_folder(folder) { folder.display().to_string() } else { String::new() }
    }

    fn count(&self, moving: &Moving, task: &str) -> usize {
        results::count(self.files(), &self.folder, task, moving.needed.get(task).copied().unwrap_or(Some(Sort::Exact)))
    }

    fn count_before(&self, task: &str) {
        let mut moving = locked(&self.moving);
        if !moving.counted.contains_key(task) {
            let found = self.count(&moving, task);
            moving.counted.insert(task.to_owned(), found);
        }
    }

    /// Adds one line to the events file, in one write, so that it is on the disk when the plugin is answered. A failure is logged once, and the
    /// recording goes on. Called while `moving` is held.
    fn line(&self, moving: &mut Moving, fields: Object) {
        let mut line = Object::new().with("time", (self.tools.local)().written);
        line.update(fields);
        let line = files::as_text(&format!("{}\n", Json::Object(line).written()));
        let events = self.folder.join(EVENTS);
        // The folder first: a refusal may come before any result exists
        let written = match self.files().make_folders(&self.folder) {
            Ok(()) => self.files().append(&events, &line).map_err(|error| files::said(&error, &events)),
            Err(error) => Err(files::said(&error, &self.folder)),
        };
        if let Err(why) = &written
            && !moving.unwritten
        {
            self.say(Level::Warning, format!("the task events file {} could not be written: {why}", events.display()));
        }
        moving.unwritten = written.is_err();
    }

    /// Writes a result's line, and a "complete" line after it when this result took the task's count from below its amount to the amount or more.
    fn note(&self, outcome: &Outcome) {
        let Outcome { task, kind, status, name, text, amount, written } = *outcome;
        let mut moving = locked(&self.moving);
        if let Some(written) = written {
            moving.writing.remove(written);
        }
        let found = self.count(&moving, task);
        let after = found as i64;
        let folder = if name.is_empty() { String::new() } else { self.if_there(&self.folder.join(task).join(name)) };
        let fields = Object::new().with("event", "result").with("task", task).with("kind", kind).with("status", status).with("name", name);
        self.line(&mut moving, fields.with("folder", folder).with("text", cut(text)).with("count", after).with("amount", amount).with("pictures", self.tools.pictures.word()));
        if !matches!(status, "saved" | "failed") {
            return;
        }
        let before = moving.counted.insert(task.to_owned(), found).unwrap_or(found) as i64;
        if let Some(amount) = amount.filter(|amount| before < *amount && *amount <= after) {
            let folder = self.folder.join(task).display().to_string();
            let fields = Object::new().with("event", "complete").with("task", task).with("folder", folder);
            self.line(&mut moving, fields.with("count", after).with("amount", amount));
        }
    }

    /// The highest number used, kept in the task's results folder; 0 when there is none, or it cannot be read.
    fn last(&self, task: &str) -> u128 {
        let path = self.folder.join(task).join(LAST);
        let found = match self.files().read(&path) {
            Err(error) if files::meant(&error) == io::ErrorKind::NotFound => return 0,
            Err(error) => Err(files::said(&error, &path)),
            Ok(data) => files::read_text(&data).and_then(|text| whole(text.trim())),
        };
        found.unwrap_or_else(|why| {
            let what = format!("the highest number used for the collection task {task} could not be read ({why}); the results there are used instead");
            self.say(Level::Warning, what);
            0
        })
    }

    /// Writes the number of `name` to `.last` before the result is started, and makes the task's folder if need be. Gives what puts it back.
    fn keep(&self, task: &str, name: &str) -> Result<Undo, String> {
        let (folder, files) = (self.folder.join(task), self.files());
        let last = folder.join(LAST);
        let made = [&folder, &self.folder].into_iter().filter(|folder| !files.is_folder(folder)).cloned().collect();
        let before = files.read(&last).ok().map(|data| files::read_text(&data)).transpose()?;
        files.make_folders(&folder).map_err(|error| files::said(&error, &folder))?;
        let number = name.rsplit('-').next().unwrap_or_default();
        files.write(&last, &files::as_text(&format!("{number}\n"))).map_err(|error| files::said(&error, &last))?;
        Ok(before.map_or(Undo::Folders(made), |text| Undo::Last(files::as_text(&text))))
    }

    fn put_back(&self, task: &str, undo: Undo) {
        let (folder, files) = (self.folder.join(task), self.files());
        let last = folder.join(LAST);
        let done = match undo {
            Undo::Last(before) => files.write(&last, &before).map_err(|error| files::said(&error, &last)),
            Undo::Folders(made) => match files.remove(&last) {
                Err(error) if files::meant(&error) != io::ErrorKind::NotFound => Err(files::said(&error, &last)),
                // A folder is empty unless something else wrote there meanwhile, in which case it stays
                _ => made.iter().try_for_each(|made| files.remove_folder(made).map_err(|error| files::said(&error, made))),
            },
        };
        if let Err(why) = done {
            let folder = folder.display();
            self.say(Level::Warning, format!("after a refused request of the collection task {task}, {folder} could not be put back: {why}"));
        }
    }
}

impl Collector for TaskCollector {
    fn ask(&self, message: &Json, answer: Answer) {
        Self::ask(self, message, answer);
    }

    fn folder(&self) -> PathBuf {
        self.0.folder.clone()
    }

    fn pictures_from(&self) -> Option<String> {
        self.0.tools.clips.pictures_from()
    }

    /// As when the Development plugin ends: it alone starts recordings. A report that is being saved is not waited for.
    fn end(&self) {
        match self.0.tools.clips.stop_recording() {
            Ok(true) => self.0.say(Level::Info, "the Development plugin ended, so its task recording was stopped"),
            Ok(false) => {}
            Err(_) => self.0.say(Level::Error, "the task recording could not be stopped when the Development plugin ended"),
        }
    }
}

impl Reporting for TaskCollector {
    fn hear(&self, reports: Reports) {
        *locked(&self.0.plugins_say) = Some(reports);
    }

    fn close(&self) {
        locked(&self.0.moving).closing = true;
    }

    /// Waits at most so many seconds in all, for a report and for a discard. It cannot stop them.
    fn join(&self, seconds: f64) {
        let until = (self.0.tools.clock)() + seconds;
        let works = {
            let moving = locked(&self.0.moving);
            [moving.saving.clone(), moving.discarding.clone()]
        };
        for work in works.into_iter().flatten() {
            work.wait(until - (self.0.tools.clock)());
        }
        let telling = locked(&self.0.telling).work.clone(); // after the others, each of which may have asked for one more
        if let Some(work) = telling {
            work.wait(until - (self.0.tools.clock)());
        }
    }
}

#[cfg(test)]
mod tests {
    use std::cell::Cell;

    use files::{AsWindows, Refusal};

    use super::*;
    use crate::given::{CoreLog, Line};

    thread_local! {
        /// The system refuses every new thread that is asked for on this one.
        pub(super) static NO_THREADS: Cell<bool> = const { Cell::new(false) };
    }

    struct Nothing;

    impl CoreLog for Nothing {
        fn take(&self, _: Line) {}
    }

    impl Clips for Nothing {
        fn capture_to(&self, _: &Path, _: &str, _: Hears) -> Result<String, String> {
            Ok(String::new())
        }
        fn record_to(&self, _: &Path, _: &str, _: f64, _: Hears) -> Result<String, String> {
            Ok(String::new())
        }
        fn stop_recording(&self) -> Result<bool, String> {
            Ok(false)
        }
        fn pictures_from(&self) -> Option<String> {
            None
        }
    }

    impl Kept for Nothing {
        fn write(&self, _: &Path, _: &str) -> Result<(), String> {
            Ok(())
        }
        fn readings(&self, _: &str, _: Sort, _: &[String], _: &[(String, Json)]) -> Readings {
            Readings { text: "{}\n".to_owned(), counted: (0, 0) }
        }
    }

    impl Pictures for Nothing {
        fn kept(&self) -> Option<Box<dyn Kept>> {
            Some(Box::new(Nothing))
        }
        fn newest_age(&self) -> Option<f64> {
            Some(0.1)
        }
    }

    const REPORT: &str = "/data/reports/report-unread-20261208-140312";

    /// A collector on a disk as of Windows. `held`: another program holds a file in the report's folder.
    fn collector(files: &AsWindows, held: bool) -> TaskCollector {
        let local = Arc::new(|| Local { written: String::new(), stamp: "20261208-140312".to_owned() });
        if held {
            files.refuse(&Path::new(REPORT).join("scanned"), Some(Refusal::Held));
        }
        let tools = Tools {
            clips: Arc::new(Nothing),
            files: Arc::new(files.clone()),
            log: Arc::new(Nothing),
            clock: Arc::new(|| 0.0),
            local,
            pause: Arc::new(|_| ()),
            pictures: Sort::Exact,
            alone: Alone::Assumed,
        };
        let collector = TaskCollector::new(Path::new("/data/tasks"), tools);
        collector.read_from(Arc::new(Nothing));
        collector
    }

    /// The answer to a request, and the last line of the events file.
    fn asked(collector: &TaskCollector, files: &AsWindows, message: Object) -> Result<(Json, Json), String> {
        let answers: Arc<Mutex<Vec<Json>>> = Arc::default();
        let heard = answers.clone();
        collector.ask(&message.with("type", "collect").into(), Arc::new(move |answer| locked(&heard).push(answer)));
        collector.join(30.0);
        let events = files.read(Path::new("/data/tasks/events.jsonl")).map_err(|error| error.to_string())?;
        let last = String::from_utf8_lossy(&events).lines().last().map(Json::parse).ok_or("no line")??;
        let answer = locked(&answers).pop().ok_or("no answer")?;
        Ok((answer, last))
    }

    fn text<'a>(json: &'a Json, name: &str) -> &'a str {
        json.get(name).and_then(Json::text).unwrap_or_default()
    }

    #[test]
    fn a_thread_that_cannot_start_fails_the_report_and_removes_its_folder() -> Result<(), String> {
        let files = AsWindows::new(|| 0.0);
        let collector = collector(&files, false);
        let report = || Object::new().with("kind", "report").with("about", "unread").with("readers", Vec::<Json>::new());
        NO_THREADS.set(true);
        let (answer, line) = asked(&collector, &files, report())?;
        assert_eq!((text(&answer, "status"), text(&answer, "text")), ("failed", "report-unread-20261208-140312 could not be saved: can't start new thread"));
        assert!(!files.exists(Path::new(REPORT)));
        assert_eq!((text(&line, "status"), text(&line, "name"), text(&line, "folder")), ("failed", "report-unread-20261208-140312", ""));
        NO_THREADS.set(false);
        assert_eq!(text(&asked(&collector, &files, report())?.0, "status"), "saved", "it is not taken for one that is still being saved");
        Ok(())
    }

    #[test]
    fn a_thread_that_cannot_start_names_a_folder_it_could_not_remove() -> Result<(), String> {
        let files = AsWindows::new(|| 0.0);
        let collector = collector(&files, true);
        NO_THREADS.set(true);
        let (answer, line) = asked(&collector, &files, Object::new().with("kind", "report").with("about", "unread").with("readers", Vec::<Json>::new()))?;
        let folder = text(&line, "folder").replace(std::path::MAIN_SEPARATOR, "/"); // on Windows its own mark stands between folders
        assert_eq!((text(&answer, "status"), text(&line, "status"), folder.as_str()), ("failed", "failed", REPORT));
        Ok(())
    }

    #[test]
    fn a_thread_that_cannot_start_fails_the_discard_and_the_next_one_is_done() -> Result<(), String> {
        let files = AsWindows::new(|| 0.0);
        let collector = collector(&files, false);
        files.make_folders(Path::new("/data/tasks/shops/shops-1")).map_err(|error| error.to_string())?;
        let discard = || Object::new().with("kind", "discard").with("task", "shops").with("name", "shops-1").with("amount", 2);
        NO_THREADS.set(true);
        let (answer, line) = asked(&collector, &files, discard())?;
        assert_eq!((text(&answer, "status"), text(&answer, "text")), ("failed", "the discard could not be started: OSError"));
        assert_eq!((text(&line, "event"), text(&line, "status")), ("discard", "failed"));
        NO_THREADS.set(false);
        let (answer, _) = asked(&collector, &files, discard())?;
        assert_eq!(text(&answer, "status"), "discarded", "{answer:?}");
        Ok(())
    }
}
