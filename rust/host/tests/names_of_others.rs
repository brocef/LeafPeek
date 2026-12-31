//! What a plugin from a file gets of other players' names, with the switch in either position (`src/plugins/names_of_others.rs`). LeafPeek's own plugins get them always.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, PoisonError};
use std::thread::JoinHandle;

use engine::subscriptions::{Subscription, Subscriptions};
use files::{Files, Memory};
use leafpeek_host::given::{CoreLog, Line, Log};
use leafpeek_host::plugins::room::Room;
use leafpeek_host::plugins::{Events, Given, Intake, Loaded, Manifest, NAMES_OF_OTHERS, NamesOfOthers, News, Plugins, Run, Start, Starts, ToShow, find};
use types::protocol::send;
use types::{Accepted, CharacterInfo, Data, Event, Json, PlayerShop, PlayerShopRow, Snapshot, ToJson, UnreadPart, Value, Values};

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

type Heard = Arc<Mutex<Vec<(bool, String)>>>;

/// A run that notes every word that it is sent, and whether it belongs to LeafPeek's own plugin.
struct Hears(bool, Heard, Intake);

impl Hears {
    fn hears(&self, text: String) {
        self.1.lock().unwrap_or_else(PoisonError::into_inner).push((self.0, text));
    }

    fn line(&self, line: &[u8]) {
        self.hears(String::from_utf8(line.to_vec()).unwrap());
    }
}

impl Run for Hears {
    fn intake(&self) -> &Intake {
        &self.2
    }
    fn running(&self) -> bool {
        true
    }
    fn stuck(&self) -> bool {
        false
    }
    fn waiting(&self) -> usize {
        0
    }
    fn send(&self, message: &Json) {
        self.hears(message.written());
    }
    fn send_state(&self, line: &Arc<Vec<u8>>) {
        self.line(line);
    }
    fn send_look(&self, look: &Arc<Vec<u8>>, showing: Option<&Arc<Vec<u8>>>) {
        self.line(look);
        showing.into_iter().for_each(|line| self.line(line));
    }
    fn send_showing(&self, line: &Arc<Vec<u8>>) {
        self.line(line);
    }
    fn stepped(&self, _: f64) {}
    fn silence(&self) {}
    fn output_ended(&self, _: f64) -> bool {
        true
    }
    fn how_it_ended(&self) -> String {
        String::new()
    }
    fn ask_to_end(&self) {}
    fn end(&self, _: f64) -> bool {
        false
    }
    fn aside(&self, work: Box<dyn FnOnce() + Send>, _: String) -> Option<JoinHandle<()>> {
        work();
        None
    }
}

struct Page(Heard);

impl Starts for Page {
    fn shuts_in(&self, _: &Manifest) -> bool {
        true
    }
    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        let intake = Intake::new(start.manifest, start.on_collect, start.hide, start.core_log, start.clock);
        Ok(Arc::new(Hears(start.manifest.own, self.0.clone(), intake)))
    }
}

struct Its(Arc<Subscription>);

impl Events for Its {
    fn poll(&self) -> Vec<News> {
        self.0.poll().iter().map(|event| News { kind: event.kind.to_owned(), message: event.to_json() }).collect()
    }
    fn end(&self) {
        self.0.end();
    }
}

/// Every name of another player that is told, in the title of the shop too: people write them there.
const NAMES: [&str; 4] = ["SoldBySomebody", "Q", "Titled", "ProvedToBe"];

fn shop() -> PlayerShop {
    let row = PlayerShopRow { name: "Red Potion".to_owned(), id: Some(2_000_000), category: None, count: 3, per_bundle: 1, price: 777, sold: false, place: None };
    PlayerShop {
        title: Some("Titled".to_owned()),
        seller: Some("SoldBySomebody".to_owned()),
        rows: vec![Some(row)],
        first_row_visible: Some(true),
        last_row_visible: Some(true),
        scroll_position: None,
        covered: vec![None],
        price_end_covered: vec![false],
        text_in_view: vec![true],
        own_open: None,
        buy_item: true,
        seller_unread: None,
        seller_letters: vec![("Q".to_owned(), 5)],
        seller_info: true,
    }
}

struct Told {
    own: Vec<Json>,
    file: Vec<Json>,
}

