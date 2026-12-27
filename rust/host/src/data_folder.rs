//! Where LeafPeek keeps its settings and what it collects. Follows `leafpeek/frames/data.py`.

use std::path::{Component, Path, PathBuf, is_separator};

use files::Files;
use python::json::repr_text;

use crate::given::Pause;
use crate::held::{Problem, Shelf};
use crate::settings::{Value, read_values};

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

/// A recording's folder: a bare name lies in the folder of recordings; a path is used as it is given. Follows `recording_path`.
pub fn recording_path(name: &str, data_folder: &Path, home: &Path) -> PathBuf {
    let given: PathBuf = from_home(name, home).components().filter(|part| *part != Component::CurDir).collect(); // Python leaves `.` out too
    if given.is_absolute() || given.components().count() > 1 { given } else { data_folder.join("recordings").components().chain(given.components()).collect() }
}

/// The data folder of this LeafPeek folder, from the core's settings. What is wrong with the setting is not told here: the host does that when it
/// starts. The error is only that another program keeps the settings open. Follows `data_folder`, which remembers its answer; here the caller does.
pub fn data_folder(leafpeek: &Path, home: &Path, shelf: &Shelf, pause: &Pause, make: bool) -> Result<PathBuf, Problem> {
    let values = read_values(&leafpeek.join("settings").join("core.yaml"), shelf, pause)?;
    let value = values.into_iter().find(|(name, _)| name == "data_folder").map(|(_, value)| value);
    // Anything but a text is refused, and then the LeafPeek folder is the one
    let value = if let Some(Value::Text(value)) = &value { value.as_str() } else { "" };
    Ok(chosen(value, leafpeek, home, &*shelf.files, make).0)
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
