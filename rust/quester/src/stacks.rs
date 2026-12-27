//! Which places of the inventory's Etc tab hold a party quest's items, how many lie there, and when that is no longer sure
//! (docs/bundled-plugins.md, "Party Quester"). Follows `leafpeek/plugins/party_quester/stacks.py`.
//!
//! Other items look exactly like these, so a place counts only once the mouse was on it and the game's description named it. From then on its picture
//! says that it can still be that item, and its number is read on. **What cannot be told apart from a change of places ends this,** and the player is
//! asked to point again: a wrong number is worse than none.
//!
//! Every look at the tab that says which part of it is in sight goes through `Etc::look`. **A new number counts only from a look in which every place
//! that can be the item reads and the mouse hides no slot;** until then the one from before stays. A place that did not read in some looks can have
//! changed at any time in between. So a change is kept as the two looks between which it happened, the first number of a place too, and two changes can
//! have happened at once when those times overlap.

use std::collections::{BTreeMap, BTreeSet};

use reader::tables::{icons, items};
use types::Json;

pub const TAB: &str = "etc";
/// How many slots a tab shows when all of it is in sight.
const SLOTS: usize = 30;

/// The names that an item can have. No name at all: an empty slot. The empty name alone: an item in plain view that LeafPeek does not know, and so none
/// of the quest's whose picture it knows.
type Kinds = BTreeSet<String>;

/// Which part of the tab is in sight: a text when it is all of it (`whole`), else the row where it begins.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
pub enum Part {
    Text(String),
    Row(i64),
}

impl Part {
    /// From the value `inventory_part`.
    pub fn read(from: &Json) -> Option<Self> {
        from.whole().map(Self::Row).or_else(|| from.text().map(|text| Self::Text(text.to_owned())))
    }

    fn is_whole(&self) -> bool {
        matches!(self, Self::Text(text) if text == "whole")
    }
}

/// One slot of the inventory, as a plugin is told of it.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Slot {
    pub empty: bool,
    pub name: Option<String>,
    pub count: Option<i64>,
    /// Whether something lies over it; None where that is not certain.
    pub covered: Option<bool>,
    pub could_be: Vec<String>,
}

impl Slot {
    /// From the value as the host sends it; an older one sends no `could_be`.
    pub fn read(from: &Json) -> Self {
        Self {
            empty: from.get("empty").and_then(Json::truth).unwrap_or_default(),
            name: from.get("name").and_then(Json::text).filter(|name| !name.is_empty()).map(str::to_owned),
            count: from.get("count").and_then(Json::whole),
            covered: from.get("covered").and_then(Json::truth),
            could_be: from.get("could_be").and_then(Json::list).into_iter().flatten().filter_map(Json::text).map(str::to_owned).collect(),
        }
    }

    /// The names that the item in this slot can have; None where something covers it. Follows `kinds`.
    fn kinds(&self) -> Option<Kinds> {
        if self.empty {
            Some(Kinds::new())
        } else if let Some(name) = &self.name {
            Some(alike(name))
        } else if !self.could_be.is_empty() {
            Some(self.could_be.iter().cloned().collect())
        } else {
            (self.covered == Some(false)).then(|| Kinds::from([String::new()]))
        }
    }

    fn is_named(&self, name: &str) -> bool {
        self.name.as_deref() == Some(name)
    }
}

/// What a state says of the inventory while its window is open.
#[derive(Debug, Clone, PartialEq)]
pub struct Open {
    /// None while the game changes the tab, or where it is covered.
    pub tab: Option<String>,
    pub slots: Vec<Slot>,
    pub read_at: f64,
    /// When it was last read in a new picture.
    pub looked_at: f64,
    /// Which part of the tab is in sight, where that was read in the same picture.
    pub part: Option<Part>,
    /// Whether a description of an item is open.
    pub described: bool,
}

/// How many of an item the player holds.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Number {
    pub count: i64,
    /// When it was read or typed; of several places, the one read longest ago.
    pub read_at: f64,
    pub typed: bool,
    /// Another place looks the same and was not pointed at, so it can be more.
    pub at_least: bool,
}

