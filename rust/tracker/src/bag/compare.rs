//! How a look at a part of the tab is compared with the looks before it.
//! Follows `Bag._compare`, `_gone_before`, `_thrown_down`, `_go_on`, `_changed`, `_first`, `_told_while_reading` and `_note_rise` in `bag.py`.
//!
//! Python goes through the names of a look in the order of a set, which is another one at each start of a program. It matters only where one message
//! with a shortened name could be of two things that rose at once. Here the order is that of the names.

use std::collections::{BTreeMap, BTreeSet};

use super::stretch::{Look, Sight, Stretch, same};
use super::told::Gone;
use super::{A_FEW, Bag, LATE, MESSAGE, Name, Part, Place, Placed, Rise};

/// A look that is being compared.
struct Now<'a> {
    part: Part,
    time: f64,
    /// The names by which messages may tell of the item.
    names: &'a [Name],
}

impl Bag {
    /// `alone`: the items of which this look says nothing. Follows `_compare`.
    pub(super) fn compare(&mut self, time: f64, part: Part, places: Vec<Placed>, alone: &BTreeSet<Name>) {
        self.changes += 1;
        let (mut now, mut read): (BTreeMap<Name, i64>, BTreeMap<Name, f64>) = (BTreeMap::new(), BTreeMap::new());
        for Placed { what, at } in &places {
            if let Place::Thing(thing) = what {
                *now.entry(thing.name.clone()).or_default() += thing.count;
                read.entry(thing.name.clone()).and_modify(|oldest| *oldest = oldest.min(*at)).or_insert(*at);
            }
        }
        let empty = places.iter().filter(|placed| placed.what == Place::Empty).map(|placed| placed.at).reduce(f64::min).unwrap_or(time);
        let unnamed = places.iter().filter(|placed| placed.what == Place::Unnamed).count() as i64;
        self.unnamed = unnamed;
        // The stretch and the sight are taken out while they are worked on, and put back at the end
        let mut stretch = std::mem::take(&mut self.stretch);
        let index = stretch.sights.iter().position(|(one, _)| *one == part);
        let mut sight = match index.and_then(|index| stretch.sights.get_mut(index)) {
            Some((_, sight)) => std::mem::take(sight),
            None => Sight { began: time, visit: self.visit, ..Sight::default() },
        };
        if sight.visit != self.visit || time > sight.began + LATE {
            sight.settled = true;
        }
        if !sight.settled {
            sight.fell.clear();
            if part == Part::Whole {
                sight.before = stretch.sights.iter().filter(|(one, _)| *one != part).map(|(_, other)| other.looks.clone()).collect();
            }
        }
        let (left, others) =
            std::mem::take(&mut self.left).into_iter().partition(|left| left.part == part && places.get(left.place).is_some_and(|placed| placed.at >= left.gone.at));
        self.left = others;
        let left: Vec<(Name, Gone)> = Vec::into_iter(left).map(|left| (left.name, left.gone)).collect();
        let had_unnamed = sight.places.iter().any(|placed| placed.what == Place::Unnamed);
        let changed = changed(&sight, &places);
        // What lies where it did not lie before and need not be a gain: it had no name, or was carried there from another part. A thing without a
        // name can also have been put in the place of another, where nothing drops.
        let (mut arrived, mut named): (BTreeMap<Name, i64>, BTreeSet<Name>) = (BTreeMap::new(), BTreeSet::new());
        for (old, new) in &changed {
            let Place::Thing(thing) = new else { continue };
            if *old == Place::Unnamed || part != Part::Whole || had_unnamed && *old != Place::Empty {
                *arrived.entry(thing.name.clone()).or_default() += thing.count;
            }
            if *old == Place::Unnamed {
                named.insert(thing.name.clone());
            }
        }
        // A thing without a name that left its place can be any that came. A piece of equipment was taken off when the tab was in sight all the time
        // and nobody told of it, and swapped when another one went.
        let count_now = |name: &Name| now.get(name).copied().unwrap_or_default();
        let unsure = changed.iter().any(|(old, _)| *old == Place::Unnamed)
            && changed.iter().any(|(old, new)| *new == Place::Empty || matches!(old, Place::Thing(_)) && *new != Place::Unnamed)
            || self.tab == "equip" && (sight.opening == self.openings || sight.looks.newest.iter().any(|(name, look)| count_now(name) < look.count));
        let mut every: BTreeSet<Name> = now.keys().chain(sight.looks.newest.keys()).cloned().collect();
        if !sight.settled {
            every.extend(stretch.gone.keys().chain(left.iter().map(|(name, _)| name)).cloned());
        }
        for name in every.difference(alone) {
            let old = sight.looks.newest.get(name).copied();
            let as_of = old.map_or(self.as_of, |old| self.as_of.max(old.at));
            let mut look = Look { at: read.get(name).copied().unwrap_or(empty).min(as_of), count: count_now(name), unnamed };
            if old.is_some() && sight.settled && look.at <= sight.looks.first(name).at {
                // Its reading at the other end of the tab is as old as the first look. What is told from now on came after that look.
                look.at = sight.looks.first(name).at.next_up();
            }
            let names = self.told_as(name);
            let here = Now { part, time, names: &names };
            let its_left = || left.iter().filter(|(of, _)| of == name).map(|(_, gone)| *gone);
            let Some(before) = old.or_else(|| (!sight.places.is_empty()).then(|| Look { at: sight.start, ..Look::default() })) else {
                self.gone_before(&mut stretch, name, its_left(), time);
                first(&stretch, &mut sight, name, look, &here);
                sight.looks.newest.insert(name.clone(), look);
                continue;
            };
            let risen = look.count - before.count;
            if risen < 0 && unnamed > before.unnamed && sight.settled {
                continue; // it may only have lost its name
            }
            let untold = risen - names.iter().map(|told| stretch.told(told, before.at, look.at)).sum::<i64>();
            let again = risen - untold - names.iter().map(|told| stretch.told_new(told, before.at, look.at)).sum::<i64>();
            let fallen = if old.is_some() { sight.looks.first(name).count - before.count } else { 0 };
            // Of the rise, without the drops that were told and what is back in this part: what lay on the ground at the first look and is back; and
            // what else is no gain, as it was there before or was carried here.
            let more = untold + again - again.min(fallen).max(0);
            let lying = sight.lying.entry(name.clone()).or_default();
            let back = more.min(*lying).max(0);
            *lying -= back;
            let came = if old.is_some() || !had_unnamed { arrived.get(name).copied().unwrap_or_default() } else { look.count };
            let mut known = came.min(more - back).max(0);
            let (mut untold, mut back_untold) = (untold.min(more - back - known), (back - again).max(0));
            self.thrown_down(&mut stretch, name, its_left(), -untold, time);
            // In a part some can have been put onto others from another part: when they were seen to leave, or when far more came than was told.
            let carried = part != Part::Whole && (self.less.get(name).is_some_and(|&less| less > before.at) || untold > A_FEW + 2 * (risen - untold));
            if sight.settled && untold > 0 && (unsure || named.contains(name) || carried) {
                self.note_rise(name, time, look.at, untold + back_untold, Some(part));
                known += untold;
                (untold, back_untold) = (0, 0);
                sight.fell.insert(name.clone());
            }
            untold += back_untold;
            // While the first look settles, a large rise is a stack that came out from under the hand, and waits for no message.
            if untold > 0 && (sight.settled || !self.collected || untold <= A_FEW) {
                for told in &names {
                    untold -= stretch.bring_forward(told, look.at, time, untold);
                }
                self.note_rise(name, time, look.at, untold, None);
            }
            if sight.settled {
                self.go_on(&mut stretch, &mut sight, name, old, look, known + back, &here);
            } else {
                sight.changed = sight.changed || risen != 0;
                first(&stretch, &mut sight, name, look, &here);
            }
            sight.looks.newest.insert(name.clone(), look);
        }
        if sight.looks.newest.keys().any(|name| !self.seen.contains(name)) {
            self.seen.extend(sight.looks.newest.keys().cloned());
            self.fitting.borrow_mut().clear();
        }
        if !sight.settled {
            (sight.start, sight.first_at) = (empty, time);
        }
        let lost = sight.places.iter().zip(&places).enumerate().filter(|(_, (_, new))| new.what == Place::Unnamed);
        sight.lost = lost
            .filter_map(|(i, (old, _))| match &old.what {
                Place::Thing(thing) => Some((i, thing.name.clone())),
                _ => sight.lost.get(&i).map(|name| (i, name.clone())),
            })
            .collect();
        (sight.places, sight.at, sight.opening, sight.beside_the_hand) = (places, time, self.openings, false);
        sight.unsure.retain(|name| alone.contains(name));
        match index.and_then(|index| stretch.sights.get_mut(index)) {
            Some((_, place)) => *place = sight,
            None => stretch.sights.push((part, sight)),
        }
        self.stretch = stretch;
    }

