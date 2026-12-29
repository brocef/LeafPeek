//! Readings, the areas they were read from, and the parts that could not be read.

use std::collections::BTreeMap;

use serde::Serialize;

use crate::bits::f64_as_bits;
use crate::{ChannelWindow, CharacterInfo, Description, DraggedItem, EquipmentNumbers, GainLine, Inventory, Json, Map, MapTitle, PlayerShop, Shop, ToJson, ToSell};

/// A rectangle: x, y, width and height. Python has a tuple of four whole numbers, which JSON writes as a list.
pub type Place = (i64, i64, i64, i64);

/// Every kind of value that a reader gives. Python allows any value that cannot change; here each kind is named.
#[derive(Debug, Clone, PartialEq, Serialize)]
#[serde(untagged)]
pub enum Value {
    Whole(i64),
    #[serde(serialize_with = "f64_as_bits")]
    Fraction(f64),
    Text(String),
    /// Whole numbers: `gain_unread`, the places of the lines that did not read.
    Places(Vec<i64>),
    ChannelWindow(ChannelWindow),
    Descriptions(Vec<Description>),
    EquipmentNumbers(Vec<EquipmentNumbers>),
    /// `gain_lines`, where None is a line that did not read.
    Gains(Vec<Option<GainLine>>),
    Inventory(Inventory),
    Map(Map),
    MapTitle(MapTitle),
    PlayerShop(PlayerShop),
    Shop(Shop),
    ToSell(ToSell),
    CharacterInfo(CharacterInfo),
    DraggedItem(DraggedItem),
}

/// As a plugin gets it. Follows `leafpeek.host.plugins.plain`.
impl ToJson for Value {
    fn to_json(&self) -> Json {
        match self {
            Self::Whole(value) => value.to_json(),
            Self::Fraction(value) => value.to_json(),
            Self::Text(value) => value.to_json(),
            Self::Places(value) => value.to_json(),
            Self::ChannelWindow(value) => value.to_json(),
            Self::Descriptions(value) => value.to_json(),
            Self::EquipmentNumbers(value) => value.to_json(),
            Self::Gains(value) => value.to_json(),
            Self::Inventory(value) => value.to_json(),
            Self::Map(value) => value.to_json(),
            Self::MapTitle(value) => value.to_json(),
            Self::PlayerShop(value) => value.to_json(),
            Self::Shop(value) => value.to_json(),
            Self::ToSell(value) => value.to_json(),
            Self::CharacterInfo(value) => value.to_json(),
            Self::DraggedItem(value) => value.to_json(),
        }
    }
}

/// A value read from a picture, or none and the reason why. Readers never guess. Follows `leafpeek.extend.Reading`.
#[derive(Debug, Clone, Serialize)]
pub struct Reading {
    pub value: Option<Value>,
    /// Empty beside a value.
    pub reason: &'static str,
    /// Which parts did not read; there can be some beside a value too. In a book they stand in the picture's own list (`Analysis::unread`).
    #[serde(skip)]
    pub unread: Vec<Unread>,
}

/// Equal with the same value and reason, whatever they say of unread parts.
impl PartialEq for Reading {
    fn eq(&self, other: &Self) -> bool {
        (&self.value, self.reason) == (&other.value, other.reason)
    }
}

impl Reading {
    pub fn of(value: Value) -> Self {
        Self { value: Some(value), reason: "", unread: Vec::new() }
    }

    pub fn none(reason: &'static str) -> Self {
        Self { value: None, reason, unread: Vec::new() }
    }

    /// The same reading, which also says that these parts did not read.
    pub fn with_unread(self, unread: Vec<Unread>) -> Self {
        Self { unread, ..self }
    }
}

/// What a fact about an unread part can be: a whole number, or a word that LeafPeek itself knows. Text read from the game has no place here, and
/// its type says so: a `String` does not fit. Which words, each panel declares (`rules::Reasons`).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(untagged)]
pub enum Fact {
    Whole(i64),
    Word(&'static str),
}

/// One part that a reader could not read, and why. Follows `leafpeek.extend.Unread`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Unread {
    pub part: &'static str,
    pub code: &'static str,
    pub facts: Vec<(&'static str, Fact)>,
    /// In the reader's area, or in the picture where a panel's search says it; in pixels of the interface.
    pub place: Option<Place>,
}

/// The same as `Unread`, with the reader that said it and the place in the picture's own pixels. Follows `leafpeek.engine.analysis.UnreadPart`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct UnreadPart {
    /// For a panel that cannot be read, the panel's first reader.
    pub reader: &'static str,
    pub part: &'static str,
    pub code: &'static str,
    pub facts: Vec<(&'static str, Fact)>,
    pub place: Option<Place>,
}

/// Where a reader looked in a picture, and why it read nothing, if so. Follows `leafpeek.engine.analysis.ReadArea`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct ReadArea {
    pub x: i64,
    pub y: i64,
    pub width: i64,
    pub height: i64,
    pub reason: &'static str,
    /// How many pixels of the picture one pixel of the interface takes, 1 or 2.
    pub scale: i64,
    /// At scale 2, the row and the column where the 2 x 2 blocks start.
    pub down: i64,
    pub across: i64,
    /// The picture came through a browser's screen sharing.
    pub browser: bool,
    /// At scale 2, whether every other pixel was read; otherwise the average of each 2 x 2 block.
    pub exact: bool,
}

/// Everything that is read from one picture. As JSON it is the part of a book's line that tells the answers.
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct Analysis {
    pub scale: i64,
    /// By the value's name.
    pub readings: BTreeMap<&'static str, Reading>,
    /// By the reader's name; only of readers whose panel was found.
    pub areas: BTreeMap<&'static str, ReadArea>,
    pub unread: Vec<UnreadPart>,
}

#[cfg(test)]
mod tests {
    use super::{Reading, Unread, Value};

    /// `test_two_readings_are_equal_whatever_they_say_of_unread_parts` in Python asks the same.
    #[test]
    fn two_readings_are_equal_whatever_they_say_of_unread_parts() {
        let unread = || vec![Unread { part: "patch", code: "dark", facts: Vec::new(), place: None }];
        assert_eq!(Reading::of(Value::Whole(1)), Reading::of(Value::Whole(1)).with_unread(unread()));
        assert_eq!(Reading::none("torn"), Reading::none("torn").with_unread(unread()));
        assert_ne!(Reading::none("torn"), Reading::none("covered"));
    }
}
