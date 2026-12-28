//! What an open NPC shop shows. Follows `ShopItem` and `Shop` in `leafpeek/builtin/shop.py`.

use serde::Serialize;

use crate::Place;
use crate::record::{Word, record};

/// One row of the shop. Two are equal wherever they stand (`place` does not count), as in Python; a book has the place all the same.
#[derive(Debug, Clone, Serialize)]
pub struct ShopItem {
    pub name: String,
    pub price: i64,
    /// None when the game shows none, as for what a shop always has.
    pub count: Option<i64>,
    /// The game's number for the item; None when several items have the name.
    pub id: Option<i64>,
    /// In the window, in pixels of the interface.
    pub place: Option<Place>,
}

record!(ShopItem { name, price, count, id, place });

impl PartialEq for ShopItem {
    fn eq(&self, other: &Self) -> bool {
        (&self.name, self.price, self.count, self.id) == (&other.name, other.price, other.count, other.id)
    }
}

impl Eq for ShopItem {}

/// The visible rows, where None is a row that could not be read. Empty rows at the end are left out.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Shop {
    pub stock: Vec<Option<ShopItem>>,
    /// What the player can sell.
    pub own: Vec<Option<ShopItem>>,
    /// "equip", "use", "setup" or "etc".
    pub own_tab: Option<Word>,
    /// The left side lists what was sold, not the stock.
    pub buy_back: Option<bool>,
    pub mesos: Option<i64>,
    /// One entry for each row of `stock`, then of `own`. For a row that could not be read: true when something certainly lies over it, false when it
    /// is certainly in plain view, None when neither is certain. None for every row that was read.
    pub covered: Vec<Option<bool>>,
}

record!(Shop { stock, own, own_tab, buy_back, mesos, covered });
