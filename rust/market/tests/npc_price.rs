//! What an NPC shop pays, as the player sees it in their own shop: a made-up shop is shown to the plugin picture by picture, and its drawings are read. The prices
//! are the item table's; the market values come from made-up visits of other shops.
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
const ME: &str = "Hero A";
const OTHER: &str = "Seller D";
const SHOP: Area = (100, 50, 512, 400);
type Area = (i64, i64, i64, i64);

/// An item for sale, or sold.
#[derive(Clone, Copy)]
struct Item {
    name: &'static str,
    category: &'static str,
    id: Option<i64>,
    price: i64,
    per_bundle: i64,
    sold: bool,
}

fn item(name: &'static str, price: i64) -> Item {
    Item { name, category: "Etc", id: None, price, per_bundle: 1, sold: false }
}

/// A shop in sight.
#[derive(Clone)]
struct Shop {
    seller: Option<&'static str>,
    title: &'static str,
    rows: Vec<Item>,
    /// Whether the button "Open Store" is gone; None where it does not read.
    open: Option<bool>,
}

fn shop(rows: &[Item]) -> Shop {
    Shop { seller: Some(ME), title: "Made-up wares", rows: rows.to_vec(), open: Some(true) }
}

/// What a picture shows of the item under the mouse.
#[derive(Clone, Copy)]
enum Mouse {
    /// No description is open.
    Nowhere,
    On(&'static str),
    /// On the first row of the shop, a piece of this name that took one scroll.
    OnScrolled(&'static str),
    /// A description of which nothing reads.
    Unread,
}

struct Evening {
    runner: Runner<Analyzer>,
    clock: Rc<Cell<f64>>,
    text_size: f64,
    _folder: Folder,
}

/// One drawing, read as text.
struct Drawing(Json);

impl Evening {
    /// `sold` and `listed`: the items that other shops sold and list, at these prices.
    fn new(test: &str, sold: &[(&str, i64)], listed: &[(&str, i64)]) -> Self {
        let (folder, clock) = (Folder::new(test), Rc::new(Cell::new(START - 3600.0)));
        let now: Rc<dyn Fn() -> f64> = {
            let clock = Rc::clone(&clock);
            Rc::new(move || clock.get())
        };
        let store = Store::open(&folder.database(), USUAL_WAIT, Outside::new(Rc::clone(&now), Arc::new(Disk))).map_err(|error| format!("{error:?}")).unwrap();
        for seller in ["Seller A", "Seller B", "Seller C"] {
            let mut visit = Visit::new(seller, START - 3600.0);
            for (wares, sold) in [(sold, true), (listed, false)] {
                for (name, price) in wares {
                    let row = Row { name: (*name).to_owned(), id: None, category: "Etc".into(), price: *price, per_bundle: 1, count: 1, sold };
                    visit.rows.add(row, 1);
                }
            }
            store.write(&mut visit, true, Vec::new(), &Default::default()).unwrap();
        }
        clock.set(START);
        let mut runner = Runner::new(Analyzer::new(now), Around::for_tests());
        runner.plugin().open(Rc::new(store), String::new()).unwrap();
        Self { runner, clock, text_size: 1.0, _folder: folder }
    }

    /// The drawing after a picture taken this many seconds after the start.
    fn see(&mut self, after: f64, shop: Option<&Shop>, mouse: Mouse) -> Drawing {
        let at = START + after;
        self.clock.set(at);
        let value = |value: Json| Object::new().with("value", value).with("read_at", at).with("visible", true);
        let area = |(x, y, width, height): Area| {
            let place = Object::new().with("x", x).with("y", y).with("width", width).with("height", height);
            place.with("reason", "").with("scale", 1)
        };
        let (mut values, mut areas) = (Object::new().with("character_name_folded", value(ME.into())), Object::new());
        if let Some(shop) = shop {
            values.set("player_shop", value(shop.value()));
            areas.set("player_shop", area(SHOP));
        }
        areas.set("descriptions", area((100, 50, 1400, 700)));
        // Right of the shop's window, over the inventory: on no row
        let place: Json = [700, 200, 224, 200].into_iter().map(Json::from).collect();
        let one = |name: &str| Object::new().with("name", name).with("improved", 0).with("gender", Json::Null).with("place", place.clone()).with("at_edge", false);
        let (mut numbers, mut whole, mut unread) = (Vec::new(), Vec::new(), Vec::new());
        match mouse {
            Mouse::Nowhere => {}
            Mouse::On(name) => {
                numbers.push(one(name).with("type", Json::Null).with("stats", Json::Null).with("enhancements", Json::Null).into());
                whole.push(one(name).with("id", Json::Null).with("equipment", Json::Null).into());
            }
            Mouse::OnScrolled(name) => {
                let stats: Json = [("Weapon Def.", 8, 2)]
                    .map(|(name, total, added)| Json::from(Object::new().with("name", name).with("total", total).with("added", added)))
                    .into_iter()
                    .collect();
                let of_it = one(name).with("improved", 1).with("type", Json::Null).with("stats", stats).with("enhancements", 6);
                numbers.push(of_it.with("mouse", [150, 170].into_iter().map(Json::from).collect::<Json>()).into());
                whole.push(one(name).with("improved", 1).with("id", Json::Null).with("equipment", Json::Null).into());
            }
            Mouse::Unread => unread.push(Object::new().with("reader", "descriptions").with("part", "box").with("code", "no_dot").with("facts", Object::new()).into()),
        }
        values.set("equipment_numbers", value(Json::List(numbers)));
        values.set("descriptions", value(Json::List(whole)));
        let state = Object::new().with("type", "state").with("time", at).with("values", values).with("areas", areas).with("scale", 1).with("text_size", self.text_size);
        let state = state.with("picture_time", at).with("new_picture_time", at).with("unread", Json::List(unread));
        Drawing(self.runner.receive(&state.into()).unwrap().pop().unwrap())
    }

    /// The third of three pictures of a shop, in which everything stands.
    fn after_a_moment(&mut self, shop: &Shop, mouse: Mouse) -> Drawing {
        self.see(0.0, Some(shop), mouse);
        self.see(0.5, Some(shop), mouse);
        self.see(1.0, Some(shop), mouse)
    }
}

impl Shop {
    fn value(&self) -> Json {
        let row = |(place, one): (i64, &Item)| -> Json {
            let of_it = Object::new().with("name", one.name).with("id", one.id.map_or(Json::Null, Json::from)).with("category", one.category);
            let of_it = of_it.with("count", i64::from(!one.sold)).with("per_bundle", one.per_bundle).with("price", one.price).with("sold", one.sold);
            of_it.with("place", [5, 156 + 40 * place, 199, 36].into_iter().map(Json::from).collect::<Json>()).into()
        };
        let each = |truth: bool| -> Json { self.rows.iter().map(|_| Json::from(truth)).collect() };
        let seller = self.seller.map_or(Json::Null, Json::from);
        let value = Object::new().with("title", self.title).with("seller", seller).with("rows", (0..).zip(&self.rows).map(row).collect::<Json>());
        let value = value.with("first_row_visible", true).with("last_row_visible", true).with("scroll_position", Json::Null);
        let value = value.with("own_open", self.open.map_or(Json::Null, Json::from));
        value.with("covered", each(false)).with("price_end_covered", each(false)).with("text_in_view", each(true)).into()
    }
}

fn list<'a>(of: &'a Json, name: &str) -> &'a [Json] {
    of.get(name).and_then(Json::list).unwrap_or_default()
}

