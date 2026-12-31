//! A made-up shop that is shown to the plugin picture by picture, and the drawings that come back, read as text.
#![allow(clippy::unwrap_used, clippy::indexing_slicing, dead_code)]

use std::cell::Cell;
use std::rc::Rc;
use std::sync::Arc;

use crate::folder::Folder;
use files::Disk;
use leafpeek_market::analyzer::Analyzer;
use leafpeek_market::rows::Row;
use leafpeek_market::store::{Outside, Store, USUAL_WAIT};
use leafpeek_market::visit::Visit;
use plugin::{Around, Runner};
use types::{Json, Object};

pub const START: f64 = 1_700_000_000.0;
pub const ME: &str = "Hero A";
pub const OTHER: &str = "Seller D";
pub const SHOP: Area = (100, 50, 512, 400);
pub type Area = (i64, i64, i64, i64);

/// An item for sale, or sold.
#[derive(Clone, Copy)]
pub struct Item {
    pub name: &'static str,
    pub category: &'static str,
    pub id: Option<i64>,
    pub price: i64,
    pub per_bundle: i64,
    pub sold: bool,
}

pub fn item(name: &'static str, price: i64) -> Item {
    Item { name, category: "Etc", id: None, price, per_bundle: 1, sold: false }
}

/// A shop in sight.
#[derive(Clone)]
pub struct Shop {
    pub seller: Option<&'static str>,
    pub title: &'static str,
    pub rows: Vec<Item>,
    /// Whether the button "Open Store" is gone; None where it does not read.
    pub open: Option<bool>,
}

pub fn shop(rows: &[Item]) -> Shop {
    Shop { seller: Some(ME), title: "Made-up wares", rows: rows.to_vec(), open: Some(true) }
}

/// What a picture shows of the item under the mouse.
#[derive(Clone, Copy)]
pub enum Mouse {
    /// No description is open.
    Nowhere,
    On(&'static str),
    /// On the first row of the shop, a piece of this name that took one scroll.
    OnScrolled(&'static str),
    /// A description of which nothing reads.
    Unread,
}

pub struct Evening {
    pub runner: Runner<Analyzer>,
    pub clock: Rc<Cell<f64>>,
    pub text_size: f64,
    pub _folder: Folder,
}

/// One drawing, read as text.
pub struct Drawing(pub Json);

impl Evening {
    /// `sold` and `listed`: the items that other shops sold and list, at these prices.
    pub fn new(test: &str, sold: &[(&str, i64)], listed: &[(&str, i64)]) -> Self {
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
    pub fn see(&mut self, after: f64, shop: Option<&Shop>, mouse: Mouse) -> Drawing {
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
    pub fn after_a_moment(&mut self, shop: &Shop, mouse: Mouse) -> Drawing {
        self.see(0.0, Some(shop), mouse);
        self.see(0.5, Some(shop), mouse);
        self.see(1.0, Some(shop), mouse)
    }
}

impl Shop {
    pub fn value(&self) -> Json {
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

pub fn list<'a>(of: &'a Json, name: &str) -> &'a [Json] {
    of.get(name).and_then(Json::list).unwrap_or_default()
}

pub fn text<'a>(of: &'a Json, name: &str) -> &'a str {
    of.get(name).and_then(Json::text).unwrap_or_default()
}

impl Drawing {
    /// Whether it is drawn while all groups are shown but these.
    pub fn stays(entry: &Json, hidden: &[&str]) -> bool {
        let when = entry.get("when").and_then(Json::object);
        when.is_none_or(|when| when.iter().all(|(group, on)| on.truth() == Some(!hidden.contains(&group))))
    }

    /// The labels, each with its place, that stay while these groups are hidden.
    pub fn shapes(&self, hidden: &[&str]) -> Vec<(f64, f64, String, String)> {
        let of = |shape: &Json, name: &str| shape.get(name).and_then(Json::number).unwrap();
        let one = |shape: &Json| (of(shape, "y"), of(shape, "x"), text(shape, "text").to_owned(), text(shape, "colour").to_owned());
        list(&self.0, "shapes").iter().filter(|shape| Self::stays(shape, hidden)).map(one).collect()
    }

    /// The labels beside the row at this place, from the top and the left.
    pub fn beside(&self, row: usize) -> Vec<String> {
        let middle = 50.0 + 156.0 + 40.0 * row as f64 + 18.0;
        let mut found = self.shapes(&[]);
        found.retain(|(y, ..)| (y - middle + 7.0).abs() < 20.0);
        found.sort_by(|one, other| one.0.total_cmp(&other.0).then(one.1.total_cmp(&other.1)));
        found.into_iter().map(|(_, _, text, _)| text).collect()
    }

    /// The lines of the card on the game that stay while these groups are hidden.
    pub fn card(&self, hidden: &[&str]) -> Vec<String> {
        let line = |row: &Json| list(row, "parts").iter().map(|part| text(part, "text")).collect();
        list(&self.0, "panel").iter().filter(|row| Self::stays(row, hidden)).map(line).collect()
    }

    /// The card's line of the item under the mouse.
    pub fn hovered(&self) -> Option<String> {
        self.card(&[]).into_iter().find(|line| line.starts_with("NPC ") || line.starts_with("market sold "))
    }

    pub fn section(&self, title: &str) -> &[Json] {
        list(&self.0, "web_panel").iter().find(|part| text(part, "title").starts_with(title)).map_or(&[], |section| list(section, "parts"))
    }

    /// The page's lines of the item under the mouse.
    pub fn under(&self) -> Vec<String> {
        self.section("Under the mouse").iter().map(|row| text(&list(row, "pieces")[0], "text").to_owned()).collect()
    }

    /// The table of the open shop: its columns, and each row's cells as they are written.
    pub fn table(&self, title: &str) -> (Vec<String>, Vec<Vec<String>>) {
        let table = self.section(title).iter().find(|part| text(part, "type") == "table").unwrap();
        let cells = |row: &Json| list(row, "cells").iter().map(Json::written_in_letters).collect();
        (list(table, "columns").iter().map(|name| name.text().unwrap().to_owned()).collect(), list(table, "rows").iter().map(cells).collect())
    }

    /// All that is written on the game and on the page.
    pub fn says(&self, words: &str) -> bool {
        self.0.written_in_letters().contains(words)
    }
}
