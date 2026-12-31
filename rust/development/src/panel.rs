//! The panel: one task at a time, how far each has got, and what was asked of the host and is not yet answered. Follows the class `Panel` in
//! `leafpeek/devtools/development/tasks.py`.

use std::collections::HashSet;

use host::collecting::LONGEST;
use host::collecting::board::{Listed, minutes};
use host::collecting::tasks::{Computer, Kind, Task, steps};
use plugin::{Button, Piece, Row};
use python::general;
use types::{Json, Object};

use crate::menu::{Menu, whole_seconds};

/// Seconds for which the last answer is shown.
const SHOWN: f64 = 10.0;
/// How long each answer of the host is waited for, on the clock of the states, before the panel gives up: a capture's, a recording's `started`, at least this
/// long after a recording's longest time its `saved`, and a discard's.
const CAPTURE_WAIT: f64 = 30.0;
const START_WAIT: f64 = 30.0;
const RECORDING_MARGIN: f64 = 120.0;
const DISCARD_WAIT: f64 = 60.0;
/// How each red line of giving up begins.
const NO_ANSWER: &str = "No answer from LeafPeek";
/// Why nothing can be saved, when the host does not let this plugin collect.
pub const NO_FOLDER: &str = "LeafPeek gave this plugin no tasks folder, so it cannot collect";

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

/// What the host told last of the tasks, in its message `tasks`.
#[derive(Default)]
struct Told {
    /// Why nothing can be saved; None when it can.
    why: Option<String>,
    /// The folder of the task files.
    folder: String,
    /// There is no folder of task files.
    missing: bool,
    /// Those listed: Previous and Next move among them.
    tasks: Vec<Listed>,
    /// What is wrong with the other task files.
    problems: Vec<String>,
    /// How many tasks are not listed, by the computer that they are for.
    hidden: Vec<(Computer, i64)>,
    /// Folders of results without a task file.
    leftovers: i64,
}

#[derive(Default)]
pub struct Panel {
    from: Option<Computer>,
    /// None until the host has told of the tasks.
    told: Option<Told>,
    /// An answer has come since, so another message `tasks` is on its way: which result is the newest is not known until then.
    stale: bool,
    index: usize,
    /// The time of the newest state, on the clock that the buttons use.
    now: f64,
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

fn s(count: i64) -> &'static str {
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

impl Panel {
    /// `collects`: the host lets this plugin collect. What it can show of the tasks comes with `told`.
    pub fn new(collects: bool, pictures_from: Option<&str>) -> Self {
        let told = (!collects).then(|| Told { why: Some(NO_FOLDER.to_owned()), ..Told::default() });
        Self { from: pictures_from.and_then(Computer::of), told, ..Self::default() }
    }

    /// The host's message `tasks`. The panel stays on the task that it shows.
    pub fn told(&mut self, message: &Object) {
        let text = |name: &str| message.get(name).and_then(Json::text).unwrap_or_default().to_owned();
        let list = |name: &str| message.get(name).and_then(Json::list).unwrap_or_default();
        let yes = |name: &str| message.get(name).and_then(Json::truth) == Some(true);
        let every = list("tasks").iter().filter_map(Listed::of);
        let (tasks, others): (Vec<_>, Vec<_>) = every.partition(|listed| self.from.is_none() || listed.task.platform.is_none() || listed.task.platform == self.from);
        let hidden = Computer::BOTH.map(|computer| (computer, others.iter().filter(|listed| listed.task.platform == Some(computer)).count() as i64));
        let shown = self.task().map(|task| task.id.clone());
        let still = shown.as_ref().and_then(|id| tasks.iter().position(|listed| listed.task.id == *id));
        if shown.is_some() && still.is_none() {
            (self.due, self.confirming) = (None, None); // they were about that task
        }
        self.index = still.or_else(|| tasks.iter().position(|listed| listed.count < listed.task.amount)).unwrap_or(0);
        self.stale = false;
        self.told = Some(Told {
            why: (!yes("collects")).then(|| text("why")),
            folder: text("folder"),
            missing: yes("missing"),
            tasks,
            problems: list("problems").iter().filter_map(Json::text).map(str::to_owned).collect(),
            hidden: hidden.into_iter().filter(|(_, count)| *count > 0).collect(),
            leftovers: message.get("leftovers").and_then(Json::whole).unwrap_or(0),
        });
    }

    fn tasks(&self) -> &[Listed] {
        self.told.as_ref().map_or(&[], |told| &told.tasks)
    }

