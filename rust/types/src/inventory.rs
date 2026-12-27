//! What the open inventory shows. Follows `Slot` and `Inventory` in `leafpeek/builtin/inventory.py`.

use serde::Serialize;

use crate::Place;

/// One slot of the inventory. Two are equal wherever they stand (`place` does not count), as in Python; a book has the place all the same.
#[derive(Debug, Clone, Default, Serialize)]
pub struct Slot {
    /// None for an empty slot, for an item that LeafPeek could not name (`covered`, `could_be`), and for one that the mouse or a description covers. In a
    /// browser's pictures, one that the mouse covers only a little may be named.
    pub name: Option<String>,
    pub count: Option<i64>,
    /// The game's number for the item; None when several items have the name.
    pub id: Option<i64>,
    pub empty: bool,
    /// In the window, in pixels of the interface.
    pub place: Option<Place>,
    /// Only for a slot that is neither empty nor named: true when the pointer's hand is over it, or a closed hand is so near that an item which it drags
    /// would be; false when it is in plain view but its item could not be named; None when neither is certain.
    pub covered: Option<bool>,
    /// Only for a slot without a name whose picture several items of the tab have: their names, sorted.
    pub could_be: Vec<String>,
}

impl PartialEq for Slot {
    fn eq(&self, other: &Self) -> bool {
        (&self.name, self.count, self.id, self.empty, self.covered, &self.could_be) == (&other.name, other.count, other.id, other.empty, other.covered, &other.could_be)
    }
}

impl Eq for Slot {}

/// The open inventory.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Inventory {
    /// "equip", "use", "setup", "etc", "cash" or "deco"; None while the game changes it.
    pub tab: Option<&'static str>,
    /// The visible ones, row by row.
    pub slots: Vec<Slot>,
    pub mesos: Option<i64>,
}
