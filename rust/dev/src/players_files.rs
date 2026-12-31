//! Whether something changed in the player's own files while the tests ran. It is asked where no system keeps the tests out of them: on Windows and Linux
//! (`keeping_out`). What lies there is listed before and after, by name, size and time, and the two lists are compared. Of the files' contents only
//! `settings/core.yaml` is read, for the data folder that it may name.
//!
//! **What is listed:** LeafPeek's folder, the data folder that its settings name, and whatever has "leafpeek" in its name directly in the home folder or where
//! programs keep their own things in it. A working copy of LeafPeek's repository is left out. A link in them is followed, since what lies behind it is the player's too.
//!
//! **What is told:** counts by the kind of folder and no paths, since a recording can be named after a player.
//!
//! **What this does not see:** a test that writes somewhere else in the home folder, and one that puts back the same size and time. It also says nothing for certain
//! of the data folder when a LeafPeek ran there before the tests began, which writes there itself: a change is told then, and is no failure.
//!
//! It is there to catch a faulty test, and not somebody who means to get past it. So nothing is done here against settings that never end, folders put in the place of
//! others just like them, or times that were set back.

use std::collections::{BTreeMap, BTreeSet};
use std::fmt::Write;
use std::fs::{File, TryLockError};
use std::io::ErrorKind;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

use host::data_folder::{chosen, leafpeek_folder};
use host::settings::{Value, parse};
use yaml::Item;

/// Where programs keep things of their own, below the home folder. The first is the home folder itself.
const PLACES: [&str; 8] = ["", "AppData/Roaming", "AppData/Local", "AppData/LocalLow", "Documents", ".config", ".cache", ".local/share"];

/// What a LeafPeek that runs holds: `Around::hold` and `hold_settings`.
const LOCKS: [&str; 2] = ["running.lock", "settings.lock"];

/// What LeafPeek itself has directly in its data folder. Only these are named.
const KINDS: [&str; 14] = [
    "backups",
    "debug",
    "item-icons",
    "items",
    "logs",
    "overlay.json",
    "overviews",
    "plugin-data",
    "recordings",
    "reports",
    "running.lock",
    "samples",
    "settings",
    "settings.lock",
];

/// What the list keeps of a file. A folder has neither size nor time: what changed in it shows by itself.
#[derive(Debug, Clone, PartialEq, Eq)]
enum There {
    Folder,
    File(u64, Option<SystemTime>),
    /// Where it leads, as it says itself. What lies there is listed below it, or, when it is a file, is this file.
    Link(Option<PathBuf>, Option<(u64, Option<SystemTime>)>),
}

/// A folder and all below it, by their paths in it. The folder's own path is empty.
#[derive(Debug, Clone, Default)]
struct Files {
    found: BTreeMap<PathBuf, There>,
    /// What the system would not show, or where a link leads to too much. Of what is below nothing is known.
    unseen: BTreeSet<PathBuf>,
}

/// The player's files at one moment.
pub struct Listed {
    home: PathBuf,
    /// LeafPeek's folder, and after it the data folder of its settings where that is another.
    data: Vec<Watched>,
    /// The settings did not read, so nobody knows whether they name a data folder.
    settings_unread: bool,
    /// The other places of LeafPeek's, by their whole paths.
    elsewhere: BTreeMap<PathBuf, Files>,
}

struct Watched {
    folder: PathBuf,
    files: Files,
    /// A LeafPeek uses this folder at this moment.
    runs: bool,
}

impl Listed {
    /// The player's own, by the environment that this command was started with.
    pub fn now() -> Result<Self, String> {
        let home = std::env::home_dir().ok_or("the home folder is not known")?;
        Ok(Self::of(&leafpeek_folder(std::env::var("LEAFPEEK_DATA").ok().as_deref(), &home), &home))
    }

    fn of(leafpeek: &Path, home: &Path) -> Self {
        let named = named_folder(leafpeek, home);
        let mut folders = vec![leafpeek.to_owned()];
        folders.extend(named.iter().flatten().filter(|named| !resolved(named).starts_with(resolved(leafpeek))).cloned());
        Self::in_these(folders, named.is_err(), home)
    }

    /// The same places as they are now, whatever the settings name by now.
    pub fn again(&self) -> Self {
        Self::in_these(self.data.iter().map(|one| one.folder.clone()).collect(), self.settings_unread, &self.home)
    }

