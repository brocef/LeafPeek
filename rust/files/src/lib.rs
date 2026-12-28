//! The files that LeafPeek writes and reads while it runs: settings, logs, sessions, learned items. On a computer they lie on the disk. In a page of a browser there is
//! none, so there they lie in memory, and the page keeps them from one visit to the next (`web/library/src/reader/keeping.ts`). Whoever writes a file is handed a
//! `Files` and does not know which of the two it is.
//!
//! A file that must never be there in part is written beside its place and then takes the place of the old one: `write`, then `replace`, then `remove` where that failed, as
//! Python does it. Never write straight into a file of the player's: where another program has locked what is in it, Windows empties it before it refuses.
//! Who reads a file that another program can hold for a moment (Windows) goes through `host::held`, which tries again.

mod as_windows;
mod disk;
mod memory;
mod words;

pub use as_windows::{AsWindows, Refusal};
pub use disk::Disk;
pub use memory::{Found, Memory};
pub use words::{as_text, decoded, kind, knows_no_locks, meant, read_text, reason, said, windows_number};

use std::fmt::Debug;
use std::fs::File;
use std::io;
use std::path::{Path, PathBuf};

/// The name by which Windows and Python tell two files in one folder apart.
fn in_small_letters(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().to_lowercase()
}

/// What is at a path.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct About {
    pub folder: bool,
    /// In bytes; for a folder it says nothing.
    pub size: u64,
    /// When it was last written, in milliseconds since 1970.
    pub changed: f64,
}

/// What a path itself is, without following a link.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Folder,
    File,
    /// A link to somewhere else, or anything that is neither.
    Other,
}

/// A file that is kept open to write at its end, as Python's `open(path, "a")`: a log. On Windows nobody can rename or delete it until this is dropped, and
/// a program that would share it with nobody is refused; others can read it meanwhile.
pub trait Open: Debug + Send {
    /// How long the file is, as after the last call of this or of `add`.
    fn size(&self) -> u64;
    /// Writes all of this at the end. When it fails, a part can have been written.
    fn add(&mut self, data: &[u8]) -> io::Result<()>;
    /// `os.fsync` of the open file, as `Files::sync` by its path. A file that was deleted meanwhile (not on Windows) is no error.
    fn sync(&mut self) -> io::Result<()>;
}

/// A file that this alone holds (`Files::hold`), until this is dropped or the program ends, however it does.
#[derive(Debug)]
pub struct Hold {
    /// The system's lock goes with the open file. None for the files in memory.
    _file: Option<File>,
    /// For those in memory: what lets go of it.
    _memory: Option<memory::LetGo>,
}

