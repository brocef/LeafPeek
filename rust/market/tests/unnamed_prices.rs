//! What shops whose seller did not read do to an item's prices: each is one shop by its title, and gives way to a seller with that title.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod folder;
mod records;

use folder::Chance;
use leafpeek_market::prices::{self, InFull, MarketValue, What};
use leafpeek_market::rows::Sale;
use leafpeek_market::shops::LeftOut;
use leafpeek_market::store::Store;
use records::{ME, NOW, look, looked, store, visit, visited};

const HOUR: f64 = 3600.0;

/// A value's price and the shops behind it.
type Told = Option<(f64, String)>;

fn told(value: Option<MarketValue>) -> Told {
    value.map(|value| (value.price, value.how))
}

fn of_shops(price: f64, what: What, shops: usize) -> Told {
    let words = if what == What::Sold { "sold in" } else { "listed by" };
    Some((price, format!("{words} {shops} shops")))
}

/// Opal's sold and listed value beside this shop, in a world.
fn values_in(store: &Store, leave_out: &LeftOut, world: Option<&str>) -> (Told, Told) {
    let found = prices::values(store, "Opal", NOW, leave_out, 7, world).unwrap();
    (told(found.sold), told(found.listed))
}

fn values(store: &Store) -> (Told, Told) {
    values_in(store, &LeftOut::default(), None)
}

fn listed(store: &Store) -> Told {
    values(store).1
}

fn sold(store: &Store) -> Told {
    values(store).0
}

fn item(store: &Store) -> InFull {
    prices::item(store, "Opal", NOW, None).unwrap()
}

fn opal(price: i64) -> [records::Priced<'static>; 1] {
    [("Opal", price, false)]
}

fn sold_opal(price: i64) -> [records::Priced<'static>; 1] {
    [("Opal", price, true)]
}

fn beside(seller: Option<&str>, title: Option<&str>) -> LeftOut {
    LeftOut::of(seller, title)
}

/// The player's own shop, seen so long ago.
fn own_shop(store: &Store, title: &str, ago: f64, rows: &[records::Priced]) {
    store.write(&mut visit(ME, title, ago, rows), true, Vec::new(), &Default::default()).unwrap();
}

/// A visit in which so many were noticed as sold for this.
fn noticed(store: &Store, seller: &str, title: &str, ago: f64, each: f64) {
    let sale = Sale { name: "Opal".into(), id: None, category: "Etc".into(), each, items: 1, time: Some(NOW - ago) };
    store.write(&mut visit(seller, title, ago, &[("Topaz", 1, false)]), true, vec![sale], &Default::default()).unwrap();
}

#[test]
fn three_shops_without_a_name_give_both_values() {
    let store = store();
    for (title, price) in [("One", 90), ("Two", 100), ("Three", 110)] {
        looked(&store, title, 60.0, &opal(price));
    }
    assert_eq!(values(&store), (None, of_shops(100.0, What::Listed, 3)));
    let store = records::store();
    for (title, price) in [("One", 90), ("Two", 100), ("Three", 110)] {
        looked(&store, title, 60.0, &sold_opal(price));
    }
    assert_eq!(values(&store), (of_shops(100.0, What::Sold, 3), None));
}

#[test]
fn shops_with_titles_of_their_own_are_not_joined_by_their_price() {
    let store = store();
    for number in 0..9 {
        looked(&store, &format!("Shop {number}"), 60.0, &opal(100));
        if number == 2 {
            assert_eq!(listed(&store), of_shops(100.0, What::Listed, 3));
        }
    }
    looked(&store, "Dear", 60.0, &opal(1000));
    looked(&store, "Joke", 60.0, &opal(10_000));
    assert_eq!(listed(&store), of_shops(100.0, What::Listed, 10)); // the joke is left out
}

