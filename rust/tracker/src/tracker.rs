//! The plugin's memory: the session, its files, and what it asks of the player. Follows `Tracker` in `main.py`; what it draws is in `panel` and `card`.

use std::io;
use std::path::PathBuf;
use std::sync::Arc;

use files::{Files, as_text, reason};
use types::protocol::{Current, Event, State};
use types::{Json, Object};

use crate::looks::{TABS, ends};
use crate::session::Session;

const SAVE_EVERY: f64 = 10.0; // seconds
/// Seconds for which events from before the click on End may still arrive.
const LATE: f64 = 2.0;
/// Seconds after End in which the inventory can be shown once more.
const WAIT_FOR: f64 = 60.0;

/// What a click on one of its buttons does.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Action {
    Start,
    Clear,
    Pause,
    Resume,
    End,
    Finish,
    NotNow,
}

/// What the tracker is told of the world outside, and never asks for itself.
#[derive(Clone)]
pub struct Outside {
    pub files: Arc<dyn Files>,
    /// The date and time now with its zone, to the second, as in "2026-12-27T19:58:07-05:00".
    pub date: Arc<dyn Fn() -> String + Send + Sync>,
    /// Whether this runs inside a web page.
    pub web_page: bool,
}

pub struct Tracker {
    outside: Outside,
    folder: PathBuf,
    pub(crate) session: Option<Session>,
    /// Counts the sessions, so that one is told from the next.
    pub(crate) session_number: u64,
    pub(crate) ended: bool,
    pub(crate) now: f64,
    /// The accepted EXP at the last drawing, if it was not up to date.
    old_exp: Option<Current>,
    /// Whether pictures of the game arrived at the last drawing. The events do not tell it to a plugin that started later than they came.
    pictures: bool,
    saved_at: f64,
    /// When an ended session is added to the file.
    write_at: Option<f64>,
    /// The click on End.
    ended_at: f64,
    /// The same as a date, for the file.
    ended_date: String,
    /// After End: the tabs to be shown once more, with their ends that were seen before.
    waits_for: Vec<(&'static str, [bool; 3])>,
    /// After End: whether what is shown of the inventory still counts.
    looks_on: bool,
    /// When the panel began to ask for the inventory.
    pub(crate) asks_since: Option<f64>,
    /// Whether some of it had been shown by then.
    pub(crate) asks_again: bool,
    /// Whether the player clicked `Not now` in this session.
    not_now: bool,
    pub(crate) notice: String,
    /// False when current.json could not be opened, or was damaged and could not be moved aside, so it must not be written over.
    keeps: bool,
    pub(crate) unread: crate::panel::Unread,
    pub(crate) found: crate::panel::Found,
    pub(crate) per_hour: Option<crate::card::PerHour>,
}

impl Tracker {
    pub fn new(outside: Outside) -> Self {
        Self {
            outside,
            folder: PathBuf::new(),
            session: None,
            session_number: 0,
            ended: true,
            now: 0.0,
            old_exp: None,
            pictures: true,
            saved_at: 0.0,
            write_at: None,
            ended_at: 0.0,
            ended_date: String::new(),
            waits_for: Vec::new(),
            looks_on: false,
            asks_since: None,
            asks_again: false,
            not_now: false,
            notice: String::new(),
            keeps: true,
            unread: crate::panel::Unread::default(),
            found: crate::panel::Found::default(),
            per_hour: None,
        }
    }

    pub(crate) fn in_a_web_page(&self) -> bool {
        self.outside.web_page
    }

