//! What the Debugger draws from a picture between two looks. The outlines and labels follow it. The panel, the marks for what does not read (red and violet)
//! and all that the Debugger remembers go by looks.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

use std::path::Path;

use leafpeek_debugger::Debugger;
use plugin::{Around, Runner};
use types::{Json, Object};

const GREEN: &str = "#00ff00";
const RED: &str = "#ff5050";
const VIOLET: &str = "#e080ff";
/// Where each window's left end is.
const WINDOWS: [(&str, i64); 4] = [("inventory", 100), ("shop", 500), ("player_shop", 500), ("descriptions", 900)];

/// What one picture shows: each value with its area, and what does not read.
#[derive(Clone, Default)]
struct Picture {
    values: Object,
    areas: Object,
    unread: Vec<Json>,
    /// When HP was read, if not as its area says.
    hp_read_at: Option<f64>,
}

impl Picture {
    fn with(mut self, name: &str, value: &str) -> Self {
        let left = WINDOWS.iter().find(|(window, _)| *window == name).map_or(0, |(_, left)| *left);
        self.values.set(name, Json::parse(value).unwrap());
        self.areas.set(name, area(left, ""));
        self
    }

    fn moved(mut self, name: &str, left: i64) -> Self {
        self.areas.set(name, area(left, ""));
        self
    }

    /// HP with its own area. `reason`: why it does not read; the number is then the one read 3 seconds ago.
    fn hp(mut self, hp: i64, reason: &str) -> Self {
        self.values.set("hp", hp);
        self.values.set("hp_max", 1000);
        self.areas.set("hp_text", area(0, reason));
        self
    }