    fn in_these(folders: Vec<PathBuf>, settings_unread: bool, home: &Path) -> Self {
        let elsewhere = PLACES.iter().flat_map(|place| named_after_leafpeek(&home.join(place)));
        let watched: Vec<PathBuf> = folders.iter().map(|folder| resolved(folder)).collect();
        let known = |path: &PathBuf| watched.iter().any(|folder| resolved(path).starts_with(folder));
        let elsewhere = elsewhere.filter(|path| !known(path) && !path.join("rust/Cargo.toml").exists() && !path.join(".git").exists());
        // A data folder inside such a place is listed once, as the data folder
        let elsewhere = elsewhere.map(|path| (path.clone(), Files::below(&path, home, &watched))).collect();
        let watch = |folder: PathBuf| Watched { files: Files::below(&folder, home, &[]), runs: LOCKS.iter().any(|lock| is_held(&folder.join(lock))), folder };
        Self { home: home.to_owned(), data: folders.into_iter().map(watch).collect(), settings_unread, elsewhere }
    }

    /// What is to be told of the changes since then, and whether it makes the tests fail. None when nothing changed and all was seen.
    pub fn since(&self, before: &Self) -> Option<(String, bool)> {
        let (mut told, mut fails, mut hidden) = (Vec::new(), false, 0);
        let none = Files::default();
        for Watched { folder, files: then, runs } in &before.data {
            let now = self.data.iter().find(|one| one.folder == *folder).map_or(&none, |one| &one.files);
            hidden += newly_hidden(then, now);
            let changed = changes(then, now);
            if changed.is_empty() {
                continue;
            }
            // A LeafPeek that is there only afterwards can be one that a test started, so it excuses nothing
            let runs = *runs;
            fails |= !runs;
            let begin = if runs { "A LeafPeek ran beside the tests, so nobody can say whether it or a test changed" } else { "FAILED: while the tests ran, something changed" };
            told.push(format!("{begin} {} files or folders in LeafPeek's data folder, which is the player's:{}", changed.len(), by_kind(&changed)));
            if !runs && changed.iter().any(|(path, _)| path.starts_with("logs")) {
                told.push("  Its logs are among them: a LeafPeek ran there meanwhile, yours or a test's.".to_owned());
            }
        }
        for place in before.elsewhere.keys().chain(self.elsewhere.keys()).collect::<BTreeSet<_>>() {
            let of = |listed: &'_ Self| listed.elsewhere.get(place).cloned().unwrap_or_default();
            let (then, now) = (of(before), of(self));
            hidden += newly_hidden(&then, &now);
            let changed = changes(&then, &now).len();
            if changed > 0 {
                fails = true;
                // Any other name can hold the player's
                let name = place.file_name().and_then(|name| name.to_str()).filter(|name| ["LeafPeek", "LeafPeekData"].contains(name)).unwrap_or("a place named after LeafPeek");
                told.push(format!("FAILED: while the tests ran, {changed} files or folders changed in {name}, in the player's home folder"));
            }
        }
        if hidden > 0 {
            told.push(format!("NOT watched to the end: {hidden} files or folders that the system showed only before or only after the tests"));
        }
        if fails {
            told.push("  A test may write only below the system's temporary folder. If you or another program did this meanwhile, run the tests again.".to_owned());
        }
        (!told.is_empty()).then(|| (told.join("\n"), fails))
    }

    /// What is watched and what is not, so that somebody sees when it is nothing.
    pub fn told(&self) -> String {
        let folder = |(number, Watched { files, .. }): (usize, &Watched)| {
            let name = if number == 0 { "LeafPeek's folder" } else { "the data folder that its settings name" };
            let count = files.found.len();
            if count == 0 { format!("{name} is not there") } else { format!("{name} is watched by its names, sizes and times: {count} files and folders") }
        };
        let mut told = self.data.iter().enumerate().map(folder).collect::<Vec<_>>().join("\n");
        _ = write!(told, "\n{} other places of LeafPeek's are watched", self.elsewhere.len());
        let unseen: usize = self.data.iter().map(|one| &one.files).chain(self.elsewhere.values()).map(|files| files.unseen.len()).sum();
        if unseen > 0 {
            _ = write!(told, "\nNOT watched: {unseen} files or folders in them, which the system does not show or a link leads too far from");
        }
        if self.settings_unread {
            told.push_str("\nNOT watched: a data folder that the settings may name, since settings/core.yaml does not read");
        }
        told
    }
}

