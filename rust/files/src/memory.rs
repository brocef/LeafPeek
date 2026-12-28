//! Files in memory, for a page in a browser and for tests.

use std::collections::btree_map::Entry as Place;
use std::collections::{BTreeMap, BTreeSet};
use std::fmt;
use std::io::{self, ErrorKind};
use std::path::{Component, Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use crate::{About, Files, Hold, Open};

/// A file below a folder, as the page that keeps it asks for it.
#[derive(Debug, Clone, PartialEq)]
pub struct Found {
    /// Below the folder, with `/` between the names.
    pub path: String,
    pub size: u64,
    /// In milliseconds since 1970.
    pub changed: f64,
}

#[derive(Debug)]
enum Entry {
    Folder,
    File { data: Vec<u8>, changed: f64 },
}

type All = BTreeMap<PathBuf, Entry>;

/// A copy is of the same files.
#[derive(Clone)]
pub struct Memory {
    entries: Arc<Mutex<All>>,
    clock: Arc<dyn Fn() -> f64 + Send + Sync>,
    /// The files that somebody held and let go of.
    free: Free,
}

type Free = Arc<Mutex<BTreeSet<PathBuf>>>;

/// Lets go of a file that was held in memory, when it is dropped.
#[derive(Debug)]
pub(crate) struct LetGo(Free, PathBuf);

impl Drop for LetGo {
    fn drop(&mut self) {
        self.0.lock().unwrap_or_else(PoisonError::into_inner).insert(self.1.clone());
    }
}

impl fmt::Debug for Memory {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(out, "Memory({} entries)", self.all().len())
    }
}

/// The path without `.` and with `..` worked out, so that each file has one name.
fn plain(path: &Path) -> PathBuf {
    let mut found = PathBuf::new();
    for part in path.components() {
        match part {
            Component::CurDir => {}
            Component::ParentDir => {
                found.pop();
            }
            other => found.push(other),
        }
    }
    found
}

/// What is at a plain path. The topmost folder is always there.
fn there<'a>(all: &'a All, path: &Path) -> Option<&'a Entry> {
    if path.parent().is_none() { Some(&Entry::Folder) } else { all.get(path) }
}

/// What lies below a folder, at any depth, without itself. Paths are in order name by name, so all of it stands together.
fn below<'a>(all: &'a All, folder: &'a Path) -> impl Iterator<Item = (&'a PathBuf, &'a Entry)> {
    all.range(folder.to_path_buf()..).take_while(move |(path, _)| path.starts_with(folder)).filter(move |(path, _)| path.as_path() != folder)
}

/// Why there is nothing at a path: also a folder above it is missing, or is a file.
fn missing(all: &All, path: &Path) -> io::Error {
    let below_a_file = path.ancestors().skip(1).any(|above| matches!(there(all, above), Some(Entry::File { .. })));
    if below_a_file { ErrorKind::NotADirectory } else { ErrorKind::NotFound }.into()
}

/// An error unless what a path lies in is a folder.
fn in_a_folder(all: &All, path: &Path) -> io::Result<()> {
    match path.parent().map(|parent| there(all, parent)) {
        None | Some(Some(Entry::Folder)) => Ok(()),
        Some(Some(Entry::File { .. })) => Err(ErrorKind::NotADirectory.into()),
        Some(None) => Err(missing(all, path)),
    }
}

/// Makes room for so many more bytes. An error when the computer has none left.
fn with_room(data: &mut Vec<u8>, more: usize) -> io::Result<()> {
    data.try_reserve(more).map_err(|_| ErrorKind::OutOfMemory.into())
}

/// Uses more of the stack than anything here that holds the lock.
#[inline(never)]
fn needs_stack() {
    std::hint::black_box([0u8; 8192]);
}

/// Asks for more memory than anything here asks for while it holds the lock, and gives it back at once: paths, and the lists of them. A file's bytes are not
/// in it. Nothing else runs in between, so what was there a moment ago is still there.
fn needs_memory(entries: usize) {
    let bytes = 65_536 + 1024 * entries;
    std::hint::black_box(Vec::<u8>::with_capacity(bytes));
}

impl Memory {
    /// The clock gives milliseconds since 1970.
    pub fn new(clock: impl Fn() -> f64 + Send + Sync + 'static) -> Self {
        Self { entries: Arc::default(), clock: Arc::new(clock), free: Arc::default() }
    }

