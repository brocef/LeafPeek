//! What a YAML file holds.

use std::cmp::Ordering;
use std::collections::{HashMap, HashSet};
use std::fmt;

/// The number of an item in its `Data`.
pub type Id = usize;

/// The most digits of a whole number that Python turns into text or reads from it (`sys.get_int_max_str_digits()`).
pub const MOST_DIGITS: usize = 4300;

/// All that a file holds. Lists and mappings name what they hold by its number, so that one list can stand in several places, or hold itself, as
/// YAML's aliases allow.
#[derive(Debug, Clone, Default)]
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
    Date(Date),
    DateTime(DateTime),
    List(Vec<Id>),
    /// Names and values in the order written; no name stands twice, and none is a list or a mapping.
    Map(Vec<(Id, Id)>),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Date {
    pub year: i64,
    pub month: i64,
    pub day: i64,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct DateTime {
    pub date: Date,
    pub hour: i64,
    pub minute: i64,
    pub second: i64,
    pub microsecond: i64,
    /// Minutes from UTC; None when the text names no zone.
    pub offset: Option<i64>,
}

/// As Python's `str`: 2026-12-27.
impl fmt::Display for Date {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(to, "{:04}-{:02}-{:02}", self.year, self.month, self.day)
    }
}

/// As Python's `str`: 2026-12-27 01:00:00.123456+05:30.
impl fmt::Display for DateTime {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(to, "{} {:02}:{:02}:{:02}", self.date, self.hour, self.minute, self.second)?;
        if self.microsecond != 0 {
            write!(to, ".{:06}", self.microsecond)?;
        }
        match self.offset {
            Some(offset) => write!(to, "{}{:02}:{:02}", if offset < 0 { '-' } else { '+' }, offset.abs() / 60, offset.abs() % 60),
            None => Ok(()),
        }
    }
}

impl DateTime {
    /// Microseconds since a day long ago, in UTC where a zone is known. Two times of different zones are equal in Python when they are the same moment.
    fn moment(&self) -> i64 {
        let Date { year, month, day } = self.date;
        let (year, month) = if month > 2 { (year, month - 3) } else { (year - 1, month + 9) };
        let days = 365 * year + year.div_euclid(4) - year.div_euclid(100) + year.div_euclid(400) + (153 * month + 2) / 5 + day;
        ((days * 24 + self.hour) * 60 + self.minute - self.offset.unwrap_or(0)) * 60_000_000 + self.second * 1_000_000 + self.microsecond
    }
}

/// A whole number of any size, as Python has them: its digits without zeros in front, and whether it is below zero.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Whole {
    pub negative: bool,
    pub digits: String,
}

impl fmt::Display for Whole {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(to, "{}{}", if self.negative { "-" } else { "" }, self.digits)
    }
}

impl From<i64> for Whole {
    fn from(number: i64) -> Self {
        Self { negative: number < 0, digits: number.unsigned_abs().to_string() }
    }
}

impl Whole {
    /// The number with these digits.
    pub fn new(negative: bool, digits: &str) -> Self {
        let digits = digits.trim_start_matches('0');
        if digits.is_empty() { Self::from(0) } else { Self { negative, digits: digits.to_string() } }
    }

    /// Whether Python refuses to turn it into text. Of such a number only this is known here, not its digits.
    pub fn too_long(&self) -> bool {
        self.digits.len() > MOST_DIGITS
    }

    /// A number that is too long, when nobody needs to know which.
    pub(crate) fn some_too_long(negative: bool) -> Self {
        Self { negative, digits: format!("1{}", "0".repeat(MOST_DIGITS)) }
    }

    /// The nearest number with a fraction, or None when it is too large for one: Python's `float(number)`.
    pub fn to_float(&self) -> Option<f64> {
        self.to_string().parse().ok().filter(|number: &f64| number.is_finite())
    }

    pub fn to_i64(&self) -> Option<i64> {
        self.to_string().parse().ok()
    }

