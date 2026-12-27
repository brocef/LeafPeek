//! Where the rows of a player's shop lie in its window, and what is asked of a state about it. The numbers are those of `leafpeek/builtin/player_shop.py`
//! and `descriptions.py`; the book of answers compares them.

use types::protocol::State;
use types::{FromJson, Json, Place, PlayerShop, PlayerShopRow};

/// The places of the list that are in sight at once. As `ROWS`.
pub const ROWS: usize = 6;
/// How far apart the rows begin. As `PITCH`.
pub const PITCH: f64 = 40.0;
/// The first row: x, y, width and height. As `ROW_PLACE`.
pub const ROW_PLACE: (f64, f64, f64, f64) = (5.0, 156.0, 199.0, 36.0);
/// Where the bar's thumb stands at the bottom of its track. As `SCROLL_END`.
pub const SCROLL_END: i64 = 186;

/// The player's shop that is in sight, if one is.
pub(crate) fn in_sight(state: &State) -> Option<PlayerShop> {
    state.values.get("player_shop").filter(|shop| shop.visible).and_then(|shop| read_shop(&shop.value))
}

/// The lists that LeafPeek 0.1.0 did not send yet, and an even later one, `own_open`, that is no list.
const LATER: [&str; 3] = ["covered", "price_end_covered", "text_in_view"];
const OWN_OPEN: &str = "own_open";

/// A player's shop as a plugin gets it, also from an older LeafPeek that sends less: what is missing is not known, as Python's `value.get(...)` has it.
pub fn read_shop(value: &Json) -> Option<PlayerShop> {
    let sent = value.object()?;
    let empty = |name: &str| sent.get(name).is_none_or(Json::is_null);
    if !LATER.into_iter().any(empty) && sent.has(OWN_OPEN) {
        return PlayerShop::from_json(value);
    }
    let mut whole = sent.clone();
    for name in LATER.into_iter().filter(|name| empty(name)) {
        whole.set(name, Json::List(Vec::new()));
    }
    if !sent.has(OWN_OPEN) {
        whole.set(OWN_OPEN, Json::Null);
    }
    PlayerShop::from_json(&Json::Object(whole))
}

/// Whether two rows are the same in everything, also in their places, as Python compares what a plugin is sent.
pub(crate) fn same_row(one: &PlayerShopRow, other: &PlayerShopRow) -> bool {
    one == other && one.place == other.place
}

/// The two points that the mouse can be on while a description whose box begins here shows: by its name alone, and with a line above the name that tells
/// the owner, which begins the box that much higher. Follows `descriptions.hovered_points`.
pub fn hovered_points((x, y, ..): Place) -> [(i64, i64); 2] {
    let (across, down) = (x + 3 - 9, y + 2 - 38);
    [(across, down), (across, down - 24)]
}
