//! How the pictures become a look at a part of the tab, and how the halves of a larger tab are joined.
//! Follows `Bag.look`, `_take`, `_named_again`, `_forget_covered`, `_look_beside_the_hand`, `_join`, `_better` and `_overlap` in `bag.py`.

use std::collections::{BTreeMap, BTreeSet};

use super::stretch::{Look, fewer, same};
use super::told::Gone;
use super::{A_FEW, A_SECOND, A_SHOT, Bag, IN_A_ROW, IN_COMMON, JOIN, LATE, Left, MOST_COVERED, MOST_ROWS, Name, Part, Place, Placed, SLOTS};

impl Bag {
    /// One new picture with the tab in it. `part` is None when it cannot be told; such a picture says nothing.
    pub fn look(&mut self, time: f64, part: Option<Part>, places: &[Option<Place>]) {
        let Some(part) = part else {
            self.before = None;
            return;
        };
        if self.part != Some(part) {
            self.openings += i64::from(self.part.is_none());
            self.closed();
            (self.part, self.opened) = (Some(part), time);
            self.visit += 1;
        }
        let changes = self.take(time, part, places);
        self.before = Some(places.to_vec());
        if !changes.is_empty() {
            self.forget_covered(time, &changes);
        }
        // A place that this picture shows changed waits for a second one, so a look says how the tab was before that.
        let waiting = self.places.iter().zip(&self.now).filter_map(|(placed, now)| match (placed, now) {
            (Some(placed), Some(now)) if now.at == time && now.what != placed.what && now.what != Place::Unnamed => Some(placed.at),
            _ => None,
        });
        self.as_of = waiting.reduce(f64::min).unwrap_or(time);
        if let Some(all) = self.places.iter().cloned().collect::<Option<Vec<Placed>>>() {
            self.compare(time, part, all, &BTreeSet::new());
            self.join(time, part);
        } else if self.ending && time - self.opened >= LATE {
            self.look_beside_the_hand(time, part);
        }
    }

    /// Takes in each place on which this picture and the last agree. Returns what changed. Follows `_take`.
    fn take(&mut self, time: f64, part: Part, places: &[Option<Place>]) -> Vec<(Place, Place)> {
        let (mut changes, mut lacking) = (Vec::new(), Vec::new());
        let before = self.before.take();
        for (i, place) in places.iter().enumerate() {
            let Some(place) = place else { continue };
            if let Some(now) = self.now.get(i).cloned().flatten()
                && now.what != *place
                && *place != Place::Unnamed
            {
                self.changed_place(time, part, i, &now, place);
            }
            if let Some(now) = self.now.get_mut(i) {
                *now = Some(Placed { what: place.clone(), at: time });
            }
            let (Some(held), Some(last)) = (self.places.get_mut(i), self.last.get_mut(i)) else { continue };
            if before.as_ref().and_then(|before| before.get(i)).is_none_or(|before| before.as_ref() != Some(place)) {
                last.get_or_insert_with(|| place.clone());
                continue;
            }
            if *place == Place::Unnamed && held.as_ref().is_some_and(|held| matches!(held.what, Place::Thing(_)) && time - held.at <= LATE) {
                continue; // it lost its name for a moment: the thing stays, with its old time
            }
            if let Some(last) = last
                && last != place
            {
                changes.push((last.clone(), place.clone()));
                lacking.push(i);
            }
            (*held, *last) = (Some(Placed { what: place.clone(), at: time }), Some(place.clone()));
            self.nameless = self.nameless || *place == Place::Unnamed;
        }
        for i in lacking {
            let came = &self.came;
            if let Some(left) = self.left.iter_mut().find(|left| left.part == part && left.place == i)
                && came.get(&left.name).copied().unwrap_or_default() == left.gone.came
            {
                left.gone.at = time; // not picked up by now, as this picture lacks them too
            }
        }
        changes
    }

