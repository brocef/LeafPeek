//! Visits to player shops: one shop window from when it opens to when it closes, gathered from every picture of it, and the sales since the same shop's previous
//! visit. Follows `leafpeek/plugins/market_analyzer/visits.py`.
//!
//! The player's own shop stays open for long stretches, so its visit is cut into parts while it is open: each part is a visit record of its own, compared with
//! the part before it. The visit keeps a top view, the rows of the list's first places as two pictures in a row showing the first row read them alike, place by
//! place. A cut happens only when that view changes: a picture at the top shows a change, and the next such picture shows the same change, with every changed
//! place read in both. No reading from a single picture enters the view or the rows a part is compared by. A picture in which the changed row is not read, since a
//! description lies over it, says nothing about it: what was seen of the row waits for the next picture that reads it.
//!
//! A list too short to scroll is in sight whole, so its places after the last row are known to be empty (`past_end`). A row put in there joins the visit and ends
//! nothing. A row taken out moves the rows below it up, which can look like a sale when some of them are covered; what a row taken out explains as well is never
//! counted as a sale (`rows_moved_up`).
//!
//! A row of the own shop is known through its counts (`Stack`): its stock is believed only to fall, so a count no higher than the row's newest one is the same
//! row, sold from, and a part lists the row once, at the count it had first. Where the belief is wrong, because the player added to a stack of an open shop, the
//! row is listed once too often (`Visit::unsure`).
//!
//! Sales are found by the places of the rows (`sold_since`, `slot_sales`), from what each place surely showed last in the one visit to what it showed last in the
//! next. The listed rows decide only against a record of an older LeafPeek that has no places (`compare`), and give an item's old price.
//!
//! The own shop's button "Open Store" says whether the shop is open or still being stocked, when nobody can buy. A visit being stocked (`Visit::stocking`) is kept
//! in memory and has no record; only that the shop is being stocked is stored, so that the next visit of it is taken for its opening, however long after
//! (`Visits::stocked`). Its record begins with the opening (`Visit::opens`), which forgets every row read before it: a count from then can be old, and would look
//! like a sale. What the whole list had is known all the same where every page was followed (`stocking::Listed`), and then the record lists it. What is seen to be
//! sold in the first part counts there, place by place (`Visit::watches`). While the button does not read, no rows are taken for a minute (`UNREAD`): the shop can
//! be another one, being stocked. Then it is recorded all the same, or a covered button would leave a whole evening out.

use std::cell::RefCell;
use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::rc::Rc;

use crate::pictures::{Change, Picture, Waiting, change, confirmed, filled, is_past_end, news, places_of, rows_moved_up};
pub use crate::rows::{Button, Look, Row, Sale};
use crate::slot_sales::{Kind, Sight, sold_between};
use crate::small::{Counted, Ordered};
use crate::spot::{Page, Spot};
use crate::stacks::whole_stack;
pub use crate::visit::{Stack, Visit, own};
use crate::worlds::counts_for;

/// Seconds without the shop window that end a visit. But one picture without it ends none, however late the next one comes: that one may show it again.
pub const GONE: f64 = 2.0;
/// Seconds between rewrites of an open visit.
pub const WRITE_EVERY: f64 = 10.0;
/// Seconds within which the same shop seen again continues its visit.
const JOIN: f64 = 60.0;
/// Seconds for which the own shop's rows wait for the button "Open Store" to read; then the shop is taken to be open.
const UNREAD: f64 = 60.0;
/// Visits without a channel that are remembered, in case it is read later.
const UNPLACED: usize = 500;
/// A visit is continued, but not one that began this long ago, so looking in again and again does not make one endless visit.
const LONGEST: f64 = 300.0;

/// A visit that several places know at once: it is open, or waits to be written, or for its channel, and goes on changing meanwhile.
pub type Shared = Rc<RefCell<Visit>>;

/// A shop, by its seller and server.
pub type Shop = (String, Option<String>);

/// What is known beside the shop in a picture, each where it is known.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Context {
    pub server: Option<String>,
    pub channel: Option<i64>,
    pub map: Option<String>,
    /// The character's name.
    pub character: Option<String>,
}

/// An empty text says as little as none.
fn told(text: Option<&String>) -> Option<String> {
    text.filter(|text| !text.is_empty()).cloned()
}

