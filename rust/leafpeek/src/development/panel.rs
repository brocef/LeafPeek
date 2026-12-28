//! The panel: one task at a time, how far each has got, and what was asked of the host and is not yet answered. Follows the class `Panel` in
//! `leafpeek/devtools/development/tasks.py`.

use std::cmp::Reverse;
use std::collections::{BTreeMap, HashSet};
use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::Files;
use frames::recording::read_entries;
use host::collecting::LONGEST;
use host::collecting::results::{count, newest, without_task_file};
use plugin::{Button, Piece, Row};
use types::{Json, Object};

use super::menu::{Menu, whole_seconds};
use super::tasks::{Answers, Computer, Kind, Task, read_all, steps};
use crate::events::general;

/// Seconds for which the last answer is shown.
const SHOWN: f64 = 10.0;
/// Seconds after which the task files are read again, on the clock of the states.
const AGAIN: f64 = 10.0;
/// How long each answer of the host is waited for, on the clock of the states, before the panel gives up: a capture's, a recording's `started`, at least this
/// long after a recording's longest time its `saved`, and a discard's.
const CAPTURE_WAIT: f64 = 30.0;
const START_WAIT: f64 = 30.0;
const RECORDING_MARGIN: f64 = 120.0;
const DISCARD_WAIT: f64 = 60.0;
/// How each red line of giving up begins.
const NO_ANSWER: &str = "No answer from LeafPeek";

/// What the panel's buttons do.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Action {
    Previous,
    Next,
    Start,
    Stop,
    Capture,
    /// Ends a capture's countdown.
    Cancel,
    AskDiscard,
    Discard,
    Keep,
    // The Report menu's
    Report,
    Unrecognized,
    Hover,
    /// The number of a kind of report.
    Kind(usize),
    Back,
    CancelReport,
}

/// The recording that was asked for, until its answer.
struct Recording {
    task: String,
    /// Once the host said that it started: when, and the name of its result. Only an answer with this name ends it, since a recording given up on can still be
    /// saved after the next one of the same task has started.
    started: Option<(f64, Option<Json>)>,
    /// When it is given up.
    until: f64,
}

struct Shown {
    text: String,
    tone: &'static str,
    at: f64,
}

pub struct Panel {
    files: Arc<dyn Files>,
    /// The folder of the task files.
    folder: PathBuf,
    /// None: LeafPeek does not let this plugin collect.
    results: Option<PathBuf>,
    from: Option<Computer>,
    /// There is no folder of task files.
    missing: bool,
    /// Those listed: Previous and Next move among them.
    tasks: Vec<Task>,
    /// What is wrong with the other task files.
    problems: Vec<String>,
    /// How many tasks are not listed, by the computer that they are for.
    hidden: Vec<(Computer, usize)>,
    counts: BTreeMap<String, usize>,
    /// Each task's newest result, which Discard Last offers.
    last: BTreeMap<String, String>,
    /// Folders of results without a task file.
    leftovers: usize,
    index: usize,
    /// The time of the newest state, on the clock that the buttons use.
    now: f64,
    /// When the task files were last read; None before the first state.
    read_at: Option<f64>,
    /// When the capture that is counted down is taken.
    due: Option<f64>,
    recording: Option<Recording>,
    /// The recordings that were given up after their `started`: a late answer with one of these names never ends the wait of a later one.
    given_up: HashSet<String>,
    answer: Option<Shown>,
    /// For each task, when each capture not yet answered was asked for, the oldest first.
    capturing: Vec<(String, Vec<f64>)>,
    /// The result that Discard Last would discard, and what it holds.
    confirming: Option<(String, String)>,
    /// The result asked to be discarded, and when that is given up.
    discarding: Option<(String, f64)>,
    menu: Menu,
    /// What the host is to be asked.
    asks: Vec<Object>,
}

fn s(count: usize) -> &'static str {
    if count == 1 { "" } else { "s" }
}

fn line(parts: Vec<Piece<Action>>) -> Row<Action> {
    Row::new(parts).tone("neutral").wrap()
}

fn said(text: impl Into<String>) -> Row<Action> {
    line(vec![Piece::Text(text.into())])
}