    fn listed(&self) -> Option<&Listed> {
        self.tasks().get(self.index)
    }

    fn task(&self) -> Option<&Task> {
        self.listed().map(|listed| &listed.task)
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
        let answer = self.answer.as_ref().filter(|answer| now - answer.at < SHOWN).map(|answer| said(&*answer.text).tone(answer.tone));
        let Some(told) = &self.told else {
            return std::iter::once(said("Reading the collection tasks…")).chain(answer).collect();
        };
        let mut rows = if told.why.is_none() { self.menu.rows(now, self.due.is_some()) } else { Vec::new() };
        if told.missing {
            rows.push(said(format!("No tasks folder at {}", told.folder)));
            rows.extend(answer);
            return rows;
        }
        let problems = told.problems.iter().map(|text| said(&**text).tone("bad"));
        let not_shown = told.hidden.iter().map(|(computer, count)| said(format!("Not shown: {count} task{} for {}", s(*count), computer.name())));
        let folders = told.leftovers;
        let leftover =
            (folders > 0).then(|| said(format!("Results with no task file: {folders} folder{} in the data folder (leafpeek recording task-folders lists them)", s(folders))));
        let Some(Listed { task, count: done, .. }) = self.listed() else {
            let nothing = match self.from {
                Some(from) if !told.hidden.is_empty() => {
                    format!("No collection tasks for pictures from {}.", if from == Computer::Mac { "a Mac" } else { "Windows" })
                }
                _ => "No collection tasks.".to_owned(),
            };
            rows.push(said(nothing));
            rows.extend(not_shown.chain(leftover).chain(problems).chain(answer));
            return rows;
        };
        let mut first = vec![Piece::Text(format!("Development: task {} of {}", self.index + 1, told.tasks.len()))];
        if told.tasks.len() > 1 && !self.busy() {
            first.extend([button("Previous", Action::Previous), button("Next", Action::Next)]);
        }
        rows.push(line(first));
        rows.extend(not_shown.chain(leftover));
        if self.from.is_none() && told.tasks.iter().any(|listed| listed.task.platform.is_some()) {
            rows.push(said("Where the pictures come from is not known: check which computer each task is for."));
        }
        rows.extend(problems);
        rows.push(said(format!("{}: {done} of {}", task.heading(), task.amount)).tone(if *done >= task.amount { "good" } else { "neutral" }));
        // The task's buttons come straight after its heading, before its instructions, so that a card cut short at its foot still shows them
        rows.extend(self.task_row(task, told.why.as_deref(), now));
        rows.extend(answer);
        rows.extend(steps(&task.instructions).into_iter().map(said));
        rows
    }