#[test]
fn looks_with_one_title_are_one_shop_with_its_newest_price() {
    let store = store();
    for (ago, price) in [(3.0 * HOUR, 500), (HOUR, 100), (2.0 * HOUR, 400)] {
        looked(&store, "One", ago, &opal(price));
    }
    assert_eq!(listed(&store), None);
    looked(&store, "Two", HOUR, &opal(110));
    looked(&store, "Three", HOUR, &opal(120));
    assert_eq!(listed(&store), of_shops(110.0, What::Listed, 3));
    assert_eq!((item(&store).summary.lowest_listed, item(&store).listings.len()), (Some(100.0), 3));
    // The same with what was sold: the middle of the shop's different prices
    let store = records::store();
    for (title, price) in [("One", 100), ("One", 300), ("One", 300), ("Two", 210), ("Three", 220)] {
        looked(&store, title, HOUR, &sold_opal(price));
    }
    assert_eq!(sold(&store), of_shops(210.0, What::Sold, 3));
}

#[test]
fn a_seller_with_that_title_takes_the_looks_away_whichever_was_first() {
    for (named, unnamed) in [(HOUR, 2.0 * HOUR), (2.0 * HOUR, HOUR)] {
        let store = store();
        visited(&store, "Seller A", "One", named, &opal(100));
        looked(&store, "One", unnamed, &opal(500));
        visited(&store, "Seller B", "Two", HOUR, &opal(110));
        assert_eq!(listed(&store), None);
        visited(&store, "Seller C", "Three", HOUR, &opal(120));
        assert_eq!(listed(&store), of_shops(110.0, What::Listed, 3));
        assert_eq!((item(&store).listings.len(), item(&store).summary.seen_listed, item(&store).history.listed.len()), (3, 3, 3));
    }
}

/// A visit without the item says nothing of what the shop asks for it.
#[test]
fn a_seller_without_the_item_takes_no_look_away() {
    let store = store();
    visited(&store, "Seller A", "One", HOUR, &[("Topaz", 5, false)]);
    for title in ["One", "Two", "Three"] {
        looked(&store, title, HOUR, &opal(100));
    }
    assert_eq!(listed(&store), of_shops(100.0, What::Listed, 3));
}

/// The look came first, then the name, and the shop has sold out: it does not come back with what it asked before.
#[test]
fn a_seller_who_sold_out_asks_nothing_through_an_older_look() {
    let store = store();
    looked(&store, "One", 2.0 * HOUR, &opal(100));
    visited(&store, "Seller A", "One", HOUR, &sold_opal(100));
    for title in ["Two", "Three"] {
        looked(&store, title, HOUR, &opal(110));
    }
    assert_eq!(listed(&store), None);
}

#[test]
fn a_seller_who_only_offers_the_item_leaves_what_was_sold() {
    let store = store();
    visited(&store, "Seller A", "One", HOUR, &opal(100));
    looked(&store, "One", 2.0 * HOUR, &[("Opal", 100, false), ("Opal", 90, true)]);
    for (title, price) in [("Two", 100), ("Three", 110)] {
        looked(&store, title, HOUR, &sold_opal(price));
    }
    assert_eq!(sold(&store), of_shops(100.0, What::Sold, 3));
    let found = item(&store);
    assert_eq!((found.summary.seen_sold, found.history.sold.len(), found.summary.average_sold), (3, 3, Some(100.0)));
    assert_eq!((found.summary.seen_listed, found.listings.len()), (1, 1)); // the seller's own alone
}

/// Something of the seller was sold under one title, and a look has another of theirs, under which they only offered the item.
#[test]
fn a_seller_of_whom_something_was_sold_takes_looks_away_by_each_title() {
    let two_others = |store: &Store| {
        for title in ["Three", "Four"] {
            looked(store, title, HOUR, &sold_opal(110));
        }
    };
    let store = store();
    visited(&store, "Seller A", "One", 3.0 * HOUR, &sold_opal(100));
    visited(&store, "Seller A", "Two", 2.0 * HOUR, &opal(100));
    looked(&store, "Two", HOUR, &sold_opal(500));
    two_others(&store);
    assert_eq!(sold(&store), of_shops(110.0, What::Sold, 3));
    assert_eq!(item(&store).summary.seen_sold, 3);
    // A sale that was noticed between two visits counts as well as a sold row
    let store = records::store();
    noticed(&store, "Seller A", "One", 3.0 * HOUR, 100.0);
    visited(&store, "Seller A", "Two", 2.0 * HOUR, &opal(100));
    looked(&store, "Two", HOUR, &sold_opal(100));
    two_others(&store);
    assert_eq!((sold(&store), item(&store).summary.seen_sold), (of_shops(110.0, What::Sold, 3), 3));
}

