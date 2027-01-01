//! The panel: one task at a time, how far each has got, and what was asked of the host and is not yet answered. Follows the class `Panel` in
//! `leafpeek/devtools/development/tasks.py`.

use host::collecting::LONGEST;
use host::collecting::board::Listed;
use host::collecting::results::minutes;
use host::collecting::tasks::{Computer, Kind, Sort, Task, steps};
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
    number: i64,
    task: String,
    /// When the host said that it started.
    started: Option<f64>,
    /// When it is given up.
    until: f64,
}

/// A capture that was asked for, until its answer.
struct Capture {
    number: i64,
    task: String,
    asked: f64,
}

/// A discard that was asked for, until its answer.
struct Discard {
    number: i64,
    /// The result's name.
    name: String,
    /// When it is given up.
    until: f64,
}

struct Shown {
    text: String,
    tone: &'static str,
    at: f64,
}

/// Why a task cannot be done with this LeafPeek's pictures. One reason is given for each, the first of these.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Unfit {
    OtherComputer(Computer),
    /// Only `leafpeek run` records.
    Recording,
    Needs(Sort),
}

impl Unfit {
    fn all() -> [Self; 5] {
        let [mac, windows] = Computer::BOTH.map(Self::OtherComputer);
        [mac, windows, Self::Recording, Self::Needs(Sort::Exact), Self::Needs(Sort::Browser)]
    }

    /// `from`: the computer that the pictures come from; None when it is not known.
    fn of(task: &Task, from: Option<Computer>, pictures: Sort) -> Option<Self> {
        let other = task.platform.filter(|platform| from.is_some_and(|from| from != *platform));
        let recording = task.kind == Kind::Recording && pictures == Sort::Browser;
        let needs = task.pictures.filter(|needed| *needed != pictures);
        other.map(Self::OtherComputer).or(recording.then_some(Self::Recording)).or(needs.map(Self::Needs))
    }

    fn told(self, count: i64) -> String {
        let s = s(count);
        match self {
            Self::OtherComputer(computer) => format!("Not shown: {count} task{s} for {}", computer.name()),
            Self::Recording => format!("Not shown: {count} recording{s}, which only leafpeek run makes"),
            Self::Needs(Sort::Exact) => format!("Not shown: {count} task{s} for exact pictures, which only leafpeek run has"),
            Self::Needs(Sort::Browser) => format!("Not shown: {count} task{s} for a browser's pictures"),
        }
    }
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
    /// How many tasks are not listed, by the reason.
    hidden: Vec<(Unfit, i64)>,
    /// Folders of results without a task file.
    leftovers: i64,
    /// The host has told of the task files, so that there being none says something.
    listed: bool,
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
    answer: Option<Shown>,
    /// The captures not yet answered, the oldest first.
    capturing: Vec<Capture>,
    /// The result that Discard Last would discard, and what it holds.
    confirming: Option<(String, String)>,
    discarding: Option<Discard>,
    menu: Menu,
    /// The number of the next request. Every answer to a request repeats its number, and only such an answer ends its wait.
    pub next: i64,
    /// What the host is to be asked.
    asks: Vec<Object>,
}

fn s(count: i64) -> &'static str {
    if count == 1 { "" } else { "s" }
}

