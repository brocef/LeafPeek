//! What a program that feeds LeafPeek pictures is asked to send, when it sends only what changed: the size the interface is drawn at, the places of the
//! open panels, and what is wanted now. The time is always passed in. Follows `leafpeek/engine/asking.py`.

use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::sync::{Mutex, MutexGuard};

use picture::{Area, Grid, Pixels};
use reader::analysis::{Parts, corner, interface};
use reader::panels::Panel;
use reader::scale::{ABOVE, Source, decided_start};
use reader::status_bar::{BADGE, LEVEL, NAME as STATUS_BAR, locate};
use types::{Place, ReadArea};

use crate::subscriptions::locked;

/// Pixels of the interface around a panel's areas, so that one which moves a little is still read.
const MARGIN: i64 = 8;
const MOST_PLACES: usize = 16;
/// The last things asked for that a message may still name, and the window sizes whose interface is remembered.
const KEPT: usize = 8;
// When a whole picture goes, and a check strip with it; the sender goes by these.
pub const EVERY: i64 = 2;
pub const AT_MOST: i64 = 5;
pub const UNDER: f64 = 0.4;
pub const STRIP_EVERY: i64 = 30;
/// Seconds from one wish for a whole to the next.
const BETWEEN_WHOLES: f64 = 2.0;
/// Seconds after which a wish that is not met gets a new number.
const AGAIN: f64 = 10.0;
/// Seconds without a status bar before a full-size picture is wished.
const AWAY: f64 = 5.0;
/// Seconds from a full-size picture without one to the wish for the next; the last one repeats.
const WAITS: [f64; 4] = [10.0, 20.0, 40.0, 60.0];
/// The reader whose area tells where the status bar is.
pub(crate) const BADGE_READER: &str = "level_badge";
/// The full-size pixels of a check strip: the lowest rows, and the columns in the middle.
const STRIP_ROWS: i64 = 128;
const STRIP_COLUMNS: i64 = 1584;

/// What `check_strip` says beside what is wrong.
pub const AGREES: &str = "agrees";
pub const UNDECIDED: &str = "undecided";
/// The same, when the pixels are right and the interface is not doubled.
pub const NORMAL_SIZE: &str = "an interface at normal size";

