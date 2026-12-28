//! How many of each item were sold, by its name and its price for one. It follows what Python's `Counter` does with two of them, also in which order
//! the items stand afterwards, since the database gets them in that order.

use python::Json;

use crate::field::Exact;
use crate::ordered::Ordered;
use crate::rows::Sale;

/// An item, by its name and its price for one.
pub type Sold = (String, Exact);

#[derive(Debug, Clone, Default)]
pub struct Counts(Ordered<Sold, i64>);

/// One that is counted 0 times is the same as one that is missing.
impl PartialEq for Counts {
    fn eq(&self, other: &Self) -> bool {
        self.iter().all(|(one, times)| other.of(one) == times) && other.iter().all(|(one, times)| self.of(one) == times)
    }
}

impl Counts {
    /// Follows `_counts`.
    pub fn sold<'a>(sales: impl IntoIterator<Item = &'a Sale>) -> Self {
        let mut found = Self::default();
        for sale in sales {
            found.add((sale.name.clone(), Exact(sale.each)), sale.items);
        }
        found
    }

    pub fn of(&self, one: &Sold) -> i64 {
        self.0.get(one).copied().unwrap_or(0)
    }

    pub fn add(&mut self, one: Sold, items: i64) {
        *self.0.or_default(one) += items;
    }

    pub fn iter(&self) -> impl Iterator<Item = (&Sold, i64)> {
        self.0.iter().map(|(one, items)| (one, *items))
    }

    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    /// Those of which there is one at least.
    fn above_0(them: impl Iterator<Item = (Sold, i64)>) -> Self {
        Self(them.filter(|(_, items)| *items > 0).collect())
    }

    fn joined(&self, other: &Self, both: impl Fn(i64, i64) -> i64) -> Self {
        let mine = self.iter().map(|(one, items)| (one.clone(), both(items, other.of(one))));
        Self::above_0(mine.chain(other.iter().filter(|(one, _)| !self.0.contains(*one)).map(|(one, items)| (one.clone(), items))))
    }

    /// Of each the larger number: Python's `|`.
    #[must_use]
    pub fn most(&self, other: &Self) -> Self {
        self.joined(other, i64::max)
    }

    /// Of each both numbers together: Python's `+`.
    #[must_use]
    pub fn and(&self, other: &Self) -> Self {
        self.joined(other, |one, two| one + two)
    }

    /// Less those of the other, which can leave some below 0.
    #[must_use]
    pub fn less(&self, other: &Self) -> Self {
        let mut found = self.clone();
        for (one, items) in other.iter() {
            found.add(one.clone(), -items);
        }
        found
    }

    /// Without those of which none is left: Python's unary `+`.
    #[must_use]
    pub fn left(&self) -> Self {
        Self::above_0(self.iter().map(|(one, items)| (one.clone(), items)))
    }

    /// By name and price.
    pub fn sorted(&self) -> Vec<(Sold, i64)> {
        let mut found: Vec<(Sold, i64)> = self.iter().map(|(one, items)| (one.clone(), items)).collect();
        found.sort();
        found
    }

    /// As the table `counted` has them.
    pub fn written(&self) -> String {
        Json::List(self.iter().map(|((name, each), items)| Json::List(vec![Json::Text(name.clone()), Json::Fraction(each.0), Json::Whole(items)])).collect()).dumps(false)
    }

    /// What `written` gave, or nothing where the record is damaged.
    pub fn read(text: &str) -> Option<Self> {
        let read = |one: &Json| match one.list()? {
            [name, each, items] => Some(((name.text()?.to_owned(), Exact(each.number()?)), whole(items)?)),
            _ => None,
        };
        Json::parse(text).ok()?.list()?.iter().map(read).collect::<Option<Ordered<_, _>>>().map(Self)
    }
}

/// A whole number, also one that is written with a fraction of 0.
pub fn whole(one: &Json) -> Option<i64> {
    match one {
        Json::Whole(number) => Some(*number),
        Json::Truth(truth) => Some((*truth).into()),
        Json::Fraction(number) if number.fract() == 0.0 && number.abs() < 9e15 => Some(*number as i64),
        _ => None,
    }
}