    /// What a picture had before the first look, and what did not only go to another place. Follows `_gone_before`.
    fn gone_before(&self, stretch: &mut Stretch, name: &Name, left: impl Iterator<Item = Gone>, now: f64) {
        for gone in left {
            if gone.count - gone.count.div_euclid(10) > self.came.get(name).copied().unwrap_or_default() {
                stretch.went(name, gone, now);
            }
        }
    }

    /// `missing` is by how many the tab has fewer than it had and was told. What left a stack here, or in another part of the tab, was thrown down if
    /// that is as many, give or take a tenth. When the stack was only moved or read wrong, only what was used meanwhile is missing.
    /// Follows `_thrown_down`.
    fn thrown_down(&mut self, stretch: &mut Stretch, name: &Name, left: impl Iterator<Item = Gone>, missing: i64, now: f64) {
        let mut missing = missing;
        let mut down = |gone: Gone| {
            let as_many = missing >= gone.count - gone.count.div_euclid(10);
            if as_many {
                stretch.went(name, gone, now);
                missing -= gone.count;
            }
            as_many
        };
        for gone in left {
            down(gone);
        }
        self.left.retain(|left| left.name != *name || !down(left.gone));
    }

    /// Sets what the item is compared with from now on, and notes what went. Follows `_go_on`.
    #[allow(clippy::too_many_arguments)]
    fn go_on(&self, stretch: &mut Stretch, sight: &mut Sight, name: &Name, old: Option<Look>, look: Look, known: i64, now: &Now) {
        if old.is_none() {
            sight.looks.first.insert(name.clone(), Look { at: sight.start, ..Look::default() });
        }
        if known != 0 {
            sight.looks.add_to_first(name, known);
            sight.fell.insert(name.clone());
        }
        let Some(old) = old else { return };
        if look.count < old.count {
            sight.fell.insert(name.clone());
            // What is seen to go from a part goes from the whole tab
            if now.part != Part::Whole
                && let Some(whole) = stretch.sight_mut(Part::Whole)
            {
                whole.fell.insert(name.clone());
            }
        }
        if !self.collected {
            return; // what is missing was used
        }
        // Some of it may be known already, from the places that it left or from another part.
        let noted: i64 = stretch.noted.get(name).into_iter().flatten().filter(|gone| gone.at > sight.at).map(|gone| gone.count).sum();
        let mut missing = old.count - look.count - noted;
        if now.part == Part::Whole {
            missing += now.names.iter().map(|told| stretch.told(told, sight.at, look.at)).sum::<i64>();
        }
        if missing <= 0 {
            return;
        }
        let (times, count) = if self.tab == "equip" { (missing, 1) } else { (1, missing) };
        for _ in 0..times {
            if look.count < old.count {
                stretch.went(name, Gone::new(look.at, count), now.time);
            } else if let Some(messages) = stretch.messages.get_mut(name) {
                messages.pay_back(Gone::new(sight.at, count), now.time); // more was told than came: it was thrown down before, and only picked up again
            }
        }
    }

