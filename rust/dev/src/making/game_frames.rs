//! The pictures of a recording as the engine takes them, for the tools that cut the game's own drawing from them.

use std::path::{Path, PathBuf};

use commands::around::Around;
use picture::{Pixels, every_other};
use reader::scale::exactly_doubled;

/// Every file of a recording's folder of pictures, by name.
pub fn files(recording: &str, around: &Around) -> Result<Vec<PathBuf>, String> {
    let folder = folder(recording, around)?;
    let all = std::fs::read_dir(&folder).map_err(|error| ::files::said(&error, &folder))?;
    let mut found: Vec<PathBuf> = all.filter_map(Result::ok).map(|one| one.path()).collect();
    found.sort();
    Ok(found)
}

pub fn folder(recording: &str, around: &Around) -> Result<PathBuf, String> {
    Ok(around.recording_path(recording).map_err(|ended| ended.0)?.join("frames"))
}

/// The picture with the interface at its normal size, and whether the game had doubled it: then it is every other pixel, exactly when the engine halves it. A
/// tall picture with the interface at normal size is kept whole.
pub fn at_normal_size(pixels: Pixels) -> (Pixels, bool) {
    if exactly_doubled(pixels.view()) { (every_other(pixels.view()), true) } else { (pixels, false) }
}

/// A file's name, as a text.
pub fn name(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().into_owned()
}