/// Everything that LeafPeek's own plugin and one from a file are sent when both ask for these.
fn told(switch: NamesOfOthers, more: &str) -> Told {
    let log: Log = Arc::new(Nobody);
    let files = Arc::new(Memory::new(|| 0.0));
    let folder = PathBuf::from("/files");
    files.make_folders(&folder).unwrap();
    for name in ["mine", "theirs"] {
        let text = format!("/* leafpeek-plugin\nname: {name}\ntitle: Title of {name}\nversion: 1.0.0\nkit: 1\n{more}\n*/\n");
        files.write(&folder.join(format!("{name}.js")), text.as_bytes()).unwrap();
    }
    let manifests: Vec<Manifest> = find(&*files, &[folder], Path::new("python"), &log).into_iter().map(|one| Manifest { own: one.name == "mine", ..one }).collect();
    assert_eq!(manifests.len(), 2);
    let (heard, engine) = (Heard::default(), Arc::new(Subscriptions::new(engine::Log::default())));
    let events = engine.clone();
    let top = Path::new("/data");
    let loaded = Loaded::new(files.clone(), top, Arc::new(Room::new(files.clone(), top)), switch, Vec::new());
    let given = Given {
        loaded: Some(Arc::new(loaded)),
        subscribe: Arc::new(move |kinds| Arc::new(Its(events.subscribe(kinds.iter().cloned())))),
        settings: Arc::new(|_| Vec::new()),
        plugin_log: Arc::new(|_| None),
        collector: None,
        hide: None,
        starts: Arc::new(Page(heard.clone())),
        files,
        log,
        clock: Arc::new(|| 0.0),
        shown: Arc::new(|path: &Path| path.display().to_string()),
    };
    let plugins = Plugins::new(manifests, Path::new("/data/plugin-data"), given, false);
    let accepted = |value| Accepted { value: Some(value), read_at: 1.0, visible: true };
    let character = CharacterInfo { seller: Some("ProvedToBe".to_owned()), answer: "same".into() };
    let values = Snapshot(vec![
        ("hp", accepted(Value::Whole(5))),
        ("player_shop", accepted(Value::PlayerShop(shop()))),
        ("character_info", accepted(Value::CharacterInfo(character.clone()))),
    ]);
    let unread: Vec<UnreadPart> = ["character_info", "exp_text"].map(|reader| UnreadPart { reader, part: "part", code: "covered", facts: Vec::new(), place: None }).into();
    let areas = Vec::new();
    let state = || send::State { time: 1.0, picture_time: Some(1.0), new_picture_time: Some(1.0), values: &values, areas: &areas, scale: 1, text_size: 1.0, unread: &unread };
    // After 5 seconds one from a file no longer waits for LeafPeek's own, which draws nothing here
    for now in [0.0, 6.0] {
        plugins.step_with(now, &state(), &ToShow { number: 1, look: state(), showing: Some(state()) });
    }
    let shop = || Value::PlayerShop(shop());
    let values_of = |all: Vec<(&'static str, Value)>| Data::Values(Values(all.into_iter().map(|(name, value)| (name, Some(value))).collect()));
    let changed = |sequence, old: Vec<(&'static str, Value)>, new: Vec<(&'static str, Value)>| Event {
        kind: "value_changed",
        stint: 1,
        time: 1.0,
        sequence,
        data: vec![("old", values_of(old)), ("new", values_of(new))],
        frequent: false,
    };
    let info = Value::CharacterInfo(character);
    engine.publish(&[
        changed(1, vec![("player_shop", shop())], vec![("player_shop", shop()), ("character_info", info.clone())]),
        changed(2, vec![("character_info", info.clone())], vec![("character_info", info)]),
        changed(3, vec![("hp", Value::Whole(5))], vec![("hp", Value::Whole(6))]),
    ]);
    plugins.step_with(7.0, &state(), &ToShow { number: 2, look: state(), showing: Some(state()) });
    let heard = std::mem::take(&mut *heard.lock().unwrap_or_else(PoisonError::into_inner));
    let of = |own: bool| heard.iter().filter(|(its, _)| *its == own).map(|(_, text)| Json::parse(text).unwrap()).collect();
    Told { own: of(true), file: of(false) }
}

const EVERYTHING: &str = "reads: all\nevents: [value_changed]";
const NAMED: &str = "reads: [player_shop, character_info]\nevents: [value_changed]";
/// With all else that it can ask for: settings of its own and the game's tables.
const ALL_ELSE: &str = "reads: all\nevents: [value_changed]\nevery_picture: true\ntables: [items, equipment, maps]\nsettings:\n  size: {type: integer, default: 1, description: x}";
const EVERY_PICTURE: &str = "reads: [player_shop, character_info]\nevents: [value_changed]\nevery_picture: true";

fn names_in(messages: &[Json]) -> Vec<&'static str> {
    let all: String = messages.iter().map(Json::written).collect();
    NAMES.into_iter().filter(|name| all.contains(&format!("\"{name}\""))).collect()
}

