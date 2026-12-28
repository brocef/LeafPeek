//! How LeafPeek writes the player's home folder: as `~`, in its logs and wherever it shows a path or the words of an error, since the folder has the player's name
//! in it. This is the only place that knows how. Follows `shown` in `leafpeek/host/logs.py`.

use std::path::{Path, PathBuf};

/// A path as LeafPeek shows it, with the home folder as `~`.
pub fn shown(path: &Path, home: Option<&Path>) -> String {
    let short = |path: &Path| path.components().collect::<PathBuf>(); // as Python does: without what says nothing, such as "a//b" and "a/./b"
    let path = short(path);
    let found = match home.and_then(|home| path.strip_prefix(short(home)).ok()) {
        Some(rest) => short(&Path::new("~").join(rest)),
        None => path,
    };
    let whole = found.display().to_string();
    match home {
        _ if whole.is_empty() => ".".to_owned(),
        Some(folder) if as_windows(&folder.display().to_string()) => without_home(&whole, home), // the same folder in other letters
        _ => whole,
    }
}

/// Whether a home folder is one of Windows, for which `C:\Users\One`, `c:\users\one` and `C:/Users/One` are the same.
fn as_windows(home: &str) -> bool {
    home.contains('\\') || home.chars().nth(1) == Some(':')
}

/// The length of the home folder's name at the very start of this text, 0 when it does not stand there. For one of Windows its strokes may lean either way and be
/// doubled any number of times, as in JSON or in the words of an error, and its letters be capitals or small.
fn home_at(text: &str, home: &str) -> usize {
    if !as_windows(home) {
        return if text.starts_with(home) { home.len() } else { 0 };
    }
    let (stroke, mut rest, mut left) = (['\\', '/'], text, home);
    while let Some(wanted) = left.chars().next() {
        let Some(found) = rest.chars().next() else { return 0 };
        if stroke.contains(&wanted) && stroke.contains(&found) {
            (left, rest) = (left.trim_start_matches(stroke), rest.trim_start_matches(stroke));
        } else if wanted == found || wanted.to_lowercase().eq(found.to_lowercase()) {
            (left, rest) = (left.get(wanted.len_utf8()..).unwrap_or_default(), rest.get(found.len_utf8()..).unwrap_or_default());
        } else {
            return 0;
        }
    }
    text.len() - rest.len()
}

/// A text with the home folder in it as `~`, however a home folder of Windows is written there.
pub fn without_home(text: &str, home: Option<&Path>) -> String {
    let home = home.map(|home| home.display().to_string()).unwrap_or_default();
    let home = if as_windows(&home) { home.trim_end_matches(['\\', '/']) } else { &home };
    if home.chars().count() < 2 {
        return text.to_owned();
    }
    let (mut made, mut rest) = (String::new(), text);
    while let Some(first) = rest.chars().next() {
        let (name, after) = rest.split_at(home_at(rest, home));
        let goes_on = after.chars().next().is_some_and(|next| next.is_alphanumeric() || matches!(next, '_' | '.' | '-')); // the name of another folder
        if name.is_empty() || goes_on {
            made.push(first);
            rest = rest.get(first.len_utf8()..).unwrap_or_default();
        } else {
            made.push('~');
            rest = after;
        }
    }
    made
}
