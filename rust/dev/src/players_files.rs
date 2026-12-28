//! Whether something changed in the player's own files while the tests ran. It is asked where no system keeps the tests out of them: on Windows and Linux
//! (`keeping_out`). What lies there is listed before and after, by name, size and time, and the two lists are compared. No file is read.
//!
//! **What is listed:** LeafPeek's data folder, and whatever has "leafpeek" in its name directly in the home folder or where programs keep their own things in it. A
//! working copy of LeafPeek's repository is left out.
//!
//! **What this does not see:** a test that writes somewhere else in the home folder, or into a data folder that the settings name; and one that puts back the same
//! size and time. It also says nothing for certain of the data folder while a LeafPeek runs, which writes there itself: a change is told then, and is no failure.

use std::collections::BTreeMap;
use std::fmt::Write;
use std::fs::{File, TryLockError};
use std::path::{Path, PathBuf};
use std::time::SystemTime;

use host::data_folder::leafpeek_folder;

/// Where programs keep things of their own, below the home folder. The first is the home folder itself.
const PLACES: [&str; 8] = ["", "AppData/Roaming", "AppData/Local", "AppData/LocalLow", "Documents", ".config", ".cache", ".local/share"];

/// What a LeafPeek that runs holds: `Around::hold` and `hold_settings`.
const LOCKS: [&str; 2] = ["running.lock", "settings.lock"];

/// How many paths are named.
const NAMED: usize = 20;

/// What the list keeps of a file. A folder has neither size nor time: what changed in it shows by itself.
#[derive(Debug, Clone, PartialEq, Eq)]
enum There {
    Folder,
    /// Also a link, which is not followed.
    File(u64, Option<SystemTime>),
}

type Files = BTreeMap<PathBuf, There>;

/// The player's files at one moment.
pub struct Listed {
    /// By their paths below the data folder.
    in_data: Files,
    /// The other places of LeafPeek's, by their whole paths.
    elsewhere: BTreeMap<PathBuf, Files>,
    /// A LeafPeek uses the data folder.
    runs: bool,
}

impl Listed {
    /// The player's own, by the environment that this command was started with.
    pub fn now() -> Result<Self, String> {
        let home = std::env::home_dir().ok_or("the home folder is not known")?;
        Ok(Self::of(&leafpeek_folder(std::env::var("LEAFPEEK_DATA").ok().as_deref(), &home), &home))
    }

    fn of(data: &Path, home: &Path) -> Self {
        let elsewhere = PLACES.iter().flat_map(|place| named_after_leafpeek(&home.join(place)));
        let elsewhere = elsewhere.filter(|path| path != data && !path.join("rust/Cargo.toml").exists() && !path.join(".git").exists());
        let runs = LOCKS.iter().any(|lock| is_held(&data.join(lock)));
        Self { in_data: files(data), elsewhere: elsewhere.map(|path| (path.clone(), files(&path))).collect(), runs }
    }

    /// What is to be told of the changes since then, and whether it makes the tests fail. None when nothing changed.
    pub fn since(&self, before: &Self) -> Option<(String, bool)> {
        let (in_data, mut told, mut fails) = (changes(&before.in_data, &self.in_data), String::new(), false);
        if !in_data.is_empty() {
            let runs = before.runs || self.runs;
            fails = !runs;
            let begin = if runs { "A LeafPeek ran beside the tests, so nobody can say whether it or a test changed" } else { "FAILED: while the tests ran, something changed" };
            _ = write!(told, "{begin} {} files or folders in LeafPeek's data folder, which is the player's:", in_data.len());
            in_data.iter().take(NAMED).for_each(|(path, how)| _ = write!(told, "\n  {how}: {}", path.display()));
            if in_data.len() > NAMED {
                _ = write!(told, "\n  and {} more", in_data.len() - NAMED);
            }
        }
        let none = Files::new();
        let mut places: Vec<&PathBuf> = before.elsewhere.keys().chain(self.elsewhere.keys()).collect();
        places.sort();
        places.dedup();
        for place in places {
            let of = |listed: &'_ Self| listed.elsewhere.get(place).unwrap_or(&none).clone();
            let changed = changes(&of(before), &of(self)).len();
            if changed > 0 {
                fails = true;
                let name = place.file_name().unwrap_or_default().to_string_lossy();
                _ = write!(
                    told,
                    "{}FAILED: while the tests ran, {changed} files or folders changed in {name}, in the player's home folder",
                    if told.is_empty() { "" } else { "\n" }
                );
            }
        }
        if fails {
            told.push_str("\n  A test may write only below the system's temporary folder. If you or another program did this meanwhile, run the tests again.");
        }
        (!told.is_empty()).then_some((told, fails))
    }

