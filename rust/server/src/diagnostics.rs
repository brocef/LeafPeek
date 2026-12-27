//! What `leafpeek run` keeps by itself: recordings of some moments, and pictures of reading that fails. Follows `leafpeek/host/diagnostics.py`.
//!
//! Python's `Watcher` asks the engine and the recordings by itself. Here it is told what it needs of one moment (`Seen`) and says what to keep (`Keep`):
//! whoever runs it saves that, away from the thread that the overlay waits for.

use std::collections::HashMap;

use engine::Event;

/// The reason of a panel that was found and not read, since nobody needs what stands in it.
const NOT_NEEDED: &str = "not_needed";
/// Seconds for which the level must be unreadable; the mouse pointer can rest on it for a while.
const UNREAD: f64 = 5.0;
/// Seconds between two recordings of an unreadable level.
const APART: f64 = 600.0;
/// Seconds for which the overlay says what the Capture button did.
const CAPTURE_SHOWN: f64 = 5.0;
/// Seconds between two pictures of the message area.
const MESSAGES_APART: f64 = 60.0;
/// Seconds for which reading must fail before a debug picture is saved, and between two pictures of the same failure.
const FAILING: f64 = 5.0;
const PICTURES_APART: f64 = 60.0;
/// The events that `Watcher::step` is to be told of.
pub const EVENTS: [&str; 4] = ["new_item", "item_not_in_table", "level_up", "died"];

/// The readers that have an area, in their order, each with the reason why it read nothing.
pub type Areas<'a> = [(&'a str, &'a str)];
/// What fails, and why.
pub type Failed = Vec<(String, String)>;

fn reason_of<'a>(areas: &Areas<'a>, name: &str) -> Option<&'a str> {
    areas.iter().find(|(known, _)| *known == name).map(|(_, reason)| *reason)
}

/// Notices what is worth a recording.
#[derive(Default)]
pub struct Moments {
    /// Since when the level cannot be read.
    since: Option<f64>,
    told: bool,
    /// When one was last found.
    last: Option<f64>,
}

impl Moments {
    pub fn of(&mut self, events: &[Event], areas: &Areas, now: f64) -> Vec<String> {
        let mut found: Vec<_> = events.iter().filter(|event| matches!(event.kind, "level_up" | "died")).map(|event| event.kind.replace('_', "-")).collect();
        let (badge, exp) = (reason_of(areas, "level_badge"), reason_of(areas, "exp_text"));
        let Some(badge) = badge.filter(|_| exp == Some("")) else {
            self.since = None; // the status bar is away or covered, which says nothing about the level
            return found;
        };
        if badge.is_empty() {
            (self.since, self.told) = (None, false);
            return found;
        }
        let since = *self.since.get_or_insert(now);
        if !self.told && now - since >= UNREAD && self.last.is_none_or(|last| now - last >= APART) {
            (self.told, self.last) = (true, Some(now));
            found.push("new-level-digit".to_string());
        }
        found
    }
}

/// Since when something could not be read.
struct Unread {
    /// When it began to fail; it has not been read since, but it can have been closed.
    since: f64,
    /// Its panel is closed now, and since when.
    closed: Option<f64>,
    /// For how many seconds it was closed before, which do not count.
    left_out: f64,
}

/// Notices when something could not be read for several seconds without a break. The time in which a panel is closed is left out.
#[derive(Default)]
pub struct Failures {
    unread: HashMap<String, Unread>,
    saved: HashMap<String, f64>,
}

impl Failures {
    /// What fails now and why, if that is worth a picture. `areas` is None when there is no picture of the game, or none that may be saved: one from
    /// before play, or from before the window's first status bar. What fails then would count as saved without a picture.
    pub fn of(&mut self, areas: Option<&Areas>, now: f64) -> Failed {
        let Some(areas) = areas else {
            self.unread.clear();
            return Vec::new();
        };
        let bar = reason_of(areas, "exp_text").is_some();
        // What nobody needs was not read, which is no failure, and it ends the time of an earlier one: it counts as nothing wrong
        let mut reasons: Vec<_> = areas.iter().map(|&(name, reason)| (name, if reason == NOT_NEEDED { "" } else { reason })).collect();
        let of_bar = if bar { "" } else { "not found" };
        match reasons.iter_mut().find(|(name, _)| *name == "status_bar") {
            Some((_, reason)) => *reason = of_bar,
            None => reasons.push(("status_bar", of_bar)),
        }
        for (name, one) in &mut self.unread {
            if reason_of(&reasons, name).is_some() {
                one.left_out += now - one.closed.take().unwrap_or(now);
            } else if bar {
                one.closed.get_or_insert(now); // the status bar is there, so the panel is closed
            }
        }
        // What has no place in this picture, because the status bar is away, keeps its time: it has not been read since.
        self.unread.retain(|name, _| reason_of(&reasons, name) != Some(""));
        // Some names can never be read for sure, and the player can move windows over the edge
        reasons.retain(|(_, reason)| !matches!(*reason, "" | "ambiguous" | "off_screen"));
        for (name, _) in &reasons {
            let one = self.unread.entry(name.to_string()).or_insert(Unread { since: now, closed: None, left_out: 0.0 });
            let not_saved = self.saved.get(*name).is_none_or(|&saved| saved < one.since && now - saved >= PICTURES_APART);
            if now - one.since - one.left_out >= FAILING && not_saved {
                self.saved.extend(reasons.iter().map(|(name, _)| (name.to_string(), now)));
                return reasons.iter().map(|(name, reason)| (name.to_string(), reason.to_string())).collect();
            }
        }
        Vec::new()
    }
}