/// Whether a shop can be this visit's: a server that is not known can be any.
pub fn is_shop(shop: &Shop, visit: &Visit) -> bool {
    shop.0 == visit.seller && (shop.1 == visit.server || shop.1.is_none() || visit.server.is_none())
}

/// The visits cut into parts while open: the player's own shop, once the character's name says so.
pub fn own_shop(visit: &Visit) -> bool {
    visit.own() == Some(true)
}

/// One picture with the shop in it.
#[derive(Debug, Clone, Copy)]
struct Given<'a> {
    look: &'a Look,
    context: &'a Context,
    now: f64,
    /// When it was taken.
    picture: Option<f64>,
}

/// The visits to write, each with whether it has ended.
pub type ToWrite = Vec<(Shared, bool)>;

/// Turns what is seen, picture by picture, into visits to write: each open visit now and then, and once when it ends.
///
/// A shop seen again within `JOIN` seconds of the end of its visit continues that visit, so a visit split in two (its window hidden for a moment, or another shop
/// looked at in between) is not compared with its own first half; but only while the visit began less than `LONGEST` seconds ago, or a shop looked into every
/// minute would never be compared. One being stocked goes on however old it is.
///
/// A visit takes the world, its `server`, when it begins or when that becomes known, and keeps it. Neither learning nor losing it ends the visit; only another
/// world does. It takes the channel in the same way, but a shop that was out of sight takes what is known when it is seen again, also nothing: the player can have
/// changed the channel meanwhile. A channel that is read later goes to the visits before it with `place`.
#[derive(Debug)]
pub struct Visits {
    /// Says which visits are cut into parts while open: `own_shop`, but in tests.
    pub parted: fn(&Visit) -> bool,
    pub open: Option<Shared>,
    /// Each shop's last ended visit, as it had its server at its end.
    ended: Ordered<Shop, Shared>,
    /// The shops that were seen being stocked and not seen open since, however long ago.
    pub stocked: BTreeSet<Shop>,
    /// And when each was last known to be.
    shut: BTreeMap<Shop, f64>,
    /// Those that began without a channel, the newest last.
    unplaced: VecDeque<Shared>,
    /// When the picture was taken in which the open visit's shop was last seen.
    shown: Option<f64>,
    /// Since when it is out of sight.
    unseen: Option<f64>,
    /// When the first picture without it was taken.
    missing: Option<f64>,
}

impl Default for Visits {
    fn default() -> Self {
        Self {
            parted: own_shop,
            open: None,
            ended: Ordered::default(),
            stocked: BTreeSet::new(),
            shut: BTreeMap::new(),
            unplaced: VecDeque::new(),
            shown: None,
            unseen: None,
            missing: None,
        }
    }
}

impl Visits {
    /// The shops that the store has as being stocked when it is opened.
    pub fn told(&mut self, stocked: impl IntoIterator<Item = Shop>, now: f64) {
        for shop in stocked {
            self.shut.entry(shop.clone()).or_insert(now);
            self.stocked.insert(shop);
        }
    }

    /// The shops that the store has as being stocked, known only now since the database was locked. The first visit of such a shop since then is no other than its
    /// opening, so what sold in it is not compared with the shop before. `waiting`: the visits to write, the oldest first.
    pub fn told_late(&mut self, stocked: impl IntoIterator<Item = Shop>, waiting: &[Shared], now: f64) {
        for shop in stocked {
            let open = self.open.clone();
            let visit = waiting.iter().chain(&open).find(|visit| is_shop(&shop, &visit.borrow())).cloned();
            let Some(visit) = visit else {
                self.told([shop], now); // not seen since
                continue;
            };
            let is_open = open.as_ref().is_some_and(|open| Rc::ptr_eq(open, &visit));
            let mut visit = visit.borrow_mut();
            if visit.stocking || (is_open && !visit.recorded) {
                self.told([shop], now); // not seen open
                if visit.own() != Some(false) {
                    visit.stocking = true;
                }
            } else if !visit.opened {
                (visit.missed, visit.compared) = (true, false);
            }
        }
    }

    fn end(&mut self, out: &mut ToWrite) {
        if let Some(visit) = self.open.take() {
            let shop = {
                let visit = visit.borrow();
                (visit.seller.clone(), visit.server.clone())
            };
            self.ended.insert(shop, Rc::clone(&visit));
            out.push((visit, true));
        }
    }