fn button(text: &str, action: Action) -> Piece<Action> {
    Button::new(text, action).into()
}

fn minutes(seconds: f64) -> String {
    let seconds = (seconds as i64).max(0);
    format!("{}:{:02}", seconds / 60, seconds % 60)
}

/// What the question before a discard says of a result: its pictures, and a recording's length.
fn about_result(files: &dyn Files, path: &Path) -> String {
    let (mut pictures, mut last) = (0, 0.0);
    for entry in read_entries(files, path) {
        let Ok(entry) = entry else { return "(cannot be read)".to_owned() }; // not a recording, or a damaged one
        let kind = entry.get("type").and_then(Json::text);
        pictures += usize::from(kind == Some("frame"));
        if kind != Some("header")
            && let Some(time) = entry.get("t")
        {
            let Some(time) = time.number() else { return "(cannot be read)".to_owned() };
            last = time;
        }
    }
    if pictures <= 1 { format!("({pictures} picture{})", s(pictures)) } else { format!("({}, {pictures} pictures)", minutes(last)) }
}

impl Panel {
    pub fn new(files: Arc<dyn Files>, folder: &Path, results: Option<PathBuf>, pictures_from: Option<&str>) -> Self {
        let mut panel = Self {
            files,
            folder: folder.to_path_buf(),
            results,
            from: pictures_from.and_then(Computer::of),
            missing: false,
            problems: Vec::new(),
            hidden: Vec::new(),
            counts: BTreeMap::new(),
            last: BTreeMap::new(),
            leftovers: 0,
            index: 0,
            now: 0.0,
            read_at: None,
            due: None,
            recording: None,
            given_up: HashSet::new(),
            answer: None,
            capturing: Vec::new(),
            confirming: None,
            discarding: None,
            menu: Menu::new(),
            asks: Vec::new(),
            tasks: Vec::new(),
        };
        panel.read_tasks();
        panel
    }

    /// Reads the task files. The panel stays on its task while that is there, and else goes to the first that is not finished.
    fn read_tasks(&mut self) {
        let before = self.task().cloned();
        let shown = before.as_ref().map(|task| task.id.clone());
        self.missing = !self.files.is_folder(&self.folder);
        let (every, problems) = if self.missing { Default::default() } else { read_all(&*self.files, &self.folder) };
        let mut every = every;
        // Its file may be half written, or the list of words away for a moment. A press must not collect for another task than the one that was shown
        let kept = before.filter(|task| !every.iter().any(|one| one.id == task.id) && self.files.is_file(&self.folder.join(format!("{}.yaml", task.id))));
        if let Some(task) = kept {
            let at = every.partition_point(|one| one.id < task.id);
            every.insert(at, task);
        }
        let (mut tasks, others): (Vec<_>, Vec<_>) = every.into_iter().partition(|task| self.from.is_none() || task.platform.is_none() || task.platform == self.from);
        let hidden = Computer::BOTH.map(|computer| (computer, others.iter().filter(|task| task.platform == Some(computer)).count()));
        // The one that does for most of the others comes first; those that do for equally many stay in the order of their names
        let every = tasks.clone();
        tasks.sort_by_cached_key(|task| {
            let answers: Vec<_> = every.iter().map(|other| task.answers(other)).collect();
            let surely = answers.iter().filter(|answer| **answer == Answers::Yes).count();
            Reverse((surely, answers.iter().filter(|answer| matches!(answer, Answers::With(_))).count()))
        });
        let leftovers = self.results.as_deref().filter(|_| !self.missing).and_then(|results| without_task_file(&*self.files, results, &self.folder).ok());
        (self.problems, self.hidden, self.tasks) = (problems, hidden.into_iter().filter(|(_, count)| *count > 0).collect(), tasks);
        self.leftovers = leftovers.map_or(0, |found| found.len());
        let ids: Vec<String> = self.tasks.iter().map(|task| task.id.clone()).collect();
        // Those known are counted when an answer of the host says that something changed
        self.counts.retain(|id, _| ids.contains(id));
        self.last.retain(|id, _| ids.contains(id));
        ids.iter().filter(|id| !self.counts.contains_key(*id)).cloned().collect::<Vec<_>>().iter().for_each(|id| self.recount(id));
        let same = self.tasks.iter().position(|task| Some(&task.id) == shown.as_ref());
        self.index = same.or_else(|| self.tasks.iter().position(|task| self.count(task) < task.amount)).unwrap_or(0);
    }

