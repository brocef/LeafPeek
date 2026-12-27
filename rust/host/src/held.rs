//! Reading a small file of LeafPeek's own that another program may have open for a moment. Follows `leafpeek/held.py`.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::Files;

/// How often a held file is tried.
pub const TRIES: usize = 6;

/// LeafPeek's files, and what only the system can tell of one that cannot be opened.
#[derive(Clone)]
pub struct Shelf {
    pub files: Arc<dyn Files>,
    /// Whether the player truly may not read this file, in place of another program holding it. The second value: whether it was the last try.
    pub may_not_read: Arc<dyn Fn(&Path, bool) -> bool + Send + Sync>,
}

impl Shelf {
    /// As on a Mac, on Linux and in a browser, where a refusal always means that the player may not read the file.
    pub fn plain(files: Arc<dyn Files>) -> Self {
        Self { files, may_not_read: Arc::new(|_, _| true) }
    }
}

#[derive(Debug)]
pub enum Problem {
    /// The file is there, and another program still has it open after the last try. The text for the player.
    StillHeld(PathBuf, String),
    Other(std::io::Error),
}
