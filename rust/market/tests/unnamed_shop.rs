//! A shop whose seller does not read, through the whole plugin: what is stored of it, what is said, and that every visit and sale is as it would be without it.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod folder;
mod records;

use std::cell::Cell;
use std::collections::BTreeMap;
use std::path::Path;
use std::rc::Rc;
use std::sync::Arc;

use files::Disk;
use folder::{Chance, Folder};
use leafpeek_market::analyzer::Analyzer;
use leafpeek_market::field::Field;
use leafpeek_market::prices;
use leafpeek_market::shops::LeftOut;
use leafpeek_market::store::{Outside, Store};
use plugin::{Around, Runner};
use records::ME;
use rusqlite::Connection;
use types::Json;

const START: f64 = 1_790_000_000.0;
const ITEMS: [&str; 5] = ["Opal", "Garnet", "Topaz", "Leaf", "Zircon"];

/// An item, its price, and how many there are; none is a sold row.
type Offer = (&'static str, i64, i64);

/// A shop window in one picture.
#[derive(Debug, Clone)]
struct Window {
    title: Option<&'static str>,
    seller: Option<&'static str>,
    rows: Vec<Offer>,
    /// Which page of the list, and how many there are.
    page: (usize, usize),
    buy_item: bool,
    own_open: Option<bool>,
}

fn shop(title: &'static str, seller: Option<&'static str>, rows: &[Offer]) -> Window {
    Window { title: Some(title), seller, rows: rows.to_vec(), page: (0, 1), buy_item: true, own_open: None }
}

fn own(title: &'static str, rows: &[Offer]) -> Window {
    Window { buy_item: false, own_open: Some(true), ..shop(title, None, rows) }
}

fn text(text: Option<&str>) -> String {
    text.map_or("null".into(), |text| format!("\"{text}\""))
}

/// The host's message for a picture. `tells`: this LeafPeek reads the button "BUY ITEM"; without it nothing is kept of a shop without a name.
fn message(time: f64, window: Option<&Window>, tells: bool) -> Json {
    let known =
        format!(r#""character_name_folded": {{"value": "{ME}", "read_at": {time:?}, "visible": true}}, "server": {{"value": "Windia", "read_at": {time:?}, "visible": true}}"#);
    let (values, areas) = match window {
        None => (known, String::new()),
        Some(window) => {
            let row = |(number, (name, price, count)): (usize, &Offer)| {
                let top = 168 + 40 * number;
                let sold = *count == 0;
                format!(r#"{{"name": "{name}", "id": null, "category": "Etc", "count": {count}, "per_bundle": 1, "price": {price}, "sold": {sold}, "place": [5, {top}, 199, 36]}}"#)
            };
            let rows: Vec<String> = window.rows.iter().enumerate().map(row).collect();
            let (page, pages) = window.page;
            let own_open = window.own_open.map_or("null".into(), |open| open.to_string());
            let button = if tells { format!(r#", "buy_item": {}"#, window.buy_item) } else { String::new() };
            let value = format!(
                r#"{{"title": {}, "seller": {}, "rows": [{}], "first_row_visible": {}, "last_row_visible": {}, "scroll_position": {}, "own_open": {own_open}{button}}}"#,
                text(window.title),
                text(window.seller),
                rows.join(", "),
                page == 0,
                page + 1 == pages,
                62 * page
            );
            let area = r#""player_shop": {"x": 100, "y": 50, "width": 700, "height": 500, "reason": "", "scale": 1}"#;
            (format!(r#"{known}, "player_shop": {{"value": {value}, "read_at": {time:?}, "visible": true}}"#), area.to_owned())
        }
    };
    let text = format!(
        r#"{{"type": "state", "time": {time:?}, "values": {{{values}}}, "areas": {{{areas}}}, "scale": 1, "text_size": 1.0,
            "picture_time": {time:?}, "new_picture_time": {time:?}, "unread": []}}"#
    );
    Json::parse(&text).unwrap()
}

type Tables = BTreeMap<String, Vec<Vec<Field>>>;

/// The plugin on a store. Dropped without `close`, it is a program that was killed.
struct Played {
    runner: Runner<Analyzer>,
    store: Rc<Store>,
    clock: Rc<Cell<f64>>,
    tells: bool,
    last: Option<Json>,
}

impl Played {
    fn on(make: impl FnOnce(Outside) -> Store, tells: bool) -> Self {
        let clock = Rc::new(Cell::new(START));
        let now: Rc<dyn Fn() -> f64> = {
            let clock = Rc::clone(&clock);
            Rc::new(move || clock.get())
        };
        let store = Rc::new(make(Outside::new(Rc::clone(&now), Arc::new(Disk))));
        let mut runner = Runner::new(Analyzer::new(now), Around::for_tests());
        runner.plugin().open(Rc::clone(&store), String::new()).unwrap();
        Self { runner, store, clock, tells, last: None }
    }

    fn in_memory(tells: bool) -> Self {
        Self::on(|outside| Store::in_memory(outside).map_err(|error| format!("{error:?}")).unwrap(), tells)
    }

    /// One that never waits for a lock.
    fn on_file(path: &Path) -> Self {
        Self::on(|outside| Store::open(path, 0, outside).map_err(|error| format!("{error:?}")).unwrap(), true)
    }

    /// So many seconds after the start.
    fn see(&mut self, at: f64, window: Option<&Window>) {
        self.clock.set(START + at);
        if let Some(drawn) = self.runner.receive(&message(START + at, window, self.tells)).unwrap().pop() {
            self.last = Some(drawn);
        }
    }

    /// The same window in pictures a quarter of a second apart, up to but without the end.
    fn watch(&mut self, from: f64, to: f64, window: Option<&Window>) {
        let many = ((to - from) * 4.0).round() as i32;
        (0..many).for_each(|step| self.see(from + 0.25 * f64::from(step), window));
    }

    fn close(mut self) -> Rc<Store> {
        self.runner.plugin().close().unwrap();
        self.store
    }

    fn tables(&self) -> Tables {
        self.store.tables().unwrap()
    }

    /// The names of the rows of all looks.
    fn kept(&self) -> Vec<String> {
        let mut names: Vec<String> = self.tables()["unnamed_rows"].iter().map(|row| row[2].text().unwrap().to_owned()).collect();
        names.sort();
        names
    }
}

/// The tables that LeafPeek had before.
fn of_visits(mut tables: Tables) -> Tables {
    tables.retain(|name, _| !name.starts_with("unnamed"));
    tables
}

/// How many the noticed sales tell of.
fn sold(store: &Store, name: &str) -> i64 {
    store.sales(name, 0.0, None).unwrap().iter().filter_map(|sale| sale.items.whole()).sum()
}

fn listed_by(store: &Store) -> Option<String> {
    prices::values(store, "Opal", START + 1000.0, &LeftOut::default(), 7, None).unwrap().listed.map(|value| value.how)
}

/// The spec's example: 10 in an earlier visit, 8 in the look, and 8 when the name reads.
#[test]
fn what_sold_before_the_name_read_is_found_once() {
    let mut played = Played::in_memory(true);
    let (before, now) = ([("Opal", 100, 10)], [("Opal", 100, 8)]);
    played.watch(0.0, 5.0, Some(&shop("Wares", Some("Seller A"), &before)));
    played.watch(5.0, 400.0, None);
    played.watch(400.0, 405.0, Some(&shop("Wares", None, &now)));
    assert_eq!((played.kept().len(), sold(&played.store, "Opal")), (1, 0));
    played.watch(405.0, 410.0, Some(&shop("Wares", Some("Seller A"), &now)));
    played.watch(410.0, 415.0, None);
    assert_eq!(sold(&played.store, "Opal"), 2);
}

/// A made-up shop as it stands at some moment.
struct Shop {
    title: &'static str,
    seller: &'static str,
    rows: Vec<Offer>,
}

/// An evening: shops are looked at, names are covered and come back, and rows sell, are taken out and are put up.
fn evening(chance: &mut Chance) -> Vec<(f64, Option<Window>)> {
    const ON_A_PAGE: usize = 3;
    let offer = |chance: &mut Chance| (ITEMS[chance.below(5)], [90, 100, 110][chance.below(3)], [0, 5, 9, 20][chance.below(4)]);
    let mut shops: Vec<Shop> = [("Wares", "Seller A"), ("Wares", "Seller B"), ("Other wares", "Seller C"), ("Wares", ME)]
        .map(|(title, seller)| Shop { title, seller, rows: (0..=chance.below(6)).map(|_| offer(chance)).collect() })
        .into();
    let (mut at, mut found) = (0.0, Vec::new());
    for _ in 0..4 + chance.below(5) {
        let which = [0, 0, 0, 1, 2, 3][chance.below(6)];
        let (mut page, mut covered) = (0, chance.below(2) == 0);
        for _ in 0..3 + chance.below(9) {
            at += [0.25, 0.5, 1.0, 3.0][chance.below(4)];
            let shop = &mut shops[which];
            match chance.below(8) {
                0 | 1 => covered = !covered,
                2 | 7 => {
                    let row = chance.below(shop.rows.len() as u64);
                    shop.rows[row].2 = (shop.rows[row].2 - 1 - chance.below(5) as i64).max(0);
                }
                3 if shop.rows.len() > 1 => {
                    let row = chance.below(shop.rows.len() as u64);
                    shop.rows.remove(row);
                }
                4 => shop.rows.push(offer(chance)),
                5 | 6 => page += 1,
                _ => {}
            }
            let pages = shop.rows.len().div_ceil(ON_A_PAGE);
            page %= pages;
            let rows = shop.rows.iter().skip(page * ON_A_PAGE).take(ON_A_PAGE).copied().collect();
            let mine = shop.seller == ME;
            let window = Window {
                title: (chance.below(10) > 0).then_some(shop.title),
                seller: (!covered).then_some(shop.seller),
                rows,
                page: (page, pages),
                buy_item: !mine && chance.below(10) > 0,
                own_open: (mine && chance.below(4) > 0).then_some(true),
            };
            found.push((at, Some(window)));
        }
        // Another shop at once, after a moment, or much later
        let gone = [0.0, 1.0, 5.0, 200.0, 200.0][chance.below(5)];
        for part in 1..=4 {
            if gone > 0.0 {
                found.push((at + gone * f64::from(part) / 4.0, None));
            }
        }
        at += gone;
    }
    found
}

/// The tables after an evening, and after some seconds without a shop, so that each has ended.
fn after(pictures: &[(f64, Option<Window>)], tells: bool) -> Tables {
    let mut played = Played::in_memory(tells);
    pictures.iter().for_each(|(at, window)| played.see(*at, window.as_ref()));
    let end = pictures.last().unwrap().0;
    played.watch(end + 0.25, end + 5.0, None);
    played.tables()
}

#[test]
fn every_visit_and_sale_of_2000_evenings_is_as_without_the_looks() {
    const EVENINGS: u64 = 2000;
    let threads = std::thread::available_parallelism().map_or(1, usize::from) as u64;
    let of_thread = |thread: u64| {
        let (mut looks, mut sales) = (0, 0);
        for number in (thread..EVENINGS).step_by(threads as usize) {
            let pictures = evening(&mut Chance(number * 7919 + 1));
            let (with, without) = (after(&pictures, true), after(&pictures, false));
            assert!(without["unnamed"].is_empty());
            looks += usize::from(!with["unnamed"].is_empty());
            sales += usize::from(!with["sales"].is_empty());
            assert_eq!(of_visits(with), of_visits(without), "evening {number}");
        }
        (looks, sales)
    };
    let found: Vec<(usize, usize)> = std::thread::scope(|scope| {
        let running: Vec<_> = (0..threads).map(|thread| scope.spawn(move || of_thread(thread))).collect();
        running.into_iter().map(|one| one.join().unwrap()).collect()
    });
    let (looks, sales) = found.iter().fold((0, 0), |sum, one| (sum.0 + one.0, sum.1 + one.1));
    assert!(looks > 1000 && sales > 500, "{looks} evenings with a look, {sales} with a sale"); // that there was something to compare
}

/// Nothing tells for certain that the first shop was the seller's.
#[test]
fn the_rows_of_a_shop_without_a_name_never_go_to_the_seller_who_comes_next() {
    let mut played = Played::in_memory(true);
    played.watch(0.0, 5.0, Some(&shop("Wares", None, &[("Opal", 100, 1), ("Garnet", 5, 1)])));
    played.watch(5.0, 10.0, Some(&shop("Wares", Some("Seller A"), &[("Opal", 100, 1), ("Topaz", 7, 1)])));
    played.watch(10.0, 15.0, None);
    let mut of_visit: Vec<String> = played.store.newest_listings(10, 0).unwrap().into_iter().map(|row| row.name).collect();
    of_visit.sort();
    assert_eq!((of_visit, played.kept()), (vec!["Opal".to_owned(), "Topaz".to_owned()], vec!["Garnet".to_owned(), "Opal".to_owned()]));
}

#[test]
fn nothing_is_stored_of_the_own_shop_without_its_name() {
    let mut played = Played::in_memory(true);
    let mine = own("Wares", &[("Pearl", 100, 1)]);
    played.watch(0.0, 5.0, Some(&mine));
    played.watch(5.0, 6.0, None);
    played.watch(6.0, 9.0, Some(&shop("Wares", None, &[("Opal", 100, 1)])));
    played.watch(9.0, 15.0, Some(&Window { own_open: None, ..mine.clone() })); // its button never reads
    played.watch(15.0, 20.0, None);
    assert_eq!(played.kept(), ["Opal"]);
}

#[test]
fn what_is_said_changes_once_the_prices_are_kept() {
    let mut played = Played::in_memory(true);
    let window = shop("Wares", None, &[("Opal", 100, 1)]);
    let said = |played: &Played| played.last.as_ref().unwrap().written();
    played.watch(0.0, 2.0, Some(&window));
    let words = said(&played);
    for now in [
        "Seller's name not read, so nothing is recorded\"",
        "The seller's name is not read, so nothing is recorded.",
        "Its seller is not known: nothing is recorded, and no deal is marked",
    ] {
        assert!(words.contains(now), "{now} is missing: {words}");
    }
    played.see(2.0, Some(&window));
    let words = said(&played);
    let kept = "Seller's name not read: prices kept without it";
    assert!(kept.len() <= 47);
    for now in [
        &format!("{kept}\""),
        &format!("{kept}."),
        "Its seller is not known: prices are kept without it, and no deal is marked",
        "The seller's name is not read, so nothing is kept.",
    ] {
        assert!(words.contains(now), "{now} is missing: {words}");
    }
    assert!(!words.contains("nothing is recorded"));
    // A page of its list that never shows the button is not kept, and the mouse on the button of the page before changes nothing
    played.see(3.0, Some(&Window { buy_item: false, ..window.clone() }));
    assert!(said(&played).contains(kept));
    let next = Window { buy_item: false, ..shop("Wares", None, &[("Garnet", 100, 1)]) };
    played.watch(4.0, 20.0, Some(&next));
    let words = said(&played);
    assert!(words.contains("so nothing is recorded") && !words.contains("prices kept without it") && played.kept() == ["Opal"], "{words}");
    played.see(20.0, Some(&Window { buy_item: true, ..next }));
    assert!(said(&played).contains(kept));
    // The button was never seen: nothing is kept, and it says so
    let mut played = Played::in_memory(true);
    played.watch(0.0, 20.0, Some(&Window { buy_item: false, ..window }));
    assert!(said(&played).contains("so nothing is recorded") && played.kept().is_empty());
}

#[test]
fn the_page_says_what_a_shop_is_recorded_by_while_nothing_is() {
    let mut played = Played::in_memory(true);
    played.see(0.0, None);
    let words = played.last.as_ref().unwrap().written();
    let empty = "Nothing recorded yet. LeafPeek records every player shop you open in the game, once it has read the seller's name or the shop's title.";
    assert!(words.contains(empty), "{words}");
}

/// The rows of the shop itself, which is left out by its title as soon as it has one.
#[test]
fn a_shop_s_own_look_makes_no_value_for_its_rows() {
    let mut played = Played::in_memory(true);
    let sold_for = |price: i64| [("Opal", price, 0), ("Topaz", 5, 1)];
    for (number, title) in (0..).zip(["One", "Two", "Wares"]) {
        let from = 20.0 * f64::from(number);
        played.watch(from, from + 5.0, Some(&shop(title, None, &sold_for(100))));
        played.watch(from + 5.0, from + 20.0, None);
    }
    let offers = [("Opal", 200, 1)];
    let beside = |played: &Played| played.last.as_ref().unwrap().get("shapes").unwrap().written();
    for (from, seller) in [(100.0, None), (110.0, Some("Seller A"))] {
        played.watch(from, from + 3.0, Some(&shop("Wares", seller, &offers)));
        assert!(!beside(&played).contains("100%"), "{}", beside(&played));
        played.watch(from + 3.0, from + 10.0, None);
    }
    played.watch(200.0, 203.0, Some(&shop("Fourth", Some("Seller B"), &offers)));
    assert!(beside(&played).contains("+100%"), "{}", beside(&played));
}

/// While the title is covered too, the look goes on, and the shop is known by the title that it had.
#[test]
fn a_shop_s_own_look_makes_no_value_while_its_title_is_covered() {
    let mut played = Played::in_memory(true);
    for (from, title) in [(0.0, "One"), (20.0, "Two")] {
        played.watch(from, from + 5.0, Some(&shop(title, None, &[("Opal", 100, 0)])));
        played.watch(from + 5.0, from + 20.0, None);
    }
    let window = shop("Wares", None, &[("Opal", 100, 0), ("Opal", 200, 1)]);
    played.watch(40.0, 43.0, Some(&window));
    played.see(43.0, Some(&Window { title: None, ..window }));
    let beside = played.last.as_ref().unwrap().get("shapes").unwrap().written();
    assert!(played.kept().len() == 4 && !beside.contains("100%") && !beside.contains("sold 100"), "{beside}");
    // Another shop has the value
    played.watch(44.0, 50.0, None);
    played.watch(50.0, 53.0, Some(&shop("Fourth", None, &[("Opal", 200, 1)])));
    let beside = played.last.as_ref().unwrap().get("shapes").unwrap().written();
    assert!(beside.contains("+100%") && beside.contains("sold 100"), "{beside}");
}

/// A shop whose name is covered and comes back, beside two others, with what it asks.
fn between_names() -> Vec<(f64, Option<Window>)> {
    let mut found = Vec::new();
    let mut watch = |from: f64, to: f64, window: Option<Window>| {
        let many = ((to - from) * 2.0).round() as i32;
        found.extend((0..many).map(|step| (from + 0.5 * f64::from(step), window.clone())));
    };
    let opal = [("Opal", 100, 3)];
    watch(0.0, 4.0, Some(shop("One", None, &opal)));
    watch(4.0, 8.0, None);
    watch(8.0, 12.0, Some(shop("Two", Some("Seller B"), &opal)));
    watch(12.0, 16.0, None);
    watch(16.0, 20.0, Some(shop("Wares", None, &opal)));
    watch(20.0, 34.0, Some(shop("Wares", Some("Seller A"), &opal)));
    watch(34.0, 38.0, Some(shop("Wares", None, &opal)));
    watch(38.0, 60.0, None);
    found
}

#[test]
fn a_program_that_is_killed_between_any_two_pictures_counts_each_shop_once() {
    let pictures = between_names();
    for end in 0..=pictures.len() {
        let folder = Folder::new("unnamed-killed");
        for part in [&pictures[..end], &pictures[end..]] {
            let mut played = Played::on_file(&folder.database());
            part.iter().for_each(|(at, window)| played.see(*at, window.as_ref()));
            assert!(listed_by(&played.store).is_none_or(|how| how == "listed by 3 shops"), "killed after {end} pictures");
        }
        let store = Played::on_file(&folder.database()).store;
        // A shop that the end cut in two was seen too short for one of its halves at the worst, and never counts twice
        assert!(listed_by(&store).is_none_or(|how| how == "listed by 3 shops"), "killed after {end} pictures");
    }
}

/// What could not be written waits, also where a visit is refused in the same picture.
#[test]
fn a_database_that_another_program_holds_has_everything_once_it_is_free() {
    let pictures = between_names();
    let play = |held: Option<(usize, usize)>| {
        let folder = Folder::new("unnamed-held");
        let mut played = Played::on_file(&folder.database());
        let other = Connection::open(folder.database()).unwrap();
        for (number, (at, window)) in pictures.iter().enumerate() {
            if held.is_some_and(|(from, _)| from == number) {
                other.execute_batch("begin immediate").unwrap();
            }
            if held.is_some_and(|(_, to)| to == number) {
                other.execute_batch("rollback").unwrap();
            }
            played.see(*at, window.as_ref());
        }
        // With the times: a look and a visit are written again when they end
        let looks = |tables: &Tables| ["unnamed", "unnamed_rows", "visits", "listings"].map(|table| tables[table].clone());
        let told = (looks(&played.tables()), listed_by(&played.store));
        drop(played.close());
        told
    };
    let free = play(None);
    assert_eq!((free.0[0].len(), free.0[2].len(), free.1.as_deref()), (3, 2, Some("listed by 3 shops")));
    for from in (0..76).step_by(3) {
        for long in [1, 6, 20] {
            let to = (from + long).min(77);
            assert_eq!(play(Some((from, to))), free, "held from picture {from} to {to}");
        }
    }
}

#[test]
fn a_look_that_is_open_at_the_end_is_written() {
    let folder = Folder::new("unnamed-end");
    let mut played = Played::on_file(&folder.database());
    played.watch(0.0, 1.0, Some(&shop("Wares", None, &[("Opal", 100, 1)])));
    drop(played.close());
    assert_eq!(Played::on_file(&folder.database()).kept(), ["Opal"]);
}
