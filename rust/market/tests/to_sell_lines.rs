//! What stands beside the game's window "To sell": a made-up drag is shown to the plugin picture by picture, and its drawings are read. The NPC prices are the item
//! table's; the other prices come from made-up visits.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

mod folder;

use std::cell::Cell;
use std::rc::Rc;
use std::sync::Arc;

use files::Disk;
use folder::Folder;
use leafpeek_market::analyzer::Analyzer;
use leafpeek_market::rows::Row;
use leafpeek_market::store::{Outside, Store, USUAL_WAIT};
use leafpeek_market::visit::Visit;
use plugin::{Around, Runner};
use types::{Json, Object};

const START: f64 = 1_700_000_000.0;
const DAY: f64 = 86_400.0;
const ME: &str = "Hero A";
const DOLL: &str = "Lupin Doll";
/// The window's place and size in the interface's pixels, in a picture 1366 pixels wide and 768 high.
const WINDOW: (i64, i64) = (232, 142);
const PICTURE: (i64, i64) = (1366, 768);
const USUAL: (i64, i64) = (500, 300);

/// An item of the inventory, as its description shows it.
#[derive(Clone, Copy)]
struct Item {
    name: &'static str,
    id: Option<i64>,
    tab: &'static str,
    /// The number behind the name, the attack and what was added to it, and the enhancements left.
    numbers: Option<(i64, i64, i64, i64)>,
}

const LUPIN: Item = Item { name: DOLL, id: None, tab: "etc", numbers: None };
const BAZLUD: Item = Item { name: "Bazlud", id: Some(1_332_014), tab: "equip", numbers: Some((7, 71, 9, 0)) };
const STARS: Item = Item { name: "Kumbi Throwing Stars", id: Some(2_070_003), tab: "use", numbers: None };

/// Whose shop is in sight, and whether it is open.
#[derive(Clone, Copy, PartialEq)]
enum Shop {
    None,
    Stocked,
    Open,
    /// Another player's, with one Bazlud at this price, and whether the mouse is on it.
    With(&'static str, i64, bool),
}

struct Evening {
    runner: Runner<Analyzer>,
    clock: Rc<Cell<f64>>,
    after: f64,
    shop: Shop,
    /// The values are as a browser's picture gives them: the mouse stands in `dragged_item`, and the hand only where it drags or an item is described.
    browser: bool,
    text_size: f64,
    scale: i64,
    /// The labels, each with its place, size and groups, as last drawn.
    shapes: Json,
    _folder: Folder,
}

impl Evening {
    /// Three shops sold and list each item at these prices, and the player listed it for `mine` three days ago.
    fn new(test: &str, item: &str, market: Option<(i64, i64)>, mine: Option<i64>) -> Self {
        let (folder, clock) = (Folder::new(&format!("lines-{test}")), Rc::new(Cell::new(START - 3600.0)));
        let now: Rc<dyn Fn() -> f64> = {
            let clock = Rc::clone(&clock);
            Rc::new(move || clock.get())
        };
        let store = Store::open(&folder.database(), USUAL_WAIT, Outside::new(Rc::clone(&now), Arc::new(Disk))).map_err(|error| format!("{error:?}")).unwrap();
        let row = |price, sold| Row { name: item.to_owned(), id: None, category: "Etc".into(), price, per_bundle: 1, count: 1, sold };
        for seller in ["Seller A", "Seller B", "Seller C"].iter().filter(|_| market.is_some()) {
            let mut visit = Visit::new(seller, START - 3600.0);
            let (sold, listed) = market.unwrap();
            visit.rows.add(row(sold, true), 1);
            visit.rows.add(row(listed, false), 1);
            store.write(&mut visit, true, Vec::new(), &Default::default()).unwrap();
        }
        if let Some(price) = mine {
            let mut visit = Visit::new(ME, START - 3.0 * DAY);
            visit.player = Some(ME.to_owned());
            visit.rows.add(row(price, false), 1);
            store.write(&mut visit, true, Vec::new(), &Default::default()).unwrap();
        }
        clock.set(START);
        let mut runner = Runner::new(Analyzer::new(now), Around::for_tests());
        runner.plugin().open(Rc::new(store), String::new()).unwrap();
        Self { runner, clock, after: 0.0, shop: Shop::Stocked, browser: false, text_size: 1.0, scale: 1, shapes: Json::Null, _folder: folder }
    }

