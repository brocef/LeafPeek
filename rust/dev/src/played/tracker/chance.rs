//! Bags by chance: things are picked up, used, moved, covered and sold, and the messages of the game come late, shortened or never. Thousands were tried against
//! planted faults (`write-played tracker --tries`), and those stay that notice one which no other run does.

use types::{Inventory, Slot, Value};

use super::counting::{Besides, WINDOW, ZERO, gained, play, with};
use super::settings;
use crate::played::Run;
use crate::played::messages::{Chance, Writing};
use crate::played::playing::Of;

/// The numbers of the runs that are in the book.
pub const KEPT: [u64; 12] = [253_004, 307_005, 1_000_260, 1_000_622, 1_000_734, 1_000_790, 1_000_941, 1_001_065, 1_001_420, 1_001_958, 2_326_003, 3_326_000];

const MILLION: u64 = 1_000_000;
pub const COLUMNS: usize = 5;
/// The places that are in sight at once.
pub const SIGHT: usize = 30;
const SHORT: &str = "Overall Armor DE...";
const THINGS: [&str; 6] = ["Leaf", "Tree Branch", "Snail Shell", "Squishy Liquid", "Overall Armor DEX Scroll 10%", "Overall Armor DEX Scroll 60%"];
/// Seconds after a thing came until its message, near the limits of the counting rule.
const DELAYS: [f64; 16] = [-1.0, -0.25, 0.0, 0.0, 0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 2.05, 2.25, 3.0, 4.0, 4.25, 6.0];
const PAUSES: [f64; 12] = [0.25, 0.25, 0.5, 0.5, 0.5, 0.5, 0.5, 0.75, 1.0, 2.0, 5.0, 10.0];

#[derive(Clone, Copy, PartialEq)]
enum Hidden {
    /// Something lies over the place.
    Covered,
    /// The reader cannot tell.
    Unsure,
    /// The thing is in plain view and has no name here.
    Unnamed,
}

/// Which part of a tab is in sight that has so many rows more than can be seen at once, and is scrolled down by `row` of them.
pub fn part(rows: usize, row: usize) -> Value {
    match (rows, row) {
        (0, _) => Value::Text("whole".to_owned()),
        (_, 0) => Value::Whole(15),
        (rows, row) if row == rows => Value::Whole(166),
        (_, row) => Value::Whole(15 + 25 * row as i64),
    }
}

