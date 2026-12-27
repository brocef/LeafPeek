//! What reads a plugin's lines, checks its drawings and refuses them: the same for a program and for a direct call. Follows the part of `_Process`
//! that its reading and its checking thread share.
//!
//! A `draw` waits in a box of one place until it is checked; a newer one replaces it unchecked, so the newest drawing never waits behind older ones.
//! Between two of the host's steps (`stepped`) a program's reader reads at most `MOST_LINES` lines, or stops once it has read `LONGEST` bytes, and at
//! most `MOST_CHECKS` drawings are checked. A step renews those limits only within `MOST_SHARE` of the host's time. That keeps a plugin that writes
//! without end from taking the computer from the engine (design section 12.5).

use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::time::Duration;

use types::Json;

use super::run::OnCollect;
use super::{Drawing, LONGEST, Manifest, PART, VERSION, locked};
use crate::given::{Clock, Hide, Level, Log, say};
use crate::settings::Group;

/// Lines read and parsed; a plugin that writes more waits on its full pipe until the next renewal.
const MOST_LINES: i64 = 1_000;
/// Drawings checked. Two, not one: a click wakes the host, and that one step passes the click and sends the state, so a plugin answering both writes two
/// drawings in it; with one check the second would wait a step, and the plugin stay a step behind.
const MOST_CHECKS: usize = 2;
/// The share of the host's time that a run's reading and checking may take: about a fifth of a core.
const MOST_SHARE: f64 = 0.2;

pub struct Intake {
    title: String,
    name: String,
    groups: Vec<Group>,
    on_collect: OnCollect,
    hide: Option<Hide>,
    log: Log,
    clock: Clock,
    shared: Mutex<Shared>,
    /// Every thread of a run waits on this one, each for its own test, and every change wakes all of them.
    changed: Condvar,
}

/// What a run's threads share.
#[derive(Default)]
pub(super) struct Shared {
    pub ending: bool,
    /// The program's output has ended.
    pub reading_done: bool,
    drawing: Arc<Drawing>,
    refused: String,
    /// The newest `draw` not checked yet.
    newest: Option<Json>,
    // How much may still be done until the next renewal: nothing until the first
    checks_left: usize,
    lines_left: i64,
    bytes_left: i64,
    /// Seconds spent parsing, handling `collect` and checking since the last renewal.
    work: f64,
    /// The step's `now` at the last renewal.
    renewed_at: Option<f64>,
    /// Over the run.
    lines_read: usize,
    /// It has taken a drawing and is checking it.
    checking: bool,
    /// Drawings replaced in the box before they were checked, over the run.
    pub dropped: usize,
}

impl Shared {
    pub fn room(&self) -> bool {
        self.lines_left > 0 && self.bytes_left > 0
    }

    fn can_check(&self) -> bool {
        self.newest.is_some() && self.checks_left > 0
    }
}

impl Intake {
    pub fn new(manifest: &Manifest, on_collect: OnCollect, hide: Option<Hide>, log: Log, clock: Clock) -> Self {
        Self {
            title: manifest.title.clone(),
            name: manifest.name.clone(),
            groups: manifest.groups.clone(),
            on_collect,
            hide,
            log,
            clock,
            shared: Mutex::default(),
            changed: Condvar::new(),
        }
    }

    pub fn drawing(&self) -> Arc<Drawing> {
        locked(&self.shared).drawing.clone()
    }

    /// Why its last drawing was refused, until one is accepted.
    pub fn refused(&self) -> String {
        locked(&self.shared).refused.clone()
    }

