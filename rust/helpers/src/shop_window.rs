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

/// The lists that LeafPeek 0.1.0 did not send yet, and even later fields, with what stands for them.
const LATER: [&str; 3] = ["covered", "price_end_covered", "text_in_view"];
const LATER_YET: [(&str, Json); 5] =
    [("own_open", Json::Null), ("buy_item", Json::Bool(false)), ("seller_unread", Json::Null), ("seller_letters", Json::List(Vec::new())), ("seller_info", Json::Bool(false))];

/// A player's shop as a plugin gets it, also from an older LeafPeek that sends less: what is missing is not known, as Python's `value.get(...)` has it.
pub fn read_shop(value: &Json) -> Option<PlayerShop> {
    let sent = value.object()?;
    let empty = |name: &str| sent.get(name).is_none_or(Json::is_null);
    if !LATER.into_iter().any(empty) && LATER_YET.iter().all(|(name, _)| sent.has(name)) {
        return PlayerShop::from_json(value);
    }
    let mut whole = sent.clone();
    for name in LATER.into_iter().filter(|name| empty(name)) {
        whole.set(name, Json::List(Vec::new()));
    }
    for (name, missing) in LATER_YET.into_iter().filter(|(name, _)| !sent.has(name)) {
        whole.set(name, missing);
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_shop_of_an_older_leafpeek_says_nothing_of_the_buttons() {
        let shop = r#"{"title": "Wares", "seller": null, "rows": [], "first_row_visible": true, "last_row_visible": true, "scroll_position": 0, "covered": [],
            "price_end_covered": [], "text_in_view": [], "own_open": true, "buy_item": true, "seller_unread": "covered", "seller_letters": [["a", 3]], "seller_info": true}"#;
        let read = |gone: &[&str]| {
            let mut shop = Json::parse(shop).ok()?.object()?.clone();
            gone.iter().for_each(|name| drop(shop.remove(name)));
            read_shop(&shop.into()).map(|shop| (shop.own_open, shop.buy_item))
        };
        assert_eq!(read(&[]), Some((Some(true), true)));
        assert_eq!(read(&["buy_item"]), Some((Some(true), false)));
        assert_eq!(read(&["own_open", "buy_item", "covered"]), Some((None, false)));
        let mut older = Json::parse(shop).ok().and_then(|shop| shop.object().cloned()).unwrap_or_default();
        ["seller_unread", "seller_letters", "seller_info"].iter().for_each(|name| drop(older.remove(name)));
        let told = |shop: Option<PlayerShop>| shop.map(|shop| (shop.seller_unread, shop.seller_letters, shop.seller_info));
        assert_eq!(told(read_shop(&older.into())), Some((None, Vec::new(), false)));
        assert_eq!(told(Json::parse(shop).ok().and_then(|shop| read_shop(&shop))), Some((Some("covered".into()), vec![("a".to_owned(), 3)], true)));
    }
}