/// Which pictures the task needs, as a request says it: by this the host counts its results.
fn needed(task: &Task) -> &'static str {
    task.pictures.map_or("any", Sort::word)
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
    /// `next`: the number of its first request. `collects`: the host lets this plugin collect. What it can show of the tasks comes with `told`.
    pub fn new(collects: bool, pictures_from: Option<&str>, next: i64) -> Self {
        let told = (!collects).then(|| Told { why: Some(NO_FOLDER.to_owned()), ..Told::default() });
        Self { from: pictures_from.and_then(Computer::of), told, next, ..Self::default() }
    }

    /// The host's message `tasks`. The panel stays on the task that it shows. One without a list of tasks says only why nothing can be saved: a page's worker makes it when the local site does not answer,
    /// and what was told before stays.
    pub fn told(&mut self, message: &Object) {
        if message.get("tasks").is_none() {
            self.told.get_or_insert_default().why = message.get("why").and_then(Json::text).map(str::to_owned);
            self.confirming = None;
            return;
        }
        let text = |name: &str| message.get(name).and_then(Json::text).unwrap_or_default().to_owned();
        let list = |name: &str| message.get(name).and_then(Json::list).unwrap_or_default();
        let yes = |name: &str| message.get(name).and_then(Json::truth) == Some(true);
        let pictures = Sort::of(&text("pictures")).unwrap_or(Sort::Exact);
        self.from = Computer::of(&text("pictures_from")).or(self.from); // a page knows it only once a share has begun, after this plugin's start
        let mut unfit = Vec::new();
        let mut tasks: Vec<_> = list("tasks").iter().filter_map(Listed::of).collect();
        tasks.retain(|listed| {
            let why = Unfit::of(&listed.task, self.from, pictures);
            unfit.extend(why);
            why.is_none()
        });
        let hidden = Unfit::all().map(|why| (why, unfit.iter().filter(|one| **one == why).count() as i64));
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
            listed: true,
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

    /// Asks the host, and gives the request's number.
    fn ask(&mut self, message: Object) -> i64 {
        let number = self.next;
        self.next += 1;
        self.asks.push(message.with("number", number));
        number
    }

    pub fn rows(&mut self, now: f64) -> Vec<Row<Action>> {
        let answer = self.answer.as_ref().filter(|answer| now - answer.at < SHOWN).map(|answer| said(&*answer.text).tone(answer.tone));
        let Some(told) = &self.told else {
            return std::iter::once(said("Reading the collection tasks…")).chain(answer).collect();
        };
        let mut rows = if told.why.is_none() { self.menu.rows(now, self.due.is_some()) } else { Vec::new() };
        if told.missing {
            rows.extend(told.why.as_deref().map(|why| said(why).tone("bad")));
            rows.push(said(format!("No tasks folder at {}", told.folder)));
            rows.extend(answer);
            return rows;
        }
        let problems = told.problems.iter().map(|text| said(&**text).tone("bad"));
        let not_shown = told.hidden.iter().map(|(why, count)| said(why.told(*count)));
        let folders = told.leftovers;
        let leftover =
            (folders > 0).then(|| said(format!("Results with no task file: {folders} folder{} in the data folder (leafpeek recording task-folders lists them)", s(folders))));
        let Some(Listed { task, count: done, .. }) = self.listed() else {
            let nothing = match self.from {
                Some(from) if told.hidden.iter().any(|(why, _)| matches!(why, Unfit::OtherComputer(_))) => {
                    format!("No collection tasks for pictures from {}.", if from == Computer::Mac { "a Mac" } else { "Windows" })
                }
                _ if !told.hidden.is_empty() => "No collection tasks for these pictures.".to_owned(),
                _ => "No collection tasks.".to_owned(),
            };
            rows.extend(told.why.as_deref().map(|why| said(why).tone("bad")));
            rows.extend((told.listed || told.why.is_none()).then(|| said(nothing)));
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
                .map_or_else(|| "starting the recording".to_owned(), |since| format!("recording {} of {}", minutes(now - since), minutes(task.seconds as f64)));
            return Some(line(vec![shown.into(), button("Stop Recording", Action::Stop)]));
        }
        if self.menu.busy() {
            return None; // one countdown at a time
        }
        if let Some(Discard { name, .. }) = &self.discarding {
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
        let written = self.busy() || self.menu.busy() || self.capturing.iter().any(|capture| capture.task == task.id);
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
        let message = Object::new().with("type", "collect").with("task", task.id.as_str()).with("kind", "record").with("pictures", needed(task));
        let message = message.with("seconds", task.seconds).with("amount", task.amount);
        let task = task.id.clone();
        self.recording = Some(Recording { number: self.ask(message), task, started: None, until: self.now + START_WAIT });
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
        let Some((id, amount, pictures)) = self.task().map(|task| (task.id.clone(), task.amount, needed(task))) else { return };
        let number = self.ask(Object::new().with("type", "collect").with("task", id.as_str()).with("kind", "capture").with("amount", amount).with("pictures", pictures));
        self.capturing.push(Capture { number, task: id, asked: self.now });
    }

    fn discard(&mut self) {
        if self.discarding.is_some() {
            return;
        }
        let (Some((name, _)), Some(task)) = (self.confirming.take(), self.task()) else { return };
        let message = Object::new().with("type", "collect").with("kind", "discard").with("task", task.id.as_str()).with("pictures", needed(task));
        let message = message.with("name", name.as_str()).with("amount", task.amount);
        self.discarding = Some(Discard { number: self.ask(message), name, until: self.now + DISCARD_WAIT });
    }

    fn show(&mut self, text: String, tone: &'static str, at: f64) {
        self.answer = Some(Shown { text, tone, at });
    }

    /// Takes the picture whose countdown is over, and asks for the report that is due, and gives up each wait for an answer whose time has passed, saying so in
    /// red. Called with each new state.
    pub fn tick(&mut self, now: f64) {
        self.now = now;
        let (report, report_given_up) = self.menu.tick(now);
        if let Some(report) = report {
            let number = self.ask(report);
            self.menu.asked(number);
        }
        if self.due.is_some_and(|due| now >= due) {
            self.due = None;
            self.ask_capture();
        }
        let mut given_up = None;
        self.capturing.retain(|Capture { task, asked, .. }| {
            let waits = now < asked + CAPTURE_WAIT;
            if !waits {
                given_up = Some(format!("{NO_ANSWER} about the capture for {task} after {} seconds; check the core's log", general(CAPTURE_WAIT)));
            }
            waits
        });
        if let Some(recording) = self.recording.take_if(|recording| now >= recording.until) {
            given_up = Some(match recording.started {
                None => {
                    let after = general(START_WAIT);
                    format!("{NO_ANSWER} after {after} seconds: the recording may not have started; check the core's log, then try again")
                }
                Some(_) => {
                    let (task, after) = (&recording.task, general(self.margin(&recording.task) / 60.0));
                    format!("{NO_ANSWER} about the recording for {task} {after} minutes after its longest time; it may still be being saved, so check the core's log")
                }
            });
        }
        if let Some(Discard { name, .. }) = self.discarding.take_if(|discard| now >= discard.until) {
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

    /// An answer of the host. It ends the wait of the request with its number alone: it can come after the panel gave up, or reach a later run of the plugin than the
    /// one that asked. Every answer is shown.
    pub fn answered(&mut self, message: &Object) {
        let word = |name: &str| message.get(name).and_then(Json::text).unwrap_or_default();
        let (kind, status, now) = (word("kind"), word("status"), self.now);
        if kind == "stop" && status == "refused" {
            return; // the stop sent at the start with nothing left to end, or Stop pressed just as the recording ended by itself
        }
        self.stale |= kind != "stop";
        self.show(word("text").to_owned(), if matches!(status, "refused" | "failed") { "bad" } else { "neutral" }, now);
        let Some(number) = message.get("number").and_then(Json::whole) else { return };
        if status == "started" {
            if let Some(recording) = self.recording.as_ref().filter(|recording| recording.number == number && recording.started.is_none()) {
                let until = now + self.seconds(&recording.task) + self.margin(&recording.task);
                self.recording = Some(Recording { started: Some(now), until, number, task: recording.task.clone() });
            }
            return;
        }
        self.menu.answered(number);
        self.capturing.retain(|capture| capture.number != number);
        self.recording.take_if(|recording| recording.number == number);
        self.discarding.take_if(|discard| discard.number == number);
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

    fn collected(number: i64, kind: &str, status: &str, name: &str) -> Object {
        Object::new()
            .with("type", "collected")
            .with("number", number)
            .with("kind", kind)
            .with("task", "a")
            .with("status", status)
            .with("name", name)
            .with("text", format!("{status} {name}"))
    }

    /// What the panel shows, row by row, a button as `[its text]`.
    fn shown(panel: &mut Panel, now: f64) -> Vec<String> {
        let piece = |piece: &Piece<Action>| match piece {
            Piece::Text(text) => text.clone(),
            Piece::Button(button) => format!("[{}]", button.text),
        };
        panel.rows(now).iter().map(|row| row.parts.iter().map(piece).collect::<Vec<_>>().join(" ")).collect()
    }

    /// As a page's worker makes it (`web/local-app/reader/development/results.ts`).
    fn no_answer(why: &str) -> Object {
        Object::new().with("type", "tasks").with("collects", false).with("why", why)
    }

    fn tone_of(panel: &mut Panel, words: &str) -> Option<String> {
        let is = |row: &Row<Action>| matches!(row.parts.as_slice(), [Piece::Text(text)] if text == words);
        panel.rows(1.0).into_iter().find(is).unwrap().tone.map(|tone| tone.to_string())
    }

    #[test]
    fn why_nothing_can_be_saved_is_said_in_red_without_a_task_too() {
        let mut panel = Panel::new(true, None, 100);
        panel.told(&no_answer("The site is away."));
        assert_eq!(
            (shown(&mut panel, 1.0), tone_of(&mut panel, "The site is away.")),
            (vec!["The site is away.".to_owned()], Some("bad".to_owned())),
            "it is not known that there is no task"
        );
        let none = tasks(&[]).with("collects", false).with("why", "Another LeafPeek collects.");
        panel.told(&none);
        assert_eq!(
            (shown(&mut panel, 1.0), tone_of(&mut panel, "Another LeafPeek collects.")),
            (vec!["Another LeafPeek collects.".to_owned(), "No collection tasks.".to_owned()], Some("bad".to_owned()))
        );
        panel.told(&tasks(&[]));
        assert_eq!(shown(&mut panel, 1.0).last().unwrap(), "No collection tasks.");
        panel.told(&tasks(&[]).with("missing", true));
        panel.told(&no_answer("The site is away."));
        assert_eq!(
            (shown(&mut panel, 1.0), tone_of(&mut panel, "The site is away.")),
            (vec!["The site is away.".to_owned(), "No tasks folder at /t".to_owned()], Some("bad".to_owned()))
        );
    }

    #[test]
    fn a_question_for_the_tasks_without_an_answer_leaves_the_list_and_says_why() {
        let mut panel = Panel::new(true, None, 100);
        panel.told(&tasks(&[("a", 1), ("b", 0)]));
        panel.act(Action::Next);
        panel.act(Action::AskDiscard);
        panel.told(&no_answer("The site is away."));
        let rows = shown(&mut panel, 1.0);
        assert_eq!(rows, ["Development: task 2 of 2 [Previous] [Next]", "(Capture x2) T: 0 of 2", "The site is away.", "Do."]);
        panel.told(&tasks(&[("a", 1), ("b", 0)]));
        assert!(shown(&mut panel, 1.0).iter().any(|row| row.contains("[Capture]")), "the next answer gives its buttons back");
    }

    #[test]
    fn until_it_is_told_of_the_tasks_it_says_so_and_has_no_buttons() {
        let mut panel = Panel::new(true, None, 100);
        assert_eq!(shown(&mut panel, 1.0), ["Reading the collection tasks…"]);
        panel.act(Action::Capture);
        assert!(panel.asked().is_empty());
        panel.told(&tasks(&[("a", 2), ("b", 0)]));
        assert_eq!(shown(&mut panel, 1.0)[1..3], ["Development: task 2 of 2 [Previous] [Next]", "(Capture x2) T: 0 of 2"], "the first that is not done");
    }

    #[test]
    fn a_reason_stands_where_the_buttons_would_be() {
        assert!(Panel::new(false, None, 100).told.is_some_and(|told| told.why.as_deref() == Some(NO_FOLDER)));
        let mut panel = Panel::new(true, None, 100);
        panel.told(&tasks(&[("a", 0)]).with("collects", false).with("why", "Another collects."));
        assert_eq!(shown(&mut panel, 1.0), ["Development: task 1 of 1", "(Capture x2) T: 0 of 2", "Another collects.", "Do."]);
    }

    #[test]
    fn a_new_count_leaves_it_on_the_task_that_it_shows() {
        let mut panel = Panel::new(true, None, 100);
        panel.told(&tasks(&[("a", 0), ("b", 0)]));
        panel.told(&tasks(&[("a", 2), ("b", 0)]));
        assert_eq!(shown(&mut panel, 1.0)[1..3], ["Development: task 1 of 2 [Previous] [Next]", "(Capture x2) T: 2 of 2"]);
        panel.told(&tasks(&[("aa", 0), ("a", 2)]));
        assert_eq!(shown(&mut panel, 1.0)[1], "Development: task 2 of 2 [Previous] [Next]");
    }

    #[test]
    fn a_question_about_a_task_whose_file_is_gone_goes_with_it() {
        let mut panel = Panel::new(true, None, 100);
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
        let mut panel = Panel::new(true, None, 100);
        panel.told(&tasks(&[("a", 1)]));
        assert!(shown(&mut panel, 1.0).contains(&"[Capture] [Discard Last]".to_owned()));
        panel.act(Action::Capture);
        panel.answered(&collected(100, "capture", "saved", "a-2"));
        assert!(shown(&mut panel, 1.0).contains(&"[Capture]".to_owned()));
        panel.told(&tasks(&[("a", 2)]));
        panel.act(Action::AskDiscard);
        assert!(shown(&mut panel, 1.0).contains(&"Discard a-2 (1 picture)? [Yes, Discard] [Keep]".to_owned()));
    }

    fn panel(first: i64) -> Panel {
        let mut panel = Panel::new(true, None, first);
        panel.told(&tasks(&[("a", 1)]));
        panel.tick(1000.0);
        panel
    }

    /// The numbers of the requests, each with its kind.
    fn asked(panel: &mut Panel) -> Vec<(String, i64)> {
        panel.asked().iter().map(|ask| (ask.get("kind").unwrap().text().unwrap().to_owned(), ask.get("number").unwrap().whole().unwrap())).collect()
    }

    fn capture(panel: &mut Panel) -> i64 {
        panel.act(Action::Capture);
        asked(panel).pop().unwrap().1
    }

    fn report(panel: &mut Panel, now: f64) -> i64 {
        panel.tick(now);
        [Action::Report, Action::Hover].into_iter().for_each(|action| panel.act(action));
        panel.tick(now + 5.0);
        asked(panel).pop().unwrap().1
    }

    fn discard(panel: &mut Panel) -> i64 {
        [Action::AskDiscard, Action::Discard].into_iter().for_each(|action| panel.act(action));
        asked(panel).pop().unwrap().1
    }

    fn has(panel: &mut Panel, now: f64, row: &str) -> bool {
        shown(panel, now).iter().any(|shown| shown == row)
    }

    #[test]
    fn each_request_about_a_task_says_which_pictures_it_needs() {
        for needed in ["exact", "browser", "any"] {
            for (kind, actions) in [("capture", vec![Action::Capture]), ("recording", vec![Action::Start]), ("capture", vec![Action::AskDiscard, Action::Discard])] {
                let mut panel = Panel::new(true, None, 1);
                let told = format!(
                    r#"{{"type": "tasks", "folder": "/t", "missing": false, "collects": true, "why": "", "tasks": [{{"id": "a", "title": "T", "kind": "{kind}", "amount": 2, "seconds": 5, "delay": 0, "instructions": "Do.", "platform": null, "pictures": "{needed}", "count": 1, "newest": {{"name": "a-1", "about": "(1 picture)"}}}}], "problems": [], "leftovers": 0, "pictures": "SORT"}}"#
                );
                let sort = if needed == "browser" { "browser" } else { "exact" };
                panel.told(Json::parse(&told.replace("SORT", sort)).unwrap().object().unwrap());
                panel.tick(1000.0);
                actions.into_iter().for_each(|action| panel.act(action));
                let said: Vec<_> = panel.asked().iter().map(|ask| ask.get("pictures").and_then(Json::text).unwrap_or_default().to_owned()).collect();
                // A browser's pictures are never recorded, so such a task is not offered
                let expected: &[&str] = if (kind, needed) == ("recording", "browser") { &[] } else { &[needed] };
                assert_eq!(said, expected, "{kind}");
            }
        }
    }

    #[test]
    fn each_request_has_a_number_of_its_own() {
        let mut panel = panel(41);
        let mut numbers = vec![capture(&mut panel), capture(&mut panel), report(&mut panel, 1000.0)];
        numbers.iter().for_each(|number| panel.answered(&collected(*number, "capture", "saved", "a-1")));
        panel.told(&tasks(&[("a", 1)]));
        numbers.push(discard(&mut panel));
        assert_eq!(numbers, [41, 42, 43, 44], "those of a recording and its stop stand in the test of a recording");
    }

    #[test]
    fn two_captures_answered_in_the_other_order_end_each_its_own_wait() {
        let mut panel = panel(1);
        let first = capture(&mut panel);
        panel.tick(1020.0);
        let second = capture(&mut panel);
        panel.answered(&collected(second, "capture", "saved", "a-3"));
        panel.told(&tasks(&[("a", 2)]));
        assert!(!has(&mut panel, 1020.0, "[Capture] [Discard Last]"), "the first is still being saved");
        panel.tick(1030.0);
        assert!(has(&mut panel, 1030.0, "No answer from LeafPeek about the capture for a after 30 seconds; check the core's log"));
        panel.answered(&collected(first, "capture", "saved", "a-2"));
        panel.told(&tasks(&[("a", 2)]));
        panel.tick(1051.0);
        let rows = shown(&mut panel, 1051.0);
        assert!(rows.contains(&"[Capture] [Discard Last]".to_owned()) && !rows.iter().any(|row| row.starts_with(NO_ANSWER)), "{rows:?}");
    }

    #[test]
    fn a_capture_saved_after_it_was_given_up_is_shown_and_ends_no_later_wait() {
        let mut panel = panel(1);
        let first = capture(&mut panel);
        panel.tick(1030.0);
        let second = capture(&mut panel);
        panel.answered(&collected(first, "capture", "saved", "a-2"));
        panel.told(&tasks(&[("a", 2)]));
        let rows = shown(&mut panel, 1031.0);
        assert!(rows.contains(&"saved a-2".to_owned()) && rows.contains(&"[Capture]".to_owned()), "{rows:?}");
        panel.answered(&collected(second, "capture", "saved", "a-3"));
        panel.told(&tasks(&[("a", 3)]));
        assert!(has(&mut panel, 1031.0, "[Capture] [Discard Last]"));
    }

    #[test]
    fn a_report_saved_after_it_was_given_up_is_shown_and_ends_no_later_wait() {
        let mut panel = panel(1);
        let first = report(&mut panel, 1000.0);
        panel.tick(1065.0);
        assert!(shown(&mut panel, 1065.0).iter().any(|row| row.starts_with(NO_ANSWER)));
        let second = report(&mut panel, 1066.0);
        panel.answered(&collected(first, "report", "saved", "report-1"));
        panel.told(&tasks(&[("a", 1)]));
        assert!(has(&mut panel, 1071.0, "saved report-1") && has(&mut panel, 1071.0, "Saving the report…"));
        panel.answered(&collected(second, "report", "saved", "report-2"));
        assert!(has(&mut panel, 1071.0, "[Report]"));
    }

    #[test]
    fn a_discard_done_after_it_was_given_up_is_shown_and_ends_no_later_wait() {
        let mut panel = panel(1);
        let first = discard(&mut panel);
        panel.tick(1060.0);
        assert!(shown(&mut panel, 1060.0).iter().any(|row| row.starts_with(NO_ANSWER)));
        let second = discard(&mut panel); // of the same result, so its name does not tell them apart
        panel.answered(&collected(first, "discard", "discarded", "a-1"));
        panel.told(&tasks(&[("a", 0)]));
        assert!(has(&mut panel, 1060.0, "discarded a-1") && has(&mut panel, 1060.0, "Discarding a-1…"));
        panel.answered(&collected(second, "discard", "refused", "a-1"));
        assert!(has(&mut panel, 1060.0, "[Capture]"));
    }

    #[test]
    fn a_recording_ends_with_its_own_answer_alone() {
        let mut panel = Panel::new(true, None, 1);
        let told = Json::from(tasks(&[("a", 1)])).written().replace(r#""kind": "capture""#, r#""kind": "recording""#).replace(r#""seconds": 0"#, r#""seconds": 60"#);
        panel.told(Json::parse(&told).unwrap().object().unwrap());
        panel.tick(1000.0);
        panel.act(Action::Start);
        panel.tick(1030.0); // given up
        panel.act(Action::Start);
        assert_eq!(asked(&mut panel), [("record".to_owned(), 1), ("record".to_owned(), 2)]);
        panel.answered(&collected(1, "record", "started", "a-2"));
        assert!(has(&mut panel, 1030.0, "starting the recording [Stop Recording]"));
        panel.answered(&collected(2, "record", "started", "a-3"));
        panel.answered(&collected(1, "record", "saved", "a-2"));
        assert!(has(&mut panel, 1035.0, "recording 0:05 of 1:00 [Stop Recording]"));
        panel.act(Action::Stop);
        assert_eq!(asked(&mut panel), [("stop".to_owned(), 3)]);
        panel.answered(&collected(2, "record", "saved", "a-3"));
        assert!(has(&mut panel, 1035.0, "[Start Recording]"));
    }

    #[test]
    fn an_answer_to_an_earlier_run_is_shown_and_ends_no_wait() {
        let mut panel = panel(5000);
        capture(&mut panel);
        let answer = collected(7, "capture", "saved", "a-2");
        let without: Object = answer.iter().filter(|(name, _)| *name != "number").map(|(name, value)| (name, value.clone())).collect();
        for answer in [answer, without] {
            panel.answered(&answer);
            panel.told(&tasks(&[("a", 2)]));
            assert!(has(&mut panel, 1000.0, "saved a-2") && has(&mut panel, 1000.0, "[Capture]"));
        }
    }

    #[test]
    fn what_does_not_fit_these_pictures_is_counted_by_its_reason() {
        let kinds = [
            ("a", "capture", "null", "any"),
            ("b", "capture", "null", "browser"),
            ("c", "capture", "null", "exact"),
            ("d", "recording", "null", "exact"),
            ("e", "recording", "null", "any"),
        ];
        let others = [("f", "recording", "\"mac\"", "exact"), ("g", "capture", "\"mac\"", "browser"), ("h", "capture", "\"windows\"", "any")];
        let listed = |(id, kind, platform, pictures): &(&str, &str, &str, &str)| {
            let one = Json::from(tasks(&[(id, 0)])).get("tasks").unwrap().list().unwrap()[0].written();
            Json::parse(&one.replace("\"capture\"", &format!("\"{kind}\"")).replace("null, \"count\"", &format!("{platform}, \"pictures\": \"{pictures}\", \"count\""))).unwrap()
        };
        let every: Vec<Json> = kinds.iter().chain(&others).map(listed).collect();
        let message = |pictures: &str| tasks(&[]).with("tasks", every.clone()).with("pictures", pictures);
        let told = |from: &str, pictures: &str| {
            let mut panel = Panel::new(true, Some(from), 1);
            panel.told(&message(pictures));
            let ids = panel.tasks().iter().map(|listed| listed.task.id.as_str()).collect::<String>();
            let rows = shown(&mut panel, 1.0).into_iter().filter(|row| row.starts_with("Not shown")).collect::<Vec<_>>();
            (ids, rows)
        };
        let row = |text: &str| format!("Not shown: {text}");
        let browser = [row("2 tasks for Mac"), row("2 recordings, which only leafpeek run makes"), row("1 task for exact pictures, which only leafpeek run has")];
        assert_eq!(told("windows", "browser"), ("abh".to_owned(), browser.to_vec()));
        assert_eq!(told("windows", "exact"), ("acdeh".to_owned(), vec![row("2 tasks for Mac"), row("1 task for a browser's pictures")]));
        assert_eq!(told("mac", "exact"), ("acdef".to_owned(), vec![row("1 task for Windows"), row("2 tasks for a browser's pictures")]));
    }

    #[test]
    fn when_nothing_fits_it_says_so() {
        let mut panel = Panel::new(true, Some("windows"), 1);
        let needs = Json::from(tasks(&[("a", 0)])).written().replace("\"platform\": null", "\"platform\": null, \"pictures\": \"exact\"");
        panel.told(&Json::parse(&needs).unwrap().object().unwrap().clone().with("pictures", "browser"));
        let rows = ["[Report]", "No collection tasks for these pictures.", "Not shown: 1 task for exact pictures, which only leafpeek run has"];
        assert_eq!(shown(&mut panel, 1.0), rows);
    }
}
