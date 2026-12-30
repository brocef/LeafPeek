//! What other players are called, what they sell and what they say is in no log. LeafPeek's own plugins run as programs of their own, as in `leafpeek run`, and beside
//! them plugins that draw a seller's name where it cannot be drawn. The engine is a stand-in, which shows what the test says. Follows
//! `test_no_log_keeps_other_players_names_shop_titles_or_chat` in `tests/test_logs.py`. The overlay, which has a log of its own, is given the same names with a made canvas.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::collections::BTreeSet;
use std::io::{BufReader, Write};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Condvar, Mutex};
use std::time::{Duration, Instant};

use common::{Folder, PATIENCE, run_with, when};
use engine::reading_status::ReadingStatus;
use engine::subscriptions::Subscriptions;
use engine::view::{Looked, Shown};
use files::Disk;
use host::core::{Host, Options, Reads, Subscribed, locked};
use host::driven::{Driven, InProgram, Speaks, Steps};
use host::given::{Clock, Log};
use host::held::Shelf;
use host::joining::{CoreLogs, Places, Prints, Sentences};
use host::plugins::{Manifest, Programs, Run, Start, Starts, find};
use look::Face;
use system::{Action, Button, Canvas, GameWindow, Shape, Text};
use telling::logs::Moment;
use types::{Accepted, CharacterInfo, Data, Event, Json, PlayerShop, PlayerShopRow, ReadArea, Snapshot, Value};

#[cfg(unix)]
use mac_dev::posix::PosixProcesses as OwnProcesses;
#[cfg(windows)]
use windows_dev::processes::WinProcesses as OwnProcesses;

// No other text has the first four letters of any of these words, and in each of the five some of those letters are written otherwise where a text is escaped.
const SELLER: &str = "Qwörmby Vexqrell";
const BUYER: &str = "Dqünstoke Okkwavim";
const TITLE: &str = "Zqörblatt Trjinkorium";
const CHAT: &str = "Wjuzzlefen frqobnicates Hjéxagloom";
const PARTY: [&str; 2] = ["Mjïrthagon", "Pljinkettsby"];

/// Whom the events of the engine are about; each is one that a plugin of LeafPeek or the host itself hears.
const EVENTS: [&str; 24] = [
    "level_up",
    "died",
    "death_updated",
    "revived",
    "stint_started",
    "stint_ended",
    "identity_check_started",
    "identity_check_ended",
    "game_window_found",
    "game_window_lost",
    "capture_paused",
    "capture_resumed",
    "problem",
    "new_item",
    "whereabouts_changed",
    "exp_progress",
    "exp_received",
    "item_not_in_table",
    "mesos_gained",
    "item_gained",
    "value_changed",
    "somebody_said",
    "party_changed",
    "shop_opened",
];

/// An engine that shows what the test puts there.
struct Shows {
    shown: Mutex<Shown>,
    news: Subscriptions,
}

impl Reads for Shows {
    fn now(&self) -> Shown {
        locked(&self.shown).clone()
    }
    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        self.news.subscribe(kinds.iter().cloned())
    }
    fn need(&self, _: Option<BTreeSet<String>>) {}
    fn set_rate(&self, _: i64) {}
    fn start(&self) -> Result<(), String> {
        Ok(())
    }
    fn stop(&self) {}
}

impl Steps for Shows {
    fn open(&self) {}
    fn take(&self) {}
}

/// Draws the same wrong thing at each state.
struct Spills(Json);

impl Speaks for Spills {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        let asked = message.get("type").and_then(Json::text) == Some("state");
        Ok(if asked { vec![self.0.clone()] } else { Vec::new() })
    }
    fn broke(&self) -> Vec<String> {
        Vec::new()
    }
}

