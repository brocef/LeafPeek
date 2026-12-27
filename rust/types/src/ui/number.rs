//! A number in a drawing.

use super::check::{BIGGEST, within};
use crate::Json;

/// A whole one is written without a fraction, as Python's `int`, and any other with one, as `float`.
#[derive(Debug, Clone, Copy)]
pub enum Number {
    Whole(i64),
    Fraction(f64),
}

impl Number {
    pub fn value(self) -> f64 {
        match self {
            Self::Whole(number) => number as f64,
            Self::Fraction(number) => number,
        }
    }

    /// One that a part may hold; None for anything else (true and false, too large, not finite, not a number).
    pub(super) fn of(value: &Json) -> Option<Self> {
        Self::at_most(value, BIGGEST)
    }

    /// The same for one at most so far from 0.
    pub(super) fn at_most(value: &Json, most: i64) -> Option<Self> {
        within(value, most).map(|number| value.whole().map_or(Self::Fraction(number), Self::Whole))
    }
}

/// 1 and 1.0 are equal, as in Python.
impl PartialEq for Number {
    fn eq(&self, other: &Self) -> bool {
        match (self, other) {
            (Self::Whole(one), Self::Whole(other)) => one == other,
            _ => self.value() == other.value(),
        }
    }
}

impl From<i64> for Number {
    fn from(number: i64) -> Self {
        Self::Whole(number)
    }
}

impl From<f64> for Number {
    fn from(number: f64) -> Self {
        Self::Fraction(number)
    }
}

impl From<Number> for Json {
    fn from(number: Number) -> Self {
        match number {
            Number::Whole(number) => number.into(),
            Number::Fraction(number) => number.into(),
        }
    }
}
