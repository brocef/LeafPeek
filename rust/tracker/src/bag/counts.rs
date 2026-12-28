//! What the looks and the messages say together. Follows `Bag.names` to `Bag.checked`, and `_least` to `_fallen`, in `bag.py`.

use std::collections::BTreeSet;

use super::stretch::{Compared, Sight, Stretch};
use super::{ASK, Bag, FRESH, Name, Part, begins, sum};

/// How the bag changed in one part of the tab, and how many more were gained than was told.
#[derive(Clone, Copy)]
struct Least {
    difference: i64,
    more: i64,
}

/// For an item whose rise in the bag is not all that was gained. None for an item that this part never had. Follows `_least`.
fn least(stretch: &Stretch, looks: &Compared, name: &str) -> Option<Least> {
    let difference = looks.difference(name)?;
    Some(Least { difference, more: (difference - told_between(stretch, looks, name)).max(0) })
}

/// The new ones that were told between the first look at an item and the newest one.
fn told_between(stretch: &Stretch, looks: &Compared, name: &str) -> i64 {
    looks.newest.get(name).map_or(0, |newest| stretch.told_new(name, looks.first(name).at, newest.at))
}

/// By how many a part of the use tab has fewer. What was picked up again since its newest look is back. Follows `_fallen`.
fn fallen(stretch: &Stretch, name: &str, looks: &Compared, difference: i64) -> i64 {
    -difference - looks.newest.get(name).map_or(0, |newest| stretch.back(name, newest.at))
}

impl Bag {
    pub fn names(&self) -> BTreeSet<Name> {
        self.seen.iter().chain(self.messages.keys()).cloned().collect()
    }

    /// Whether any look was made, also before comparing began anew.
    pub fn was_seen(&self) -> bool {
        self.over.iter().chain([&self.stretch]).any(|stretch| !stretch.sights.is_empty())
    }

    /// How many were gained, and how many were used or are gone (0 for a tab whose things are only collected). What was told by a shortened name
    /// counts with the one thing in the bag that it fits; where it fits several, it has a count of its own.
    pub fn count(&self, name: &Name) -> (i64, i64) {
        let fits = if self.short.contains(name) { self.fits(name) } else { Vec::new() };
        if fits.len() == 1 {
            return (0, 0);
        }
        let (mut gained, mut used) = self.own(name, &fits);
        for short in self.only_for(name) {
            let only = std::slice::from_ref(name);
            (gained, used) = sum((gained, used), self.own(short, only));
            for stretch in self.over.iter().chain([&self.stretch]) {
                let left = self.untold(stretch, short, only).1;
                let Some(whole) = stretch.sight(Part::Whole) else { continue };
                if !self.collected {
                    used += left;
                } else if !whole.fell.contains(name) {
                    gained -= left; // the bag rose by less than was told
                }
            }
        }
        (gained, used)
    }

    /// The shortened names that fit this thing and no other in the bag.
    fn only_for(&self, name: &Name) -> impl Iterator<Item = &Name> {
        self.short.iter().filter(move |short| begins(name, short) && self.fits(short) == std::slice::from_ref(name))
    }

    /// How many of this thing's count were told.
    pub fn told_of(&self, name: &Name) -> i64 {
        std::iter::once(name).chain(self.only_for(name)).filter_map(|one| self.messages.get(one)).sum()
    }

    /// What was told by this very name, set right by the bag. `fits`: for a shortened name, the things that it could be. Follows `_own`.
    fn own(&self, name: &Name, fits: &[Name]) -> (i64, i64) {
        let (more, used) = self.kept.get(name).copied().unwrap_or_default();
        let gained = self.messages.get(name).copied().unwrap_or_default() + more;
        let all = || self.over.iter().chain([&self.stretch]);
        if !fits.is_empty() {
            return (gained - all().map(|stretch| self.untold(stretch, name, fits).0).sum::<i64>(), used);
        }
        let last_two = all().skip(self.over.len().saturating_sub(1)).map(|stretch| self.correction(stretch, name));
        let (gained, used) = last_two.fold(sum((gained, used), self.long_over(name)), sum);
        (gained, used.max(0))
    }

    /// The things of all looks that a shortened name could be, in the order of their names. Follows `_fits`.
    fn fits(&self, short: &Name) -> Vec<Name> {
        let found = || self.seen.iter().filter(|name| begins(name, short)).cloned().collect();
        self.fitting.borrow_mut().entry(short.clone()).or_insert_with(found).clone()
    }

    /// Of the messages with a shortened name between the looks: how many the bag shows as a rise of the things that they could be, and so are counted
    /// there; and how many are left. Follows `_untold`.
    fn untold(&self, stretch: &Stretch, short: &str, fits: &[Name]) -> (i64, i64) {
        let looks = || stretch.sights.iter().flat_map(|(_, sight)| fits.iter().filter_map(|name| Some((sight.looks.first(name).at, sight.looks.newest.get(name)?.at))));
        let (Some(first), Some(newest)) = (looks().map(|(first, _)| first).reduce(f64::min), looks().map(|(_, newest)| newest).reduce(f64::max)) else { return (0, 0) };
        let told = stretch.told(short, first, newest);
        let shown = told.min(fits.iter().map(|name| self.correction(stretch, name).0.max(0)).sum());
        (shown, told - shown)
    }

