//! `set_aside` where a move is refused, or another program is quicker. The Python tests of the same names are in tests/test_plugins.py.

use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};
use std::sync::Mutex;

use files::{About, Files, Memory};
use leafpeek_plugin::set_aside;

/// Files in memory whose moves can be refused. `refused` has the names from which nothing can be moved; `quicker` is a file that another program makes
/// just before the first move.
#[derive(Debug)]
struct Refusing {
    files: Memory,
    refused: &'static [&'static str],
    quicker: Mutex<Option<PathBuf>>,
}

impl Refusing {
    fn new(refused: &'static [&'static str], there: &[&str]) -> io::Result<Self> {
        let files = Memory::new(|| 0.0);
        files.make_folders(Path::new("/x"))?;
        there.iter().try_for_each(|name| files.write(&Path::new("/x").join(name), name.as_bytes()))?;
        Ok(Self { files, refused, quicker: Mutex::new(None) })
    }

    fn there(&self) -> io::Result<Vec<String>> {
        Ok(self.list(Path::new("/x"))?.iter().map(|path| path.file_name().unwrap_or_default().to_string_lossy().into_owned()).collect())
    }
}

impl Files for Refusing {
    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        let quicker = self.quicker.lock().map_err(|_| ErrorKind::Other)?.take();
        if let Some(quicker) = quicker {
            self.files.write(&quicker, b"other")?;
        }
        if self.refused.iter().any(|name| from.ends_with(name)) { Err(ErrorKind::PermissionDenied.into()) } else { self.files.move_new(from, to) }
    }
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        self.files.read(path)
    }
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.files.write(path, data)
    }
    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.files.write_new_private(path, data)
    }
    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.files.append(path, data)
    }
    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn files::Open>> {
        self.files.open(path, anew)
    }
    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()> {
        self.files.append_line(path, line)
    }
    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.files.replace(from, to)
    }
    fn remove(&self, path: &Path) -> io::Result<()> {
        self.files.remove(path)
    }
    fn make_folders(&self, path: &Path) -> io::Result<()> {
        self.files.make_folders(path)
    }
    fn make_folder(&self, path: &Path) -> io::Result<()> {
        self.files.make_folder(path)
    }
    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        self.files.remove_folder(path)
    }
    fn remove_all(&self, path: &Path) -> io::Result<()> {
        self.files.remove_all(path)
    }
    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        self.files.list(path)
    }
    fn about(&self, path: &Path) -> io::Result<About> {
        self.files.about(path)
    }
    fn sync(&self, path: &Path) -> io::Result<()> {
        self.files.sync(path)
    }
}

#[test]
fn the_file_is_moved_back_when_a_companion_cannot_be_moved() -> io::Result<()> {
    let files = Refusing::new(&["s.db-journal"], &["s.db", "s.db-journal"])?;
    let why = set_aside(&files, Path::new("/x/s.db"), &["-journal"]).err().map(|error| error.kind());
    assert_eq!(why, Some(ErrorKind::PermissionDenied));
    assert_eq!(files.there()?, ["s.db", "s.db-journal"]);
    assert_eq!(files.read(Path::new("/x/s.db"))?, b"s.db");
    Ok(())
}

#[test]
fn the_next_name_is_taken_when_another_program_made_it_meanwhile() -> io::Result<()> {
    let files = Refusing::new(&[], &["a.json"])?;
    *files.quicker.lock().map_err(|_| ErrorKind::Other)? = Some("/x/a-damaged.json".into());
    assert_eq!(set_aside(&files, Path::new("/x/a.json"), &[])?, Path::new("/x/a-damaged-2.json"));
    assert_eq!((files.read(Path::new("/x/a-damaged.json"))?, files.read(Path::new("/x/a-damaged-2.json"))?), (b"other".to_vec(), b"a.json".to_vec()));
    Ok(())
}

#[test]
fn what_could_not_be_moved_back_is_said_by_its_names() -> io::Result<()> {
    let files = Refusing::new(&["s.db-journal", "s-damaged.db"], &["s.db", "s.db-journal"])?;
    let said = set_aside(&files, Path::new("/x/s.db"), &["-journal"]).err().map(|error| error.to_string()).unwrap_or_default();
    assert!(said.starts_with("s.db-journal could not be moved ("), "{said}");
    assert!(said.contains("); s.db is now s-damaged.db and could not be moved back ("), "{said}");
    assert_eq!(files.there()?, ["s-damaged.db", "s.db-journal"]);
    Ok(())
}

#[test]
fn a_first_move_that_is_refused_leaves_all_as_it_was() -> io::Result<()> {
    let files = Refusing::new(&["s.db"], &["s.db", "s.db-journal"])?;
    assert!(set_aside(&files, Path::new("/x/s.db"), &["-journal"]).is_err());
    assert_eq!(files.there()?, ["s.db", "s.db-journal"]);
    Ok(())
}
