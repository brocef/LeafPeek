//! A player goes from LeafPeek 0.3 to this one with their data folder. `rust/books/old-folders/0.3.0.json` holds a small one that 0.3 wrote on 27 December 2026
//! while it read made-up pictures: every name in it is made up, and its pictures are plain grey. Each file stands there as text, or as `hex`.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Arc;
use std::sync::atomic::Ordering;
use std::time::Duration;

use common::{Folder, Given, PATIENCE, asked, run, run_on, when};
use overlay::settings::OverlaySettings;
use server::page_link::Keys;
use system::{Action, Canvas, Event, GameWindow, Shape, Size};
use types::Json;

const OLD: &str = include_str!("../../books/old-folders/0.3.0.json");
/// The files that a LeafPeek changes when it is played with. The logs grow.
const CHANGES: [&str; 5] = [
    "overlay.json",
    "plugin-data/market_analyzer/scans.sqlite3",
    "plugin-data/progression_tracker/current.json",
    "plugin-data/progression_tracker/sessions.jsonl",
    "settings/core.yaml",
];

/// The files of the old folder, by their paths with `/`.
fn old() -> BTreeMap<String, Vec<u8>> {
    let kept = Json::parse(OLD).unwrap();
    let content = |file: &Json| match file.get("hex").and_then(Json::text) {
        Some(hex) => hex.as_bytes().chunks(2).map(|two| u8::from_str_radix(std::str::from_utf8(two).unwrap(), 16).unwrap()).collect(),
        None => file.get("text").and_then(Json::text).unwrap().as_bytes().to_vec(),
    };
    kept.object().unwrap().iter().map(|(path, file)| (path.to_string(), content(file))).collect()
}

fn written() -> Folder {
    let folder = Folder::new();
    for (path, content) in old() {
        let path = folder.0.join(path);
        std::fs::create_dir_all(path.parent().unwrap()).unwrap();
        std::fs::write(path, content).unwrap();
    }
    folder
}

/// Every file below the folder, by its path with `/`.
fn every_file(top: &Path, folder: &Path, found: &mut BTreeMap<String, Vec<u8>>) {
    for one in std::fs::read_dir(folder).unwrap() {
        let path = one.unwrap().path();
        if path.is_dir() {
            every_file(top, &path, found);
        } else {
            let name = path.strip_prefix(top).unwrap().components().map(|part| part.as_os_str().to_str().unwrap()).collect::<Vec<_>>().join("/");
            found.insert(name, std::fs::read(&path).unwrap());
        }
    }
}

/// A canvas that clicks once on the Tracker's chip, which folds its card, so that the overlay writes its file anew.
#[derive(Default)]
struct Folds {
    chip: Option<Action>,
    clicked: bool,
}

impl Canvas for Folds {
    fn show(&mut self, _: &GameWindow, shapes: &[Shape]) {
        let button = |text: &str| shapes.iter().find_map(|shape| if let Shape::Button(button) = shape { (button.text == text).then_some(button) } else { None });
        // Once the card shows its lines, where 0.3 left it
        let there = button("Progression Tracker").is_some_and(|card| (card.x, card.y) == (109.0, 532.0)) && button("Resume").is_some();
        self.chip = there.then(|| button("Tracker")).flatten().map(|chip| chip.action.clone());
    }

    fn hide(&mut self) {}

    fn wait(&mut self, longest: Duration, act: &mut dyn FnMut(Event)) {
        if !self.clicked
            && let Some(chip) = self.chip.take()
        {
            self.clicked = true;
            act(Event::Pressed(chip));
        }
        std::thread::sleep(longest); // the pace of the loop, which nothing here wakes
    }

    fn close(&mut self) {}

    fn measure(&mut self, text: &str, size: f64, _: look::Face, _: u16, _: f64) -> f64 {
        text.chars().count() as f64 * size * 0.6
    }

    fn pointer(&self) -> Option<(f64, f64)> {
        None
    }
}

/// A log that keeps nothing.
struct Quiet;

impl host::given::CoreLog for Quiet {
    fn take(&self, _: host::given::Line) {}
}

fn plugin(view: &Json, name: &str) -> Json {
    let plugins = view.get("plugins").and_then(Json::list).unwrap();
    plugins.iter().find(|plugin| plugin.get("name").and_then(Json::text) == Some(name)).unwrap_or_else(|| panic!("no plugin {name}")).clone()
}

