//! What a shop that a player runs shows. Follows `PlayerShopRow` and `PlayerShop` in `leafpeek/builtin/player_shop.py`.

use serde::Serialize;

use crate::Place;

/// One row of the shop. Two are equal wherever they stand (`place` does not count), as in Python; a book has the place all the same.
#[derive(Debug, Clone, Serialize)]
pub struct PlayerShopRow {
    /// Whole, even when the game shortens it.
    pub name: String,
    /// The game's number for the item; None when several items have the name.
    pub id: Option<i64>,
    pub category: Option<&'static str>,
    /// Bundles in stock; 0 when sold.
    pub count: i64,
    pub per_bundle: i64,
    /// For a bundle.
    pub price: i64,
    pub sold: bool,
    /// In the window, in pixels of the interface.
    pub place: Option<Place>,
}

impl PartialEq for PlayerShopRow {
    fn eq(&self, other: &Self) -> bool {
        (&self.name, self.id, self.category, self.count, self.per_bundle, self.price, self.sold)
            == (&other.name, other.id, other.category, other.count, other.per_bundle, other.price, other.sold)
    }
}

impl Eq for PlayerShopRow {}

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct PlayerShop {
    pub title: Option<String>,
    pub seller: Option<String>,
    /// The visible rows from top to bottom, where None is a row that could not be read. Empty rows at the end are left out.
    pub rows: Vec<Option<PlayerShopRow>>,
    /// Whether the list's first row is among the visible ones; None when that is not certain.
    pub first_row_visible: Option<bool>,
    /// The same for its last row.
    pub last_row_visible: Option<bool>,
    /// How far the scroll bar's thumb is below the top of its track, from 0 to 186; None when the bar is not read.
    pub scroll_position: Option<i64>,
    /// One entry for each row. For a row that could not be read: true when something certainly lies over it, false when it is certainly in plain
    /// view, None when neither is certain. None for every row that was read.
    pub covered: Vec<Option<bool>>,
    /// One entry for each row: true for a row that was read though something certainly lies over the end of its price.
    pub price_end_covered: Vec<bool>,
    /// One entry for each row, read or not: true where both of its lines of text are wholly in plain view, but for the pointer's hand.
    pub text_in_view: Vec<bool>,
    /// Whether the player's own shop is open, by its button "Open Store". None when the button is not known, and in another player's shop.
    pub own_open: Option<bool>,
}
