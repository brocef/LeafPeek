//! Every piece of equipment's standard stats and slot count, and every equipment scroll's effect, from `equipment.json` (docs/game-data.md). It
//! follows `leafpeek/tables/equipment.py`; `build.rs` makes the tables. Stats are named as the game's item descriptions name them ("Weapon Def.",
//! "Critical Rate").
//!
//! A piece's kind is the first three digits of its ID (`kind_of`), and a scroll's kind is that of the equipment it is for: 105 for overalls.

use super::items;

#[derive(Debug, PartialEq, Eq)]
pub struct Equipment {
    pub id: u32,
    pub name: &'static str,
    /// "F" or "M" when only women or only men can wear it.
    pub gender: Option<&'static str>,
    /// How many scrolls a clean one takes; None when OSMS does not say.
    pub slots: Option<i64>,
    /// The standard stats, none of them 0, in the table's order.
    pub stats: &'static [(&'static str, i64)],
}

impl Equipment {
    pub fn kind(&self) -> u32 {
        kind_of(self.id)
    }

    /// Whether two records give the same answer to a price check: the same standard stats, in any order, slots and kind. Follows
    /// `Equipment.same_build`.
    pub fn same_build(&self, other: &Self) -> bool {
        let same_stats = self.stats.len() == other.stats.len() && self.stats.iter().all(|stat| other.stats.contains(stat));
        same_stats && (self.slots, self.kind()) == (other.slots, other.kind())
    }
}

#[derive(Debug, PartialEq)]
pub struct Scroll {
    pub name: &'static str,
    pub kind: u32,
    pub tier: Option<&'static str>,
    /// The chance that it works, 0 to 1.
    pub success: f64,
    /// The chance that a failure destroys the item, 0 to 1.
    pub destroy: f64,
    /// What it adds when it works, in the table's order.
    pub adds: &'static [(&'static str, i64)],
}

/// What a scroll does, whatever its name.
#[derive(Debug, PartialEq)]
struct Effect {
    kind: u32,
    success: f64,
    destroy: f64,
    /// Sorted by name.
    adds: &'static [(&'static str, i64)],
}

/// The tables that `build.rs` writes.
mod made {
    use super::{Effect, Equipment, Scroll};
    include!(concat!(env!("OUT_DIR"), "/equipment.rs"));
}

/// The type that a description shows, with the first three digits of the equipment's IDs.
pub const TYPE_KINDS: [(&str, u32); 23] = [
    ("Hat", 100),
    ("Earrings", 103),
    ("Top", 104),
    ("Outfit", 105),
    ("Bottom", 106),
    ("Shoes", 107),
    ("Gloves", 108),
    ("Shield", 109),
    ("Cape", 110),
    ("One-handed Sword", 130),
    ("One-handed Axe", 131),
    ("One-handed Blunt Weapon", 132),
    ("Dagger", 133),
    ("Wand", 137),
    ("Staff", 138),
    ("Two-handed Sword", 140),
    ("Two-handed Axe", 141),
    ("Two-handed Blunt Weapon", 142),
    ("Spear", 143),
    ("Polearm", 144),
    ("Bow", 145),
    ("Crossbow", 146),
    ("Claw", 147),
];

pub fn kind_of(item_id: u32) -> u32 {
    item_id / 10_000
}

/// Follows `equipment.kind_of_type`.
pub fn kind_of_type(shown: Option<&str>) -> Option<u32> {
    let shown = shown?;
    TYPE_KINDS.iter().find(|(name, _)| *name == shown).map(|(_, kind)| *kind)
}

/// Every piece of equipment with this name, narrowed by gender and kind when they are given. Several can be left; the caller decides what that
/// means. Follows `equipment.of`.
pub fn of<'a>(name: &str, gender: Option<&'a str>, kind: Option<u32>) -> impl Iterator<Item = &'static Equipment> + use<'a> {
    let places = made::BY_NAME.iter().find(|(one, ..)| *one == name).map_or(0..0, |(_, first, after)| usize::from(*first)..usize::from(*after));
    let found = made::EQUIPMENT.get(places).unwrap_or(&[]).iter();
    found.filter(move |piece| (gender.is_none() || piece.gender == gender) && kind.is_none_or(|kind| piece.kind() == kind))
}