    /// The folder's files are known from here on. A session that was kept goes on, paused.
    pub fn open(&mut self, folder: PathBuf) {
        self.folder = folder;
        let current = self.folder.join("current.json");
        let data = match self.outside.files.read(&current) {
            Ok(data) => data,
            Err(error) if error.kind() == io::ErrorKind::NotFound => return, // there is none
            Err(error) => {
                // It is there, but it cannot be opened (no permission, say): what it holds is not known
                self.keeps = false;
                self.notice = format!("the kept session could not be opened ({}); it is not written over this run", reason(&error));
                return;
            }
        };
        let saved = std::str::from_utf8(&data).ok().and_then(|text| Json::parse(text).ok());
        if let Some((saved, session)) = saved.and_then(|saved| Session::of_json(&saved).map(|session| (saved, session))) {
            self.begin_with(session);
            self.notice = "kept from before; click Resume to go on".to_owned();
            if let (Some(started), Some(ended)) = (saved.get("started").and_then(Json::text), saved.get("ended").and_then(Json::text).filter(|ended| !ended.is_empty())) {
                self.write_ended(started, ended);
            }
            return;
        }
        self.notice = match plugin::set_aside(&*self.outside.files, &current) {
            Ok(moved) => format!("the kept session could not be read; it is kept as {}", moved.file_name().unwrap_or_default().to_string_lossy()),
            Err(error) => {
                self.keeps = false;
                format!("the kept session could not be read or moved aside ({}); it is not written over this run", reason(&error))
            }
        };
    }

    fn begin_with(&mut self, session: Session) {
        self.session_number += 1;
        (self.session, self.ended) = (Some(session), false);
    }

    /// LeafPeek stopped after the click on End and before the session was in the file, or before its kept copy was gone. Follows `_write_ended`.
    fn write_ended(&mut self, started: &str, ended: &str) {
        self.ended = true;
        self.ended_date = ended.to_owned();
        self.notice.clear();
        if self.is_last(started, ended) {
            _ = self.outside.files.remove(&self.folder.join("current.json")); // it is only tried again the next time
            self.session = None;
            return;
        }
        self.write_at = Some(f64::NEG_INFINITY);
        self.write();
        if self.write_at.is_some() {
            self.write_at = Some(f64::NEG_INFINITY); // at the first drawing
        } else {
            self.session = None;
        }
    }

    /// Whether the last line of the file is this session's. Not where there is no file, or where that line is not one of ours.
    fn is_last(&self, started: &str, ended: &str) -> bool {
        let Ok(data) = self.outside.files.read(&self.folder.join("sessions.jsonl")) else { return false };
        let data = data.strip_suffix(b"\n").unwrap_or(&data);
        let data = data.strip_suffix(b"\r").unwrap_or(data);
        let last = data.rsplit(|byte| matches!(byte, b'\n' | b'\r')).next().unwrap_or_default();
        let Some(last) = std::str::from_utf8(last).ok().and_then(|last| Json::parse(last).ok()) else { return false };
        let has = |name, text| last.get(name).and_then(Json::text) == Some(text);
        has("started", started) && has("ended", ended)
    }

    /// The end of the plugin. Keeps the session for the next time, paused. One that is paused already was kept then.
    pub fn close(&mut self) {
        self.write();
        if !self.ended && self.session.as_ref().is_some_and(|session| session.running_since.is_some()) {
            self.pause();
        }
    }

    /// A click on one of its buttons.
    pub fn act(&mut self, action: Action) {
        match action {
            Action::Start => self.start(),
            Action::Clear => {
                // Takes an ended session off the screen. It stays in the file
                self.write();
                if self.write_at.is_none() {
                    self.session = None;
                }
            }
            Action::Pause => {
                self.clicked();
                self.pause();
            }
            Action::Resume => {
                self.notice.clear();
                self.go_on();
            }
            Action::End => self.end(),
            Action::Finish => self.finish(),
            Action::NotNow => {
                self.clicked();
                (self.asks_since, self.not_now) = (None, true);
            }
        }
    }

    fn clicked(&mut self) {
        if let Some(session) = &mut self.session {
            session.clicked(self.now);
        }
    }

    fn start(&mut self) {
        self.write();
        if self.write_at.is_some() {
            return; // the last session could not be saved yet, and would be lost
        }
        self.begin_with(Session::new((self.outside.date)()));
        self.not_now = false;
        self.go_on();
    }

    /// The session runs from now on.
    fn go_on(&mut self) {
        if let Some(session) = &mut self.session {
            session.resume(self.now, self.old_exp.clone(), self.pictures);
        }
        self.ask();
    }

