//! Which item's icon stands for an item that a plugin names (docs/game-data.md, "The items' icons"). It follows `leafpeek/tables/icons.py`; `build.rs`
//! makes the tables from `shared-icons.json`. Only IDs are here: the icons themselves are fetched when they are first shown.
//!
//! A name that several IDs have is safe only when they all have the same picture. The table lists those names. The pictures that recognise items in the
//! inventory are others (`items`), but two items with the same icon look the same there too: `name_in_tab` says when a name from a picture counts.

use std::collections::BTreeSet;

use super::items::{self, Item};
use super::straight;

/// The tables that `build.rs` writes.
mod made {
    include!(concat!(env!("OUT_DIR"), "/icons.rs"));
}

/// The ID itself when the tables have it. Follows `icons.find` for a number.
pub fn find_id(item_id: u32) -> Option<u32> {
    items::by_id(item_id).map(|_| item_id)
}

/// The ID whose icon shows the item of this exact name, or None unless the picture is certain. For a name that several IDs have it is the lowest, and
/// only when the table lists every one of them: an ID added to the game since the list was made may have another picture. Follows `icons.find` for a name.
pub fn find_named(name: &str) -> Option<u32> {
    let ids = ids_of(name);
    if ids.len() > 1 {
        let key = straight(name);
        let place = made::SHARED.binary_search_by_key(&key.as_str(), |(name, _)| name).ok()?;
        let listed = made::SHARED.get(place)?.1;
        if !ids.iter().all(|id| listed.contains(id)) {
            return None;
        }
    }
    ids.first().copied()
}

fn ids_of(name: &str) -> BTreeSet<u32> {
    items::all_named(name).flat_map(|item| item.ids.iter().copied()).collect()
}

/// For each ID of this name whose picture items of other names have, the IDs of those. Follows `icons._others`.
pub(super) fn others(name: &str) -> impl Iterator<Item = u32> + use<> {
    let ids = ids_of(name);
    let group = |id: &u32| {
        let place = made::GROUP_OF.binary_search_by_key(id, |(id, _)| *id).ok()?;
        made::GROUPS.get(usize::from(made::GROUP_OF.get(place)?.1))
    };
    let groups: Vec<_> = ids.iter().filter_map(group).collect();
    groups.into_iter().flat_map(|group| group.iter().copied()).filter(move |id| !ids.contains(id))
}

/// Whether items of these two different names are known to have the same picture. Follows `icons.same_picture`.
pub fn same_picture(name: &str, other: &str) -> bool {
    let ids = ids_of(other);
    others(name).any(|id| ids.contains(&id))
}

/// The name of an item that was recognised by its picture, or None when another item that goes in this tab of the inventory has the same picture.
/// `tab`: as in `items::in_tab`; any item can be in the cash tab, and where the tab is not known. Follows `icons.name_in_tab`.
pub fn name_in_tab<'a>(name: &'a str, tab: Option<&str>) -> Option<&'a str> {
    let another = others(name).filter_map(items::by_id).any(|item| goes_in(item, tab));
    (!another).then_some(name)
}

/// Whether this tab of the inventory can hold this item. Any can be in the cash tab, and where the tab is not known. Follows `icons._goes_in`.
fn goes_in(item: &Item, tab: Option<&str>) -> bool {
    // The Cash Shop's equipment is in the decoration tab, all other in the equip tab
    if matches!(tab, Some("equip" | "deco")) && item.cash != (tab == Some("deco")) {
        return false;
    }
    items::in_tab(tab).is_none_or(|category| item.category == category)
}

/// The names, sorted, that an item recognised by its picture as this one can have in this tab, when the picture does not say which (`name_in_tab` gives
/// None); empty when it does. Follows `icons.could_be`.
pub fn could_be(name: &str, tab: Option<&str>) -> Vec<&'static str> {
    if name_in_tab(name, tab).is_some() {
        return Vec::new();
    }
    let alike = ids_of(name).into_iter().chain(others(name)).filter_map(items::by_id).filter(|item| goes_in(item, tab));
    alike.map(|item| item.name).collect::<BTreeSet<_>>().into_iter().collect()
}