    /// The next picture, a quarter of a second later. `window`: its corner and whether its box is ticked.
    fn see(&mut self, hovered: Option<Item>, dragged: Option<Item>, window: Option<((i64, i64), Option<bool>)>) {
        self.after += 0.25;
        let at = START + self.after;
        self.clock.set(at);
        let scale = self.scale;
        let value = |value: Json| Object::new().with("value", value).with("read_at", at).with("visible", true);
        let area = |(x, y): (i64, i64), (width, height): (i64, i64)| {
            let place = Object::new().with("x", x * scale).with("y", y * scale).with("width", width * scale).with("height", height * scale);
            place.with("reason", "").with("scale", scale)
        };
        let list = |of: &[i64]| -> Json { of.iter().copied().map(Json::from).collect() };
        let mut values = Object::new().with("character_name_folded", value(ME.into()));
        let mut areas = Object::new().with("descriptions", area((100, 50), (600, 400)));
        let (mut hovered_name, mut place) = (hovered, [700, 200, 224, 200]);
        if let Shop::With(.., true) = self.shop {
            // On the first row of the shop, whose description opens below the mouse
            // From a browser only the box's place says on which row
            (hovered_name, place) = (Some(BAZLUD), if self.browser { [159, 212, 224, 200] } else { [140, 190, 224, 200] });
        }
        if self.shop != Shop::None {
            let (seller, name, price, open) = match self.shop {
                Shop::With(seller, price, _) => (seller, "Bazlud", price, Json::Null),
                Shop::Open => (ME, "Garnet", 760, true.into()),
                _ => (ME, "Garnet", 760, false.into()),
            };
            let row = Object::new().with("name", name).with("id", Json::Null).with("category", if name == "Bazlud" { "Equip" } else { "Etc" }).with("count", 1);
            let row: Json = row.with("per_bundle", 1).with("price", price).with("sold", false).with("place", list(&[5, 156, 199, 36])).into();
            let each = |truth: bool| Json::List(vec![truth.into()]);
            let shop = Object::new().with("title", "Made-up wares").with("seller", seller).with("rows", Json::List(vec![row])).with("first_row_visible", true);
            let shop = shop.with("last_row_visible", true).with("scroll_position", Json::Null).with("own_open", open).with("covered", each(false));
            values.set("player_shop", value(shop.with("price_end_covered", each(false)).with("text_in_view", each(true)).into()));
            areas.set("player_shop", area((100, 50), (512, 400)));
        }
        let look = |item: Item| format!("{:06x}", item.name.len());
        if let Some(item) = hovered_name {
            let improved = item.numbers.map_or(0, |(improved, ..)| improved);
            let one = Object::new().with("name", item.name).with("improved", improved).with("gender", Json::Null).with("place", list(&place)).with("at_edge", false);
            let stats = item
                .numbers
                .map_or(Json::Null, |(_, total, added, _)| Json::List(vec![Object::new().with("name", "Weapon Attack").with("total", total).with("added", added).into()]));
            let left = item.numbers.map_or(Json::Null, |(.., left)| left.into());
            let kind = if item.numbers.is_some() { "Dagger".into() } else { Json::Null };
            let mouse = if self.browser {
                Json::Null
            } else if hovered.is_some() {
                list(&[700, 180])
            } else {
                list(&[150, 170])
            };
            let numbers = one.clone().with("type", kind).with("stats", stats).with("enhancements", left).with("mouse", mouse);
            values.set("equipment_numbers", value(Json::List(vec![numbers.into()])));
            values.set("descriptions", value(Json::List(vec![one.with("id", item.id.map_or(Json::Null, Json::from)).with("equipment", Json::Null).into()])));
        }
        let tab = hovered.or(dragged).map_or(Json::Null, |item| item.tab.into());
        let fits: Json = dragged.iter().map(|item| Json::from(Object::new().with("slot", 8).with("picture", look(*item)))).collect();
        let hand = match dragged {
            Some(_) => "closed".into(),
            None if self.browser && hovered.is_none() => Json::Null,
            None => "open".into(),
        };
        let inventory = Object::new().with("hand", hand).with("mouse", hovered.map_or(Json::Null, |_| 8.into()));
        let inventory = inventory.with("tab", tab).with("part", "whole").with("description", hovered.is_some());
        // From a browser the two pictures of one item are never quite the same
        let described = hovered.map_or(Json::Null, |item| if self.browser { format!("0101{:02x}", item.name.len()).into() } else { look(item).into() });
        let mut inventory = inventory.with("described", described).with("fits", fits).with("unknown", list(&[]));
        if self.browser {
            inventory = inventory.with("near", true).with("at_description", hovered.map_or(Json::Null, |_| true.into()));
        }
        values.set("dragged_item", value(inventory.into()));
        if let Some((corner, ticked)) = window {
            areas.set("to_sell", area(corner, WINDOW));
            let room = list(&[PICTURE.0 - corner.0 - WINDOW.0, PICTURE.1 - corner.1 - WINDOW.1]);
            values.set("to_sell", value(Object::new().with("bundle", ticked.map_or(Json::Null, Json::from)).with("room", room).into()));
        }
        let state = Object::new().with("type", "state").with("time", at).with("values", values).with("areas", areas).with("scale", scale);
        let state = state.with("text_size", self.text_size).with("picture_time", at).with("new_picture_time", at).with("unread", Json::List(Vec::new()));
        if let Some(shapes) = self.runner.receive(&state.into()).unwrap().pop().and_then(|drawn| drawn.get("shapes").cloned()) {
            self.shapes = shapes;
        }
    }