/// What lies directly in this folder and is called after LeafPeek.
fn named_after_leafpeek(folder: &Path) -> Vec<PathBuf> {
    let there = std::fs::read_dir(folder).into_iter().flatten().flatten();
    there.filter(|one| one.file_name().to_string_lossy().to_lowercase().contains("leafpeek")).map(|one| one.path()).collect()
}

/// The data folder that the settings name, if they name one. An error when nobody can know, since they are there and do not read. The host's own `read_values` takes
/// such settings for empty.
fn named_folder(leafpeek: &Path, home: &Path) -> Result<Option<PathBuf>, String> {
    let read = match std::fs::read(leafpeek.join("settings").join("core.yaml")) {
        Ok(read) => read,
        Err(error) if error.kind() == ErrorKind::NotFound => return Ok(None),
        Err(error) => return Err(error.to_string()),
    };
    let data = parse(&read)?;
    let named = data.pairs(data.root).iter().find(|(name, _)| matches!(data.get(*name), Item::Text(name) if name == "data_folder"));
    let Some(Value::Text(value)) = named.and_then(|(_, value)| Value::of(data.get(*value))) else { return Ok(None) };
    Ok(Some(chosen(&value, leafpeek, home, &files::Disk, false).0))
}

/// The path without links and `..`, as far as it is there.
fn resolved(path: &Path) -> PathBuf {
    let real = |above: &Path| Some(std::fs::canonicalize(above).ok()?.join(path.strip_prefix(above).ok()?));
    path.ancestors().find_map(real).unwrap_or_else(|| path.to_owned())
}

impl Files {
    /// The folder or file itself and all below it, through links too.
    ///
    /// `without`: folders that are watched on their own.
    fn below(top: &Path, home: &Path, without: &[PathBuf]) -> Self {
        // Each folder that is listed whole. What a link leads to is listed once, so links in a circle come to an end
        let mut whole = vec![resolved(top)];
        let holds_all = [resolved(top), resolved(home)];
        let (mut all, mut left) = (Self::default(), vec![PathBuf::new()]);
        while let Some(below) = left.pop() {
            let path = whole.first().map(|top| if below.as_os_str().is_empty() { top.clone() } else { top.join(&below) }).unwrap_or_default();
            if without.contains(&path) {
                continue;
            }
            if let Err(error) = all.take((&path, &below), &mut left, &mut whole, &holds_all)
                && error.kind() != ErrorKind::NotFound
            {
                all.unseen.insert(below);
            }
        }
        all
    }

    fn take(&mut self, (path, below): (&Path, &Path), left: &mut Vec<PathBuf>, whole: &mut Vec<PathBuf>, holds_all: &[PathBuf]) -> std::io::Result<()> {
        let mut about = std::fs::symlink_metadata(path)?;
        if about.is_symlink() {
            let to = std::fs::read_link(path).ok();
            self.found.insert(below.to_owned(), There::Link(to.clone(), None));
            about = std::fs::metadata(path)?;
            if !about.is_dir() {
                self.found.insert(below.to_owned(), There::Link(to, Some((about.len(), about.modified().ok()))));
                return Ok(());
            }
            let real = std::fs::canonicalize(path)?;
            let own = path.parent().map(resolved).zip(path.file_name()).map(|(folder, name)| folder.join(name));
            match leads(&real, own.as_deref(), whole, holds_all) {
                Leads::ToListed => return Ok(()),
                Leads::TooFar => {
                    self.unseen.insert(below.to_owned());
                    return Ok(());
                }
                Leads::Further => whole.push(real),
            }
        } else if about.is_dir() {
            self.found.insert(below.to_owned(), There::Folder);
        } else {
            self.found.insert(below.to_owned(), There::File(about.len(), about.modified().ok()));
            return Ok(());
        }
        let mut names = std::fs::read_dir(path)?.map(|one| Ok(one?.file_name())).collect::<std::io::Result<Vec<_>>>()?;
        names.sort(); // so that of two links to one folder the same one is followed each time
        left.extend(names.into_iter().rev().map(|name| below.join(name)));
        Ok(())
    }

    fn hides(&self, path: &Path) -> bool {
        !self.unseen.is_empty() && path.ancestors().any(|above| self.unseen.contains(above))
    }
}

