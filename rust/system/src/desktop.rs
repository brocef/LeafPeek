//! Opens a place on this computer when the player clicks a button of the settings window: a file in the file browser, a folder, a file in a text editor,
//! or an address in the browser. Follows `leafpeek/desktop.py`.
//!
//! It starts the player's own programs, on the player's click, and touches neither the game nor its files (docs/design.md, section 2). It never holds up
//! the overlay: a thread waits a little for the program's answer. Nothing that the program prints gets among the overlay's own output.

use std::io::Read;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::sync::mpsc;
use std::thread;
use std::time::{Duration, Instant};

use crate::programs::reason;
use crate::{CommandLine, Input, OpenError, Opener, Output, Place, Processes, Program, Started};

/// How long a thread waits for a program's answer. After that it stops waiting and says nothing.
pub const WAIT: Duration = Duration::from_secs(10);
/// The name of the waiting threads.
pub const THREAD: &str = "leafpeek opening";
const UNSUPPORTED: &str = "Opening files is not supported on this system yet.";

/// What a button opens.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Target {
    pub place: Place,
    /// A whole path, or the address.
    pub at: String,
    /// What to say when the file or folder is not there; empty for "<path> does not exist".
    pub missing: String,
    /// A folder of LeafPeek's own, which is made first.
    pub make: bool,
}

impl Target {
    pub fn new(place: Place, at: impl Into<String>) -> Self {
        Self { place, at: at.into(), missing: String::new(), make: false }
    }
}

/// Takes a text from any thread.
pub type Tell = Arc<dyn Fn(&str) + Send + Sync>;

/// What opening needs to know of this computer.
#[derive(Clone)]
pub struct Desktop {
    /// None on a system where LeafPeek does not know how.
    pub opener: Option<Arc<dyn Opener>>,
    pub processes: Arc<dyn Processes>,
    /// The player's home folder, which is said as `~`.
    pub home: Option<PathBuf>,
    /// `WAIT`, but in tests.
    pub wait: Duration,
    /// Writes a warning to LeafPeek's log.
    pub warn: Tell,
}

impl Desktop {
    /// Opens the target, and comes back at once. What went wrong is logged and given to `report`, from this thread or a waiting one. Success says
    /// nothing: the program that opened is the answer.
    pub fn open(&self, target: &Target, report: &Tell) {
        if let Err(problem) = self.start(target, report) {
            tell(&problem, &self.warn, report);
        }
    }

    /// Starts the program. The error is what is to be said at once.
    fn start(&self, target: &Target, report: &Tell) -> Result<(), String> {
        let opener = self.opener.as_ref().ok_or(UNSUPPORTED)?;
        let (path, shown) = (Path::new(&target.at), self.shown(target));
        if target.place != Place::Web {
            if target.place == Place::Folder && target.make {
                crate::keep_out::write(path).and_then(|()| std::fs::create_dir_all(path)).map_err(|error| format!("{shown} could not be made: {}", reason(&error)))?;
            }
            if !(if target.place == Place::Folder { path.is_dir() } else { path.is_file() }) {
                return Err(if target.missing.is_empty() { format!("{shown} does not exist") } else { target.missing.clone() });
            }
        }
        let started = opener.open(target.place, &target.at, &mut |command| {
            let name = command.program();
            self.processes.start(program(command)).map_err(|error| OpenError::CouldNotStart { name, reason: reason(&error) })
        });
        match started {
            Err(error @ OpenError::CouldNotStart { .. }) => Err(error.to_string()),
            Err(OpenError::System(error)) => Err(format!("{shown} could not be opened: {}", reason(&error))),
            Ok(None) => Ok(()),
            Ok(Some(started)) => {
                let (wait, warn, report) = (self.wait, self.warn.clone(), report.clone());
                let begun = thread::Builder::new().name(THREAD.to_owned()).spawn(move || answer(&started, wait, &warn, &report));
                begun.map(|_| ()).map_err(|error| format!("{shown} could not be opened: {}", reason(&error)))
            }
        }
    }

    fn shown(&self, target: &Target) -> String {
        if target.place == Place::Web { target.at.clone() } else { shown(Path::new(&target.at), self.home.as_deref()) }
    }
}

/// Without a shell, with nothing to read, and with its output kept from the overlay's own. It is the player's, so ending LeafPeek does not close it.
fn program(command: CommandLine) -> Program {
    Program { input: Input::Nothing, output: Output::Pipe, errors: Output::WithOutput, detached: true, ..Program::new(command) }
}

/// A path as LeafPeek's log writes it, with the home folder as `~`. Follows `shown` in `leafpeek/host/logs.py`.
fn shown(path: &Path, home: Option<&Path>) -> String {
    let short = |path: &Path| path.components().collect::<PathBuf>(); // as Python does: without what says nothing, such as "a//b" and "a/./b"
    let path = short(path);
    let found = match home.and_then(|home| path.strip_prefix(short(home)).ok()) {
        Some(rest) => short(&Path::new("~").join(rest)),
        None => path,
    };
    if found.as_os_str().is_empty() { ".".to_owned() } else { found.to_string_lossy().into_owned() }
}

fn tell(text: &str, warn: &Tell, report: &Tell) {
    warn(&format!("could not open a place: {text}"));
    report(text);
}

/// On its own thread. A program that still runs after `wait` is left running, and nothing is said.
fn answer(started: &Started, wait: Duration, warn: &Tell, report: &Tell) {
    let begun = Instant::now();
    let (done, printed) = mpsc::channel();
    if let Some(mut output) = started.process.take_output() {
        // A thread of its own, since a program can keep its output open as long as it runs (Notepad does). It then keeps only this thread.
        let read = move || {
            let mut bytes = Vec::new();
            if output.read_to_end(&mut bytes).is_ok() {
                let _ = done.send(bytes); // nobody listens any more: the wait is over
            }
        };
        if let Err(error) = thread::Builder::new().name(THREAD.to_owned()).spawn(read) {
            warn(&format!("reading what a program that was opened printed failed: {error}"));
        }
    }
    let printed = printed.recv_timeout(wait).unwrap_or_default();
    match started.process.wait(wait.saturating_sub(begun.elapsed())) {
        Err(error) => warn(&format!("waiting for a program that was opened failed: {error}")),
        Ok(Some(code)) if started.checked && code != 0 => {
            let text = String::from_utf8_lossy(&printed);
            let first = first_line(&text);
            tell(&if first.is_empty() { format!("open stopped with code {code}") } else { first.to_owned() }, warn, report);
        }
        Ok(_) => {}
    }
}

/// The first line that says something, without the space round it, with Python's idea of space and of where a line ends.
fn first_line(text: &str) -> &str {
    let space = |letter: char| letter.is_whitespace() || ('\u{1c}'..='\u{1f}').contains(&letter);
    let ends = |letter: char| matches!(letter, '\n' | '\r' | '\u{b}' | '\u{c}' | '\u{1c}'..='\u{1e}' | '\u{85}' | '\u{2028}' | '\u{2029}');
    text.trim_matches(space).split(ends).next().unwrap_or_default().trim_matches(space)
}