    /// What one result would do for more than one task: on a task that another one's result answers too, and on that other one where a word more is needed.
    fn answered_together(&self, task: &Task) -> Vec<Row<Action>> {
        let words = |word: &str| word.replace('-', " ");
        let open = |task: &Task| self.count(task) < task.amount;
        let by = |wanted: fn(&Answers) -> bool| self.tasks.iter().filter(|_| open(task)).map(|other| (other, other.answers(task))).find(|(_, answer)| wanted(answer));
        let first = by(|answer| *answer == Answers::Yes).or_else(|| by(|answer| matches!(answer, Answers::With(_))));
        let answered = first.map(|(other, answer)| {
            let only = if let Answers::With(word) = answer { format!(", if {} is in the same picture", words(&word)) } else { String::new() };
            format!("A result of \"{}\" answers this too{only}", other.title)
        });
        let more = self.tasks.iter().filter(|other| open(other)).filter_map(|other| match task.answers(other) {
            Answers::With(word) => Some(format!("With {} in the same picture it answers \"{}\" too", words(&word), other.title)),
            _ => None,
        });
        answered.into_iter().chain(more).map(said).collect()
    }

    fn count(&self, task: &Task) -> i64 {
        self.counts.get(&task.id).map_or(0, |count| *count as i64)
    }

    fn recount(&mut self, id: &str) {
        if !self.tasks.iter().any(|task| task.id == id) {
            return;
        }
        let (counted, last) = self.results.as_deref().map_or((0, None), |results| (count(&*self.files, results, id), newest(&*self.files, results, id)));
        self.counts.insert(id.to_owned(), counted);
        match last {
            Some(last) => _ = self.last.insert(id.to_owned(), last),
            None => _ = self.last.remove(id),
        }
    }

    fn task(&self) -> Option<&Task> {
        self.tasks.get(self.index)
    }

    /// Counting down, recording, or asking about or doing a discard: the panel stays on its task.
    fn busy(&self) -> bool {
        self.due.is_some() || self.recording.is_some() || self.confirming.is_some() || self.discarding.is_some()
    }

    /// What the host is to be asked since this was last called.
    pub fn asked(&mut self) -> Vec<Object> {
        std::mem::take(&mut self.asks)
    }

    fn ask(&mut self, message: Object) {
        self.asks.push(message);
    }

    pub fn rows(&mut self, now: f64) -> Vec<Row<Action>> {
        let mut rows = if self.results.is_some() { self.menu.rows(now, self.due.is_some()) } else { Vec::new() };
        let answer = self.answer.as_ref().filter(|answer| now - answer.at < SHOWN).map(|answer| said(&*answer.text).tone(answer.tone));
        if self.missing {
            rows.push(said(format!("No tasks folder at {}", self.folder.display())));
            rows.extend(answer);
            return rows;
        }
        let problems = self.problems.iter().map(|text| said(&**text).tone("bad"));
        let not_shown = self.hidden.iter().map(|(computer, count)| said(format!("Not shown: {count} task{} for {}", s(*count), computer.name())));
        let folders = self.leftovers;
        let leftover =
            (folders > 0).then(|| said(format!("Results with no task file: {folders} folder{} in the data folder (leafpeek recording task-folders lists them)", s(folders))));
        let Some(task) = self.task() else {
            let nothing = match self.from {
                Some(from) if !self.hidden.is_empty() => {
                    format!("No collection tasks for pictures from {}.", if from == Computer::Mac { "a Mac" } else { "Windows" })
                }
                _ => "No collection tasks.".to_owned(),
            };
            rows.push(said(nothing));
            rows.extend(not_shown.chain(leftover).chain(problems).chain(answer));
            return rows;
        };
        let done = self.count(task);
        let mut first = vec![Piece::Text(format!("Development: task {} of {}", self.index + 1, self.tasks.len()))];
        if self.tasks.len() > 1 && !self.busy() {
            first.extend([button("Previous", Action::Previous), button("Next", Action::Next)]);
        }
        rows.push(line(first));
        rows.extend(not_shown.chain(leftover));
        if self.from.is_none() && self.tasks.iter().any(|task| task.platform.is_some()) {
            rows.push(said("Where the pictures come from is not known: check which computer each task is for."));
        }
        rows.extend(problems);
        rows.push(said(format!("{}: {done} of {}", task.heading(), task.amount)).tone(if done >= task.amount { "good" } else { "neutral" }));
        // The task's buttons come straight after its heading, before its instructions, so that a card cut short at its foot still shows them
        rows.extend(self.task_row(task, now));
        rows.extend(self.answered_together(task));
        rows.extend(answer);
        rows.extend(steps(&task.instructions).into_iter().map(said));
        rows
    }