#[derive(Debug, PartialEq, Eq)]
enum Leads {
    /// To what is listed anyway.
    ToListed,
    /// To a folder that holds the home folder, or all that is listed here.
    TooFar,
    Further,
}

/// Where a link leads. `own` is its own path: on Windows a disk can lie in a folder instead of under a letter, and then that folder is a link that leads to itself.
fn leads(real: &Path, own: Option<&Path>, whole: &[PathBuf], holds_all: &[PathBuf]) -> Leads {
    if own != Some(real) && whole.iter().any(|listed| real.starts_with(listed)) {
        Leads::ToListed
    } else if holds_all.iter().any(|folder| folder.starts_with(real)) {
        Leads::TooFar
    } else {
        Leads::Further
    }
}

/// What tests wrote into a home folder made for them, told as in `by_kind`: they are the names that would stand in the player's own.
pub fn told_by_kind(written: &[PathBuf]) -> String {
    let (in_data, others): (Vec<&PathBuf>, Vec<&PathBuf>) = written.iter().partition(|path| path.starts_with("LeafPeekData"));
    let in_data: Vec<(&Path, &'static str)> = in_data.into_iter().map(|path| (path.strip_prefix("LeafPeekData").unwrap_or(path), "new")).collect();
    let others = if others.is_empty() { String::new() } else { format!("\n  outside LeafPeek's data folder: {} new", others.len()) };
    by_kind(&in_data) + &others
}

/// Whether another program holds this file, as a LeafPeek that runs does. The file is only opened for reading, and a lock that was free is let go at once.
fn is_held(lock: &Path) -> bool {
    File::open(lock).is_ok_and(|file| matches!(file.try_lock_shared(), Err(TryLockError::WouldBlock)))
}

/// What was seen before and is not seen afterwards counts as a change, whatever the reason. What only the first list could not see is no change: `newly_hidden`.
fn changes<'a>(before: &'a Files, after: &'a Files) -> Vec<(&'a Path, &'static str)> {
    let gone = before.found.keys().filter(|path| !after.found.contains_key(*path));
    let gone = gone.map(|path| (path.as_path(), if after.hides(path) { "not shown any more" } else { "gone" }));
    let other = after.found.iter().filter_map(|(path, now)| match before.found.get(path) {
        None => (!before.hides(path)).then_some((path.as_path(), "new")),
        Some(then) => (then != now).then_some((path.as_path(), "changed")),
    });
    gone.chain(other).collect()
}

/// How many files or folders only one of the two lists could not look into.
fn newly_hidden(before: &Files, after: &Files) -> usize {
    before.unseen.symmetric_difference(&after.unseen).count()
}

