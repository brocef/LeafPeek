//! Counts what came into one tab of the inventory and what went: the game's messages, corrected by what the player shows of the tab.
//! Follows `leafpeek/plugins/progression_tracker/bag.py`, where the reasons for the numbers are.
//!
//! It knows no clock, no panel and no file. Times are the pictures' own, on the clock of the events.
//!
//! - `told.rs`: the messages of one name, and what was seen to go.
//! - `stretch.rs`: the looks and messages between two times at which comparing began anew.
//! - `look.rs`: how the pictures become a look, and how the halves of a larger tab are joined.
//! - `compare.rs`: how a look is compared with those before it.
//! - `counts.rs`: what the looks and the messages say together.

mod compare;
mod counts;
mod look;
mod stretch;
mod told;

use std::cell::RefCell;
use std::collections::{BTreeMap, BTreeSet};
use std::sync::Arc;

use stretch::Stretch;
use told::Gone;

/// The places in sight at once.
pub const SLOTS: usize = 30;
/// Seconds in which a first look settles, and in which a thing keeps its name that is not read.
const LATE: f64 = 2.0;
/// A gain's message can be first read this many seconds after the bag showed the gain.
const MESSAGE: f64 = 4.0;
/// Seconds from Start in which the bag must be shown for a count to be checked.
const ASK: f64 = 60.0;
/// Seconds: what was seen to go lies on the ground for so long, and a message of it then tells of the same ones, picked up again.
const BACK: f64 = 180.0;
/// More of one stack than this nobody uses in a second. In the use tab only what leaves a stack faster was thrown down, or moved.
const A_SECOND: f64 = 10.0;
/// Seconds: what goes at once, as with one shot, may be as much as in this time.
const A_SHOT: f64 = 0.5;
/// Places that may be covered after End in a tab that still counts as seen: a hand and the description under it.
const MOST_COVERED: usize = 10;
/// The most seconds between the readings of a larger tab's top and end that make a whole tab together.
const JOIN: f64 = 10.0;
/// Seconds: what was last read longer before the newest look than this, as under a hand that rests, is not checked.
const FRESH: f64 = 10.0;
/// How the end of a larger tab is laid under its top. An end more than five rows further down has nothing in common with it.
const IN_A_ROW: usize = 5;
const MOST_ROWS: usize = 5;
/// By how many more a stack can have grown between the readings of both halves; more were put onto it.
const A_FEW: i64 = 5;
/// Different names that both halves must have.
const IN_COMMON: usize = 3;

/// An item's name. It is kept in many places at once, so all of them share one text.
pub type Name = Arc<str>;

/// Which part of a tab is in sight, as the reader's `inventory_part` tells it.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Part {
    /// One that needs no scrolling is seen whole.
    Whole,
    /// The row of the scroll bar at which its handle begins, between the top and the end.
    Row(f64),
}

impl Part {
    pub const TOP: Self = Self::Row(15.0);
    pub const END: Self = Self::Row(166.0);
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Thing {
    pub name: Name,
    pub count: i64,
}

/// What a place holds. One that was not read is a None in its place.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Place {
    Empty,
    /// Something in plain view that has no name here.
    Unnamed,
    Thing(Thing),
}

/// What lies in a place, and when that was last read.
#[derive(Debug, Clone, PartialEq)]
struct Placed {
    what: Place,
    at: f64,
}

/// The bag rose by `count` more than was told: the messages of these gains may still come. Follows `Rise`.
#[derive(Debug, Clone)]
struct Rise {
    /// The stretch that it belongs to, by its number.
    stretch: usize,
    name: Name,
    seen: f64,
    /// The time of the item's look, which can be older than `seen`.
    at: f64,
    count: i64,
    /// The parts of the tab that took it for no gain, until its message comes.
    unsure: Vec<Part>,
}

/// Several of a thing that left a stack from one picture to the next.
#[derive(Debug, Clone)]
struct Left {
    part: Part,
    place: usize,
    name: Name,
    gone: Gone,
}