#[test]
fn a_title_of_two_sellers_gives_way_to_both() {
    let store = store();
    visited(&store, "Seller A", "Shop", HOUR, &opal(100));
    visited(&store, "Seller B", "Shop", HOUR, &opal(110));
    looked(&store, "Shop", 60.0, &opal(900));
    assert_eq!(listed(&store), None);
    looked(&store, "Another", 60.0, &opal(120));
    assert_eq!(listed(&store), of_shops(110.0, What::Listed, 3));
}

/// Beside its own rows the shop's prices do not count, though the look of it does elsewhere.
#[test]
fn the_open_shop_is_left_out_as_its_seller_and_as_its_title() {
    let store = store();
    visited(&store, "Seller A", "One", HOUR, &opal(100));
    looked(&store, "One", 2.0 * HOUR, &sold_opal(90));
    for title in ["Two", "Three"] {
        looked(&store, title, HOUR, &sold_opal(100));
    }
    assert_eq!(sold(&store), of_shops(100.0, What::Sold, 3));
    let beside_it = |leave_out: LeftOut| values_in(&store, &leave_out, None).0;
    assert_eq!(beside_it(beside(Some("Seller A"), Some("One"))), None);
    assert_eq!(beside_it(beside(None, Some("One"))), None);
    looked(&store, "Four", HOUR, &sold_opal(110));
    assert_eq!(beside_it(beside(Some("Seller A"), Some("One"))), of_shops(100.0, What::Sold, 3));
}

/// Dropped before it is left out: else the look would stand for the seller who was just taken out.
#[test]
fn a_look_gives_way_to_a_seller_who_is_left_out() {
    let store = store();
    visited(&store, "Seller A", "One", HOUR, &opal(100));
    looked(&store, "One", 60.0, &opal(100));
    for title in ["Two", "Three"] {
        looked(&store, title, HOUR, &opal(110));
    }
    // The title of the open shop did not read, so that the seller alone is known
    assert_eq!(values_in(&store, &beside(Some("Seller A"), None), None).1, None);
    assert_eq!(prices::low(&store, "Opal", NOW, &beside(Some("Seller A"), None), 7, None).unwrap(), None);
}

#[test]
fn a_seller_called_like_a_title_is_another_shop() {
    let store = store();
    visited(&store, "One", "Wares", HOUR, &opal(100));
    looked(&store, "One", HOUR, &opal(110));
    looked(&store, "Two", HOUR, &opal(120));
    assert_eq!(listed(&store), of_shops(110.0, What::Listed, 3));
    looked(&store, "Three", HOUR, &opal(130));
    let without = |leave_out: LeftOut| values_in(&store, &leave_out, None).1;
    assert_eq!(without(beside(Some("One"), None)), of_shops(120.0, What::Listed, 3));
    assert_eq!(without(beside(None, Some("One"))), of_shops(120.0, What::Listed, 3));
    assert_eq!(without(beside(Some("One"), Some("One"))), None);
}

#[test]
fn the_own_shop_takes_no_look_away() {
    let store = store();
    for (title, price) in [("One", 100), ("Two", 110), ("Three", 120)] {
        looked(&store, title, HOUR, &[("Opal", price, false), ("Opal", price, true)]);
    }
    own_shop(&store, "One", 60.0, &[("Opal", 100, false), ("Opal", 100, true)]);
    let beside_own = values_in(&store, &beside(Some(ME), None), None);
    assert_eq!(beside_own, (of_shops(110.0, What::Sold, 3), of_shops(110.0, What::Listed, 3)));
    // Its own count elsewhere as they do today
    assert_eq!(values(&store), (of_shops(105.0, What::Sold, 4), of_shops(105.0, What::Listed, 4)));
}

