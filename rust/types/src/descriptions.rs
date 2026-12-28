//! What the descriptions of items say: that of the item under the mouse, and of the worn item beside it.

use serde::Serialize;

use crate::Place;
use crate::record::{Known, record, words};

/// Who can wear a piece of equipment that not everybody can.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Gender {
    F,
    M,
}

words!(Gender { F = "F", M = "M" });

/// One stat of a piece of equipment. Follows `Stat` in `leafpeek/builtin/descriptions.py`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize)]
pub struct Stat {
    /// As the game writes it, such as "Weapon Attack".
    pub name: String,
    pub total: i64,
    /// How much of it differs from a normal item of this kind.
    pub added: i64,
}

record!(Stat { name, total, added });

/// What only the description of a piece of equipment shows. Follows `Equipment` there.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Equipment {
    /// The kind, such as "Hat" or "One-handed Sword".
    #[serde(rename = "type")]
    pub kind: String,
    /// Of weapons.
    pub attack_speed: Option<String>,
    /// "level", "str", "dex", "int", "luk" and "fame", each with its number.
    pub requirements: Vec<(String, i64)>,
    /// The jobs that can wear it.
    pub jobs: Vec<String>,
    pub stats: Vec<Stat>,
    /// How many scrolls can still be used on it.
    pub enhancements: i64,
}

record!(Equipment { kind = "type", attack_speed, requirements, jobs, stats, enhancements });

/// One description. Follows `Description` there.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Description {
    /// Without (F), (M) and (+N), as in lists, except where the item's own name ends in one.
    pub name: String,
    /// The N of (+N), or 0.
    pub improved: i64,
    /// Which gender alone can wear it.
    pub gender: Option<Known<Gender>>,
    /// The game's ID; None when several items have the name and the gender shown does not pick one.
    pub id: Option<i64>,
    /// None for other items, and when a part of it could not be read.
    pub equipment: Option<Equipment>,
    /// x, y, width and height of what was read, in the reader's area, in pixels of the interface.
    pub place: Option<Place>,
    /// Whether the game may have moved the box away from the mouse, since the box, or the worn item's box beside the hovered one, reaches near the
    /// picture's right or bottom edge. The worn item's own description says it of its own box alone.
    pub at_edge: bool,
}

record!(Description { name, improved, gender, id, equipment, place, at_edge });

/// What one description shows of a piece of equipment's stats and slots, also when its name or one of its words does not read. One for each description,
/// in the order of the descriptions: the item under the mouse first. Follows `EquipmentNumbers` there.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct EquipmentNumbers {
    /// None when any stat, the slots, a requirement or the jobs did not read, and for other items.
    pub stats: Option<Vec<Stat>>,
    /// How many scrolls can still be used on it; None with `stats`.
    pub enhancements: Option<i64>,
    /// None when its word does not read.
    #[serde(rename = "type")]
    pub kind: Option<String>,
    /// None when it does not read, and `improved` and `gender` with it; otherwise all three as in `Description`.
    pub name: Option<String>,
    pub improved: Option<i64>,
    pub gender: Option<Known<Gender>>,
    /// As `Description::place`; as narrow as what was read.
    pub place: Place,
    /// As `Description::at_edge`; also true when neither the name nor the stats say where the box ends.
    pub at_edge: bool,
    /// Where the mouse points, x and y in the reader's area in pixels of the interface, by the pointer's hand, for the item under the mouse alone. None
    /// when the hand is not found where this description puts it, and in a browser's pictures.
    pub mouse: Option<(i64, i64)>,
}

record!(EquipmentNumbers { stats, enhancements, kind = "type", name, improved, gender, place, at_edge, mouse });