    /// The task's buttons, or the line that stands for them; None while a report counts down or is saved.
    fn task_row(&self, task: &Task, now: f64) -> Option<Row<Action>> {
        if self.results.is_none() {
            return Some(said("LeafPeek gave this plugin no tasks folder, so it cannot collect").tone("bad"));
        }
        if let Some(recording) = self.recording.as_ref().filter(|recording| task.kind == Kind::Recording && recording.task == task.id) {
            let shown = recording
                .started
                .as_ref()
                .map_or_else(|| "starting the recording".to_owned(), |(since, _)| format!("recording {} of {}", minutes(now - since), minutes(task.seconds as f64)));
            return Some(line(vec![shown.into(), button("Stop Recording", Action::Stop)]));
        }
        if self.menu.busy() {
            return None; // one countdown at a time
        }
        if let Some((name, _)) = &self.discarding {
            return Some(said(format!("Discarding {name}…")));
        }
        if let Some((name, about)) = &self.confirming {
            return Some(line(vec![format!("Discard {name} {about}?").into(), button("Yes, Discard", Action::Discard), button("Keep", Action::Keep)]));
        }
        if let Some(due) = self.due.filter(|_| task.kind == Kind::Capture) {
            return Some(line(vec![format!("Capture in {}", whole_seconds(due - now)).into(), button("Cancel", Action::Cancel)]));
        }
        let begin = if task.kind == Kind::Recording { button("Start Recording", Action::Start) } else { button("Capture", Action::Capture) };
        let discard = self.discardable().map(|_| button("Discard Last", Action::AskDiscard));
        Some(line(std::iter::once(begin).chain(discard).collect()))
    }

    /// The newest result of the task shown, with nothing under way that it could be, or that a discard could disturb.
    fn discardable(&self) -> Option<(&Path, &Task, &str)> {
        let (results, task) = (self.results.as_deref()?, self.task()?);
        let written = self.busy() || self.menu.busy() || self.capturing.iter().any(|(id, _)| *id == task.id);
        self.last.get(&task.id).filter(|_| !written).map(|last| (results, task, &**last))
    }

    pub fn act(&mut self, action: Action) {
        let many = if self.busy() { 0 } else { self.tasks.len() };
        match action {
            Action::Previous if many > 0 => self.index = (self.index + many - 1) % many,
            Action::Next if many > 0 => self.index = (self.index + 1) % many,
            Action::Previous | Action::Next => {}
            Action::Start => self.start(),
            Action::Stop => {
                if let Some(recording) = &self.recording {
                    let message = Object::new().with("type", "collect").with("task", recording.task.as_str()).with("kind", "stop");
                    self.ask(message);
                }
            }
            Action::Capture => self.capture(),
            Action::Cancel => self.due = None,
            Action::AskDiscard => {
                let found = self.discardable().map(|(results, task, name)| (name.to_owned(), about_result(&*self.files, &results.join(&task.id).join(name))));
                self.confirming = found.or(self.confirming.take());
            }
            Action::Discard => self.discard(),
            Action::Keep => self.confirming = None,
            _ => self.menu.act(action, self.now, self.due.is_some()),
        }
    }

