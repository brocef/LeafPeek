//! LeafPeek's own controls on its web page (docs/displays.md, "LeafPeek's own controls"): capturing the game's picture, opening its captures, settings files and
//! logs, and shutting it down. Follows `leafpeek/host/own_controls.py`.
//!
//! They belong to the program and not to the host, so a host inside another program has none of them. The page's server hands each `control` message to `ask`,
//! with whether the connection came from this computer; `ask` checks it and only notes what was asked. The program's own loop does it at its next `step`. A
//! refusal is the sentence to answer.
//!
//! A message never names a path: the program looks the place up, as the overlay's settings window does. Nothing here touches the game.
//!
//! In Python this holds a lock, a clock, the host, the pictures and the opener. Here the program holds the lock round the whole, hands in the time and what the
//! pictures last told, and does what `step` gives it outside the lock.

use python::json::repr_text;
use types::ui::check::CORE;
use types::{Json, Object};

use crate::settings::MOST_DELAY;

const ELSEWHERE: &str = "Only a page on the computer that runs LeafPeek can do this.";
const CANNOT: &str = "This LeafPeek cannot do that.";
const NOT_UNDERSTOOD: &str = "Not a message LeafPeek understands.";
/// Why nothing more is taken from a page or a display. The host says the same.
pub const STOPPING: &str = "LeafPeek is shutting down.";
const BUSY: &str = "A capture is already under way.";
const NONE_WAITING: &str = "No capture is waiting.";
const NOT_OPENED: &str = "A place could not be opened; LeafPeek's log says why.";
const NOT_CAPTURED: &str = "The picture could not be captured; LeafPeek's log says why.";
/// While a capture is due, until the pictures name it.
const CAPTURING: &str = "saving the picture";
/// Every Report issue, for the core and for every plugin.
pub const ISSUES: &str = "https://github.com/brocef/LeafPeek/issues";
/// Seconds for which the view holds what opening a place reported.
const TOLD: f64 = 10.0;

/// What the pictures' last capture did, the overlay's own included (`Clips.captured`): its text, and when it was asked for, which stays the same while it is
/// written.
#[derive(Debug, Clone, PartialEq)]
pub struct Captured {
    pub text: String,
    pub asked: f64,
}

/// How a capture stands, from the text that tells of it: it is being written, was written, or was not. None for no text. The one place that reads those words,
/// for the overlay's notice and the web page. Follows `capture_state` in `leafpeek/frames/clips.py`.
pub fn capture_state(told: &str) -> Option<&'static str> {
    if told.is_empty() {
        return None;
    }
    Some(["saving", "saved"].into_iter().find(|state| told.strip_prefix(state).is_some_and(|rest| rest.starts_with(' '))).unwrap_or("failed"))
}

/// What can be opened from the page.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Opened {
    Logs,
    Configure,
    Screenshots,
}

impl Opened {
    fn named(name: &str) -> Option<Self> {
        [Self::Logs, Self::Configure, Self::Screenshots].into_iter().find(|one| one.word() == name)
    }

    pub fn word(self) -> &'static str {
        match self {
            Self::Logs => "logs",
            Self::Configure => "configure",
            Self::Screenshots => "screenshots",
        }
    }

    /// How the log names it.
    pub fn in_the_log(self) -> &'static str {
        match self {
            Self::Logs => "the log",
            Self::Configure => "the settings file",
            Self::Screenshots => "the captures",
        }
    }
}

/// What the program's loop is to do now.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct ToDo {
    /// Take a capture, and then call `captured`.
    pub capture: bool,
    /// Open these, each of its owner ("core" or a plugin's name), and `tell` what they report.
    pub open: Vec<(Opened, String)>,
}

/// What the controls work on, as it is now.
#[derive(Clone, Copy)]
pub struct Around<'a> {
    pub now: f64,
    /// None when the pictures are not at hand: then neither Capture nor View screenshots is offered.
    pub captured: Option<&'a Captured>,
    /// Whether there are settings of this name: the core's and the host's plugins', no others.
    pub has_settings: &'a dyn Fn(&str) -> bool,
}