/// The plugins that draw the name in a part that cannot be drawn, by that part.
fn spills() -> [(&'static str, String); 5] {
    let drawn = |shapes: &str, panel: &str| format!(r#"{{"type": "draw", "shapes": [{shapes}], "panel": [{panel}]}}"#);
    [
        ("spills_colour", drawn(&format!(r#"{{"shape": "box", "x": 0, "y": 0, "width": 1, "height": 1, "colour": "{SELLER}"}}"#), "")),
        ("spills_shape", drawn(&format!(r#"{{"shape": "{SELLER}", "x": 0}}"#), "")),
        ("spills_text", drawn("", &format!(r##"{{"colour": "#ffffff", "parts": [{{"text": ["{SELLER}"]}}]}}"##))),
        ("spills_key", drawn(&format!(r#"{{"shape": "text", "x": 0, "y": 0, "text": "x", "{SELLER}": 1}}"#), "")),
        ("spills_row", drawn("", &format!(r#"{{"colour": "{SELLER}", "parts": []}}"#))),
    ]
}

/// LeafPeek's own plugins as programs, and the others within the test.
struct Both {
    own: Programs,
    others: InProgram,
}

impl Starts for Both {
    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        if start.manifest.own { self.own.start(start) } else { self.others.start(start) }
    }
}

fn repository() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..").canonicalize().unwrap()
}

/// Every plugin that comes with LeafPeek, the Development plugin too, and those that spill. All of them are on.
fn manifests(folder: &Path, log: &Log) -> Vec<Manifest> {
    for (name, _) in spills() {
        std::fs::create_dir_all(folder.join("more").join(name)).unwrap();
        std::fs::write(folder.join("more").join(name).join("plugin.yaml"), format!("title: {name}\ncommand: [none]\nreads: all\n")).unwrap();
    }
    let ours = [repository().join("leafpeek/plugins"), repository().join("leafpeek/devtools")];
    let mut all = find(&Disk, &ours, Path::new("python"), log);
    all.iter_mut().for_each(|one| one.own = true);
    all.extend(find(&Disk, &[folder.join("more")], Path::new("python"), log));
    for one in &all {
        std::fs::create_dir_all(folder.join("settings/plugins")).unwrap();
        std::fs::write(folder.join("settings/plugins").join(format!("{}.yaml", one.name)), "started: true\n").unwrap();
    }
    all
}

fn shown() -> Shown {
    let row = PlayerShopRow { name: "Opal".to_owned(), id: None, category: None, count: 1, per_bundle: 1, price: 900, sold: false, place: None };
    let shop = PlayerShop {
        title: Some(TITLE.to_owned()),
        seller: Some(SELLER.to_owned()),
        rows: vec![Some(row)],
        first_row_visible: Some(true),
        last_row_visible: Some(true),
        scroll_position: Some(0),
        covered: vec![None],
        price_end_covered: vec![false],
        text_in_view: vec![true],
        own_open: None,
        buy_item: true,
        seller_unread: None,
        seller_letters: Vec::new(),
        seller_info: true,
    };
    let info = CharacterInfo { seller: Some(SELLER.to_owned()), answer: "same".into() };
    let values = [
        ("level", Value::Whole(41)),
        ("server", Value::Text("Scania".to_owned())),
        ("player_shop", Value::PlayerShop(shop)),
        ("character_info", Value::CharacterInfo(info)),
        ("chat", Value::Text(CHAT.to_owned())),
    ];
    let accepted = values.map(|(name, value)| (name, Accepted { value: Some(value), read_at: 1.0, visible: true }));
    let area = ReadArea { x: 300, y: 200, width: 400, height: 300, reason: "", scale: 1, down: 0, across: 0, browser: false, exact: false };
    Shown {
        values: Arc::new(Snapshot(accepted.into())),
        looked: Arc::new(Looked { areas: vec![("player_shop", area)], picture: Some((1366, 768)), time: Some(1.0), ..Looked::default() }),
        reading: ReadingStatus::Reading { per_second: Some(4) },
        picture_time: Some(1.0),
        new_picture_time: Some(1.0),
        letters: None,
    }
}

fn event((sequence, kind): (i64, &'static str)) -> Event {
    let data = [("seller", SELLER), ("buyer", BUYER), ("title", TITLE), ("line", CHAT), ("name", SELLER), ("character_name", PARTY[0])];
    Event { kind, stint: 1, time: 1.0, sequence, data: data.map(|(name, text)| (name, Data::Text(text.to_owned()))).into(), frequent: false }
}

/// What is drawn by this plugin, as text.
fn drawn(host: &Host, plugin: &str) -> String {
    let view = host.view();
    let all = view.get("plugins").and_then(Json::list).unwrap();
    all.iter().find(|one| one.get("name").and_then(Json::text) == Some(plugin)).unwrap_or_else(|| panic!("there is no {plugin}")).written()
}

/// All files below the folder.
fn below(folder: &Path) -> Vec<PathBuf> {
    let there = std::fs::read_dir(folder).unwrap().map(|one| one.unwrap().path());
    there.flat_map(|path| if path.is_dir() { below(&path) } else { vec![path] }).collect()
}

/// The words of all that is told here that stand in this text, however they are written: a name can be cut to its first four letters, in capitals, without its second
/// word, or with its letters beyond ASCII escaped, as in JSON, in Rust, as bytes or in an address.
fn names_in(text: &str) -> Vec<&'static str> {
    let plain = |text: &str| text.to_lowercase().replace('\\', ""); // what is escaped twice has more of them
    let text = plain(text);
    let words = [SELLER, BUYER, TITLE, CHAT].into_iter().chain(PARTY).flat_map(str::split_whitespace);
    words.filter(|word| starts_of(word).iter().any(|start| text.contains(&plain(start)))).collect()
}

/// The first four letters of a word, in each way in which they can be written.
fn starts_of(word: &str) -> [String; 5] {
    let start: String = word.chars().take(4).collect();
    let in_an_address = start.bytes().map(|byte| if byte.is_ascii() { char::from(byte).to_string() } else { format!("%{byte:02x}") }).collect();
    [in_json(&start), start.escape_default().to_string(), start.as_bytes().escape_ascii().to_string(), in_an_address, start]
}

/// As it stands in JSON, without the quotes.
fn in_json(text: &str) -> String {
    Json::from(text).written().trim_matches('"').to_owned()
}

#[test]
fn a_name_is_found_however_it_is_written() {
    for written in ["Qwörmby", "QWÖRMBY", "qwör…", r"Qw\u00f6rmby", r"Qw\\u00f6r", r"Qw\u{f6}rmby", r"Qw\xc3\xb6rmby", "Qw%C3%B6rmby"] {
        assert_eq!(names_in(&format!("the plugin {written}: it stopped")), ["Qwörmby"], "{written}");
    }
    let all = [SELLER, BUYER, TITLE, CHAT].join(" ") + " " + &PARTY.join(" ");
    assert_eq!(names_in(&all).join(" "), all);
}

#[test]
fn no_log_keeps_other_players_names_shop_titles_or_chat() {
    let (folder, begun) = (Folder::new(), Instant::now());
    let clock: Clock = Arc::new(move || 1.0 + begun.elapsed().as_secs_f64());
    let files: Arc<dyn files::Files> = Arc::new(Disk);
    let printed: Arc<Mutex<String>> = Arc::default();
    let prints = printed.clone();
    let now = Arc::new(|| Moment { seconds: 1.8e9, offset: 0 });
    let places = Places { files: files.clone(), now, clock: clock.clone(), home: None, version: "0".to_owned(), system: "a test".to_owned(), hiding: None };
    let logs = CoreLogs::new(places, Prints::OnError(Arc::new(move |line| locked(&prints).push_str(line))));
    let log: Log = logs.clone();
    let words = |manifest: &Manifest| Ok(Some(vec![env!("CARGO_BIN_EXE_leafpeek").into(), "plugin".into(), manifest.name.clone().into(), env!("CARGO_PKG_VERSION").into()]));
    let environment = system::keep_out::for_a_program().map(|(name, folders)| (name.into(), folders));
    let starts = Both {
        own: Programs {
            processes: Arc::new(OwnProcesses),
            files: files.clone(),
            environment: environment.into_iter().collect(),
            own: Arc::new(words),
            barred: Arc::new(|_| None),
            ready: Arc::new(|_| true),
        },
        others: InProgram {
            makes: Box::new(|manifest, _| {
                let (_, wrong) = spills().into_iter().find(|(name, _)| *name == manifest.name)?;
                Some(Box::new(Spills(Json::parse(&wrong).unwrap())))
            }),
            version: "0".to_owned(),
            files: files.clone(),
            time: Arc::new(|| 1.8e9),
        },
    };
    let (plugin_logs, logs_folder) = (logs.clone(), folder.0.join("logs"));
    let manifests = manifests(&folder.0, &log);
    let plugins = manifests.len();
    let options = Options {
        folder: folder.0.clone(),
        settings_folder: None,
        home: folder.0.clone(),
        manifests,
        development: None,
        browser: false,
        local: true,
        checking: false,
        usual_rate: None,
        log_file_kb: None,
        log_files_kept: None,
        font_set: None,
        reads: None,
        hide: None,
        collector: None,
        icons: None,
        starts: Arc::new(starts),
        plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(&logs_folder, name, sizes))),
        saying: Arc::new(Sentences::new(reader::analysis::ALL)),
        engine: Box::new(|_| Err("the driven host puts its own here".to_owned())),
        shelf: Shelf::plain(files, Arc::new(|| "20261228-120000".to_owned())),
        log,
        logs,
        clock,
        pause: Arc::new(|_| ()),
        opening_pause: Arc::new(|_| ()),
    };
    let shows = Arc::new(Shows { shown: Mutex::new(shown()), news: Subscriptions::new(engine::Log::default()) });
    let steps = shows.clone();
    let driven = Driven::with_everything(options, Box::new(move |_| Ok(steps))).unwrap_or_else(|why| panic!("{why:?}"));
    driven.start().unwrap();
    driven.step(false).unwrap();
    let counts = r#"[{"item": 4001024, "count": 3, "age": 1, "how": "read"}]"#;
    let members = PARTY.map(|name| format!(r#"{{"name": "{name}", "you": false, "counts": {counts}}}"#)).join(", ");
    let party = format!(r#"{{"party": {{"ends_in": 3600, "members": [{members}]}}, "note": "{} left"}}"#, PARTY[0]);
    assert!(driven.hand("party_quester", &party));
    let typed = |kind: &str, id: &str| Json::parse(&format!(r#"{{"type": "{kind}", "plugin": "market_analyzer", "id": "{id}", "text": "{SELLER}"}}"#)).unwrap();
    for message in [typed("input", "search"), typed("input", BUYER)] {
        driven.host().send(&message).unwrap();
    }
    assert!(driven.host().send(&typed("no such kind", TITLE)).is_err());
    shows.news.publish(&(1..).zip(EVENTS).map(event).collect::<Vec<_>>());

    // Until each has shown that it was given the names: else their logs would show nothing
    let core = || std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap_or_default();
    let host = driven.host();
    when("the plugins do not show what they were given", || {
        driven.step(false).unwrap();
        let refused = spills().iter().all(|(name, _)| core().contains(&format!("the plugin {name}: ")));
        let given = drawn(host, "debugger").contains(&in_json(SELLER))
            && drawn(host, "market_analyzer").contains("Opal")
            && PARTY.iter().all(|name| drawn(host, "party_quester").contains(&in_json(name)));
        (refused && given).then_some(())
    });
    driven.stop();

    let there = below(&folder.0.join("logs"));
    assert_eq!((plugins, there.len()), (10, 11), "{there:?}");
    for path in there {
        let text = std::fs::read_to_string(&path).unwrap();
        assert!(!text.is_empty() && names_in(&text).is_empty(), "{} names {:?}:\n{text}", path.display(), names_in(&text));
    }
    let printed = locked(&printed);
    assert!(names_in(&printed).is_empty(), "{printed}");
}

/// What the overlay's canvas shows, and what is to be pressed on it next.
static SHOWN: Mutex<(Vec<Shape>, Option<Action>)> = Mutex::new((Vec::new(), None));
static CHANGED: Condvar = Condvar::new();
/// Whether the canvas breaks at a name, and says the name.
static BREAKS: AtomicBool = AtomicBool::new(false);

struct Made;

impl Canvas for Made {
    fn show(&mut self, _: &GameWindow, shapes: &[Shape]) {
        locked(&SHOWN).0 = shapes.to_vec();
        CHANGED.notify_all();
    }
    fn hide(&mut self) {}
    fn wait(&mut self, _: Duration, act: &mut dyn FnMut(system::Event)) {
        let (mut shown, _) = CHANGED.wait_timeout_while(locked(&SHOWN), Duration::from_millis(5), |shown| shown.1.is_none()).unwrap();
        let pressed = shown.1.take();
        drop(shown);
        if let Some(action) = pressed {
            act(system::Event::Pressed(action));
        }
    }
    fn close(&mut self) {}
    fn measure(&mut self, text: &str, size: f64, _: Face, _: u16, _: f64) -> f64 {
        assert!(!BREAKS.load(Ordering::SeqCst) || names_in(text).is_empty(), "{text} cannot be measured");
        text.chars().count() as f64 * size * 0.6
    }
    fn pointer(&self) -> Option<(f64, f64)> {
        None
    }
}

/// Waits until the overlay shows this, and gives what it shows.
fn overlay_shows(what: &str, fits: impl Fn(&str) -> bool) -> Vec<Shape> {
    let text = |shapes: &[Shape]| {
        let texts = shapes.iter().filter_map(|shape| match shape {
            Shape::Text(Text { text, .. }) | Shape::Button(Button { text, .. }) => Some(text.as_str()),
            _ => None,
        });
        texts.collect::<Vec<_>>().join("\n")
    };
    let (shown, late) = CHANGED.wait_timeout_while(locked(&SHOWN), PATIENCE, |shown| !fits(&text(&shown.0))).unwrap();
    let shapes = shown.0.clone();
    drop(shown);
    assert!(!late.timed_out(), "{what} is not shown, but:\n{}", text(&shapes));
    shapes
}

/// A view with the names wherever a host can put them, also where they cannot be drawn. Without `title`, which every host sends, the overlay refuses it.
fn view(title: &str) -> String {
    let row = |piece: String| format!(r#"{{"type": "row", "pieces": [{piece}]}}"#);
    let panel = [
        row(format!(r#"{{"text": "{SELLER}"}}"#)),
        row(format!(r#"{{"button": "{BUYER}", "id": "{BUYER}"}}"#)),
        row(format!(r#"{{"text": "{TITLE}", "{SELLER}": 1}}"#)),
        format!(r#"{{"type": "{SELLER}", "text": "{SELLER}"}}"#),
        format!(r#"{{"type": "notice", "text": "{CHAT}", "tone": "{SELLER}"}}"#),
    ];
    let shapes = [
        format!(r#"{{"shape": "label", "x": 9, "y": 9, "text": "{}", "colour": "{SELLER}"}}"#, PARTY[0]),
        format!(r#"{{"shape": "{SELLER}", "x": 9}}"#),
        format!(r#"{{"shape": "outline", "x": "{SELLER}", "y": 9, "width": 9, "height": 9}}"#),
    ];
    let (panel, shapes) = (panel.join(", "), shapes.join(", "));
    let plugin = format!(r#"{{"name": "market_analyzer", "{title}": "Market Analyzer", "on": true, "problem": "", "panel": [{panel}], "shapes": [{shapes}]}}"#);
    let notices = format!(r#"[{{"text": "{} left", "tone": "warning"}}]"#, PARTY[1]);
    format!(r#"{{"scale": 1, "picture": [1366, 768], "text_size": 1.0, "notices": {notices}, "plugins": [{plugin}]}}"#)
}

/// `leafpeek overlay` is given drawings with the names: one that it draws, one that it refuses, one at which its canvas breaks, and a line that breaks off within a name.
#[test]
fn the_overlay_s_log_keeps_no_names_shop_titles_or_chat() {
    let folder = Folder::new();
    let (from, mut to) = std::io::pipe().unwrap();
    let run = run_with(&folder.0, &["overlay"], Box::new(BufReader::new(from)), || Ok(Box::new(Made)));
    let everything = |shown: &str| names_in(shown).len() == 11;
    writeln!(to, "{}", view("title")).unwrap();
    let shapes = overlay_shows("every name", everything);
    let click = |shape: &Shape| if let Shape::Button(Button { action: action @ Action::FromPlugin(_), .. }) = shape { Some(action.clone()) } else { None };
    locked(&SHOWN).1 = shapes.iter().find_map(click);
    CHANGED.notify_all();
    while !run.lines.recv_timeout(PATIENCE).unwrap().contains(&in_json(BUYER)) {} // the click reaches the host

    writeln!(to, "{}", view("no title")).unwrap();
    overlay_shows("the refused drawing", |shown| shown == "KeyError: 'title'");
    writeln!(to, "{}", view("title")).unwrap();
    overlay_shows("every name again", everything);
    BREAKS.store(true, Ordering::SeqCst);
    overlay_shows("the failure", |shown| shown.starts_with("LeafPeek: it broke at leafpeek/tests/names_in_logs.rs:"));
    BREAKS.store(false, Ordering::SeqCst);
    overlay_shows("every name after the failure", everything);
    let whole = view("title");
    writeln!(to, "{}", &whole[..whole.find("mby").unwrap()]).unwrap();
    assert_eq!(run.ended.join().unwrap(), 0);

    let (log, errors) = (std::fs::read_to_string(folder.0.join("logs/overlay.log")).unwrap(), run.errors.lock().unwrap().clone());
    for told in ["could not be made: KeyError: 'title'", "could not be made: it broke at leafpeek/tests/names_in_logs.rs:", "the host's view cannot be read"] {
        assert!(log.contains(told) && errors.contains(told), "{told:?} is not told:\n{log}\n{errors}");
    }
    assert_eq!(below(&folder.0.join("logs")).len(), 1);
    assert!(names_in(&log).is_empty(), "overlay.log names {:?}:\n{log}", names_in(&log));
    assert!(names_in(&errors).is_empty(), "{errors}");
}
