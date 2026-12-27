//! What the host and its parts are handed, in place of asking for it: the time, a pause, the logs, the hiding of folders, and new programs.
//! The packages of the systems, of the logs and of the overlay give these.

use std::io::{Read, Result, Write};
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Duration;

/// Seconds on a clock that never goes back, as Python's `time.monotonic()`.
pub type Clock = Arc<dyn Fn() -> f64 + Send + Sync>;
/// Waits so many seconds, as Python's `time.sleep`. In a browser it does nothing.
pub type Pause = Arc<dyn Fn(f64) + Send + Sync>;
/// Cleans a text of what a player may not see of this computer. The second value is whether a plugin wrote the text (`theirs`).
/// Follows `leafpeek.host.hide.Hide.__call__`.
pub type Hide = Arc<dyn Fn(&str, bool) -> String + Send + Sync>;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Level {
    Debug,
    Info,
    Warning,
    Error,
    Critical,
}

/// One line for the core's log.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Line {
    pub level: Level,
    /// The part of LeafPeek that says it, as the log has always named it, such as "host.plugins".
    pub part: &'static str,
    pub text: String,
    /// It already stands on standard error, so it is not printed there again.
    pub printed: bool,
}

/// Where the core says what happens: Python's logger "leafpeek".
pub trait CoreLog: Send + Sync {
    fn take(&self, line: Line);
}

pub type Log = Arc<dyn CoreLog>;

/// Says one line in the core's log.
pub fn say(log: &Log, level: Level, part: &'static str, text: impl Into<String>) {
    log.take(Line { level, part, text: text.into(), printed: false });
}

/// The log of one plugin. Follows what `leafpeek.host.logs.LogFile` offers the plugins.
pub trait PluginLog: Send + Sync {
    /// Writes the text after the time. `theirs`: the plugin wrote it, not LeafPeek. `cut`: it was longer, and this is its start.
    fn line(&self, text: &str, theirs: bool, cut: bool);
    fn path(&self) -> PathBuf;
    /// Writes nothing more from now on.
    fn close(&self);
}

/// A program that was started, with every program that it starts. Follows `leafpeek.platform.base.Child`, where each word is explained.
pub trait Child: Send + Sync {
    /// Its exit code, once `wait` has collected it; below zero, the number of the signal that ended it.
    fn returncode(&self) -> Option<i64>;
    /// Whether it still runs, without collecting its exit code.
    fn running(&self) -> bool;
    /// Collects its exit code, or None when it still runs after this time.
    fn wait(&self, longest: Duration) -> Option<i64>;
    /// Ends every program of its group. False only when the group could not be ended.
    fn end_all(&self) -> bool;
}

/// A program just started, with its three pipes.
pub struct Started {
    pub child: Arc<dyn Child>,
    pub stdin: Box<dyn Write + Send>,
    pub stdout: Box<dyn Read + Send>,
    pub stderr: Box<dyn Read + Send>,
}

/// Starts programs, each in a group of its own. Follows `leafpeek.platform.base.Processes`.
pub trait Processes: Send + Sync {
    /// `more`: variables beside those of this program.
    fn start(&self, command: &[String], folder: &Path, more: &[(&str, &str)]) -> Result<Started>;
}