    fn remember_unplaced(&mut self, visit: &Shared) {
        if visit.borrow().channel.is_none() {
            self.unplaced.push_back(Rc::clone(visit));
            if self.unplaced.len() > UNPLACED {
                self.unplaced.pop_front();
            }
        }
    }

    fn begin(&mut self, seller: &str, given: Given<'_>) -> Shared {
        let Given { look, context, now, picture } = given;
        let visit = Rc::new(RefCell::new(Visit {
            title: look.title.clone().unwrap_or_default(),
            server: context.server.clone(),
            channel: context.channel,
            map: context.map.clone(),
            player: context.character.clone(),
            began: picture,
            ..Visit::new(seller, now)
        }));
        self.open = Some(Rc::clone(&visit));
        self.remember_unplaced(&visit);
        visit
    }

    fn opens(&mut self, visit: &mut Visit, now: f64) {
        visit.opens(now);
        visit.shut = self.shut.iter().filter(|(shop, _)| is_shop(shop, visit)).map(|(_, last)| *last).reduce(f64::max);
        self.stocked.retain(|shop| !is_shop(shop, visit));
        self.shut.retain(|shop, _| !is_shop(shop, visit));
    }

    /// The shop is being stocked now.
    fn stocks(&mut self, visit: &mut Visit, now: f64) {
        let shop = (visit.seller.clone(), visit.server.clone());
        self.stocked.insert(shop.clone());
        self.shut.insert(shop, now);
        visit.shut = Some(now);
    }

    /// What the button "Open Store" says of the open visit, which can be another one afterwards; None while the picture's rows are not to be taken. One grey
    /// reading opens the shop, since grey and orange are never mixed up. Orange in a recorded shop is another shop, and asked for twice, since it cuts a record.
    /// `new`: whether the visit begins with this picture.
    fn button(&mut self, shared: Shared, given: Given<'_>, new: bool, out: &mut ToWrite) -> Option<Shared> {
        let Given { look, now, .. } = given;
        let mut guard = shared.borrow_mut();
        let visit = &mut *guard;
        if visit.own() == Some(false) || look.button == Button::NotAsked {
            // Another player's shop, or a LeafPeek that does not read the button
            (visit.stocking, visit.recorded) = (false, true);
            drop(guard);
            return Some(shared);
        }
        if new && self.stocked.iter().any(|shop| is_shop(shop, visit)) {
            (visit.stocking, visit.recorded) = (true, false); // it can only be the opening that was missed
        }
        match look.button {
            Button::Open => {
                visit.unread = None;
                if visit.stocking {
                    self.opens(visit, now);
                }
                (visit.recorded, visit.orange) = (true, false);
            }
            Button::Stocking => {
                visit.unread = None;
                if new || !visit.recorded {
                    (visit.stocking, visit.recorded) = (true, false);
                } else if !visit.orange {
                    visit.orange = true;
                    return None;
                } else {
                    // Its record stays as it is, and the new shop does not go on with it
                    let seller = visit.seller.clone();
                    drop(guard);
                    self.end(out);
                    let begun = self.begin(&seller, given);
                    {
                        let visit = &mut *begun.borrow_mut();
                        (visit.stocking, visit.recorded) = (true, false);
                        self.stocks(visit, now);
                    }
                    return Some(begun);
                }
                self.stocks(visit, now);
            }
            Button::Unread | Button::NotAsked => {
                if visit.own().is_some() || visit.stocking {
                    let since = *visit.unread.get_or_insert(now);
                    if now - since < UNREAD {
                        visit.recorded = visit.recorded && !new;
                        return None;
                    }
                    if visit.stocking {
                        self.opens(visit, now);
                    }
                    visit.recorded = true;
                } // else it is most likely another player's
            }
        }
        drop(guard);
        Some(shared)
    }