/// The width and height of a picture.
pub type Size = (i64, i64);
/// The places of panels, in the order in which the panels are read.
pub type Places = Vec<(&'static str, Place)>;

/// The place of each panel that has areas in a picture of this full size, in pixels of the interface: all its readers' areas together, and for the status
/// bar the picture it is found by.
fn places_in(areas: &BTreeMap<&'static str, ReadArea>, panels: &[&dyn Panel], scale: i64, size: Size) -> Places {
    let mut places = Places::new();
    for panel in panels {
        let mut found: Vec<(i64, i64, i64, i64)> = Vec::new();
        let (mut width, mut height) = size;
        for reader in panel.readers() {
            // A full-size picture without a status bar can be read at another size.
            let Some(area) = areas.get(reader.name()).filter(|area| area.scale == scale) else { continue };
            let (left, top) = corner(area);
            (width, height) = ((size.0 - area.across) / scale, (size.1 - area.down) / scale);
            found.push((left, top, left + area.width / scale, top + area.height / scale));
            if reader.name() == BADGE_READER {
                let (top, left) = bar(area);
                found.push((left, top, left + BADGE.0, top + BADGE.1));
            }
        }
        let (Some(left), Some(top)) = (found.iter().map(|one| one.0).min(), found.iter().map(|one| one.1).min()) else { continue };
        let (Some(right), Some(bottom)) = (found.iter().map(|one| one.2).max(), found.iter().map(|one| one.3).max()) else { continue };
        let (left, top, right, bottom) = (left.max(0), top.max(0), right.min(width), bottom.min(height));
        if left < right && top < bottom && places.len() < MOST_PLACES {
            let (left, top) = ((left - MARGIN).max(0), (top - MARGIN).max(0));
            places.push((panel.name(), (left, top, (right + MARGIN).min(width) - left, (bottom + MARGIN).min(height) - top)));
        }
    }
    places
}

/// The top and left of the status bar, from where its level was read.
fn bar(badge: &ReadArea) -> (i64, i64) {
    let (left, top) = corner(badge);
    (top - LEVEL.1, left - LEVEL.0)
}

/// Where the check strip lies in a picture of this full size.
pub fn strip_place((width, height): Size) -> Place {
    let (wide, high) = (width.min(STRIP_COLUMNS), height.min(STRIP_ROWS));
    ((width - wide) / 2, height - high, wide, high)
}

/// Whether a sender halves as LeafPeek does: `strip` is the true part of a picture of this full size, and `held` the picture that was made from what it
/// sent, said to be halved from this start. `AGREES`, `UNDECIDED` where the strip shows no whole status bar and the pixels are the same, `NORMAL_SIZE`
/// where they are the same and the interface is not doubled (any more), and else what differs.
pub fn check_strip(strip: &Pixels, held: &Pixels, start: (usize, usize), exact: bool, size: Size) -> &'static str {
    let (left, top, wide, high) = strip_place(size);
    // The first row and column of the strip that begin a block.
    let (down, across) = ((start.0 as i64 - top).rem_euclid(2), (start.1 as i64 - left).rem_euclid(2));
    let area = ReadArea { x: 0, y: 0, width: wide, height: high, reason: "", scale: 2, down, across, browser: false, exact };
    let halved = interface(strip, &area);
    let cut = |top: i64, left: i64| Area { top: top as usize, left: left as usize, height: ((high - down) / 2) as usize, width: ((wide - across) / 2) as usize };
    let (halved, its) = (halved.view().cut(cut(0, 0)), held.view().cut(cut((top + down - start.0 as i64) / 2, (left + across - start.1 as i64) / 2)));
    if (halved.height(), halved.width()) != (its.height(), its.width()) || !halved.rows().eq(its.rows()) {
        return "other pixels";
    }
    let mut full = Grid::filled(size.1 as usize, size.0 as usize, [0; 3]);
    for (row, pixels) in strip.view().rows().enumerate() {
        for (to, from) in full.row_mut(top as usize + row).iter_mut().skip(left as usize).zip(pixels) {
            *to = *from;
        }
    }
    let full = Pixels::new(size.1 as usize, size.0 as usize, full.values().to_vec()).unwrap_or_default();
    let decided = decided_start(&full, true);
    let Ok(bar) = decided.bar.unwrap_or_else(|| locate(Source::Whole(decided.pixels.view()))) else { return UNDECIDED };
    // Black pixels above the strip could lead to another decision, so all that is measured there must lie in it. Beside it there are none of them: the
    // status bar is only looked for in the middle, and the strip is wider than what is measured there.
    let (scale, first) = decided.start.map_or((1, 0), |(first, _)| (2, first as i64));
    if scale * (bar.y - ABOVE).max(0) + first < top {
        return UNDECIDED;
    }
    match decided.start {
        None => NORMAL_SIZE,
        Some(its) if (its, decided.exact) == (start, exact) => AGREES,
        Some(_) => "another start of the interface's blocks, or another way to halve them",
    }
}

/// What can be wished, weakest first. Each is met by the taking of its own kind of picture or of a stronger one.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Wish {
    /// All of the interface, as a difference.
    Whole,
    /// The same, building on nothing.
    First,
    /// A picture of the full size.
    Full,
}

impl Wish {
    /// The word that the sender knows it by.
    pub fn word(self) -> &'static str {
        match self {
            Self::Whole => "whole",
            Self::First => "first",
            Self::Full => "P",
        }
    }
}

/// A picture that was taken.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Taken {
    /// Of the full size, and which.
    Full(Size),
    First,
    Whole,
    /// Only the places asked for.
    Part,
}

/// What to ask for. `EVERY`, `AT_MOST`, `UNDER` and `STRIP_EVERY` go with it.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Wanted {
    pub number: i64,
    pub full: Option<Size>,
    pub scale: Option<i64>,
    /// The top and left of the status bar, at double size.
    pub bar: Option<(i64, i64)>,
    pub places: Vec<Place>,
    /// Its number, and what for.
    pub wish: Option<(i64, Wish)>,
}

/// One thing that was asked for: its number, the size and scale of the pictures it was for, and the places.
type AskedFor = (i64, Option<Size>, Option<i64>, Places);

