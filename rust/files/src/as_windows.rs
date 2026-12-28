//! A stand-in for a disk of Windows, for tests on any system. It takes a name in capital and small letters for the same, another program can hold a file in
//! it, and its errors have Windows' own numbers, by which the callers must tell a held file from one that the player may not open.

use std::collections::BTreeMap;
use std::io::{self, ErrorKind};
use std::path::{Component, Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use crate::words::OfWindows;
use crate::{About, Files, Memory, Open, in_small_letters};

/// Why Windows refuses a file.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Refusal {
    /// The player may not open it: 5.
    Denied,
    /// Another program has it open and shares it with nobody: 32.
    Held,
    /// Another program has locked what is in it. It opens, but nothing can be read or written: 33.
    Locked,
}

impl Refusal {
    fn number(self) -> i32 {
        match self {
            Self::Denied => 5,
            Self::Held => 32,
            Self::Locked => 33,
        }
    }
}

/// A copy is of the same disk.
#[derive(Debug, Clone)]
pub struct AsWindows {
    files: Memory,
    refused: Arc<Mutex<BTreeMap<PathBuf, Refusal>>>,
    /// Those that this program has open (`Files::open`), and how often.
    open: Arc<Mutex<BTreeMap<PathBuf, usize>>>,
}

/// While it is there, its file is one of those that are open.
#[derive(Debug)]
struct Opened {
    file: Box<dyn Open>,
    path: PathBuf,
    disk: AsWindows,
}

impl Open for Opened {
    fn size(&self) -> u64 {
        self.file.size()
    }

    fn add(&mut self, data: &[u8]) -> io::Result<()> {
        // Whether it may be opened was asked when it was
        if self.disk.refusals().get(&self.path) == Some(&Refusal::Locked) {
            return Err(error(33));
        }
        self.file.add(data)
    }

    /// Never refused here. Whether Windows does it while another program has locked the content was not tried.
    fn sync(&mut self) -> io::Result<()> {
        self.file.sync()
    }
}

impl Drop for Opened {
    fn drop(&mut self) {
        let mut open = self.disk.open();
        if let Some(often) = open.get_mut(&self.path) {
            *often -= 1;
        }
        open.retain(|_, often| *often > 0);
    }
}

fn error(number: i32) -> io::Error {
    // As on Windows itself: Rust has no kind for a file that is held
    let kind = if matches!(number, 32 | 33) { ErrorKind::Other } else { OfWindows(number).meant().unwrap_or(ErrorKind::Other) };
    io::Error::new(kind, OfWindows(number))
}

impl AsWindows {
    /// The clock gives milliseconds since 1970.
    pub fn new(clock: impl Fn() -> f64 + Send + Sync + 'static) -> Self {
        Self { files: Memory::new(clock), refused: Arc::default(), open: Arc::default() }
    }

    /// From now on the file is refused, or no longer with None. False, and nothing changes, when another program would hold a file that this one has open:
    /// Windows refuses the other then.
    pub fn refuse(&self, path: &Path, why: Option<Refusal>) -> bool {
        let path = self.spelt(path);
        if why == Some(Refusal::Held) && self.open().contains_key(&path) {
            return false;
        }
        let mut refused = self.refusals();
        match why {
            Some(why) => drop(refused.insert(path, why)),
            None => drop(refused.remove(&path)),
        }
        true
    }

    fn open(&self) -> MutexGuard<'_, BTreeMap<PathBuf, usize>> {
        self.open.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn refusals(&self) -> MutexGuard<'_, BTreeMap<PathBuf, Refusal>> {
        self.refused.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// The path with each name written as that of the file or folder which is there.
    fn spelt(&self, path: &Path) -> PathBuf {
        let mut found = PathBuf::new();
        for part in path.components() {
            if part == Component::ParentDir {
                found.pop();
                continue;
            }
            let wanted = found.join(part);
            let inside = if matches!(part, Component::Normal(_)) { self.files.list(&found).unwrap_or_default() } else { Vec::new() };
            found = inside.into_iter().find(|one| in_small_letters(one) == in_small_letters(&wanted)).unwrap_or(wanted);
        }
        found
    }

    /// The error of the files in memory with the number that Windows gives for it at this path.
    fn as_windows(&self, path: &Path, met: &io::Error) -> io::Error {
        let above = path.parent().is_none_or(|above| self.files.is_folder(above));
        error(match met.kind() {
            ErrorKind::NotFound if above => 2,
            ErrorKind::NotADirectory if above => 267, // it is a file itself, and was asked for as a folder
            ErrorKind::NotFound | ErrorKind::NotADirectory => 3,
            ErrorKind::AlreadyExists => 183,
            ErrorKind::DirectoryNotEmpty => 145,
            _ => 5, // also a folder that was asked for as a file
        })
    }