    /// The key in `ended` of the visit that this shop goes on with, if it is there: of the same seller, where both count for the same world, or both for none.
    fn again(&self, seller: &str, server: Option<&String>, known: &dyn Fn(&str) -> BTreeSet<String>) -> Shop {
        let shop = (seller.to_owned(), server.cloned());
        let others: Vec<&Option<String>> = self.ended.keys().filter(|(name, world)| name == seller && world.as_ref() != server).map(|(_, world)| world).collect();
        if others.is_empty() || self.ended.contains(&shop) {
            return shop;
        }
        let mut known = known(seller);
        known.extend(others.iter().copied().flatten().chain(server).cloned());
        let its = counts_for(server.map(String::as_str), &known);
        let goes_on = others.into_iter().find(|world| counts_for(world.as_deref(), &known) == its);
        goes_on.map_or(shop, |world| (seller.to_owned(), world.clone()))
    }

    /// Gives the visits that began since the channel can last have changed the one that was read now, and says which they are. The others can no longer be told.
    pub fn place(&mut self, server: Option<&str>, channel: i64, since: f64) -> Vec<Shared> {
        let began_since = |visit: &Shared| {
            let visit = visit.borrow();
            visit.channel.is_none() && visit.began.is_some_and(|began| began >= since) && (visit.server.is_none() || visit.server.as_deref() == server)
        };
        let found: Vec<Shared> = self.unplaced.drain(..).filter(began_since).collect();
        for visit in &found {
            visit.borrow_mut().channel = Some(channel);
        }
        found
    }

    /// The last picture was sent again: the open visit's shop is still in view, and nothing new was read.
    pub fn still(&mut self, now: f64, picture: Option<f64>) {
        if let Some(open) = &self.open {
            open.borrow_mut().seen = now;
            (self.shown, self.unseen, self.missing) = (picture, None, None);
        }
    }

    /// The visits to write now, each with whether it has ended. `look` is the shop when its window is seen. `picture` is when the newest picture was taken, also
    /// one sent again, by which two are told apart: None when none comes, and then `GONE` alone ends a visit. `known`: in which worlds a seller was seen before.
    pub fn see(&mut self, look: Option<&Look>, context: &Context, now: f64, picture: Option<f64>, known: &dyn Fn(&str) -> BTreeSet<String>) -> ToWrite {
        let mut out = Vec::new();
        match look.and_then(|look| Some((look, told(look.seller.as_ref())?))) {
            Some((look, seller)) => self.see_shop(&seller, Given { look, context, now, picture }, known, &mut out),
            None => self.see_none(now, picture, &mut out),
        }
        out
    }

    /// A picture without the shop, or without its seller.
    fn see_none(&mut self, now: f64, picture: Option<f64>, out: &mut ToWrite) {
        let Some(seen) = self.open.as_ref().map(|open| open.borrow().seen) else { return };
        let unseen = *self.unseen.get_or_insert(now);
        let over = if picture.is_some() && picture == self.shown {
            now - unseen >= GONE // no picture without it yet: one could not be taken, or these values are ahead of the time beside them
        } else {
            if self.missing.is_none() {
                self.missing = picture;
            }
            now - seen >= GONE && (picture.is_none() || picture != self.missing)
        };
        if over {
            self.end(out);
        }
    }