/// Whether this can be the thing that a message names only in part ("Overall Armor DE..."), as the game does where the line is too long. The
/// game's letters have the straight apostrophe alone. Follows `_begins`.
fn begins(name: &str, short: &str) -> bool {
    short.strip_suffix("...").is_some_and(|start| name.replace('\u{2019}', "'").starts_with(start))
}

fn sum(one: (i64, i64), other: (i64, i64)) -> (i64, i64) {
    (one.0 + other.0, one.1 + other.1)
}

/// Follows `Bag`.
#[derive(Debug, Clone)]
pub struct Bag {
    tab: &'static str,
    /// When the session began.
    pub start: f64,
    /// After End, when the player only shows the tab once more.
    pub ending: bool,
    /// Whether its things are only collected; else they are also used up.
    collected: bool,
    /// All that was told.
    messages: BTreeMap<Name, i64>,
    /// The names among them that the game shortened and that could be several things.
    short: BTreeSet<Name>,
    /// The names of which a message told more than one.
    several: BTreeSet<Name>,
    /// Of a kept session: what its bag had more than the messages, and what was used.
    kept: BTreeMap<Name, (i64, i64)>,
    /// All but the last. A stretch keeps its number, so that a `Rise` finds it.
    over: Vec<Stretch>,
    /// The last one, in which comparing goes on.
    stretch: Stretch,
    /// What `long_over` found.
    long_over: RefCell<BTreeMap<Name, (i64, i64)>>,
    rises: Vec<Rise>,
    first_message: f64,
    changes: u64,
    part: Option<Part>,
    /// When it came into sight.
    opened: f64,
    /// The last picture.
    before: Option<Vec<Option<Place>>>,
    places: Vec<Option<Placed>>,
    /// What each place had, also if it was read only once or is forgotten since.
    last: Vec<Option<Place>>,
    /// What each place had when it was last read in any picture, and when that was.
    now: Vec<Option<Placed>>,
    /// Of which thing several left a stack from one picture to the next, until a look shows whether the tab lacks them: thrown down, handed in,
    /// moved or read wrong. In the use tab only when they are more than anybody uses in that time. In the order in which each place first had one.
    left: Vec<Left>,
    /// The names of all looks.
    seen: BTreeSet<Name>,
    /// What `fits` found, until there is another name.
    fitting: RefCell<BTreeMap<Name, Vec<Name>>>,
    /// How many more of a thing the places have than when this part came into sight, without those that left.
    came: BTreeMap<Name, i64>,
    /// When some of a thing were last seen to leave a place: moved, put onto others, or gone.
    less: BTreeMap<Name, f64>,
    /// When something was last seen to leave its place.
    moved: f64,
    /// Up to when the newest look knows the tab.
    as_of: f64,
    /// How often the tab came into sight, in whichever part.
    openings: i64,
    visit: i64,
    unnamed: i64,
    /// Whether anything in the tab had no name at any time, longer than for a moment.
    nameless: bool,
    /// How many rows further down the end of a larger tab lies than its top, once that is known.
    rows: Option<usize>,
}

impl Bag {
    pub fn new(tab: &'static str, start: f64) -> Self {
        Self {
            tab,
            start,
            ending: false,
            collected: tab != "use",
            messages: BTreeMap::new(),
            short: BTreeSet::new(),
            several: BTreeSet::new(),
            kept: BTreeMap::new(),
            over: Vec::new(),
            stretch: Stretch::default(),
            long_over: RefCell::default(),
            rises: Vec::new(),
            first_message: f64::INFINITY,
            changes: 0,
            part: None,
            opened: 0.0,
            before: None,
            places: vec![None; SLOTS],
            last: vec![None; SLOTS],
            now: vec![None; SLOTS],
            left: Vec::new(),
            seen: BTreeSet::new(),
            fitting: RefCell::default(),
            came: BTreeMap::new(),
            less: BTreeMap::new(),
            moved: f64::NEG_INFINITY,
            as_of: f64::INFINITY,
            openings: 0,
            visit: 0,
            unnamed: 0,
            nameless: false,
            rows: None,
        }
    }

    /// Goes up whenever a count or a mark may be another one.
    pub fn changes(&self) -> u64 {
        self.changes
    }

