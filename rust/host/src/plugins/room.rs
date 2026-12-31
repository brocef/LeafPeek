//! Who may use how much of the room that LeafPeek has in a player's browser (docs/browser-reader.md, "Who gives up room first").
//!
//! Here a single write is judged, before it touches the folder. What a save does when there is too much all the same is decided in `web/library/src/reader/room.ts`, by the same order: while the Market
//! Analyzer is a part of this program, it writes its database into the folder directly. `tests/room.json` holds both to the same cases.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use files::Memory;
use types::Json;

use super::locked;

/// So many bytes, and so many files.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Most {
    pub bytes: u64,
    pub files: u64,
}

/// The rows of the order. The first gives up room first.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Row {
    /// What plugins from files have, their code too.
    FromFiles,
    /// The databases of LeafPeek's own plugins, by their names.
    Databases,
    /// New small pictures of items, by which LeafPeek knows them again.
    Pictures,
    /// Settings, sessions and all other files of LeafPeek and its own plugins, whatever their size. What one step changes in two files must lie in one row: else the save could keep one half of it, such as
    /// that the running session is gone, and hold back the other, that it is in the list of ended ones.
    Small,
}

/// What all plugins from files may have together, besides the limits of their row.
pub const FROM_FILES: Most = Most { bytes: 50_000_000, files: 200 };
/// What one plugin may have, whether it is from a file or LeafPeek's own that a page shuts in. A manifest has no field for it yet.
pub const EACH: Most = Most { bytes: 5_000_000, files: 200 };
/// Bytes of one file of such a plugin.
pub const LARGEST: u64 = 1_000_000;
/// The folder of plugins from files, one for each, below LeafPeek's own.
pub const LOADED: &str = "loaded";
/// They can hold other players' names, so they are not kept.
const LOGS: &str = "logs/";

impl Row {
    /// It may grow only as long as all of LeafPeek's files together stay within this.
    pub const fn most(self) -> Most {
        match self {
            Self::FromFiles => Most { bytes: 180_000_000, files: 1800 },
            Self::Databases => Most { bytes: 180_000_000, files: 2200 },
            Self::Pictures => Most { bytes: 200_000_000, files: 2000 },
            Self::Small => Most { bytes: 220_000_000, files: 2200 },
        }
    }

    /// The path is below LeafPeek's folder. None for a file that is not kept.
    pub fn of(path: &str) -> Option<Self> {
        let database = ["", "-journal", "-wal", "-shm"].iter().any(|beside| path.strip_suffix(beside).is_some_and(|path| path.ends_with(".sqlite3")));
        if path.starts_with(LOGS) {
            None
        } else if is_loaded(path) {
            Some(Self::FromFiles)
        } else if database {
            Some(Self::Databases)
        } else if path.strip_prefix("items/").is_some_and(|name| name.len() > 4 && name.ends_with(".png")) {
            Some(Self::Pictures)
        } else {
            Some(Self::Small)
        }
    }
}

fn is_loaded(path: &str) -> bool {
    path.strip_prefix(LOADED).is_some_and(|rest| rest.starts_with('/'))
}

/// The folder of the plugin that a path lies in, with its stroke, such as `plugin-data/market_analyzer/`.
fn folder_of(path: &str) -> Option<&str> {
    let (above, rest) = path.split_once('/')?;
    let (name, _) = rest.split_once('/')?;
    if above == LOADED || above == "plugin-data" { path.get(..above.len() + name.len() + 2) } else { None }
}

/// LeafPeek's folder in a browser, as far as room goes.
pub struct Room {
    files: Arc<Memory>,
    folder: PathBuf,
    /// The files that the last save held back, by their paths below the folder, with the size that is kept of each.
    held: Mutex<BTreeMap<String, Option<u64>>>,
}

impl Room {
    pub fn new(files: Arc<Memory>, folder: &Path) -> Self {
        Self { files, folder: folder.to_owned(), held: Mutex::default() }
    }