/// The two looks between which something happened.
type Between = (f64, f64);
const NEVER: Between = (f64::NEG_INFINITY, f64::NEG_INFINITY);

#[derive(Debug, Clone)]
struct Place {
    kinds: Kinds,
    /// The last that read there, whether or not it counts.
    number: Option<i64>,
    /// The last look in which its item read.
    seen: f64,
    /// The last look in which its number read.
    counted: f64,
    /// Between which looks it last showed another item or number than before, or anything at all for the first time.
    changed: Between,
    /// The same for another item alone.
    moved: Between,
    /// The item's own name, once the mouse was on it.
    name: Option<String>,
    /// The number that counts, from a look since the mouse named the item.
    count: Option<i64>,
    /// When that one was read.
    read_at: f64,
    /// It was named before the tab came into sight again, and not every place has read since.
    from_before: bool,
    /// It read in the last look before the window was closed: what changes while it is closed is no moving about.
    settled: bool,
}

impl Place {
    fn is(&self, name: &str) -> bool {
        self.name.as_deref() == Some(name)
    }

    /// Whether both can have changed at the same time, as when two items change places, and one of the changes came into sight in this look.
    fn swapped(&self, other: &Self, now: f64) -> bool {
        (self.changed.1 == now || other.changed.1 == now) && together(self.changed, other.changed)
    }
}

fn together(one: Between, other: Between) -> bool {
    one.0 < other.1 && other.0 < one.1
}

type Places = BTreeMap<usize, Place>;
/// The slots that read, with what their items can be and their numbers.
type Shown = BTreeMap<usize, (Kinds, Option<i64>)>;

/// A look with the mouse on an item while the scroll bar did not read, so that nobody knows which part of the tab it is in.
#[derive(Debug, Clone)]
struct Pointed {
    names: BTreeMap<usize, String>,
    slots: Shown,
    taken: f64,
}

#[derive(Debug, Clone)]
struct Item {
    name: String,
    /// The part of the tab in which its places count.
    part: Option<Part>,
    /// Its place was known, and is no longer.
    lost: bool,
    /// When the whole tab was last seen without it.
    none_at: Option<f64>,
    typed: Option<Number>,
}

/// The names of the items of the tab that look like this one, its own among them. Follows `alike`.
pub fn alike(name: &str) -> BTreeSet<String> {
    let found = icons::could_be(name, Some(TAB));
    if found.is_empty() { BTreeSet::from([name.to_owned()]) } else { found.into_iter().map(str::to_owned).collect() }
}

/// Follows the Etc tab, state by state.
#[derive(Debug, Clone)]
pub struct Etc {
    pub now: f64,
    names: Vec<String>,
    items: Vec<Item>,
    parts: BTreeMap<Part, Places>,
    /// The one in sight in the last look that said it.
    part: Option<Part>,
    /// Whether the tab was out of sight since.
    away: bool,
    /// When the last look was taken, and its newest reading.
    taken: f64,
    read_at: f64,
    pointed: Option<Pointed>,
    /// The look in which the part in sight came into sight, or an earlier one that waits in `pointed`.
    since: f64,
    /// Its slots that have not read since.
    unread: BTreeSet<usize>,
}

impl Etc {
    pub fn new(names: impl IntoIterator<Item = String>) -> Self {
        Self::fresh(names.into_iter().collect(), 0.0)
    }

    fn fresh(names: Vec<String>, now: f64) -> Self {
        let items = names.iter().map(|name| Item { name: name.clone(), part: None, lost: false, none_at: None, typed: None }).collect();
        Self {
            now,
            names,
            items,
            parts: BTreeMap::new(),
            part: None,
            away: false,
            taken: f64::NEG_INFINITY,
            read_at: f64::NEG_INFINITY,
            pointed: None,
            since: f64::NEG_INFINITY,
            unread: BTreeSet::new(),
        }
    }

    /// Everything ends: what was pointed at, read and typed.
    pub fn forget(&mut self) {
        *self = Self::fresh(std::mem::take(&mut self.names), self.now);
    }

    // What the game shows

