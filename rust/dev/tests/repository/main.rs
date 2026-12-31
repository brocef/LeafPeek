//! What must hold for the repository's files as a whole, asked without Node. Each module has one rule, and shows with a planted fault that it finds one.
//!
//! In place of these Python tests: `test_untracked_pictures.py`, `test_no_fixed_sleeps.py`, `test_built_app.py`,
//! `test_built_worker.py`, `test_web_library.py`, `test_reading_privacy.py`, `test_version.py`, the first tests of `test_look.py`, and the one
//! that keeps the site's own app apart from the library.

#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod apart;
mod built;
mod copies;
mod debugger;
mod elements;
mod kit_answers;
mod kit_helpers;
mod kit_states;
mod look;
mod overlay_alone;
mod pictures;
mod private;
mod python;
mod rules;
mod shared;
mod tables;
mod version;
mod waits;
mod web;

use std::path::{Path, PathBuf};
use std::process::Command;

/// The repository's top folder.
fn top() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..").canonicalize().unwrap()
}

/// What Git answers in this folder, and its exit code. `core.quotePath` is off by `-z` or not needed: the caller asks for plain names.
fn git(folder: &Path, words: &[&str]) -> (i32, String) {
    let done = Command::new("git").arg("-C").arg(folder).args(words).output().unwrap_or_else(|error| panic!("git cannot be started: {error}"));
    (done.status.code().unwrap_or(-1), String::from_utf8_lossy(&done.stdout).into_owned())
}

/// The files that Git tracks below these folders or files, all of them with none given. None at all is an error, and so is a folder that is not there any more: a
/// rule that looks at no file would hold for ever.
fn tracked(folder: &Path, below: &[&str]) -> Vec<String> {
    let (code, names) = git(folder, &[&["ls-files", "-z", "--"], below].concat());
    assert_eq!(code, 0, "{} is no working copy of Git", folder.display());
    let gone: Vec<&&str> = below.iter().filter(|name| !folder.join(name).exists()).collect();
    assert!(gone.is_empty() && !names.is_empty(), "there is nothing to look at: {gone:?}");
    names.split('\0').filter(|name| !name.is_empty()).map(str::to_owned).collect()
}

fn read(path: &Path) -> String {
    std::fs::read_to_string(path).unwrap_or_else(|error| panic!("{}: {error}", path.display()))
}

/// An empty folder that is gone when it is dropped.
struct Folder(PathBuf);

impl Folder {
    fn new(name: &str) -> Self {
        let folder = std::env::temp_dir().canonicalize().unwrap().join(format!("leafpeek-repository-{}-{name}", std::process::id()));
        std::fs::create_dir_all(&folder).unwrap();
        Self(folder)
    }

    /// The same as a working copy of Git with nothing in it.
    fn with_git(name: &str) -> Self {
        let folder = Self::new(name);
        assert_eq!(git(&folder.0, &["init", "-q"]).0, 0);
        folder
    }

    fn write(&self, name: &str, text: impl AsRef<[u8]>) {
        let path = self.0.join(name);
        std::fs::create_dir_all(path.parent().unwrap()).unwrap();
        std::fs::write(path, text).unwrap();
    }

    fn add(&self, name: &str) {
        assert_eq!(git(&self.0, &["add", "-f", "--", name]).0, 0);
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}