    /// What the page's worker holds back from now on: a list of paths, each with the size that is kept of it, or null.
    pub fn hold_back(&self, held: &[Json]) {
        let one = |one: &Json| {
            let [path, kept] = one.list()? else { return None };
            Some((path.text()?.to_owned(), kept.whole().and_then(|size| u64::try_from(size).ok())))
        };
        *locked(&self.held) = held.iter().filter_map(one).collect();
    }

    /// The sizes of all files that are kept. One that is held back counts as it is kept: how large it has become in memory takes nothing from the others. What lies in the folder `but` counts as it is in
    /// memory, since that is what would have to be saved for a write there.
    fn kept(&self, but: Option<&str>) -> BTreeMap<String, u64> {
        let mut all: BTreeMap<String, u64> = self.files.walk(&self.folder).into_iter().map(|file| (file.path, file.size)).collect();
        for (path, size) in locked(&self.held).iter().filter(|(path, _)| but.is_none_or(|folder| !path.starts_with(folder))) {
            match size {
                Some(size) => all.insert(path.clone(), *size),
                None => all.remove(path),
            };
        }
        all.retain(|path, _| !path.starts_with(LOGS));
        all
    }

    fn below(&self, path: &Path) -> Option<String> {
        let names: Vec<_> = path.strip_prefix(&self.folder).ok()?.iter().map(|name| name.to_string_lossy()).collect();
        Some(names.join("/"))
    }

    /// Whether the file at this path may have so many bytes now. One that gets no larger always may.
    pub fn has(&self, path: &Path, size: u64) -> bool {
        let Some(path) = self.below(path) else { return true };
        let Some(row) = Row::of(&path) else { return true };
        let all = self.kept(folder_of(&path).filter(|_| matches!(row, Row::FromFiles | Row::Databases)));
        let old = all.get(&path).copied();
        if old.is_some_and(|old| size <= old) {
            return true;
        }
        let within = |all: &mut dyn Iterator<Item = u64>, most: Most| {
            let sum = all.fold(Most::default(), |sum, size| Most { bytes: sum.bytes + size, files: sum.files + 1 });
            let then = Most { bytes: sum.bytes - old.unwrap_or_default() + size, files: sum.files + u64::from(old.is_none()) };
            then.bytes <= most.bytes && then.files <= most.files
        };
        within(&mut all.values().copied(), row.most()) && (row != Row::FromFiles || within(&mut all.iter().filter(|(path, _)| is_loaded(path)).map(|(_, size)| *size), FROM_FILES))
    }

    /// What is missing before the plugin from a file with this folder, such as `loaded/kill_counter`, may have so much more than now. None: there is room.
    pub fn lacks(&self, folder: &Path, more: Most) -> Option<Most> {
        let its = self.below(folder).map(|path| format!("{path}/")).unwrap_or_default();
        let all = self.kept(Some(&its));
        let missing = |sizes: &mut dyn Iterator<Item = u64>, most: Most| {
            let sum = sizes.fold(more, |sum, size| Most { bytes: sum.bytes + size, files: sum.files + 1 });
            Most { bytes: sum.bytes.saturating_sub(most.bytes), files: sum.files.saturating_sub(most.files) }
        };
        let of_all = missing(&mut all.values().copied(), Row::FromFiles.most());
        let theirs = missing(&mut all.iter().filter(|(path, _)| is_loaded(path)).map(|(_, size)| *size), FROM_FILES);
        let lacks = Most { bytes: of_all.bytes.max(theirs.bytes), files: of_all.files.max(theirs.files) };
        (lacks != Most::default()).then_some(lacks)
    }

    /// Bytes by which small files in this folder may grow, whatever becomes of their number.
    pub fn left(&self, folder: &Path) -> u64 {
        let Some(path) = self.below(folder).map(|path| format!("{path}/")) else { return u64::MAX };
        let row = if is_loaded(&path) { Row::FromFiles } else { Row::Small };
        let all = self.kept(folder_of(&path).filter(|_| row == Row::FromFiles));
        let left = row.most().bytes.saturating_sub(all.values().sum());
        if row != Row::FromFiles {
            return left;
        }
        left.min(FROM_FILES.bytes.saturating_sub(all.iter().filter(|(path, _)| is_loaded(path)).map(|(_, size)| *size).sum()))
    }
}
