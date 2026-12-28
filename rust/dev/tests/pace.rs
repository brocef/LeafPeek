//! The real Debugger and the real Market Analyzer in a host, with a stand-in for what the engine shows: what moves between two looks, and what does not.
#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use engine::now::Showing;
use engine::reading_status::ReadingStatus;
use engine::subscriptions::Subscriptions;
use engine::view::{Looked, Shown, Wakes};
use files::{Files, Memory};
use host::core::{Host, Options, Reads, Subscribed, locked};
use host::driven::{InProgram, Speaks};
use host::given::{Clock, CoreLog};
use host::held::Shelf;
use host::joining::{CoreLogs, Places, Prints, Sentences};
use telling::logs::Moment;
use types::{Accepted, Json, PlayerShop, PlayerShopRow, ReadArea, Snapshot, Value};
use web::plugins::{Clocks, made, manifests};

const ITEMS: [&str; 6] = ["Red Potion", "Blue Potion", "Leaf", "Tree Branch", "White Potion", "Orange Potion"];
/// Rows in sight.
const SHOWN: usize = 5;
/// The rows of a shop are this far apart, and the first one begins here in the window.
const PITCH: i64 = 40;
const FIRST: i64 = 156;

/// The rows of the list from this one on, in a window whose left upper corner is here.
fn picture(time: f64, first: usize, (x, y): (i64, i64)) -> Shown {
    let row = |at: usize| PlayerShopRow {
        name: ITEMS[first + at].to_owned(),
        id: None,
        category: None,
        count: 1,
        per_bundle: 1,
        price: 1000 * (first + at + 1) as i64,
        sold: false,
        place: Some((5, FIRST + PITCH * at as i64, 199, 36)),
    };
    let shop = PlayerShop {
        title: Some("Made-up wares".to_owned()),
        seller: Some("Seller X".to_owned()),
        rows: (0..SHOWN).map(|at| Some(row(at))).collect(),
        first_row_visible: Some(first == 0),
        last_row_visible: Some(first == 1),
        scroll_position: Some(first as i64 * 50),
        covered: vec![None; SHOWN],
        price_end_covered: vec![false; SHOWN],
        text_in_view: vec![true; SHOWN],
        own_open: None,
    };
    let area = ReadArea { x, y, width: 512, height: 400, reason: "", scale: 1, down: 0, across: 0, browser: false, exact: true };
    let looked = Looked { areas: vec![("player_shop", area)], picture: Some((1366, 768)), time: Some(time), ..Looked::default() };
    let values = Snapshot(vec![("player_shop", Accepted { value: Some(Value::PlayerShop(shop)), read_at: time, visible: true })]);
    let reading = ReadingStatus::Reading { per_second: Some(10) };
    Shown { values: Arc::new(values), looked: Arc::new(looked), reading, picture_time: Some(time), new_picture_time: Some(time), letters: None }
}

/// What an engine shows.
struct Shows(Mutex<(Shown, Showing)>, Subscriptions);

struct Shared(Arc<Shows>);

impl Reads for Shared {
    fn now(&self) -> Shown {
        locked(&self.0.0).0.clone()
    }
    fn both(&self) -> (Shown, Showing) {
        locked(&self.0.0).clone()
    }
    fn wake(&self, _: Wakes) {}
    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        self.0.1.subscribe(kinds.iter().cloned())
    }
    fn need(&self, _: Option<BTreeSet<String>>) {}
    fn set_rate(&self, _: i64) {}
    fn start(&self) -> Result<(), String> {
        Ok(())
    }
    fn stop(&self) {}
}

/// A plugin whose drawings are kept, each with whether it was drawn from a look.
struct Kept(Box<dyn Speaks>, Arc<Mutex<Vec<(bool, Json)>>>);

impl Speaks for Kept {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        let sent = self.0.receive(message)?;
        if let Some(look) = message.get("look").and_then(Json::truth) {
            locked(&self.1).extend(sent.iter().map(|drawing| (look, drawing.clone())));
        }
        Ok(sent)
    }
    fn broke(&self) -> Vec<String> {
        self.0.broke()
    }
}

