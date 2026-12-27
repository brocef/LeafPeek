//! Reading a small file of LeafPeek's own that another program may have open for a moment. Follows `leafpeek/held.py`.

use std::path::{Path, PathBuf};
use std::sync::Arc;

/// How often a held file is tried.
pub const TRIES: usize = 6;

/// What only the system can tell and do with files. The usual one is `Held::plain()`.
#[derive(Clone)]
pub struct Held {
    /// Whether the player truly may not read this file, in place of another program holding it. The second value: whether it was the last try.
    pub may_not_read: Arc<dyn Fn(&Path, bool) -> bool + Send + Sync>,
    /// Reads a file whole. In the tests it refuses.
    pub read: Arc<dyn Fn(&Path) -> std::io::Result<Vec<u8>> + Send + Sync>,
    /// Gives a file the name of another one, which it replaces: Python's `os.replace`.
    pub replace: Arc<dyn Fn(&Path, &Path) -> std::io::Result<()> + Send + Sync>,
}

impl Held {
    /// As on a Mac and on Linux, where a refusal always means that the player may not read the file.
    pub fn plain() -> Self {
        Self { may_not_read: Arc::new(|_, _| true), read: Arc::new(|path| std::fs::read(path)), replace: Arc::new(|from, to| std::fs::rename(from, to)) }
    }
}

#[derive(Debug)]
pub enum Problem {
    /// The file is there, and another program still has it open after the last try. The text for the player.
    StillHeld(PathBuf, String),
    Other(std::io::Error),
}
