//! The plugin's own files.

use std::io;
use std::path::{Path, PathBuf};

use files::{Files, reason};

/// The path with this text after its last name, as Python's `Path(f"{path}{ending}")`.
fn with_ending(path: &Path, ending: &str) -> PathBuf {
    let mut whole = path.as_os_str().to_owned();
    whole.push(ending);
    whole.into()
}

fn name_of(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().into_owned()
}

/// The path `<name>-damaged<ending>` beside this one, or `<name>-damaged-2<ending>` and so on.
fn damaged(path: &Path, number: usize) -> PathBuf {
    let count = if number == 1 { String::new() } else { format!("-{number}") };
    let part = |part: Option<&std::ffi::OsStr>| part.map(|part| part.to_string_lossy().into_owned());
    let ending = part(path.extension()).map(|ending| format!(".{ending}")).unwrap_or_default();
    path.with_file_name(format!("{}-damaged{count}{ending}", part(path.file_stem()).unwrap_or_default()))
}

/// Moves a damaged file of the plugin's own out of the way, to keep it for a person to look at: to `<name>-damaged<ending>` beside it, or
/// `<name>-damaged-2<ending>`, and so on, the first name that is free. Gives where it went.
///
/// `companions` are endings of files that belong with it, such as "-journal" for an SQLite database: each that exists is moved to the new name with the
/// same ending, and a name counts as free only when it is free with every ending. If a companion cannot be moved, what was moved is moved back and the
/// error is given, its text saying where each file is if moving back failed too. It never deletes or replaces a file. Follows `set_aside`.
pub fn set_aside(files: &dyn Files, path: &Path, companions: &[&str]) -> io::Result<PathBuf> {
    let mut number = 1;
    let new = loop {
        let new = damaged(path, number);
        number += 1;
        if files.exists(&new) || companions.iter().any(|ending| files.exists(&with_ending(&new, ending))) {
            continue;
        }
        match files.move_new(path, &new) {
            Ok(()) => break new,
            Err(error) if files::meant(&error) == io::ErrorKind::AlreadyExists => {}
            Err(error) => return Err(error),
        }
    };
    let mut moved = vec![(path.to_owned(), new.clone())];
    for ending in companions {
        let (source, target) = (with_ending(path, ending), with_ending(&new, ending));
        if !files.exists(&source) {
            continue;
        }
        let Err(error) = files.move_new(&source, &target) else {
            moved.push((source, target));
            continue;
        };
        let mut stuck = Vec::new();
        for (back_to, there) in moved.iter().rev() {
            if let Err(failed) = files.move_new(there, back_to) {
                stuck.push(format!("{} is now {} and could not be moved back ({})", name_of(back_to), name_of(there), reason(&failed)));
            }
        }
        if stuck.is_empty() {
            return Err(error);
        }
        return Err(io::Error::other(format!("{} could not be moved ({}); {}", name_of(&source), reason(&error), stuck.join("; "))));
    }
    Ok(new)
}
