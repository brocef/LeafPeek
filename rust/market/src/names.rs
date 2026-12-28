//! What the store keeps in memory of all visits, so that a new one makes nobody read the others again: for each item's name its ID, its category,
//! when it was last seen and how often, and how many visits there are. Follows `names.py`.
//!
//! A visit is written again and again while its shop is open, and once more when the shop is seen again soon after. A lowest, a highest and a last
//! sight cannot take a visit back, so only the older visits are summed up. The newest ones stand by themselves, each to be replaced.

use std::cmp::Ordering;
use std::collections::BTreeMap;

use crate::field::Field;
use crate::ordered::Ordered;

/// Visits that stand by themselves: more than anybody opens in the few minutes in which a visit can go on.
pub const APART: usize = 100;

/// What the records say of one item's name, or of the name in one visit.
#[derive(Debug, Clone, PartialEq)]
pub struct Name {
    /// The lowest and the highest ID that its records give: two different ones say that several items have the name.
    pub low: Field,
    pub high: Field,
    /// "" when not known.
    pub category: Field,
    /// When it was last seen.
    pub seen: f64,
    /// Its listings: alike rows of a visit are one.
    pub records: i64,
    pub rows: i64,
}

impl Name {
    /// The item's ID, or nothing where the records give none, or two.
    pub fn id(&self) -> Field {
        if self.low == self.high { self.low.clone() } else { Field::Null }
    }

    /// Both together. Follows `Name.__add__`.
    #[must_use]
    pub fn and(&self, other: &Self) -> Self {
        let (low, high) = match (&self.low, &other.low) {
            (Field::Null, _) => (other.low.clone(), other.high.clone()),
            (_, Field::Null) => (self.low.clone(), self.high.clone()),
            _ => (first(&self.low, &other.low, Ordering::Less), first(&self.high, &other.high, Ordering::Greater)),
        };
        Self {
            low,
            high,
            category: first(&self.category, &other.category, Ordering::Greater),
            seen: if other.seen > self.seen { other.seen } else { self.seen },
            records: self.records + other.records,
            rows: self.rows + other.rows,
        }
    }
}

/// The first of the two, unless the other one is `wanted` against it: Python's `min` and `max` by `_order`, which take the first of equal ones.
fn first(one: &Field, other: &Field, wanted: Ordering) -> Field {
    if other.order(one) == wanted { other.clone() } else { one.clone() }
}

/// Names in the order in which they were first met.
pub type ByName = Ordered<String, Name>;

/// Adds the names of a visit to what is there. Follows `summed`.
fn sum(names: &ByName, into: &mut ByName) {
    for (name, one) in names.iter() {
        match into.get_mut(name) {
            Some(kept) => *kept = kept.and(one),
            None => into.insert(name.clone(), one.clone()),
        }
    }
}

/// Everything that the store knows of all visits without reading them again.
#[derive(Debug, Clone)]
pub struct Names {
    /// Of all visits before `newest`.
    older: ByName,
    /// By the visit's number, the first one first.
    newest: BTreeMap<i64, ByName>,
    pub visits: i64,
    pub records: i64,
    pub rows: i64,
    apart: usize,
}

impl Names {
    /// `apart`: how many visits stand by themselves, `APART` but in a test.
    pub fn new(older: ByName, newest: BTreeMap<i64, ByName>, visits: i64, apart: usize) -> Self {
        let mut made = Self { older, newest, visits, records: 0, rows: 0, apart };
        made.count();
        made
    }

    /// Takes in a visit as it was just stored. False when that cannot be done, since it is summed up with others: then all have to be read again.
    pub fn write(&mut self, visit: i64, names: ByName) -> bool {
        if !self.newest.contains_key(&visit) {
            if self.newest.last_key_value().is_some_and(|(&last, _)| visit < last) {
                return false;
            }
            self.visits += 1;
        }
        self.newest.insert(visit, names);
        while self.newest.len() > self.apart {
            let Some((_, first)) = self.newest.pop_first() else { break };
            sum(&first, &mut self.older);
        }
        self.count();
        true
    }

    /// Every name with what all visits say of it.
    pub fn every(&self) -> ByName {
        let mut found = self.older.clone();
        for names in self.newest.values() {
            sum(names, &mut found);
        }
        found
    }

    fn count(&mut self) {
        let every = || std::iter::once(&self.older).chain(self.newest.values()).flat_map(ByName::values);
        let (records, rows) = (every().map(|one| one.records).sum(), every().map(|one| one.rows).sum());
        (self.records, self.rows) = (records, rows);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// As `test_a_name_s_records_can_hold_texts_for_numbers`.
    #[test]
    fn a_name_s_records_can_hold_texts_for_numbers() {
        let name = |low: Field, high: Field, category: &str, seen, records, rows| Name { low, high, category: category.into(), seen, records, rows };
        let one = name(Field::Int(3), Field::Int(7), "Etc", 1.0, 1, 2);
        let other = name("x".into(), "x".into(), "", 2.0, 1, 1);
        let neither = name(Field::Null, Field::Null, "", 0.0, 1, 1);
        let both = name(Field::Int(3), "x".into(), "Etc", 2.0, 2, 3);
        assert_eq!((one.and(&other), other.and(&one)), (both.clone(), both));
        assert_eq!((one.and(&neither).id(), neither.and(&other).id(), neither.id()), (Field::Null, "x".into(), Field::Null));
    }
}
