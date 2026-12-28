//! What is known between two times at which comparing began anew. Follows `Look`, `Sight` and `Stretch` in `bag.py`.

use std::collections::{BTreeMap, BTreeSet};

use super::told::{Gone, Told};
use super::{Name, Part, Place, Placed};

/// One item in one look at a part. Follows `Look`.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub(super) struct Look {
    /// When the oldest of its places was read; for one that is not in the tab, when the oldest empty place was read.
    pub at: f64,
    pub count: i64,
    /// How many things had no name in that look.
    pub unnamed: i64,
}

/// What each item is compared with, and how it was in the newest look: the fields `first` and `newest` of a `Sight`.
#[derive(Debug, Clone, Default)]
pub(super) struct Compared {
    pub first: BTreeMap<Name, Look>,
    pub newest: BTreeMap<Name, Look>,
}

impl Compared {
    pub fn first(&self, name: &str) -> Look {
        self.first.get(name).copied().unwrap_or_default()
    }

    /// Changes by how many the first look had of an item. Nothing for one that has no first look.
    pub fn add_to_first(&mut self, name: &str, count: i64) {
        if let Some(look) = self.first.get_mut(name) {
            look.count += count;
        }
    }

    /// How the bag changed between the first look and the newest one. None for an item that it never had. Follows `Bag._difference`.
    pub fn difference(&self, name: &str) -> Option<i64> {
        let newest = self.newest.get(name)?;
        let first = self.first(name);
        (first.count != 0 || newest.count != 0).then_some(newest.count - first.count)
    }
}

/// What one part of the tab showed since comparing began in it. Follows `Sight`.
#[derive(Debug, Clone, Default)]
pub(super) struct Sight {
    pub began: f64,
    /// Which time that a part came into sight, for the first look.
    pub visit: i64,
    /// Which time that the tab came into sight, for the newest look.
    pub opening: i64,
    /// What lay on the ground at the first look and is not back yet.
    pub lying: BTreeMap<Name, i64>,
    /// When the oldest empty place of the first look was read: from then on a thing that was not there is new.
    pub start: f64,
    /// The first look, once it has settled.
    pub first_at: f64,
    /// The newest look.
    pub at: f64,
    /// It took what lies under a resting hand as it was.
    pub beside_the_hand: bool,
    /// Items of which more may lie under that hand.
    pub unsure: BTreeSet<Name>,
    /// For a tab that is whole only since its top and end were laid together: its parts as they were by then. Python keeps whole copies of them,
    /// of which it reads nothing but the looks.
    pub before: Vec<Compared>,
    /// The first look is no longer replaced by newer ones.
    pub settled: bool,
    /// Something came or went while it settled.
    pub changed: bool,
    pub places: Vec<Placed>,
    pub looks: Compared,
    /// The places whose thing has no name now, with the name that it had there.
    pub lost: BTreeMap<usize, Name>,
    /// Items of which some were seen to go, or whose rise is not wholly a gain.
    pub fell: BTreeSet<Name>,
}

/// The looks and the messages between two times at which comparing began anew. Follows `Stretch`.
#[derive(Debug, Clone, Default)]
pub(super) struct Stretch {
    /// In the order in which the parts were first seen.
    pub sights: Vec<(Part, Sight)>,
    pub messages: BTreeMap<Name, Told>,
    /// What still lies on the ground.
    pub gone: BTreeMap<Name, Vec<Gone>>,
    /// What went in the last looks, with the time of the look.
    pub noted: BTreeMap<Name, Vec<Gone>>,
    /// What was picked up again of that which had gone in the stretches before.
    pub returned: BTreeMap<Name, i64>,
}

impl Stretch {
    pub fn sight(&self, part: Part) -> Option<&Sight> {
        self.sights.iter().find(|(one, _)| *one == part).map(|(_, sight)| sight)
    }

    pub fn sight_mut(&mut self, part: Part) -> Option<&mut Sight> {
        self.sights.iter_mut().find(|(one, _)| *one == part).map(|(_, sight)| sight)
    }

    pub fn add(&mut self, name: &Name, time: f64, count: i64, again: i64) {
        self.messages.entry(name.clone()).or_default().add(time, count, again);
    }

    pub fn told(&self, name: &str, after: f64, until: f64) -> i64 {
        self.between(name, after, until).0
    }

    /// Without those that had only been picked up again. Follows `told_new`.
    pub fn told_new(&self, name: &str, after: f64, until: f64) -> i64 {
        let (told, back) = self.between(name, after, until);
        told - back
    }

    /// How many of those told after this time had been seen to go before, and so are no gain. Follows `back`.
    pub fn back(&self, name: &str, after: f64) -> i64 {
        self.between(name, after, f64::INFINITY).1
    }

    fn between(&self, name: &str, after: f64, until: f64) -> (i64, i64) {
        self.messages.get(name).map_or((0, 0), |messages| messages.between(after, until))
    }

    pub fn bring_forward(&mut self, name: &str, to: f64, until: f64, most: i64) -> i64 {
        self.messages.get_mut(name).map_or(0, |messages| messages.bring_forward(to, until, most))
    }

    /// Some were seen to go. Their message can have come before that was certain. Follows `went`.
    pub fn went(&mut self, name: &Name, gone: Gone, now: f64) {
        let noted = self.noted.entry(name.clone()).or_default();
        noted.retain(|one| one.still_lies(now));
        noted.push(Gone { at: now, ..gone });
        let left = self.messages.get_mut(name).map_or(gone.count, |messages| messages.pay_back(gone, now));
        if left != 0 {
            let lying = self.gone.entry(name.clone()).or_default();
            lying.retain(|one| one.still_lies(now));
            lying.push(Gone { count: left, ..gone });
        }
    }

    /// How many of a message's things had been seen to go before. Follows `pay_back`.
    pub fn pay_back(&mut self, name: &Name, time: f64, count: i64) -> i64 {
        let (mut found, mut waiting) = (0, Vec::new());
        for gone in self.gone.remove(name).unwrap_or_default() {
            let back = if gone.at < time && gone.still_lies(time) { gone.of(count - found) } else { 0 };
            found += back;
            if gone.earlier {
                *self.returned.entry(name.clone()).or_default() += back;
            }
            if gone.still_lies(time) && back < gone.count && !(back != 0 && gone.stack) {
                waiting.push(Gone { count: gone.count - back, ..gone });
            }
        }
        if !waiting.is_empty() {
            self.gone.insert(name.clone(), waiting);
        }
        found
    }
}

/// Whether both are things of one name. Follows `_same`.
pub(super) fn same(old: &Place, new: &Place) -> bool {
    matches!((old, new), (Place::Thing(old), Place::Thing(new)) if old.name == new.name)
}

/// How many of a thing left its place. Follows `_fewer`.
pub(super) fn fewer(old: &Place, new: &Place) -> i64 {
    match (old, new) {
        (Place::Thing(old), Place::Thing(new)) if old.name == new.name => old.count - new.count,
        (Place::Thing(old), _) => old.count,
        _ => 0,
    }
}
