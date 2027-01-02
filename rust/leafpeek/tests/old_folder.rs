//! A player goes from LeafPeek 0.3 or 0.4 to this one with their data folder. What 0.4 left is `tests/from_0_4_0/folder/`, and what can be left of a session is `tests/kept-sessions.json`. The Progression Tracker needs Node,
//! so where a test has none it looks at nothing and says so. `rust/books/old-folders/0.3.0.json` holds a small one that 0.3 wrote on 27 December 2026
//! while it read made-up pictures: every name in it is made up, and its pictures are plain grey. Each file stands there as text, or as `hex`.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;
use std::sync::Arc;
use std::sync::atomic::Ordering;
use std::time::Duration;

use common::{Folder, Given, PATIENCE, Run, asked, complaints, node, run, run_on, when, with_node};
use overlay::settings::OverlaySettings;
use server::page_link::Keys;
use system::{Action, Canvas, Event, GameWindow, Shape, Size};
use types::Json;

const OLD: &str = include_str!("../../books/old-folders/0.3.0.json");
/// The files that a LeafPeek changes when it is played with. The logs grow.
const CHANGES: [&str; 6] = [
    "overlay.json",
    "plugin-data/market_analyzer/scans.sqlite3",
    "plugin-data/progression_tracker/current.json",
    "plugin-data/progression_tracker/sessions.jsonl",
    "settings/core.yaml",
    "settings/plugins/progression_tracker.yaml",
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
    written_of(&old())
}

