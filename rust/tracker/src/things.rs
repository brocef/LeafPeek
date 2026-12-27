//! The items of a session: what the messages told and what the inventory showed. Follows the part of `Session` in `main.py` that begins with "The items".

use std::collections::BTreeMap;
use std::sync::Arc;

use reader::tables::items;
use types::protocol::State;
use types::{Json, Object};

use crate::bag::Name;
use crate::looks::{Bags, Looks, TABS};

/// How many of one thing were gained. Follows `Count`.
#[derive(Debug, Clone, PartialEq)]
pub struct Count {
    pub name: Name,
    /// Empty when it is not known.
    pub tab: String,
    pub gained: i64,
    /// Or gone; only for the use tab.
    pub used: i64,
    /// Whether the bag itself says so.
    pub checked: bool,
    pub by_messages: i64,
}

/// What no tab of `TABS` holds, counted from the messages alone, by tab and name. The tab is empty where nobody told it, as in sessions that were kept
/// before the tabs were.
type Others = BTreeMap<(String, Name), i64>;

/// What an answer of `counts` was made from.
type MadeFrom = (Vec<u64>, Others);

#[derive(Debug, Clone)]
pub struct Things {
    pub bags: Bags,
    pub looks: Looks,
    others: Others,
    /// The names as they came, for things with equal counts: each with its place.
    order: BTreeMap<Name, usize>,
    counted: Option<(MadeFrom, Arc<[Count]>)>,
    /// Whether the inventory was seen before the session was kept.
    kept_looks: bool,
    /// The game's IDs (docs/game-data.md).
    ids: BTreeMap<Name, i64>,
}

impl Things {
    pub fn new() -> Self {
        Self { bags: Bags::new(), looks: Looks::new(), others: BTreeMap::new(), order: BTreeMap::new(), counted: None, kept_looks: false, ids: BTreeMap::new() }
    }

    fn came(&mut self, name: &Name) {
        let next = self.order.len();
        self.order.entry(name.clone()).or_insert(next);
    }

    /// Follows `_gained`, and what `add` does with the ID.
    pub fn gained(&mut self, time: f64, name: &Name, count: i64, tab: &str, id: Option<i64>) {
        self.came(name);
        if !tab.is_empty() && self.others.contains_key(&(String::new(), name.clone())) {
            self.give(name, tab);
        }
        match self.bags.get_mut(tab) {
            Some(bag) => bag.told(time, name, count),
            None => *self.others.entry((tab.to_owned(), name.clone())).or_default() += count,
        }
        if let Some(id) = id {
            self.ids.insert(name.clone(), id);
        }
    }

    /// An item that was kept without its tab gets it. Follows `_give`.
    fn give(&mut self, name: &Name, tab: &str) {
        let count = self.others.remove(&(String::new(), name.clone())).unwrap_or_default();
        match self.bags.get_mut(tab) {
            Some(bag) => bag.keep(name, count, 0, count),
            None => *self.others.entry((tab.to_owned(), name.clone())).or_default() += count,
        }
    }

    /// What the picture shows of the inventory. `counts`: whether the session runs.
    pub fn see(&mut self, state: &State, counts: bool) {
        self.looks.see(&mut self.bags, state, counts);
        let loose: Vec<Name> = self.others.keys().filter(|(tab, _)| tab.is_empty()).map(|(_, name)| name.clone()).collect();
        if loose.is_empty() || !self.looked() {
            return;
        }
        for name in loose {
            let mut categories = items::all_named(&name).map(|item| item.category);
            if let Some(category) = categories.next()
                && categories.all(|other| other == category)
            {
                self.give(&name, &category.name().to_lowercase());
            }
        }
    }

    /// Whether a tab of the inventory was seen in this session.
    pub fn looked(&self) -> bool {
        self.kept_looks || self.bags.iter().any(|(_, bag)| bag.was_seen())
    }

    /// What was gained or used, the most first. A name that is a thing in two tabs is there twice. Worked out only after something changed, since a
    /// drawing asks several times and comes several times a second.
    pub fn counts(&mut self) -> Arc<[Count]> {
        let changes: Vec<u64> = self.bags.iter().map(|(_, bag)| bag.changes()).collect();
        if let Some(((bags, others), counts)) = &self.counted
            && *bags == changes
            && *others == self.others
        {
            return counts.clone();
        }
        let counts: Arc<[Count]> = self.count().into();
        self.counted = Some(((changes, self.others.clone()), counts.clone()));
        counts
    }