    /// Follows `_pause`.
    fn pause(&mut self) {
        if let Some(session) = &mut self.session {
            session.pause(self.now);
            session.forget(false);
            self.keep();
        }
    }

    /// Not again in this session once the player said `Not now` and never showed a tab: they do not want to. Follows `_ask`.
    fn ask(&mut self) {
        let looked = self.session.as_ref().is_some_and(|session| session.things.looked());
        self.asks_since = if self.not_now && !looked { None } else { Some(self.now) };
        self.asks_again = looked;
    }

    fn end(&mut self) {
        let Some(session) = self.session.as_mut().filter(|_| !self.ended) else { return };
        session.clicked(self.now);
        session.pause(self.now);
        // A tab that was not seen since comparing last began anew has nothing that a look at it could be compared with.
        let before = session.things.bags.iter().map(|(tab, bag)| (tab, ends(bag, f64::NEG_INFINITY)));
        self.waits_for = before.filter(|(_, ends)| ends.contains(&true)).collect();
        for (_, bag) in session.things.bags.iter_mut() {
            bag.ending = true;
        }
        self.ended = true;
        self.notice.clear();
        (self.ended_at, self.ended_date) = (self.now, (self.outside.date)());
        self.looks_on = !self.waits_for.is_empty();
        self.write_at = Some(self.now + if self.looks_on { WAIT_FOR } else { LATE });
        self.keep();
    }

    /// Ends the wait for the inventory after End.
    fn finish(&mut self) {
        if !self.waits_for.is_empty() {
            self.waits_for.clear();
            self.write_at = Some((self.ended_at + LATE).max(self.now));
        }
    }

    /// The tabs whose ends were not all seen once more. A tab that then fitted the window can need scrolling now, and the other way round. None when
    /// it does not wait for any. Follows `_still_waits_for`.
    pub(crate) fn still_waits_for(&self) -> Option<Vec<&'static str>> {
        if self.waits_for.is_empty() {
            return None;
        }
        let done = |tab: &str, before: &[bool; 3]| {
            let bag = self.session.as_ref().and_then(|session| session.things.bags.iter().find(|(one, _)| *one == tab));
            let now = bag.map_or([false; 3], |(_, bag)| ends(bag, self.ended_at));
            matches!(now, [true, ..] | [_, true, true]) || before.iter().zip(now).all(|(before, now)| !before || now)
        };
        Some(self.waits_for.iter().filter(|(tab, before)| !done(tab, before)).map(|(tab, _)| *tab).collect())
    }

    /// Adds an ended session to the file, or tries again later. Follows `_write`.
    fn write(&mut self) {
        if self.write_at.is_none() {
            return;
        }
        self.waits_for.clear();
        self.looks_on = false;
        let line = self.to_keep().written_in_letters() + "\n";
        let current = self.folder.join("current.json");
        let written = self.outside.files.append_line(&self.folder.join("sessions.jsonl"), line.as_bytes()).and_then(|()| {
            self.write_at = None;
            self.notice.clear();
            match if self.keeps { self.outside.files.remove(&current) } else { Ok(()) } {
                Err(error) if error.kind() == io::ErrorKind::NotFound => Ok(()),
                removed => removed,
            }
        });
        if let Err(error) = written {
            self.not_saved(&error);
        }
    }

    fn not_saved(&mut self, error: &io::Error) {
        self.notice = format!("could not save the session: {}", reason(error));
        if self.write_at.is_some() {
            self.write_at = Some(self.now + SAVE_EVERY);
        }
    }

    pub fn add(&mut self, event: &Event) {
        if self.session.is_none() || self.ended && self.write_at.is_none() {
            return;
        }
        if event.kind == "stint_started" {
            // Another character's inventory, or perhaps one that was changed meanwhile
            if let Some(session) = &mut self.session {
                session.forget(true);
            }
            self.looks_on = false;
            self.ask();
            self.finish();
        }
        if let Some(session) = &mut self.session {
            session.add(event);
        }
    }