    /// The item is pointed at and dragged, and the window opens and stands still, with its box as given for its kind of item.
    fn drag(&mut self, item: Item, at: (i64, i64)) {
        self.see(Some(item), None, None);
        self.see(Some(item), None, None);
        self.see(None, Some(item), None);
        let ticked = Some(item.tab == "equip" || item.id == STARS.id);
        self.see(None, None, Some((at, ticked)));
        self.see(None, None, Some((at, ticked)));
    }

    /// The lines beside the window while these groups are hidden, each with its left, top, right and bottom edge. What stands beside the shop's rows has gone.
    fn placed(&self, hidden: &[&str]) -> Vec<(String, [f64; 4])> {
        let stays = |shape: &&Json| {
            let when = shape.get("when").and_then(Json::object);
            when.is_none_or(|when| when.iter().all(|(group, on)| on.truth() == Some(!hidden.contains(&group))))
        };
        let of = |shape: &Json, name: &str| shape.get(name).and_then(Json::number).unwrap();
        let one = |shape: &Json| {
            let (text, x, y, size) = (shape.get("text").and_then(Json::text).unwrap().to_owned(), of(shape, "x"), of(shape, "y"), of(shape, "size"));
            let right = x + (0.62 * text.chars().count() as f64 + 1.0) * size;
            (text, [x, y, right, y + 15.0 / 11.0 * size])
        };
        let mut found: Vec<_> = self.shapes.list().unwrap_or_default().iter().filter(stays).map(one).collect();
        found.sort_by(|(_, one), (_, other)| one[1].total_cmp(&other[1]));
        found
    }

    fn lines_without(&self, hidden: &[&str]) -> Vec<String> {
        self.placed(hidden).into_iter().map(|(text, _)| text).collect()
    }

