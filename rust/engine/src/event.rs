//! What happened in the game: events, and the values that are accepted now. Follows `Event` and `Accepted` in `leafpeek/engine/state.py`.

use std::sync::Arc;

use types::Value;

/// Something that happened, such as a value that changed. `sequence` rises with each event, over all kinds.
#[derive(Debug, Clone, PartialEq)]
pub struct Event {
    pub kind: &'static str,
    pub stint: i64,
    pub time: f64,
    pub sequence: i64,
    pub data: Data,
    /// It happens many times a minute, which affects how many can wait.
    pub frequent: bool,
}

/// What an event tells, by name, in the order in which Python has it.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Data(pub Vec<(&'static str, Datum)>);

/// One thing that an event tells. Python allows anything; here each kind is named.
#[derive(Debug, Clone, PartialEq)]
pub enum Datum {
    Nothing,
    Truth(bool),
    Whole(i64),
    Fraction(f64),
    Text(String),
    /// A width and a height, which Python has as a tuple.
    Size(i64, i64),
    /// Values of the game that are accepted together. None is one that is not known.
    Values(Vec<(&'static str, Option<Value>)>),
    Numbers(Vec<i64>),
    /// How many of each, such as dropped events by their kind.
    Counts(Vec<(&'static str, i64)>),
}

impl From<bool> for Datum {
    fn from(value: bool) -> Self {
        Self::Truth(value)
    }
}

impl From<i64> for Datum {
    fn from(value: i64) -> Self {
        Self::Whole(value)
    }
}

impl From<f64> for Datum {
    fn from(value: f64) -> Self {
        Self::Fraction(value)
    }
}

impl From<Vec<i64>> for Datum {
    fn from(value: Vec<i64>) -> Self {
        Self::Numbers(value)
    }
}

impl From<&str> for Datum {
    fn from(value: &str) -> Self {
        Self::Text(value.to_owned())
    }
}

impl From<String> for Datum {
    fn from(value: String) -> Self {
        Self::Text(value)
    }
}

impl<T: Into<Self>> From<Option<T>> for Datum {
    fn from(value: Option<T>) -> Self {
        value.map_or(Self::Nothing, Into::into)
    }
}

impl<const N: usize> From<[(&'static str, Datum); N]> for Data {
    fn from(all: [(&'static str, Datum); N]) -> Self {
        Self(all.into())
    }
}

impl Data {
    pub fn get(&self, name: &str) -> Option<&Datum> {
        self.0.iter().find(|(its, _)| *its == name).map(|(_, datum)| datum)
    }

    pub fn text(&self, name: &str) -> Option<&str> {
        if let Some(Datum::Text(text)) = self.get(name) { Some(text) } else { None }
    }

    pub fn whole(&self, name: &str) -> Option<i64> {
        if let Some(Datum::Whole(number)) = self.get(name) { Some(*number) } else { None }
    }

    pub fn fraction(&self, name: &str) -> Option<f64> {
        if let Some(Datum::Fraction(number)) = self.get(name) { Some(*number) } else { None }
    }

    /// False also when nothing of this name is told.
    pub fn is_true(&self, name: &str) -> bool {
        self.get(name) == Some(&Datum::Truth(true))
    }

    /// The values under `old` or `new` of an event `value_changed`; None where there are none.
    pub fn values(&self, name: &str) -> Option<&[(&'static str, Option<Value>)]> {
        if let Some(Datum::Values(values)) = self.get(name) { Some(values) } else { None }
    }

    /// One of the values under `old` or `new`; None also when it is not known.
    pub fn value(&self, side: &str, name: &str) -> Option<&Value> {
        self.values(side)?.iter().find(|(its, _)| *its == name)?.1.as_ref()
    }
}

/// A value that is accepted, when it was last read, and whether the last picture showed it.
#[derive(Debug, Clone, PartialEq)]
pub struct Accepted {
    pub value: Value,
    pub read_at: f64,
    pub visible: bool,
}

/// The accepted values of one moment, by name, in Python's order. A copy costs nothing.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Snapshot(Arc<Vec<(&'static str, Accepted)>>);

impl Snapshot {
    pub fn of(values: Vec<(&'static str, Accepted)>) -> Self {
        Self(Arc::new(values))
    }

    pub fn get(&self, name: &str) -> Option<&Accepted> {
        self.0.iter().find(|(its, _)| *its == name).map(|(_, accepted)| accepted)
    }

    pub fn value(&self, name: &str) -> Option<&Value> {
        Some(&self.get(name)?.value)
    }

    pub fn iter(&self) -> impl Iterator<Item = (&'static str, &Accepted)> {
        self.0.iter().map(|(name, accepted)| (*name, accepted))
    }

    /// The same with these beside them; one of the same name takes the older one's place.
    pub fn with(&self, more: Vec<(&'static str, Accepted)>) -> Self {
        if more.is_empty() {
            return self.clone();
        }
        let mut all = self.0.to_vec();
        for (name, accepted) in more {
            match all.iter_mut().find(|(its, _)| *its == name) {
                Some(old) => old.1 = accepted,
                None => all.push((name, accepted)),
            }
        }
        Self::of(all)
    }
}
