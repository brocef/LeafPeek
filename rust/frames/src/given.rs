//! What the writing of recordings is handed.

use std::sync::Arc;

use engine::Log;
use files::Files;
use system::Clock;

/// The present time where the player lives. Python asks `datetime.now()` for it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Local {
    /// `2026-12-08T14:03:12-05:00`
    pub written: String,
    /// `20261208-140312`
    pub stamp: String,
    /// Millionths of the second.
    pub microsecond: u32,
}

/// The program and the computer, for a recording's header.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Program {
    /// LeafPeek's version.
    pub version: String,
    /// `mac` or `windows`, or the system's own name in small letters. Follows `system_name` in `leafpeek/platform/__init__.py`.
    pub platform: String,
    /// The system's name, version and processor as a person reads them. Follows `system_details` there.
    pub os: String,
}

#[derive(Clone)]
pub struct Tools {
    pub files: Arc<dyn Files>,
    pub log: Log,
    /// The clock of the pictures' times.
    pub clock: Clock,
    pub local: Arc<dyn Fn() -> Local + Send + Sync>,
    pub program: Arc<Program>,
}
