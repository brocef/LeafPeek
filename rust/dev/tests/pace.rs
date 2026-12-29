//! LeafPeek's real plugins in a host, with a stand-in for what the engine shows: what moves between two looks, and what does not; and that the overlay draws the
//! same from the view that is made for it as from the whole one.
#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use engine::now::Showing;
use engine::reading_status::ReadingStatus;
use engine::subscriptions::Subscriptions;
use engine::view::{Looked, Shown, Wakes};
use files::{Files, Memory};
use host::core::{Host, NOT_DRAWN, NOT_DRAWN_OF_A_PLUGIN, Options, Reads, Subscribed, locked};
use host::driven::{InProgram, Speaks};
use host::given::{Clock, CoreLog, Line};
use host::held::Shelf;
use host::joining::{CoreLogs, Places, Prints, Sentences};
use host::plugins::find;
use host::screen::{Around, Opens, Screen, Tells};
use host::targets::Answer;
use overlay::Ask;
use overlay::settings::OverlaySettings;
use system::Shape;
use system::desktop::Target;
use telling::logs::Moment;
use types::{Accepted, Description, DraggedItem, EquipmentNumbers, Fitting, Json, PlayerShop, PlayerShopRow, ReadArea, Snapshot, ToSell, Value};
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
        buy_item: false,
        seller_unread: None,
        seller_letters: Vec::new(),
        seller_info: false,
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
    files: Arc<Memory>,
}

/// A plugin that sends all that a plugin can send.
struct Full;

impl Speaks for Full {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        if message.get("type").and_then(Json::text) != Some("state") {
            return Ok(Vec::new());
        }
        let drawing = r#"{"type": "draw",
            "shapes": [{"shape": "label", "x": 300, "y": 300, "text": "beside an item"}],
            "panel": [{"type": "notice", "text": "on the card"}],
            "web_panel": [{"type": "notice", "text": "on the page"}],
            "overview": [{"type": "notice", "text": "on the Overview"}],
            "data": {"some": "data"},
            "explains": [{"at": 0, "of": [["player_shop", "rows", "covered"]]}]}"#;
        Ok(vec![Json::parse(drawing)?])
    }
    fn broke(&self) -> Vec<String> {
        Vec::new()
    }
}