    /// Does this with a file unless it is refused.
    fn with<T>(&self, path: &Path, what: impl FnOnce(&Memory, &Path) -> io::Result<T>) -> io::Result<T> {
        let path = self.spelt(path);
        if let Some(why) = self.refusals().get(&path) {
            return Err(error(why.number()));
        }
        what(&self.files, &path).map_err(|met| self.as_windows(&path, &met))
    }

    /// Whether the name of a file, or of a folder with everything in it, may be taken away.
    fn may_go(&self, path: &Path) -> io::Result<()> {
        let refused = self.refusals();
        match refused.get(path) {
            Some(Refusal::Denied) => Err(error(5)),
            Some(Refusal::Held | Refusal::Locked) => Err(error(32)),
            // For a folder Windows does not say that something in it is held
            None if refused.keys().any(|one| one.starts_with(path)) => Err(error(5)),
            None => match self.open().keys().find(|one| one.starts_with(path)) {
                None => Ok(()),
                Some(open) => Err(error(if open == path { 32 } else { 5 })),
            },
        }
    }

    fn rename(&self, from: &Path, to: &Path, over: bool) -> io::Result<()> {
        let (from, there) = (self.spelt(from), self.spelt(to));
        // Only the spelling changes: the new one is taken as it was given
        let to = if from == there { from.with_file_name(to.file_name().unwrap_or_default()) } else { there };
        self.may_go(&from)?;
        if from != to {
            self.may_go(&to)?;
        }
        if self.files.is_folder(&from) {
            if !over {
                return Err(error(5)); // a folder cannot have a second name, by which `move_new` moves
            }
            if self.files.is_file(&to) {
                self.files.remove(&to)?; // Windows puts a folder in the place of a file too
            }
        }
        let done = if over { self.files.replace(&from, &to) } else { self.files.move_new(&from, &to) };
        done.map_err(|met| self.as_windows(if self.files.exists(&from) { &to } else { &from }, &met))
    }
}

impl Files for AsWindows {
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        self.with(path, |files, path| files.read(path))
    }

    /// A file whose content is locked is empty afterwards, since Windows empties it before it refuses the writing.
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        let spelt = self.spelt(path);
        let locked = self.refusals().get(&spelt) == Some(&Refusal::Locked);
        if locked {
            self.files.write(&spelt, b"")?;
        }
        self.with(path, |files, path| files.write(path, data))
    }

    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        let path = self.spelt(path);
        if self.files.exists(&path) {
            return Err(error(80));
        }
        self.with(&path, |files, path| files.write_new_private(path, data))
    }

    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.with(path, |files, path| files.append(path, data))
    }

    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn Open>> {
        let path = self.spelt(path);
        let file = self.with(&path, |files, path| files.open(path, anew))?;
        *self.open().entry(path.clone()).or_default() += 1;
        Ok(Box::new(Opened { file, path, disk: self.clone() }))
    }

    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()> {
        self.with(path, |files, path| files.append_line(path, line))
    }

    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.rename(from, to, true)
    }

    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.rename(from, to, false)
    }

    fn remove(&self, path: &Path) -> io::Result<()> {
        let path = self.spelt(path);
        self.may_go(&path)?;
        self.files.remove(&path).map_err(|met| self.as_windows(&path, &met))
    }

    fn make_folders(&self, path: &Path) -> io::Result<()> {
        let path = self.spelt(path);
        // Where a folder above it is a file, that one is told of
        self.files.make_folders(&path).map_err(|_| error(183))
    }

    fn make_folder(&self, path: &Path) -> io::Result<()> {
        self.with(path, |files, path| files.make_folder(path))
    }

    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        self.with(path, |files, path| files.remove_folder(path))
    }

    fn remove_all(&self, path: &Path) -> io::Result<()> {
        let path = self.spelt(path);
        let refused = self.refusals().iter().find_map(|(one, why)| one.starts_with(&path).then_some(*why));
        if let Some(why) = refused {
            return Err(error(if why == Refusal::Denied { 5 } else { 32 }));
        }
        if self.open().keys().any(|one| one.starts_with(&path)) {
            return Err(error(32));
        }
        self.files.remove_all(&path).map_err(|met| self.as_windows(&path, &met))
    }

    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        let mut found = self.with(path, |files, path| files.list(path))?;
        found.sort_by_cached_key(|path| in_small_letters(path));
        Ok(found)
    }

    fn sync(&self, path: &Path) -> io::Result<()> {
        self.with(path, |files, path| files.sync(path))
    }

    /// Also of a file that is held: Windows tells it from the folder.
    fn about(&self, path: &Path) -> io::Result<About> {
        let path = self.spelt(path);
        self.files.about(&path).map_err(|met| self.as_windows(&path, &met))
    }
}