#[test]
fn a_folder_of_0_3_is_played_on_and_nothing_in_it_is_lost() {
    let (folder, old) = (written(), old());
    let text = |name: &str| std::fs::read_to_string(folder.0.join(name)).unwrap();
    let given = Given { overlay: || Ok(Box::new(Folds::default())), game: Size { width: 1366, height: 768 }, ..Given::default() };
    let run = run_on(&folder.0, &["run", "--overlay", "--port", "0"], given);
    let running = run.lines.recv_timeout(PATIENCE).unwrap();
    // The player's own plugin is found, and is off since they turned it off
    assert!(running.starts_with("Running with Market Analyzer, Party Quester, Progression Tracker. Turned off: Debugger, Leaf Counter."), "{running}");
    let port: u16 = run.lines.recv_timeout(PATIENCE).unwrap().trim().strip_prefix("The plugins are at http://127.0.0.1:").unwrap().parse().unwrap();
    let view = || Json::parse(&asked(port, "GET /view", "").1).unwrap();
    let send = |message: &str| assert_eq!(asked(port, "POST /send", message).0, "HTTP/1.0 204 No Content", "{message}");
    let shows = |name: &str, part: &str, said: &str| when(said, || plugin(&view(), name).get(part).is_some_and(|part| part.written().contains(said)).then_some(()));

    // The settings
    let now = view();
    assert_eq!(now.get("settings").and_then(|core| core.get("screenshots_kept")), Some(&Json::from(902)));
    let setting = |of: &str, name: &str| plugin(&now, of).get("settings").and_then(|own| own.get(name)).cloned();
    assert_eq!(setting("market_analyzer", "lookback_days"), Some(7.into()));
    assert_eq!(setting("progression_tracker", "away_after_minutes"), Some(4.into()));
    assert_eq!(setting("leaf_counter", "greeting"), Some(r#"run 2: ü # "x""#.into()));
    // The market
    shows("market_analyzer", "web_panel", "28 shop visits, 172 listings");
    // The session that was not ended yet goes to the others, with what it had
    shows("progression_tracker", "panel", "\"Resume\"");
    when("the Tracker's card is not where it was", || text("overlay.json").contains("\"folded\": [\"progression_tracker\"]").then_some(()));
    send(r#"{"type": "click", "plugin": "progression_tracker", "id": "End"}"#);
    let (sessions, before) = ("plugin-data/progression_tracker/sessions.jsonl", String::from_utf8(old["plugin-data/progression_tracker/sessions.jsonl"].clone()).unwrap());
    when("the session is not written", || (text(sessions).lines().count() == 4 && text(sessions).ends_with('\n')).then_some(()));
    let ended = text(sessions).strip_prefix(&before).map(|line| Json::parse(line.trim_end()).unwrap()).expect("the sessions before are not as they were");
    let kept = Json::parse(std::str::from_utf8(&old["plugin-data/progression_tracker/current.json"]).unwrap()).unwrap();
    for (name, value) in kept.object().unwrap().iter() {
        assert_eq!(ended.get(name), Some(value), "{name}");
    }
    send(r#"{"type": "setting", "owner": "core", "name": "screenshots_kept", "value": 950}"#);
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0, "{}", run.errors.lock().unwrap());
    assert_eq!(*run.errors.lock().unwrap(), "");

    // What is there now
    let mut now = BTreeMap::new();
    every_file(&folder.0, &folder.0, &mut now);
    // What is said of the pace is new, and the 4 that the player chose stays
    let without_the_pace_s_words = |text: &str| text.lines().filter(|line| !line.starts_with("# The most pictures read each second")).collect::<Vec<_>>().join("\n");
    let settings = String::from_utf8(old["settings/core.yaml"].clone()).unwrap().replace("screenshots_kept: 902", "screenshots_kept: 950");
    assert!(settings.contains("\npictures_per_second: 4\n"));
    assert_eq!(without_the_pace_s_words(&text("settings/core.yaml")), without_the_pace_s_words(&settings));
    let places = OverlaySettings::read(Arc::new(files::Disk), &folder.0.join("overlay.json"), "0").places;
    assert_eq!(places, {
        let before = written();
        OverlaySettings::read(Arc::new(files::Disk), &before.0.join("overlay.json"), "0").places
    });
    assert!(text("overlay.json").contains(r#""progression_tracker": [109.0, 532.0]"#), "{}", text("overlay.json"));
    for (name, content) in &old {
        if name.starts_with("logs/") {
            assert!(now[name].starts_with(content), "{name} does not go on");
        } else if !CHANGES.contains(&name.as_str()) {
            assert!(now.get(name) == Some(content), "{name} is not as it was");
        }
    }
    let new: Vec<_> = now.keys().filter(|name| !old.contains_key(*name)).collect();
    assert_eq!(new, ["running.lock", "settings.lock"]);
    assert!(!now.contains_key("plugin-data/progression_tracker/current.json"));
}

#[test]
fn the_commands_and_the_overlays_link_find_what_0_3_kept() {
    let folder = written();
    let says = |words: &[&str]| {
        let run = run(&folder.0, words);
        assert_eq!(run.ended.join().unwrap(), 0, "{words:?}: {}", run.errors.lock().unwrap());
        run.lines.iter().collect::<String>()
    };
    let items = says(&["items"]);
    assert!(items.contains("not in the tables: 2 ") && items.contains("Wobbly Pebble") && items.contains("Bent Spoon") && items.contains("pictures without a name: 2"), "{items}");
    let capture = says(&["recording", "info", "capture-20261227-211447"]);
    assert!(capture.contains("a kept one") && capture.contains("with ü"), "{capture}");
    let price = says(&["price", "Black Napoleon", "--stats", "LUK+8", "--days", "1000"]); // the folder grows older
    assert!(price.contains("clean"), "{price}");
    let keys = Keys::new(Arc::new(files::Disk), &folder.0, Arc::new(Quiet));
    assert_eq!(keys.get("https://example.org"), Some([b'k'; 32]));
}