    /// Called with every state; None while the inventory is not in sight.
    pub fn see(&mut self, now: f64, inventory: Option<&Open>) {
        self.now = now;
        let Some(open) = inventory else { return self.leave() };
        match open.tab.as_deref() {
            None => return, // the game is changing it, or it is covered
            Some(TAB) => {}
            Some(_) => return self.leave(),
        }
        if open.looked_at <= self.taken {
            // The same picture once more: what it showed still stands there
            for place in self.part.as_ref().and_then(|part| self.parts.get_mut(part)).into_iter().flat_map(Places::values_mut) {
                if place.read_at == self.read_at {
                    place.read_at = open.read_at;
                }
            }
            for item in &mut self.items {
                if item.none_at == Some(self.read_at) {
                    item.none_at = Some(open.read_at);
                }
            }
            self.read_at = open.read_at;
            return;
        }
        (self.taken, self.read_at) = (open.looked_at, open.read_at);
        match &open.part {
            None => self.without_bar(&open.slots),
            Some(part) => self.look(part, &open.slots, open.described),
        }
    }

    fn leave(&mut self) {
        if !self.away {
            for place in self.part.as_ref().and_then(|part| self.parts.get_mut(part)).into_iter().flat_map(Places::values_mut) {
                place.settled = place.seen == self.taken;
            }
        }
        (self.away, self.pointed) = (true, None);
    }

    /// Only what the mouse is on is kept, until a look says which part of the tab it is in.
    fn without_bar(&mut self, slots: &[Slot]) {
        self.opened_elsewhere(None);
        for item in &mut self.items {
            end_of_none(item, slots);
        }
        let names = self.under_mouse(slots);
        if !names.is_empty() {
            self.pointed = Some(Pointed { names, slots: shown(slots), taken: self.taken });
        } else if self.pointed.as_ref().is_some_and(|pointed| !fits(pointed, &shown(slots))) {
            self.pointed = None;
        }
    }

    fn look(&mut self, part: &Part, slots: &[Slot], described: bool) {
        let (came_back, now) = (self.away || self.part.as_ref() != Some(part), self.taken);
        (self.part, self.away) = (Some(part.clone()), false);
        self.opened_elsewhere(Some(part));
        let mut places = self.parts.remove(part).unwrap_or_default();
        if came_back {
            self.since = self.pointed.as_ref().map_or(now, |pointed| pointed.taken);
            self.unread = (0..slots.len()).collect();
            for place in places.values_mut() {
                place.from_before = place.name.is_some();
            }
        }
        let can_be = |place: &Place, name: &str| place.kinds.contains(name) && !place.is(name);
        let before = |name: &String| places.iter().filter(|(_, place)| can_be(place, name)).map(|(n, _)| *n).collect::<BTreeSet<_>>();
        let could_be_before: Vec<BTreeSet<usize>> = self.names.iter().map(before).collect();
        for (n, slot) in slots.iter().enumerate() {
            self.note(&mut places, n, slot, now);
        }
        let at_once = |(n, one): (&usize, &Place)| one.moved.1 == now && places.iter().any(|(m, other)| m != n && together(one.moved, other.moved));
        if places.iter().any(at_once) {
            // Sorted
            for place in places.values_mut() {
                place.name = None;
            }
        }
        for (name, could_be) in self.names.iter().zip(&could_be_before) {
            if places.values().any(|place| place.is(name) && place.from_before) && places.iter().any(|(n, place)| could_be.contains(n) || can_be(place, name)) {
                unname(name, &mut places);
            }
        }
        let read = shown(slots);
        self.unread.retain(|n| !read.contains_key(n));
        if self.unread.is_empty() {
            for place in places.values_mut() {
                place.from_before = false;
            }
        }
        self.name(part, &mut places, slots, &read);
        // Whether the mouse hides a slot, with its hand or a description. One that does not read though nothing hides it is not waited for
        let hidden = slots.iter().enumerate().any(|(n, slot)| !read.contains_key(&n) && (described || slot.covered == Some(true)));
        for (name, could_be) in self.names.iter().zip(&could_be_before) {
            let can: BTreeSet<usize> = places.iter().filter(|(n, place)| could_be.contains(n) || place.kinds.contains(name)).map(|(n, _)| *n).collect();
            let its = |n: &usize| places.get(n).map(|place| (*n, place));
            let held: Vec<usize> = can.iter().filter_map(its).filter(|(_, place)| place.is(name)).map(|(n, _)| n).collect();
            if held.iter().filter_map(its).any(|(n, one)| can.iter().filter_map(its).any(|(m, other)| m != n && one.swapped(other, now))) {
                unname(name, &mut places);
                continue;
            }
            let sure = !hidden && can.iter().filter_map(its).all(|(_, place)| place.counted == now);
            for n in held {
                if let Some(place) = places.get_mut(&n)
                    && place.counted == now
                    && (sure || place.number == place.count)
                {
                    (place.count, place.read_at) = (place.number, self.read_at);
                }
            }
        }
        for item in &mut self.items {
            if item.part.as_ref() == Some(part) && !places.values().any(|place| place.is(&item.name)) {
                (item.part, item.lost) = (None, true);
            }
            end_of_none(item, slots);
            if part.is_whole() && without(&item.name, slots) {
                (item.none_at, item.lost) = (Some(self.read_at), false);
            }
        }
        self.parts.insert(part.clone(), places);
    }