    /// A place has something else than when it was last read: what of `_take` notes what left it and what came.
    fn changed_place(&mut self, time: f64, part: Part, i: usize, now: &Placed, place: &Place) {
        let went = fewer(&now.what, place);
        let most = if self.collected { 0.0 } else { A_SECOND * A_SHOT.max(time - now.at) };
        match &now.what {
            Place::Thing(thing) if went as f64 > most => {
                let came = self.came.get(&thing.name).copied().unwrap_or_default();
                let left = Left { part, place: i, name: thing.name.clone(), gone: Gone { stack: !self.collected, came, ..Gone::new(time, went) } };
                match self.left.iter_mut().find(|one| one.part == part && one.place == i) {
                    Some(one) => *one = left,
                    None => self.left.push(left),
                }
                self.less.insert(thing.name.clone(), time);
                self.moved = time;
            }
            Place::Empty => {}
            what => {
                if !self.named_again(i, what, place) {
                    self.moved = time;
                }
            }
        }
        if let Place::Thing(thing) = place {
            *self.came.entry(thing.name.clone()).or_default() += fewer(place, &now.what).max(0);
        }
    }

    /// Whether the thing in this place only got a name, or the one again that it had here. Follows `_named_again`.
    fn named_again(&self, i: usize, now: &Place, place: &Place) -> bool {
        if same(now, place) {
            return true;
        }
        let held = self.places.get(i).and_then(Option::as_ref);
        *now == Place::Unnamed && matches!(place, Place::Thing(_)) && held.is_none_or(|held| held.what == Place::Unnamed || same(&held.what, place))
    }

    /// What is remembered of a covered place ends when a stack may have been moved, and for an item whose count changed. Follows `_forget_covered`.
    fn forget_covered(&mut self, time: f64, changes: &[(Place, Place)]) {
        let moved = changes.iter().any(|(old, new)| !(same(old, new) && fewer(old, new) <= 0));
        let touched: BTreeSet<&Name> =
            changes.iter().flat_map(|(old, new)| [old, new]).filter_map(|place| if let Place::Thing(thing) = place { Some(&thing.name) } else { None }).collect();
        for held in &mut self.places {
            let covered = held.as_ref().is_some_and(|placed| placed.at != time && (moved || matches!(&placed.what, Place::Thing(thing) if touched.contains(&thing.name))));
            if covered {
                *held = None;
            }
        }
    }

    /// After End a hand that rests over the tab must not keep it from being seen. What it covers is taken as it lay in the look before, unless
    /// something may have been moved since. The things under it are left alone, as nobody sees all of them. An empty place under it can hold more of
    /// anything by now, so beside one a look only raises counts. Follows `_look_beside_the_hand`.
    fn look_beside_the_hand(&mut self, time: f64, part: Part) {
        let Some(sight) = self.stretch.sight(part) else { return };
        if self.places.iter().filter(|placed| placed.is_none()).count() > MOST_COVERED {
            return;
        }
        let (mut under, mut empty_under, mut unnamed_under) = (BTreeSet::new(), false, false);
        for (was, _) in sight.places.iter().zip(&self.places).filter(|(_, placed)| placed.is_none()) {
            match &was.what {
                Place::Empty => empty_under = true,
                Place::Unnamed => unnamed_under = true,
                Place::Thing(thing) => _ = under.insert(thing.name.clone()),
            }
        }
        let only_empty = empty_under && !unnamed_under && under.is_empty();
        for (old, placed) in sight.places.iter().zip(&self.places) {
            let Some(new) = placed.as_ref().map(|placed| &placed.what) else { continue };
            if *new == old.what || same(&old.what, new) {
                continue;
            }
            let hidden = match new {
                Place::Empty => empty_under,
                Place::Unnamed => !only_empty,
                Place::Thing(thing) => under.contains(&thing.name),
            };
            if old.what != Place::Empty || unnamed_under || hidden {
                return;
            }
        }
        let places: Vec<Placed> = self.places.iter().zip(&sight.places).map(|(placed, was)| placed.clone().unwrap_or_else(|| was.clone())).collect();
        let (mut alone, mut more) = (under, BTreeSet::new());
        if empty_under {
            let mut now: BTreeMap<Name, i64> = BTreeMap::new();
            for placed in &places {
                if let Place::Thing(thing) = &placed.what {
                    *now.entry(thing.name.clone()).or_default() += thing.count;
                }
            }
            let names: BTreeSet<&Name> = now.keys().chain(sight.looks.newest.keys()).collect();
            for name in names {
                let before = sight.looks.newest.get(name).copied().unwrap_or(Look { at: sight.start, ..Look::default() });
                let risen = now.get(name).copied().unwrap_or_default() - before.count;
                let told: i64 = self.told_as(name).iter().map(|told| self.stretch.told(told, before.at, time)).sum();
                if risen > told { &mut more } else { &mut alone }.insert(name.clone());
            }
        }
        self.compare(time, part, places, &alone);
        if let Some(sight) = self.stretch.sight_mut(part) {
            sight.beside_the_hand = true;
            sight.unsure.extend(more.difference(&alone).cloned());
        }
    }

