//! Files in memory, for a page in a browser and for tests.
//!
//! A page keeps them, and saves only what has changed. So the folder counts its changes: the counter goes up first, and the change gets the number that it then has. Each file knows the number of its
//! last change, of the one that brought it to its path, and of the last one of each part of 4,096 bytes (`pieces.rs`). A file that is gone is seen by its absence.

mod parts;
mod pieces;
#[cfg(test)]
mod tests;

use std::collections::BTreeMap;
use std::collections::btree_map::Entry as Place;
use std::fmt;
use std::io::{self, ErrorKind};
use std::path::{Component, Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

pub use parts::{NotPut, Now, Parts};
use pieces::Pieces;
pub use pieces::{Changed, PART};

use crate::{About, Files, Open};

/// A file below a folder, as the page that keeps it asks for it.
#[derive(Debug, Clone, PartialEq)]
pub struct Found {
    /// Below the folder, with `/` between the names.
    pub path: String,
    pub size: u64,
    /// In milliseconds since 1970.
    pub changed: f64,
    /// The number of its last change. A write of the same bytes is none, though it moves the time.
    pub version: u64,
}

#[derive(Debug)]
enum Entry {
    Folder,
    File(Pieces),
}

type Entries = BTreeMap<PathBuf, Entry>;

/// A file that comes in piece by piece.
struct Coming {
    path: PathBuf,
    size: usize,
    file: Pieces,
}

#[derive(Default)]
struct All {
    entries: Entries,
    /// The number of the last change.
    version: u64,
    /// It is in no list and changes nothing until its last piece is there.
    coming: Option<Coming>,
}

impl All {
    /// Every change begins with this.
    fn next(&mut self) -> u64 {
        self.version += 1;
        self.version
    }

    /// Puts a file at its path. One that is there already takes its bytes, and is no new file. After an error the file is given back.
    fn place(&mut self, path: PathBuf, mut file: Pieces, number: u64) -> Result<(), (io::Error, Pieces)> {
        match self.entries.get_mut(&path) {
            Some(Entry::Folder) => return Err((ErrorKind::IsADirectory.into(), file)),
            Some(Entry::File(old)) => return old.take_from(&mut file, number).map_err(|error| (error, file)),
            None => {}
        }
        file.made(number);
        self.entries.insert(path, Entry::File(file));
        Ok(())
    }
}

/// A copy is of the same files.
#[derive(Clone)]
pub struct Memory {
    all: Arc<Mutex<All>>,
    clock: Arc<dyn Fn() -> f64 + Send + Sync>,
}

impl fmt::Debug for Memory {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(out, "Memory({} entries)", self.all().entries.len())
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
fn there<'a>(all: &'a Entries, path: &Path) -> Option<&'a Entry> {
    if path.parent().is_none() { Some(&Entry::Folder) } else { all.get(path) }
}

/// What lies below a folder, at any depth, without itself. Paths are in order name by name, so all of it stands together.
fn below<'a>(all: &'a Entries, folder: &'a Path) -> impl Iterator<Item = (&'a PathBuf, &'a Entry)> {
    all.range(folder.to_path_buf()..).take_while(move |(path, _)| path.starts_with(folder)).filter(move |(path, _)| path.as_path() != folder)
}

/// Every file below a folder, for a page.
fn found(all: &Entries, folder: &Path) -> Vec<Found> {
    let folder = plain(folder);
    let file = |(path, entry): (&PathBuf, &Entry)| match entry {
        Entry::File(file) => {
            let names: Vec<_> = path.strip_prefix(&folder).ok()?.iter().map(|name| name.to_string_lossy()).collect();
            Some(Found { path: names.join("/"), size: file.size() as u64, changed: file.time, version: file.version() })
        }
        Entry::Folder => None,
    };
    below(all, &folder).filter_map(file).collect()
}

/// Why there is nothing at a path: also a folder above it is missing, or is a file.
fn missing(all: &Entries, path: &Path) -> io::Error {
    let below_a_file = path.ancestors().skip(1).any(|above| matches!(there(all, above), Some(Entry::File(_))));
    if below_a_file { ErrorKind::NotADirectory } else { ErrorKind::NotFound }.into()
}

/// An error unless what a path lies in is a folder.
fn in_a_folder(all: &Entries, path: &Path) -> io::Result<()> {
    match path.parent().map(|parent| there(all, parent)) {
        None | Some(Some(Entry::Folder)) => Ok(()),
        Some(Some(Entry::File(_))) => Err(ErrorKind::NotADirectory.into()),
        Some(None) => Err(missing(all, path)),
    }
}