struct Played {
    /// What the Debugger drew, in its order.
    drawn: Arc<Mutex<Vec<(bool, Json)>>>,
    host: Arc<Host>,
    shows: Arc<Shows>,
    now: Arc<Mutex<f64>>,
}

impl Played {
    fn new() -> Self {
        let (files, now) = (Arc::new(Memory::new(|| 1.8e12)), Arc::new(Mutex::new(1000.0)));
        let shared: Arc<dyn Files> = files;
        let (time, moment) = (now.clone(), Arc::new(|| Moment { seconds: 1.8e9, offset: 0 }));
        let clock: Clock = Arc::new(move || *locked(&time));
        let places = Places { files: shared.clone(), now: moment, clock: clock.clone(), home: None, version: "0".to_owned(), system: "a test".to_owned(), hiding: None };
        let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|line| eprintln!("{line}"))));
        let core = logs.clone() as Arc<dyn CoreLog>;
        let shows = Arc::new(Shows(Mutex::default(), Subscriptions::new(engine::Log::default())));
        let (engine, plugin_logs) = (shows.clone(), logs.clone());
        let clocks = Clocks { date: Arc::new(|| "2027-01-15T08:00:00+00:00".to_owned()), seconds: Arc::new(|| 1.8e9), web_page: true };
        let drawn = Arc::<Mutex<Vec<(bool, Json)>>>::default();
        let kept = drawn.clone();
        let options = Options {
            folder: PathBuf::from("/data/host"),
            settings_folder: None,
            home: PathBuf::from("/home"),
            manifests: manifests(&core).unwrap(),
            development: None,
            browser: false,
            local: false,
            checking: false,
            usual_rate: Some(10),
            log_file_kb: None,
            log_files_kept: None,
            font_set: None,
            reads: None,
            hide: None,
            collector: None,
            icons: None,
            starts: Arc::new(InProgram {
                makes: Box::new(move |manifest, around| {
                    let plugin = made(&manifest.name, around, &clocks)?;
                    Some(if manifest.name == "debugger" { Box::new(Kept(plugin, kept.clone())) } else { plugin })
                }),
                version: "0".to_owned(),
                files: shared.clone(),
                time: Arc::new(|| 1.8e9),
            }),
            plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(Path::new("/data/host/logs"), name, sizes))),
            saying: Arc::new(Sentences::new(reader::analysis::ALL)),
            engine: Box::new(move |_| Ok(Arc::new(Shared(engine)))),
            shelf: Shelf::plain(shared, Arc::new(|| "20270115-080000".to_owned())),
            log: core,
            logs,
            clock,
            pause: Arc::new(|_| ()),
            opening_pause: Arc::new(|_| ()),
        };
        let host = Host::new(options).unwrap_or_else(|why| panic!("{why:?}"));
        host.send(&Json::parse(r#"{"type": "turn", "plugin": "debugger", "on": true}"#).unwrap()).unwrap();
        Self { drawn, host, shows, now }
    }

    /// The engine has read this, and the host steps.
    fn step(&self, time: f64, look: Shown, showing: Showing) {
        *locked(&self.now) = time;
        *locked(&self.shows.0) = (look, showing);
        self.host.one_step();
    }

    /// The labels of a plugin as a display draws them: the place and the text of each.
    fn texts(&self, plugin: &str) -> Vec<(f64, f64, String)> {
        let view = self.host.view();
        let its = view.get("plugins").and_then(Json::list).unwrap().iter().find(|one| one.get("name").and_then(Json::text) == Some(plugin)).unwrap();
        assert_eq!(its.get("problem").and_then(Json::text), Some(""), "{plugin}");
        let shapes = its.get("shapes").and_then(Json::list).unwrap();
        assert!(shapes.iter().all(|shape| shape.get("follows").is_none()), "a display needs to know nothing of it");
        let number = |shape: &Json, name: &str| shape.get(name).and_then(Json::number);
        shapes.iter().filter_map(|shape| Some((number(shape, "x")?, number(shape, "y")?, shape.get("text")?.text()?.to_owned()))).collect()
    }
}

fn moved(texts: &[(f64, f64, String)], (x, y): (f64, f64)) -> Vec<(f64, f64, String)> {
    texts.iter().map(|(left, top, text)| (left + x, top + y, text.clone())).collect()
}

