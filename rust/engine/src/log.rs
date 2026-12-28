//! Where the engine writes what a person may want to know. The program that uses the engine gives the function; Python has its own logging.

use std::sync::Arc;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Level {
    Debug,
    Info,
    Warning,
    Error,
}

type Write = dyn Fn(Level, &'static str, &str) + Send + Sync;

/// Takes the lines of a log. A copy writes to the same place.
#[derive(Clone)]
pub struct Log {
    write: Arc<Write>,
    part: &'static str,
}

impl Default for Log {
    /// One that nobody reads.
    fn default() -> Self {
        Self::to(|_, _| ())
    }
}

impl Log {
    pub fn to(write: impl Fn(Level, &str) + Send + Sync + 'static) -> Self {
        Self::with_parts(move |level, _, line| write(level, line))
    }

    /// `write` is told too which part of LeafPeek the line comes from, by the name that Python's log gives its file: "engine.loop", "tables.seen".
    pub fn with_parts(write: impl Fn(Level, &'static str, &str) + Send + Sync + 'static) -> Self {
        Self { write: Arc::new(write), part: "engine.loop" }
    }

    /// The same log for another part of LeafPeek.
    pub fn of(&self, part: &'static str) -> Self {
        Self { write: self.write.clone(), part }
    }

    pub fn write(&self, level: Level, line: &str) {
        (self.write)(level, self.part, line);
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
