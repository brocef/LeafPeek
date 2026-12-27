//! A value as the database holds it. SQLite lets a column of numbers hold a text, and a damaged record does: LeafPeek shows a dash for it, and
//! nothing else goes wrong. So what is only passed on is kept as it is, and what is reckoned with is asked for as a number.

use std::cmp::Ordering;

#[derive(Debug, Clone, Default)]
pub enum Field {
    #[default]
    Null,
    Int(i64),
    Real(f64),
    Text(String),
}

impl Field {
    pub fn is_null(&self) -> bool {
        matches!(self, Self::Null)
    }

    /// The whole number that it is, nothing for all else.
    pub fn whole(&self) -> Option<i64> {
        match self {
            Self::Int(number) => Some(*number),
            _ => None,
        }
    }

    /// The number that it is, nothing for all else.
    pub fn number(&self) -> Option<f64> {
        match self {
            Self::Int(number) => Some(*number as f64),
            Self::Real(number) => Some(*number),
            _ => None,
        }
    }

    pub fn text(&self) -> Option<&str> {
        match self {
            Self::Text(text) => Some(text),
            _ => None,
        }
    }

    /// How SQLite orders what a column can hold: nothing, then numbers, then texts. Follows `_order` in `names.py`.
    pub fn order(&self, other: &Self) -> Ordering {
        match (self, other) {
            (Self::Int(one), Self::Int(two)) => one.cmp(two),
            (Self::Text(one), Self::Text(two)) => one.cmp(two),
            _ => match (self.number(), other.number()) {
                (Some(one), Some(two)) => one.partial_cmp(&two).unwrap_or(Ordering::Equal),
                _ => self.kind().cmp(&other.kind()),
            },
        }
    }

    fn kind(&self) -> u8 {
        match self {
            Self::Null => 0,
            Self::Int(_) | Self::Real(_) => 1,
            Self::Text(_) => 2,
        }
    }
}

/// As in Python, 3 and 3.0 are the same.
impl PartialEq for Field {
    fn eq(&self, other: &Self) -> bool {
        self.order(other) == Ordering::Equal
    }
}

impl From<Option<i64>> for Field {
    fn from(number: Option<i64>) -> Self {
        number.map_or(Self::Null, Self::Int)
    }
}

impl From<&str> for Field {
    fn from(text: &str) -> Self {
        Self::Text(text.to_owned())
    }
}

/// A price for one item, or a moment, as part of a key: two are the same when their numbers are.
#[derive(Debug, Clone, Copy)]
pub struct Exact(pub f64);

impl Exact {
    /// 0 and -0 are one number.
    fn bits(self) -> u64 {
        if self.0 == 0.0 { 0 } else { self.0.to_bits() }
    }
}

impl PartialEq for Exact {
    fn eq(&self, other: &Self) -> bool {
        self.bits() == other.bits()
    }
}

impl Eq for Exact {}

impl std::hash::Hash for Exact {
    fn hash<H: std::hash::Hasher>(&self, state: &mut H) {
        self.bits().hash(state);
    }
}

impl PartialOrd for Exact {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl Ord for Exact {
    fn cmp(&self, other: &Self) -> Ordering {
        if self == other { Ordering::Equal } else { self.0.total_cmp(&other.0) }
    }
}

/// A number with a fraction as Python's `json` writes it: the fewest digits that give it back, and an exponent below 0.0001 and from 10^16 on.
pub fn written(number: f64) -> String {
    let size = number.abs();
    if number.is_nan() {
        return "NaN".to_owned();
    }
    if number.is_infinite() {
        return if number > 0.0 { "Infinity" } else { "-Infinity" }.to_owned();
    }
    if size == 0.0 || (1e-4..1e16).contains(&size) {
        return format!("{number:?}");
    }
    let text = format!("{number:e}");
    let (digits, exponent) = text.split_once('e').unwrap_or((&text, "0"));
    let (sign, exponent) = exponent.strip_prefix('-').map_or(('+', exponent), |less| ('-', less));
    format!("{digits}e{sign}{exponent:0>2}")
}

#[cfg(test)]
mod tests {
    use super::{Exact, Field, written};

    #[test]
    fn numbers_are_written_as_python_writes_them() {
        let said = [
            (800.0, "800.0"),
            (0.1, "0.1"),
            (1e16, "1e+16"),
            (9_999_999_999_999_998.0, "9999999999999998.0"),
            (0.0001, "0.0001"),
            (0.00001, "1e-05"),
            (1.5e-7, "1.5e-07"),
            (1e100, "1e+100"),
            (-0.0, "-0.0"),
        ];
        for (number, text) in said {
            assert_eq!(written(number), text);
        }
    }

    #[test]
    fn a_text_comes_after_every_number_and_3_is_3() {
        assert!(Field::from("3").order(&Field::Int(900)).is_gt() && Field::Null.order(&Field::Real(-1.0)).is_lt());
        assert_eq!(Field::Int(3), Field::Real(3.0));
        assert_eq!(Exact(0.0), Exact(-0.0));
    }
}
