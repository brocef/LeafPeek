//! Who may use how much of the room that LeafPeek has in a player's browser (docs/browser-reader.md, "Who gives up room first").
//!
//! Here a single write is judged, before it touches the folder. What a save does when there is too much all the same is decided in `web/library/src/reader/room.ts`, by the same order: while the Market
//! Analyzer is a part of this program, it writes its database into the folder directly. `tests/room.json` holds both to the same cases.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use files::{Found, Memory};
use types::Json;

use super::locked;

/// So many bytes, and so many files.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Most {
    pub bytes: u64,
    pub files: u64,
}

impl Most {
    fn and(self, other: Self) -> Self {
        Self { bytes: self.bytes + other.bytes, files: self.files + other.files }
    }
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
    /// that the running session is gone, and hold back the other, that it is in the list of ended ones, or that the full list has another name, and not the new one.
    Small,
}

/// What all plugins from files may have together, besides the limits of their row.
pub const FROM_FILES: Most = Most { bytes: 50_000_000, files: 200 };
/// The most of everything, whatever its row. The rows do not reach it by themselves: it is there so that a fault in one of them cannot fill the browser without end.
pub const ALL: Most = Most { bytes: 270_000_000, files: 2400 };
/// What one plugin may have, whether it is from a file or LeafPeek's own that a page shuts in. A manifest has no field for it yet.
pub const EACH: Most = Most { bytes: 5_000_000, files: 200 };
/// Bytes of one file of such a plugin.
pub const LARGEST: u64 = 1_000_000;
/// The folder of plugins from files, one for each, below LeafPeek's own.
pub const LOADED: &str = "loaded";
/// What LeafPeek notes of a plugin from a file, in that plugin's folder: since when nothing of its database was kept (`rust/web/src/shut_in.rs`). It is LeafPeek's own and stands by itself. Held back with all that the plugin has, it would be
/// missing just where it is needed: when there is no room.
pub const NOT_KEPT: &str = "data.not-kept.json";
/// They can hold other players' names, so they are not kept.
const LOGS: &str = "logs/";

impl Row {
    /// It may grow only as long as all of LeafPeek's own files stay within this, as if there were no plugin from a file. What such plugins have may grow only as long as everything together does.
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

/// Whether it is a file of a plugin from a file, and none of LeafPeek's own.
fn is_loaded(path: &str) -> bool {
    let Some(rest) = path.strip_prefix(LOADED).and_then(|rest| rest.strip_prefix('/')) else { return false };
    rest.split_once('/').is_none_or(|(_, file)| file != NOT_KEPT)
}

/// What LeafPeek's own files have, and what those of plugins from files have.
fn sums(all: &BTreeMap<String, u64>) -> (Most, Most) {
    all.iter().fold((Most::default(), Most::default()), |(own, theirs), (path, size)| {
        let one = Most { bytes: *size, files: 1 };
        if is_loaded(path) { (own, theirs.and(one)) } else { (own.and(one), theirs) }
    })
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

    /// Every file of LeafPeek's as it is now.
    fn now(&self) -> Vec<Found> {
        self.files.walk(&self.folder)
    }

    /// The folder in which all of this lies.
    pub fn folder(&self) -> &Path {
        &self.folder
    }

    /// The sizes of all files that are kept, where `now` are those that there are. One that is held back counts as it is kept: how large it has become in memory takes nothing from the others. What lies in
    /// the folder `but` counts as it is in memory, since that is what would have to be saved for a write there.
    fn kept(&self, now: &[Found], but: Option<&str>) -> BTreeMap<String, u64> {
        let mut all: BTreeMap<String, u64> = now.iter().map(|file| (file.path.clone(), file.size)).collect();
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
        self.has_among(&self.now(), path, size)
    }

    /// The same for whoever knows already which files there are below `folder`.
    pub fn has_among(&self, now: &[Found], path: &Path, size: u64) -> bool {
        let (old, most) = self.limits(now, path);
        old.is_some_and(|old| size <= old) || most.is_some_and(|most| size <= most)
    }

    /// How large the file at this path may become. Never less than it is.
    pub fn most_of(&self, path: &Path, now: &[Found]) -> u64 {
        let (old, most) = self.limits(now, path);
        old.max(most).unwrap_or_default()
    }

    /// Whether only its row says how large this file may be, and none of the limits that a plugin has for its small files: a database of LeafPeek's own plugins.
    pub fn goes_by_its_row(&self, path: &Path) -> bool {
        self.below(path).and_then(|path| Row::of(&path)) == Some(Row::Databases)
    }

    /// What is kept of the file now, and up to how many bytes it may grow, where it may grow at all.
    fn limits(&self, now: &[Found], path: &Path) -> (Option<u64>, Option<u64>) {
        let Some(path) = self.below(path) else { return (None, Some(u64::MAX)) };
        let Some(row) = Row::of(&path) else { return (None, Some(u64::MAX)) };
        let all = self.kept(now, folder_of(&path).filter(|_| matches!(row, Row::FromFiles | Row::Databases)));
        let old = all.get(&path).copied();
        let (own, theirs) = sums(&all);
        // Without this file, and with it as a file of no bytes
        let left = |sum: Most, most: Most| {
            let (files, others) = (sum.files + u64::from(old.is_none()), sum.bytes - old.unwrap_or_default());
            most.bytes.checked_sub(others).filter(|_| files <= most.files)
        };
        let both = own.and(theirs);
        let its = if row == Row::FromFiles { left(both, row.most()).min(left(theirs, FROM_FILES)) } else { left(own, row.most()) };
        (old, its.min(left(both, ALL)))
    }

    /// What is missing before the plugin from a file with this folder, such as `loaded/kill_counter`, may have so much more than now. None: there is room.
    pub fn lacks(&self, folder: &Path, more: Most) -> Option<Most> {
        let its = self.below(folder).map(|path| format!("{path}/")).unwrap_or_default();
        let all = self.kept(&self.now(), Some(&its));
        let missing = |sum: Most, most: Most| Most { bytes: sum.bytes.saturating_sub(most.bytes), files: sum.files.saturating_sub(most.files) };
        let (own, theirs) = sums(&all);
        let of_all = missing(own.and(theirs).and(more), Row::FromFiles.most());
        let theirs = missing(theirs.and(more), FROM_FILES);
        let lacks = Most { bytes: of_all.bytes.max(theirs.bytes), files: of_all.files.max(theirs.files) };
        (lacks != Most::default()).then_some(lacks)
    }

    /// Bytes by which small files in this folder may grow, whatever becomes of their number.
    pub fn left(&self, folder: &Path) -> u64 {
        let Some(path) = self.below(folder).map(|path| format!("{path}/")) else { return u64::MAX };
        let row = if is_loaded(&path) { Row::FromFiles } else { Row::Small };
        let all = self.kept(&self.now(), folder_of(&path).filter(|_| row == Row::FromFiles));
        let (own, theirs) = sums(&all);
        let left = |most: Most, sum: Most| most.bytes.saturating_sub(sum.bytes);
        let both = own.and(theirs);
        if row == Row::FromFiles { left(row.most(), both).min(left(FROM_FILES, theirs)) } else { left(row.most(), own).min(left(ALL, both)) }
    }
}