fn text<'a>(of: &'a Json, name: &str) -> &'a str {
    of.get(name).and_then(Json::text).unwrap_or_default()
}

impl Drawing {
    /// Whether it is drawn while all groups are shown but these.
    fn stays(entry: &Json, hidden: &[&str]) -> bool {
        let when = entry.get("when").and_then(Json::object);
        when.is_none_or(|when| when.iter().all(|(group, on)| on.truth() == Some(!hidden.contains(&group))))
    }

    /// The labels, each with its place, that stay while these groups are hidden.
    fn shapes(&self, hidden: &[&str]) -> Vec<(f64, f64, String, String)> {
        let of = |shape: &Json, name: &str| shape.get(name).and_then(Json::number).unwrap();
        let one = |shape: &Json| (of(shape, "y"), of(shape, "x"), text(shape, "text").to_owned(), text(shape, "colour").to_owned());
        list(&self.0, "shapes").iter().filter(|shape| Self::stays(shape, hidden)).map(one).collect()
    }

    /// The labels beside the row at this place, from the top and the left.
    fn beside(&self, row: usize) -> Vec<String> {
        let middle = 50.0 + 156.0 + 40.0 * row as f64 + 18.0;
        let mut found = self.shapes(&[]);
        found.retain(|(y, ..)| (y - middle + 7.0).abs() < 20.0);
        found.sort_by(|one, other| one.0.total_cmp(&other.0).then(one.1.total_cmp(&other.1)));
        found.into_iter().map(|(_, _, text, _)| text).collect()
    }