/// Every piece of equipment: one name after the other, in the order in which the table first has them.
pub fn every() -> &'static [Equipment] {
    made::EQUIPMENT
}

pub fn by_id(item_id: u32) -> Option<&'static Equipment> {
    let place = made::BY_ID.binary_search_by_key(&item_id, |(id, _)| *id).ok()?;
    made::EQUIPMENT.get(usize::from(made::BY_ID.get(place)?.1))
}

/// The table's name for this text in any case, or None. Follows `equipment.named`.
pub fn named(text: &str) -> Option<&'static str> {
    // Python's `strip` also takes away four old control characters that Rust does not count as spaces
    let wanted = folded(text.trim_matches(|c: char| c.is_whitespace() || ('\x1c'..='\x1f').contains(&c)));
    made::BY_NAME.iter().map(|(name, ..)| *name).find(|name| folded(name) == wanted)
}

/// The text without a difference between capitals and small letters, as Python's `casefold` gives it wherever that can be one of the table's names:
/// a few single letters stand for two plain ones, or for a plain one, which Rust's small letters leave as they are.
fn folded(text: &str) -> String {
    let mut found = String::with_capacity(text.len());
    for letter in text.chars() {
        match letter {
            'ß' | 'ẞ' => found.push_str("ss"),
            'ſ' => found.push('s'),
            'ﬀ' => found.push_str("ff"),
            'ﬁ' => found.push_str("fi"),
            'ﬂ' => found.push_str("fl"),
            'ﬃ' => found.push_str("ffi"),
            'ﬄ' => found.push_str("ffl"),
            'ﬅ' | 'ﬆ' => found.push_str("st"),
            _ => found.extend(letter.to_lowercase()),
        }
    }
    found
}

/// The equipment scrolls for this kind, one for each name. Follows `equipment.scrolls_for`.
pub fn scrolls_for(kind: u32) -> &'static [Scroll] {
    made::SCROLLS.iter().find(|(one, _)| *one == kind).map_or(&[], |(_, scrolls)| scrolls)
}

fn effect(item_id: u32) -> Option<&'static Effect> {
    let place = made::EFFECTS.binary_search_by_key(&item_id, |(id, _)| *id).ok()?;
    made::EFFECTS.get(place).map(|(_, effect)| effect)
}

/// What the tables show of a name that several of the game's IDs have.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Shared {
    /// Every ID is an equipment scroll, all with the same effect, so a player cannot tell them apart; or OSMS's records of the IDs agree in every
    /// field (the two Red Potions; `items::Item::one_item`).
    OneItem,
    /// The IDs are in two categories or sub-categories (Leaf is an Etc item and a hat), or are scrolls that differ, or only some of them are
    /// equipment scrolls.
    Different,
    /// The IDs' records differ in something that does not show two items (one of the two Lemons is limited in time). Pieces of equipment are not
    /// compared here.
    NotKnown,
}

impl Shared {
    /// Python's constant of the same name.
    pub fn text(self) -> &'static str {
        match self {
            Self::OneItem => "one item",
            Self::Different => "different items",
            Self::NotKnown => "not known",
        }
    }
}

/// What the tables show of this name, or None when at most one ID has it. Follows `equipment.shared`.
pub fn shared(name: &str) -> Option<Shared> {
    let found: Vec<_> = items::all_named(name).collect();
    let ids: Vec<u32> = found.iter().flat_map(|item| item.ids.iter().copied()).collect();
    let first = *ids.first()?;
    if ids.iter().all(|id| *id == first) {
        return None;
    }
    let one = effect(first);
    let all_alike = ids.iter().all(|id| effect(*id) == one);
    if one.is_some() || !all_alike {
        return Some(if all_alike { Shared::OneItem } else { Shared::Different });
    }
    Some(match found[..] {
        [item] if item.sub_categories.len() <= 1 && item.one_item => Shared::OneItem,
        [item] if item.sub_categories.len() <= 1 => Shared::NotKnown,
        _ => Shared::Different,
    })
}

/// Every stat name that the table uses, in equipment or scrolls, sorted.
pub fn stat_names() -> &'static [&'static str] {
    made::STAT_NAMES
}
