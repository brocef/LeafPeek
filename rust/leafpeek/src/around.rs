//! What a command is handed in place of asking for it: where it prints, the folders, the files, the clocks and the computer it runs on. A test hands in
//! others.

use std::collections::BTreeSet;
use std::ffi::OsString;
use std::fmt::Display;
use std::io::{BufRead, ErrorKind, Write};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use files::Hold;
use host::core::locked;
use host::data_folder::{chosen, from_home};
use host::given::{Clock, Pause};
use host::held::{Problem, Shelf};
use host::settings::{self, Value};
use server::quiet_server::Ports;
use system::web::Web;
use system::{Opener, Platform, Processes, StopRequests, System};
use telling::logs::{Moment, shown};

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
    /// Whether the program ends without a word when nobody reads any more what it prints, as behind `| head`. It does until `goes_on_unheard`.
    pub ends_unheard: &'static AtomicBool,
    /// From now on this is given the place in the code at which LeafPeek breaks off, on any thread (`types::broke`).
    pub hear_breaks: fn(types::broke::Say),
    /// The LeafPeek folder, with the settings: `leafpeek_folder` in `leafpeek/frames/data.py`.
    pub leafpeek: PathBuf,
    pub home: PathBuf,
    pub shelf: Shelf,
    /// Seconds that only go forward.
    pub clock: Clock,
    /// Waits so many seconds, or until LeafPeek is asked to stop: between two steps of a command.
    pub pause: Pause,
    /// Waits so many seconds, whatever is asked meanwhile: between two tries at a file that another program holds. The last tries come after LeafPeek was asked
    /// to stop.
    pub sleep: Pause,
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
    /// Nobody else is in the console window, and the player can type into it, as after a double click on `leafpeek.exe`: it closes when LeafPeek ends. Never so on a
    /// Mac, whose Terminal stays open.
    pub alone: bool,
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

/// Whether another LeafPeek uses a folder that this one wants for itself.
pub enum Held {
    /// None does, as long as this lives.
    Alone(#[allow(dead_code, reason = "it only has to live")] Hold),
    /// Nobody can tell: the disk knows no locks, as some of a network do, or the system has none left for the moment. The two have one error.
    Unknown,
    /// The folder could not be asked. The host says why, where nothing can be written.
    Not,
}

impl Around {
    /// The core's settings as they stand in the LeafPeek folder. The error: another program keeps the file open.
    fn core(&self) -> Result<Vec<(String, Value)>, Problem> {
        settings::read_values(&self.leafpeek.join("settings").join("core.yaml"), &self.shelf, &self.sleep)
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
        self.recording_in(name, true)
    }

    /// The same for a recording that has to be there already: no folder is made for it.
    pub fn recording_there(&self, name: &str) -> Result<PathBuf, Ended> {
        self.recording_in(name, false)
    }

    fn recording_in(&self, name: &str, make: bool) -> Result<PathBuf, Ended> {
        let given = from_home(name, &self.home);
        if given.is_absolute() || given.components().count() > 1 {
            return Ok(given);
        }
        Ok(self.data_folder(make)?.join("recordings").join(given))
    }

    /// What a variable of the environment holds; empty when it is not there.
    pub fn variable(&self, name: &str) -> String {
        self.environment.iter().find(|(own, _)| own == name).map(|(_, value)| value.to_string_lossy().into_owned()).unwrap_or_default()
    }

    /// From now on the program goes on when nobody reads its output any more, as after the terminal was closed: it has to end in order, and its log has what it says.
    pub fn goes_on_unheard(&self) {
        self.ends_unheard.store(false, Ordering::SeqCst);
    }

    /// Gives each place at which LeafPeek breaks off to `say`, once: what breaks with every picture would else fill the log.
    pub fn say_breaks(&self, say: impl Fn(&str) + Send + Sync + 'static) {
        let told = Mutex::new(BTreeSet::new());
        (self.hear_breaks)(Box::new(move |place| {
            let new = locked(&told).insert(place.to_owned());
            if new {
                say(place);
            }
        }));
    }

    /// Why no picture of the screen can be taken: the player must allow it first. On a Mac this lets macOS ask the player, which also puts the terminal into the list
    /// that the sentence names. Each command that takes pictures calls it once, before anything else begins; `doctor` only looks.
    pub fn not_allowed(&self, platform: &Platform) -> Option<String> {
        let missing = platform.permissions.missing()?;
        if self.system != System::Mac {
            return Some(missing);
        }
        platform.permissions.request();
        Some(format!("{missing} LeafPeek has just let macOS ask you for it, so it is in that list now."))
    }

    /// Holds a folder with a player's sessions and records, as long as what this gives lives: two LeafPeeks would write into the same files. The system lets go of it
    /// when the program ends, however it does, so nothing is left over that blocks a start.
    pub fn hold(&self, folder: &Path) -> Result<Held, Ended> {
        self.hold_with(folder, "running.lock")
    }

    /// The same for the LeafPeek folder with the settings, which another LeafPeek can use with another data folder: one that began before `data_folder` was changed.
    /// The file has a name of its own, since both folders are most often the same one, and `running.lock` can be held once only.
    pub fn hold_settings(&self) -> Result<Held, Ended> {
        self.hold_with(&self.leafpeek, "settings.lock")
    }

    fn hold_with(&self, folder: &Path, name: &str) -> Result<Held, Ended> {
        let (files, lock) = (&self.shelf.files, folder.join(name));
        _ = files.make_folders(folder); // where that fails, the host says why
        let mut held = files.hold(&lock, false);
        if held.as_ref().is_err_and(|error| files::meant(error) == ErrorKind::NotFound) {
            held = files.hold(&lock, true);
        }
        if held.as_ref().is_err_and(|error| files::meant(error) == ErrorKind::AlreadyExists) {
            held = files.hold(&lock, false); // another one made it at this very moment
        }
        match held {
            Err(error) if error.kind() == ErrorKind::WouldBlock => {
                let place = shown(folder, Some(&self.home));
                Err(Ended(format!("LeafPeek already runs with the folder {place}, and two would spoil each other's records: shut that one down first, then start this one again.")))
            }
            Err(error) if files::knows_no_locks(&error) => Ok(Held::Unknown),
            held => Ok(held.map_or(Held::Not, Held::Alone)),
        }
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

    /// From now on Ctrl+C, and on Windows a closed window, end the program at once, by the system's own way: nothing is left that has to be done in order.
    pub fn leave_stops(&self) {
        _ = self.stops.leave(); // where that is refused, stopping goes on as before
    }

    /// Leaves what was printed to be read, until the player presses Return or closes the window.
    pub fn wait_for_return(&self) {
        self.leave_stops(); // closing the window then ends the program at once
        self.errors.line("Press Return to close this window.");
        _ = (self.input)().read_line(&mut String::new());
    }

    /// Stopping is under way, or done: another request changes nothing.
    pub fn ignore_stops(&self) {
        _ = self.stops.ignore(); // whoever cannot ignore a request ends at it, which is what is happening anyway
    }
}