    fn lines(&self) -> Vec<String> {
        self.lines_without(&[])
    }
}

const NONE: [&str; 0] = [];

fn dolls(test: &str) -> Evening {
    Evening::new(test, DOLL, Some((130, 150)), Some(124))
}

#[test]
fn four_lines_stand_above_the_window() {
    let mut evening = dolls("four");
    evening.drag(LUPIN, USUAL);
    assert_eq!(evening.lines(), [DOLL, "market sold 130, listed 150", "yours 124, 3d ago", "NPC 100"]);
    let placed = evening.placed(&[]);
    assert!(placed.iter().all(|(_, [left, ..])| (*left - 500.0).abs() < 1e-9));
    assert!(placed.windows(2).all(|two| (two[0].1[3] - two[1].1[1]).abs() < 1e-6), "one below the other: {placed:?}");
    assert!((placed[3].1[3] - 298.0).abs() < 1e-6, "{placed:?}");
}

#[test]
fn in_bundles_and_where_the_box_does_not_read_every_price_says_each() {
    let mut evening = dolls("each");
    evening.drag(LUPIN, USUAL);
    evening.see(None, None, Some((USUAL, Some(true))));
    let each = [DOLL, "market sold 130, listed 150 each", "yours 124 each, 3d ago", "NPC 100 each"];
    assert_eq!(evening.lines(), each);
    evening.see(None, None, Some((USUAL, None)));
    assert_eq!(evening.lines(), each, "every price is for one all the same");
    evening.see(None, None, Some((USUAL, Some(false))));
    assert_eq!(evening.lines(), [DOLL, "market sold 130, listed 150", "yours 124, 3d ago", "NPC 100"]);
    let mut evening = Evening::new("stars", STARS.name, Some((130_000, 150_000)), Some(140_000));
    evening.drag(STARS, USUAL);
    assert_eq!(evening.lines(), [STARS.name, "market sold 130K, listed 150K", "yours 140,000, 3d ago", "NPC 1,500+"]);
}

/// Criterion 10: a piece of equipment with its name and both market values, and a stack that is sold in a bundle.
#[test]
fn from_a_browser_the_lines_stand_there_too() {
    let mut evening = dolls("browser");
    evening.browser = true;
    evening.drag(LUPIN, USUAL);
    assert_eq!(evening.lines(), [DOLL, "market sold 130, listed 150", "yours 124, 3d ago", "NPC 100"]);
    evening.see(None, None, Some((USUAL, Some(true))));
    assert_eq!(evening.lines(), [DOLL, "market sold 130, listed 150 each", "yours 124 each, 3d ago", "NPC 100 each"]);
    let mut evening = Evening::new("browser-group", "Bazlud", None, None);
    evening.browser = true;
    for (seller, price) in [("Seller D", 410_000), ("Seller E", 320_000)] {
        for on_it in [false, true] {
            evening.shop = Shop::With(seller, price, on_it);
            (0..4).for_each(|_| evening.see(None, None, None));
        }
        evening.shop = Shop::None;
        (0..12).for_each(|_| evening.see(None, None, None));
    }
    evening.shop = Shop::Stocked;
    evening.drag(BAZLUD, USUAL);
    assert_eq!(evening.lines(), ["Bazlud (+7): 71 attack, 0 left", "2 shops list 320K-410K", "NPC 11,500"]);
}

#[test]
fn what_is_not_known_has_no_line_but_the_market() {
    let mut evening = Evening::new("unknown", DOLL, None, None);
    evening.drag(LUPIN, USUAL);
    assert_eq!(evening.lines(), [DOLL, "market -", "NPC 100"]);
    // Nothing is said of a name that different items share
    let mut evening = Evening::new("leaf", "Leaf", Some((130, 150)), Some(124));
    evening.drag(Item { name: "Leaf", ..LUPIN }, USUAL);
    assert_eq!(evening.lines(), NONE);
}

#[test]
fn the_own_last_price_stands_there_only_while_the_shop_is_being_stocked() {
    for (test, shop) in [("open", Shop::Open), ("no-shop", Shop::None)] {
        let mut evening = dolls(test);
        evening.shop = shop;
        evening.drag(LUPIN, USUAL);
        assert_eq!(evening.lines(), [DOLL, "market sold 130, listed 150", "NPC 100"], "{test}");
    }
    // The window can lie over what the shop is found by
    let mut evening = dolls("covered");
    evening.drag(LUPIN, USUAL);
    evening.shop = Shop::None;
    evening.see(None, None, Some((USUAL, Some(false))));
    assert_eq!(evening.lines().len(), 4);
}

#[test]
fn a_piece_of_equipment_has_the_prices_of_its_group() {
    let mut evening = Evening::new("group", "Bazlud", None, Some(400_000));
    evening.drag(BAZLUD, USUAL);
    assert_eq!(evening.lines(), ["Bazlud (+7): 71 attack, 0 left", "market -", "NPC 11,500"]);
    evening.see(None, None, None);
    for (seller, price) in [("Seller D", 410_000), ("Seller E", 320_000)] {
        for on_it in [false, true] {
            evening.shop = Shop::With(seller, price, on_it);
            (0..4).for_each(|_| evening.see(None, None, None));
        }
        evening.shop = Shop::None;
        (0..12).for_each(|_| evening.see(None, None, None));
    }
    evening.shop = Shop::Stocked;
    evening.drag(BAZLUD, USUAL);
    assert_eq!(evening.lines(), ["Bazlud (+7): 71 attack, 0 left", "2 shops list 320K-410K", "NPC 11,500"]);
    evening.see(None, None, None);
    evening.drag(Item { numbers: None, ..BAZLUD }, USUAL);
    assert_eq!(evening.lines(), ["Bazlud", "NPC 11,500"], "its stats did not read");
}

#[test]
fn each_group_hides_its_own_lines_and_the_name_goes_with_the_last() {
    let mut evening = dolls("hidden");
    evening.drag(LUPIN, USUAL);
    assert_eq!(evening.lines_without(&["deals", "checks"]).len(), 4);
    assert_eq!(evening.lines_without(&["values"]), [DOLL, "yours 124, 3d ago"]);
    assert_eq!(evening.lines_without(&["own_prices"]), [DOLL, "market sold 130, listed 150", "NPC 100"]);
    assert_eq!(evening.lines_without(&["values", "own_prices"]), NONE);
    // The last line stays beside the window
    for hidden in [vec![], vec!["values"], vec!["own_prices"]] {
        let placed = evening.placed(&hidden);
        assert!((placed.last().unwrap().1[3] - 298.0).abs() < 1e-6, "{hidden:?}");
    }
}

#[test]
fn no_line_ever_lies_on_the_window_or_outside_the_picture() {
    let corners = [USUAL, (500, 10), (500, 626), (1134, 300), (0, 0), (1134, 626)];
    let mut looked = 0;
    for (scale, text_size) in [(1, 1.0), (1, 2.0), (2, 1.0), (2, 2.0)] {
        for corner in corners {
            let mut evening = dolls(&format!("place-{scale}-{text_size}-{}-{}", corner.0, corner.1));
            (evening.scale, evening.text_size) = (scale, text_size);
            evening.drag(LUPIN, corner);
            let own = |number: i64| (number * scale) as f64;
            let (left, top, right, bottom) = (own(corner.0), own(corner.1), own(corner.0 + WINDOW.0), own(corner.1 + WINDOW.1));
            let placed = evening.placed(&[]);
            assert_eq!(placed.len(), 4, "{corner:?} at {scale} and {text_size}");
            for (text, [from, above, to, below]) in placed {
                looked += 1;
                assert!(to <= left || from >= right || below <= top || above >= bottom, "{text} on the window at {corner:?}, {scale}, {text_size}");
                assert!(from >= 0.0 && above >= 0.0 && to <= own(PICTURE.0) + 1e-6 && below <= own(PICTURE.1), "{text} outside at {corner:?}, {scale}, {text_size}");
            }
        }
    }
    assert_eq!(looked, 96);
}

#[test]
fn without_room_above_and_below_nothing_is_drawn() {
    let mut evening = dolls("no-room");
    evening.text_size = 6.0; // four lines are 327 pixels high
    evening.drag(LUPIN, (500, 320));
    assert_eq!(evening.lines(), NONE);
    evening.text_size = 1.0;
    evening.see(None, None, Some(((500, 320), Some(false))));
    assert_eq!(evening.lines().len(), 4);
}

#[test]
fn nothing_is_drawn_while_the_window_moves() {
    let mut evening = dolls("moves");
    evening.drag(LUPIN, USUAL);
    assert_eq!(evening.lines().len(), 4);
    evening.see(None, None, Some(((520, 310), Some(false))));
    assert_eq!(evening.lines(), NONE);
    evening.see(None, None, Some(((520, 310), Some(false))));
    assert_eq!(evening.lines().len(), 4);
}

#[test]
fn the_lines_go_with_the_window_and_the_next_one_needs_its_own_drag() {
    let mut evening = dolls("closes");
    evening.drag(LUPIN, USUAL);
    evening.see(None, None, None);
    let beside_the_rows = evening.lines();
    assert!(!beside_the_rows.contains(&DOLL.to_owned()) && !beside_the_rows.contains(&"NPC 100".to_owned()), "{beside_the_rows:?}");
    for _ in 0..3 {
        evening.see(None, None, Some((USUAL, Some(false))));
        assert_eq!(evening.lines(), NONE);
    }
}

/// One picture can misread a name, and another item's NPC price is worse than none (`npc_price.rs`).
#[test]
fn the_npc_price_needs_the_name_from_two_pictures() {
    let mut evening = dolls("once");
    evening.see(Some(LUPIN), None, None);
    evening.see(None, Some(LUPIN), None);
    (0..2).for_each(|_| evening.see(None, None, Some((USUAL, Some(false)))));
    assert_eq!(evening.lines(), [DOLL, "market sold 130, listed 150", "yours 124, 3d ago"]);
}
