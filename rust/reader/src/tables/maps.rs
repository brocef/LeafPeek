//! Every map of the game (docs/game-data.md), from `maps.json`. It follows `leafpeek/tables/maps.py`; `build.rs` makes the table.

use super::{osms_page, straight};

#[derive(Debug, PartialEq, Eq)]
pub struct Map {
    pub id: u32,
    /// The name as the table writes it, which can have a curly apostrophe.
    pub name: &'static str,
    /// The minimap shows the street above the name.
    pub street: &'static str,
    /// OSMS's grouping: "Victoria Island", "Maple Island", "Other", "Event" or "Dev".
    pub region: &'static str,
    pub town: bool,
}

/// The tables that `build.rs` writes.
mod made {
    use super::Map;
    include!(concat!(env!("OUT_DIR"), "/maps.rs"));
}

/// Every map, in the table's order.
pub fn table() -> &'static [Map] {
    made::MAPS
}

pub fn by_id(id: u32) -> Option<&'static Map> {
    let place = made::BY_ID.binary_search_by_key(&id, |(id, _)| *id).ok()?;
    made::MAPS.get(usize::from(made::BY_ID.get(place)?.1))
}

/// Every map with this street and name, as the minimap shows them, in the table's order. Some titles are shared, such as Hidden Street's. A curly
/// apostrophe and a straight one count as the same. Follows `maps.titled`.
pub fn titled(street: &str, name: &str) -> impl Iterator<Item = &'static Map> + use<> {
    let (street, name) = (straight(street), straight(name));
    let title = (street.as_str(), name.as_str());
    let first = made::BY_TITLE.partition_point(|(street, name, _)| (*street, *name) < title);
    let after = made::BY_TITLE.partition_point(|(street, name, _)| (*street, *name) <= title);
    made::BY_TITLE.get(first..after).unwrap_or(&[]).iter().filter_map(|(_, _, place)| made::MAPS.get(usize::from(*place)))
}

/// The map's page on OSMS Data Explorer's site, or None for an ID that the table lacks. Follows `maps.osms_url`.
pub fn osms_url(id: u32) -> Option<String> {
    by_id(id).map(|map| osms_page("maps", &format!("{:09}", map.id)))
}