fn between(picture: &Shown) -> Showing {
    Showing { look: false, ..Showing::of_look(picture) }
}

#[test]
fn between_two_looks_the_labels_and_the_debugger_s_outlines_go_with_the_window_and_the_list() {
    let played = Played::new();
    let mut look = Shown::default();
    // The Market Analyzer says that it does not know an item only after a moment
    for time in [1000.0, 1000.2, 1000.4, 1000.6, 1000.8, 1001.0] {
        look = picture(time, 0, (100, 50));
        played.step(time, look.clone(), Showing::of_look(&look));
    }
    let (labels, outlines) = (played.texts("market_analyzer"), played.texts("debugger"));
    let rows: BTreeSet<i64> = labels.iter().map(|(_, y, _)| (*y as i64 - 50 - FIRST) / PITCH).collect();
    assert_eq!(rows, (0..SHOWN as i64).collect(), "{labels:?}");
    assert!(!outlines.is_empty());

    // The player moves the window
    played.step(1001.05, look.clone(), between(&picture(1001.05, 0, (117, 80))));
    assert_eq!(played.texts("market_analyzer"), moved(&labels, (17.0, 30.0)));
    let gone: Vec<_> = moved(&outlines, (17.0, 30.0)).into_iter().filter(|one| !played.texts("debugger").contains(one)).collect();
    assert!(gone.len() < outlines.len(), "the Debugger's stand where they were: {gone:?}");

    // And scrolls the list by a row: the first row's label goes, and the others go up with their items
    for time in [1001.1, 1001.15] {
        played.step(time, look.clone(), between(&picture(time, 1, (100, 50))));
    }
    let lower: Vec<_> = labels.iter().filter(|(_, y, _)| *y >= (50 + FIRST + PITCH) as f64).cloned().collect();
    assert_eq!(played.texts("market_analyzer"), moved(&lower, (0.0, -PITCH as f64)));
}

/// A picture of the status bar's health alone, which was read at that time. It is in plain view when that is the picture's own.
fn health(time: f64, hp: i64, read_at: f64) -> Shown {
    let visible = read_at == time;
    let area = ReadArea { x: 300, y: 700, width: 120, height: 14, reason: if visible { "" } else { "covered" }, scale: 1, down: 0, across: 0, browser: false, exact: true };
    let looked = Looked { areas: vec![("hp_text", area)], picture: Some((1366, 768)), time: Some(time), ..Looked::default() };
    let value = |name, value| (name, Accepted { value: Some(Value::Whole(value)), read_at, visible });
    let reading = ReadingStatus::Reading { per_second: Some(10) };
    Shown {
        values: Arc::new(Snapshot(vec![value("hp", hp), value("hp_max", 1000)])),
        looked: Arc::new(looked),
        reading,
        picture_time: Some(time),
        new_picture_time: Some(time),
        letters: None,
    }
}

/// A picture between showed 500, and the look after it does not read the health, so that it still has the 800 of the look before.
#[test]
fn a_look_that_misses_a_number_does_not_bring_the_older_one_back_in_the_debugger_for_a_moment() {
    let played = Played::new();
    let first = health(1000.0, 800, 1000.0);
    played.step(1000.0, first.clone(), Showing::of_look(&first));
    played.step(1000.1, first, between(&health(1000.1, 500, 1000.1)));
    let missed = health(1000.2, 800, 1000.0);
    let over = Showing { look: false, values: health(1000.2, 500, 1000.1).values, ..Showing::of_look(&missed) };
    played.step(1000.2, missed, over);
    let drawn = locked(&played.drawn);
    let says = |drawing: &Json| ["500/1000", "800/1000"].map(|number| drawing.get("shapes").unwrap().written().contains(number));
    let found: Vec<_> = drawn.iter().map(|(look, drawing)| (*look, says(drawing))).collect();
    assert_eq!(found, [(true, [false, true]), (false, [true, false]), (true, [true, false]), (false, [true, false])]);
    assert_eq!(drawn[2].1.get("shapes"), drawn[3].1.get("shapes"), "both drawings of the pair are the same");
}
