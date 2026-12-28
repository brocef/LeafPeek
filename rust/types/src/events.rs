//! What the engine accepted and what it tells: its events and the current values, before they are written for a plugin.
//!
//! What a plugin gets of them is in `protocol`.

use crate::{Json, Object, ToJson, Value};

/// Values that belong together, by their names and in their order, such as `exp`, `exp_percent` and `exp_format`. None is a value that was not read,
/// or that is not known. It takes the place of the dictionaries that Python's group checks are given.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Values(pub Vec<(&'static str, Option<Value>)>);

impl Values {
    /// The value of this name; None also when it is there and not known.
    pub fn get(&self, name: &str) -> Option<&Value> {
        self.0.iter().find(|(own, _)| *own == name)?.1.as_ref()
    }

    /// Whether the name is there, known or not.
    pub fn has(&self, name: &str) -> bool {
        self.0.iter().any(|(own, _)| *own == name)
    }

    /// Sets a value. One that is there keeps its place.
    pub fn set(&mut self, name: &'static str, value: Option<Value>) {
        match self.0.iter_mut().find(|(own, _)| *own == name) {
            Some((_, old)) => *old = value,
            None => self.0.push((name, value)),
        }
    }

    pub fn names(&self) -> impl Iterator<Item = &'static str> {
        self.0.iter().map(|(name, _)| *name)
    }
}

/// One thing that an event says. Python has any value there; here each kind is named.
#[derive(Debug, Clone, PartialEq)]
pub enum Data {
    /// Python's None, such as `old` of a value that is accepted for the first time.
    Nothing,
    Truth(bool),
    Whole(i64),
    Fraction(f64),
    Text(String),
    /// Whole numbers, such as a size or an item's IDs.
    Numbers(Vec<i64>),
    /// How many of each, such as the events that were dropped, by their kind.
    Counts(Vec<(&'static str, i64)>),
    /// `old` and `new` of `value_changed`.
    Values(Values),
    /// One value by itself, such as the character's name of a stint that ended.
    Value(Value),
}

impl Data {
    pub fn truth(&self) -> Option<bool> {
        if let Self::Truth(found) = self { Some(*found) } else { None }
    }

    pub fn whole(&self) -> Option<i64> {
        if let Self::Whole(found) = self { Some(*found) } else { None }
    }

    pub fn text(&self) -> Option<&str> {
        if let Self::Text(found) = self { Some(found) } else { None }
    }

    pub fn values(&self) -> Option<&Values> {
        if let Self::Values(found) = self { Some(found) } else { None }
    }
}

macro_rules! from {
    ($($kind:ty => $one:ident)*) => {$(
        impl From<$kind> for Data {
            fn from(value: $kind) -> Self {
                Self::$one(value.into())
            }
        }
    )*};
}

from!(bool => Truth i64 => Whole f64 => Fraction &str => Text String => Text crate::Word => Text Vec<i64> => Numbers Values => Values Value => Value);

/// None is `Nothing`.
impl<T: Into<Data>> From<Option<T>> for Data {
    fn from(value: Option<T>) -> Self {
        value.map_or(Self::Nothing, Into::into)
    }
}

impl ToJson for Values {
    fn to_json(&self) -> Json {
        Json::Object(self.0.iter().map(|(name, value)| (*name, value.to_json())).collect())
    }
}

impl ToJson for Data {
    fn to_json(&self) -> Json {
        match self {
            Self::Nothing => Json::Null,
            Self::Truth(truth) => truth.to_json(),
            Self::Whole(number) => number.to_json(),
            Self::Fraction(number) => number.to_json(),
            Self::Text(text) => text.to_json(),
            Self::Numbers(numbers) => numbers.to_json(),
            Self::Counts(counts) => Json::Object(counts.iter().map(|(name, count)| (*name, Json::Whole(*count))).collect()),
            Self::Values(values) => values.to_json(),
            Self::Value(value) => value.to_json(),
        }
    }
}

/// An event of the engine or of a helper. Follows `leafpeek.engine.state.Event`.
#[derive(Debug, Clone, PartialEq)]
pub struct Event {
    pub kind: &'static str,
    pub stint: i64,
    pub time: f64,
    pub sequence: i64,
    /// What it says, by name and in this order.
    pub data: Vec<(&'static str, Data)>,
    /// It happens many times a minute, which affects how many can wait. Plugins are not told.
    pub frequent: bool,
}

impl Event {
    pub fn get(&self, name: &str) -> Option<&Data> {
        self.data.iter().find(|(own, _)| *own == name).map(|(_, data)| data)
    }
}

/// As a plugin gets it: without `frequent`. Follows the message `event` in `leafpeek.host.plugins.Running.step`.
impl ToJson for Event {
    fn to_json(&self) -> Json {
        Object::new()
            .with("kind", self.kind)
            .with("stint", self.stint)
            .with("time", self.time)
            .with("sequence", self.sequence)
            .with("data", Json::Object(self.data.iter().map(|(name, data)| (*name, data.to_json())).collect()))
            .into()
    }
}

/// The current value of one name. Follows `leafpeek.engine.state.Accepted`.
#[derive(Debug, Clone, PartialEq)]
pub struct Accepted {
    /// Python's None is None here too.
    pub value: Option<Value>,
    pub read_at: f64,
    pub visible: bool,
}

impl ToJson for Accepted {
    fn to_json(&self) -> Json {
        Object::new().with("value", self.value.to_json()).with("read_at", self.read_at).with("visible", self.visible).into()
    }
}

/// All current values, in the order in which plugins get them. Follows the answer of `GameState.snapshot`.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Snapshot(pub Vec<(&'static str, Accepted)>);

impl Snapshot {
    pub fn get(&self, name: &str) -> Option<&Accepted> {
        self.0.iter().find(|(own, _)| *own == name).map(|(_, accepted)| accepted)
    }
}

impl ToJson for Snapshot {
    fn to_json(&self) -> Json {
        Json::Object(self.0.iter().map(|(name, accepted)| (*name, accepted.to_json())).collect())
    }
}
