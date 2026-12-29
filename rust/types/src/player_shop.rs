//! The window of a player's shop. Follows `PlayerShopRow` and `PlayerShop` in `leafpeek/builtin/player_shop.py`.

use serde::Serialize;

use crate::Place;
use crate::record::{Word, record};

/// One row that was read. Two are equal wherever they stand (`place` does not count).
#[derive(Debug, Clone, Serialize)]
pub struct PlayerShopRow {
    /// Whole, even when the game shortens it.
    pub name: String,
    /// None when several items have the name.
    pub id: Option<i64>,
    /// "Equip", "Use", "Setup", "Etc" or "Cash".
    pub category: Option<Word>,
    /// Bundles in stock; 0 when sold.
    pub count: i64,
    pub per_bundle: i64,
    /// For a bundle.
    pub price: i64,
    pub sold: bool,
    /// In the window, in pixels of the interface.
    pub place: Option<Place>,
}

record!(PlayerShopRow { name, id, category, count, per_bundle, price, sold, place });

impl PartialEq for PlayerShopRow {
    fn eq(&self, other: &Self) -> bool {
        (&self.name, self.id, &self.category, self.count, self.per_bundle, self.price, self.sold)
            == (&other.name, other.id, &other.category, other.count, other.per_bundle, other.price, other.sold)
    }
}

impl Eq for PlayerShopRow {}

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct PlayerShop {
    pub title: Option<String>,
    pub seller: Option<String>,
    /// The visible rows, top to bottom; None for one that cannot be read for certain.
    pub rows: Vec<Option<PlayerShopRow>>,
    /// Whether the list's first row is among the visible ones; None when not certain.
    pub first_row_visible: Option<bool>,
    /// The same for its last row.
    pub last_row_visible: Option<bool>,
    /// How far the scroll bar's thumb is below the top of its track, in the window's pixels; None when the bar is not read.
    pub scroll_position: Option<i64>,
    /// One entry for each of `rows`. For a row that could not be read: true when something certainly lies over it, false when it is certainly in plain
    /// view, None when neither is certain. None for every row that was read.
    pub covered: Vec<Option<bool>>,
    /// One entry for each of `rows`: true for a row that was read though something certainly lies over the end of its price.
    pub price_end_covered: Vec<bool>,
    /// One entry for each of `rows`, read or not: true where its two lines of text are wholly in plain view, but for the pointer's hand.
    pub text_in_view: Vec<bool>,
    /// True when the player's own shop is open, false while it is being stocked. None when that is not known, and in another player's shop.
    pub own_open: Option<bool>,
    /// True where the button "BUY ITEM" is seen, which only another player's shop has. False says nothing: the button can be covered or lit.
    pub buy_item: bool,
    /// Why `seller` is not read: "covered" where something lies over the name's line, "in_view" where nothing does, as with a name that the game cuts off at both
    /// ends. None where it is read.
    pub seller_unread: Option<Word>,
    /// Where `seller` is not read: its letters that are seen whole, each with the column of the name's line in which its ink begins. A letter seen in part is not
    /// among them.
    pub seller_letters: Vec<(String, i64)>,
    /// True where the button "SELLER INFO" is seen, and the window "Character Info" that it opens can be read from this kind of picture. The player's own shop has no
    /// such button.
    pub seller_info: bool,
}

record!(PlayerShop {
    title,
    seller,
    rows,
    first_row_visible,
    last_row_visible,
    scroll_position,
    covered,
    price_end_covered,
    text_in_view,
    own_open,
    buy_item,
    seller_unread,
    seller_letters,
    seller_info
});