    fn see_shop(&mut self, seller: &str, given: Given<'_>, known: &dyn Fn(&str) -> BTreeSet<String>, out: &mut ToWrite) {
        let Given { look, context, now, picture } = given;
        let server = context.server.as_ref();
        let another = |open: &Shared| {
            let open = open.borrow();
            open.seller != seller || (open.server.is_some() && server.is_some() && open.server.as_ref() != server)
        };
        if self.open.as_ref().is_some_and(another) {
            self.end(out); // another shop at once
        }
        let in_sight = self.open.is_some() && self.unseen.is_none();
        let (open, new) = match self.open.clone() {
            Some(open) => (open, false),
            None => {
                self.ended.retain(|_, visit| {
                    let visit = visit.borrow();
                    now - visit.seen < JOIN && (visit.stocking || now - visit.started < LONGEST)
                });
                match self.ended.remove(&self.again(seller, server, known)) {
                    Some(open) => {
                        open.borrow_mut().written = f64::NEG_INFINITY; // written again at once, as open
                        open.borrow_mut().unread = None; // out of sight it can have been closed, so the button is waited for anew
                        self.open = Some(Rc::clone(&open));
                        (open, false)
                    }
                    None => (self.begin(seller, given), true),
                }
            }
        };
        (self.shown, self.unseen, self.missing) = (picture, None, None);
        {
            let visit = &mut *open.borrow_mut();
            if visit.stocking && now - visit.seen >= GONE {
                visit.listed.forget(); // what was read before can have been changed meanwhile
            }
            visit.seen = now;
            visit.player = told(context.character.as_ref()).or(visit.player.take());
        }
        let taken = self.button(Rc::clone(&open), given, new, out);
        let shared = taken.clone().unwrap_or(open);
        let read = Counted::of(look.read().cloned());
        let mut guard = shared.borrow_mut();
        let visit = &mut *guard;
        visit.follows(look);
        visit.taken = taken.is_some();
        if taken.is_none() {
            visit.last = read; // by which the shop is known while its seller is covered
            return;
        }
        if let Some(title) = told(look.title.as_ref()) {
            visit.title = title;
        }
        if visit.server.as_ref().is_none_or(String::is_empty) {
            visit.server = context.server.clone();
        }
        visit.channel = context.channel.filter(|channel| *channel != 0).or(visit.channel.filter(|_| in_sight));
        visit.map = told(context.map.as_ref()).or(visit.map.take());
        let twice = read.common(&visit.last); // the rows this picture and the one before both show
        visit.watches(look, now);
        if visit.stocking {
            // Not cut into parts, since nothing of it is compared
            visit.add(&twice);
            visit.last = read;
            if visit.written == f64::NEG_INFINITY {
                visit.written = now; // not its rows, only that the shop is being stocked
                drop(guard);
                out.push((shared, false));
            }
            return;
        }
        if !(self.parted)(visit) {
            visit.add(&read);
            visit.match_stacks(&twice);
            drop(guard);
            Self::finish(shared, read, now, out);
            return;
        }
        visit.parted = true; // from now on only rows read alike in two pictures in a row are kept, those gathered before too
        drop(guard);
        let (shared, rows) = if look.first_row_visible == Some(true) {
            self.at_top(shared, &places_of(look), now, out)
        } else {
            (shared, twice) // not at the top (scrolled, or the scroll bar not read)
        };
        {
            let visit = &mut *shared.borrow_mut();
            visit.match_stacks(&rows);
            visit.gather();
        }
        Self::finish(shared, read, now, out);
    }

    /// The end of a picture whose rows were taken into a recorded visit.
    fn finish(shared: Shared, read: Counted<Row>, now: f64, out: &mut ToWrite) {
        let due = {
            let visit = &mut *shared.borrow_mut();
            visit.list_stocked();
            visit.last = read;
            let due = now - visit.written >= WRITE_EVERY;
            if due {
                visit.written = now;
            }
            due
        };
        if due {
            out.push((shared, false));
        }
    }

