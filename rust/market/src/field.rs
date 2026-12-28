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

/// `one / other` of two whole numbers as Python has it: the fraction nearest to the true quotient, also where a number is too large for a fraction of its own.
/// Nothing for a division by 0.
pub fn divided(one: i64, other: i64) -> Option<f64> {
    const EXACT: u64 = 1 << 53;
    if other == 0 {
        return None;
    }
    if one.unsigned_abs() <= EXACT && other.unsigned_abs() <= EXACT {
        return Some(one as f64 / other as f64);
    }
    // more digits than needed, and a last one that says whether anything was left: then it is rounded once
    let (above, below) = (u128::from(one.unsigned_abs()), u128::from(other.unsigned_abs()));
    let room = above.leading_zeros().min(127);
    let quotient = ((above << room) / below) | u128::from((above << room) % below != 0);
    let found = quotient as f64 / 2.0_f64.powi(room.cast_signed());
    Some(if (one < 0) == (other < 0) { found } else { -found })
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

#[cfg(test)]
mod tests {
    use super::{Exact, Field, divided};

    /// The answers are Python's.
    #[test]
    fn a_quotient_is_rounded_once() {
        assert_eq!(divided(9_007_199_254_740_993, 100), Some(90_071_992_547_409.94));
        assert_eq!(divided(-9_223_372_036_854_775_807, 3), Some(-3_074_457_345_618_258_400.0));
        assert_eq!((divided(1, 9_223_372_036_854_775_807), divided(7, 2), divided(7, 0)), (Some(1.084_202_172_485_504_4e-19), Some(3.5), None));
    }

    #[test]
    fn a_text_comes_after_every_number_and_3_is_3() {
        assert!(Field::from("3").order(&Field::Int(900)).is_gt() && Field::Null.order(&Field::Real(-1.0)).is_lt());
        assert_eq!(Field::Int(3), Field::Real(3.0));
        assert_eq!(Exact(0.0), Exact(-0.0));
    }
}
