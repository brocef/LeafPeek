//! What a YAML file holds.

use std::cmp::Ordering;

/// The number of an item in its `Data`.
pub type Id = usize;

/// All that a file holds. Lists and mappings name what they hold by its number, so that one list can stand in several places, or hold itself, as
/// YAML's aliases allow.
#[derive(Debug, Clone)]
pub struct Data {
    pub items: Vec<Item>,
    pub root: Id,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Item {
    Null,
    Bool(bool),
    Whole(Whole),
    Float(f64),
    Text(String),
    Bytes(Vec<u8>),
    Date(Date),
    DateTime(DateTime),
    List(Vec<Id>),
    /// A name and its value in a `!!pairs` or `!!omap`: a tuple in Python.
    Pair(Id, Id),
    /// In the order written; no name stands twice.
    Map(Vec<(Id, Id)>),
    Set(Vec<Id>),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Date {
    pub year: i64,
    pub month: i64,
    pub day: i64,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct DateTime {
    pub date: Date,
    pub hour: i64,
    pub minute: i64,
    pub second: i64,
    pub microsecond: i64,
    /// Minutes from UTC; None when the text names no zone.
    pub offset: Option<i64>,
}

/// A whole number of any size, as Python has them: its digits without zeros in front, and whether it is below zero.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Whole {
    pub negative: bool,
    pub digits: String,
}

impl From<i64> for Whole {
    fn from(number: i64) -> Self {
        Self { negative: number < 0, digits: number.unsigned_abs().to_string() }
    }
}

impl Ord for Whole {
    fn cmp(&self, other: &Self) -> Ordering {
        let sizes = |one: &Self, two: &Self| (one.digits.len(), &one.digits).cmp(&(two.digits.len(), &two.digits));
        match (self.negative, other.negative) {
            (false, false) => sizes(self, other),
            (true, true) => sizes(other, self),
            (true, false) => Ordering::Less,
            (false, true) => Ordering::Greater,
        }
    }
}

impl PartialOrd for Whole {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}