    /// What is watched, so that somebody sees when it is nothing.
    pub fn told(&self) -> String {
        let there = if self.in_data.is_empty() { "is not there" } else { "is watched by its names, sizes and times" };
        format!("LeafPeek's data folder {there}: {} files and folders, and {} other places of LeafPeek's", self.in_data.len(), self.elsewhere.len())
    }
}

/// What lies directly in this folder and is called after LeafPeek.
fn named_after_leafpeek(folder: &Path) -> Vec<PathBuf> {
    let there = std::fs::read_dir(folder).into_iter().flatten().flatten();
    there.filter(|one| one.file_name().to_string_lossy().to_lowercase().contains("leafpeek")).map(|one| one.path()).collect()
}

/// The folder or file itself, whose path is empty, and all below it. None for what is not there or cannot be looked at.
fn files(top: &Path) -> Files {
    let (mut found, mut left) = (Files::new(), vec![PathBuf::new()]);
    while let Some(below) = left.pop() {
        let path = if below.as_os_str().is_empty() { top.to_owned() } else { top.join(&below) };
        let Ok(about) = std::fs::symlink_metadata(&path) else { continue };
        if about.is_dir() {
            left.extend(std::fs::read_dir(&path).into_iter().flatten().flatten().map(|one| below.join(one.file_name())));
            found.insert(below, There::Folder);
        } else {
            found.insert(below, There::File(about.len(), about.modified().ok()));
        }
    }
    found
}

/// Whether another program holds this file, as a LeafPeek that runs does. The file is only opened for reading, and a lock that was free is let go at once.
fn is_held(lock: &Path) -> bool {
    File::open(lock).is_ok_and(|file| matches!(file.try_lock_shared(), Err(TryLockError::WouldBlock)))
}

fn changes<'a>(before: &'a Files, after: &'a Files) -> Vec<(&'a Path, &'static str)> {
    let gone = before.keys().filter(|path| !after.contains_key(*path)).map(|path| (path.as_path(), "gone"));
    let other = after.iter().filter_map(|(path, now)| match before.get(path) {
        None => Some((path.as_path(), "new")),
        Some(then) => (then != now).then_some((path.as_path(), "changed")),
    });
    let mut found: Vec<_> = gone.chain(other).collect();
    found.sort();
    found
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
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
    fn what_a_test_did_in_the_data_folder_is_told_by_its_path_alone() {
        let home = Home::new("changes");
        let before = home.listed();
        assert!(home.listed().since(&before).is_none());
        home.write("LeafPeekData/settings/plugins/one.yaml", "secret");
        std::fs::remove_file(home.0.join("LeafPeekData/logs/core.log")).unwrap();
        // The same size, so only the time tells
        let settings = File::options().write(true).open(home.0.join("LeafPeekData/settings/core.yaml")).unwrap();
        settings.set_modified(SystemTime::now() - Duration::from_secs(60)).unwrap();
        let (told, fails) = home.listed().since(&before).unwrap();
        assert!(fails && told.starts_with("FAILED: while the tests ran, something changed 4 files or folders"), "{told}");
        let paths = [("gone", "logs/core.log"), ("changed", "settings/core.yaml"), ("new", "settings/plugins"), ("new", "settings/plugins/one.yaml")];
        for (how, path) in paths {
            let path: PathBuf = path.split('/').collect();
            assert!(told.contains(&format!("\n  {how}: {}\n", path.display())), "{told}");
        }
        assert!(!told.contains("secret") && !told.contains(&home.0.display().to_string()), "{told}");
    }

    #[test]
    fn a_data_folder_that_a_test_made_is_new_and_many_paths_are_counted() {
        let home = Home::new("made");
        std::fs::remove_dir_all(home.0.join("LeafPeekData")).unwrap();
        let before = home.listed();
        (0..30).for_each(|number| home.write(&format!("LeafPeekData/{number:02}"), ""));
        let (told, fails) = home.listed().since(&before).unwrap();
        assert!(fails && told.contains("changed 31 files") && told.contains("\n  new: 18\n  and 11 more"), "{told}");
    }

    /// The lock is that of a LeafPeek: `files::Disk` takes it as `leafpeek run` does.
    #[test]
    fn beside_a_leafpeek_that_runs_a_change_in_its_data_folder_is_told_and_is_no_failure() {
        use files::Files;

        let home = Home::new("runs");
        assert!(!home.listed().runs, "a file that nobody holds says nothing");
        let held = files::Disk.hold(&home.0.join("LeafPeekData/running.lock"), false).unwrap();
        let before = home.listed();
        home.write("LeafPeekData/logs/core.log", "one line more");
        drop(held);
        let (told, fails) = home.listed().since(&before).unwrap();
        assert!(!fails && told.starts_with("A LeafPeek ran beside the tests") && told.contains("changed: "), "{told}");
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
}