impl Played {
    fn new() -> Self {
        let played = Self::beside(&[], None);
        played.host.send(&Json::parse(r#"{"type": "turn", "plugin": "debugger", "on": true}"#).unwrap()).unwrap();
        played
    }

    /// With more plugins, by their names and what stands in their plugin.yaml: each is a `Full`. `reads` is what the host itself needs, None when it does not say.
    fn beside(more: &[(&str, &str)], reads: Option<Vec<String>>) -> Self {
        let (files, now) = (Arc::new(Memory::new(|| 1.8e12)), Arc::new(Mutex::new(1000.0)));
        for (name, yaml) in more {
            let folder = Path::new("/more").join(name);
            files.make_folders(&folder.join("web")).unwrap();
            files.write(&folder.join("plugin.yaml"), yaml.as_bytes()).unwrap();
            files.write(&folder.join("web/index.html"), b"a page of its own").unwrap();
        }
        let shared: Arc<dyn Files> = files.clone();
        let (time, moment) = (now.clone(), Arc::new(|| Moment { seconds: 1.8e9, offset: 0 }));
        let clock: Clock = Arc::new(move || *locked(&time));
        let places = Places { files: shared.clone(), now: moment, clock: clock.clone(), home: None, version: "0".to_owned(), system: "a test".to_owned(), hiding: None };
        let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|line| eprintln!("{line}"))));
        let core = logs.clone() as Arc<dyn CoreLog>;
        let mut more_plugins = find(files.as_ref(), &[PathBuf::from("/more")], Path::new("python"), &core);
        more_plugins.iter_mut().for_each(|manifest| manifest.own = true);
        let shows = Arc::new(Shows(Mutex::default(), Subscriptions::new(engine::Log::default())));
        let (engine, plugin_logs) = (shows.clone(), logs.clone());
        let clocks = Clocks { date: Arc::new(|| "2027-01-15T08:00:00+00:00".to_owned()), seconds: Arc::new(|| 1.8e9), web_page: true };
        let drawn = Arc::<Mutex<Vec<(bool, Json)>>>::default();
        let kept = drawn.clone();
        let options = Options {
            folder: PathBuf::from("/data/host"),
            settings_folder: None,
            home: PathBuf::from("/home"),
            manifests: [manifests(&core).unwrap(), more_plugins].concat(),
            development: None,
            browser: false,
            local: false,
            checking: false,
            usual_rate: Some(10),
            log_file_kb: None,
            log_files_kept: None,
            font_set: None,
            reads,
            hide: None,
            collector: None,
            icons: None,
            starts: Arc::new(InProgram {
                makes: Box::new(move |manifest, around| {
                    let Some(plugin) = made(&manifest.name, around, &clocks) else { return Some(Box::new(Full)) };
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
        Self { drawn, host, shows, now, files }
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

/// The own shop that is being stocked: `picture` with the player's own name, and what lies over it.
struct Own(Shown);

const ME: &str = "Hero A";
/// The window "To sell", beside the shop, so that each row still reads. The player may have dragged it there, or the shop.
const WINDOW: (i64, i64) = (700, 300);

impl Own {
    fn at(time: f64, corner: (i64, i64)) -> Self {
        let mut own = Self(picture(time, 0, corner));
        for (name, accepted) in &mut Arc::make_mut(&mut own.0.values).0 {
            if let (&mut "player_shop", Some(Value::PlayerShop(shop))) = (name, &mut accepted.value) {
                (shop.seller, shop.own_open) = (Some(ME.to_owned()), Some(false));
            }
        }
        own.with("character_name_folded", Value::Text(ME.to_owned()), None)
    }

    /// With other rows, None for one that does not read.
    fn rows(mut self, change: impl Fn(&mut Vec<Option<PlayerShopRow>>)) -> Self {
        for (name, accepted) in &mut Arc::make_mut(&mut self.0.values).0 {
            if let (&mut "player_shop", Some(Value::PlayerShop(shop))) = (name, &mut accepted.value) {
                change(&mut shop.rows);
                let many = shop.rows.len();
                shop.covered = shop.rows.iter().map(|row| row.is_none().then_some(true)).collect();
                (shop.price_end_covered, shop.text_in_view) = (vec![false; many], shop.rows.iter().map(Option::is_some).collect());
            }
        }
        self
    }

    fn with(mut self, name: &'static str, value: Value, place: Option<(i64, i64, i64, i64)>) -> Self {
        let read_at = self.0.picture_time.unwrap();
        Arc::make_mut(&mut self.0.values).0.push((name, Accepted { value: Some(value), read_at, visible: true }));
        if let Some((x, y, width, height)) = place {
            let area = ReadArea { x, y, width, height, reason: "", scale: 1, down: 0, across: 0, browser: false, exact: true };
            Arc::make_mut(&mut self.0.looked).areas.push((name, area));
        }
        self
    }

    fn inventory(self, of_it: DraggedItem) -> Self {
        self.with("dragged_item", Value::DraggedItem(DraggedItem { tab: Some("etc".into()), part: Some("whole".to_owned()), ..of_it }), None)
    }

    /// The mouse is on this item in the inventory.
    fn pointed_at(self, name: &str, slot: i64) -> Self {
        let place = (600, 200, 224, 60);
        let description = Description { name: name.to_owned(), improved: 0, gender: None, id: None, equipment: None, place: Some(place), at_edge: false };
        let numbers = EquipmentNumbers {
            stats: None,
            enhancements: None,
            kind: None,
            name: Some(name.to_owned()),
            improved: Some(0),
            gender: None,
            place,
            at_edge: false,
            mouse: Some((600, 180)),
        };
        self.with("descriptions", Value::Descriptions(vec![description]), Some((0, 0, 1366, 768)))
            .with("equipment_numbers", Value::EquipmentNumbers(vec![numbers]), Some((0, 0, 1366, 768)))
            .inventory(DraggedItem { hand: Some("open".into()), mouse: Some(slot), description: true, described: Some(look_of(name)), ..DraggedItem::default() })
    }

    /// The closed hand has this item, away from the inventory.
    fn dragged(self, name: &str, slot: i64) -> Self {
        self.inventory(DraggedItem { hand: Some("closed".into()), fits: vec![Fitting { slot, picture: look_of(name) }], ..DraggedItem::default() })
    }

    fn with_the_window(self) -> Self {
        let (x, y) = WINDOW;
        self.with("to_sell", Value::ToSell(ToSell { bundle: Some(false), room: (1366 - x - 232, 768 - y - 142) }), Some((x, y, 232, 142)))
            .inventory(DraggedItem { hand: Some("open".into()), ..DraggedItem::default() })
    }
}

/// A picture of an item, which here is one pixel.
fn look_of(name: &str) -> String {
    format!("{:06x}", name.len())
}

impl Played {
    /// This is a look, with the host's usual two steps to it.
    fn look(&self, look: &Own) {
        let time = look.0.picture_time.unwrap();
        for after in [0.0, 0.1] {
            self.step(time + after, look.0.clone(), Showing::of_look(&look.0));
        }
    }

    /// A picture came since this look.
    fn since(&self, look: &Own, newer: &Own) {
        self.step(newer.0.picture_time.unwrap(), look.0.clone(), between(&newer.0));
    }

    fn labels(&self) -> Vec<(f64, f64, String)> {
        self.texts("market_analyzer")
    }

    /// All that stands on the plugin's card.
    fn card(&self) -> String {
        let view = self.host.view();
        let its = view.get("plugins").and_then(Json::list).unwrap().iter().find(|one| one.get("name").and_then(Json::text) == Some("market_analyzer")).unwrap();
        its.get("panel").unwrap().written()
    }

    /// The own shop with its labels, which stand at two looks, the last of them at this time.
    fn stocked(&self, last: f64) -> Own {
        let looks = [last - 0.2, last].map(|time| Own::at(time, (100, 50)));
        looks.iter().for_each(|look| self.look(look));
        let [_, look] = looks;
        look
    }

    /// An item is pointed at, dragged and let go over the shop, a look each and two of the description and of the window. The last look, with the window.
    fn drags(&self, from: f64, name: &str, slot: i64) -> Own {
        let at = |number: i32| Own::at(from + 0.2 * f64::from(number), (100, 50));
        for look in [at(0).pointed_at(name, slot), at(1).pointed_at(name, slot), at(2).dragged(name, slot), at(3).with_the_window()] {
            self.look(&look);
        }
        let last = at(4).with_the_window();
        self.look(&last);
        last
    }
}

fn texts_of(labels: &[(f64, f64, String)]) -> BTreeSet<&str> {
    labels.iter().map(|(.., text)| text.as_str()).collect()
}

#[test]
fn the_npc_prices_in_the_own_shop_go_with_their_rows_between_two_looks() {
    let played = Played::new();
    let look = played.stocked(1000.2);
    let labels = played.labels();
    let npc: Vec<_> = labels.iter().filter(|(.., text)| text.starts_with("NPC ")).collect();
    assert!(npc.len() >= SHOWN, "{labels:?}");
    assert!(texts_of(&labels).contains("NPC 35"), "the White Potion's: {labels:?}");

    played.since(&look, &Own::at(1000.35, (117, 80)));
    assert_eq!(played.labels(), moved(&labels, (17.0, 30.0)));
    // The list goes up by a row, and so does each price but the first row's
    for time in [1000.4, 1000.45] {
        let mut scrolled = Own::at(time, (100, 50));
        let lower = picture(time, 1, (100, 50));
        for (name, accepted) in &mut Arc::make_mut(&mut scrolled.0.values).0 {
            if let (&mut "player_shop", Some(Value::PlayerShop(shop)), Some(Value::PlayerShop(lower))) = (name, &mut accepted.value, &lower.values.0[0].1.value) {
                *shop = PlayerShop { seller: shop.seller.take(), own_open: shop.own_open, ..lower.clone() };
            }
        }
        played.since(&look, &scrolled);
    }
    let lower: Vec<_> = labels.iter().filter(|(_, y, _)| *y >= (50 + FIRST + PITCH) as f64).cloned().collect();
    assert_eq!(played.labels(), moved(&lower, (0.0, -PITCH as f64)));
}

/// It stands on the card, not beside the description, so pictures between leave it alone, and it follows no row.
#[test]
fn the_line_for_the_item_under_the_mouse_is_the_card_s_and_goes_by_looks() {
    let played = Played::new();
    played.stocked(1000.2);
    let beside = played.labels();
    let look = Own::at(1000.6, (100, 50)).pointed_at("Lupin Doll", 3);
    for look in [Own::at(1000.4, (100, 50)).pointed_at("Lupin Doll", 3), Own(look.0.clone())] {
        played.look(&look);
    }
    assert!(played.card().contains("NPC 100"), "{}", played.card());
    assert_eq!(played.labels(), beside, "nothing of it is drawn on the game");
    played.since(&look, &Own::at(1000.75, (100, 50)));
    assert!(played.card().contains("NPC 100"));
    // Another item is under the mouse: the look that first shows it no longer says the old price
    played.look(&Own::at(1000.8, (100, 50)).pointed_at("Red Potion", 4));
    assert!(!played.card().contains("NPC 100"), "{}", played.card());
}

/// Every row reads as before in each picture, so only that the plugin drew none keeps the labels away.
#[test]
fn while_to_sell_is_open_no_label_comes_back_beside_the_rows_between_two_looks() {
    let played = Played::new();
    played.stocked(1000.2);
    let beside = played.labels();
    let rows: BTreeSet<String> = beside.iter().map(|(.., text)| text.clone()).collect();
    let open = played.drags(1000.4, "Lupin Doll", 8);
    let panel = played.labels();
    assert_eq!(texts_of(&panel), ["Lupin Doll", "NPC 100", "market -"].into());
    assert!(panel.iter().all(|(x, y, _)| *x == WINDOW.0 as f64 && *y < WINDOW.1 as f64), "all above the window: {panel:?}");
    // With the window, with one that does not read for a moment, and with the shop moved
    let pictures = [Own::at(1001.32, (100, 50)).with_the_window(), Own::at(1001.34, (100, 50)), Own::at(1001.36, (130, 60)).with_the_window(), Own::at(1001.38, (100, 50))];
    for newer in &pictures {
        played.since(&open, newer);
        assert_eq!(played.labels(), panel, "at {:?}", newer.0.picture_time);
    }
    // The first look without it has the rows' labels again, and nothing of the panel
    played.look(&Own::at(1001.4, (100, 50)));
    let after = played.labels();
    assert_eq!(after.iter().map(|(.., text)| text.clone()).collect::<BTreeSet<_>>(), rows);
    assert_eq!(after, beside);
}

/// The window lies over three of the rows, and the pictures between misread one of them, which must not keep its label away afterwards.
#[test]
fn the_labels_are_back_with_the_first_look_after_to_sell_whatever_was_misread_under_it() {
    let played = Played::new();
    let look = played.stocked(1000.2);
    let beside = played.labels();
    let covered = |rows: &mut Vec<Option<PlayerShopRow>>| rows[1..4].fill(None);
    let misread = |rows: &mut Vec<Option<PlayerShopRow>>| {
        covered(rows);
        rows[1] = rows[0].clone().map(|row| PlayerShopRow { name: "Garnet".to_owned(), price: 7, ..row });
    };
    played.since(&look, &Own::at(1000.35, (100, 50)).rows(misread).with_the_window());
    for time in [1000.4, 1000.6, 1000.8] {
        let open = Own::at(time, (100, 50)).rows(covered).with_the_window();
        played.look(&open);
        played.since(&open, &Own::at(time + 0.15, (100, 50)).rows(misread).with_the_window());
        assert_eq!(played.labels(), []);
    }
    let closed = Own::at(1001.0, (100, 50));
    played.look(&closed);
    assert_eq!(played.labels(), beside);
    played.since(&closed, &Own::at(1001.15, (100, 50)));
    assert_eq!(played.labels(), beside);
}

/// While a shop is stocked its rows change between looks: another price, an item more, one taken out, also with the hand over a row meanwhile.
#[test]
fn a_changed_row_of_the_own_shop_has_its_npc_price_with_the_next_look() {
    type Change = fn(&mut Vec<Option<PlayerShopRow>>);
    let dearer: Change = |rows| rows[1].iter_mut().for_each(|row| row.price = 2222);
    let other: Change = |rows| rows[1].iter_mut().for_each(|row| (row.name, row.price) = ("Lupin Doll".to_owned(), 150));
    let taken_out: Change = |rows| {
        rows.remove(1);
        for (at, row) in rows.iter_mut().enumerate() {
            row.iter_mut().for_each(|row| row.place = Some((5, FIRST + PITCH * at as i64, 199, 36)));
        }
    };
    let npc = |labels: &[(f64, f64, String)]| -> BTreeSet<(i64, String)> {
        labels.iter().filter(|(.., text)| text.starts_with("NPC")).map(|(_, y, text)| ((*y as i64 - 50 - FIRST) / PITCH, text.clone())).collect()
    };
    for (change, second, rows) in [(dearer, "NPC 22", 4), (other, "NPC 100", 4), (taken_out, "NPC 5", 3)] {
        let played = Played::new();
        let look = played.stocked(1000.2);
        assert_eq!(npc(&played.labels()).len(), 4, "all but Leaf");
        for time in [1000.32, 1000.36] {
            played.since(&look, &Own::at(time, (100, 50)).rows(change));
        }
        // The next look reads it, or the hand lies on it once more
        let hidden = Own::at(1000.4, (100, 50)).rows(|rows| {
            change(rows);
            rows[1] = None;
        });
        played.look(&hidden);
        played.since(&hidden, &Own::at(1000.55, (100, 50)).rows(change));
        for time in [1000.6, 1000.8] {
            let read = Own::at(time, (100, 50)).rows(change);
            played.step(time, read.0.clone(), Showing::of_look(&read.0));
            let found = npc(&played.labels());
            assert_eq!(found.len(), rows, "at {time}: {found:?}");
            if second != "NPC 5" {
                assert!(found.contains(&(1, second.to_owned())), "at {time}: {found:?}");
            }
            played.since(&read, &Own::at(time + 0.15, (100, 50)).rows(change));
            assert_eq!(npc(&played.labels()), found);
        }
    }
}

#[test]
fn what_stands_beside_to_sell_goes_with_the_window_s_first_look_and_never_comes_to_another_item() {
    let played = Played::new();
    played.stocked(1000.2);
    let shows = |name: &str| texts_of(&played.labels()).contains(name);
    let open = played.drags(1000.4, "Lupin Doll", 8);
    assert!(shows("Lupin Doll"));
    // Closed in a picture between: the panel follows nothing, so it stands until the next look and no longer
    played.since(&open, &Own::at(1001.35, (100, 50)));
    assert!(shows("Lupin Doll"));
    let closed = Own::at(1001.4, (100, 50));
    played.step(1001.4, closed.0.clone(), Showing::of_look(&closed.0));
    assert!(!shows("Lupin Doll") && !shows("market -"), "{:?}", played.labels());

    // A window that opens without a drag that was seen has no item
    for time in [1001.6, 1001.8] {
        played.look(&Own::at(time, (100, 50)).with_the_window());
        assert_eq!(played.labels(), []);
    }
    // Another item, and at no moment the name or the price of the one before
    played.look(&Own::at(2000.0, (100, 50)));
    let open = played.drags(2000.2, "White Potion", 9);
    assert_eq!(texts_of(&played.labels()), ["White Potion", "NPC 35", "market -"].into());
    played.since(&open, &Own::at(2001.15, (100, 50)).with_the_window());
    assert_eq!(texts_of(&played.labels()), ["White Potion", "NPC 35", "market -"].into());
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

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

impl Opens for Nobody {
    fn local(&self) -> bool {
        true
    }
    fn page(&self) -> bool {
        true
    }
    fn of(&self, _: &str, _: &str) -> Result<Answer, String> {
        Err("nothing opens here".to_owned())
    }
    fn open(&self, _: Target, _: Tells) {}
}

/// What the overlay draws for each of these views, one after the other.
fn drawn(views: &[Json]) -> Vec<Vec<Shape>> {
    let around = Around {
        send: Box::new(|_| ()),
        capture: Some(Box::new(|| ())),
        opens: Box::new(Nobody),
        pixels: None,
        log: Arc::new(Nobody),
        clock: Arc::new(|| 5.0),
        time: Arc::new(|| 1.8e9),
        ahead: Box::new(|_| Some(0)),
    };
    let mut screen = Screen::new(around, OverlaySettings::unkept());
    let ask = Ask { measure: &|text, size, _, _| text.len() as f64 * size / 2.0, pointer: &|| None };
    views.iter().map(|view| screen.shapes(view, &[], &ask).unwrap()).collect()
}

/// Whether there is something in it: not null, false, or an empty text, list or object.
fn is_filled(value: Option<&Json>) -> bool {
    !matches!(value.map(Json::written).as_deref(), None | Some("null" | "false" | "\"\"" | "[]" | "{}"))
}

/// The view without what is not drawn, and the names of what was filled there.
fn without_the_rest(mut view: types::Object, filled: &mut BTreeSet<String>) -> types::Object {
    for name in NOT_DRAWN {
        assert!(view.get(name).is_some(), "the whole view has no {name}");
        filled.extend(is_filled(view.get(name)).then(|| name.to_owned()));
        view.remove(name);
    }
    let mut plugins = view.get("plugins").and_then(Json::list).unwrap().to_vec();
    for plugin in &mut plugins {
        let Json::Object(plugin) = plugin else { panic!("a plugin's entry is an object") };
        for name in NOT_DRAWN_OF_A_PLUGIN {
            assert!(plugin.get(name).is_some(), "a plugin's entry has no {name}");
            filled.extend(is_filled(plugin.get(name)).then(|| format!("a plugin's {name}")));
            plugin.remove(name);
        }
    }
    view.set("plugins", plugins);
    view
}

#[test]
fn the_view_that_is_made_for_drawing_lacks_only_what_the_overlay_does_not_read() {
    let settings = "settings:\n  size: {type: integer, default: 3, description: How large}\n";
    let quiet = format!("title: Full\ncommand: [python, full.py]\n{settings}");
    let says = format!("{quiet}reads: [player_shop]\n");
    let mut filled = BTreeSet::new();
    // A view names either the plugins that do not say what they read, or what nobody needs, never both. So in one host every plugin is on, and in the other one only
    // the made one, which needs little
    for (yaml, all_on) in [(&quiet, true), (&says, false)] {
        let played = Played::beside(&[("full", yaml)], Some(Vec::new()));
        // A file that is empty just now is about to be written by somebody, so the change is not saved yet
        played.files.make_folders(Path::new("/data/host/settings/plugins")).unwrap();
        played.files.write(Path::new("/data/host/settings/plugins/full.yaml"), b"").unwrap();
        for message in [r#"{"type": "turn", "plugin": "full", "on": true}"#, r#"{"type": "setting", "owner": "full", "name": "size", "value": 7}"#] {
            played.host.send(&Json::parse(message).unwrap()).unwrap();
        }
        for name in ["debugger", "market_analyzer", "party_quester", "progression_tracker"] {
            let turn = format!(r#"{{"type": "turn", "plugin": "{name}", "on": {all_on}}}"#);
            played.host.send(&Json::parse(&turn).unwrap()).unwrap();
        }
        let mut views = Vec::new();
        for time in [1000.0, 1000.2, 1000.4, 1000.6, 1000.8, 1001.0] {
            played.look(&Own::at(time, (100, 50)));
            let (whole, less) = (played.host.view(), played.host.view_to_draw());
            assert_eq!(Json::from(without_the_rest(whole.clone(), &mut filled)).written(), Json::from(less.clone()).written());
            views.push((Json::from(whole), Json::from(less)));
        }
        let (whole, less): (Vec<Json>, Vec<Json>) = views.into_iter().unzip();
        let shapes = drawn(&whole);
        assert_eq!(shapes, drawn(&less));
        let texts = format!("{shapes:?}");
        for (text, is_drawn) in [("beside an item", true), ("on the card", true), ("NPC 35", all_on), ("on the page", false), ("on the Overview", false)] {
            assert_eq!(texts.contains(text), is_drawn, "{text}");
        }
        let names: Vec<_> = whole[0].get("plugins").and_then(Json::list).unwrap().iter().filter_map(|one| one.get("name")?.text()).collect();
        assert!(names.len() == 5 && names.contains(&"party_quester") && names.contains(&"progression_tracker"), "{names:?}");
    }
    let all: BTreeSet<String> = NOT_DRAWN.iter().map(|name| (*name).to_owned()).chain(NOT_DRAWN_OF_A_PLUGIN.iter().map(|name| format!("a plugin's {name}"))).collect();
    assert_eq!(filled, all, "each name that is left out has to have something in it here, or this proves nothing of it");
}