    fn start(&mut self) {
        let Some(task) = self.task().filter(|task| self.recording.is_none() && task.kind == Kind::Recording && !self.menu.busy()) else { return };
        let message = Object::new().with("type", "collect").with("task", task.id.as_str()).with("kind", "record");
        let message = message.with("seconds", task.seconds).with("amount", task.amount);
        self.recording = Some(Recording { task: task.id.clone(), started: None, until: self.now + START_WAIT });
        self.ask(message);
    }

    fn capture(&mut self) {
        let Some(task) = self.task().filter(|task| self.due.is_none() && task.kind == Kind::Capture && !self.menu.busy()) else { return };
        if task.delay > 0 {
            self.due = Some(self.now + task.delay as f64);
        } else {
            self.ask_capture();
        }
    }

    fn ask_capture(&mut self) {
        let Some((id, amount)) = self.task().map(|task| (task.id.clone(), task.amount)) else { return };
        match self.capturing.iter_mut().find(|(task, _)| *task == id) {
            Some((_, asked)) => asked.push(self.now),
            None => self.capturing.push((id.clone(), vec![self.now])),
        }
        self.ask(Object::new().with("type", "collect").with("task", id).with("kind", "capture").with("amount", amount));
    }

    fn discard(&mut self) {
        if self.discarding.is_some() {
            return;
        }
        let (Some((name, _)), Some(task)) = (self.confirming.take(), self.task()) else { return };
        let message = Object::new().with("type", "collect").with("kind", "discard").with("task", task.id.as_str());
        let message = message.with("name", name.as_str()).with("amount", task.amount);
        self.discarding = Some((name, self.now + DISCARD_WAIT));
        self.ask(message);
    }

    fn show(&mut self, text: String, tone: &'static str, at: f64) {
        self.answer = Some(Shown { text, tone, at });
    }

    /// Takes the picture whose countdown is over, and asks for the report that is due, and gives up each wait for an answer whose time has passed, saying so in
    /// red. Called with each new state.
    pub fn tick(&mut self, now: f64) {
        self.now = now;
        // A clock that went back begins anew
        let read_at = *self.read_at.get_or_insert(now);
        if !(read_at..read_at + AGAIN).contains(&now) && !self.busy() && self.capturing.is_empty() {
            self.read_tasks();
            self.read_at = Some(now);
        }
        let (report, report_given_up) = self.menu.tick(now);
        self.asks.extend(report);
        if self.due.is_some_and(|due| now >= due) {
            self.due = None;
            self.ask_capture();
        }
        let mut given_up = None;
        for (task, asked) in &mut self.capturing {
            let before = asked.len();
            asked.retain(|at| now < at + CAPTURE_WAIT);
            if asked.len() < before {
                given_up = Some(format!("{NO_ANSWER} about the capture for {task} after {} seconds; check the core's log", general(CAPTURE_WAIT)));
            }
        }
        self.capturing.retain(|(_, asked)| !asked.is_empty());
        if let Some(recording) = self.recording.take_if(|recording| now >= recording.until) {
            given_up = Some(match recording.started {
                None => {
                    let after = general(START_WAIT);
                    format!("{NO_ANSWER} after {after} seconds: the recording may not have started; check the core's log, then try again")
                }
                Some((_, name)) => {
                    self.given_up.extend(name.as_ref().and_then(Json::text).filter(|name| !name.is_empty()).map(str::to_owned));
                    let (task, after) = (&recording.task, general(self.margin(&recording.task) / 60.0));
                    format!("{NO_ANSWER} about the recording for {task} {after} minutes after its longest time; it may still be being saved, so check the core's log")
                }
            });
        }
        if let Some((name, _)) = self.discarding.take_if(|(_, until)| now >= *until) {
            let (after, task) = (general(DISCARD_WAIT), name.rsplit_once('-').map_or(&*name, |(task, _)| task));
            given_up = Some(format!("{NO_ANSWER} about discarding {name} after {after} seconds; check the core's log and tasks/{task}/discarded/ in the data folder"));
        }
        // The report's last, so that it is the one shown when two give up at once
        if let Some(text) = report_given_up.or(given_up) {
            self.show(text, "bad", now);
        }
    }