    /// A picture of a visit cut into parts that shows the list's first row: the visit it belongs to and the rows to gather, which are the top view's rows at the
    /// places this picture read too, never the picture's own: what the view keeps at a covered place may be an old count. A picture with news for the view
    /// (`news`) is held back until the next picture at the top agrees with it (`confirmed`). Then the view takes what both read; if that changes a place the view
    /// held, the part is written as finished and the next part begins with the new view. A picture with no news drops what is held of the places that it reads (a
    /// misreading in one picture makes nothing); one with news that does not confirm the held one is held in its place. A place that a picture does not read keeps
    /// what was last read there, and the next picture that reads it is compared with that, also when two pictures confirm other places meanwhile. Each reading has
    /// its own time, so that a change has the time of the first reading of a row that changed, and not of one that never was confirmed.
    fn at_top(&mut self, shared: Shared, picture: &Picture, now: f64, out: &mut ToWrite) -> (Shared, Counted<Row>) {
        let mut guard = shared.borrow_mut();
        let visit = &mut *guard;
        let fits = |kept: &Option<Waiting>| kept.clone().filter(|kept| kept.rows.len() == picture.len());
        let (mut held, earlier) = (fits(&visit.held), fits(&visit.earlier));
        if let Some(earlier) = &earlier {
            let again = earlier.at(picture);
            held = Some(match held {
                None => again,
                Some(held) => held.over(Some(&again)),
            });
        }
        let agreed = held.and_then(|held| Some((confirmed(visit.top.as_ref(), &held.rows, picture)?, held)));
        // Not alike, or what is new was read in one of the two only
        let Some((mut view, held)) = agreed.filter(|(view, _)| Some(view) != visit.top.as_ref()) else {
            let rows = hold(visit, picture, now);
            drop(guard);
            return (shared, rows);
        };
        let mut found = change(visit.top.as_ref(), &view);
        let together = Waiting::new(picture, now).over(Some(&held));
        if let Some(top) = visit.top.as_ref().filter(|_| found == Change::InPlace) {
            let several: Vec<Kind> = visit.kinds().iter().filter(|(_, times)| *times > 1).map(|(kind, _)| kind.clone()).collect();
            if rows_moved_up(top, &together.rows, &several) {
                // Perhaps no sale at all: a row may have been taken out. But not if the places not read are as before: they decide it
                if !rows_moved_up(top, &filled(&together.rows, top), &several) {
                    visit.earlier = earlier.and_then(|earlier| earlier.without(&together.rows, Some(top)));
                    visit.held = Some(together);
                    drop(guard);
                    return (shared, Counted::default());
                }
                found = Change::Otherwise;
            }
        }
        let both: Picture = held.rows.iter().zip(picture).map(|(old, new)| old.as_ref().and(new.clone())).collect();
        (visit.held, visit.earlier) = (None, None);
        let top = match visit.top.take() {
            Some(top) if found != Change::Same => top,
            _ => {
                // Only places never read before are taken
                visit.earlier = together.over(earlier.as_ref()).without(&both, Some(&view));
                visit.checks.together();
                let rows = view.iter().zip(&both).filter(|(_, read)| read.is_some()).map(|(row, _)| row.clone()).collect();
                visit.top = Some(view);
                drop(guard);
                return (shared, counted(&rows));
            }
        };
        let began = held.began(&top, &both);
        visit.top = Some(top.clone());
        if found == Change::Otherwise {
            view = both; // the list itself changed: what the old view held at an unread place is not kept
        }
        visit.seen = began; // the part lasted until the change was first seen
        visit.list_stocked(); // with what this picture showed to be sold
        view = visit.counted(view);
        let mut part = Visit {
            title: visit.title.clone(),
            server: visit.server.clone(),
            channel: visit.channel,
            map: visit.map.clone(),
            seen: now,
            player: visit.player.clone(),
            compared: found == Change::InPlace,
            parted: true,
            checks: visit.checks.next_part(),
            began: visit.began,
            unread: visit.unread,
            first: visit.first.or(Some(visit.started)),
            length: view.iter().position(|row| row.as_ref().is_some_and(is_past_end)),
            ..Visit::new(&visit.seller, began)
        };
        if found == Change::Otherwise {
            part.checks.part_from(&mut visit.checks, began, visit.opened);
        }
        if visit.opened {
            part.checks.hold(visit.places().into_values().filter(|(_, _, counted)| *counted).filter_map(|(spot, row, _)| Some((spot, row?))));
        }
        // The change is the next part's: this one ends with the view that it had, and the next begins with the new one. The checks take in this picture only later
        if !visit.checks.top_gone {
            // Else the pages after it are newer than the view, and the two do not go together
            let stood = if visit.opened && found == Change::Otherwise { &view } else { &top };
            let rows: Vec<(Spot, Row)> =
                stood.iter().enumerate().filter_map(|(row, one)| Some((Spot { page: Page::Top, row }, one.clone()?))).filter(|(_, row)| !is_past_end(row)).collect();
            visit.checks.hold(rows.iter().cloned());
            part.checks.hold(rows);
        }
        let there: Picture = view.iter().filter(|row| !row.as_ref().is_some_and(is_past_end)).cloned().collect();
        part.checks.top_now(&there, found == Change::InPlace);
        part.checks.together();
        if visit.checks.many && visit.checks.pages == Some(1) {
            visit.checks.pages = None; // the one page is the next part's; this one had more rows, and nobody may take its six for the whole list
        }
        if visit.certain.is_none() {
            visit.checks.before(&visit.rows, began); // else what sold in it is listed as sold, and counted there
        }
        let rows = counted(&view);
        part.top = Some(view);
        drop(guard);
        out.push((shared, true));
        let part = Rc::new(RefCell::new(part));
        self.remember_unplaced(&part);
        self.open = Some(Rc::clone(&part));
        (part, rows)
    }
}

