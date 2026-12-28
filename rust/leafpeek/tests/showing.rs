//! `leafpeek recording shows` and `find`, and what rests on a recording.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};

use common::{Folder, Given, run, run_on};
use files::Disk;
use system::StopRequests;

const LOGIN: (&str, u32, u32) = ("story-entering-000-own-mac", 1366, 768);
const INVENTORY: (&str, u32, u32) = ("story-panels-008-own-mac", 1280, 720);
const CHANNELS: (&str, u32, u32) = ("story-panels-006-own-mac", 1280, 720); // none of the words

struct Place(Folder);

impl Place {
    /// The data folder, and beside it the owner's example as task files.
    fn new() -> Self {
        let folder = Folder::new();
        std::fs::create_dir_all(folder.0.join("files")).unwrap();
        std::fs::write(folder.0.join("files/words.txt"), include_bytes!("../../../tasks/words.txt")).unwrap();
        let place = Self(folder);
        place.task("any", "Any item put up", "recording", "shows: [own-shop to-sell]");
        place.task("items", "Items in your shop", "capture", "shows: [own-shop]");
        place.task("price", "Price window with equipment", "capture", "shows: [own-shop to-sell equipment]\nbesides: a price of 0");
        place
    }

    fn task(&self, id: &str, title: &str, kind: &str, more: &str) {
        let text = format!("title: {title}\nwork: leafpeek.work/x\nkind: {kind}\n{more}\ninstructions: Do it.\n");
        std::fs::write(self.0.0.join(format!("files/{id}.yaml")), text).unwrap();
    }