    /// The window is open and this part is in sight, or an unknown one: the items of the others can be moved about from now on, unseen.
    fn opened_elsewhere(&mut self, part: Option<&Part>) {
        for place in self.parts.iter_mut().filter(|(other, _)| Some(*other) != part).flat_map(|(_, places)| places.values_mut()) {
            place.settled = false;
        }
    }

    fn note(&self, places: &mut Places, n: usize, slot: &Slot, now: f64) {
        let Some(kinds) = slot.kinds() else {
            if let Some(place) = places.get_mut(&n) {
                place.settled = false; // the window is open again, so it can be moved about unseen
            }
            return;
        };
        let number = slot.count;
        let Some(place) = places.get_mut(&n) else {
            let fresh = Place {
                kinds,
                number,
                seen: now,
                counted: now,
                changed: (self.since, now),
                moved: NEVER,
                name: None,
                count: None,
                read_at: f64::NEG_INFINITY,
                from_before: false,
                settled: false,
            };
            places.insert(n, fresh);
            return;
        };
        if kinds != place.kinds {
            if !place.settled {
                place.changed = (place.seen, now);
                place.moved = place.changed;
            }
            (place.kinds, place.name, place.number, place.counted) = (kinds, None, number, now);
        } else if number.is_some() {
            if number != place.number && !place.settled {
                place.changed = (place.counted, now);
            }
            (place.number, place.counted) = (number, now);
        }
        (place.seen, place.settled) = (now, false);
    }

    /// What the mouse is on now, or was on when the scroll bar did not read, if nothing has changed since.
    fn name(&mut self, part: &Part, places: &mut Places, slots: &[Slot], shown: &Shown) {
        let mut named = self.under_mouse(slots);
        if let Some(pointed) = self.pointed.take_if(|pointed| !fits(pointed, shown) || pointed.names.keys().all(|n| shown.contains_key(n)))
            && fits(&pointed, shown)
        {
            for (n, name) in pointed.names {
                named.entry(n).or_insert(name);
            }
        }
        for (n, name) in named {
            if let Some(place) = places.get_mut(&n) {
                if !place.is(&name) {
                    (place.name, place.count) = (Some(name.clone()), None);
                }
                place.from_before = false;
            }
            let Some(item) = self.items.iter_mut().find(|item| item.name == name) else { continue };
            if item.part.as_ref() != Some(part) {
                for place in item.part.as_ref().and_then(|old| self.parts.get_mut(old)).into_iter().flat_map(Places::values_mut) {
                    if place.is(&name) {
                        place.name = None;
                    }
                }
            }
            (item.part, item.lost, item.none_at) = (Some(part.clone()), false, None);
        }
    }

    /// The slots that have the name of a quest's item, or of one that looks like it. Only the mouse on it gives such an item its name.
    fn under_mouse(&self, slots: &[Slot]) -> BTreeMap<usize, String> {
        let wanted = |name: &String| {
            let alike = alike(name);
            self.names.iter().any(|its| alike.contains(its))
        };
        slots.iter().enumerate().filter_map(|(n, slot)| Some((n, slot.name.clone().filter(wanted)?))).collect()
    }

    // What the player says