    /// The longest that a recording of the task lasts.
    fn seconds(&self, task: &str) -> f64 {
        self.tasks.iter().find(|one| one.id == task).map_or(LONGEST, |task| task.seconds as f64)
    }

    /// How long after a recording's longest time its `saved` is waited for: pictures wait with no limit while it runs, so what is left to write can grow with
    /// its length.
    fn margin(&self, task: &str) -> f64 {
        RECORDING_MARGIN.max(self.seconds(task))
    }

    /// An answer of the host. Each ends only the wait that it belongs to, by its kind, task and name: it can reach a later run of the plugin than the one that
    /// asked. Every answer is shown.
    pub fn answered(&mut self, message: &Object) {
        let word = |name: &str| message.get(name).and_then(Json::text).unwrap_or_default();
        let (kind, status, task, now) = (word("kind"), word("status"), word("task"), self.now);
        let name = message.get("name").filter(|name| **name != Json::Null);
        if kind == "stop" && status == "refused" {
            return; // the stop sent at the start with nothing left to end, or Stop pressed just as the recording ended by itself
        }
        self.show(word("text").to_owned(), if matches!(status, "refused" | "failed") { "bad" } else { "neutral" }, now);
        match kind {
            "report" => {
                if self.menu.saving() {
                    self.menu.answered();
                }
                return; // it counts toward no task
            }
            "discard" => {
                if matches!(status, "discarded" | "refused" | "failed") {
                    self.discarding.take_if(|(discarded, _)| name.and_then(Json::text) == Some(discarded));
                }
                return self.recount(task); // also for a run of the plugin that started since
            }
            // Answers carry no number of the request: the oldest capture of the task is taken as answered
            "capture" if matches!(status, "saved" | "failed" | "refused") => {
                if let Some((_, asked)) = self.capturing.iter_mut().find(|(one, _)| one == task) {
                    asked.remove(0);
                }
                self.capturing.retain(|(_, asked)| !asked.is_empty());
            }
            "record" => self.recording_answered(status, task, name, now),
            _ => {}
        }
        // A recording that failed part way keeps what was written before, and is counted when that holds a picture
        if matches!(status, "saved" | "failed") {
            self.recount(task);
        }
    }