struct Bag {
    chance: Chance,
    tab: &'static str,
    places: Vec<Option<(&'static str, i64)>>,
    /// Until when a place is hidden, and how.
    hidden: Vec<(usize, f64, Hidden)>,
    /// The messages that still come: when, which name and how many.
    messages: Vec<(f64, &'static str, i64)>,
    /// How many rows the part in sight is scrolled down.
    row: usize,
    now: f64,
    writing: Writing,
}

impl Bag {
    fn things(&self) -> &'static [&'static str] {
        if self.tab == "use" { &THINGS } else { THINGS.get(..4).unwrap_or(&THINGS) }
    }

    /// One of the places that hold something, or that hold nothing.
    fn place(&mut self, full: bool) -> Option<usize> {
        let found: Vec<usize> = self.places.iter().enumerate().filter(|(_, place)| place.is_some() == full).map(|(i, _)| i).collect();
        let near = if full || self.chance.percent(40) { found.len() } else { 1 };
        self.chance.of(found.get(..near.min(found.len())).unwrap_or_default())
    }

    fn put(&mut self, name: &'static str, count: i64) {
        let there = self.places.iter_mut().flatten().find(|(one, _)| *one == name).filter(|_| self.tab != "equip");
        match there {
            Some((_, there)) => *there += count,
            None => {
                if let Some(place) = self.place(false).and_then(|place| self.places.get_mut(place)) {
                    *place = Some((name, count));
                }
            }
        }
    }

    fn picked_up(&mut self) {
        let Some(name) = self.chance.of(self.things()) else { return };
        let count = if self.tab != "equip" && self.chance.percent(15) { 2 + self.chance.below(9) as i64 } else { 1 };
        self.put(name, count);
        if self.chance.percent(88) {
            let told = if name.starts_with("Overall") && self.chance.percent(60) { SHORT } else { name };
            let delay = self.chance.of(&DELAYS).unwrap_or(0.0);
            self.messages.push(((self.now + delay).max(ZERO), told, count));
        }
    }

    fn lost(&mut self) {
        let (Some(place), many) = (self.place(true), self.chance.percent(35)) else { return };
        let some = self.chance.below(12) as i64;
        if let Some(place) = self.places.get_mut(place) {
            *place = place.map(|(name, count)| (name, if many { some.min(count) } else { count - 1 })).filter(|(_, count)| *count > 0);
        }
    }

    fn moved(&mut self) {
        let (Some(from), Some(to)) = (self.place(true), self.place(self.places.len() % 2 == 0)) else { return };
        let to = if self.chance.percent(50) { to } else { self.place(false).unwrap_or(to) };
        if from == to {
            return;
        }
        let (one, other) = (self.places.get(from).copied().flatten(), self.places.get(to).copied().flatten());
        let (from_now, to_now) = match (one, other) {
            (Some((name, count)), Some((there, more))) if name == there => (None, Some((name, count + more))),
            _ => (other, one),
        };
        for (place, holds) in [(from, from_now), (to, to_now)] {
            if let Some(place) = self.places.get_mut(place) {
                *place = holds;
            }
        }
    }

    fn hide(&mut self) {
        let how = self.chance.of(&[Hidden::Covered, Hidden::Covered, Hidden::Unsure, Hidden::Unnamed, Hidden::Unnamed]).unwrap_or(Hidden::Covered);
        let long = self.chance.of(&[0.25, 0.5, 1.0, 2.0, 3.0, 9.75, 10.0, 10.25, 14.0]).unwrap_or(1.0);
        let many = if how == Hidden::Unnamed { 1 } else { self.chance.of(&[1, 1, 2, 3, 10, 11, 14]).unwrap_or(1) };
        let first = if self.chance.percent(60) { self.place(true).unwrap_or(0) } else { self.chance.below(self.places.len() as u64) };
        self.hidden.extend((first..first + many).map(|place| (place, self.now + long, how)));
    }

    /// The messages that came by now.
    fn tell(&mut self) {
        let now = self.now;
        self.messages.sort_by(|one, other| one.0.total_cmp(&other.0));
        let come = self.messages.iter().take_while(|(time, ..)| *time <= now).count();
        for (time, name, count) in self.messages.drain(..come).collect::<Vec<_>>() {
            self.writing.told("item_gained", time, gained(name, count, self.tab));
            self.writing.same_picture(now);
        }
    }

    fn look(&mut self) {
        let now = self.now;
        self.hidden.retain(|(_, until, _)| *until > now);
        let rows = (self.places.len() - SIGHT) / COLUMNS;
        let first = self.row * COLUMNS;
        let slots = self.places.iter().enumerate().skip(first).take(SIGHT).map(|(at, place)| {
            let hidden = self.hidden.iter().find(|(place, ..)| *place == at).map(|(.., how)| *how);
            match (hidden, place) {
                (Some(Hidden::Covered), _) => Slot { covered: Some(true), ..Slot::default() },
                (Some(Hidden::Unsure), _) => Slot::default(),
                (_, None) => Slot { empty: true, ..Slot::default() },
                (Some(Hidden::Unnamed), Some(_)) => Slot { covered: Some(false), ..Slot::default() },
                (None, Some((name, count))) => Slot { name: Some((*name).to_owned()), count: (self.tab != "equip").then_some(*count), ..Slot::default() },
            }
        });
        let mut shown = play(now);
        let inventory = Inventory { tab: Some(self.tab.to_owned().into()), slots: slots.collect(), mesos: None };
        shown.set("inventory", Value::Inventory(inventory));
        let part = part(rows, self.row);
        if !self.chance.percent(3) {
            shown.set("inventory_part", part);
        }
        shown.area("inventory", WINDOW, "");
        self.writing.picture(shown);
    }

    fn closed(&mut self, shop: bool) {
        let mut shown = play(self.now);
        if shop {
            shown.area("shop", (300, 150, 500, 400), "");
        }
        self.writing.picture(shown);
    }

    fn pause(&mut self) {
        self.now += self.chance.of(&PAUSES).unwrap_or(0.5);
    }

    /// After End the player shows the tab once more, with the hand or a thing without a name in it.
    fn shown_once_more(&mut self) {
        self.writing.click_on_nothing("End");
        self.closed(false);
        self.now += 1.0;
        for _ in 0..self.chance.below(3) {
            self.picked_up();
        }
        for _ in 0..1 + self.chance.below(3) {
            self.hide();
        }
        self.hidden.iter_mut().for_each(|(_, until, _)| *until += 2.5);
        let steps = 6 + self.chance.below(6);
        for _ in 0..steps {
            self.look();
            self.tell();
            match self.chance.below(8) {
                0 => self.moved(),
                1 => self.picked_up(),
                2 => self.hide(),
                _ => {}
            }
            self.now += 0.5;
        }
    }

    /// What happens between two pictures.
    fn happens(&mut self) {
        // The larger a tab, the more it is scrolled
        let what = if self.places.len() > SIGHT && self.chance.percent(30) { 60 } else { self.chance.below(100) };
        match what {
            0..=29 => self.picked_up(),
            30..=39 => self.lost(),
            40..=45 => self.moved(),
            46..=53 => self.hide(),
            54..=57 => {
                self.closed(false);
                self.pause();
            }
            58 => {
                self.closed(true);
                self.now += 6.0;
            }
            59 => ["Pause", "Resume"].into_iter().for_each(|button| self.writing.click_on_nothing(button)),
            60..=69 => {
                let rows = (self.places.len() - SIGHT) / COLUMNS;
                self.row = if self.chance.percent(80) { if self.row == 0 { rows } else { 0 } } else { self.chance.below(rows as u64 + 1) };
            }
            _ => {}
        }
    }
}

/// The run of this number: a bag by chance from 1,000,000 on. Else one of the older book's runs with something besides: 1000 times its place, and which look, for one
/// more of everything; the same from 2,000,000 on for End; and from 3,000,000 on for the other tabs. None where a number has no run.
pub fn of(number: u64) -> Option<Run> {
    let whole = |number: u64| usize::try_from(number).ok();
    let (case, look) = (whole(number % MILLION / 1000)?, whole(number % 1000)?);
    match number / MILLION {
        0 => with(case, Besides::OneMore(look)),
        1 => Some(bag(number)),
        2 => with(case, Besides::End(look)),
        3 if look == 0 => with(case, Besides::OtherTabs),
        // Whole evenings with EXP, deaths, mesos, shops and pauses, whose numbers 1 to 6 are in the book
        4 if !number.is_multiple_of(MILLION) => Some(with_a_clock(super::evenings::long(number % MILLION))),
        // Restless ones, of which the book has none: many short sessions, two characters, and tabs that need scrolling
        5 if !number.is_multiple_of(MILLION) => Some(with_a_clock(super::restless::restless(number % MILLION))),
        _ => None,
    }
}

/// The date goes on, a second with each message. In the book it stands still, and all sessions of an evening begin in the same second. The plugin in TypeScript takes
/// a kept session for one of the list when the two have the same beginning, which then happens where it never does on a real computer.
fn with_a_clock(mut run: Run) -> Run {
    for (second, step) in run.steps.iter_mut().enumerate() {
        step.beside.date = Some(format!("2026-12-22T{:02}:{:02}:{:02}+01:00", 20 + second / 3600, second / 60 % 60, second % 60));
    }
    run
}

fn bag(number: u64) -> Run {
    let mut chance = Chance(number.wrapping_mul(0x9e37_79b9_7f4a_7c15) ^ 0x5eed);
    let tab = chance.of(&["etc", "etc", "etc", "use", "use", "equip"]).unwrap_or("etc");
    let rows = if chance.percent(35) { 1 + chance.below(6) } else { 0 };
    let mut writing = Writing::new(Of::Tracker, format!("bag by chance {number}"));
    writing.beside().date = Some("2026-12-27T19:58:07-05:00".to_owned());
    writing.hello(settings(false, 2));
    writing.picture(play(ZERO - 0.25));
    writing.same_picture(ZERO);
    writing.click("Start session");
    let mut bag = Bag { chance, tab, places: vec![None; SIGHT + rows * COLUMNS], hidden: Vec::new(), messages: Vec::new(), row: 0, now: ZERO, writing };
    for _ in 0..1 + bag.chance.below(8) {
        if let (Some(name), count, Some(place)) = (bag.chance.of(bag.things()), 1 + bag.chance.below(12) as i64, bag.place(false)) {
            bag.places.iter_mut().skip(place).take(1).for_each(|place| *place = Some((name, if tab == "equip" { 1 } else { count })));
        }
    }
    if bag.chance.percent(10) {
        bag.hide();
    }
    // Only where every tab was seen from the start is the sum of all items sure
    if bag.chance.percent(35) {
        for other in ["equip", "use", "etc"].into_iter().filter(|other| *other != tab) {
            let places = vec![None; SIGHT];
            let (places, hidden) = (std::mem::replace(&mut bag.places, places), std::mem::take(&mut bag.hidden));
            bag.tab = other;
            for _ in 0..2 {
                bag.look();
                bag.now += 0.25;
            }
            (bag.places, bag.hidden, bag.tab) = (places, hidden, tab);
        }
    }
    let steady = if bag.chance.percent(80) { 6 } else { bag.chance.below(6) };
    let (restless, apart) = (bag.chance.percent(35), bag.chance.of(&[0.5, 0.5, 0.5, 0.51, 1.02, 2.04]).unwrap_or(0.5));
    for _ in 0..steady {
        if restless && bag.chance.percent(40) {
            bag.happens();
            bag.tell();
        }
        bag.look();
        bag.now += apart;
        if rows > 0 && restless && bag.chance.percent(50) {
            bag.row = if bag.row == 0 { rows } else { 0 };
        }
    }
    let steps = 8 + bag.chance.below(30);
    let ends = bag.chance.percent(30).then_some(steps * 2 / 3);
    for step in 0..steps {
        if ends == Some(step) {
            bag.writing.click_on_nothing("End");
        }
        bag.happens();
        let first = bag.chance.percent(50);
        if first {
            bag.tell();
        }
        bag.look();
        if !first {
            bag.tell();
        }
        if bag.chance.percent(60) {
            bag.now += 0.25;
            bag.look(); // read a second time, as nearly always in a game
        }
        bag.pause();
    }
    if bag.chance.percent(50) {
        bag.shown_once_more();
    }
    bag.now += 7.0;
    bag.tell();
    bag.look();
    bag.writing.message(types::protocol::send::goodbye());
    bag.writing.done()
}
