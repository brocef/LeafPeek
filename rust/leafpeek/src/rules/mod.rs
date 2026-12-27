//! `leafpeek check-rules`: looks through the source of a tool, in Python and Rust, for what LeafPeek must never do (design section 2). Follows
//! `leafpeek/tools/rules.py`; what is looked for in Rust alone is in `rust.rs`, and the names and expressions are in `rules.txt`.
//!
//! It is an early warning, not proof. It reads only the files in the folder it is given, not packages installed elsewhere, and a name that is not on the
//! list, or is put together while the program runs, slips past it.

mod list;
mod pattern;
mod rust;
mod toml;

use std::path::{Path, PathBuf};

use crate::arguments::Given;
use crate::around::{Around, Done, Ended};
pub use list::Rules;
pub use rust::Finding;

/// A file's text as Python reads it: every end of a line is one letter, and what is no UTF-8 is replaced.
fn text_of(path: &Path) -> std::io::Result<String> {
    Ok(String::from_utf8_lossy(&std::fs::read(path)?).replace("\r\n", "\n").replace('\r', "\n"))
}

/// The lines, as Python's `splitlines` cuts them.
fn lines(text: &str) -> impl Iterator<Item = &str> {
    text.strip_suffix(ENDS).unwrap_or(text).split(ENDS).filter(move |_| !text.is_empty())
}

const ENDS: [char; 10] = ['\n', '\r', '\u{b}', '\u{c}', '\u{1c}', '\u{1d}', '\u{1e}', '\u{85}', '\u{2028}', '\u{2029}'];

/// A whole path without links, `.` and `..`, also of a file that is not there: Python's `Path.resolve`.
fn resolved(path: &Path) -> PathBuf {
    let whole = std::path::absolute(path).unwrap_or_else(|_| path.to_owned());
    let mut found = PathBuf::new();
    for part in whole.components() {
        if part == std::path::Component::ParentDir {
            found.pop();
        } else {
            found.push(part);
            found = found.canonicalize().unwrap_or(found);
        }
    }
    found
}

/// Every file below the folder, sorted by path. A folder that is a link is not entered.
fn below(folder: &Path, found: &mut Vec<PathBuf>) {
    let Ok(entries) = std::fs::read_dir(folder) else { return };
    for entry in entries.flatten() {
        if entry.file_type().is_ok_and(|kind| kind.is_dir()) {
            below(&entry.path(), found);
        } else {
            found.push(entry.path());
        }
    }
}

/// The one file that a scan of `folder` skips: `tools/rules.py`, Python's own list, in the outermost folder named `leafpeek` that holds `folder` or is it,
/// and has an `__init__.py`. Only the folders above are looked at, so a folder below the scanned one cannot claim to be LeafPeek.
fn list_file(folder: &Path) -> Option<PathBuf> {
    let folder = resolved(folder);
    let package = folder.ancestors().filter(|above| above.file_name().is_some_and(|name| name == "leafpeek") && above.join("__init__.py").is_file()).last()?;
    Some(package.join("tools").join("rules.py"))
}

/// Everything forbidden in the files below `folder`, in the order of files and lines, Python's first: the file, and what was found in it.
pub fn scan(folder: &Path, rules: &Rules) -> Result<Vec<(PathBuf, Finding)>, String> {
    let (mut all, mut matches) = (Vec::new(), Vec::new());
    below(folder, &mut all);
    all.sort();
    let read = |path: &Path| text_of(path).map_err(|error| format!("{}: {}", path.display(), files::reason(&error)));
    let skipped = list_file(folder);
    for path in all.iter().filter(|path| path.extension().is_some_and(|end| end == "py")) {
        if Some(resolved(path)) == skipped {
            continue;
        }
        for (number, line) in (1..).zip(lines(&read(path)?)) {
            matches.extend(rules.names(line, true).into_iter().map(|name| (path.clone(), Finding::forbidden(number, name))));
        }
    }
    for path in rust::files(&all) {
        let text = read(path)?;
        let mut found = rust::findings(&resolved(path), text.strip_prefix('\u{feff}').unwrap_or(&text), rules);
        if path.extension().is_some_and(|end| end == "rs") {
            for (number, line) in (1..).zip(lines(&rust::code(&text, rules))) {
                found.extend(rules.names(line, false).into_iter().map(|name| Finding::forbidden(number, name)));
            }
        }
        found.sort_by_key(|finding| finding.line);
        matches.extend(found.into_iter().map(|finding| (path.clone(), finding)));
    }
    Ok(matches)
}

pub fn run(given: &Given, around: &Around) -> Done {
    let folder = Path::new(given.text("folder").unwrap_or_default());
    if !folder.is_dir() {
        return Err(Ended(format!("check-rules: there is no folder {}", folder.display())));
    }
    let matches = scan(folder, &Rules::new().map_err(Ended)?).map_err(Ended)?;
    for (path, Finding { line, name, wrong }) in &matches {
        around.out.line(format!("{}:{line}: names {name}, {wrong}", path.display()));
    }
    around.out.line(if matches.is_empty() {
        "No forbidden names found.".to_owned()
    } else {
        format!("{} forbidden thing(s) found; see docs/design.md section 2.", matches.len())
    });
    Ok(i32::from(!matches.is_empty()))
}