    /// The number without its fraction. None for infinity and what is no number.
    pub fn of_float(number: f64) -> Option<Self> {
        number.is_finite().then(|| Self::new(number < 0.0, &format!("{:.0}", number.trunc().abs())))
    }

    /// Exactly, as Python compares the two kinds; None when the other is no number.
    pub fn compare(&self, number: f64) -> Option<Ordering> {
        match Self::of_float(number) {
            Some(whole) => Some(self.cmp(&whole).then(0.0f64.partial_cmp(&number.fract())?)),
            None => 0.0f64.partial_cmp(&number),
        }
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

/// What makes two names of a mapping the same one in Python, where 1, 1.0 and true are equal.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub(crate) enum Name {
    Null,
    Whole(Whole),
    /// The bits of a number with a fraction, of infinity, or of "not a number", which PyYAML always gives as the same object.
    Float(u64),
    Text(String),
    Date(Date),
    Time(i64, bool),
}

impl Item {
    /// None for a list or a mapping, which cannot be a name.
    pub(crate) fn name(&self) -> Option<Name> {
        Some(match self {
            Self::Null => Name::Null,
            Self::Bool(value) => Name::Whole(i64::from(*value).into()),
            Self::Whole(value) => Name::Whole(value.clone()),
            Self::Float(value) => match Whole::of_float(*value) {
                Some(whole) if value.fract() == 0.0 => Name::Whole(whole),
                _ => Name::Float(value.to_bits()),
            },
            Self::Text(value) => Name::Text(value.clone()),
            Self::Date(value) => Name::Date(*value),
            Self::DateTime(value) => Name::Time(value.moment(), value.offset.is_some()),
            Self::List(_) | Self::Map(_) => return None,
        })
    }

    /// Whether Python finds two plain values equal (`==`): 1 equals 1.0 and true.
    pub fn same(&self, other: &Self) -> bool {
        self.name().is_some_and(|name| Some(name) == other.name())
    }
}

impl Data {
    pub fn get(&self, id: Id) -> &Item {
        self.items.get(id).unwrap_or(&Item::Null)
    }

    pub fn root(&self) -> &Item {
        self.get(self.root)
    }

    /// The names and values of a mapping; nothing for anything else.
    pub fn pairs(&self, id: Id) -> &[(Id, Id)] {
        if let Item::Map(pairs) = self.get(id) { pairs } else { &[] }
    }

    /// The value under this name in a mapping.
    pub fn value(&self, map: Id, name: &str) -> Option<Id> {
        self.pairs(map).iter().find(|&&(key, _)| matches!(self.get(key), Item::Text(text) if text == name)).map(|&(_, value)| value)
    }

    pub fn add(&mut self, item: Item) -> Id {
        self.items.push(item);
        self.items.len() - 1
    }

    /// Whether Python finds the two equal (`==`). The order of a mapping's names does not count. Each pair of lists is compared once, however often it
    /// stands in them.
    pub fn equal(&self, one: Id, others: &Self, other: Id) -> bool {
        let (mut waiting, mut seen) = (vec![(one, other)], HashSet::new());
        while let Some((one, other)) = waiting.pop() {
            match (self.get(one), others.get(other)) {
                (Item::List(ours), Item::List(theirs)) => {
                    if ours.len() != theirs.len() {
                        return false;
                    }
                    if seen.insert((one, other)) {
                        waiting.extend(ours.iter().copied().zip(theirs.iter().copied()));
                    }
                }
                (Item::Map(ours), Item::Map(theirs)) => {
                    if ours.len() != theirs.len() {
                        return false;
                    }
                    if seen.insert((one, other)) {
                        let named: HashMap<_, _> = theirs.iter().map(|&(name, value)| (others.get(name).name(), value)).collect();
                        for &(name, value) in ours {
                            let Some(&theirs) = named.get(&self.get(name).name()) else { return false };
                            waiting.push((value, theirs));
                        }
                    }
                }
                (ours, theirs) => {
                    if !ours.same(theirs) {
                        return false;
                    }
                }
            }
        }
        true
    }
}