/// What `Watcher` is told of one moment. Everything about reading is of one picture.
pub struct Seen<'a> {
    pub now: f64,
    /// Those of `EVENTS` since the last step.
    pub events: &'a [Event],
    pub areas: &'a Areas<'a>,
    /// The lines that the accepted value `gain_unread` names, when the last picture showed it.
    pub gain_unread: &'a [String],
    /// There is a newest picture, and it shows the game in play: a status bar was seen in this window, and no screen from before play.
    pub in_play: bool,
    /// There is a picture that was read and shows play (`Clips.latest_in_play`).
    pub picture: bool,
    /// The message area has a place (`gain_lines`).
    pub messages: bool,
    /// The settings of these names; a missing one counts as true.
    pub debug_pictures: bool,
    pub record_moments: bool,
    /// A recording is being saved, or the last one failed.
    pub recording: bool,
}

/// What is to be kept, in this order.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Keep {
    /// A recording with this name; of everything until LeafPeek ends, when `all`.
    Recording { what: String, all: bool },
    /// The newest picture that was read and shows play, whole or the message area alone. `said` is for the log when `failed` holds text read from the
    /// game, which no log may keep.
    Picture { failed: Failed, messages: bool, said: Option<String> },
}

impl Keep {
    /// What the log says of a picture once it is saved under this name.
    pub fn line(&self, name: &str) -> String {
        let said = match self {
            Self::Recording { what, .. } => what.clone(),
            Self::Picture { said: Some(said), .. } => said.clone(),
            Self::Picture { failed, .. } => failed.iter().map(|(name, reason)| format!("{name} {reason}")).collect::<Vec<_>>().join(", "),
        };
        format!("a debug picture was saved: {name} ({said})")
    }
}

#[derive(Default)]
pub struct Watcher {
    /// Everything is recorded.
    record: bool,
    moments: Moments,
    failures: Failures,
    /// When the message area was last saved.
    message_saved: Option<f64>,
}

impl Watcher {
    pub fn new(record: bool) -> Self {
        Self { record, ..Self::default() }
    }

    pub fn step(&mut self, seen: &Seen) -> Vec<Keep> {
        let (now, mut keep) = (seen.now, Vec::new());
        for event in seen.events {
            let item = event.get("item").and_then(types::Data::text).unwrap_or_default();
            let failed = |what: &str| vec![(what.to_string(), item.to_string())];
            if event.kind == "new_item" && event.get("seen_in").and_then(types::Data::text) == Some("message") && item.ends_with("...") {
                self.picture(seen, failed("item"), &mut keep); // the monsters in it help to find out what dropped
            } else if event.kind == "item_not_in_table" {
                self.messages(seen, failed("item_not_in_table"), None, &mut keep);
            }
        }
        if !seen.gain_unread.is_empty() && self.message_saved.is_none_or(|saved| now - saved >= MESSAGES_APART) {
            // At most once a minute, since on busy backgrounds about one item line in ten cannot be read
            let said = format!("gain_unread: {} lines could not be read", seen.gain_unread.len());
            self.messages(seen, vec![("gain_unread".to_string(), seen.gain_unread.join(", "))], Some(said), &mut keep);
        }
        if self.record && !seen.recording {
            keep.push(Keep::Recording { what: "run".to_string(), all: true });
        }
        let moments = self.moments.of(seen.events, seen.areas, now); // asked even when nothing is recorded, so that it knows what was seen
        if seen.record_moments {
            keep.extend(moments.into_iter().map(|what| Keep::Recording { what, all: false }));
        }
        let failed = self.failures.of(seen.in_play.then_some(seen.areas), now);
        if !failed.is_empty() {
            self.picture(seen, failed, &mut keep);
        }
        keep
    }

    /// A picture of the message area alone: an item the table does not have, or a line that could not be read.
    fn messages(&mut self, seen: &Seen, failed: Failed, said: Option<String>, keep: &mut Vec<Keep>) {
        if seen.debug_pictures && seen.messages && seen.picture {
            self.message_saved = Some(seen.now);
            keep.push(Keep::Picture { failed, messages: true, said });
        }
    }

    fn picture(&self, seen: &Seen, failed: Failed, keep: &mut Vec<Keep>) {
        if seen.debug_pictures && seen.picture {
            keep.push(Keep::Picture { failed, messages: false, said: None });
        }
    }
}

/// What the overlay shows of what is saved, and its tone: a capture saved, or a recording being saved, is `info`; a save that failed is `bad`. Empty when
/// there is nothing to show. `captured`: what the Capture button's save told ("saved ...", "saving ...", or what went wrong), and how many seconds ago.
pub fn notice(captured: (&str, f64), saving: &str, failed: &str) -> (String, &'static str) {
    let (told, ago) = captured;
    if !told.is_empty() && ago < CAPTURE_SHOWN {
        let well = told.starts_with("saving ") || told.starts_with("saved ");
        return (told.to_string(), if well { "info" } else { "bad" });
    }
    if !saving.is_empty() {
        return (format!("saving {saving}"), "info");
    }
    if failed.is_empty() { (String::new(), "info") } else { (failed.to_string(), "bad") }
}
