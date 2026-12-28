//! `leafpeek-dev tables icons`: writes `leafpeek/tables/shared-icons.json`, the names of several items that all have the same icon, and the icons that items of
//! different names have (docs/game-data.md, "The items' icons"). Run it after `tables update`. Follows `leafpeek/tools/item_icons.py`.
//!
//! It downloads no picture. Git copies only the file list of the public repository that OSMS Data Explorer's site is made from, and that list has a hash of
//! each file's content: the same hash is the same picture.

use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::Duration;

use types::{Json, Object};

use super::asking::asked;
use super::tables::{Temporary, write};

const REPOSITORY: &str = "https://github.com/ohmi69/osms_datamine_dashboard.git";
/// In that repository; an icon is <the item's ID in 8 digits>.png there.
const FOLDER: &str = "data/current/images/items";
const FILE: &str = "shared-icons.json";
/// How long one of Git's commands may take.
const SLOWEST: Duration = Duration::from_secs(300);
const ABOUT: &str = "The names that several of the game's items have, and whose items all have the same icon, with their IDs; and under 'pictures' the IDs of the \
                     items of each icon that items of different names have. No icon is kept here. Made with `leafpeek tables icons` (docs/game-data.md) by comparing \
                     the hashes in the repository's file list.";

/// What Git prints. It never asks for a name or a password, and uses none that is saved.
fn git(words: &[&str]) -> Result<String, String> {
    asked("git", Command::new("git").args(["-c", "credential.helper="]).args(words).env("GIT_TERMINAL_PROMPT", "0"), SLOWEST)
}

/// Copies a repository's newest file list, with no file's content and no history.
fn newest(repository: &str, into: &Path) -> Result<(), String> {
    git(&["clone", "--quiet", "--depth", "1", "--filter=blob:none", "--no-checkout", repository, &into.to_string_lossy()]).map(drop)
}

/// The hash of each item's icon, by ID, from the file list of a copy of the repository.
fn hashes(copy: &str) -> Result<BTreeMap<i64, String>, String> {
    let list = git(&["-C", copy, "ls-tree", "HEAD", &format!("{FOLDER}/")])?;
    let icon = |line: &str| {
        let (about, path) = line.split_once('\t')?;
        let mut about = about.split_whitespace().skip(1);
        let (kind, hash) = (about.next()?, about.next()?);
        let digits = path.rsplit('/').next()?.strip_suffix(".png")?;
        let fits = kind == "blob" && digits.len() == 8 && digits.bytes().all(|digit| digit.is_ascii_digit());
        Some((digits.parse().ok().filter(|_| fits)?, hash.to_owned()))
    };
    let found: BTreeMap<_, _> = list.lines().filter_map(icon).collect();
    if found.is_empty() { Err(format!("{copy} has no icon in {FOLDER}")) } else { Ok(found) }
}

/// An item's ID and name.
type Item = (i64, String);

/// A curly and a straight apostrophe make no different names, as wherever names are looked up.
fn straight(name: &str) -> String {
    name.replace('\u{2019}', "'")
}

/// Each name that several of these items have when all have the same picture, with their IDs.
fn shared(items: &[Item], pictures: &BTreeMap<i64, String>) -> BTreeMap<String, Vec<i64>> {
    let mut groups = BTreeMap::<String, (&str, BTreeSet<i64>)>::new();
    for (id, name) in items {
        groups.entry(straight(name)).or_insert((name, BTreeSet::new())).1.insert(*id);
    }
    let same = |ids: &BTreeSet<i64>| {
        let mut seen = ids.iter().map(|id| pictures.get(id));
        let first = seen.next().flatten();
        ids.len() > 1 && first.is_some() && seen.all(|one| one == first)
    };
    groups.into_values().filter(|(_, ids)| same(ids)).map(|(name, ids)| (name.to_owned(), ids.into_iter().collect())).collect()
}

/// The IDs of the items of each picture that items of different names have.
fn of_several(items: &[Item], pictures: &BTreeMap<i64, String>) -> Vec<Vec<i64>> {
    let mut groups = BTreeMap::<&str, (BTreeSet<i64>, BTreeSet<String>)>::new();
    for (id, name) in items {
        if let Some(picture) = pictures.get(id) {
            let (ids, names) = groups.entry(picture).or_default();
            ids.insert(*id);
            names.insert(straight(name));
        }
    }
    let mut found: Vec<Vec<i64>> = groups.into_values().filter(|(_, names)| names.len() > 1).map(|(ids, _)| ids.into_iter().collect()).collect();
    found.sort_unstable();
    found
}