    /// The lines of the card on the game that stay while these groups are hidden.
    fn card(&self, hidden: &[&str]) -> Vec<String> {
        let line = |row: &Json| list(row, "parts").iter().map(|part| text(part, "text")).collect();
        list(&self.0, "panel").iter().filter(|row| Self::stays(row, hidden)).map(line).collect()
    }

    /// The card's line of the item under the mouse.
    fn hovered(&self) -> Option<String> {
        self.card(&[]).into_iter().find(|line| line.starts_with("NPC ") || line.starts_with("market sold "))
    }

    fn section(&self, title: &str) -> &[Json] {
        list(&self.0, "web_panel").iter().find(|part| text(part, "title").starts_with(title)).map_or(&[], |section| list(section, "parts"))
    }

    /// The page's lines of the item under the mouse.
    fn under(&self) -> Vec<String> {
        self.section("Under the mouse").iter().map(|row| text(&list(row, "pieces")[0], "text").to_owned()).collect()
    }

    /// The table of the open shop: its columns, and each row's cells as they are written.
    fn table(&self, title: &str) -> (Vec<String>, Vec<Vec<String>>) {
        let table = self.section(title).iter().find(|part| text(part, "type") == "table").unwrap();
        let cells = |row: &Json| list(row, "cells").iter().map(Json::written_in_letters).collect();
        (list(table, "columns").iter().map(|name| name.text().unwrap().to_owned()).collect(), list(table, "rows").iter().map(cells).collect())
    }

    /// All that is written on the game and on the page.
    fn says(&self, words: &str) -> bool {
        self.0.written_in_letters().contains(words)
    }
}

const CAP: &str = "Brown Skullcap";

#[test]
fn a_row_shows_the_npc_price_while_the_shop_is_stocked_and_once_it_is_open() {
    let mut labels = Vec::new();
    for open in [Some(false), Some(true)] {
        let mut evening = Evening::new(&format!("stocked-{open:?}"), &[("Orange Mushroom Cap", 1190)], &[("Orange Mushroom Cap", 1300)]);
        let drawn = evening.after_a_moment(&Shop { open, ..shop(&[item("Orange Mushroom Cap", 1050)]) }, Mouse::Nowhere);
        assert_eq!(drawn.beside(0), ["-12%", "1,050", "NPC 8", "market sold 1,190, listed 1,300"]);
        assert!(drawn.card(&[]).iter().any(|line| line.starts_with("Your shop")));
        labels.push(drawn.shapes(&[]));
    }
    assert_eq!(labels[0], labels[1]);
}