pub struct OwnControls {
    /// The command with which the player started LeafPeek, which the page names when it says how to start it again.
    started_with: String,
    version: String,
    /// Whether the program has given what this works on. Before that nothing is offered.
    attached: bool,
    /// What was asked to be opened since the last step, each once.
    to_open: Vec<(Opened, String)>,
    told: Vec<Told>,
    /// When the capture that waits is taken.
    due: Option<f64>,
    /// The seconds that it was asked to wait, and after it the last ones asked for, with which the page's field begins.
    wait: i64,
    /// The program is taking a capture.
    taking: bool,
    /// When the capture was asked for that is no longer told of: a later one was asked on the page.
    over: Option<f64>,
    /// Whether the last capture asked on the page came to nothing, and the pictures could not say so.
    failed: bool,
    stopping: bool,
}

struct Told {
    text: String,
    tone: &'static str,
    until: f64,
}

impl OwnControls {
    pub fn new(started_with: &str, version: &str) -> Self {
        Self {
            started_with: started_with.to_string(),
            version: version.to_string(),
            attached: false,
            to_open: Vec::new(),
            told: Vec::new(),
            due: None,
            wait: 0,
            taking: false,
            over: None,
            failed: false,
            stopping: false,
        }
    }

    /// The program has its host and its places, before the page's server starts.
    pub fn attach(&mut self) {
        self.attached = true;
    }

    /// Whether LeafPeek is ending, whoever asked for it.
    pub fn stopping(&self) -> bool {
        self.stopping
    }

    /// The program is ending: from now on nothing is taken, and a capture that is still counted down is not made. The program calls it before it stops its
    /// host, which still handles every message taken until then.
    pub fn stop(&mut self) {
        (self.stopping, self.due) = (true, None);
    }

    /// Whether any other message may go to the host. The program hands it on under the lock that it also has round `stop`, so that no message is taken after the
    /// host's last look at them.
    pub fn may_pass_on(&self) -> Result<(), String> {
        if self.stopping { Err(STOPPING.to_string()) } else { Ok(()) }
    }

    /// Checks a `control` message and notes what it asks. Gives the line for the log. `here`: whether it came from this computer, told from the connection
    /// itself. That is asked first, so that another computer learns nothing from the answers.
    pub fn ask(&mut self, message: &Json, here: bool, around: &Around) -> Result<String, String> {
        if !here {
            return Err(ELSEWHERE.to_string());
        }
        self.may_pass_on()?;
        let noted = message.object().and_then(Asked::read).ok_or(NOT_UNDERSTOOD).map_err(str::to_string)?;
        self.note(noted, around).map(|noted| format!("asked on the web page: {noted}"))
    }

    fn note(&mut self, asked: Asked, around: &Around) -> Result<String, String> {
        let can = self.can(around.captured.is_some());
        let need = |what: &str| if can.contains(&what) { Ok(()) } else { Err(CANNOT.to_string()) };
        match asked {
            Asked::Open { what, owner } => {
                need(what.word())?;
                if !(around.has_settings)(&owner) {
                    return Err(format!("There is no plugin {}.", repr_text(&owner))); // asked before the owner is part of any path
                }
                let noted = format!("open {} of {owner}", what.in_the_log());
                let asked = (what, owner);
                if !self.to_open.contains(&asked) {
                    self.to_open.push(asked);
                }
                Ok(noted)
            }
            Asked::Capture { delay } => {
                need("capture")?;
                if self.due.is_some() || self.taking || self.last_told(around.captured).and_then(capture_state) == Some("saving") {
                    return Err(BUSY.to_string());
                }
                (self.due, self.wait) = (Some(around.now + delay as f64), delay);
                // What the one before did is not told again, even if this one is cancelled.
                (self.over, self.failed) = (around.captured.map(|captured| captured.asked), false);
                Ok(if delay > 0 { format!("capture in {delay} seconds") } else { "capture".to_string() })
            }
            Asked::CancelCapture => {
                need("capture")?;
                self.due.take().ok_or(NONE_WAITING)?;
                Ok("cancel the capture".to_string())
            }
            Asked::ShutDown => {
                need("shut_down")?;
                self.stop();
                Ok("shut down".to_string())
            }
        }
    }

