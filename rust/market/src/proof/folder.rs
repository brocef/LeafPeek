//! A folder on the disk for a test or a proof, such as for a database, which SQLite reads and writes itself.

use std::io::ErrorKind;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};

/// It goes with this. Windows refuses to remove a file that SQLite has open, so whoever has both a database and its folder lets go of the database first: among the fields
/// of a `struct` the folder stands behind it, and among a function's variables before it.
pub struct Folder(PathBuf);

impl Folder {
    pub fn new(name: &str) -> Result<Self, String> {
        static MADE: AtomicUsize = AtomicUsize::new(0);
        let number = || MADE.fetch_add(1, Ordering::Relaxed);
        Self::first_free(std::iter::repeat_with(|| std::env::temp_dir().join(format!("leafpeek-{name}-{}-{}", std::process::id(), number()))))
    }

    /// One that is there already is passed over: a program that was ended by force leaves its own, and the system gives a program's number again later.
    fn first_free(paths: impl IntoIterator<Item = PathBuf>) -> Result<Self, String> {
        for path in paths {
            match std::fs::create_dir(&path) {
                Ok(()) => return Ok(Self(path)),
                Err(error) if error.kind() == ErrorKind::AlreadyExists => {}
                Err(error) => return Err(files::said(&error, &path)),
            }
        }
        Err("no name is left for a folder".to_owned())
    }

    pub fn path(&self) -> &Path {
        &self.0
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let Err(error) = std::fs::remove_dir_all(&self.0) else { return };
        let said = format!("a folder made for a test could not be removed. Is a file in it still open? {}", files::said(&error, &self.0));
        assert!(std::thread::panicking(), "{said}");
        eprintln!("{said}"); // a second panic would end the whole program, and hide the first
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    #[test]
    fn a_folder_that_is_there_already_is_passed_over_and_stays() {
        let own = Folder::new("folder-test").unwrap();
        let names = ["left over", "free"].map(|name| own.path().join(name));
        std::fs::create_dir(&names[0]).unwrap();
        let made = Folder::first_free(names.clone()).unwrap();
        assert_eq!(made.path(), names[1]);
        drop(made);
        assert_eq!(names.map(|path| path.exists()), [true, false]);
    }

    #[test]
    fn a_folder_that_cannot_be_removed_is_told() {
        let own = Folder::new("folder-test").unwrap();
        let gone = Folder::first_free([own.path().join("gone")]).unwrap();
        std::fs::remove_dir(gone.path()).unwrap();
        let told = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| drop(gone))).unwrap_err();
        assert!(told.downcast_ref::<String>().unwrap().starts_with("a folder made for a test could not be removed"));
    }
}
