//! Where LeafPeek keeps what it collects. Follows `chosen_data_folder` in `leafpeek/frames/data.py`.

use std::path::{Path, PathBuf, is_separator};

use files::Files;
use python::json::repr_text;

/// A path that begins with ~ from the home folder on, as `Path.expanduser`. Another person's folder (`~name`) is not looked up.
pub fn from_home(path: &str, home: &Path) -> PathBuf {
    match path.strip_prefix('~') {
        Some("") => home.to_path_buf(),
        Some(rest) if rest.starts_with(is_separator) => home.join(rest.trim_start_matches(is_separator)),
        _ => PathBuf::from(path),
    }
}

/// The data folder that the setting `data_folder` gives, and why it cannot be used, empty when it can. An empty setting means the LeafPeek folder;
/// another must be an absolute folder or start with ~, and it must be possible to make it. With `make` false it is never made: it is given as the
/// setting names it.
pub fn chosen(value: &str, leafpeek: &Path, home: &Path, files: &dyn Files, make: bool) -> (PathBuf, String) {
    let refused = |why: String| (leafpeek.to_path_buf(), format!("{why}; using {}", leafpeek.display()));
    if value.is_empty() {
        return (leafpeek.to_path_buf(), String::new());
    }
    let (folder, quoted) = (from_home(value, home), repr_text(value));
    if !(value.starts_with('~') || folder.is_absolute()) {
        return refused(format!("data_folder must be a whole path from the top, or start with ~, not {quoted}"));
    }
    if make && let Err(error) = files.make_folders(&folder) {
        return refused(format!("data_folder {quoted} cannot be made ({})", files::said(&error, &folder)));
    }
    (folder, String::new())
}