    /// Every file below a folder, for `Folder.walk` of `keeping.ts`. Nothing where there is no such folder.
    pub fn walk(&self, folder: &Path) -> Vec<Found> {
        let (folder, all) = (plain(folder), self.all());
        let file = |(path, entry): (&PathBuf, &Entry)| match entry {
            Entry::File { data, changed } => {
                let names: Vec<_> = path.strip_prefix(&folder).ok()?.iter().map(|name| name.to_string_lossy()).collect();
                Some(Found { path: names.join("/"), size: data.len() as u64, changed: *changed })
            }
            Entry::Folder => None,
        };
        below(&all, &folder).filter_map(file).collect()
    }

    /// What `look` finds in the bytes of a file, where they lie: for a page that takes a file out when there may be no memory left for a copy.
    pub fn look_at<T>(&self, path: &Path, look: impl FnOnce(&[u8]) -> T) -> io::Result<T> {
        let (path, all) = (plain(path), self.all());
        match there(&all, &path) {
            Some(Entry::File { data, .. }) => Ok(look(data)),
            Some(Entry::Folder) => Err(ErrorKind::IsADirectory.into()),
            None => Err(missing(&all, &path)),
        }
    }

    /// Each change is one step, so a thread that broke while it held the lock leaves whole files behind. In a browser a fault does not even let go of the
    /// lock, and the files must be readable after it. So a stack or a memory that is nearly full ends the program before the lock is taken. While it is
    /// held, no file's bytes are copied but where the room for them is asked for in a way that gives an error (`with_room`).
    fn all(&self) -> MutexGuard<'_, All> {
        let lock = || self.entries.lock().unwrap_or_else(PoisonError::into_inner);
        if cfg!(target_arch = "wasm32") {
            needs_stack();
            let entries = lock().len();
            needs_memory(entries);
        }
        lock()
    }

    /// Changes the bytes of a file, which is made when there is none. `new`: there must be none.
    fn change(&self, path: &Path, new: bool, change: impl FnOnce(&mut Vec<u8>) -> io::Result<()>) -> io::Result<()> {
        let (path, now) = (plain(path), (self.clock)());
        let mut all = self.all();
        in_a_folder(&all, &path)?;
        if new && there(&all, &path).is_some() {
            return Err(ErrorKind::AlreadyExists.into());
        }
        match all.entry(path).or_insert(Entry::File { data: Vec::new(), changed: now }) {
            Entry::Folder => Err(ErrorKind::IsADirectory.into()),
            Entry::File { data, changed } => {
                change(data)?;
                *changed = now;
                Ok(())
            }
        }
    }

    fn rename(&self, from: &Path, to: &Path, over: bool) -> io::Result<()> {
        let (from, to) = (plain(from), plain(to));
        let mut all = self.all();
        let folder = matches!(there(&all, &from).ok_or_else(|| missing(&all, &from))?, Entry::Folder);
        in_a_folder(&all, &to)?;
        match there(&all, &to) {
            Some(_) if !over => return Err(ErrorKind::AlreadyExists.into()),
            Some(_) if from == to => return Ok(()),
            Some(Entry::Folder) if !folder => return Err(ErrorKind::IsADirectory.into()),
            Some(Entry::File { .. }) if folder => return Err(ErrorKind::NotADirectory.into()),
            Some(Entry::Folder) if below(&all, &to).next().is_some() => return Err(ErrorKind::DirectoryNotEmpty.into()),
            _ if folder && to.starts_with(&from) => return Err(ErrorKind::InvalidInput.into()),
            _ => {}
        }
        let mut moved: Vec<(PathBuf, PathBuf)> = below(&all, &from).filter_map(|(path, _)| Some((path.clone(), to.join(path.strip_prefix(&from).ok()?)))).collect();
        moved.push((from, to));
        for (old, new) in moved {
            if let Some(entry) = all.remove(&old) {
                all.insert(new, entry);
            }
        }
        Ok(())
    }
}

/// Knows its file by the path. Once that is gone, what is written is lost without an error, as on a Mac where an open file was deleted.
#[derive(Debug)]
struct InMemory {
    files: Memory,
    path: PathBuf,
    size: u64,
}

impl Open for InMemory {
    fn size(&self) -> u64 {
        self.size
    }

    fn add(&mut self, data: &[u8]) -> io::Result<()> {
        if self.files.is_file(&self.path) {
            self.files.append(&self.path, data)?;
        }
        self.size += data.len() as u64;
        Ok(())
    }

    fn sync(&mut self) -> io::Result<()> {
        Ok(())
    }
}