    pub(super) fn shared(&self) -> MutexGuard<'_, Shared> {
        locked(&self.shared)
    }

    pub(super) fn change(&self, change: impl FnOnce(&mut Shared)) {
        change(&mut locked(&self.shared));
        self.changed.notify_all();
    }

    pub(super) fn wait_until(&self, test: impl Fn(&Shared) -> bool) -> MutexGuard<'_, Shared> {
        self.changed.wait_while(locked(&self.shared), |shared| !test(shared)).unwrap_or_else(PoisonError::into_inner)
    }

    /// For comparing hosts: waits until the plugin has written so many lines over the run and the newest drawing among them is checked, at most so many seconds.
    pub fn answered(&self, lines: usize, longest: f64) -> bool {
        let longest = Duration::try_from_secs_f64(longest).unwrap_or(Duration::MAX);
        let waiting = |shared: &mut Shared| shared.lines_read < lines || shared.newest.is_some() || shared.checking;
        !waiting(&mut self.changed.wait_timeout_while(locked(&self.shared), longest, waiting).unwrap_or_else(PoisonError::into_inner).0)
    }

    /// The host has stepped, at `now` on its clock: renews the limits, unless the work since the last renewal took more than `MOST_SHARE` of the time
    /// since then; a later step renews them then. It never waits.
    pub fn stepped(&self, now: f64) {
        self.change(|shared| {
            if shared.renewed_at.is_none_or(|before| shared.work <= MOST_SHARE * (now - before)) {
                (shared.checks_left, shared.lines_left, shared.bytes_left) = (MOST_CHECKS, MOST_LINES, LONGEST as i64);
                (shared.work, shared.renewed_at) = (0.0, Some(now));
            }
        });
    }

    /// One line from the plugin (cut at `LONGEST` bytes). A `draw` goes in the box, replacing one not checked yet; a `collect` is handled at once; a line that is
    /// too long or not readable is refused at once and leaves the box alone; a message of a type the host does not know is ignored (a later plugin may
    /// send more).
    pub fn read_line(&self, line: &[u8]) {
        self.read_long_line(line, 0.0, 0);
    }

    /// `dropping` is the time spent reading the rest of a line that is too long, and `dropped` its bytes: both count like the line's own.
    pub(super) fn read_long_line(&self, line: &[u8], dropping: f64, dropped: usize) {
        let start = (self.clock)();
        let message = if line.len() == LONGEST && !line.ends_with(b"\n") {
            Err("the drawing was too long")
        } else {
            let message = Json::parse_bytes(line).ok().filter(|message| message.get("type").is_some_and(|kind| matches!(kind, Json::Text(_) | Json::HalfLetter(_))));
            message.ok_or("the drawing was not readable")
        };
        let kind = message.as_ref().ok().and_then(|message| message.get("type")).and_then(Json::text);
        if let (Some("collect"), Ok(message)) = (kind, &message) {
            (self.on_collect)(message);
        }
        let (draws, spent) = (kind == Some("draw"), (self.clock)() - start);
        let why = message.as_ref().err().copied();
        {
            let mut shared = locked(&self.shared);
            shared.work += spent + dropping;
            shared.lines_left -= 1;
            shared.lines_read += 1;
            shared.bytes_left -= (line.len() + dropped) as i64;
            if let (true, Ok(message)) = (draws, message) {
                if shared.newest.replace(message).is_some() {
                    shared.dropped += 1;
                } else {
                    self.changed.notify_all(); // only then: a flood wakes the others once a check, not once a line
                }
            }
        }
        if let Some(why) = why {
            let news = self.refusal(&mut locked(&self.shared), why);
            self.tell(news);
        }
    }

    /// For a thread of its own: checks the drawing in the box whenever there is one and a check is left. Once the output has ended, a drawing still in the
    /// box is checked even with no check left (no renewal may come for a run whose program has ended). It stops when the run ends.
    pub(super) fn check(&self) {
        loop {
            let last = {
                let shared = self.wait_until(|shared| shared.ending || shared.reading_done || shared.can_check());
                if shared.ending {
                    return;
                }
                !shared.can_check()
            };
            self.check_once(last);
            if last {
                return;
            }
        }
    }

    /// Checks the drawing in the box, if there is one and a check is left, or `last`. Whether there was one.
    pub fn check_once(&self, last: bool) -> bool {
        let message = {
            let mut shared = locked(&self.shared);
            if shared.checks_left == 0 && !last {
                return false;
            }
            let Some(message) = shared.newest.take() else { return false };
            shared.checks_left = shared.checks_left.saturating_sub(1);
            shared.checking = true;
            message
        };
        let start = (self.clock)();
        let mut drawing = Drawing::of(&message, &self.groups);
        if let Some(hide) = &self.hide {
            drawing = drawing.map(|drawing| drawing.with_texts(&|text| hide(text, true)));
        }
        let news = {
            let mut shared = locked(&self.shared);
            shared.work += (self.clock)() - start;
            shared.checking = false;
            match drawing {
                Ok(drawing) => {
                    (shared.drawing, shared.refused) = (Arc::new(drawing), String::new());
                    None
                }
                Err(why) => self.refusal(&mut shared, &why),
            }
        };
        self.changed.notify_all(); // for who waits in `answered`
        self.tell(news);
        true
    }

    /// Keeps the last good drawing, and says why this one was refused, in the plugin's problem. `why` never quotes what the plugin sent. The text for the core's
    /// log, once each time it goes from an accepted drawing (or its start) to a refused one.
    fn refusal(&self, shared: &mut Shared, why: &str) -> Option<String> {
        let text = format!("{}'s drawing was refused: {why} (LeafPeek {VERSION})", self.title);
        std::mem::replace(&mut shared.refused, text.clone()).is_empty().then_some(text)
    }

    fn tell(&self, news: Option<String>) {
        if let Some(news) = news {
            say(&self.log, Level::Warning, PART, format!("the plugin {}: {news}", self.name));
        }
    }
}