/// A line for each kind of folder, as in "recordings: 2 changed, 1 new".
fn by_kind(changed: &[(&Path, &'static str)]) -> String {
    let mut kinds: BTreeMap<&str, BTreeMap<&str, usize>> = BTreeMap::new();
    for (path, how) in changed {
        let first = path.components().next().and_then(|first| first.as_os_str().to_str());
        let kind = first.map_or("the folder itself", |first| KINDS.into_iter().find(|kind| *kind == first).unwrap_or("something else"));
        *kinds.entry(kind).or_default().entry(how).or_default() += 1;
    }
    let line = |(kind, hows): (&str, BTreeMap<&str, usize>)| format!("\n  {kind}: {}", hows.iter().map(|(how, count)| format!("{count} {how}")).collect::<Vec<_>>().join(", "));
    kinds.into_iter().map(line).collect()
}

#[cfg(test)]
#[allow(clippy::unwrap_used, clippy::indexing_slicing)]
mod tests {
    use std::time::Duration;

    use super::*;

    /// A home folder made here, with a data folder in it.
    struct Home(PathBuf);

    impl Home {
        fn new(name: &str) -> Self {
            let home = Self(std::env::temp_dir().join(format!("leafpeek-players-files-{}-{name}", std::process::id())));
            home.write("LeafPeekData/settings/core.yaml", "a: 1");
            home.write("LeafPeekData/logs/core.log", "x");
            home.write("LeafPeekData/running.lock", "");
            home
        }

        fn write(&self, name: &str, text: &str) {
            let path = self.0.join(name);
            std::fs::create_dir_all(path.parent().unwrap()).unwrap();
            std::fs::write(path, text).unwrap();
        }

        fn listed(&self) -> Listed {
            Listed::of(&self.0.join("LeafPeekData"), &self.0)
        }
    }

    impl Drop for Home {
        fn drop(&mut self) {
            _ = std::fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn what_a_test_did_in_the_data_folder_is_told_by_its_kind_alone() {
        let home = Home::new("changes");
        let before = home.listed();
        assert!(home.listed().since(&before).is_none());
        home.write("LeafPeekData/settings/plugins/one.yaml", "secret");
        home.write("LeafPeekData/Somebody/a", "");
        std::fs::remove_file(home.0.join("LeafPeekData/logs/core.log")).unwrap();
        // The same size, so only the time tells
        let settings = File::options().write(true).open(home.0.join("LeafPeekData/settings/core.yaml")).unwrap();
        settings.set_modified(SystemTime::now() - Duration::from_secs(60)).unwrap();
        let (told, fails) = home.listed().since(&before).unwrap();
        assert!(fails && told.starts_with("FAILED: while the tests ran, something changed 6 files or folders"), "{told}");
        for line in ["logs: 1 gone", "settings: 1 changed, 2 new", "something else: 2 new"] {
            assert!(told.contains(&format!("\n  {line}\n")), "{told}");
        }
        assert!(told.contains("Its logs are among them"), "{told}");
        assert!(!told.contains("secret") && !told.contains("one.yaml") && !told.contains("Somebody") && !told.contains(&home.0.display().to_string()), "{told}");
    }

    #[test]
    fn a_data_folder_that_a_test_made_is_new() {
        let home = Home::new("made");
        std::fs::remove_dir_all(home.0.join("LeafPeekData")).unwrap();
        let before = home.listed();
        home.write("LeafPeekData/logs/core.log", "");
        let (told, fails) = home.listed().since(&before).unwrap();
        assert!(fails && told.contains("changed 3 files") && told.contains("\n  logs: 2 new\n  the folder itself: 1 new\n"), "{told}");
    }

    /// The lock is that of a LeafPeek: `files::Disk` takes it as `leafpeek run` does.
    ///
    /// Here and below, no list has looked at the file before it is held. A list locks what it looks at for a moment, and a program that another test is starting then holds that
    /// too, until it is loaded.
    #[test]
    fn beside_a_leafpeek_that_runs_a_change_in_its_data_folder_is_told_and_is_no_failure() {
        use files::Files;

        let home = Home::new("runs");
        assert!(!home.listed().data[0].runs, "a file that nobody holds says nothing");
        let held = files::Disk.hold(&home.0.join("LeafPeekData/settings.lock"), true).unwrap();
        let before = home.listed();
        home.write("LeafPeekData/logs/core.log", "one line more");
        drop(held);
        let (told, fails) = home.listed().since(&before).unwrap();
        assert!(!fails && told.starts_with("A LeafPeek ran beside the tests") && told.contains("logs: 1 changed"), "{told}");
        // What lies elsewhere is not LeafPeek's doing
        home.write(".config/LeafPeek/a", "");
        let (told, fails) = home.listed().since(&before).unwrap();
        assert!(fails && told.contains("FAILED: while the tests ran, 2 files or folders changed in LeafPeek, in the player's home folder"), "{told}");
    }

    #[test]
    fn a_working_copy_and_what_has_another_name_are_not_looked_at() {
        let home = Home::new("others");
        home.write("LeafPeek/.git/HEAD", "");
        home.write("leafpeek-2/rust/Cargo.toml", "");
        let before = home.listed();
        for name in ["LeafPeek/a", "leafpeek-2/rust/target/b", "Documents/letter.txt", "notes.txt"] {
            home.write(name, "");
        }
        assert!(home.listed().since(&before).is_none());
    }

    #[test]
    fn the_data_folder_that_the_settings_name_is_watched_too() {
        let home = Home::new("named");
        home.write("Records/plugin-data/a", "1");
        let named = home.0.join("Records");
        home.write("LeafPeekData/settings/core.yaml", &format!("data_folder: '{}'", named.display()));
        let before = home.listed();
        assert_eq!(before.data.len(), 2);
        home.write("Records/plugin-data/a", "12");
        let (told, fails) = before.again().since(&before).unwrap();
        assert!(fails && told.contains("changed 1 files") && told.contains("plugin-data: 1 changed"), "{told}");
        // A test that makes the settings name another folder does not hide the first
        home.write("LeafPeekData/settings/core.yaml", "");
        let (told, _) = before.again().since(&before).unwrap();
        assert!(told.contains("plugin-data: 1 changed") && told.contains("settings: 1 changed"), "{told}");
    }

    #[test]
    fn what_was_seen_before_and_not_afterwards_fails_and_what_was_never_seen_is_told() {
        let home = Home::new("unseen");
        let (seen, mut hidden) = (home.listed(), home.listed());
        let files = &mut hidden.data[0].files;
        files.found.retain(|path, _| !path.starts_with("settings/core.yaml"));
        files.unseen.insert("settings".into());
        let (told, fails) = hidden.since(&seen).unwrap();
        assert!(fails && told.contains("settings: 1 not shown any more") && told.contains("NOT watched to the end: 1"), "{told}");
        let (told, fails) = seen.since(&hidden).unwrap();
        assert!(!fails && told.starts_with("NOT watched to the end: 1"), "{told}");
        assert!(hidden.since(&hidden).is_none());
        assert!(hidden.told().contains("NOT watched: 1 files or folders") && !seen.told().contains("NOT"), "{}", hidden.told());
        // One that nobody had seen, hidden only afterwards
        let mut other = home.listed();
        other.data[0].files.unseen.insert("debug".into());
        assert!(other.since(&seen).is_some_and(|(told, fails)| !fails && told.starts_with("NOT watched to the end: 1")));
    }

    #[test]
    fn settings_that_do_not_read_are_told() {
        let home = Home::new("damaged");
        assert!(!home.listed().settings_unread);
        home.write("LeafPeekData/settings/core.yaml", "data_folder: [");
        assert!(home.listed().told().contains("NOT watched: a data folder that the settings may name"));
        // A folder in its place cannot be read as a file
        std::fs::remove_file(home.0.join("LeafPeekData/settings/core.yaml")).unwrap();
        home.write("LeafPeekData/settings/core.yaml/a", "");
        assert!(home.listed().settings_unread);
        std::fs::remove_dir_all(home.0.join("LeafPeekData/settings")).unwrap();
        assert!(!home.listed().settings_unread, "no settings name no folder");
    }

    #[test]
    fn a_named_folder_is_compared_by_where_it_is_and_told_when_it_is_not_there() {
        let home = Home::new("where");
        home.write("LeafPeekData/settings/core.yaml", "data_folder: ~/LeafPeekData/../Records");
        let listed = home.listed();
        assert_eq!(listed.data.len(), 2);
        assert!(listed.told().contains("the data folder that its settings name is not there"), "{}", listed.told());
        home.write("LeafPeekData/settings/core.yaml", "data_folder: ~/Records/../LeafPeekData/logs");
        home.write("Records/a", "");
        assert_eq!(home.listed().data.len(), 1);
    }

    #[test]
    fn a_leafpeek_that_is_there_only_afterwards_excuses_nothing() {
        use files::Files;

        let home = Home::new("afterwards");
        let before = home.listed();
        let _held = files::Disk.hold(&home.0.join("LeafPeekData/settings.lock"), true).unwrap();
        home.write("LeafPeekData/settings/core.yaml", "a: 12");
        let after = before.again();
        assert!(after.data[0].runs && after.since(&before).is_some_and(|(_, fails)| fails));
    }

    #[test]
    fn a_disk_that_lies_in_a_folder_is_listed() {
        let [data, home, disk, deeper] = ["/home/data", "/home", "/home/data/disk", "/home/data/disk/more"].map(PathBuf::from);
        let (whole, holds_all) = ([data.clone()], [data.clone(), home.clone()]);
        assert_eq!(leads(&disk, Some(&disk), &whole, &holds_all), Leads::Further);
        assert_eq!(leads(&disk, Some(&data.join("other")), &whole, &holds_all), Leads::ToListed);
        assert_eq!(leads(&deeper, Some(&data.join("other")), &whole, &holds_all), Leads::ToListed);
        assert_eq!(leads(Path::new("/other"), Some(&disk), &whole, &holds_all), Leads::Further);
        assert_eq!(leads(&home, Some(&disk), &whole, &holds_all), Leads::TooFar);
        assert_eq!(leads(Path::new("/"), Some(&disk), &whole, &holds_all), Leads::TooFar);
    }

    #[test]
    fn a_leafpeek_excuses_only_changes_in_the_folder_that_it_holds() {
        use files::Files;

        let home = Home::new("other-folder");
        home.write("Records/logs/core.log", "");
        home.write("LeafPeekData/settings.lock", "");
        home.write("LeafPeekData/settings/core.yaml", "data_folder: ~/Records");
        let _held = files::Disk.hold(&home.0.join("LeafPeekData/settings.lock"), false).unwrap();
        let before = home.listed();
        home.write("LeafPeekData/logs/core.log", "one more");
        assert!(before.again().since(&before).is_some_and(|(_, fails)| !fails));
        home.write("Records/logs/core.log", "one more");
        assert!(before.again().since(&before).is_some_and(|(_, fails)| fails));
    }

    #[test]
    fn a_data_folder_inside_a_place_named_after_leafpeek_is_listed_once() {
        use files::Files;

        let home = Home::new("inside");
        home.write("LeafPeek-old/records/logs/core.log", "");
        home.write("LeafPeek-old/a", "");
        home.write("LeafPeek-old/records/running.lock", "");
        home.write("LeafPeekData/settings/core.yaml", "data_folder: ~/LeafPeek-old/records");
        let _held = files::Disk.hold(&home.0.join("LeafPeek-old/records/running.lock"), false).unwrap();
        let before = home.listed();
        home.write("LeafPeek-old/records/logs/core.log", "one more");
        let (told, fails) = before.again().since(&before).unwrap();
        assert!(!fails && !told.contains("a place named"), "{told}");
        home.write("LeafPeek-old/a", "1");
        assert!(before.again().since(&before).is_some_and(|(told, fails)| fails && told.contains("1 files or folders changed in a place named")));
    }

    #[test]
    fn what_tests_wrote_into_their_own_home_folder_is_told_by_kind() {
        let written = ["LeafPeekData/recordings/Somebody/a", "LeafPeekData/recordings/b", "LeafPeekData/Somebody", "Somebody.txt"].map(PathBuf::from);
        assert_eq!(told_by_kind(&written), "\n  recordings: 2 new\n  something else: 1 new\n  outside LeafPeek's data folder: 1 new");
    }

    #[test]
    fn a_place_in_the_home_folder_is_not_told_by_its_name() {
        let home = Home::new("place");
        home.write("LeafPeek-Somebody/a", "");
        let before = home.listed();
        home.write("LeafPeek-Somebody/a", "1");
        let (told, fails) = home.listed().since(&before).unwrap();
        assert!(fails && told.contains("1 files or folders changed in a place named after LeafPeek,") && !told.contains("Somebody"), "{told}");
    }

    /// On Windows a junction, which needs no right of its own.
    fn link(at: &Path, to: &Path) {
        #[cfg(unix)]
        std::os::unix::fs::symlink(to, at).unwrap();
        #[cfg(windows)]
        assert!(
            std::process::Command::new("cmd")
                .args(["/D", "/C", "mklink", "/J"])
                .args([at, to].map(|path| path.components().collect::<PathBuf>()))
                .output()
                .unwrap()
                .status
                .success()
        );
    }

    #[test]
    fn what_lies_behind_a_link_is_watched_and_links_in_a_circle_end() {
        let home = Home::new("links");
        home.write("Disk/one/a", "1");
        link(&home.0.join("LeafPeekData/recordings"), &home.0.join("Disk"));
        link(&home.0.join("Disk/again"), &home.0.join("Disk"));
        link(&home.0.join("Disk/one/back"), &home.0.join("LeafPeekData"));
        let before = home.listed();
        assert!(!before.told().contains("NOT"), "{}", before.told());
        std::fs::remove_file(home.0.join("Disk/one/a")).unwrap();
        let (told, fails) = home.listed().since(&before).unwrap();
        assert!(fails && told.contains("changed 1 files") && told.contains("recordings: 1 gone"), "{told}");
        // A folder above one that was followed already is listed too
        home.write("Disk/samples/b", "1");
        link(&home.0.join("LeafPeekData/debug"), &home.0.join("Disk/samples"));
        let before = home.listed();
        home.write("Disk/other", "1");
        assert!(home.listed().since(&before).is_some_and(|(told, fails)| fails && told.contains("recordings: 1 new")));
        // All of the home folder is too much
        link(&home.0.join("LeafPeekData/samples"), &home.0);
        assert!(home.listed().told().contains("NOT watched: 1 files or folders"));
    }
}