/// The state behind the lock of an `Asking`.
#[derive(Default)]
pub struct Wishes {
    /// Of the last full-size picture taken.
    size: Option<Size>,
    /// By window size: the interface's size, and where the status bar is, as the last full-size picture that showed one said. The latest at the end.
    known: VecDeque<(Size, i64, (i64, i64))>,
    /// The window size whose interface a check strip showed at normal size though it was known as doubled, and when; None once that is settled.
    resized: Option<(Size, f64)>,
    /// A check strip did not agree: only full-size pictures from then on.
    disagreed: bool,
    places: Places,
    /// Its number, what for, and since when it has this number.
    wish: Option<(i64, Wish, f64)>,
    wishes: i64,
    /// Wished as soon as `BETWEEN_WHOLES` allows.
    want_whole: bool,
    whole_wished: Option<f64>,
    /// When a picture last showed the status bar; None before any whole of this size.
    shown: Option<f64>,
    /// The last picture that was looked at for one showed none.
    away: bool,
    /// Full-size pictures wished since then because of that.
    tries: usize,
    /// When the next of them is wished.
    due: Option<f64>,
    number: i64,
    said: Option<Wanted>,
    asked: VecDeque<AskedFor>,
}

impl Wishes {
    fn known(&self) -> Option<(i64, (i64, i64))> {
        let size = self.size?;
        self.known.iter().find(|(its, ..)| *its == size).map(|(_, scale, bar)| (*scale, *bar))
    }

    /// How many pixels of a full-size picture one of the interface takes, 1 or 2; None while only full-size pictures can be taken.
    pub fn scale(&self) -> Option<i64> {
        if self.disagreed { None } else { self.known().map(|(scale, _)| scale) }
    }

    /// The places asked for with this number; None when it is too old, was never used, or was for pictures of another size.
    pub fn named(&self, number: i64) -> Option<Places> {
        let (_, size, scale, places) = self.asked.iter().find(|(its, ..)| *its == number)?;
        (scale.is_some() && (*size, *scale) == (self.size, self.scale())).then(|| places.clone())
    }

    // What the program that takes the pictures says

    pub fn taken(&mut self, taken: Taken) {
        let kind = match taken {
            Taken::Full(size) => {
                if self.size != Some(size) {
                    self.size = Some(size);
                    self.places.clear();
                    (self.shown, self.away, self.tries, self.due) = (None, false, 0, None);
                }
                Wish::Full
            }
            Taken::First => Wish::First,
            Taken::Whole => Wish::Whole,
            Taken::Part => return,
        };
        self.want_whole = false;
        self.wish = self.wish.filter(|(_, wished, _)| kind < *wished);
    }

    /// A message about a picture was refused, so nothing is held any more. `full`: about one of the full size.
    pub fn refused(&mut self, full: bool, now: f64) {
        self.raise(if full || self.scale().is_none() { Wish::Full } else { Wish::First }, now);
    }

    /// A check strip showed that halving gives other pixels than the player's screen has. That does not mend itself.
    pub fn disagreed(&mut self, now: f64) {
        self.places.clear();
        (self.disagreed, self.want_whole, self.away, self.due) = (true, false, false, None);
        self.raise(Wish::Full, now);
    }

    /// A check strip showed that halving gives the true pixels, from a doubled interface.
    pub fn agreed(&mut self) {
        self.resized = None;
    }

    /// A check strip showed the true pixels of an interface at normal size, in a window known to have a doubled one: the player changed it. What is known of
    /// this window size is forgotten, and a full-size picture wished, which tells the new one. False when that happened before at this size and nothing
    /// settled it since: then asking for full-size pictures would never end.
    pub fn resized(&mut self, now: f64) -> bool {
        let Some(size) = self.size.filter(|size| self.resized.is_none_or(|(its, _)| its != *size)) else { return false };
        self.resized = Some((size, now));
        self.known.retain(|(its, ..)| *its != size);
        self.places.clear();
        (self.want_whole, self.away, self.tries, self.due) = (false, false, 0, None);
        self.raise(Wish::Full, now);
        true
    }

    // What the engine says