    /// A recording with these pictures, one a second.
    fn record(&self, path: &str, category: &str, pictures: &[(&str, u32, u32)]) {
        let folder = self.0.0.join(path);
        std::fs::create_dir_all(folder.join("frames")).unwrap();
        let said = if category.is_empty() { String::new() } else { format!(r#", "category": "{category}""#) };
        let mut entries = vec![format!(r#"{{"type": "header", "format": 1, "created": "2026-12-20T18:00:00+01:00", "clock": "monotonic", "platform": "mac"{said}}}"#)];
        for (number, (picture, width, height)) in (1..).zip(pictures) {
            let from = Path::new(env!("CARGO_MANIFEST_DIR")).join(format!("../books/pictures/{picture}.png"));
            std::fs::copy(from, folder.join(format!("frames/{number:06}.png"))).unwrap();
            entries.push(format!(
                r#"{{"type": "frame", "t": {number}.0, "window": 7, "geometry": {{"x": 0, "y": 0, "width": {width}, "height": {height}}}, "drawing": {{"width": {width}, "height": {height}}}, "format": "png", "file": "frames/{number:06}.png"}}"#
            ));
        }
        std::fs::write(folder.join("recording.jsonl"), entries.join("\n") + "\n").unwrap();
    }

    /// The end of a command, what it said, and what it said went wrong.
    fn all(&self, words: &[&str]) -> (i32, String, String) {
        let files = self.0.0.join("files").display().to_string();
        let mut words: Vec<&str> = std::iter::once("recording").chain(words.iter().copied()).collect();
        if ["shows", "find"].contains(&words[1]) {
            words.extend(["--task-files", &files]);
        }
        let run = run(&self.0.0, &words);
        let code = run.ended.join().unwrap();
        let errors = run.errors.lock().unwrap().clone();
        (code, run.lines.iter().collect(), errors)
    }

    fn says(&self, words: &[&str]) -> String {
        let (code, said, errors) = self.all(words);
        assert_eq!((code, errors.as_str()), (0, ""), "{words:?}");
        said
    }

    /// Every file of the data folder with its content.
    fn everything(&self) -> BTreeMap<PathBuf, Vec<u8>> {
        let (mut found, mut folders) = (BTreeMap::new(), vec![self.0.0.clone()]);
        while let Some(folder) = folders.pop() {
            for entry in std::fs::read_dir(folder).unwrap() {
                let path = entry.unwrap().path();
                if path.is_dir() { folders.push(path) } else { _ = found.insert(path.clone(), std::fs::read(path).unwrap()) }
            }
        }
        found
    }
}

/// The lines under one of the three titles of `find`.
fn under<'a>(said: &'a str, title: &str) -> Vec<&'a str> {
    let mut lines = said.lines().skip_while(|line| !line.starts_with(title));
    assert!(lines.next().is_some(), "{title} is missing: {said}");
    lines.take_while(|line| line.starts_with("  ")).map(str::trim).collect()
}

#[test]
fn a_recording_is_read_and_names_the_tasks_that_it_may_answer() {
    let place = Place::new();
    place.task("bag", "Bag", "capture", "shows: [inventory]\nbesides: a Pass in the Etc tab");
    place.task("map", "Map", "capture", "besides: an open minimap");
    place.task("there", "There", "capture", "platform: windows\nshows: [inventory]");
    place.record("recordings/seen", "windows", &[LOGIN, INVENTORY, INVENTORY, CHANNELS]);
    let expected = "\
seen: 4 pictures, 1280 x 720, 1366 x 768, mac
  inventory    pictures 2-3 (2.0-3.0 s)
  before-play  picture 1 (1.0 s)
  not seen: own-shop, player-shop, description, equipment, bundles, long-list
  not looked for: to-sell
Open tasks that it may answer; look at the pictures first:
  bag, Bag: from picture 2 (2.0 s); look for: a Pass in the Etc tab
Open tasks that no word can tell; compare them yourself:
  map, Map; look for: an open minimap
";
    assert_eq!(place.says(&["shows", "seen"]), expected);
}

/// No picture in the repository shows an own shop whole, so that this word is said by hand here (`sights.rs` has the test of its reading).
#[test]
fn the_owner_s_example_one_recording_does_for_three_tasks() {
    let place = Place::new();
    place.record("recordings/shop", "shop", &[CHANNELS; 5]);
    let named = |said: String| under(&said, "Open tasks that it may answer").iter().map(|line| line.split(',').next().unwrap().to_owned()).collect::<Vec<_>>();
    assert_eq!(named(place.says(&["shows", "shop", "--add", "own-shop", "--pictures", "1-4"])), ["items"]);
    // To sell alone in the last picture is not beside the shop
    assert_eq!(named(place.says(&["shows", "shop", "--add", "to-sell", "--pictures", "5"])), ["items"]);
    assert_eq!(named(place.says(&["shows", "shop", "--add", "to-sell equipment", "--pictures", "3-4"])), ["any", "items", "price"]);
    // A capture never does for a task that wants a recording
    place.record("recordings/one", "shop", &[CHANNELS]);
    assert_eq!(named(place.says(&["shows", "one", "--add", "own-shop to-sell equipment", "--pictures", "1"])), ["items", "price"]);
    let found = place.says(&["find", "--task", "price"]);
    assert!(found.starts_with("The words do not say all; look for: a price of 0\n"), "{found}");
    assert_eq!(under(&found, "Shows it"), ["one: picture 1 (1.0 s); 1280 x 720, mac", "shop: pictures 3-4 (3.0-4.0 s); 1280 x 720, mac"]);
    assert_eq!(under(&place.says(&["find", "--task", "any"]), "Shows it").len(), 1);
}

#[test]
fn find_tells_what_shows_it_from_what_nobody_looked_for_and_what_was_not_read() {
    let place = Place::new();
    place.record("recordings/bag", "windows", &[LOGIN, INVENTORY]);
    place.record("recordings/capture-1", "", &[INVENTORY]);
    place.record("tasks/items/items-1", "", &[INVENTORY]);
    let titles = ["Shows it", "Nobody has looked", "Not read yet"];
    let find = |words: &[&str]| {
        let said = place.says(&[&["find"], words].concat());
        titles.map(|title| under(&said, title).join("|"))
    };
    let waiting = "capture-1|items-1 (a result of a task)";
    assert_eq!(find(&["inventory"]), ["", "", &format!("bag|{waiting}")]);
    place.says(&["shows", "bag"]);
    assert_eq!(find(&["inventory"]), ["bag: picture 2 (2.0 s); 1280 x 720, mac", "", waiting]);
    // Both are there, but never in one picture
    assert_eq!(find(&["inventory", "before-play"]), ["", "", waiting]);
    assert_eq!(find(&["inventory to-sell"]), ["", "bag: for to-sell", waiting]);
    assert_eq!(find(&["inventory", "to-sell", "equipment"]), ["", "bag: for to-sell", waiting], "no description stands beside To sell");
    assert_eq!(find(&["own-shop", "to-sell"]), ["", "", waiting], "the shop is surely not there");
    place.says(&["shows", "bag", "--not-seen", "to-sell"]);
    assert_eq!(find(&["inventory", "to-sell"]), ["", "", waiting]);
    // What another LeafPeek read is marked, whether it shows the words or not
    let about = place.0.0.join("recordings/bag/about.json");
    let old = std::fs::read_to_string(&about).unwrap().replace(&format!("\"{}\"", env!("CARGO_PKG_VERSION")), "\"0.0.9\"");
    std::fs::write(&about, old).unwrap();
    let version = env!("CARGO_PKG_VERSION");
    assert_eq!(find(&["inventory"])[0], format!("bag: picture 2 (2.0 s); 1280 x 720, mac; read by LeafPeek 0.0.9, and this is {version}"));
    assert_eq!(find(&["own-shop"]), ["", "", &format!("bag (only by LeafPeek 0.0.9)|{waiting}")]);
}

#[test]
fn nothing_is_written_for_a_capture_or_a_result_and_never_by_find() {
    let place = Place::new();
    place.record("recordings/capture-1", "", &[INVENTORY]);
    place.record("tasks/items/items-1", "", &[INVENTORY]);
    let before = place.everything();
    let result = place.0.0.join("tasks/items/items-1").display().to_string();
    for name in ["capture-1", &result] {
        let said = place.says(&["shows", name]);
        assert!(said.contains("inventory    picture 1 (1.0 s)") && said.contains("the words are not kept"), "{said}");
        assert_eq!(place.all(&["shows", name, "--add", "to-sell", "--pictures", "1"]).0, 2);
        assert_eq!(place.all(&["shows", name, "--not-seen", "to-sell"]).0, 2);
    }
    assert_eq!(place.says(&["shows"]), "1 without a category was left alone.\n");
    place.says(&["find", "inventory"]);
    place.says(&["find", "--task", "items"]);
    assert_eq!(place.everything(), before);
}

#[test]
fn all_with_a_category_are_read_and_what_was_said_stays() {
    let place = Place::new();
    for (name, category, picture) in [("a", "windows", INVENTORY), ("b", "windows", CHANNELS), ("c", "", LOGIN)] {
        place.record(&format!("recordings/{name}"), category, &[picture]);
    }
    std::fs::create_dir_all(place.0.0.join("recordings/d")).unwrap();
    std::fs::write(place.0.0.join("recordings/d/recording.jsonl"), "no recording").unwrap();
    place.says(&["shows", "a", "--add", "to-sell", "--pictures", "1"]);
    let (code, said, errors) = place.all(&["shows"]);
    let of = |name: &str, words: &str| format!("{name:38} {words}\n");
    assert_eq!((code, said), (1, of("a", "inventory") + &of("b", "none of the words") + "1 without a category was left alone.\n"));
    assert!(errors.starts_with("d could not be read: "), "{errors}");
    assert!(!place.0.0.join("recordings/c/about.json").exists());
    let (_, said, _) = place.all(&["find", "inventory", "to-sell"]);
    assert_eq!(under(&said, "Shows it").len(), 1);
}

#[test]
fn what_rests_on_a_recording_is_listed_and_found() {
    let place = Place::new();
    place.record("recordings/bag", "windows", &[INVENTORY]);
    place.says(&["shows", "bag"]);
    place.says(&["describe", "bag", "--needed-by", "leafpeek.work/x"]);
    place.says(&["describe", "bag", "--category", "bags", "--notes", "One bag", "--needed-by", "tests/one.rs"]);
    let listed = place.says(&["list"]);
    assert!(listed.starts_with("bags ") && listed.ends_with("One bag  (needed by leafpeek.work/x, tests/one.rs)\n"), "{listed}");
    let found = place.says(&["find", "inventory"]);
    assert_eq!(under(&found, "Shows it"), ["bag: picture 1 (1.0 s); 1280 x 720, mac; needed by leafpeek.work/x, tests/one.rs"]);
    place.says(&["describe", "bag", "--needed-by", ""]);
    assert!(place.says(&["list"]).ends_with("  One bag\n"));
    // Without --needed-by the category stays required, as it always was
    for words in [&["describe", "bag"][..], &["describe", "bag", "--notes", "x", "--needed-by", "y"]] {
        assert_eq!(place.all(words), (2, String::new(), "error: --category is required, except with --needed-by alone\n".to_owned()));
    }
}

#[test]
fn what_is_asked_wrongly_is_told_and_changes_nothing() {
    let place = Place::new();
    place.task("map", "Map", "capture", "besides: an open minimap");
    place.record("recordings/bag", "windows", &[INVENTORY]);
    let before = place.everything();
    for (words, why) in [
        (&["shows", "bag", "--add", "moon", "--pictures", "1"][..], "moon is not a word of words.txt; the words are own-shop, "),
        (&["shows", "bag", "--add", "to-sell"], "--add needs --pictures"),
        (&["shows", "bag", "--add", "to-sell", "--pictures", "1-9"], "bag has no picture 9"),
        (&["shows", "bag", "--add", "to-sell", "--pictures", "9-1"], "--pictures must be numbers of pictures such as 49-84, not 9-1"),
        (&["shows", "bag", "--pictures", "1"], "--pictures goes with --add"),
        (&["shows", "--add", "to-sell", "--pictures", "1"], "--add, --not-seen and --pictures need the name of a recording"),
        (&["find"], "no word is given"),
        (&["find", "moon"], "moon is not a word"),
        (&["find", "inventory", "--task", "any"], "give either words or --task"),
        (&["find", "--task", "none"], "there is no open task none"),
        (&["find", "--task", "map"], "map has no words to search for, only: an open minimap"),
    ] {
        let (code, said, errors) = place.all(words);
        assert_eq!((code, said.as_str()), (2, ""), "{words:?}");
        assert!(errors.starts_with(&format!("error: {why}")), "{words:?}: {errors}");
    }
    assert_eq!(place.everything(), before);
}

/// Asks the command to stop as soon as it listens.
struct AtOnce;

impl StopRequests for AtOnce {
    fn handle(&self, asked: &'static AtomicBool) -> std::io::Result<()> {
        asked.store(true, Ordering::SeqCst);
        Ok(())
    }

    fn ignore(&self) -> std::io::Result<()> {
        Ok(())
    }
}

#[test]
fn a_reading_that_is_stopped_keeps_nothing() {
    let place = Place::new();
    place.record("recordings/bag", "windows", &[INVENTORY]);
    let before = place.everything();
    let files = place.0.0.join("files").display().to_string();
    for words in [&["recording", "shows", "bag", "--task-files", &files][..], &["recording", "shows", "--task-files", &files]] {
        let run = run_on(&place.0.0, words, Given { files: Arc::new(Disk), stops: Arc::new(AtOnce), ..Given::default() });
        assert_eq!(run.ended.join().unwrap(), 0);
        assert_eq!(run.lines.iter().collect::<String>(), "\nstopped.\n");
    }
    assert_eq!(place.everything(), before);
}
