//! Which prices make an item's values: 3 shops that are left after the leaving out, and never a price for a shop's spot. The shops are made up, the items' names and
//! what an NPC shop pays for them are the item table's.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

mod records;

use leafpeek_market::prices::{self, InFull, Values};
use leafpeek_market::rows::Sale;
use leafpeek_market::shops::LeftOut;
use leafpeek_market::store::Store;
use records::{ME, NOW, looked, store, visit, visited};

/// An NPC pays 1 meso for it, so no price of it is known as a spot's.
const FEATHER: &str = "Flaming Feather";
/// An NPC pays 80 mesos for it.
const ORE: &str = "Silver Ore";
const SPOT: i64 = 500_000;
const WARES: &str = "Made-up wares";

fn values(store: &Store, name: &str) -> Values {
    prices::values(store, name, NOW, &LeftOut::default(), 7, None).unwrap()
}

/// The sold and the listed value where each shop sold one at its price and asks the same for another.
fn of_market(name: &str, shops: &[i64]) -> [Option<(f64, String)>; 2] {
    let store = store();
    for (number, price) in shops.iter().enumerate() {
        visited(&store, &format!("Seller {number}"), WARES, 60.0 * number as f64, &[(name, *price, true), (name, *price, false)]);
    }
    let found = values(&store, name);
    [found.sold, found.listed].map(|value| value.map(|value| (value.price, value.how)))
}

fn both(price: f64, shops: usize) -> [Option<(f64, String)>; 2] {
    [Some((price, format!("sold in {shops} shops"))), Some((price, format!("listed by {shops} shops")))]
}

#[test]
fn a_value_needs_3_shops_that_are_left_after_the_leaving_out() {
    for few in [&[400, 500_000, 9_999_999][..], &[400, 450, 500_000, 999_999, 9_999_999], &[1, 400, 450], &[100, 300, 4000], &[400, 450]] {
        assert_eq!(of_market(FEATHER, few), [None, None], "{few:?}");
    }
    assert_eq!(of_market(FEATHER, &[380, 400, 450, 500_000]), both(400.0, 3));
    assert_eq!(of_market(FEATHER, &[1, 380, 400, 450]), both(400.0, 3));
    assert_eq!(of_market(FEATHER, &[100, 400, 1000]), both(400.0, 3));
    // Exactly ten times the middle still counts, and a meso more does not
    assert_eq!(of_market(FEATHER, &[40, 400, 4000]), both(400.0, 3));
    assert_eq!(of_market(FEATHER, &[40, 400, 4001]), [None, None]);
}

#[test]
fn a_price_for_a_spot_counts_for_neither_value() {
    for none in [&[400, SPOT, 9_999_999][..], &[400, 450, SPOT, 999_999, 9_999_999], &[SPOT, 999_999, 9_999_999]] {
        assert_eq!(of_market(ORE, none), [None, None], "{none:?}");
    }
    assert_eq!(of_market(ORE, &[380, 400, 450, SPOT]), both(400.0, 3));
    assert_eq!(of_market(ORE, &[380, 400, 450, SPOT, 999_999, 9_999_999]), both(400.0, 3));
    assert_eq!(of_market(ORE, &[380, 400, 450, SPOT, SPOT, 999_999, 9_999_999, 9_999_999]), both(400.0, 3));
}

/// Two other shops that sold one for 380 and 450, and ask as much.
fn two_others() -> Store {
    let store = store();
    for (seller, price) in [("Seller B", 380), ("Seller C", 450)] {
        visited(&store, seller, WARES, 60.0, &[(ORE, price, true), (ORE, price, false)]);
    }
    store
}

fn prices_of(store: &Store) -> [Option<f64>; 2] {
    let found = values(store, ORE);
    [found.sold, found.listed].map(|value| value.map(|value| value.price))
}

#[test]
fn what_a_shop_sold_before_still_counts_and_what_it_asked_does_not_come_back() {
    // With an ordinary price both values have their third shop
    let store = two_others();
    visited(&store, "Seller A", WARES, 7200.0, &[(ORE, 400, true), (ORE, 400, false)]);
    assert_eq!(prices_of(&store), [Some(400.0), Some(400.0)]);
    // Then the shop asks for its spot, and then it has sold it
    for (ago, sold) in [(3600.0, false), (1800.0, true)] {
        visited(&store, "Seller A", WARES, ago, &[(ORE, SPOT, sold)]);
        assert_eq!(prices_of(&store), [Some(400.0), None], "{sold}");
    }
    // An ordinary price beside the spot's is one that the shop asks
    visited(&store, "Seller A", WARES, 900.0, &[(ORE, SPOT, false), (ORE, 400, false)]);
    assert_eq!(prices_of(&store), [Some(400.0), Some(400.0)]);
}