    /// What was found in a picture of this full size: the areas of this picture alone, the panels that were looked for, and those that were not in their
    /// places. Pictures wait, so it can be one from before the last that was taken.
    pub fn seen(&mut self, now: f64, size: Size, parts: Option<&Parts>, found: (&BTreeMap<&'static str, ReadArea>, &BTreeSet<&'static str>), panels: &[&dyn Panel]) {
        let (areas, lost) = found;
        let badge = areas.get(BADGE_READER);
        if self.disagreed || Some(size) != self.size {
            return;
        }
        if let (None, Some(badge)) = (parts, badge) {
            if let Some((_, since)) = self.resized.filter(|(its, _)| *its == size) {
                if badge.scale == 1 {
                    self.resized = None;
                } else if now < since {
                    return; // it waited since before the interface was seen to be at normal size
                }
            }
            self.remember(size, badge);
        }
        let Some(scale) = self.scale() else { return };
        if parts.is_some_and(|parts| scale != if parts.start.is_none() { 1 } else { 2 }) {
            return;
        }
        if let Some(sent) = parts.and_then(|parts| parts.places.as_ref()) {
            // A panel that a whole has shown elsewhere since this part was asked for keeps its new place.
            let gone: Vec<&str> = self.places.iter().filter(|one| lost.contains(one.0) && sent.contains(one)).map(|(panel, _)| *panel).collect();
            self.places.retain(|(panel, _)| !gone.contains(panel));
            self.want_whole |= !gone.is_empty();
            self.away = badge.is_none() && (self.away || gone.contains(&STATUS_BAR));
        } else {
            if let (Some(_), Some(badge)) = (parts, badge) {
                self.remember(size, badge);
            }
            self.places = places_in(areas, panels, scale, size);
            (self.want_whole, self.away) = (false, badge.is_none());
        }
        if badge.is_some() {
            (self.shown, self.tries, self.due) = (Some(now), 0, None);
        } else if self.away {
            self.miss(now, parts.is_some_and(|parts| parts.places.is_none()));
        }
    }

    fn remember(&mut self, size: Size, badge: &ReadArea) {
        self.known.retain(|(its, ..)| *its != size);
        self.known.push_back((size, badge.scale, bar(badge)));
        while self.known.len() > KEPT {
            self.known.pop_front();
        }
    }

    /// A picture showed no status bar. A loading screen shows none for a moment; one that stays away can mean another interface size, which only a full-size
    /// picture tells.
    fn miss(&mut self, now: f64, whole: bool) {
        let shown = *self.shown.get_or_insert(now);
        if self.tries == 0 {
            if whole && now - shown >= AWAY {
                self.attempt(now);
            }
        } else if self.due.is_none() && !matches!(self.wish, Some((_, Wish::Full, _))) {
            self.due = WAITS.get(self.tries.min(WAITS.len()) - 1).map(|wait| now + wait);
        }
    }

    fn attempt(&mut self, now: f64) {
        (self.tries, self.due) = (self.tries + 1, None);
        self.raise(Wish::Full, now);
    }

    // What to ask for

    /// Wishes this, unless the same or something stronger is wished already.
    fn raise(&mut self, kind: Wish, now: f64) {
        if self.wish.is_none_or(|(_, wished, _)| kind > wished) {
            self.wishes += 1;
            self.wish = Some((self.wishes, kind, now));
        }
    }

    /// What to ask for now, with a new number; None when it is what was asked for last.
    pub fn current(&mut self, now: f64) -> Option<Wanted> {
        self.pass(now);
        let scale = self.scale();
        let bar = self.known().filter(|_| scale == Some(2)).map(|(_, bar)| bar);
        let places = self.places.iter().map(|(_, place)| *place).collect();
        let wanted = Wanted { number: self.number, full: self.size, scale, bar, places, wish: self.wish.map(|(number, kind, _)| (number, kind)) };
        if self.said.as_ref() == Some(&wanted) {
            return None;
        }
        self.number += 1;
        let wanted = Wanted { number: self.number, ..wanted };
        self.said = Some(wanted.clone());
        self.asked.push_back((self.number, self.size, scale, self.places.clone()));
        while self.asked.len() > KEPT {
            self.asked.pop_front();
        }
        Some(wanted)
    }

    /// What only the time brings.
    fn pass(&mut self, now: f64) {
        if self.due.is_some_and(|due| now >= due) {
            self.attempt(now);
        }
        if (self.want_whole || self.away) && self.whole_wished.is_none_or(|wished| now - wished >= BETWEEN_WHOLES) {
            self.want_whole = false;
            if self.wish.is_none() {
                self.raise(Wish::Whole, now);
                self.whole_wished = Some(now);
            }
        }
        if let Some((number, _, since)) = &mut self.wish
            && now - *since >= AGAIN
        {
            self.wishes += 1;
            (*number, *since) = (self.wishes, now);
        }
    }
}

/// The wishes for several threads: the engine's says what it found in each picture, and those of the program that uses it say what was taken or refused,
/// and read what to ask for.
#[derive(Default)]
pub struct Asking(Mutex<Wishes>);

impl Asking {
    /// While this is held, nothing changes from another thread. For handing a picture over and saying that it was taken as one step: the engine could
    /// otherwise have read it before that is said.
    pub fn still(&self) -> MutexGuard<'_, Wishes> {
        locked(&self.0)
    }
}
