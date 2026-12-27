//! Where the engine writes what a person may want to know. The program that uses the engine gives the function; Python has its own logging.

use std::sync::Arc;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Level {
    Debug,
    Info,
    Warning,
    Error,
}

type Write = dyn Fn(Level, &str) + Send + Sync;

/// Takes the lines of a log. A copy writes to the same place.
#[derive(Clone)]
pub struct Log(Arc<Write>);

impl Default for Log {
    /// One that nobody reads.
    fn default() -> Self {
        Self::to(|_, _| ())
    }
}

impl Log {
    pub fn to(write: impl Fn(Level, &str) + Send + Sync + 'static) -> Self {
        Self(Arc::new(write))
    }

    pub fn write(&self, level: Level, line: &str) {
        (self.0)(level, line);
    }

    pub fn info(&self, line: &str) {
        self.write(Level::Info, line);
    }

    pub fn warning(&self, line: &str) {
        self.write(Level::Warning, line);
    }

    pub fn error(&self, line: &str) {
        self.write(Level::Error, line);
    }
}
