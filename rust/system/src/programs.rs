//! Programs that LeafPeek starts, opening a place for the player, and being asked to stop.

use std::ffi::OsString;
use std::fmt;
use std::fs::File;
use std::io;
use std::path::PathBuf;
use std::sync::atomic::AtomicBool;
use std::time::Duration;

/// What is to be started.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CommandLine {
    /// The program and its arguments.
    Words(Vec<OsString>),
    /// The whole line as written, for a program that takes it apart itself (Explorer). Only on Windows; elsewhere an error.
    Line(String),
}

impl CommandLine {
    pub fn words<T: Into<OsString>>(words: impl IntoIterator<Item = T>) -> Self {
        Self::Words(words.into_iter().map(Into::into).collect())
    }

    /// The program's name, for a message. As in Python, the first word.
    pub fn program(&self) -> String {
        match self {
            Self::Words(words) => words.first().map(|word| word.to_string_lossy().into_owned()).unwrap_or_default(),
            Self::Line(line) => line.split_whitespace().next().unwrap_or_default().to_owned(),
        }
    }
}

/// Where a program's standard input comes from.
#[derive(Debug, Default)]
pub enum Input {
    /// LeafPeek's own.
    #[default]
    Shared,
    Nothing,
    /// A pipe, whose other end is `Child::take_input`.
    Pipe,
    File(File),
}

/// Where what a program prints goes.
#[derive(Debug, Default)]
pub enum Output {
    /// To LeafPeek's own.
    #[default]
    Shared,
    Nothing,
    /// A pipe, whose other end is `Child::take_output` or `take_errors`.
    Pipe,
    File(File),
    /// Only for errors: where the standard output goes.
    WithOutput,
}

/// A program to start, with all that Python's `Processes.start` takes.
#[derive(Debug)]
pub struct Program {
    pub command: CommandLine,
    /// The folder it starts in; LeafPeek's own when None.
    pub folder: Option<PathBuf>,
    /// All of its environment; LeafPeek's own when None.
    pub environment: Option<Vec<(OsString, OsString)>>,
    pub input: Input,
    pub output: Output,
    pub errors: Output,
    /// It can be sent `Child::ask_to_stop`.
    pub stoppable: bool,
    /// Started for the player (an editor, the file browser): LeafPeek never ends it, and it goes on after LeafPeek.
    pub detached: bool,
}

impl Program {
    /// With everything else as Python has it when nothing is given.
    pub fn new(command: CommandLine) -> Self {
        Self { command, folder: None, environment: None, input: Input::Shared, output: Output::Shared, errors: Output::Shared, stoppable: false, detached: false }
    }
}

pub const DETACHED: &str = "LeafPeek does not end a program it started for the player";

/// A program that LeafPeek started, with every program that it starts. To end it: `end_all`, then `wait`. Whoever waits for it to end by itself asks
/// `running` first, which leaves its exit code where it is. Follows `Child` in `leafpeek/platform/base.py`.
pub trait Child: Send + Sync {
    fn id(&self) -> u32;

    /// The pipes that were asked for. Each is handed out once.
    fn take_input(&self) -> Option<File>;
    fn take_output(&self) -> Option<File>;
    fn take_errors(&self) -> Option<File>;

    /// Its exit code once `wait` has collected it. A program that a signal ended has the signal's number below 0, as in Python.
    fn returncode(&self) -> Option<i32>;

    /// Whether the program itself still runs. Never collects its exit code.
    fn running(&self) -> bool;

    /// Collects its exit code, or None if it still runs after this time.
    fn wait(&self, timeout: Duration) -> io::Result<Option<i32>>;

    /// Ends every program of its group. May be repeated. False when the group could not be ended; the reasons are those of each system. An error for a
    /// detached program.
    fn end_all(&self) -> io::Result<bool>;

    /// Asks it politely to stop. An error unless it was started `stoppable`.
    fn ask_to_stop(&self) -> io::Result<()>;
}

pub trait Processes: Send + Sync {
    /// Starts a program in a group of its own.
    fn start(&self, program: Program) -> io::Result<Box<dyn Child>>;
}

/// Every way in which this system asks LeafPeek to stop: Ctrl+C, the signal TERM and a terminal that is closed; or Ctrl+C, Ctrl+Break, a console window that is
/// closed, and a player who logs off or shuts Windows down.
pub trait StopRequests: Send + Sync {
    /// From now on a request sets `asked`, which the waiting loop reads at each step. Python calls a function that sets such a flag, and nothing else is
    /// safe at that moment. Only the first request does so: after it the system does what it always does, so that a second one ends a program that hangs.
    fn handle(&self, asked: &'static AtomicBool) -> io::Result<()>;

    /// From now on nothing happens when asked.
    fn ignore(&self) -> io::Result<()>;

    /// Whether the system ends LeafPeek within a few seconds, however far it is: Windows waits 5 seconds after its console window was closed or the player logged off.
    fn soon(&self) -> bool {
        false
    }

    /// From now on Ctrl+C ends the program at once, while it still stops in order. What else asks it, such as a closed window on Windows, goes on waiting for that.
    fn leave_ctrl_c(&self) -> io::Result<()> {
        self.leave()
    }

    /// From now on the system does again what it does with every program: it ends it.
    fn leave(&self) -> io::Result<()> {
        Ok(())
    }
}

/// What an `Opener` opens.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Place {
    /// A file, shown in the file browser.
    Show,
    Folder,
    /// A file, in a text editor.
    Edit,
    /// An address, in the browser.
    Web,
}

impl Place {
    pub const ALL: [Self; 4] = [Self::Show, Self::Folder, Self::Edit, Self::Web];

    pub fn word(self) -> &'static str {
        match self {
            Self::Show => "show",
            Self::Folder => "folder",
            Self::Edit => "edit",
            Self::Web => "web",
        }
    }
}

/// A program that an `Opener` started.
pub struct Started {
    pub process: Box<dyn Child>,
    /// Whether an exit code other than 0 means that it failed. Explorer gives 1 even when it worked.
    pub checked: bool,
}

/// Why a place was not opened.
#[derive(Debug)]
pub enum OpenError {
    /// The program for it could not be started.
    CouldNotStart { name: String, reason: String },
    /// The system could not open the place.
    System(io::Error),
}

impl fmt::Display for OpenError {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::CouldNotStart { name, reason } => write!(to, "{name} could not be started: {reason}"),
            Self::System(error) => to.write_str(&reason(error)),
        }
    }
}

impl std::error::Error for OpenError {}

/// Opens a place on this computer with the player's own programs.
pub trait Opener: Send + Sync {
    /// Starts the program for the place with `start`, or gives None when the system opened it by itself and there is nothing to wait for.
    fn open(&self, place: Place, at: &str, start: &mut dyn FnMut(CommandLine) -> Result<Box<dyn Child>, OpenError>) -> Result<Option<Started>, OpenError>;
}

/// What the system said, in Python's words (`OSError.strerror`): Rust adds the error's number behind it.
pub fn reason(error: &io::Error) -> String {
    let text = error.to_string();
    let number = error.raw_os_error().map(|number| format!(" (os error {number})")).unwrap_or_default();
    text.strip_suffix(&number).unwrap_or(&text).to_owned()
}
