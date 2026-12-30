//! What the host, the overlay and their parts are handed, in place of asking for it: the time, a pause, the logs and the hiding of
//! folders. The packages of the logs and of the overlay give these. New programs come from `system`, and files from `files`.

use std::path::PathBuf;
use std::sync::Arc;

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
