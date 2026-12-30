//! Which prices make an item's values: 3 shops that are left after the leaving out, and never a price for a shop's spot. The shops are made up, the items' names and
//! what an NPC shop pays for them are the item table's.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

mod records;

use leafpeek_market::prices::{self, Values};
use leafpeek_market::shops::LeftOut;
use leafpeek_market::store::Store;
use records::{NOW, store, visited};

/// An NPC pays 1 meso for it, so no price of it is known as a spot's.
const FEATHER: &str = "Flaming Feather";

fn values(store: &Store, name: &str) -> Values {
    prices::values(store, name, NOW, &LeftOut::default(), 7, None).unwrap()
}

/// The sold and the listed value where each shop sold one at its price and asks the same for another.
fn of_market(name: &str, shops: &[i64]) -> [Option<(f64, String)>; 2] {
    let store = store();
    for (number, price) in shops.iter().enumerate() {
        visited(&store, &format!("Seller {number}"), "Made-up wares", 60.0 * number as f64, &[(name, *price, true), (name, *price, false)]);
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