    /// The task's buttons, or the line that stands for them; None while a report counts down or is saved.
    fn task_row(&self, task: &Task, why: Option<&str>, now: f64) -> Option<Row<Action>> {
        if let Some(why) = why {
            return Some(said(why).tone("bad"));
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
    fn discardable(&self) -> Option<&(String, String)> {
        let Listed { task, newest, .. } = self.listed()?;
        let written = self.busy() || self.menu.busy() || self.capturing.iter().any(|(id, _)| *id == task.id);
        newest.as_ref().filter(|_| !written && !self.stale)
    }

    pub fn act(&mut self, action: Action) {
        let many = if self.busy() { 0 } else { self.tasks().len() };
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
                self.confirming = self.discardable().cloned().or(self.confirming.take());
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
        self.tasks().iter().find(|one| one.task.id == task).map_or(LONGEST, |one| one.task.seconds as f64)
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
        self.stale |= kind != "stop";
        self.show(word("text").to_owned(), if matches!(status, "refused" | "failed") { "bad" } else { "neutral" }, now);
        match kind {
            "report" => {
                if self.menu.saving() {
                    self.menu.answered();
                }
            }
            "discard" => {
                if matches!(status, "discarded" | "refused" | "failed") {
                    self.discarding.take_if(|(discarded, _)| name.and_then(Json::text) == Some(discarded));
                }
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
#[allow(clippy::unwrap_used, clippy::indexing_slicing)]
mod tests {
    use super::*;

    /// The message `tasks` with captures of these ids and counts, two of each wanted, and each one's newest result.
    fn tasks(tasks: &[(&str, i64)]) -> Object {
        let listed = |&(id, count): &(&str, i64)| {
            let newest = if count > 0 { format!(r#"{{"name": "{id}-{count}", "about": "(1 picture)"}}"#) } else { "null".to_owned() };
            format!(
                r#"{{"id": "{id}", "title": "T", "kind": "capture", "amount": 2, "seconds": 0, "delay": 0, "instructions": "Do.", "platform": null, "count": {count}, "newest": {newest}}}"#
            )
        };
        let tasks: Vec<_> = tasks.iter().map(listed).collect();
        let text =
            format!(r#"{{"type": "tasks", "folder": "/t", "missing": false, "collects": true, "why": "", "tasks": [{}], "problems": [], "leftovers": 0}}"#, tasks.join(", "));
        Json::parse(&text).unwrap().object().unwrap().clone()
    }

    fn collected(kind: &str, status: &str, name: &str) -> Object {
        Object::new().with("type", "collected").with("kind", kind).with("task", "a").with("status", status).with("name", name).with("text", format!("{status} {name}"))
    }

    /// What the panel shows, row by row, a button as `[its text]`.
    fn shown(panel: &mut Panel, now: f64) -> Vec<String> {
        let piece = |piece: &Piece<Action>| match piece {
            Piece::Text(text) => text.clone(),
            Piece::Button(button) => format!("[{}]", button.text),
        };
        panel.rows(now).iter().map(|row| row.parts.iter().map(piece).collect::<Vec<_>>().join(" ")).collect()
    }

    #[test]
    fn until_it_is_told_of_the_tasks_it_says_so_and_has_no_buttons() {
        let mut panel = Panel::new(true, None);
        assert_eq!(shown(&mut panel, 1.0), ["Reading the collection tasks…"]);
        panel.act(Action::Capture);
        assert!(panel.asked().is_empty());
        panel.told(&tasks(&[("a", 2), ("b", 0)]));
        assert_eq!(shown(&mut panel, 1.0)[1..3], ["Development: task 2 of 2 [Previous] [Next]", "(Capture x2) T: 0 of 2"], "the first that is not done");
    }

    #[test]
    fn a_reason_stands_where_the_buttons_would_be() {
        assert!(Panel::new(false, None).told.is_some_and(|told| told.why.as_deref() == Some(NO_FOLDER)));
        let mut panel = Panel::new(true, None);
        panel.told(&tasks(&[("a", 0)]).with("collects", false).with("why", "Another collects."));
        assert_eq!(shown(&mut panel, 1.0), ["Development: task 1 of 1", "(Capture x2) T: 0 of 2", "Another collects.", "Do."]);
    }

    #[test]
    fn a_new_count_leaves_it_on_the_task_that_it_shows() {
        let mut panel = Panel::new(true, None);
        panel.told(&tasks(&[("a", 0), ("b", 0)]));
        panel.told(&tasks(&[("a", 2), ("b", 0)]));
        assert_eq!(shown(&mut panel, 1.0)[1..3], ["Development: task 1 of 2 [Previous] [Next]", "(Capture x2) T: 2 of 2"]);
        panel.told(&tasks(&[("aa", 0), ("a", 2)]));
        assert_eq!(shown(&mut panel, 1.0)[1], "Development: task 2 of 2 [Previous] [Next]");
    }

    #[test]
    fn a_question_about_a_task_whose_file_is_gone_goes_with_it() {
        let mut panel = Panel::new(true, None);
        panel.told(&tasks(&[("a", 1), ("b", 0)]));
        panel.act(Action::AskDiscard);
        assert!(shown(&mut panel, 1.0).contains(&"Discard a-1 (1 picture)? [Yes, Discard] [Keep]".to_owned()));
        panel.told(&tasks(&[("b", 0)]));
        panel.act(Action::Discard);
        assert!(panel.asked().is_empty());
        assert!(shown(&mut panel, 1.0).contains(&"[Capture]".to_owned()));
    }

    #[test]
    fn between_an_answer_and_the_new_count_no_older_result_can_be_discarded() {
        let mut panel = Panel::new(true, None);
        panel.told(&tasks(&[("a", 1)]));
        assert!(shown(&mut panel, 1.0).contains(&"[Capture] [Discard Last]".to_owned()));
        panel.act(Action::Capture);
        panel.answered(&collected("capture", "saved", "a-2"));
        assert!(shown(&mut panel, 1.0).contains(&"[Capture]".to_owned()));
        panel.told(&tasks(&[("a", 2)]));
        panel.act(Action::AskDiscard);
        assert!(shown(&mut panel, 1.0).contains(&"Discard a-2 (1 picture)? [Yes, Discard] [Keep]".to_owned()));
    }
}
