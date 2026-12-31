//! Where the LeafPeek folder is. Follows the first part of `leafpeek/frames/data.py`; the data folder, which a setting can name, is the host's (`host::data_folder`).

use std::path::{Path, PathBuf, is_separator};

/// A path that begins with ~ from the home folder on, as `Path.expanduser`. Another person's folder (`~name`) is not looked up.
pub fn from_home(path: &str, home: &Path) -> PathBuf {
    match path.strip_prefix('~') {
        Some("") => home.to_path_buf(),
        Some(rest) if rest.starts_with(is_separator) => home.join(rest.trim_start_matches(is_separator)),
        _ => PathBuf::from(path),
    }
}

/// The LeafPeek folder: the one that the environment's LEAFPEEK_DATA names, or `LeafPeekData` in the home folder. It holds the settings, the overlay's
/// places and the player's own plugins. Follows `leafpeek_folder`.
pub fn leafpeek_folder(named: Option<&str>, home: &Path) -> PathBuf {
    named.filter(|named| !named.is_empty()).map_or_else(|| home.join("LeafPeekData"), |named| from_home(named, home))
}