/// After a picture at the top that confirms nothing: what is held from now on, and the rows to gather. Follows `_hold`.
fn hold(visit: &mut Visit, picture: &Picture, now: f64) -> Counted<Row> {
    let mut waiting: Option<Waiting> = None;
    let (held, earlier) = (visit.held.take(), visit.earlier.take());
    let Some(top) = &visit.top else {
        visit.held = Some(Waiting::new(picture, now)); // with no view, everything is news
        return Counted::default();
    };
    // The newer one last, whose readings count
    for kept in [earlier, held].into_iter().flatten() {
        if kept.rows.len() == top.len() && top.len() == picture.len() {
            waiting = Some(kept.over(waiting.as_ref()));
        }
    }
    let read = Waiting::new(picture, now);
    if news(Some(top), picture) {
        visit.earlier = waiting.and_then(|waiting| waiting.without(picture, Some(top)));
        visit.held = Some(read);
        return Counted::default();
    }
    if picture.iter().all(Option::is_some) {
        visit.checks.together();
    }
    let together = read.over(waiting.as_ref());
    visit.held = news(Some(top), &together.rows).then_some(together);
    counted(&top.iter().zip(picture).filter(|(_, new)| new.is_some()).map(|(row, _)| row.clone()).collect())
}

/// The rows of a view. Follows `_rows`.
fn counted(view: &Picture) -> Counted<Row> {
    Counted::of(view.iter().flatten().filter(|row| !is_past_end(row)).cloned())
}

/// Whether a row is of this item at this price for one.
fn is_of(row: &Row, name: &str, each: f64) -> bool {
    row.name == name && row.each() == each
}

pub fn stock_of(rows: &Counted<Row>, name: &str, each: f64) -> i64 {
    rows.iter().filter(|(row, _)| !row.sold && is_of(row, name, each)).map(|(row, times)| row.items() * times).sum()
}

/// The rows seen of an item at a price, sold ones too: a stack that sold out is still seen. With `sold`, only the rows shown sold or only those for sale.
fn stacks(rows: &Counted<Row>, name: &str, each: f64, sold: Option<bool>) -> i64 {
    rows.iter().filter(|(row, _)| is_of(row, name, each) && sold.is_none_or(|sold| row.sold == sold)).map(|(_, times)| times).sum()
}

/// The items of the rows of an item at a price that were seen for sale before and are seen sold now.
///
/// A row shown sold now matches one seen for sale before only while there are rows seen for sale before that are not seen for sale now; a sold row the previous
/// visit never saw for sale (it did not scroll to it, or saw it sold already) is no sale. Of the rows newly shown sold, the ones with the fewest items are
/// counted, so as not to count more than was sold.
fn newly_sold(previous: &Counted<Row>, now: &Counted<Row>, name: &str, each: f64) -> i64 {
    let more = |sold: bool, one: &Counted<Row>, other: &Counted<Row>| stacks(one, name, each, Some(sold)) - stacks(other, name, each, Some(sold));
    let rows = more(true, now, previous).min(more(false, previous, now));
    let mut items: Vec<i64> = Vec::new();
    for (row, times) in now.iter().filter(|(row, _)| row.sold && is_of(row, name, each)) {
        let new = usize::try_from(times - previous.count(row)).unwrap_or(0);
        items.extend(std::iter::repeat_n(row.items().max(row.bundle()), new));
    }
    items.sort_unstable();
    items.into_iter().take(usize::try_from(rows).unwrap_or(0)).sum()
}

/// What the store has of a visit, for the comparison with a later one.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Record {
    /// As listed.
    pub rows: Counted<Row>,
    /// Without places where the scroll bar never read.
    pub sight: Sight,
    /// Whether its sales were found by the places. An older LeafPeek's were not.
    pub by_places: bool,
}

/// An item and its price for one.
pub type Priced = (String, f64);

fn by_name_and_price(one: &Priced, other: &Priced) -> std::cmp::Ordering {
    one.0.cmp(&other.0).then(one.1.total_cmp(&other.1))
}