#[test]
fn a_bundle_says_each_and_throwing_stars_a_plus() {
    let mut evening = Evening::new("each", &[], &[]);
    let stars = |per_bundle| Item { category: "Use", id: Some(2_070_003), per_bundle, ..item("Kumbi Throwing Stars", 150_000) };
    let drawn = evening.after_a_moment(&shop(&[Item { per_bundle: 100, ..item("Orange Mushroom Cap", 5000) }, stars(1), stars(700)]), Mouse::Nowhere);
    assert!(drawn.beside(0).contains(&"NPC 8 each".to_owned()), "{:?}", drawn.beside(0));
    for row in [1, 2] {
        assert!(drawn.beside(row).contains(&"NPC 1,500+".to_owned()), "{:?}", drawn.beside(row));
    }
    let (columns, rows) = drawn.table("Your shop");
    assert_eq!(columns, ["Item", "Deal", "Recorded", "NPC", "Market, sold", "Market, listed"]);
    assert_eq!([&rows[0][3], &rows[1][3]], [r#"{"text": "8"}"#, r#"{"text": "1,500+"}"#]);
    assert!(drawn.says("NPC: what an NPC shop pays you for one. “+”: more with each star in the stack."));
}

#[test]
fn nothing_is_shown_where_the_price_is_not_known() {
    let mut evening = Evening::new("unknown", &[], &[]);
    let rows = ["Arrows for Bows", "Leaf", "Blue Moon", "Wares That No Table Has", "Red Potion"].map(|name| item(name, 1050));
    let drawn = evening.after_a_moment(&shop(&rows), Mouse::Nowhere);
    let has = |row| drawn.beside(row).iter().any(|text| text.contains("NPC"));
    assert_eq!([0, 1, 2, 3, 4].map(has), [false, false, false, false, true]);
    assert!((0..4).all(|row| !drawn.beside(row).is_empty()));
    let (_, cells) = drawn.table("Your shop");
    assert!(cells[..4].iter().all(|row| row[3] == "\"–\""), "{cells:?}");
    assert!(drawn.says("NPC: what an NPC shop pays you for one.") && !drawn.says("more with each star"));
}

#[test]
fn equipment_shows_it_unchecked_and_scrolled_alike() {
    let mut evening = Evening::new("scrolled", &[], &[]);
    let mine = shop(&[Item { category: "Equip", ..item(CAP, 1050) }]);
    let drawn = evening.after_a_moment(&mine, Mouse::Nowhere);
    assert!(drawn.beside(0).contains(&"hover to check".to_owned()) && drawn.beside(0).contains(&"NPC 300".to_owned()), "{:?}", drawn.beside(0));
    for after in [1.5, 2.0, 2.5] {
        evening.see(after, Some(&mine), Mouse::OnScrolled(CAP));
    }
    let drawn = evening.see(3.0, Some(&mine), Mouse::OnScrolled(CAP));
    assert!(drawn.beside(0).iter().any(|text| text.contains("6 left")) && drawn.beside(0).contains(&"NPC 300".to_owned()), "{:?}", drawn.beside(0));
    assert_eq!(drawn.under()[0], "Brown Skullcap (+1): NPC 300");
}

#[test]
fn a_sold_row_and_every_other_shop_show_none() {
    let mut evening = Evening::new("others", &[], &[]);
    let rows = [Item { sold: true, ..item(CAP, 1050) }, item(CAP, 1050)];
    let drawn = evening.after_a_moment(&shop(&rows), Mouse::Nowhere);
    assert!(!drawn.beside(0).is_empty() && !drawn.beside(0).iter().any(|text| text.contains("NPC")));
    assert!(drawn.beside(1).contains(&"NPC 300".to_owned()));
    let (_, cells) = drawn.table("Your shop");
    assert_eq!([&cells[0][3], &cells[1][3]], ["\"–\"", r#"{"text": "300"}"#]);
    for (number, seller) in [Some(OTHER), None].into_iter().enumerate() {
        let mut evening = Evening::new(&format!("others-{number}"), &[], &[]);
        let drawn = evening.after_a_moment(&Shop { seller, open: None, ..shop(&rows) }, Mouse::On(CAP));
        assert!(!drawn.beside(1).is_empty() && !drawn.says("NPC"), "{seller:?}");
    }
}

#[test]
fn it_is_hidden_with_the_values() {
    let mut evening = Evening::new("hidden", &[], &[]);
    let drawn = evening.after_a_moment(&shop(&[item(CAP, 1050)]), Mouse::On("Orange Mushroom Cap"));
    let shown = |hidden: &[&str]| drawn.shapes(hidden).iter().any(|(_, _, text, _)| text.contains("NPC")) || drawn.card(hidden).iter().any(|line| line.contains("NPC"));
    assert!(shown(&[]) && shown(&["deals", "own_prices", "checks"]));
    assert!(!shown(&["values"]));
}

#[test]
fn the_sign_for_too_few_sales_stays_where_the_npc_price_has_no_room() {
    let stars = Item { category: "Use", id: Some(2_070_007), ..item("Hwabi Throwing Stars", 1050) };
    let mut evening = Evening::new("sign", &[], &[]);
    let drawn = evening.after_a_moment(&shop(&[stars]), Mouse::Nowhere);
    let mut at_one = drawn.beside(0);
    at_one.sort();
    assert_eq!(at_one, ["-", "1,050, market -", "NPC 25,000+"]);
    evening.text_size = 1.4;
    assert_eq!(evening.see(1.5, Some(&shop(&[stars])), Mouse::Nowhere).beside(0), ["-", "1,050, market -"]);
}

#[test]
fn an_item_in_the_inventory_gives_a_line_on_the_card_and_on_the_page() {
    let mut evening = Evening::new("inventory", &[("Orange Mushroom Cap", 300)], &[("Orange Mushroom Cap", 350)]);
    let drawn = evening.after_a_moment(&Shop { open: Some(false), ..shop(&[item(CAP, 1050)]) }, Mouse::On("Orange Mushroom Cap"));
    assert_eq!(drawn.hovered().unwrap(), "NPC 8, market sold 300, listed 350");
    assert_eq!(drawn.under()[0], "Orange Mushroom Cap: NPC 8, market sold 300, listed 350");
    assert_eq!(drawn.under().len(), 4);
}

#[test]
fn equipment_that_takes_scrolls_gives_its_npc_price_alone_and_an_item_without_either_no_line() {
    let mut evening = Evening::new("equipment", &[(CAP, 5000)], &[(CAP, 6000)]);
    let mine = shop(&[item("Orange Mushroom Cap", 1050)]);
    assert_eq!(evening.after_a_moment(&mine, Mouse::On(CAP)).hovered().unwrap(), "NPC 300");
    evening.see(1.5, Some(&mine), Mouse::On("Arrows for Bows"));
    let drawn = evening.see(2.0, Some(&mine), Mouse::On("Arrows for Bows"));
    assert_eq!((drawn.hovered(), drawn.under()[0].as_str()), (None, "Arrows for Bows"));
}

#[test]
fn one_misread_picture_shows_no_other_item_s_price() {
    let mut evening = Evening::new("misread", &[], &[]);
    let mine = shop(&[item(CAP, 1050)]);
    let (right, wrong) = ("Orange Mushroom Cap", "Red Potion");
    // One picture says nothing yet, and after a misread one two have to agree again
    for (number, (name, line)) in
        [(right, None), (right, Some("NPC 8")), (wrong, None), (right, None), (right, Some("NPC 8")), (wrong, None), (wrong, Some("NPC 5"))].into_iter().enumerate()
    {
        let drawn = evening.see(number as f64 / 2.0, Some(&mine), Mouse::On(name));
        assert_eq!(drawn.hovered().as_deref(), line, "picture {number}");
        assert_eq!(drawn.under()[0], line.map_or_else(|| name.to_owned(), |line| format!("{name}: {line}")), "picture {number}");
    }
    // Also where the box goes right after the misread one
    evening.see(3.5, Some(&mine), Mouse::On(right));
    assert_eq!(evening.see(4.0, Some(&mine), Mouse::Nowhere).hovered(), None);
}

#[test]
fn the_line_goes_two_seconds_after_the_description() {
    let mut evening = Evening::new("goes", &[], &[]);
    let mine = shop(&[item(CAP, 1050)]);
    evening.after_a_moment(&mine, Mouse::On("Orange Mushroom Cap"));
    for (after, stays) in [(1.5, true), (2.5, true), (3.4, true), (3.5, false), (4.0, false)] {
        let drawn = evening.see(after, Some(&mine), Mouse::Nowhere);
        assert_eq!(drawn.hovered().is_some(), stays, "after {after}");
        assert_eq!(drawn.under().iter().any(|line| line.contains("NPC")), stays, "after {after}");
    }
}

#[test]
fn a_description_that_did_not_read_brings_back_no_earlier_item() {
    let mut evening = Evening::new("again", &[], &[]);
    let mine = shop(&[item(CAP, 1050)]);
    evening.after_a_moment(&mine, Mouse::On("Orange Mushroom Cap"));
    for (after, mouse) in [(1.5, Mouse::Unread), (2.0, Mouse::Unread), (2.5, Mouse::Nowhere), (3.0, Mouse::Nowhere)] {
        let drawn = evening.see(after, Some(&mine), mouse);
        assert!(drawn.hovered().is_none() && !drawn.under().iter().any(|line| line.contains("NPC")), "after {after}");
    }
    evening.see(3.5, Some(&mine), Mouse::On("Orange Mushroom Cap"));
    assert_eq!(evening.see(4.0, Some(&mine), Mouse::On("Orange Mushroom Cap")).hovered().unwrap(), "NPC 8");
}

#[test]
fn the_line_goes_when_the_own_shop_is_left() {
    let mut evening = Evening::new("left", &[], &[]);
    let drawn = evening.after_a_moment(&shop(&[item(CAP, 1050)]), Mouse::On("Orange Mushroom Cap"));
    assert!(drawn.hovered().is_some() && drawn.under()[0].contains("NPC 8"));
    let drawn = evening.see(1.1, None, Mouse::Nowhere);
    assert!(drawn.hovered().is_none() && !drawn.under().iter().any(|line| line.contains("NPC")));
}

#[test]
fn the_line_goes_when_another_shop_opens() {
    let mut evening = Evening::new("another", &[], &[]);
    let drawn = evening.after_a_moment(&shop(&[item(CAP, 1050)]), Mouse::On("Orange Mushroom Cap"));
    assert!(drawn.hovered().is_some() && drawn.under()[0].contains("NPC 8"));
    let other = Shop { seller: Some(OTHER), title: "Other wares", open: None, ..shop(&[item("Red Potion", 90)]) };
    let drawn = evening.see(1.1, Some(&other), Mouse::Nowhere);
    assert!(!drawn.says("NPC"));
}

#[test]
fn only_the_own_shop_has_the_column() {
    let mine = Evening::new("column-own", &[], &[]).after_a_moment(&shop(&[item(CAP, 1050)]), Mouse::Nowhere);
    assert_eq!(mine.table("Your shop").0.join(" "), "Item Deal Recorded NPC Market, sold Market, listed");
    let mut evening = Evening::new("column", &[], &[]);
    let other = Shop { seller: Some(OTHER), open: None, ..shop(&[item(CAP, 1050)]) };
    let (columns, rows) = evening.after_a_moment(&other, Mouse::Nowhere).table("Seller D");
    assert_eq!((columns.join(" "), rows[0].len()), ("Item Deal Recorded Market value".to_owned(), 4));
}