    // What comes in

    /// Counts from before, of a session that was kept. No look of that time is known, so there is no mark from here on.
    pub fn keep(&mut self, name: &Name, gained: i64, used: i64, messages: i64) {
        self.changes += 1;
        let kept = self.kept.entry(name.clone()).or_default();
        *kept = (kept.0 + gained - messages, kept.1 + used);
        self.tell(name, messages);
        self.first_message = f64::NEG_INFINITY;
    }

    fn tell(&mut self, name: &Name, count: i64) {
        *self.messages.entry(name.clone()).or_default() += count;
        if name.ends_with("...") {
            self.short.insert(name.clone());
        }
    }

    /// A message. One of a gain that the bag showed already, a moment before, belongs to that look.
    pub fn told(&mut self, time: f64, name: &Name, count: i64) {
        self.changes += 1;
        self.tell(name, count);
        if count > 1 {
            self.several.insert(name.clone());
        }
        self.first_message = self.first_message.min(time);
        self.rises.retain(|rise| rise.count != 0 && time <= rise.seen + MESSAGE);
        if self.collected && count > 1 {
            // No look has shown yet whether the tab lacks them, but now it is certain
            let (certain, others) = std::mem::take(&mut self.left).into_iter().partition(|left| left.name == *name && told::as_many(count, left.gone.count));
            self.left = others;
            for left in certain {
                self.stretch.went(name, left.gone, time);
            }
        }
        let mut again = self.stretch.pay_back(name, time, count);
        let (mut count, newest) = (count, self.over.len());
        for rise in &mut self.rises {
            if count == 0 || !(rise.name == *name || begins(&rise.name, name)) {
                continue;
            }
            let matched = count.min(rise.count);
            rise.count -= matched;
            let Some(stretch) = (if rise.stretch == newest { Some(&mut self.stretch) } else { self.over.get_mut(rise.stretch) }) else { continue };
            stretch.add(name, time.min(rise.at), matched, again.min(matched));
            for part in &rise.unsure {
                if let Some(sight) = stretch.sight_mut(*part) {
                    sight.looks.add_to_first(&rise.name, -matched);
                }
            }
            if time > rise.seen + LATE
                && let Some(whole) = stretch.sight_mut(Part::Whole)
            {
                whole.unsure.insert(rise.name.clone()); // it can be of another gain, which the bag did not show yet
            }
            (count, again) = (count - matched, again - again.min(matched));
            if rise.stretch + 1 < newest {
                self.long_over.borrow_mut().clear();
            }
        }
        if count != 0 {
            self.stretch.add(name, time, count, again);
        }
    }

    /// The tab, or this part of it, is out of sight.
    pub fn closed(&mut self) {
        (self.part, self.before) = (None, None);
        self.places.fill(None);
        self.last.fill(None);
        self.now.fill(None);
        self.came.clear();
    }

    /// Comparing begins anew: what happens to the bag now is no gain and no loss. What was found stays. `another`: it may be another character's,
    /// whose tab can be of another size.
    pub fn forget(&mut self, another: bool) {
        self.closed();
        self.changes += 1;
        if another {
            self.rows = None;
        }
        if !self.stretch.sights.is_empty() {
            if let Some(before) = self.over.last() {
                for (name, found) in self.long_over.borrow_mut().iter_mut() {
                    *found = sum(*found, self.correction(before, name));
                }
            }
            let gone = if another { BTreeMap::new() } else { self.stretch.gone.clone() }; // what lies on the ground lies there still
            let gone = gone.into_iter().map(|(name, gone)| (name, gone.into_iter().map(|one| Gone { earlier: true, ..one }).collect())).collect();
            self.over.push(std::mem::replace(&mut self.stretch, Stretch { gone, ..Stretch::default() }));
        }
        self.first_message = f64::NEG_INFINITY; // no mark from here on
    }

    /// The names by which messages may tell of this thing. Follows `_told_as`.
    fn told_as(&self, name: &Name) -> Vec<Name> {
        std::iter::once(name).chain(self.short.iter().filter(|short| begins(name, short))).cloned().collect()
    }
}