#[test]
fn a_look_counts_in_its_world_and_without_one_in_each() {
    let store = store();
    for (title, world) in [("One", Some("Windia")), ("Two", Some("Windia")), ("Three", Some("Bera")), ("Four", None)] {
        let mut one = look(title, HOUR, &opal(100));
        one.server = world.map(str::to_owned);
        store.write_look(&mut one).unwrap();
    }
    let within = |world: Option<&str>| values_in(&store, &LeftOut::default(), world).1;
    assert_eq!((within(Some("Windia")), within(Some("Bera")), within(None)), (of_shops(100.0, What::Listed, 3), None, of_shops(100.0, What::Listed, 4)));
    // A seller of the other world with that title takes none away here
    let mut other = visit("Seller A", "One", HOUR, &opal(900));
    other.server = Some("Bera".into());
    store.write(&mut other, true, Vec::new(), &Default::default()).unwrap();
    assert_eq!((within(Some("Windia")), within(Some("Bera"))), (of_shops(100.0, What::Listed, 3), of_shops(100.0, What::Listed, 3)));
}

#[test]
fn seen_sold_counts_a_shop_s_row_once_however_often_it_was_looked_at() {
    let store = store();
    for ago in [3.0, 2.0, 1.0] {
        looked(&store, "One", ago * HOUR, &[("Opal", 100, true), ("Opal", 100, true), ("Opal", 100, false)]);
    }
    let summary = item(&store).summary;
    assert_eq!((summary.seen_sold, summary.seen_listed), (2, 1));
}

/// Shops with prices that stay, looked at with and without the name, the whole list each time: every number is that of the evening with all names read.
#[test]
fn covered_names_change_no_value_of_shops_whose_prices_stay() {
    const ITEMS: [&str; 3] = ["Opal", "Garnet", "Topaz"];
    let (mut chance, mut told_of) = (Chance(7), [0, 0]);
    for round in 0..150 {
        let (named, covered) = (store(), store());
        let shops = 2 + chance.below(7);
        for shop in 0..shops {
            let (seller, title) = (format!("Seller {shop}"), format!("Title {shop}"));
            let mut rows = Vec::new();
            for _ in 0..=chance.below(5) {
                rows.push((ITEMS[chance.below(3)], [90, 100, 110, 120, 5000][chance.below(5)], chance.below(3) == 0));
            }
            for _ in 0..=chance.below(5) {
                let ago = 60.0 * chance.below(9000) as f64;
                visited(&named, &seller, &title, ago, &rows);
                if chance.below(2) == 0 {
                    visited(&covered, &seller, &title, ago, &rows);
                } else {
                    looked(&covered, &title, ago, &rows);
                }
            }
        }
        for name in ITEMS {
            for open in 0..=shops {
                let leave_out = if open == shops { LeftOut::default() } else { beside(Some(&format!("Seller {open}")), Some(&format!("Title {open}"))) };
                let found = [&named, &covered].map(|store| {
                    let values = prices::values(store, name, NOW, &leave_out, 7, None).unwrap();
                    let low = prices::low(store, name, NOW, &leave_out, 7, None).unwrap();
                    (told(values.sold), told(values.listed), told(low))
                });
                assert_eq!(found[0], found[1], "round {round}, {name}, beside shop {open} of {shops}");
                told_of[0] += usize::from(found[0].0.is_some());
                told_of[1] += usize::from(found[0].1.is_some());
            }
            let full = [&named, &covered].map(|store| {
                let summary = prices::item(store, name, NOW, None).unwrap().summary;
                (summary.seen_sold, summary.seen_listed, summary.average_sold, summary.average_listed, summary.lowest_listed, summary.highest_listed)
            });
            assert_eq!(full[0], full[1], "round {round}, {name}");
        }
    }
    assert!(told_of.iter().all(|times| *times > 100), "{told_of:?}"); // that there was something to compare
}