/// Each method does what the call of Python beside it does, and fails as that one does. `said` and `reason` give Python's words for an error, and `meant` its
/// kind.
pub trait Files: Debug + Send + Sync {
    /// `path.read_bytes()`
    fn read(&self, path: &Path) -> io::Result<Vec<u8>>;
    /// The first `most` bytes at most, of a regular file alone: a named pipe would let its reader wait, and a device might never end. As `_kept` of
    /// `leafpeek/host/item_icons.py` reads, with `S_ISREG` and `file.read(most)`.
    fn read_start(&self, path: &Path, most: usize) -> io::Result<Vec<u8>> {
        let mut data = self.read(path)?;
        data.truncate(most);
        Ok(data)
    }
    /// `path.write_bytes(data)`: makes the file, or writes it anew. When it fails, a part can have been written.
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()>;
    /// Makes a file that must not be there yet, which only its owner may read and write: `os.open(path, O_WRONLY | O_CREAT | O_EXCL, 0o600)`.
    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()>;
    /// Writes at the end of the file, in one call of the system, and makes the file when there is none: `os.open(path, O_WRONLY | O_APPEND | O_CREAT)`.
    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()>;
    /// Opens a file for `Open`, and makes it when there is none: `open(path, "a")`, or `open(path, "w")` with `anew`, which empties it.
    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn Open>>;
    /// Adds a line, which has its own end. Where the last one is only half there, since the computer stopped, it begins on a line of its own. When not all of it can
    /// be written, the file gets its old length back and the error is "the disk is full". As the Progression Tracker writes `sessions.jsonl`. Two threads that call it
    /// for one file at once can lose lines, in Python too: it looks for the end, and then writes there.
    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()>;
    /// `os.replace(from, to)`: in one step, and a file that was at `to` is gone.
    fn replace(&self, from: &Path, to: &Path) -> io::Result<()>;
    /// `leafpeek.plugin._move`: gives a file another name, and never takes the place of one that is there (`AlreadyExists`).
    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()>;
    /// `path.unlink()`
    fn remove(&self, path: &Path) -> io::Result<()>;
    /// `path.mkdir(parents=True, exist_ok=True)`
    fn make_folders(&self, path: &Path) -> io::Result<()>;
    /// `os.mkdir(path)`: it must not be there yet.
    fn make_folder(&self, path: &Path) -> io::Result<()>;
    /// `path.rmdir()`: only an empty one.
    fn remove_folder(&self, path: &Path) -> io::Result<()>;
    /// `shutil.rmtree(path)`
    fn remove_all(&self, path: &Path) -> io::Result<()>;
    /// `sorted(path.iterdir())`: on Windows without regard to upper and lower case.
    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>>;
    /// `os.fsync` of the file: it returns once what was written is on the disk itself, and outlives a computer that stops. Nothing in memory.
    fn sync(&self, path: &Path) -> io::Result<()>;
    /// The same for the names in a folder: which files it has. Nothing in memory, and nothing on Windows, which keeps a journal of them by itself.
    fn sync_folder(&self, _folder: &Path) -> io::Result<()> {
        Ok(())
    }
    /// Holds an empty file against everybody else, in this program and in others, so that they can see that its maker is still at work. `new`: makes it, and
    /// it must not be there yet; else it must be there. `WouldBlock` while somebody else holds it; on a disk that cannot do this an error for which
    /// `knows_no_locks` is true, and a new file is there all the same. In memory a file that was made otherwise counts as held by whoever made it.
    fn hold(&self, path: &Path, new: bool) -> io::Result<Hold> {
        if new {
            self.write_new_private(path, b"")?;
            return Ok(Hold { _file: None, _memory: None });
        }
        Err(if self.exists(path) { io::ErrorKind::WouldBlock } else { io::ErrorKind::NotFound }.into())
    }
    /// `path.stat()`
    fn about(&self, path: &Path) -> io::Result<About>;

    /// `os.link(from, to)`: gives a file a second name, so that it stays when the first is deleted. In memory it is a copy.
    fn link(&self, from: &Path, to: &Path) -> io::Result<()> {
        if self.exists(to) {
            return Err(io::ErrorKind::AlreadyExists.into());
        }
        self.write(to, &self.read(from)?)
    }

    /// `os.lstat(path).st_mode`
    fn itself(&self, path: &Path) -> io::Result<Kind> {
        self.about(path).map(|about| if about.folder { Kind::Folder } else { Kind::File })
    }

    /// `path.stat().st_nlink`: how many names the file has. In memory each has one.
    fn names(&self, path: &Path) -> io::Result<u64> {
        self.about(path).map(|_| 1)
    }

    /// `path.resolve()`: with every link followed, as far as there is something. In memory there are no links.
    fn resolved(&self, path: &Path) -> PathBuf {
        path.to_path_buf()
    }

    /// `path.exists()`. What cannot be found out counts as not there.
    fn exists(&self, path: &Path) -> bool {
        self.about(path).is_ok()
    }

    /// `path.is_dir()`
    fn is_folder(&self, path: &Path) -> bool {
        self.about(path).is_ok_and(|about| about.folder)
    }

    /// `path.is_file()`
    fn is_file(&self, path: &Path) -> bool {
        self.about(path).is_ok_and(|about| !about.folder)
    }
}