#[test]
fn a_sold_spot_takes_no_price_from_a_look_at_the_shop_without_its_name() {
    for (sold_for, value) in [(SPOT, Some(400.0)), (460, Some(450.0))] {
        let store = two_others();
        looked(&store, "A title of its own", 7200.0, &[(ORE, 400, true)]);
        visited(&store, "Seller A", "A title of its own", 60.0, &[(ORE, sold_for, true)]);
        assert_eq!(prices_of(&store)[0], value, "{sold_for}");
    }
}

/// A visit in which one was noticed to have been sold for this.
fn noticed(store: &Store, seller: &str, each: i64) {
    let sale = Sale { name: ORE.into(), id: None, category: "Etc".into(), each: each as f64, items: 1, time: None };
    store.write(&mut visit(seller, WARES, 60.0, &[("Garnet Ore", 50, false)]), true, vec![sale], &Default::default()).unwrap();
}

fn in_full(store: &Store) -> InFull {
    prices::item(store, ORE, NOW, None).unwrap()
}

#[test]
fn a_noticed_sale_of_a_spot_changes_no_figure() {
    let store = two_others();
    noticed(&store, "Seller A", 400);
    let before = in_full(&store);
    assert_eq!((before.summary.values.sold.as_ref().unwrap().price, before.summary.seen_sold, before.for_spots), (400.0, 3, 0));
    noticed(&store, "Seller D", SPOT);
    let after = in_full(&store);
    assert_eq!((&after.summary, &after.history), (&before.summary, &before.history));
    assert_eq!(after.for_spots, 1);
}

#[test]
fn an_item_in_full_has_no_figure_of_a_spot_and_says_how_many_there_were() {
    let store = two_others();
    let before = in_full(&store);
    visited(&store, "Seller A", WARES, 90.0, &[(ORE, SPOT, false), (ORE, 9_999_999, true)]);
    looked(&store, "A shop without a name", 90.0, &[(ORE, SPOT, false)]);
    let after = in_full(&store);
    assert_eq!((&after.summary, &after.history), (&before.summary, &before.history));
    assert_eq!((before.summary.lowest_listed, before.summary.highest_listed, before.summary.seen_listed), (Some(380.0), Some(450.0), 2));
    // The rows stay
    let lines: Vec<(f64, bool)> = after.listings.iter().map(|one| (one.line.row.each, one.spot)).collect();
    assert_eq!(lines, [(380.0, false), (450.0, false), (500_000.0, true), (500_000.0, true)]);
    assert_eq!((before.for_spots, after.for_spots), (0, 3));
    // Seen in two visits it is one price still
    visited(&store, "Seller A", WARES, 30.0, &[(ORE, SPOT, false)]);
    assert_eq!(in_full(&store).for_spots, 3);
}

#[test]
fn an_item_seen_only_as_a_spot_has_no_figure() {
    let store = store();
    visited(&store, "Seller A", WARES, 90.0, &[(ORE, SPOT, false)]);
    let found = in_full(&store);
    assert_eq!(found.summary, Default::default());
    assert_eq!(found.history, Default::default());
    assert_eq!((found.listings.len(), found.for_spots), (1, 1));
}

#[test]
fn a_price_against_the_sold_value_is_told_of_every_row_but_a_spot_s() {
    let store = two_others();
    visited(&store, "Seller A", WARES, 90.0, &[(ORE, 400, true), (ORE, 440, false), (ORE, SPOT, false)]);
    let against: Vec<Option<i64>> = in_full(&store).listings.iter().map(|one| one.against_sold).collect();
    assert_eq!(against, [Some(-5), Some(10), Some(13), None]);
}

/// A visit of the player's own shop.
fn mine(store: &Store, ago: f64, rows: &[records::Priced]) {
    visited(store, ME, WARES, ago, rows);
}

#[test]
fn the_last_own_price_passes_over_the_own_spot() {
    let last = |store: &Store| prices::own_last(store, ORE, None).unwrap().map(|last| (last.prices.unwrap(), last.time));
    let store = store();
    assert!(!store.own_had(ORE, None).unwrap());
    mine(&store, 3600.0, &[(ORE, SPOT, false)]);
    assert_eq!(last(&store), None);
    assert!(store.own_had(ORE, None).unwrap());
    mine(&store, 50_000.0, &[(ORE, 420, false)]);
    assert_eq!(last(&store), Some(((420.0, 420.0), NOW - 50_000.0)));
    // Beside the spot an ordinary price of the same shop counts
    mine(&store, 1800.0, &[(ORE, SPOT, true), (ORE, 430, false)]);
    assert_eq!(last(&store), Some(((430.0, 430.0), NOW - 1800.0)));
}