    /// After `started`, only the recording's own answer ends it: an earlier one that was given up can be saved late. Before `started`, a refusal or a failure
    /// ends it, unless it names a recording that was given up.
    fn recording_answered(&mut self, status: &str, task: &str, name: Option<&Json>, now: f64) {
        let wait = self.seconds(task) + self.margin(task);
        let Some(recording) = self.recording.as_mut().filter(|recording| recording.task == task) else { return };
        let ends = match (status, &recording.started) {
            ("started", None) => {
                (recording.started, recording.until) = (Some((now, name.cloned())), now + wait);
                false
            }
            ("saved" | "failed" | "refused", Some((_, own))) => own.as_ref() == name,
            ("failed" | "refused", None) => name.and_then(Json::text).is_none_or(|name| !self.given_up.contains(name)),
            _ => false,
        };
        if ends {
            self.recording = None;
        }
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use files::Memory;

    use super::*;

    /// The panel on task files in memory, which the test changes meanwhile.
    struct Seen {
        files: Arc<Memory>,
        panel: Panel,
    }

    fn task(title: &str, kind: &str, more: &str) -> String {
        format!("title: {title}\nwork: leafpeek.work/x\nkind: {kind}\n{more}\ninstructions: Do it.\n")
    }

    fn put(files: &Memory, id: &str, text: &str) {
        files.write(&Path::new("/tasks").join(format!("{id}.yaml")), text.as_bytes()).unwrap();
    }

    /// The owner's example. By name it would come last.
    const EXAMPLE: [(&str, &str, &str, &str); 3] = [
        ("z-any", "Any item put up", "recording", "shows: [own-shop to-sell]"),
        ("b-items", "Items in your shop", "capture", "shows: [own-shop]"),
        ("c-price", "Price window with equipment", "capture", "shows: [own-shop to-sell equipment]"),
    ];

    impl Seen {
        fn new(tasks: &[(&str, &str, &str, &str)], from: Option<&str>) -> Self {
            let files = Arc::new(Memory::new(|| 0.0));
            files.make_folders(Path::new("/tasks")).unwrap();
            files.make_folders(Path::new("/results")).unwrap();
            files.write(Path::new("/tasks/words.txt"), include_bytes!("../../../../tasks/words.txt")).unwrap();
            for (id, title, kind, more) in tasks {
                put(&files, id, &task(title, kind, more));
            }
            let panel = Panel::new(files.clone(), Path::new("/tasks"), Some("/results".into()), from);
            Self { files, panel }
        }

        fn texts(&mut self) -> Vec<String> {
            let now = self.panel.now;
            let text = |piece: Piece<Action>| if let Piece::Text(text) = piece { text } else { String::new() };
            self.panel.rows(now).into_iter().map(|row| row.parts.into_iter().map(text).collect()).collect()
        }

        /// The titles in the order of Next.
        fn titles(&mut self) -> Vec<String> {
            self.panel.tasks.iter().map(|task| task.title.clone()).collect()
        }

        /// The rows about other tasks on this one.
        fn about_others(&mut self, id: &str) -> Vec<String> {
            self.panel.index = self.panel.tasks.iter().position(|task| task.id == id).unwrap();
            self.texts().into_iter().filter(|text| text.contains("answers")).collect()
        }
    }

    #[test]
    fn the_task_that_answers_most_comes_first_and_each_says_what_one_result_does() {
        let mut seen = Seen::new(&EXAMPLE, None);
        assert_eq!(seen.titles(), ["Any item put up", "Price window with equipment", "Items in your shop"]); // the second answers the third too
        assert_eq!(seen.about_others("z-any"), ["With equipment in the same picture it answers \"Price window with equipment\" too"]);
        assert_eq!(seen.about_others("b-items"), ["A result of \"Any item put up\" answers this too"]);
        assert_eq!(seen.about_others("c-price"), ["A result of \"Any item put up\" answers this too, if equipment is in the same picture"]);
    }

    #[test]
    fn no_task_with_more_than_its_words_or_for_another_computer_is_said_to_be_answered() {
        let more = [
            ("a-wide", "Wide", "recording", "platform: mac\nshows: [own-shop to-sell]"),
            ("b-more", "More", "capture", "shows: [own-shop]\nbesides: a Pass in it"),
            ("c-there", "There", "capture", "platform: windows\nshows: [own-shop]"),
        ];
        let mut seen = Seen::new(&more, None);
        for id in ["a-wide", "b-more", "c-there"] {
            assert_eq!(seen.about_others(id), Vec::<String>::new(), "{id}");
        }
    }

    #[test]
    fn a_task_that_has_its_results_is_no_longer_said_to_be_answered() {
        let mut seen = Seen::new(&EXAMPLE, None);
        for id in ["b-items", "c-price"] {
            let recording = format!("{{\"type\": \"header\", \"format\": 1, \"notes\": \"task {id}\"}}\n{{\"type\": \"frame\", \"t\": 0.0}}\n");
            seen.files.make_folders(&Path::new("/results").join(id).join(format!("{id}-1"))).unwrap();
            seen.files.write(&Path::new("/results").join(id).join(format!("{id}-1/recording.jsonl")), recording.as_bytes()).unwrap();
            seen.panel.recount(id);
        }
        assert_eq!(seen.about_others("z-any"), Vec::<String>::new());
        assert_eq!(seen.about_others("b-items"), Vec::<String>::new());
    }

    #[test]
    fn task_files_that_go_and_come_are_seen_within_ten_seconds_and_the_panel_stays_on_its_task() {
        let mut seen = Seen::new(&EXAMPLE, None);
        seen.panel.tick(100.0);
        seen.panel.act(Action::Next);
        seen.files.remove(Path::new("/tasks/b-items.yaml")).unwrap();
        put(&seen.files, "a-new", &task("New", "capture", ""));
        seen.panel.tick(109.9);
        assert_eq!(seen.titles().len(), 3);
        assert!(seen.titles().contains(&"Items in your shop".to_owned()));
        seen.panel.tick(110.0);
        assert_eq!(seen.titles(), ["Any item put up", "New", "Price window with equipment"]); // now each of the last two answers none
        assert_eq!(seen.panel.task().unwrap().id, "c-price");
        // Its own file goes: the panel is on the first that is not finished. None answers another any more, so that their names order them
        seen.files.remove(Path::new("/tasks/c-price.yaml")).unwrap();
        seen.panel.tick(120.0);
        assert_eq!(seen.panel.task().unwrap().id, "a-new");
        // A clock that begins anew does not stop it
        seen.files.remove(Path::new("/tasks/a-new.yaml")).unwrap();
        seen.panel.tick(1.0);
        assert_eq!(seen.titles(), ["Any item put up"]);
    }

    #[test]
    fn the_panel_stays_on_its_task_while_its_file_does_not_load() {
        let mut seen = Seen::new(&EXAMPLE, None);
        seen.panel.tick(100.0);
        seen.panel.act(Action::Next);
        let (id, words) = ("c-price", seen.files.read(Path::new("/tasks/words.txt")).unwrap());
        let whole = seen.files.read(Path::new("/tasks/c-price.yaml")).unwrap();
        // Half written
        put(&seen.files, id, "title: Pri");
        seen.panel.tick(110.0);
        assert_eq!((seen.panel.task().unwrap().id.as_str(), seen.panel.tasks.len()), (id, 3));
        assert!(seen.texts().iter().any(|text| text.starts_with("tasks/c-price.yaml: ")), "what is wrong is told");
        seen.panel.act(Action::Capture);
        assert!(seen.panel.asked().pop().unwrap().get("task").and_then(Json::text) == Some(id));
        seen.panel.capturing.clear();
        // Then the list of words is away: no other task loads, and this one stays
        seen.files.write(Path::new("/tasks/c-price.yaml"), &whole).unwrap();
        seen.files.remove(Path::new("/tasks/words.txt")).unwrap();
        seen.panel.tick(120.0);
        assert_eq!((seen.panel.task().unwrap().id.as_str(), seen.panel.tasks.len()), (id, 1));
        seen.files.write(Path::new("/tasks/words.txt"), &words).unwrap();
        seen.panel.tick(130.0);
        assert_eq!((seen.panel.task().unwrap().id.as_str(), seen.panel.tasks.len()), (id, 3));
    }

    #[test]
    fn nothing_changes_while_the_answer_to_a_capture_is_awaited() {
        let mut seen = Seen::new(&EXAMPLE, None);
        seen.panel.tick(100.0);
        seen.panel.act(Action::Next);
        seen.panel.act(Action::Capture);
        assert_eq!(seen.panel.capturing.len(), 1);
        seen.files.remove(Path::new("/tasks/b-items.yaml")).unwrap();
        seen.panel.tick(115.0);
        assert_eq!(seen.titles().len(), 3);
        seen.panel.capturing.clear();
        seen.panel.tick(116.0);
        assert_eq!(seen.titles().len(), 2);
    }

    #[test]
    fn nothing_changes_during_a_recording_a_countdown_or_a_discard() {
        for busy in ["recording", "countdown", "asking about a discard", "discard"] {
            let mut seen = Seen::new(&EXAMPLE, None);
            seen.panel.tick(100.0);
            match busy {
                "recording" => seen.panel.act(Action::Start),
                "countdown" => seen.panel.due = Some(1e9),
                "discard" => seen.panel.discarding = Some(("z-any-1".to_owned(), 1e9)),
                _ => seen.panel.confirming = Some(("z-any-1".to_owned(), String::new())),
            }
            seen.files.remove(Path::new("/tasks/b-items.yaml")).unwrap();
            seen.panel.tick(115.0);
            assert_eq!(seen.titles().len(), 3, "{busy}");
            (seen.panel.recording, seen.panel.due, seen.panel.discarding, seen.panel.confirming) = (None, None, None, None);
            seen.panel.tick(116.0);
            assert_eq!(seen.titles().len(), 2, "after {busy}");
        }
    }
}