    /// Follows `_count`.
    fn count(&mut self) -> Vec<Count> {
        let told = self.others.iter().map(|((tab, name), &count)| Count { name: name.clone(), tab: tab.clone(), gained: count, used: 0, checked: false, by_messages: count });
        let mut found: Vec<Count> = told.collect();
        for (tab, bag) in self.bags.iter() {
            for name in bag.names() {
                let (gained, used) = bag.count(&name);
                if gained > 0 || used > 0 {
                    found.push(Count { tab: tab.to_owned(), gained: gained.max(0), used, checked: bag.checked(&name), by_messages: bag.told_of(&name), name });
                }
            }
        }
        let mut names: Vec<Name> = found.iter().map(|count| count.name.clone()).collect();
        names.sort();
        for name in &names {
            self.came(name); // those that only the inventory told of
        }
        found.sort_by_cached_key(|count| (std::cmp::Reverse(count.gained), self.order.get(&count.name).copied(), count.tab.clone()));
        found
    }

    /// How many of each name were gained, in the order in which they came. Follows `items`.
    pub fn totals(&mut self) -> Vec<(Name, i64)> {
        let mut gained: BTreeMap<Name, i64> = BTreeMap::new();
        for count in self.counts().iter() {
            *gained.entry(count.name.clone()).or_default() += count.gained;
        }
        let mut found: Vec<(Name, i64)> = gained.into_iter().filter(|(_, count)| *count != 0).collect();
        found.sort_by_key(|(name, _)| self.order.get(name).copied());
        found
    }

    /// The same, the most first. Python's `most_common`.
    pub fn most_first(&mut self) -> Vec<(Name, i64)> {
        let mut found = self.totals();
        found.sort_by_key(|(_, count)| std::cmp::Reverse(*count));
        found
    }

    /// Each name once, with its whole count, as the versions before read it. A name that is a thing in two tabs has both under `tabs`.
    /// Follows `_saved_items`.
    pub fn saved(&mut self) -> Json {
        let (looked, counts) = (self.looked(), self.counts());
        let mut named: Vec<(Name, i64, Vec<Object>)> = self.most_first().into_iter().map(|(name, total)| (name, total, Vec::new())).collect();
        for count in counts.iter() {
            let mut part = Object::new().with("count", count.gained);
            if !count.tab.is_empty() {
                part.set("tab", count.tab.as_str());
            }
            if looked && TABS.contains(&count.tab.as_str()) {
                part.set("used", count.used);
                part.set("by_messages", count.by_messages);
            }
            match named.iter_mut().find(|(name, ..)| *name == count.name) {
                Some((.., parts)) => parts.push(part),
                None => named.push((count.name.clone(), 0, vec![part])),
            }
        }
        let saved = named.into_iter().map(|(name, total, mut parts)| {
            let mut saved = Object::new().with("name", &*name).with("game_id", self.ids.get(&name).copied()).with("count", total);
            if parts.len() == 1 {
                saved.update(parts.pop().unwrap_or_default());
            } else {
                saved.set("tabs", parts.into_iter().map(Json::from).collect::<Json>());
            }
            Json::from(saved)
        });
        saved.collect()
    }

    /// The items of a kept session, which `kept::check` has looked through. Follows `_keep_items`.
    pub fn keep(&mut self, saved: &[Json]) {
        for item in saved {
            let Some(name) = item.get("name").and_then(Json::text).map(Name::from) else { continue };
            self.came(&name);
            for part in item.get("tabs").and_then(Json::list).unwrap_or(std::slice::from_ref(item)) {
                let whole = |field| part.get(field).and_then(Json::whole);
                let (tab, count, told) = (part.get("tab").and_then(Json::text).unwrap_or(""), whole("count").unwrap_or(0), whole("by_messages"));
                self.kept_looks = self.kept_looks || told.is_some();
                match self.bags.get_mut(tab) {
                    Some(bag) => bag.keep(&name, count, whole("used").unwrap_or(0), told.unwrap_or(count)),
                    None => *self.others.entry((tab.to_owned(), name.clone())).or_default() += count,
                }
            }
            // Sessions saved before the game's IDs were used kept another site's numbers under "id"; those are left out.
            if let Some(id) = item.get("game_id").and_then(Json::whole) {
                self.ids.insert(name, id);
            }
        }
    }
}