/// What `look` finds in the file at a plain path.
fn within<T>(all: &Entries, path: &Path, look: impl FnOnce(&Pieces) -> io::Result<T>) -> io::Result<T> {
    match there(all, path) {
        Some(Entry::File(file)) => look(file),
        Some(Entry::Folder) => Err(ErrorKind::IsADirectory.into()),
        None => Err(missing(all, path)),
    }
}

/// Uses so many bytes of the stack, more than what follows needs while it holds the lock.
#[inline(never)]
fn needs_stack<const BYTES: usize>() {
    std::hint::black_box([0u8; BYTES]);
}

/// Asks for more memory than anything here asks for while it holds the lock, and gives it back at once: paths, and the lists of them, also those that whoever looks at a `Now` makes of it. A file's bytes are not
/// in it. Nothing else runs in between, so what was there a moment ago is still there.
fn needs_memory(entries: usize) {
    let bytes = 65_536 + 1024 * entries;
    std::hint::black_box(Vec::<u8>::with_capacity(bytes));
}

impl Memory {
    /// The clock gives milliseconds since 1970.
    pub fn new(clock: impl Fn() -> f64 + Send + Sync + 'static) -> Self {
        Self { all: Arc::default(), clock: Arc::new(clock) }
    }

    /// Every file below a folder. Nothing where there is no such folder.
    pub fn walk(&self, folder: &Path) -> Vec<Found> {
        self.state(folder).1
    }

    /// The number of the folder's last change, and every file below a folder as that change left it. What is saved with this list has the changes up to that number.
    pub fn state(&self, folder: &Path) -> (u64, Vec<Found>) {
        let all = self.all();
        (all.version, found(&all.entries, folder))
    }

    fn within<T>(&self, path: &Path, look: impl FnOnce(&Pieces) -> io::Result<T>) -> io::Result<T> {
        let path = plain(path);
        within(&self.all().entries, &path, look)
    }

    /// What `look` finds in one piece of a file: the bytes from `at` to the end of the piece of 64 KB, where they lie. A page takes files out when there may be no memory left for a copy. At the
    /// end of the file there are none, and behind it is an error.
    pub fn look_at<T>(&self, path: &Path, at: usize, look: impl FnOnce(&[u8]) -> T) -> io::Result<T> {
        self.within(path, |file| file.from(at).map(look).ok_or_else(|| ErrorKind::InvalidInput.into()))
    }

    /// The parts of a file that have changed since the folder's counter had this number. None of them, when only its size is another one. All of them for a number that the counter has not reached:
    /// it comes from another folder, and says nothing of this one.
    pub fn changed_since(&self, path: &Path, version: u64) -> io::Result<Changed> {
        let (path, all) = (plain(path), self.all());
        let since = if version > all.version { 0 } else { version };
        within(&all.entries, &path, |file| file.changed_since(since))
    }

    /// Takes in a file of this size piece by piece, in order. With the last piece it takes its place in one step, and until then it is in no list and an old file stays. An empty file has one piece
    /// without bytes. One file comes at a time: the piece at 0 begins anew, whatever came before it. One that does not follow the piece before it is refused.
    pub fn take(&self, path: &Path, size: usize, at: usize, data: &[u8]) -> io::Result<()> {
        let (path, now) = (plain(path), (self.clock)());
        let fits = at.checked_add(data.len()).is_some_and(|end| end <= size) && data.is_empty() == (size == 0);
        let its = (at == 0).then(|| path.clone()); // before the lock is held
        let mut all = self.all();
        if let Some(path) = its {
            all.coming = None; // its memory is there for the next one
            if !fits {
                return Err(ErrorKind::InvalidInput.into());
            }
            let mut file = Pieces::default();
            file.ask(size)?; // all of it, so that a refusal shows early, and no later piece needs any
            all.coming = Some(Coming { path, size, file });
        }
        let follows = |coming: &&mut Coming| fits && coming.path == path && coming.size == size && coming.file.size() == at;
        let coming = all.coming.as_mut().filter(follows).ok_or(ErrorKind::InvalidInput)?;
        coming.file.add(data, 0); // it gets its number when it takes its place
        if coming.file.size() < size {
            return Ok(());
        }
        let Some(Coming { mut file, .. }) = all.coming.take() else { return Ok(()) };
        in_a_folder(&all.entries, &path)?;
        file.time = now;
        let number = all.next();
        all.place(path, file, number).map_err(|(error, _)| error)
    }