    /// A row of the player's shop that something covers, by its number from 1.
    fn unread_row(mut self, row: i64) -> Self {
        let top = 256 + 40 * (row - 1);
        let one = format!(r#"{{"reader": "player_shop", "part": "row", "code": "covered", "facts": {{"row": {row}}}, "place": [505, {top}, 199, 36]}}"#);
        self.unread.push(Json::parse(&one).unwrap());
        self
    }

    /// The message of this picture, taken at that time.
    fn message(&self, time: f64, look: Option<bool>) -> Json {
        let hp_reads = self.areas.get("hp_text").and_then(|area| area.get("reason")?.text()).is_none_or(str::is_empty);
        let value = |(name, value): (&str, &Json)| {
            let hp = name.starts_with("hp");
            if let Some(read_at) = self.hp_read_at.filter(|_| hp) {
                let read = look != Some(true) && read_at == time;
                return (name.to_owned(), Json::from(Object::new().with("value", value.clone()).with("read_at", read_at).with("visible", read)));
            }
            let read = !hp || hp_reads;
            (name.to_owned(), Json::from(Object::new().with("value", value.clone()).with("read_at", if read { time } else { time - 3.0 }).with("visible", read)))
        };
        let values: Object = self.values.iter().map(value).collect();
        let message = Object::new().with("type", if look.is_some() { "now" } else { "state" }).with("time", time).with("picture_time", time).with("new_picture_time", time);
        let message = message.with("values", values).with("areas", self.areas.clone()).with("scale", 1).with("text_size", 1.0).with("unread", self.unread.clone());
        look.map_or_else(|| message.clone(), |look| message.clone().with("look", look)).into()
    }
}

fn area(left: i64, reason: &str) -> Object {
    Object::new().with("x", left).with("y", 100).with("width", 400).with("height", 500).with("reason", reason).with("scale", 1)
}

/// The inventory with these items in its slots; "" is an empty slot, and "?" one that does not read.
fn inventory(slots: &[&str]) -> String {
    let slot = |(at, name): (usize, &&str)| {
        let named = if ["", "?"].contains(name) { "null".to_owned() } else { format!("\"{name}\"") };
        format!(r#"{{"name": {named}, "count": 1, "id": null, "empty": {}, "place": [{}, 44, 32, 32], "covered": null, "could_be": []}}"#, name.is_empty(), at * 36)
    };
    let slots: Vec<String> = slots.iter().enumerate().map(slot).collect();
    format!(r#"{{"tab": "use", "slots": [{}], "mesos": 5}}"#, slots.join(", "))
}

/// A player's shop with these rows; "?" is one that something covers. Its scroll bar stands at `position`.
fn player_shop(rows: &[&str], position: i64) -> String {
    let row = |(at, name): (usize, &&str)| {
        let top = 156 + 40 * at;
        let read = format!(r#"{{"name": "{name}", "id": null, "category": "Etc", "count": 1, "per_bundle": 1, "price": 100, "sold": false, "place": [5, {top}, 199, 36]}}"#);
        if *name == "?" { "null".to_owned() } else { read }
    };
    let list = |words: Vec<String>| words.join(", ");
    let covered = list(rows.iter().map(|name| if *name == "?" { "true" } else { "null" }.to_owned()).collect());
    let (no, yes) = (list(vec!["false".to_owned(); rows.len()]), list(vec!["true".to_owned(); rows.len()]));
    let (rows, first) = (list(rows.iter().enumerate().map(row).collect()), position == 0);
    format!(
        r#"{{"title": "Wares", "seller": "Somebody", "rows": [{rows}], "first_row_visible": {first}, "last_row_visible": false, "scroll_position": {position},
        "covered": [{covered}], "price_end_covered": [{no}], "text_in_view": [{yes}], "own_open": null, "buy_item": false,
        "seller_unread": null, "seller_letters": [], "seller_info": false}}"#
    )
}

fn description(name: &str, left: i64) -> String {
    format!(r#"[{{"name": "{name}", "improved": 0, "gender": null, "id": null, "equipment": null, "place": [{left}, 0, 60, 14], "at_edge": false}}]"#)
}

fn colour(shape: &Json) -> &str {
    shape.get("colour").and_then(Json::text).unwrap()
}

/// An outline: its left end, its top and its colour.
type Outline = (i64, i64, String);

fn outline(left: i64, top: i64, colour: &str) -> Outline {
    (left, top, colour.to_owned())
}

struct Drawn(Json);

impl Drawn {
    fn shapes(&self) -> &[Json] {
        self.0.get("shapes").and_then(Json::list).unwrap()
    }

    fn outlines(&self) -> Vec<Outline> {
        let number = |shape: &Json, name: &str| shape.get(name).and_then(Json::number).unwrap() as i64;
        let boxes = self.shapes().iter().filter(|shape| shape.get("shape").and_then(Json::text) == Some("box"));
        let mut found: Vec<Outline> = boxes.map(|one| outline(number(one, "x"), number(one, "y"), colour(one))).collect();
        found.sort();
        found
    }

    /// Each text on the game with its colour.
    fn texts(&self) -> Vec<(String, String)> {
        self.shapes().iter().filter_map(|shape| Some((shape.get("text")?.text()?.to_owned(), colour(shape).to_owned()))).collect()
    }

    fn says(&self, text: &str, colour: &str) -> bool {
        self.texts().contains(&(text.to_owned(), colour.to_owned()))
    }

    /// The panel with what its rows explain, as both are sent.
    fn card(&self) -> (String, Option<String>) {
        (self.0.get("panel").unwrap().written(), self.0.get("explains").map(Json::written))
    }
}

/// A Debugger that gets a picture every 0.1 seconds.
struct Run {
    runner: Runner<Debugger>,
    time: f64,
}

impl Run {
    fn new() -> Self {
        Self { runner: Runner::new(Debugger::default(), Around::for_tests()), time: 100.0 }
    }

    fn send(&mut self, picture: &Picture, look: bool) -> Drawn {
        self.time += 0.1;
        let mut sent = self.runner.receive(&picture.message(self.time, Some(look))).unwrap();
        assert_eq!(sent.len(), 1);
        Drawn(sent.remove(0))
    }

    fn look(&mut self, picture: &Picture) -> Drawn {
        self.send(picture, true)
    }

    fn between(&mut self, picture: &Picture) -> Drawn {
        self.send(picture, false)
    }
}

/// How often what `seen` gives changes while these two take turns, ten times as a look and as a picture between.
fn changes<T: PartialEq>(look: &Picture, between: &Picture, seen: impl Fn(&Drawn) -> T) -> usize {
    let mut run = Run::new();
    let found: Vec<T> = (0..10).flat_map(|_| [seen(&run.look(look)), seen(&run.between(between))]).collect();
    found.windows(2).filter(|two| two[0] != two[1]).count()
}

#[test]
fn a_look_is_drawn_as_a_state_is() {
    let picture = Picture::default().with("inventory", &inventory(&["Leaf", "?", ""])).with("player_shop", &player_shop(&["Opal", "?"], 0)).hp(500, "").unread_row(2);
    let made = || Runner::new(Debugger::default(), Around::for_tests());
    let (mut now, mut state) = (made(), made());
    for time in [1.0, 2.0] {
        let drawn = now.receive(&picture.message(time, Some(true))).unwrap();
        assert_eq!(drawn, state.receive(&picture.message(time, None)).unwrap());
        assert!(!Drawn(drawn[0].clone()).outlines().is_empty());
    }
}

#[test]
fn outlines_and_labels_follow_a_picture_between_and_the_panel_does_not() {
    let mut run = Run::new();
    let before = Picture::default().with("inventory", &inventory(&["Leaf", ""])).with("descriptions", &description("Leaf", 10)).hp(800, "");
    let look = run.look(&before);
    assert_eq!(look.outlines(), [outline(0, 100, GREEN), outline(100, 144, GREEN), outline(910, 100, GREEN)]);
    let after = Picture::default().with("inventory", &inventory(&["", "Leaf"])).with("descriptions", &description("Leaf", 50)).hp(500, "").moved("inventory", 130);
    let between = run.between(&after);
    assert_eq!(between.outlines(), [outline(0, 100, GREEN), outline(166, 144, GREEN), outline(950, 100, GREEN)]);
    assert!(between.says("500/1000", GREEN) && !between.says("800/1000", GREEN), "{:?}", between.texts());
    assert_eq!(between.card(), look.card());
    assert_ne!(run.look(&after).card(), look.card());
}

#[test]
fn an_event_is_listed_with_the_next_picture_and_its_age_goes_on() {
    let mut run = Run::new();
    let picture = Picture::default().hp(800, "");
    run.look(&picture);
    let event = Object::new().with("kind", "level_up").with("stint", 1).with("time", run.time).with("sequence", 1).with("data", Object::new().with("level", 41));
    run.runner.receive(&Object::new().with("type", "event").with("event", event).into()).unwrap();
    let listed = |drawn: Drawn, words: &str| drawn.card().0.matches(words).count();
    assert_eq!(listed(run.between(&picture), "0 s ago  level_up"), 1);
    run.time += 3.0;
    assert_eq!(listed(run.between(&picture), "3 s ago  level_up"), 1);
    run.time += 2.0;
    assert_eq!(listed(run.look(&picture), "5 s ago  level_up"), 1);
}

#[test]
fn a_window_that_opens_or_closes_between_two_looks_is_drawn_or_gone_at_once() {
    let mut run = Run::new();
    let (closed, open) = (Picture::default().hp(800, ""), Picture::default().hp(800, "").with("inventory", &inventory(&["Leaf", "?"])));
    let (status, red) = (outline(0, 100, GREEN), outline(136, 144, RED));
    run.look(&closed);
    // The slot that does not read has no mark before a look says so
    assert_eq!(run.between(&open).outlines(), [status.clone(), outline(100, 144, GREEN)]);
    assert_eq!(run.look(&open).outlines(), [status.clone(), outline(100, 144, GREEN), red.clone()]);
    // And keeps it until a look says otherwise
    assert_eq!(run.between(&closed).outlines(), [status.clone(), red]);
    assert_eq!(run.look(&closed).outlines(), [status]);
}

#[test]
fn a_part_that_reads_in_every_other_picture_changes_its_mark_with_looks_alone() {
    let slots = |name| Picture::default().with("inventory", &inventory(&["Leaf", name]));
    let rows = |name| Picture::default().with("player_shop", &player_shop(&["Opal", name], 0));
    let pairs = [(slots("Red Potion"), slots("?")), (rows("Garnet"), rows("?").unread_row(2)), (Picture::default().hp(500, ""), Picture::default().hp(500, "covered"))];
    for (number, (reads, does_not)) in pairs.iter().enumerate() {
        for (look, between) in [(reads, does_not), (does_not, reads)] {
            // Without the texts themselves, since an age goes on with the time, and in any order
            let on_the_game = |drawn: &Drawn| {
                let mut colours: Vec<String> = drawn.texts().into_iter().map(|(_, colour)| colour).collect();
                colours.sort();
                (drawn.outlines(), colours)
            };
            assert_eq!(changes(look, between, on_the_game), 0, "pair {number}");
        }
    }
}

/// The engine gives an area the look's reason, while the value beside it says by itself whether the newest picture read it.
#[test]
fn a_label_s_colour_goes_by_looks_where_the_area_and_the_value_say_different_things() {
    let hp = |reason: &str, read_at: f64| Picture { hp_read_at: Some(read_at), ..Picture::default().hp(500, reason) };
    let mut run = Run::new();
    for _ in 0..5 {
        // Only the pictures between read it
        let colours = |drawn: Drawn| drawn.texts().into_iter().map(|(_, colour)| colour).collect::<Vec<_>>();
        assert_eq!(colours(run.look(&hp("covered", 90.0))), [VIOLET]);
        let time = run.time + 0.1;
        let between = run.between(&hp("covered", time));
        assert_eq!(between.outlines(), [outline(0, 100, RED)]);
        assert_eq!(colours(between), [VIOLET]);
        // The look read the area, and refused the number
        assert_eq!(colours(run.look(&hp("", 90.0))), [VIOLET]);
        let time = run.time + 0.1;
        assert_eq!(colours(run.between(&hp("", time))), [VIOLET]);
        // Only the look reads it
        assert_eq!(colours(run.look(&Picture::default().hp(500, ""))), [GREEN]);
        let time = run.time;
        let between = run.between(&hp("", time));
        assert_eq!(between.outlines(), [outline(0, 100, GREEN)]);
        assert_eq!(colours(between), [GREEN]);
    }
}

/// With each look the host sends the look alone, and right after it, where they differ, what is shown.
#[test]
fn a_look_and_what_is_shown_after_it_are_drawn_the_same() {
    let windows = || {
        let shop = player_shop(&["Opal", "?", "Leaf"], 0);
        Picture::default().with("inventory", &inventory(&["Leaf", "?", ""])).with("player_shop", &shop).unread_row(2).with("descriptions", &description("Leaf", 10))
    };
    let (mut run, mut alone) = (Run::new(), Run::new());
    run.look(&windows().hp(800, ""));
    alone.look(&windows().hp(800, ""));
    let (first, read_at) = (run.time, run.time + 0.1);
    assert!(run.between(&windows().hp(500, "")).says("500/1000", GREEN));
    for number in 1..=12 {
        let time = read_at + 0.1 * f64::from(number);
        let held = time - first < 1.0; // counted from the look whose number it replaced
        // The look has the number that a look read last. What is shown has the newer one until a second after that look
        let look = Picture { hp_read_at: Some(first), ..windows().hp(800, "covered") };
        let shown = if held { Picture { hp_read_at: Some(read_at), ..windows().hp(500, "covered") } } else { look.clone() };
        let mut send = |picture: &Picture, look| Drawn(run.runner.receive(&picture.message(time, Some(look))).unwrap().remove(0));
        let (one, two) = (send(&look, true), send(&shown, false));
        let sorted = |drawn: &Drawn| {
            let mut shapes: Vec<String> = drawn.shapes().iter().map(Json::written).collect();
            shapes.sort();
            shapes
        };
        assert_eq!(sorted(&one), sorted(&two), "{number}");
        assert_eq!(one.card(), two.card());
        let number_shown = if held { "500/1000, " } else { "800/1000, " };
        let label = one.texts().into_iter().find(|(text, _)| text.contains("/1000")).unwrap();
        assert!(label.0.starts_with(number_shown) && label.1 == VIOLET, "{label:?}");
        // The panel and all other shapes are those of the look alone
        let expected = Drawn(alone.runner.receive(&look.message(time, Some(true))).unwrap().remove(0));
        assert_eq!(one.card(), expected.card());
        assert_eq!(one.outlines(), expected.outlines());
    }
}

#[test]
fn a_shop_s_rows_keep_their_outlines_while_none_reads_in_a_picture_between() {
    let shop = |stock: &str, buy_back: &str| {
        let value = format!(r#"{{"stock": [{stock}], "own": [], "own_tab": null, "buy_back": {buy_back}, "mesos": null, "covered": []}}"#);
        Picture::default().with("shop", &value)
    };
    let mut run = Run::new();
    let look = run.look(&shop(r#"{"name": "Leaf", "price": 11, "count": null, "id": null, "place": [4, 126, 199, 36]}"#, "false"));
    assert_eq!(look.outlines(), [outline(504, 226, GREEN)]);
    let unread = shop("null", "null");
    assert_eq!(run.between(&unread).outlines(), look.outlines());
    assert_eq!(run.look(&unread).outlines(), []);
}

#[test]
fn a_mark_goes_with_its_window_and_away_where_another_row_stands() {
    let mut run = Run::new();
    let look = Picture::default().with("inventory", &inventory(&["Leaf", "?"]));
    run.look(&look);
    assert_eq!(run.between(&look.clone().moved("inventory", 120)).outlines(), [outline(120, 144, GREEN), outline(156, 144, RED)]);
    // A covered row that is remembered is violet, until a row of another page stands in its place
    let first = Picture::default().with("player_shop", &player_shop(&["A", "B", "C", "D", "E", "F"], 0));
    let covered = Picture::default().with("player_shop", &player_shop(&["A", "?", "C", "D", "E", "F"], 0)).unread_row(2);
    let violet = outline(505, 296, VIOLET);
    run.look(&first);
    assert!(run.look(&covered).outlines().contains(&violet));
    assert!(run.between(&first).outlines().contains(&violet));
    let next = run.between(&Picture::default().with("player_shop", &player_shop(&["G", "H", "I", "J", "K", "L"], 90))).outlines();
    assert!(next.contains(&outline(505, 296, GREEN)) && !next.contains(&violet), "{next:?}");
}

#[test]
fn a_wrong_picture_between_leaves_what_is_remembered_and_the_panel_as_they_were() {
    let first = Picture::default().with("player_shop", &player_shop(&["A", "B", "C"], 0)).with("inventory", &inventory(&["Leaf", "Red Potion"]));
    let covered = Picture::default().with("player_shop", &player_shop(&["A", "?", "C"], 0)).unread_row(2).with("inventory", &inventory(&["Leaf", "?"]));
    let other_shop = player_shop(&["X", "Y", "Z"], 0).replace("Somebody", "Another").replace("Wares", "Other wares");
    let wrong = [Picture::default(), Picture::default().with("player_shop", &other_shop).with("inventory", &inventory(&["Opal", "Opal"])), Picture::default().hp(1, "covered")];
    let (mut alone, mut with) = (Run::new(), Run::new());
    for look in [&first, &covered, &covered] {
        with.time = alone.time; // so that both see it at the same time
        let expected = alone.look(look);
        assert_eq!(with.look(look).0, expected.0);
        for picture in &wrong {
            assert_eq!(with.between(picture).card(), expected.card());
        }
    }
    with.time = alone.time;
    let drawn = with.look(&covered);
    assert_eq!(drawn.0, alone.look(&covered).0);
    let outlines = drawn.outlines();
    assert!(outlines.contains(&outline(505, 296, VIOLET)) && outlines.contains(&outline(136, 144, VIOLET)), "{outlines:?}");
}

#[test]
fn nothing_is_drawn_before_the_first_look() {
    let drawn = Run::new().between(&Picture::default().hp(5, ""));
    assert_eq!((drawn.outlines(), drawn.card().0.as_str()), (Vec::new(), "[]"));
}

#[test]
fn of_leafpeek_s_own_plugins_the_debugger_alone_asks_for_every_picture() {
    let folders = ["leafpeek/plugins", "plugins"].map(|folder| Path::new(env!("CARGO_MANIFEST_DIR")).join("../..").join(folder));
    let (mut asks, mut seen) = (Vec::new(), 0);
    for one in folders.iter().flat_map(|folder| std::fs::read_dir(folder).unwrap()) {
        let one = one.unwrap();
        let Ok(manifest) = std::fs::read_to_string(one.path().join("plugin.yaml")) else { continue };
        seen += 1;
        if manifest.lines().any(|line| line.trim_start().starts_with("every_picture")) {
            asks.push(one.file_name().into_string().unwrap());
        }
    }
    assert!(seen >= 4, "{seen}");
    assert_eq!(asks, ["debugger"]);
}