impl Files for Memory {
    fn hold(&self, path: &Path, new: bool) -> io::Result<Hold> {
        let mut free = self.free.lock().unwrap_or_else(PoisonError::into_inner);
        if new {
            self.write_new_private(path, b"")?;
        } else if !self.exists(path) {
            return Err(ErrorKind::NotFound.into());
        } else if !free.contains(&plain(path)) {
            return Err(ErrorKind::WouldBlock.into());
        }
        free.remove(&plain(path));
        Ok(Hold { _file: None, _memory: Some(LetGo(self.free.clone(), plain(path))) })
    }

    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        self.look_at(path, |data| {
            let mut copy = Vec::new();
            with_room(&mut copy, data.len())?;
            copy.extend_from_slice(data);
            Ok(copy)
        })?
    }

    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        let data = data.to_vec();
        self.change(path, false, |there| {
            *there = data;
            Ok(())
        })
    }

    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        let data = data.to_vec();
        self.change(path, true, |there| {
            *there = data;
            Ok(())
        })
    }

    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.change(path, false, |there| {
            with_room(there, data.len())?;
            there.extend_from_slice(data);
            Ok(())
        })
    }

    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn Open>> {
        if anew {
            self.write(path, b"")?
        } else {
            self.append(path, b"")?
        }
        Ok(Box::new(InMemory { files: self.clone(), path: plain(path), size: self.about(path)?.size }))
    }

    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()> {
        self.change(path, false, |there| {
            with_room(there, line.len() + 1)?;
            if there.last().is_some_and(|&last| last != b'\n') {
                there.push(b'\n');
            }
            there.extend_from_slice(line);
            Ok(())
        })
    }

    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.rename(from, to, true)
    }

    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.rename(from, to, false)
    }

    fn remove(&self, path: &Path) -> io::Result<()> {
        let (path, mut all) = (plain(path), self.all());
        let gone = missing(&all, &path);
        match all.entry(path) {
            Place::Occupied(entry) if matches!(entry.get(), Entry::File { .. }) => {
                entry.remove();
                Ok(())
            }
            Place::Occupied(_) => Err(ErrorKind::IsADirectory.into()),
            Place::Vacant(_) => Err(gone),
        }
    }

    fn make_folders(&self, path: &Path) -> io::Result<()> {
        let (path, mut all) = (plain(path), self.all());
        let mut wanted: Vec<&Path> = path.ancestors().filter(|one| one.parent().is_some()).collect();
        wanted.reverse();
        if let Some(file) = wanted.iter().find(|one| matches!(all.get(**one), Some(Entry::File { .. }))) {
            return Err(if **file == path { ErrorKind::AlreadyExists } else { ErrorKind::NotADirectory }.into());
        }
        for one in wanted {
            all.entry(one.to_path_buf()).or_insert(Entry::Folder);
        }
        Ok(())
    }

    fn make_folder(&self, path: &Path) -> io::Result<()> {
        let (path, mut all) = (plain(path), self.all());
        in_a_folder(&all, &path)?;
        if there(&all, &path).is_some() {
            return Err(ErrorKind::AlreadyExists.into());
        }
        all.insert(path, Entry::Folder);
        Ok(())
    }

    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        let (path, mut all) = (plain(path), self.all());
        match there(&all, &path) {
            Some(Entry::Folder) if below(&all, &path).next().is_some() => Err(ErrorKind::DirectoryNotEmpty.into()),
            Some(Entry::Folder) => {
                all.remove(&path);
                Ok(())
            }
            Some(Entry::File { .. }) => Err(ErrorKind::NotADirectory.into()),
            None => Err(missing(&all, &path)),
        }
    }

    fn remove_all(&self, path: &Path) -> io::Result<()> {
        let (path, mut all) = (plain(path), self.all());
        match there(&all, &path) {
            Some(Entry::Folder) => {
                all.retain(|one, _| !one.starts_with(&path));
                Ok(())
            }
            Some(Entry::File { .. }) => Err(ErrorKind::NotADirectory.into()),
            None => Err(missing(&all, &path)),
        }
    }

    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        let (path, all) = (plain(path), self.all());
        match there(&all, &path) {
            Some(Entry::Folder) => Ok(below(&all, &path).map(|(one, _)| one).filter(|one| one.parent() == Some(&path)).cloned().collect()),
            Some(Entry::File { .. }) => Err(ErrorKind::NotADirectory.into()),
            None => Err(missing(&all, &path)),
        }
    }

    fn sync(&self, path: &Path) -> io::Result<()> {
        self.about(path).map(drop)
    }

    fn about(&self, path: &Path) -> io::Result<About> {
        let (path, all) = (plain(path), self.all());
        match there(&all, &path) {
            Some(Entry::File { data, changed }) => Ok(About { folder: false, size: data.len() as u64, changed: *changed }),
            Some(Entry::Folder) => Ok(About { folder: true, size: 0, changed: 0.0 }),
            None => Err(missing(&all, &path)),
        }
    }
}