/// The sales since an earlier visit of the shop: what surely sold at the places that both saw (`slot_sales`). A record of an older LeafPeek that has no places is
/// compared by its rows (`compare`). A visit that knows no place, now or then, says nothing: the rows of a visit keep the first count of a stack, and would find
/// once more what the places found already.
pub fn sold_since(before: Option<&Record>, visit: &Visit) -> Vec<Sale> {
    let Some(before) = before.filter(|_| !visit.missed) else { return Vec::new() };
    let doubtful = if before.by_places { visit.checks.doubtful(&before.sight) } else { BTreeSet::new() };
    let mut sight = visit.sight(&doubtful);
    if sight.places.is_empty() {
        return Vec::new();
    }
    if let Some(length) = visit.length {
        for (number, place) in &mut sight.places {
            if *number > length as i64 {
                *place = None;
            }
        }
    }
    if !before.by_places && before.sight.places.is_empty() {
        return if visit.compared { compare(Some(&before.rows), &visit.rows, &visit.unsure).0 } else { Vec::new() };
    }
    let rows: BTreeMap<Kind, Row> = visit.places().into_values().filter_map(|(_, row, _)| Some((row.as_ref()?.kind(), row?))).collect();
    let mut found: Ordered<Priced, Sale> = Ordered::default();
    for (kind, count) in sold_between(&before.sight, &sight) {
        let Some(row) = rows.get(&kind) else { continue };
        let items = if whole_stack(row.id) { count } else { count * row.per_bundle };
        let priced = (row.name.clone(), row.each());
        let had = found.get(&priced).map_or(0, |sale| sale.items);
        found.insert(priced, Sale { name: row.name.clone(), id: row.id, category: row.category.clone(), each: row.each(), items: items + had, time: None });
    }
    let mut sales: Vec<Sale> = found.values().cloned().collect();
    sales.sort_by(|one, other| one.name.cmp(&other.name).then(one.each.total_cmp(&other.each)));
    sales
}

/// The sales since the shop's previous finished visit, and the old price for one of an item whose price changed. `unsure`: as `Visit::unsure`.
///
/// A sale is a row seen for sale before and shown sold now, or a drop in an item's stock at a price that is still there; the larger of the two, since a stack seen
/// selling out is both. Both are counted only when at least as many of the item's rows at that price were seen as before (sold ones included): rows are known by
/// what they show, not where they are in the list, so this is the belief that the two visits saw the same rows. A visit that did not scroll to a stack would
/// otherwise count it as sold. The belief is wrong when each visit missed a different row of the item at that price and they saw as many: then a sale can still be
/// counted that did not happen. An item is not compared either where the previous visit is the own shop's first part since its opening and did not see all its
/// rows, which it then lists 0 times (`Visit::list_stocked`). An item at a new price is not compared, so a drop hidden by a price change is missed. Nor is an item
/// of which a part of the own shop's visit is `unsure` how many rows it has.
pub fn compare(previous: Option<&Counted<Row>>, now: &Counted<Row>, unsure: &[Priced]) -> (Vec<Sale>, Ordered<Priced, f64>) {
    let none = Counted::default();
    let previous = previous.unwrap_or(&none);
    let (mut sales, mut was) = (Vec::new(), Ordered::default());
    let mut priced: Vec<Priced> = Vec::new();
    for row in now.keys().map(|row| (row.name.clone(), row.each())) {
        if !priced.contains(&row) {
            priced.push(row);
        }
    }
    priced.sort_by(by_name_and_price);
    for (name, each) in priced {
        let before: Vec<f64> = previous.keys().filter(|row| row.name == name).map(Row::each).collect();
        let not_sure = || unsure.iter().any(|one| one.0 == name && one.1 == each) || previous.iter().any(|(row, times)| times == 0 && is_of(row, &name, each));
        let mut items = 0;
        if before.contains(&each) && !not_sure() && stacks(now, &name, each, None) >= stacks(previous, &name, each, None) {
            items = newly_sold(previous, now, &name, each).max(stock_of(previous, &name, each) - stock_of(now, &name, each));
        } else if let Some(lowest) = before.iter().copied().reduce(f64::min)
            && !now.keys().any(|row| row.name == name && before.contains(&row.each()))
        {
            was.insert((name.clone(), each), lowest);
        }
        if let Some(first) = now.keys().find(|row| is_of(row, &name, each)).filter(|_| items > 0) {
            sales.push(Sale { id: first.id, category: first.category.clone(), name, each, items, time: None });
        }
    }
    (sales, was)
}