    /// For each part of the tab that was seen since comparing began: when it was last seen.
    pub fn looked(&self) -> impl Iterator<Item = (Part, f64)> {
        self.stretch.sights.iter().map(|(part, sight)| (*part, sight.at))
    }

    /// How many things of the newest look have no name here.
    pub fn unnamed(&self) -> i64 {
        self.unnamed
    }

    /// Whether the whole tab was seen soon after Start and before any message, and comparing did not begin anew since.
    pub fn from_the_start(&self) -> bool {
        self.stretch.sight(Part::Whole).is_some_and(|whole| whole.began <= self.start + ASK && self.first_message > whole.first_at)
    }

    /// Whether the count is the difference between two looks at the whole tab, the first soon after Start and before any message. A thing without a
    /// name can be more of anything, so there is none once one was seen, also if it has a name by now or lies elsewhere. Nor is there one after a
    /// message of several: what is collected drops one at a time, so they had been thrown down, or were given.
    pub fn checked(&self, name: &Name) -> bool {
        let stretch = &self.stretch;
        let Some(whole) = stretch.sight(Part::Whole) else { return false };
        let Some(newest) = whole.looks.newest.get(name) else { return false };
        let first = whole.looks.first(name);
        if self.tab != "etc" || self.nameless || self.several.contains(name) || !whole.settled || whole.changed || whole.fell.contains(name) || whole.unsure.contains(name) {
            return false;
        }
        if newest.at < whole.at - FRESH || self.of_parts(stretch, name, whole.before.iter()).0 != 0 {
            return false;
        }
        if !self.from_the_start() || first.at > whole.first_at {
            return false;
        }
        let names = self.told_as(name);
        let mut later = stretch.sights.iter().map(|(_, sight)| sight).filter(|sight| sight.at > whole.at);
        let says_more = |sight: &Sight| sight.fell.contains(name) || least(stretch, &sight.looks, name).is_some_and(|least| least.more != 0);
        if later.any(says_more) || names.iter().any(|told| stretch.told(told, newest.at, f64::INFINITY) != 0) {
            return false;
        }
        // Fewer in the bag than were told: some went between two looks.
        newest.count - first.count >= names.iter().map(|told| stretch.told(told, first.at, newest.at)).sum()
    }

    // What the looks add to the messages

    /// What to add to the messages of this stretch, and how many were used or are gone. Follows `_correction`.
    pub(super) fn correction(&self, stretch: &Stretch, name: &str) -> (i64, i64) {
        let (more, used) = self.found(stretch, name);
        (more - stretch.back(name, f64::NEG_INFINITY), used - stretch.returned.get(name).copied().unwrap_or_default())
    }

    /// The same for all stretches but the last two, together. There can be many shops in a session, so each is added once, when it is over; a message
    /// can still come for the one before the last. Follows `_long_over`.
    fn long_over(&self, name: &Name) -> (i64, i64) {
        let long_over = self.over.len().saturating_sub(1);
        let found = || self.over.iter().take(long_over).map(|stretch| self.correction(stretch, name)).fold((0, 0), sum);
        *self.long_over.borrow_mut().entry(name.clone()).or_insert_with(found)
    }

    /// How many more were gained than was told, without what was only picked up again; and how many were used or are gone. Follows `_found`.
    fn found(&self, stretch: &Stretch, name: &str) -> (i64, i64) {
        let Some(whole) = stretch.sight(Part::Whole) else { return self.of_parts(stretch, name, stretch.sights.iter().map(|(_, sight)| &sight.looks)) };
        let (mut gained, mut used) = self.of_parts(stretch, name, whole.before.iter());
        let newest = whole.looks.newest.get(name);
        if let (Some(Least { difference, more }), Some(newest)) = (least(stretch, &whole.looks, name), newest) {
            let told = told_between(stretch, &whole.looks, name);
            let risen = if self.collected && !whole.fell.contains(name) { difference - told } else { more };
            gained += risen;
            if !self.collected {
                used += (told + risen - difference - stretch.back(name, newest.at)).max(0);
            }
        }
        // What a part has more is added where it was first seen after the whole tab; else the whole tab may have some of it already.
        let since = newest.map_or(whole.at, |newest| newest.at);
        let whole_gained = gained;
        for (_, sight) in stretch.sights.iter().filter(|(part, sight)| *part != Part::Whole && sight.at > whole.at) {
            let Some(Least { difference, more }) = least(stretch, &sight.looks, name) else { continue };
            if more != 0 {
                gained = gained.max(more + if sight.looks.first(name).at >= since { whole_gained } else { 0 });
            }
            if !self.collected {
                used = used.max(fallen(stretch, name, &sight.looks, difference));
            }
        }
        (gained, used)
    }

    /// The same from parts of a larger tab, of which the one that says the most counts. Follows `_of_parts`.
    fn of_parts<'a>(&self, stretch: &Stretch, name: &str, parts: impl Iterator<Item = &'a Compared>) -> (i64, i64) {
        let (mut gained, mut used) = (0, 0);
        for looks in parts {
            let Some(Least { difference, more }) = least(stretch, looks, name) else { continue };
            gained = gained.max(more);
            if !self.collected {
                used = used.max(fallen(stretch, name, looks, difference));
            }
        }
        (gained, used)
    }
}