fn written_of(files: &BTreeMap<String, Vec<u8>>) -> Folder {
    let folder = Folder::new();
    for (path, content) in files {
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

/// A canvas that clicks once on the title bar of the Tracker's card, which folds it, so that the overlay writes its file anew.
#[derive(Default)]
struct Folds {
    title: Option<Action>,
    clicked: bool,
}

impl Canvas for Folds {
    fn show(&mut self, _: &GameWindow, shapes: &[Shape]) {
        let button = |text: &str| shapes.iter().find_map(|shape| if let Shape::Button(button) = shape { (button.text == text).then_some(button) } else { None });
        // Once the card shows its lines, where 0.3 left it
        let title = button("Progression Tracker").filter(|card| (card.x, card.y) == (109.0, 532.0) && button("Resume").is_some());
        self.title = title.map(|title| title.action.clone());
    }

    fn hide(&mut self) {}

    fn wait(&mut self, longest: Duration, act: &mut dyn FnMut(Event)) {
        if !self.clicked
            && let Some(title) = self.title.take()
        {
            self.clicked = true;
            act(Event::Pressed(title));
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

/// Starts LeafPeek on the folder, with that Node. Gives the port of its page too.
fn started(folder: &Folder, node: &Path) -> (Run, u16) {
    let words = with_node(node);
    let run = run(&folder.0, &words.iter().map(String::as_str).collect::<Vec<_>>());
    assert!(run.lines.recv_timeout(PATIENCE).unwrap().starts_with("Running with "));
    let port = port_in(&run.lines.recv_timeout(PATIENCE).unwrap());
    (run, port)
}

fn port_in(line: &str) -> u16 {
    line.trim().strip_prefix("The plugins are at http://127.0.0.1:").unwrap().parse().unwrap()
}

const SESSIONS: &str = "plugin-data/progression_tracker/";

#[test]
fn a_folder_of_0_4_has_its_session_and_its_settings() {
    let Some(node) = node() else { return };
    let mut old = BTreeMap::new();
    let top = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/from_0_4_0/folder");
    every_file(&top, &top, &mut old);
    let folder = written_of(&old);
    let (list, current) = (format!("{SESSIONS}sessions.jsonl"), format!("{SESSIONS}current.json"));
    let (run, port) = started(&folder, &node);
    let tracker = || plugin(&Json::parse(&asked(port, "GET /view", "").1).unwrap(), "progression_tracker");
    let clicks = |id: &str| {
        let button = format!("\"{id}\"");
        when(id, || tracker().get("panel").is_some_and(|panel| panel.written().contains(&button)).then_some(()));
        let message = format!(r#"{{"type": "click", "plugin": "progression_tracker", "id": "{id}"}}"#);
        assert_eq!(asked(port, "POST /send", &message).0, "HTTP/1.0 204 No Content");
    };
    clicks("Resume"); // it is paused, as it was last saved
    assert_eq!(tracker().get("settings").and_then(|own| own.get("only_while_fighting")), Some(&true.into()));
    clicks("End");
    when("the session is not put away", || (!folder.0.join(&current).exists()).then_some(()));
    let text = std::fs::read_to_string(folder.0.join(&list)).unwrap();
    let added = text.strip_prefix(std::str::from_utf8(&old[&list]).unwrap()).expect("the line before is not as it was");
    assert!(added.ends_with('\n') && added.lines().count() == 1, "{added}");
    let (ended, kept) = (Json::parse(added.trim_end()).unwrap(), Json::parse_bytes(&old[&current]).unwrap());
    for (name, value) in kept.object().unwrap().iter().filter(|(name, _)| *name != "seconds") {
        assert_eq!(ended.get(name), Some(value), "{name}");
    }
    let seconds = |of: &Json| of.get("seconds").and_then(Json::whole).unwrap();
    assert!(seconds(&ended) >= seconds(&kept) && ended.get("ended").and_then(Json::text).is_some(), "{added}");
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0, "{}", run.errors.lock().unwrap());
    assert_eq!(complaints(&run.errors), "");
}

#[test]
fn whatever_was_left_of_a_session_is_there_once() {
    let Some(node) = node() else { return };
    let cases = Json::parse(include_str!("../../../tests/kept-sessions.json")).unwrap();
    for case in cases.get("cases").and_then(Json::list).unwrap() {
        let what = case.get("what").and_then(Json::text).unwrap();
        let files = |name: &str| -> BTreeMap<String, Vec<u8>> {
            let content = |file: &Json| match file.whole() {
                Some(size) => [vec![b'a'; size as usize - 1], vec![b'\n']].concat(),
                None => file.text().unwrap().as_bytes().to_vec(),
            };
            case.get(name).and_then(Json::object).unwrap().iter().map(|(file, text)| (format!("{SESSIONS}{file}"), content(text))).collect()
        };
        let (folder, after) = (written_of(&files("before")), files("after"));
        let there = || {
            let mut there = BTreeMap::new();
            every_file(&folder.0, &folder.0.join(SESSIONS), &mut there);
            there
        };
        let (run, port) = started(&folder, &node);
        let says = case.get("says").and_then(Json::text);
        when(what, || {
            let now = plugin(&Json::parse(&asked(port, "GET /view", "").1).unwrap(), "progression_tracker");
            let panel = now.get("panel").map(Json::written).unwrap_or_default();
            // None of them is shown as one to go on with
            (panel.contains("Start session") && !panel.contains("Resume") && says.is_none_or(|says| panel.contains(says))).then_some(())
        });
        run.asked.store(true, Ordering::SeqCst);
        assert_eq!(run.ended.join().unwrap(), 0, "{what}: {}", run.errors.lock().unwrap());
        assert!(there() == after, "{what}: {:?}", there().iter().map(|(name, content)| (name, content.len())).collect::<Vec<_>>());
    }
}

#[test]
fn a_folder_of_0_3_is_played_on_and_nothing_in_it_is_lost() {
    let Some(node) = node() else { return };
    let (folder, old) = (written(), old());
    let text = |name: &str| std::fs::read_to_string(folder.0.join(name)).unwrap();
    let given = Given { overlay: || Ok(Box::new(Folds::default())), game: Size { width: 1366, height: 768 }, ..Given::default() };
    let words = [with_node(&node), vec!["--overlay".to_owned()]].concat();
    let run = run_on(&folder.0, &words.iter().map(String::as_str).collect::<Vec<_>>(), given);
    let running = run.lines.recv_timeout(PATIENCE).unwrap();
    // The player's own plugin is found, and is off since they turned it off
    assert!(running.starts_with("Running with Market Analyzer, Party Quester, Progression Tracker. Turned off: Debugger, Leaf Counter."), "{running}");
    let port = port_in(&run.lines.recv_timeout(PATIENCE).unwrap());
    let view = || Json::parse(&asked(port, "GET /view", "").1).unwrap();
    let send = |message: &str| assert_eq!(asked(port, "POST /send", message).0, "HTTP/1.0 204 No Content", "{message}");
    let shows = |name: &str, part: &str, said: &str| when(said, || plugin(&view(), name).get(part).is_some_and(|part| part.written().contains(said)).then_some(()));

    // The settings
    let now = view();
    assert_eq!(now.get("settings").and_then(|core| core.get("screenshots_kept")), Some(&Json::from(902)));
    let setting = |of: &str, name: &str| plugin(&now, of).get("settings").and_then(|own| own.get(name)).cloned();
    assert_eq!(setting("market_analyzer", "lookback_days"), Some(7.into()));
    assert_eq!(setting("progression_tracker", "only_while_fighting"), Some(true.into())); // what the file has of a setting that is no more is passed over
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
    assert_eq!(complaints(&run.errors), "");

    // What is there now
    let mut now = BTreeMap::new();
    every_file(&folder.0, &folder.0, &mut now);
    // What is said of the pace is new, and the 4 that the player chose stays
    let without_the_pace_s_words = |text: &str| text.lines().filter(|line| !line.starts_with("# The most pictures read each second")).collect::<Vec<_>>().join("\n");
    let settings = String::from_utf8(old["settings/core.yaml"].clone()).unwrap().replace("screenshots_kept: 902", "screenshots_kept: 950");
    assert!(settings.contains("\npictures_per_second: 4\n"));
    assert_eq!(without_the_pace_s_words(&text("settings/core.yaml")), without_the_pace_s_words(&settings));
    // The Progression Tracker has a setting that the file lacks. It is added, and what the player chose stays there, also for the two settings that are no more
    let values = |text: &str| text.lines().filter(|line| !line.is_empty() && !line.starts_with('#')).map(str::to_owned).collect::<BTreeSet<_>>();
    let tracker = "settings/plugins/progression_tracker.yaml";
    let chosen = values(std::str::from_utf8(&old[tracker]).unwrap());
    assert!(chosen.contains("away_after_minutes: 4") && chosen.contains("pause_when_away: true"), "{chosen:?}");
    assert_eq!(values(&text(tracker)), &chosen | &BTreeSet::from(["only_while_fighting: true".to_owned()]));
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