fn kinds(messages: &[Json], kind: &str) -> usize {
    messages.iter().filter(|one| one.get("type").and_then(Json::text) == Some(kind)).count()
}

#[test]
fn the_switch_stands_at_no_until_the_owner_has_decided() {
    assert_eq!(NAMES_OF_OTHERS, NamesOfOthers::Hidden);
}

#[test]
fn with_no_a_plugin_from_a_file_gets_no_name_by_any_way_and_the_rest_whole() {
    for more in [EVERYTHING, NAMED, EVERY_PICTURE, ALL_ELSE] {
        let Told { own, file } = told(NamesOfOthers::Hidden, more);
        assert_eq!((names_in(&own), names_in(&file)), (NAMES.to_vec(), vec![]), "{more}");
        let written: String = file.iter().map(Json::written).collect();
        assert!(!written.contains("character_info"), "nothing is said of it at all: {written}");
        let state = file.iter().find(|one| one.get("values").is_some()).unwrap();
        let shop = state.get("values").unwrap().get("player_shop").unwrap().get("value").unwrap();
        let whole = Json::parse(&shop_as_told().written()).unwrap();
        for (field, was) in whole.object().unwrap().iter() {
            let wanted = match field {
                "title" | "seller" => Json::Null,
                "seller_letters" => Json::List(Vec::new()),
                "seller_unread" => "in_view".into(),
                _ => was.clone(),
            };
            assert_eq!(shop.get(field), Some(&wanted), "{field}");
        }
        assert_eq!(state.get("unread").and_then(Json::list).unwrap().len(), 1);
        // The event that told of "Character Info" alone does not come, and the others do
        assert_eq!((kinds(&own, "event"), kinds(&file, "event")), (3, 2));
        let new =
            |at: usize| file.iter().filter_map(|one| one.get("event")).nth(at).unwrap().get("data").unwrap().get("new").unwrap().object().unwrap().names().collect::<Vec<_>>();
        assert_eq!((new(0), new(1)), (vec!["player_shop"], vec!["hp"]));
    }
}

fn shop_as_told() -> Json {
    shop().to_json()
}

#[test]
fn with_yes_a_plugin_from_a_file_gets_what_leafpeek_s_own_gets() {
    for more in [EVERYTHING, NAMED, EVERY_PICTURE] {
        let Told { own, file } = told(NamesOfOthers::Shown, more);
        assert_eq!(names_in(&file), NAMES, "{more}");
        let last = |all: &[Json]| all.last().unwrap().written();
        assert_eq!(last(&own), last(&file));
        assert_eq!(kinds(&file, "event"), 3);
    }
}

/// With "yes" too, the seller's window reaches only a plugin that names it.
#[test]
fn a_plugin_that_does_not_name_them_gets_neither() {
    for switch in [NamesOfOthers::Hidden, NamesOfOthers::Shown] {
        assert_eq!(names_in(&told(switch, "reads: [shop]").file), [""; 0]);
    }
}

/// Every value that a reader gives, once somebody has looked whether another player's name can be in it. A new one makes this fail: look, and where it can hold one, add it to `HOLD_NAMES` as well.
#[test]
fn every_value_that_is_read_was_looked_at_for_names() {
    const HOLD_ONE: [&str; 2] = ["character_info", "player_shop"];
    // Numbers, places, items and maps of LeafPeek's own tables, and the player's own name
    const HOLD_NONE: [&str; 24] = [
        "channel_window",
        "character_name",
        "character_name_folded",
        "descriptions",
        "dragged_item",
        "equipment_numbers",
        "exp",
        "exp_format",
        "exp_percent",
        "gain_lines",
        "gain_unread",
        "hp",
        "hp_max",
        "inventory",
        "inventory_part",
        "job",
        "level",
        "map",
        "minimap_bottom",
        "minimap_edge",
        "mp",
        "mp_max",
        "shop",
        "to_sell",
    ];
    let all: std::collections::BTreeSet<&str> = reader::analysis::ALL.iter().flat_map(|panel| panel.readers()).flat_map(|reader| reader.produces()).copied().collect();
    let known = HOLD_ONE.into_iter().chain(HOLD_NONE).collect();
    assert_eq!(all, known);
}