    /// Follows `_to_keep`.
    fn to_keep(&mut self) -> Json {
        let mut kept = self.session.as_mut().map(|session| session.to_json(self.now)).unwrap_or_default();
        if self.ended {
            kept.set("ended", self.ended_date.as_str());
        }
        kept.into()
    }

    /// So that a crash does not lose the session. Follows `_keep`.
    fn keep(&mut self) {
        self.saved_at = self.now;
        if !self.keeps {
            return;
        }
        let (new, text) = (self.folder.join("current.json.new"), self.to_keep().written_in_letters());
        let files = &self.outside.files;
        match files.write(&new, &as_text(&text)).and_then(|()| files.replace(&new, &self.folder.join("current.json"))) {
            Ok(()) if self.notice.starts_with("could not save") => self.notice.clear(),
            Ok(()) => {}
            Err(error) => self.not_saved(&error),
        }
    }

    /// What of a drawing changes the session, before anything is drawn: the first half of Python's `rows`. `settings` are the plugin's.
    pub(crate) fn take_in(&mut self, state: &State, settings: &Object) {
        self.now = state.time;
        let minutes = settings.get("away_after_minutes").and_then(Json::number).unwrap_or(2.0);
        let away_after = settings.get("pause_when_away").and_then(Json::truth).unwrap_or(true).then_some(minutes * 60.0);
        let exp_now = state.values.get("exp");
        self.pictures = state.picture_time.is_some() || state.values.iter().any(|(_, value)| value.visible); // an older LeafPeek sends no `picture_time`
        // `visible` says only that it was read, also when the reading was not accepted (design 7.3). It is what is left without `picture_time`: when no
        // picture arrives, where nothing is visible, or with an older LeafPeek. No EXP at all is not an old one, since the first one accepted is no gain.
        self.old_exp = exp_now.filter(|exp| !state.picture_time.map_or(exp.visible, |picture| exp.read_at >= picture)).cloned();
        let Some(session) = &mut self.session else { return };
        if self.pictures {
            session.picture(state.picture_time.unwrap_or(state.time));
        } else {
            session.no_picture(self.now);
        }
        if let Some(exp) = exp_now {
            session.exp_read(exp);
        }
        let running = session.running_since.is_some();
        if session.watch(state, away_after) {
            self.keep(); // so that a crash loses nothing of what was just taken off
        }
        let Some(session) = &mut self.session else { return };
        if session.waits() && self.asks_since.is_some() {
            self.asks_since = Some(self.now); // the player shall have the whole time to see it once they are back
        }
        session.things.see(state, running || self.looks_on);
        if session.things.looks.shop_open(self.now) {
            self.finish();
            self.ask(); // shown once it is closed
        }
        if self.still_waits_for().is_some_and(|tabs| tabs.is_empty()) {
            self.finish();
        }
        if (!self.ended && running || !self.waits_for.is_empty()) && self.now - self.saved_at >= SAVE_EVERY {
            self.keep();
        }
        if self.write_at.is_some_and(|at| self.now >= at) {
            self.write();
        }
    }

    /// The session for programs and web pages.
    pub fn data(&mut self) -> Json {
        let status = self.status();
        match &mut self.session {
            Some(session) => session.to_json(self.now).with("status", status).into(),
            None => Json::Null,
        }
    }

    /// Follows `_status`.
    pub(crate) fn status(&self) -> &'static str {
        match &self.session {
            _ if self.ended => "ended",
            Some(session) if session.running_since.is_some() => {
                if session.waits() {
                    "waits"
                } else {
                    "running"
                }
            }
            _ => "paused",
        }
    }

    /// The lines for the plugin's log since the last call.
    pub fn log(&mut self) -> Vec<String> {
        self.session.as_mut().map(|session| std::mem::take(&mut session.log)).unwrap_or_default()
    }

    /// How many tabs there are is fixed; whether all of them were seen from the start on.
    pub(crate) fn all_from_the_start(session: &Session) -> bool {
        session.things.bags.iter().filter(|(_, bag)| bag.from_the_start()).count() == TABS.len()
    }
}
