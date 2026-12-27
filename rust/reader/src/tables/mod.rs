//! What LeafPeek knows of the game before it sees a picture: its items, and the small pictures that the readers look for.
//!
//! `items.py` and `slots.py` use each other in Python. Here the tables know nothing of the readers: what both need of an item's picture (its
//! fingerprint, and how a cooldown darkens it) is in `item_pictures`.

pub mod equipment;
pub mod icons;
pub mod item_pictures;
pub mod items;
pub mod maps;
pub(crate) mod sha256;
pub mod templates;

/// The name with every curly apostrophe as a straight one. Follows `leafpeek.tables.straight`: none of the game's letters that LeafPeek knows is a
/// curly apostrophe, so names are looked up in this form.
pub fn straight(name: &str) -> String {
    name.replace('\u{2019}', "'")
}

/// The page of one item or map on OSMS Data Explorer's site, by the site's tab and the game's ID as the site writes it, in the form that its "Copy
/// link" button gives. Follows `leafpeek.tables.OSMS_PAGE`.
pub fn osms_page(tab: &str, id: &str) -> String {
    format!("https://osmsdataexplorer.com/#{tab}?q=id%3A{id}")
}