    /// The top and the end of a tab, seen soon after each other, make one look at the whole tab when they fit in just one way. Follows `_join`.
    fn join(&mut self, time: f64, part: Part) {
        if part != Part::TOP && part != Part::END {
            return;
        }
        let (Some(top), Some(end)) = (self.stretch.sight(Part::TOP), self.stretch.sight(Part::END)) else { return };
        if top.beside_the_hand || end.beside_the_hand {
            return;
        }
        let older = top.at.min(end.at);
        if older < time - JOIN || older <= self.moved {
            return; // what was moved since can lie in both
        }
        let possible = self.rows.map_or(1..=MOST_ROWS, |rows| rows..=rows);
        let fits: Vec<(usize, usize)> = possible.filter_map(|rows| Some((rows, self.overlap(&top.places, &end.places, rows)?))).collect();
        let &[(rows, 0)] = fits.as_slice() else { return };
        let cut = rows * IN_A_ROW;
        let both = top.places.iter().skip(cut).zip(&end.places).map(|(a, b)| better(a, b));
        let places = top.places.iter().take(cut).chain(both).chain(end.places.iter().skip(SLOTS - cut)).cloned().collect();
        self.rows = Some(rows);
        self.compare(time, Part::Whole, places, &BTreeSet::new());
    }

    /// How many things landed in places of both between their readings, or None when they do not fit. They fit when no place differs in its item, no
    /// stack changed by more than comes or goes in that time, and enough different names are in common. A thing without a name may be any.
    /// Follows `_overlap`.
    fn overlap(&self, top: &[Placed], end: &[Placed], rows: usize) -> Option<usize> {
        let (mut names, mut landed) = (BTreeSet::new(), 0);
        for (a, b) in top.iter().skip(rows * IN_A_ROW).zip(end) {
            let (old, new) = if b.at < a.at { (b, a) } else { (a, b) };
            match (&old.what, &new.what) {
                (Place::Thing(before), Place::Thing(now)) if before.name == now.name => {
                    let risen = now.count - before.count;
                    let least = if self.collected { 0 } else { -A_FEW };
                    if risen < least || risen > A_FEW + self.stretch.told(&now.name, old.at, new.at) {
                        return None;
                    }
                    names.insert(&now.name);
                }
                (Place::Empty, Place::Empty) | (Place::Unnamed, Place::Unnamed | Place::Thing(_)) | (Place::Thing(_), Place::Unnamed) => {}
                (Place::Empty, _) => landed += 1,
                _ => return None,
            }
        }
        (names.len() >= IN_COMMON).then_some(landed)
    }
}

/// The newer reading of a place in both halves, but never one without the name that the other has. Follows `_better`.
fn better<'a>(a: &'a Placed, b: &'a Placed) -> &'a Placed {
    match (a.what == Place::Unnamed, b.what == Place::Unnamed) {
        (true, false) => b,
        (false, true) => a,
        _ if b.at > a.at => b,
        _ => a,
    }
}
