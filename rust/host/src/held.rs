//! Reading a small file of LeafPeek's own that another program may have open for a moment: an editor that saves, a virus scanner, a backup. Follows
//! `leafpeek/held.py`.
//!
//! Windows refuses to open a file that is just being replaced, or that another program has open for itself alone. Such a refusal says nothing about
//! what the file holds, so it is never a reason to take the file for damaged. It is mostly over in a moment.

use std::io::ErrorKind;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::Files;

/// Seconds between the tries: one second in all, as long as replacing a settings file is tried.
const PAUSES: [f64; 5] = [0.02, 0.05, 0.13, 0.3, 0.5];
/// How often a held file is tried.
pub const TRIES: usize = PAUSES.len() + 1;

/// Whether the player may not read the file, on the last try or before.
pub type MayNotRead = Arc<dyn Fn(&Path, bool) -> bool + Send + Sync>;

/// LeafPeek's files, and what only the system can tell of one that cannot be opened.
#[derive(Clone)]
pub struct Shelf {
    pub files: Arc<dyn Files>,
    /// Whether the player truly may not read this file, in place of another program holding it. The second value: whether it was the last try.
    pub may_not_read: MayNotRead,
    /// The player's time of day for the name of a file's copy, as in 20261227-174500.
    pub stamp: Arc<dyn Fn() -> String + Send + Sync>,
}

impl Shelf {
    /// As on a Mac, on Linux and in a browser, where a refusal always means that the player may not read the file.
    pub fn plain(files: Arc<dyn Files>, stamp: Arc<dyn Fn() -> String + Send + Sync>) -> Self {
        Self { files, may_not_read: Arc::new(|_, _| true), stamp }
    }

    /// What the file holds. A refusal is tried again, `tries` times in all, and then is `StillHeld`. Every other error comes at once, and so does the
    /// refusal of a folder. That of a file which the player may not read comes at once too, but on Windows after the last try. Follows `read`.
    pub fn read(&self, path: &Path, tries: usize, pause: &dyn Fn(f64)) -> Result<Vec<u8>, Problem> {
        let mut pauses = PAUSES.into_iter();
        for left in (0..tries.max(1)).rev() {
            match self.files.read(path) {
                Ok(data) => return Ok(data),
                Err(error) if files::meant(&error) != ErrorKind::PermissionDenied || self.files.is_folder(path) || (self.may_not_read)(path, left == 0) => {
                    return Err(Problem::Other(error));
                }
                Err(_) if left > 0 => pause(pauses.next().unwrap_or(0.5)),
                Err(_) => {}
            }
        }
        Err(still(path, ""))
    }
}

/// Whether the player may not read a file whose reading was just refused, in place of another program holding it. `last`: it was the last of several
/// tries. Windows' answer counts only then, since it says the same for a moment while a file is being deleted. Follows `may_not_read` in
/// `leafpeek/platform/__init__.py` and `denied` in `leafpeek/platform/win/files.py`: opened so that nobody is in the way, a held file opens.
#[cfg(windows)]
pub fn may_not_read(path: &Path, last: bool) -> bool {
    use std::os::windows::fs::OpenOptionsExt;
    last && std::fs::OpenOptions::new().read(true).share_mode(7).open(path).is_err_and(|error| error.raw_os_error() == Some(5))
}

#[derive(Debug)]
pub enum Problem {
    /// The file is there, and another program still has it open after the last try. The text for the player.
    StillHeld(PathBuf, String),
    Other(std::io::Error),
}

/// Another program still has the file open. `wanted` says what LeafPeek cannot read, "it" when empty. Follows `StillHeld.__init__`.
pub fn still(path: &Path, wanted: &str) -> Problem {
    let wanted = if wanted.is_empty() { "it" } else { wanted };
    Problem::StillHeld(path.to_path_buf(), format!("{} is open in another program, so LeafPeek cannot read {wanted}. Try again in a moment.", path.display()))
}