/// The file as it is written: one name or picture on a line, so that a change shows as a few changed lines.
fn text(commit: &str, date: &str, names: &BTreeMap<String, Vec<i64>>, several: &[Vec<i64>]) -> String {
    let about = Object::new().with("what", ABOUT).with("repository", REPOSITORY.trim_end_matches(".git")).with("commit", commit).with("date", date);
    let ids = |ids: &Vec<i64>| Json::from(ids.clone()).written();
    let names: Vec<String> = names.iter().map(|(name, own)| format!("  {}: {}", Json::from(name.as_str()).written_in_letters(), ids(own))).collect();
    let groups: Vec<String> = several.iter().map(|own| format!("  {}", ids(own))).collect();
    let about = Json::from(about).written_in_letters();
    format!("{{\n \"about\": {about},\n \"names\": {{\n{}\n }},\n \"pictures\": [\n{}\n ]\n}}\n", names.join(",\n"), groups.join(",\n"))
}

/// The names and the pictures of the list that is there; none without one that can be read.
fn old(path: &Path) -> (Object, Json) {
    let table = std::fs::read(path).ok().and_then(|data| Json::parse_bytes(&data).ok()).filter(|table| table.get("names").is_some());
    let names = table.as_ref().and_then(|table| table.get("names")).and_then(Json::object).cloned().unwrap_or_default();
    let several = table.as_ref().and_then(|table| table.get("pictures")).filter(|several| several.list().is_some()).cloned();
    (names, several.unwrap_or_else(|| Json::List(Vec::new())))
}

/// Writes the list for the items in the folder's item table, from `source`, a copy of the repository, or from a new one. Gives what changed.
pub fn update(source: Option<&Path>, into: &Path) -> Result<Vec<String>, String> {
    let table = into.join("items.json");
    let table = Json::parse_bytes(&std::fs::read(&table).map_err(|error| files::said(&error, &table))?)?;
    let item = |item: &Json| Some((item.get("id")?.whole()?, item.get("name")?.text()?.to_owned()));
    let items: Vec<Item> = table.get("items").and_then(Json::list).unwrap_or_default().iter().filter_map(item).collect();
    let mut temporary = None;
    let copy: PathBuf = match source {
        Some(copy) => copy.to_path_buf(),
        None => {
            let copy = temporary.insert(Temporary::new("icons")?).0.join("copy");
            newest(REPOSITORY, &copy)?;
            copy
        }
    };
    let copy = copy.to_string_lossy();
    let pictures = hashes(&copy)?;
    let (names, several) = (shared(&items, &pictures), of_several(&items, &pictures));
    let commit = git(&["-C", &copy, "log", "-1", "--format=%H %cs"])?;
    let (commit, date) = commit.split_once(' ').ok_or("git told no commit")?;
    let path = into.join(FILE);
    let (before, before_several) = old(&path);
    write(&[(path, text(commit, date, &names, &several))])?;
    let mut changes: Vec<String> = names.keys().filter(|name| !before.has(name)).map(|name| format!("added {name}")).collect();
    changes.extend(before.names().filter(|name| !names.contains_key(*name)).map(|name| format!("removed {name}")));
    let changed = names.iter().filter(|(name, ids)| before.get(name).is_some_and(|old| *old != Json::from(ids.to_vec())));
    changes.extend(changed.map(|(name, _)| format!("changed {name}")));
    if several.iter().map(|ids| Json::from(ids.clone())).collect::<Json>() != before_several {
        changes.push(format!("the shared pictures changed: {}, before {}", several.len(), before_several.list().map_or(0, <[Json]>::len)));
    }
    Ok(changes)
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    #[test]
    fn a_copy_holds_the_file_list_and_no_picture() {
        let folder = Temporary::new("test-icons").unwrap();
        let (from, copy) = (folder.0.join("from"), folder.0.join("copy"));
        std::fs::create_dir_all(from.join(FOLDER)).unwrap();
        for (name, picture) in [("02000000.png", "red"), ("02000001.png", "red"), ("02000002.png", "blue"), ("readme.txt", "no icon"), ("123.png", "no item")] {
            std::fs::write(from.join(FOLDER).join(name), picture).unwrap();
        }
        let at = from.to_string_lossy().into_owned();
        let who = ["-c", "user.name=Nobody", "-c", "user.email=nobody@example.com", "-c", "commit.gpgsign=false"];
        git(&["init", "--quiet", &at]).unwrap();
        git(&["-C", &at, "config", "uploadpack.allowFilter", "true"]).unwrap(); // as the real site allows it
        git(&["-C", &at, "add", "."]).unwrap();
        git(&[&["-C", &at], &who[..], &["commit", "--quiet", "-m", "made"]].concat()).unwrap();
        let address = if cfg!(windows) { format!("file:///{}", at.replace('\\', "/")) } else { format!("file://{at}") };
        newest(&address, &copy).unwrap();
        let copy = copy.to_string_lossy();
        let found = hashes(&copy).unwrap();
        assert_eq!(found.keys().copied().collect::<Vec<_>>(), [2_000_000, 2_000_001, 2_000_002]);
        assert!(found.get(&2_000_000) == found.get(&2_000_001) && found.get(&2_000_000) != found.get(&2_000_002));
        let held = git(&["-C", &copy, "cat-file", "--batch-all-objects", "--batch-check"]).unwrap();
        assert!(held.contains(" tree ") && !held.contains(" blob "), "{held}");
    }
}