    /// Gives back what came of a file that is not finished.
    pub fn let_go(&self) {
        self.all().coming = None;
    }

    /// Puts parts that were gathered into a file, in one step: afterwards it is the new one, and after an error the old one. Without a version there must be no file yet, and one is made. Else the file must still have this
    /// version (`Found::version`), and every part that it gets newly has to be among them. Only the given parts are compared with the old ones, and one with the same bytes counts as unchanged.
    ///
    /// `may` is asked last, under the same lock under which the parts go in, so what it finds is still so when they do. Gives the version that the file then has.
    pub fn change_parts<E>(&self, path: &Path, version: Option<u64>, parts: &Parts, may: impl FnOnce(&Now) -> Result<(), E>) -> Result<u64, NotPut<E>> {
        let (path, now) = (plain(path), (self.clock)());
        if cfg!(target_arch = "wasm32") {
            needs_stack::<32_768>(); // `may` makes lists of files and sorts them
        }
        let mut all = self.all();
        in_a_folder(&all.entries, &path)?;
        let file = match there(&all.entries, &path) {
            Some(Entry::Folder) => return Err(NotPut::Failed(ErrorKind::IsADirectory.into())),
            Some(Entry::File(file)) => Some(file),
            None => None,
        };
        if file.map(Pieces::version) != version {
            return Err(NotPut::OtherVersion);
        }
        may(&Now { entries: &all.entries, file, parts }).map_err(NotPut::Refused)?;
        let number = all.next();
        if let Some(Entry::File(file)) = all.entries.get_mut(&path) {
            file.put(parts, number)?;
            file.time = now;
            return Ok(file.version());
        }
        let mut file = Pieces::default();
        file.put(parts, number)?;
        file.time = now;
        file.made(number);
        all.entries.insert(path, Entry::File(file));
        Ok(number)
    }