    pub fn set_typed(&mut self, name: &str, count: i64) {
        let now = self.now;
        if let Some(item) = self.items.iter_mut().find(|item| item.name == name) {
            (item.typed, item.lost) = (Some(Number { count, read_at: now, typed: true, at_least: false }), false);
        }
    }

    // What is known

    /// The newest of what was read and what was typed. A typed number that is older than one that was read is forgotten here, so that it never comes back.
    pub fn number(&mut self, name: &str) -> Option<Number> {
        let places: Vec<&Place> = self.places(name).collect();
        let counts: Option<Vec<i64>> = places.iter().map(|place| place.count).collect();
        let counted = counts.filter(|counts| !counts.is_empty()).map(|counts| Number {
            count: counts.iter().sum(),
            read_at: places.iter().map(|place| place.read_at).fold(f64::INFINITY, f64::min),
            typed: false,
            at_least: self.looks_the_same(name),
        });
        let item = self.items.iter_mut().find(|item| item.name == name)?;
        let read = counted.or_else(|| Some(Number { count: 0, read_at: item.none_at?, typed: false, at_least: false }));
        if let Some(typed) = item.typed
            && read.is_none_or(|read| read.read_at <= typed.read_at)
        {
            return Some(typed);
        }
        item.typed = None;
        read
    }

    /// Whether a place is known to hold it, also while its number does not read.
    pub fn pointed_at(&self, name: &str) -> bool {
        self.places(name).next().is_some()
    }

    pub fn lost(&self, name: &str) -> bool {
        self.item(name).is_some_and(|item| item.lost)
    }

    /// Whether another place can be this item too, beside those that are known to be, and was not pointed at.
    fn looks_the_same(&self, name: &str) -> bool {
        self.pointed_at(name) && self.its_part(name).any(|place| place.kinds.contains(name) && place.name.is_none())
    }

    fn item(&self, name: &str) -> Option<&Item> {
        self.items.iter().find(|item| item.name == name)
    }

    /// Every place of the part of the tab in which this item counts.
    fn its_part(&self, name: &str) -> impl Iterator<Item = &Place> {
        self.item(name).and_then(|item| self.parts.get(item.part.as_ref()?)).into_iter().flat_map(Places::values)
    }

    fn places<'a>(&'a self, name: &'a str) -> impl Iterator<Item = &'a Place> {
        self.its_part(name).filter(move |place| place.is(name))
    }
}

/// Nobody knows any more which place holds this item, nor which of those that look like it hold the others.
fn unname(name: &str, places: &mut Places) {
    for place in places.values_mut().filter(|place| place.kinds.contains(name)) {
        place.name = None;
    }
}

/// Whether each slot that reads in both looks shows the same item, and the same number where it can be one that was pointed at.
fn fits(pointed: &Pointed, shown: &Shown) -> bool {
    let its: BTreeSet<String> = pointed.names.values().flat_map(|name| alike(name)).collect();
    pointed.slots.iter().all(|(n, (before, number))| {
        let Some((after, later)) = shown.get(n) else { return true };
        before == after && (its.is_disjoint(after) || number.is_none() || later.is_none() || number == later)
    })
}

/// What can be the item ends that there is none of it.
fn end_of_none(item: &mut Item, slots: &[Slot]) {
    if slots.iter().any(|slot| slot.name.as_ref().is_none_or(|name| *name == item.name) && slot.kinds().is_some_and(|kinds| kinds.contains(&item.name))) {
        item.none_at = None;
    }
}

/// Whether each slot of the tab reads, and none can be this item. An item whose picture LeafPeek does not know cannot be ruled out.
fn without(name: &str, slots: &[Slot]) -> bool {
    let is_another = |slot: &Slot| {
        let Some(kinds) = slot.kinds() else { return false };
        !kinds.contains("") && (!kinds.contains(name) || slot.name.is_some() && !slot.is_named(name))
    };
    slots.len() >= SLOTS && items::picture_known(name) && slots.iter().all(is_another)
}

fn shown(slots: &[Slot]) -> Shown {
    slots.iter().enumerate().filter_map(|(n, slot)| Some((n, (slot.kinds()?, slot.count)))).collect()
}
