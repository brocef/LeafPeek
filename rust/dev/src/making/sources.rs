//! The pictures that letters are learned from: those of a recording, or a part of them.

use std::path::{Path, PathBuf};

use commands::around::Around;
use files::Disk;
use picture::Pixels;

/// The recording's name, and the first and last picture of `RECORDING:FIRST-LAST` as they are written. Only a range at the end counts, so that a path on
/// Windows, with its drive letter's colon, is a recording.
pub fn ranged(source: &str) -> (&str, Option<(&str, &str)>) {
    let digits = |text: &str| !text.is_empty() && text.chars().all(python::is_digit);
    let found = source.rsplit_once(':').and_then(|(name, range)| Some((name, range.split_once('-')?)));
    match found {
        Some((name, (first, last))) if !name.is_empty() && digits(first) && digits(last) => (name, Some((first, last))),
        _ => (source, None),
    }
}

/// The files of a folder with this ending, by name; none without the folder.
pub fn files_in(folder: &Path, ending: &str) -> Vec<PathBuf> {
    let all = std::fs::read_dir(folder).into_iter().flatten().filter_map(Result::ok).map(|one| one.path());
    let mut found: Vec<PathBuf> = all.filter(|path| path.file_name().is_some_and(|name| name.to_string_lossy().ends_with(ending))).collect();
    found.sort();
    found
}

/// A file's name without its ending.
pub fn stem(path: &Path) -> String {
    path.file_stem().unwrap_or_default().to_string_lossy().into_owned()
}

/// A recording's pictures, or those of `RECORDING:FIRST-LAST`.
pub fn frames(source: &str, around: &Around) -> Result<Vec<PathBuf>, String> {
    let (name, range) = ranged(source);
    let mut paths = files_in(&around.recording_path(name).map_err(|ended| ended.0)?.join("frames"), ".png");
    if let Some((first, last)) = range {
        let number = |text: &str| python::int(text).and_then(|digits| digits.parse::<u64>().ok()).unwrap_or(u64::MAX);
        let within = number(first)..=number(last);
        paths.retain(|path| within.contains(&number(&stem(path))));
    }
    Ok(paths)
}

pub fn picture(path: &Path) -> Option<Pixels> {
    ::frames::pictures::read(&Disk, path)
}