    fn can(&self, captures: bool) -> Vec<&'static str> {
        let pictures: &[_] = if captures { &["capture", "screenshots"] } else { &[] };
        if self.attached { [pictures, &["configure", "logs", "shut_down"]].concat() } else { Vec::new() }
    }

    /// What the last capture did, the overlay's own included; None once a later one was asked for on the page.
    fn last_told<'a>(&self, captured: Option<&'a Captured>) -> Option<&'a str> {
        captured.filter(|captured| self.over != Some(captured.asked)).map(|captured| captured.text.as_str())
    }

    /// How the capture that waits or was last asked for goes, the overlay's own included. A cancelled one leaves nothing to tell.
    fn capture_now(&self, around: &Around) -> Option<Object> {
        around.captured?;
        let says = |state: &str, text: &str| Some(Object::new().with("state", state).with("text", text));
        if let Some(left) = self.due.map(|due| due - around.now).filter(|&left| left > 0.0) {
            let left = self.wait.min(left.ceil() as i64); // a sum of two fractions can be a hair too large
            return Some(Object::new().with("state", "counting").with("left", left));
        }
        if self.due.is_some() || self.taking {
            return says("saving", CAPTURING);
        }
        let told = self.last_told(around.captured).unwrap_or_default();
        match capture_state(told) {
            Some(state) => says(state, told),
            None if self.failed => says("failed", NOT_CAPTURED),
            None => None,
        }
    }

    /// The view's `controls`. For a page on another computer it offers nothing and holds no path of this one. `captures_in` is the folder of the captures as
    /// it is shown.
    pub fn view(&mut self, here: bool, captures_in: &str, around: &Around) -> Object {
        self.told.retain(|told| around.now < told.until);
        let captures = here && around.captured.is_some();
        let can: Vec<&str> = if here { self.can(captures) } else { Vec::new() };
        let told = self.told.iter().filter(|_| here).map(|told| Object::new().with("text", told.text.as_str()).with("tone", told.tone).into());
        Object::new()
            .with("here", here)
            .with("can", can)
            .with("started_with", self.started_with.as_str())
            .with("version", self.version.as_str())
            .with("report", ISSUES)
            .with("captures_in", captures.then_some(captures_in))
            .with("capture", self.capture_now(around).filter(|_| here))
            .with("wait", captures.then(|| Object::new().with("last", self.wait).with("most", MOST_DELAY)))
            .with("told", told.collect::<Json>())
            .with("stopping", self.stopping)
    }

    /// What was asked since the last step and is to be done now.
    pub fn step(&mut self, now: f64) -> ToDo {
        let capture = self.due.is_some_and(|due| now >= due);
        if capture {
            (self.due, self.taking) = (None, true);
        }
        ToDo { capture, open: std::mem::take(&mut self.to_open) }
    }

    /// The program has asked the pictures for the capture; `failed` when that went wrong. `captured` is what they tell now.
    pub fn captured(&mut self, failed: bool, captured: Option<&Captured>) {
        self.taking = false;
        if failed {
            // They may still tell of the capture before, or say for ever that this one is being saved.
            (self.over, self.failed) = (captured.map(|captured| captured.asked), true);
        }
    }

    /// Shows a sentence that says where a thing is.
    pub fn tell(&mut self, text: &str, now: f64) {
        self.tell_in(text, "info", now);
    }

    /// Shows what went wrong with opening a place; None when it could not even be asked for.
    pub fn warn(&mut self, text: Option<&str>, now: f64) {
        self.tell_in(text.unwrap_or(NOT_OPENED), "warning", now);
    }

    fn tell_in(&mut self, text: &str, tone: &'static str, now: f64) {
        self.told.retain(|told| told.text != text);
        self.told.push(Told { text: text.to_string(), tone, until: now + TOLD });
    }
}

/// A message whose keys and values are right.
enum Asked {
    Open { what: Opened, owner: String },
    Capture { delay: i64 },
    CancelCapture,
    ShutDown,
}

impl Asked {
    fn read(message: &Object) -> Option<Self> {
        let only = |keys: &[&str]| message.iter().count() == keys.len() && keys.iter().all(|key| message.has(key));
        match message.get("do")?.text()? {
            "open" if only(&["type", "do", "what", "owner"]) => {
                let (what, owner) = (Opened::named(message.get("what")?.text()?)?, message.get("owner")?.text()?.to_string());
                (what != Opened::Screenshots || owner == CORE).then_some(Self::Open { what, owner })
            }
            // The overlay's own limits, so that they are written once.
            "capture" if only(&["type", "do", "delay"]) => message.get("delay")?.whole().filter(|delay| (0..=MOST_DELAY).contains(delay)).map(|delay| Self::Capture { delay }),
            "cancel_capture" if only(&["type", "do"]) => Some(Self::CancelCapture),
            "shut_down" if only(&["type", "do"]) => Some(Self::ShutDown),
            _ => None,
        }
    }
}
