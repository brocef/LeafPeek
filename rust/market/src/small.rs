//! A small map that keeps its entries in the order in which they came, as Python's dictionaries do. Unlike `ordered`, entries can be taken out of it, and a
//! key can have a number with a fraction in it.
//!
//! In a few places of the Market Analyzer that order decides: which of two readings at the same moment is the later one, and in which order a visit's rows are
//! written to the database. The maps here hold some twenty entries at most, so looking through them all is as quick as any other way.

/// An entry that is given a new value keeps its place; one that was taken out and comes back stands at the end.
#[derive(Debug, Clone)]
pub struct Ordered<K, V> {
    entries: Vec<(K, V)>,
}

impl<K, V> Default for Ordered<K, V> {
    fn default() -> Self {
        Self { entries: Vec::new() }
    }
}

impl<K: PartialEq, V> Ordered<K, V> {
    pub fn get(&self, key: &K) -> Option<&V> {
        self.entries.iter().find(|(one, _)| one == key).map(|(_, value)| value)
    }

    pub fn get_mut(&mut self, key: &K) -> Option<&mut V> {
        self.entries.iter_mut().find(|(one, _)| one == key).map(|(_, value)| value)
    }

    pub fn contains(&self, key: &K) -> bool {
        self.get(key).is_some()
    }

    pub fn insert(&mut self, key: K, value: V) {
        match self.get_mut(&key) {
            Some(place) => *place = value,
            None => self.entries.push((key, value)),
        }
    }

    pub fn remove(&mut self, key: &K) -> Option<V> {
        let at = self.entries.iter().position(|(one, _)| one == key)?;
        Some(self.entries.remove(at).1)
    }

    pub fn retain(&mut self, mut keep: impl FnMut(&K, &V) -> bool) {
        self.entries.retain(|(key, value)| keep(key, value));
    }

    pub fn clear(&mut self) {
        self.entries.clear();
    }

    pub fn len(&self) -> usize {
        self.entries.len()
    }

    pub fn is_empty(&self) -> bool {
        self.entries.is_empty()
    }

    pub fn iter(&self) -> impl DoubleEndedIterator<Item = (&K, &V)> {
        self.entries.iter().map(|(key, value)| (key, value))
    }

    pub fn keys(&self) -> impl DoubleEndedIterator<Item = &K> {
        self.entries.iter().map(|(key, _)| key)
    }

    pub fn values(&self) -> impl DoubleEndedIterator<Item = &V> {
        self.entries.iter().map(|(_, value)| value)
    }

    pub fn values_mut(&mut self) -> impl Iterator<Item = &mut V> {
        self.entries.iter_mut().map(|(_, value)| value)
    }
}

/// Two are equal when they hold the same, in whatever order.
impl<K: PartialEq, V: PartialEq> PartialEq for Ordered<K, V> {
    fn eq(&self, other: &Self) -> bool {
        self.len() == other.len() && self.iter().all(|(key, value)| other.get(key) == Some(value))
    }
}

impl<K: PartialEq, V> FromIterator<(K, V)> for Ordered<K, V> {
    fn from_iter<I: IntoIterator<Item = (K, V)>>(entries: I) -> Self {
        let mut found = Self::default();
        for (key, value) in entries {
            found.insert(key, value);
        }
        found
    }
}

/// How many there are of each, as Python's `Counter`: also a count of 0 is an entry.
#[derive(Debug, Clone)]
pub struct Counted<K>(Ordered<K, i64>);

impl<K> Default for Counted<K> {
    fn default() -> Self {
        Self(Ordered::default())
    }
}

/// Python's rule: one that is counted 0 times is the same as one that is missing.
impl<K: PartialEq + Clone> PartialEq for Counted<K> {
    fn eq(&self, other: &Self) -> bool {
        self.iter().all(|(one, times)| other.count(one) == times) && other.iter().all(|(one, times)| self.count(one) == times)
    }
}

impl<K: PartialEq + Clone> Counted<K> {
    pub fn of(them: impl IntoIterator<Item = K>) -> Self {
        let mut found = Self::default();
        for one in them {
            found.add(one, 1);
        }
        found
    }

    pub fn count(&self, one: &K) -> i64 {
        self.0.get(one).copied().unwrap_or(0)
    }

    pub fn contains(&self, one: &K) -> bool {
        self.0.contains(one)
    }

    pub fn set(&mut self, one: K, times: i64) {
        self.0.insert(one, times);
    }

    pub fn add(&mut self, one: K, times: i64) {
        match self.0.get_mut(&one) {
            Some(count) => *count += times,
            None => self.0.insert(one, times),
        }
    }

    /// Raises a count to this one, if it is lower. One that was not there is there afterwards.
    pub fn at_least(&mut self, one: K, times: i64) {
        let before = self.count(&one);
        self.0.insert(one, before.max(times));
    }

    /// Of each the smaller count, without those that are missing from either: Python's `&`.
    pub fn common(&self, other: &Self) -> Self {
        Self(self.iter().map(|(one, times)| (one, times.min(other.count(one)))).filter(|(_, times)| *times > 0).map(|(one, times)| (one.clone(), times)).collect())
    }

    /// Each as often as it was counted.
    pub fn elements(&self) -> impl Iterator<Item = &K> {
        self.iter().flat_map(|(one, times)| std::iter::repeat_n(one, usize::try_from(times).unwrap_or(0)))
    }

    pub fn retain(&mut self, mut keep: impl FnMut(&K, i64) -> bool) {
        self.0.retain(|one, times| keep(one, *times));
    }

    pub fn clear(&mut self) {
        self.0.clear();
    }

    pub fn len(&self) -> usize {
        self.0.len()
    }

    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    pub fn iter(&self) -> impl DoubleEndedIterator<Item = (&K, i64)> {
        self.0.iter().map(|(one, times)| (one, *times))
    }

    pub fn keys(&self) -> impl DoubleEndedIterator<Item = &K> {
        self.0.keys()
    }
}