    /// Each change is one step, so a thread that broke while it held the lock leaves whole files behind. In a browser a fault does not even let go of the
    /// lock, and the files must be readable after it. So a stack or a memory that is nearly full ends the program before the lock is taken. While it is
    /// held, room for a file's bytes is only asked for in a way that gives an error, and leaves some for what comes after them (`Pieces::ask`).
    fn all(&self) -> MutexGuard<'_, All> {
        let lock = || self.all.lock().unwrap_or_else(PoisonError::into_inner);
        if cfg!(target_arch = "wasm32") {
            needs_stack::<8192>();
            let entries = lock().entries.len();
            needs_memory(entries);
        }
        lock()
    }

    /// Changes the bytes of a file, which is made when there is none. `new`: there must be none. After an error nothing has changed.
    fn change(&self, path: &Path, new: bool, change: impl FnOnce(&mut Pieces, u64) -> io::Result<()>) -> io::Result<()> {
        let (path, now) = (plain(path), (self.clock)());
        let mut all = self.all();
        in_a_folder(&all.entries, &path)?;
        if new && there(&all.entries, &path).is_some() {
            return Err(ErrorKind::AlreadyExists.into());
        }
        let number = all.next();
        match all.entries.entry(path) {
            Place::Occupied(mut entry) => match entry.get_mut() {
                Entry::Folder => return Err(ErrorKind::IsADirectory.into()),
                Entry::File(file) => {
                    change(file, number)?;
                    file.time = now;
                }
            },
            Place::Vacant(place) => {
                let mut file = Pieces::default();
                change(&mut file, number)?;
                file.time = now;
                file.made(number);
                place.insert(Entry::File(file));
            }
        }
        Ok(())
    }

    fn rename(&self, from: &Path, to: &Path, over: bool) -> io::Result<()> {
        let (from, to) = (plain(from), plain(to));
        let mut all = self.all();
        let entries = &all.entries;
        let folder = matches!(there(entries, &from).ok_or_else(|| missing(entries, &from))?, Entry::Folder);
        in_a_folder(entries, &to)?;
        match there(entries, &to) {
            Some(_) if !over => return Err(ErrorKind::AlreadyExists.into()),
            Some(_) if from == to => return Ok(()),
            Some(Entry::Folder) if !folder => return Err(ErrorKind::IsADirectory.into()),
            Some(Entry::File(_)) if folder => return Err(ErrorKind::NotADirectory.into()),
            Some(Entry::Folder) if below(entries, &to).next().is_some() => return Err(ErrorKind::DirectoryNotEmpty.into()),
            _ if folder && to.starts_with(&from) => return Err(ErrorKind::InvalidInput.into()),
            _ => {}
        }
        let mut moved: Vec<(PathBuf, PathBuf)> = below(entries, &from).filter_map(|(path, _)| Some((path.clone(), to.join(path.strip_prefix(&from).ok()?)))).collect();
        moved.push((from, to));
        let number = all.next();
        for (old, new) in moved {
            match all.entries.remove(&old) {
                Some(Entry::File(file)) => {
                    if let Err((error, file)) = all.place(new, file, number) {
                        all.entries.insert(old, Entry::File(file)); // only one that was to take another's place can fail, and that one moves alone
                        return Err(error);
                    }
                }
                Some(Entry::Folder) => drop(all.entries.insert(new, Entry::Folder)),
                None => {}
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
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        self.within(path, Pieces::copy)
    }

    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.change(path, false, |file, number| file.write(data, number))
    }

    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.change(path, true, |file, number| file.write(data, number))
    }

    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.change(path, false, |file, number| file.append(data, number))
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
        self.change(path, false, |file, number| {
            let half: &[u8] = if file.last().is_some_and(|last| last != b'\n') { b"\n" } else { b"" };
            file.ask(file.size() + half.len() + line.len())?; // for both at once, so that neither is there alone
            file.add(half, number);
            file.add(line, number);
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
        let gone = missing(&all.entries, &path);
        all.next();
        match all.entries.entry(path) {
            Place::Occupied(entry) if matches!(entry.get(), Entry::File(_)) => {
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
        if let Some(file) = wanted.iter().find(|one| matches!(all.entries.get(**one), Some(Entry::File(_)))) {
            return Err(if **file == path { ErrorKind::AlreadyExists } else { ErrorKind::NotADirectory }.into());
        }
        for one in wanted {
            all.entries.entry(one.to_path_buf()).or_insert(Entry::Folder);
        }
        Ok(())
    }

    fn make_folder(&self, path: &Path) -> io::Result<()> {
        let (path, mut all) = (plain(path), self.all());
        in_a_folder(&all.entries, &path)?;
        if there(&all.entries, &path).is_some() {
            return Err(ErrorKind::AlreadyExists.into());
        }
        all.entries.insert(path, Entry::Folder);
        Ok(())
    }

    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        let (path, mut all) = (plain(path), self.all());
        match there(&all.entries, &path) {
            Some(Entry::Folder) if below(&all.entries, &path).next().is_some() => Err(ErrorKind::DirectoryNotEmpty.into()),
            Some(Entry::Folder) => {
                all.entries.remove(&path);
                Ok(())
            }
            Some(Entry::File(_)) => Err(ErrorKind::NotADirectory.into()),
            None => Err(missing(&all.entries, &path)),
        }
    }

    fn remove_all(&self, path: &Path) -> io::Result<()> {
        let (path, mut all) = (plain(path), self.all());
        match there(&all.entries, &path) {
            Some(Entry::Folder) => {
                all.next();
                all.entries.retain(|one, _| !one.starts_with(&path));
                Ok(())
            }
            Some(Entry::File(_)) => Err(ErrorKind::NotADirectory.into()),
            None => Err(missing(&all.entries, &path)),
        }
    }

    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        let (path, all) = (plain(path), self.all());
        match there(&all.entries, &path) {
            Some(Entry::Folder) => Ok(below(&all.entries, &path).map(|(one, _)| one).filter(|one| one.parent() == Some(&path)).cloned().collect()),
            Some(Entry::File(_)) => Err(ErrorKind::NotADirectory.into()),
            None => Err(missing(&all.entries, &path)),
        }
    }

    fn sync(&self, path: &Path) -> io::Result<()> {
        self.about(path).map(drop)
    }

    fn about(&self, path: &Path) -> io::Result<About> {
        let (path, all) = (plain(path), self.all());
        match there(&all.entries, &path) {
            Some(Entry::File(file)) => Ok(About { folder: false, size: file.size() as u64, changed: file.time }),
            Some(Entry::Folder) => Ok(About { folder: true, size: 0, changed: 0.0 }),
            None => Err(missing(&all.entries, &path)),
        }
    }
}
