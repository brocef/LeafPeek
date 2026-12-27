//! Gives what the game's pictures show of the inventory to the counting rule (`bag`), each picture once.
//! Follows `leafpeek/plugins/progression_tracker/looks.py`.

use types::Json;
use types::protocol::State;

use crate::bag::{Bag, Part, Place, SLOTS, Thing};

/// The areas of an NPC's shop and a player's, as in the state.
const SHOPS: [&str; 2] = ["shop", "player_shop"];
/// Seconds after a shop was last seen in which it still counts as open. While the mouse covers the coin by which a shop is found, it looks closed, and
/// what is sold or bought then would count as used or gained.
const STILL_OPEN: f64 = 5.0;
/// Seconds after which a single thing that nobody can tell is covered or not is taken to be in plain view.
const ALONE: f64 = 2.0;

/// The inventory's tabs in which drops are counted, as the inventory's value names them.
pub const TABS: [&str; 3] = ["equip", "use", "etc"];

/// The counting rule for each of `TABS`.
#[derive(Debug, Clone)]
pub struct Bags([Bag; 3]);

impl Default for Bags {
    fn default() -> Self {
        Self(TABS.map(|tab| Bag::new(tab, 0.0)))
    }
}

impl Bags {
    /// Each with its tab, in the order of `TABS`.
    pub fn iter(&self) -> impl Iterator<Item = (&'static str, &Bag)> {
        TABS.into_iter().zip(&self.0)
    }

    pub fn iter_mut(&mut self) -> impl Iterator<Item = (&'static str, &mut Bag)> {
        TABS.into_iter().zip(&mut self.0)
    }

    pub fn get_mut(&mut self, tab: &str) -> Option<&mut Bag> {
        self.iter_mut().find(|(one, _)| *one == tab).map(|(_, bag)| bag)
    }
}

/// What was seen of a tab.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Seen {
    Nothing,
    Part,
    NotItsEnd,
    All,
}

/// The parts of a tab that say how much of it was seen: all of it at once, its top and its end.
const ENDS: [Part; 3] = [Part::Whole, Part::TOP, Part::END];

/// Which of `ENDS` were seen of this tab after a time, since comparing began. Follows `Looks.ends`.
pub fn ends(bag: &Bag, since: f64) -> [bool; 3] {
    ENDS.map(|end| bag.looked().any(|(part, at)| part == end && at > since))
}

/// What was seen of this tab since comparing began. Follows `Looks.seen`.
pub fn seen(bag: &Bag) -> Seen {
    match ends(bag, f64::NEG_INFINITY) {
        [true, ..] | [_, true, true] => Seen::All,
        [_, true, _] => Seen::NotItsEnd,
        _ if bag.looked().next().is_some() => Seen::Part,
        _ => Seen::Nothing,
    }
}

/// A single thing in a tab's part that may be covered.
#[derive(Debug, Clone, PartialEq)]
struct Unsure {
    tab: &'static str,
    part: Option<Part>,
    place: usize,
}

/// Follows `Looks`. The bags are handed to it at each call.
#[derive(Debug, Clone)]
pub struct Looks {
    /// When the last picture that was given on was looked at.
    taken: Option<f64>,
    shop_seen: f64,
    /// With the time since when.
    unsure: Option<(Unsure, f64)>,
}

impl Default for Looks {
    fn default() -> Self {
        Self { taken: None, shop_seen: f64::NEG_INFINITY, unsure: None }
    }
}

impl Looks {
    pub fn shop_open(&self, now: f64) -> bool {
        now - self.shop_seen <= STILL_OPEN
    }

    /// Called before each drawing. `counts`: whether the session runs; while it does not, only a shop is noticed.
    pub fn see(&mut self, bags: &mut Bags, state: &State, counts: bool) {
        if SHOPS.iter().any(|shop| state.areas.has(shop)) {
            self.shop_seen = state.time;
        }
        if !counts {
            return;
        }
        if self.shop_open(state.time) {
            for (_, bag) in bags.iter_mut() {
                bag.forget(false);
            }
            return;
        }
        let (Some(inventory), Some(looked)) = (state.values.get("inventory").filter(|inventory| inventory.visible), state.looked_at("inventory")) else {
            close(bags, None);
            return;
        };
        let Some(part) = state.values.get("inventory_part") else { return };
        if self.taken.is_some_and(|taken| looked <= taken) {
            return;
        }
        self.taken = Some(looked);
        let Some(tab) = inventory.value.get("tab").and_then(Json::text) else { return }; // the game is changing it, or it is covered
        close(bags, Some(tab));
        if let Some((tab, bag)) = bags.iter_mut().find(|(one, _)| *one == tab) {
            let here = if part.visible && part.read_at >= inventory.read_at { part_of(&part.value) } else { None };
            let slots = inventory.value.get("slots").and_then(Json::list).unwrap_or_default();
            bag.look(looked, here, &self.places(tab, here, slots, looked));
        }
    }

    /// Follows `_places`.
    fn places(&mut self, tab: &'static str, part: Option<Part>, slots: &[Json], now: f64) -> Vec<Option<Place>> {
        let mut places: Vec<Option<Place>> = slots.iter().map(|slot| place(tab, slot)).collect();
        let unread: Vec<usize> = places.iter().enumerate().filter(|(_, place)| place.is_none()).map(|(i, _)| i).collect();
        let may_be_covered = |slot: &Json| name(slot).is_none() && slot.get("covered").is_none_or(Json::is_null);
        // Some items reach over their slot's frame, and look like one that something covers. It would keep the tab from ever being whole.
        match unread.as_slice() {
            &[place] if slots.get(place).is_some_and(may_be_covered) => {
                let one = Unsure { tab, part, place };
                match &self.unsure {
                    Some((before, since)) if *before == one => {
                        if now - since >= ALONE
                            && let Some(place) = places.get_mut(place)
                        {
                            *place = Some(Place::Unnamed);
                        }
                    }
                    _ => self.unsure = Some((one, now)),
                }
            }
            _ => self.unsure = None,
        }
        if places.len() == SLOTS { places } else { vec![None; SLOTS] }
    }
}

/// Every tab but this one is out of sight. Follows `_close`.
fn close(bags: &mut Bags, but: Option<&str>) {
    for (tab, bag) in bags.iter_mut() {
        if but != Some(tab) {
            bag.closed();
        }
    }
}

/// The reader's `inventory_part`: "whole", or a row of the scroll bar.
fn part_of(value: &Json) -> Option<Part> {
    if value.text() == Some("whole") { Some(Part::Whole) } else { value.number().map(Part::Row) }
}

fn name(slot: &Json) -> Option<&str> {
    slot.get("name").and_then(Json::text).filter(|name| !name.is_empty())
}

/// Follows `_place`.
fn place(tab: &str, slot: &Json) -> Option<Place> {
    let truth = |field| slot.get(field).and_then(Json::truth);
    if truth("empty") == Some(true) {
        return Some(Place::Empty);
    }
    if let Some(name) = name(slot) {
        // A piece of equipment has no number; elsewhere one that is not read is covered
        let count = if tab == "equip" { 1 } else { slot.get("count").and_then(Json::whole)? };
        return Some(Place::Thing(Thing { name: name.into(), count }));
    }
    (truth("covered") == Some(false)).then_some(Place::Unnamed)
}