    /// `unsure`: the part of the tab that took the rise for no gain. Follows `_note_rise`.
    fn note_rise(&mut self, name: &Name, seen: f64, at: f64, count: i64, unsure: Option<Part>) {
        if let Some(rise) = self.rises.iter_mut().find(|rise| rise.name == *name && rise.seen == seen) {
            // The same gain, seen in the part and in the tab that was joined from it
            (rise.count, rise.at) = (rise.count.max(count), rise.at.min(at));
            rise.unsure.extend(unsure);
            return;
        }
        self.rises.retain(|rise| rise.count != 0 && seen <= rise.seen + MESSAGE);
        if count != 0 {
            self.rises.push(Rise { stretch: self.over.len(), name: name.clone(), seen, at, count, unsure: unsure.into_iter().collect() });
        }
    }
}

/// For each place that has another thing than in the last look: what lay there, and what lies there now. A thing that has the name again which it
/// lost in that place is the same one. Follows `_changed`.
fn changed(sight: &Sight, places: &[Placed]) -> Vec<(Place, Place)> {
    let pairs = sight.places.iter().zip(places).enumerate().filter(|(_, (old, new))| old.what != new.what && !same(&old.what, &new.what));
    let named_again = |i: usize, old: &Place, new: &Place| matches!((old, new), (Place::Unnamed, Place::Thing(thing)) if sight.lost.get(&i) == Some(&thing.name));
    pairs.filter(|(i, (old, new))| !named_again(*i, &old.what, &new.what)).map(|(_, (old, new))| (old.what.clone(), new.what.clone())).collect()
}

/// Follows `_first` and `_told_while_reading`.
fn first(stretch: &Stretch, sight: &mut Sight, name: &Name, look: Look, now: &Now) {
    sight.looks.first.insert(name.clone(), look);
    let mut lying = stretch.gone.get(name).into_iter().flatten().filter(|gone| gone.still_lies(now.time)).peekable();
    if lying.peek().is_some() {
        sight.lying.insert(name.clone(), lying.map(|gone| gone.count).sum());
        sight.fell.insert(name.clone());
    }
    // A gain told between the readings of an item's places: nobody knows whether the first look has it
    if now.names.iter().any(|told| stretch.told(told, look.at, now.time) != 0) {
        sight.fell.insert(name.clone());
        sight.changed = true;
    }
}
