//! What a command is handed in place of asking for it: where it prints, the folders, the files, the clocks and the computer it runs on. A test hands in
//! others.

use std::ffi::OsString;
use std::fmt::Display;
use std::io::{BufRead, Write};
use std::path::PathBuf;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};

use host::data_folder::{chosen, from_home};
use host::given::{Clock, Pause};
use host::held::{Problem, Shelf};
use host::settings::{self, Value};
use server::item_icons::Web;
use server::quiet_server::Ports;
use system::{Opener, Platform, Processes, StopRequests, System};
use telling::logs::Moment;

/// Where a command prints. Each text goes out at once.
#[derive(Clone)]
pub struct Print(pub Arc<dyn Fn(&str) + Send + Sync>);

impl Print {
    pub fn line(&self, text: impl Display) {
        (self.0)(&format!("{text}\n"));
    }
}

pub struct Around {
    pub out: Print,
    pub errors: Print,
    /// The LeafPeek folder, with the settings: `leafpeek_folder` in `leafpeek/frames/data.py`.
    pub leafpeek: PathBuf,
    pub home: PathBuf,
    pub shelf: Shelf,
    /// Seconds that only go forward.
    pub clock: Clock,
    /// Waits so many seconds, or until LeafPeek is asked to stop.
    pub pause: Pause,
    /// The time of day where the player lives.
    pub now: Arc<dyn Fn() -> Moment + Send + Sync>,
    /// How many seconds this computer's clocks are ahead of UTC at a moment (seconds since 1970); None where the system cannot tell.
    pub ahead: Arc<dyn Fn(i64) -> Option<i64> + Send + Sync>,
    /// Standard input.
    pub input: Box<dyn Fn() -> Box<dyn BufRead + Send>>,
    /// Standard output for `host-process`, whose messages are no text. Nothing else is printed there then.
    pub messages: Box<dyn Fn() -> Box<dyn Write + Send>>,
    pub system: System,
    /// The game's window and its pictures on this computer; the error says why this system has none.
    pub platform: Box<dyn Fn() -> Result<Platform, String>>,
    /// The system as `leafpeek.platform.system_details` describes it, for the log.
    pub details: String,
    /// How other programs are started: the plugins, and what opens a file for the player.
    pub processes: Arc<dyn Processes>,
    /// None where LeafPeek does not know how a file is opened for the player.
    pub opener: Option<Arc<dyn Opener>>,
    /// How this system gives a port.
    pub ports: Arc<dyn Ports>,
    /// Asks a web site over https, for the items' icons.
    pub web: Arc<dyn Web>,
    /// This program itself, which is also each plugin that comes with it.
    pub program: PathBuf,
    /// The environment that LeafPeek was started with.
    pub environment: Vec<(OsString, OsString)>,
    pub stops: Arc<dyn StopRequests>,
    /// Set when the player asks LeafPeek to stop. It lives as long as the program, since the system sets it in the middle of anything.
    pub asked: &'static AtomicBool,
}

/// Why a command ends early: what it says on standard error. The exit code is 1.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Ended(pub String);

impl From<Problem> for Ended {
    fn from(problem: Problem) -> Self {
        Self(match problem {
            Problem::StillHeld(_, text) => text,
            Problem::Other(error) => files::reason(&error),
        })
    }
}

/// The exit code.
pub type Done = Result<i32, Ended>;

impl Around {
    /// The core's settings as they stand in the LeafPeek folder. The error: another program keeps the file open.
    fn core(&self) -> Result<Vec<(String, Value)>, Problem> {
        settings::read_values(&self.leafpeek.join("settings").join("core.yaml"), &self.shelf, &self.pause)
    }

    /// One of them, or None when it is not there, or when another program holds the file: for a value that is not worth ending a command for.
    pub fn setting(&self, name: &str) -> Option<Value> {
        self.core().unwrap_or_default().into_iter().find(|(own, _)| own == name).map(|(_, value)| value)
    }

    /// Where LeafPeek keeps what it collects. With `make` false the folder is never made. What is wrong with the setting is told by `leafpeek run`, not
    /// here. Follows `data_folder` in `leafpeek/frames/data.py`.
    pub fn data_folder(&self, make: bool) -> Result<PathBuf, Ended> {
        let value = self.core()?.into_iter().find(|(name, _)| name == "data_folder").map(|(_, value)| value);
        let Some(Value::Text(value)) = value else { return Ok(self.leafpeek.clone()) };
        Ok(chosen(&value, &self.leafpeek, &self.home, self.shelf.files.as_ref(), make).0)
    }

    /// A recording's folder: a name alone is one in the data folder, and a path is taken as it is. Follows `recording_path`.
    pub fn recording_path(&self, name: &str) -> Result<PathBuf, Ended> {
        let given = from_home(name, &self.home);
        if given.is_absolute() || given.components().count() > 1 {
            return Ok(given);
        }
        Ok(self.data_folder(true)?.join("recordings").join(given))
    }

    /// What a variable of the environment holds; empty when it is not there.
    pub fn variable(&self, name: &str) -> String {
        self.environment.iter().find(|(own, _)| own == name).map(|(_, value)| value.to_string_lossy().into_owned()).unwrap_or_default()
    }

    /// Whether the player asked LeafPeek to stop.
    pub fn is_asked(&self) -> bool {
        self.asked.load(Ordering::SeqCst)
    }

    /// From now on Ctrl+C and the system's own ways of asking are noted in `asked`.
    pub fn hear_stops(&self) {
        if let Err(error) = self.stops.handle(self.asked) {
            self.errors.line(format!("LeafPeek cannot notice that it is asked to stop: {}", files::reason(&error)));
        }
    }

    /// Stopping is under way, or done: another request changes nothing.
    pub fn ignore_stops(&self) {
        _ = self.stops.ignore(); // whoever cannot ignore a request ends at it, which is what is happening anyway
    }
}
