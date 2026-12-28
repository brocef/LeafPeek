//! Values by their names, in the order in which the names came, as in a Python dictionary: `overlay.json` is written in that order, and what is
//! kept clear is looked at in it.

#[derive(Debug, Clone, PartialEq)]
pub struct Ordered<V>(Vec<(String, V)>);

impl<V> Default for Ordered<V> {
    fn default() -> Self {
        Self(Vec::new())
    }
}

impl<V> Ordered<V> {
    pub fn get(&self, name: &str) -> Option<&V> {
        self.0.iter().find(|(one, _)| one == name).map(|(_, value)| value)
    }

    /// Sets a value. A name that is there keeps its place.
    pub fn set(&mut self, name: &str, value: V) {
        match self.0.iter_mut().find(|(one, _)| one == name) {
            Some((_, old)) => *old = value,
            None => self.0.push((name.to_string(), value)),
        }
    }

    pub fn iter(&self) -> impl Iterator<Item = (&str, &V)> {
        self.0.iter().map(|(name, value)| (name.as_str(), value))
    }

    pub(crate) fn iter_mut(&mut self) -> impl Iterator<Item = (&str, &mut V)> {
        self.0.iter_mut().map(|(name, value)| (name.as_str(), value))
    }

    /// Takes out what is not wanted. A name that comes again later stands at the end then.
    pub(crate) fn retain(&mut self, mut wanted: impl FnMut(&V) -> bool) {
        self.0.retain(|(_, value)| wanted(value));
    }

    pub fn len(&self) -> usize {
        self.0.len()
    }

    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }
}

impl<V: Default> Ordered<V> {
    /// The value of this name, made when there is none.
    pub(crate) fn entry(&mut self, name: &str) -> &mut V {
        let at = self.0.iter().position(|(one, _)| one == name).unwrap_or_else(|| {
            self.0.push((name.to_string(), V::default()));
            self.0.len() - 1
        });
        #[expect(clippy::indexing_slicing, reason = "the place was just found, or just made")]
        &mut self.0[at].1
    }
}

impl<V> FromIterator<(String, V)> for Ordered<V> {
    fn from_iter<I: IntoIterator<Item = (String, V)>>(values: I) -> Self {
        let mut found = Self::default();
        for (name, value) in values {
            found.set(&name, value);
        }
        found
    }
}
