//! Checks: a piece of equipment's stats and remaining enhancements, read under the mouse in a player's shop. This module says which rows need one and how
//! long one holds; `hovers` says which row a hover belongs to, and `later` which checks of earlier visits still count. Follows
//! `leafpeek/plugins/market_analyzer/checks.py`.

use std::collections::{BTreeMap, BTreeSet};
use std::sync::Arc;

use reader::tables::equipment;

use crate::later::{Asked, Earlier, Question, Shown};
use crate::rows::Row;
use crate::slot_sales;
pub use crate::slot_sales::{Kind, PAGE};
use crate::small::{Counted, Small};
use crate::spot::{Page, Spot, slot_of};

/// A row and whether it was sold.
pub type Key = (Kind, bool);

/// What a visit's slots showed: by place, and as an earlier visit has it.
#[derive(Debug, Clone, PartialEq)]
pub struct Sight {
    pub at: Small<Spot, Shown>,
    pub earlier: Earlier,
}

/// Whether a piece of this name can be scrolled, so that its price depends on what a row does not show. One without a number of slots in the table counts as
/// scrollable.
pub fn needs_hover(name: &str) -> bool {
    equipment::of(name, None, None).any(|piece| piece.slots != Some(0))
}

/// The row with its bundle as it stands there. `Row::kind` takes a stack of throwing stars as one instead.
pub fn kind(row: &Row) -> Kind {
    (row.name.clone(), row.price, row.per_bundle)
}

fn is_kind(row: &Row, kind: &Kind) -> bool {
    row.name == kind.0 && row.price == kind.1 && row.per_bundle == kind.2
}

fn shows(row: &Row, key: &Key) -> bool {
    row.sold == key.1 && is_kind(row, &key.0)
}

fn key_of(row: &Row) -> Key {
    (kind(row), row.sold)
}

/// Whether a row can be the one that was seen before, perhaps sold from. One that did not read can be any.
fn can_be(now: Option<&Row>, then: Option<&Row>) -> bool {
    let (Some(now), Some(then)) = (now, then) else { return true };
    now.same_kind(then) && (now.sold || !then.sold) && now.left() <= then.left()
}

/// Whether a full page can be the one that was seen before, as it was or with one row taken out on it or before it and the rows below moved up.
pub fn same_page(now: &[Option<&Row>], then: &[Option<&Row>]) -> bool {
    let stood = |k: usize, was: usize| can_be(now.get(k).copied().flatten(), then.get(was).copied().flatten());
    (0..PAGE).any(|gone| (0..gone).all(|k| stood(k, k)) && (gone..PAGE - 1).all(|k| stood(k, k + 1)))
}

/// Where each row that is still there stands now, below 0 on the page before.
type Way = BTreeMap<usize, i64>;

/// Every way a page of `length` rows can have come from what it showed before (`before`). No way when none fits: the page is another one. `maybe`: how many
/// rows may have been taken out on an earlier page.
pub fn moves(before: &BTreeMap<usize, Key>, length: usize, rows: &[Option<Row>], maybe: &BTreeSet<usize>) -> Vec<Way> {
    let fits = |old: usize, new: i64| {
        let row = usize::try_from(new).ok().and_then(|new| rows.get(new)).and_then(Option::as_ref);
        let (Some((was, sold)), Some(row)) = (before.get(&old), row) else { return true };
        is_kind(row, was) && (row.sold || !sold)
    };
    // `gone` has a bit for each row that was taken out
    let without = |gone: u32| -> Way {
        let many = gone.count_ones();
        if gone == (1 << many) - 1 {
            return (0..length).map(|k| (k, k as i64 - i64::from(many))).collect();
        }
        (0..length).filter(|k| gone & (1 << k) == 0).zip(0..).collect()
    };
    let others: Vec<usize> = before.keys().copied().filter(|k| *k >= rows.len() || !fits(*k, *k as i64)).collect();
    let mut ways: Vec<Way> = Vec::new();
    if rows.len() >= length && others.len() < 2 {
        // Nothing moved; one row can be another piece, or have a new price
        ways.push((0..length).filter(|k| !others.contains(k)).map(|k| (k, k as i64)).collect());
    }
    let taken: Vec<u32> = if !ways.is_empty() && others.is_empty() {
        maybe.iter().filter(|gone| **gone < length).map(|gone| (1 << gone) - 1).collect()
    } else {
        // After a full page more rows can follow, and move up into it
        let can = |gone: &u32| {
            let left = length - gone.count_ones() as usize;
            rows.len() == left || (length == PAGE && rows.len() > left && left > 0)
        };
        (1..1u32 << length).filter(can).collect()
    };
    ways.extend(taken.into_iter().map(without).filter(|places| places.iter().all(|(k, now)| fits(*k, *now))));
    ways
}

/// What was read of a piece, and when.
#[derive(Debug, Clone, PartialEq)]
pub struct Check {
    pub name: String,
    pub id: Option<i64>,
    pub price: i64,
    pub per_bundle: i64,
    /// Each stat's name, its total and what was added.
    pub stats: Vec<(String, i64, i64)>,
    /// The enhancements left.
    pub slots: i64,
    pub improved: Option<i64>,
    pub gender: Option<String>,
    /// The word after Type.
    pub type_shown: Option<String>,
    pub read: f64,
    /// The piece was sold, then or since.
    pub sold: bool,
    /// When it stopped to hold.
    pub ended: Option<f64>,
    /// The slot it was hovered in; None when the page was not known.
    pub spot: Option<Spot>,
    /// Whether it was still for sale earlier in this visit, or in this part of the own shop's; not stored.
    pub sold_here: bool,
}

impl Check {
    pub fn key(&self) -> Key {
        ((self.name.clone(), self.price, self.per_bundle), self.sold)
    }

    fn is_of(&self, key: &Key) -> bool {
        self.sold == key.1 && self.is_of_kind(&key.0)
    }

    pub fn is_of_kind(&self, kind: &Kind) -> bool {
        self.name == kind.0 && self.price == kind.1 && self.per_bundle == kind.2
    }

    /// Whether both say the same of the piece: `shows` in Python.
    pub fn shows_as(&self, other: &Self) -> bool {
        self.stats == other.stats && (self.slots, self.improved, &self.gender) == (other.slots, other.improved, &other.gender)
    }
}

/// What a slot showed in two pictures in a row.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Firm {
    pub row: Row,
    /// False: the count can be old.
    pub counted: bool,
}

/// A slot that was in sight and whose page is known.
#[derive(Debug, Clone, PartialEq)]
pub struct Slot<'a> {
    pub spot: Spot,
    pub number: i64,
    /// Whether the number is certain.
    pub certain: bool,
    /// What it showed last; None: it was never read.
    pub row: Option<&'a Row>,
    pub when: f64,
    /// The visit's own check that holds there.
    pub check: Option<&'a Check>,
}

/// What is known of the slots. It is kept once more as it was when the bar was last read (`Checks::sure`).
#[derive(Debug, Clone, Default, PartialEq)]
pub(crate) struct Known {
    /// The checks made by a hover in this visit.
    pub(crate) held: Vec<Check>,
    /// Hovered, and the numbers did not read or fit.
    pub(crate) tried: Vec<(Option<Spot>, Key)>,
    /// What each slot showed last.
    pub(crate) seen: Small<Spot, Key>,
    /// The whole row as last read, and when; None: in sight, and never read.
    pub(crate) rows: Small<Spot, (Option<Row>, f64)>,
    /// Sold ones whose slot shows something else now: they stay as they are, for no slot.
    pub(crate) gone: Vec<Check>,
    /// Each slot's row as the last picture that read it had it.
    pub(crate) last: Small<Spot, Row>,
    /// And as two pictures in a row last had it, by which sales are found (`slot_sales`).
    pub(crate) firm: Small<Spot, Firm>,
}

impl Known {
    /// Keeps, for the sales, only these slots.
    fn sales_only(&mut self, keep: impl Fn(&Spot) -> bool) {
        self.last.retain(|spot, _| keep(spot));
        self.firm.retain(|spot, _| keep(spot));
    }
}

/// One picture of the shop, for `Checks::see`.
#[derive(Debug, Clone, Copy)]
pub struct Picture<'a> {
    pub rows: &'a [Option<Row>],
    /// The list is in sight whole.
    pub whole: bool,
    /// Each row's slot.
    pub spots: &'a [Option<Spot>],
    pub now: f64,
    /// The page, when the bar was read.
    pub page: Option<Page>,
    /// How many the shop has, when known.
    pub pages: Option<i64>,
    /// Another one says that the list may be another (`ShopSlots::number`).
    pub number: Option<i64>,
    /// Whether the shop was in sight ever since the picture before.
    pub followed: bool,
    /// Whether the visit takes the rows (`Visit::taken`): else no sale is found by them.
    pub taken: bool,
}

/// The checks of one visit, each for the slot of the shop it was hovered in. Two rows alike in item and price are two pieces, since they are in different
/// slots. A player's shop turns whole pages, so a slot stays where it is. A check holds while its slot shows the same item, price and bundle, and goes with
/// the piece when that sells. One whose page was not known when it was read is *loose*: it counts for a slot only once every page was seen and that is the one
/// slot with such a row.
///
/// Beside these, the visit's own, stand those taken over from earlier visits (`later::follow`). They are worked out anew whenever what the slots show changes,
/// so one that no longer fits is gone without an end.
///
/// A row counts as sold from the first picture that shows it so, since the shop can close or its row be cleared right after. But one picture can be misread:
/// when the next one that reads the slot has the row for sale again, nothing sold (`take_back`). The second picture makes it certain.
///
/// A description can hide the scroll bar, and the page is then taken to be the one before. When the bar next shows another page, what was taken in since the
/// bar was last read is undone, and the checks made since are kept as loose ones: their page is not certain.
#[derive(Debug, Clone, Default)]
pub struct Checks {
    pub(crate) now: Known,
    pub(crate) sure: Known,
    /// When each page first surely showed a row.
    pub(crate) first: BTreeMap<Page, f64>,
    /// When each slot was first seen to show its row as sold, hovered or not.
    pub(crate) sold_at: BTreeMap<Spot, f64>,
    /// The slots in sight whose row only one picture so far had as sold.
    pub once: BTreeSet<Spot>,
    /// The page when the bar was last read.
    pub(crate) page: Option<Page>,
    /// How many rows each page had.
    pub(crate) lengths: BTreeMap<Page, usize>,
    /// The pages that can show other rows now than when they were seen, and how many rows may have been taken out before each. Empty: a later page's rows moved
    /// up, so that a row can have gone from this one.
    pub(crate) maybe: BTreeMap<Page, BTreeSet<usize>>,
    /// How many the shop has, when known.
    pub pages: Option<i64>,
    /// Whether a row may have gone from the first page since it was last seen: what the visit knows of it is then not how it was at the end.
    pub top_gone: bool,
    /// Whether it was seen with more than one page since the visit, or this part of the own shop's, began.
    pub many: bool,
    /// How many pages it had when that was last known.
    pub(crate) count: Option<i64>,
    /// `ShopSlots::number`.
    pub(crate) number: Option<i64>,
    /// Whether the shop was out of sight since some page past the first was seen.
    pub(crate) apart: bool,
    /// Whether the bar was read in the last picture.
    pub(crate) bar: bool,
    /// What `together` kept.
    with_top: (Small<Spot, Row>, Small<Spot, Firm>, Option<i64>),
    /// What the shop's earlier visits saw, the newest first.
    pub earlier: Arc<Vec<Earlier>>,
    /// The title, map and world they were asked for with.
    pub earlier_of: Option<(String, Option<String>, Option<String>)>,
    /// The checks taken over from them, by the slot in which their piece stands now.
    pub over: Small<Spot, Check>,
    /// What that was worked out from.
    pub asked: Option<(Asked, BTreeMap<i64, Spot>)>,
    /// What `later::seen_then` was last asked, and its answer.
    pub guess: Option<(Question, Option<Check>)>,
    /// What this visit's own slots showed before something in them changed: it speaks as an earlier visit does.
    pub sights: Vec<Sight>,
    /// So many of them, the first, can be of another list than the one in sight.
    pub(crate) others: usize,
    /// And what they showed when the bar was last read.
    pub last: Option<Sight>,
}

impl Checks {
    /// Every check, those that ended and those taken over too.
    pub fn iter(&self) -> impl Iterator<Item = &Check> {
        self.now.held.iter().chain(self.over.values())
    }

    /// The checks made by a hover in this visit, or in the part of the own shop's visit before it, those that ended too.
    pub fn own(&self) -> &[Check] {
        &self.now.held
    }

    /// Whether the bar was read in the last picture; else its rows can be another page's.
    pub fn certain(&self) -> bool {
        self.bar
    }

    /// Whether the shop was last seen without a single row.
    pub fn is_empty(&self) -> bool {
        self.lengths.get(&Page::Top) == Some(&0)
    }

    /// Ends one taken over from an earlier visit, for good: it is stored so, and no later visit takes it over.
    pub fn end(&mut self, check: Check, now: f64) {
        self.now.held.push(Check { ended: Some(now), ..check });
    }

    fn holds(&self, held: &Check) -> bool {
        held.ended.is_none() && !self.now.gone.contains(held)
    }

    /// The checks that hold, by their places in `held`.
    fn live(&self) -> Vec<usize> {
        self.now.held.iter().enumerate().filter(|(_, held)| self.holds(held)).map(|(n, _)| n).collect()
    }

    /// The checks that hold in this slot, or, for None, the loose ones; of this key when it is given.
    fn at(&self, spot: Option<Spot>, key: Option<&Key>) -> Vec<usize> {
        let fits = |held: &Check| held.spot == spot && key.is_none_or(|key| held.is_of(key));
        self.now.held.iter().enumerate().filter(|(_, held)| fits(held) && self.holds(held)).map(|(n, _)| n).collect()
    }

    fn change(&mut self, number: usize, change: impl FnOnce(&mut Check)) {
        if let Some(held) = self.now.held.get_mut(number) {
            change(held);
        }
    }

    fn end_own(&mut self, number: usize, now: f64) {
        self.change(number, |held| held.ended = Some(now));
    }

    /// The check stays as it is, for no slot.
    fn let_go(&mut self, number: usize) {
        if let Some(held) = self.now.held.get(number)
            && !self.now.gone.contains(held)
        {
            self.now.gone.push(held.clone());
        }
    }

    /// Whether every slot of the shop was seen.
    fn every_slot(&self) -> bool {
        self.pages == Some(self.lengths.len() as i64) && self.now.seen.len() == self.lengths.values().sum::<usize>()
    }

    /// Whether every slot of the shop was seen, and just one has such a row.
    fn only(&self, key: &Key) -> bool {
        self.every_slot() && self.now.seen.values().filter(|shown| *shown == key).count() == 1
    }

    /// Whether every slot of the shop was seen, and just one has a row with such a name.
    pub fn one_named(&self, can_be: impl Fn(&str) -> bool) -> bool {
        self.every_slot() && self.now.seen.values().filter(|((name, ..), _)| can_be(name)).count() == 1
    }

    /// Takes in the rows of a new picture.
    pub fn see(&mut self, picture: &Picture<'_>) {
        let Picture { rows, whole, spots, now, page, pages, number, followed, taken } = *picture;
        if page.is_some() && self.page.is_some() && self.page != page {
            let before = std::mem::replace(&mut self.now, self.sure.clone());
            let since = before.held.into_iter().filter(|held| !self.sure.held.iter().any(|one| one.read == held.read));
            self.now.held.extend(since.map(|held| Check { spot: None, ..held }));
        }
        self.take_back(rows, spots);
        let shown = self.now.seen.clone(); // before `follow_moves`, which can forget the page
        self.pages = if number == self.number { pages.or(self.pages) } else { pages };
        self.number = number;
        self.many = self.many || (page.is_some() && pages != Some(1));
        self.apart = self.apart || (!followed && self.lengths.keys().any(|page| *page != Page::Top));
        if let Some(pages) = pages {
            self.take_pages(pages, now);
        }
        if let Some(page) = page {
            self.follow_moves(page, rows, now);
        }
        let firm = self.now.firm.clone();
        for (row, spot) in rows.iter().zip(spots) {
            let Some(spot) = *spot else { continue };
            let Some(row) = row else {
                if self.now.rows.get(&spot).is_none_or(|(row, _)| row.is_none()) {
                    self.now.rows.insert(spot, (None, now));
                }
                continue;
            };
            self.take_row(row, spot, now, &shown, taken && page.is_some()); // while the page is not known, it can be another page's row
        }
        if let Some(page) = page.filter(|_| taken) {
            if self.now.firm.keys().any(|spot| spot.page == page) {
                self.first.entry(page).or_insert(now);
            }
            self.doubt_after(page, rows.len(), &firm);
            self.doubt_moved(page, rows.len(), &firm);
        }
        if whole {
            self.now.sales_only(|spot| spot.page == Page::Top && spot.row < rows.len()); // nothing stands after the list's end
            if rows.iter().all(Option::is_some) {
                for number in self.at(None, None) {
                    let missing = |held: &Check| !held.sold && !rows.iter().flatten().any(|row| held.is_of(&key_of(row)));
                    if self.now.held.get(number).is_some_and(missing) {
                        self.end_own(number, now);
                    }
                }
            }
        }
        self.bar = page.is_some();
        if page.is_some() {
            self.page = page;
            self.keep();
        }
    }

    /// One row of a new picture, in its slot. `shown`: what the slots showed before the picture. `surely`: whether it counts for the sales.
    fn take_row(&mut self, row: &Row, spot: Spot, now: f64, shown: &Small<Spot, Key>, surely: bool) {
        let key = key_of(row);
        if row.sold && self.now.seen.get(&spot) != Some(&key) {
            self.sold_at.insert(spot, now);
            if shown.get(&spot) != Some(&key) {
                self.once.insert(spot);
            }
        }
        self.now.seen.insert(spot, key.clone());
        self.now.rows.insert(spot, (Some(row.clone()), now));
        if surely {
            self.firmly(spot, row);
        }
        self.now.tried.retain(|(at, tried)| *at != Some(spot) || *tried == key);
        for number in self.at(Some(spot), None) {
            let Some(held) = self.now.held.get(number) else { continue };
            if held.is_of(&key) {
                continue;
            }
            if held.is_of_kind(&key.0) && !held.sold && row.sold {
                self.change(number, |held| (held.sold, held.sold_here) = (true, true));
            } else if held.sold {
                self.let_go(number);
            } else {
                self.end_own(number, now); // another piece is there now
            }
        }
    }

    /// The shop has so many pages. More than thought, and each place seen between the ends is a page of so many too: it is the same list, so each row stays at
    /// its place. But not once the shop was out of sight since one of them was seen: rows can have been put up then.
    fn take_pages(&mut self, pages: i64, now: f64) {
        let mut between = self.lengths.keys().filter(|page| matches!(page, Page::At(_))).peekable();
        let grown = self.count.is_some_and(|count| pages > count) && between.peek().is_some();
        let more = !self.apart && grown && between.all(|page| slot_of(Some(Spot { page: *page, row: 0 }), Some(pages)).is_some());
        if (self.count.is_some_and(|count| count != pages) && !more) || pages == 1 {
            // Past the first page, a place of the bar is another page now
            if self.count.is_some_and(|count| pages < count) && self.maybe.is_empty() {
                self.maybe.insert(Page::Top, BTreeSet::new()); // a row was taken out, perhaps there
            }
            let past: Vec<Page> = self.lengths.keys().copied().filter(|page| *page != Page::Top).collect();
            self.loosen(&past, now, &BTreeSet::new());
            self.apart = false;
            self.others = self.sights.len() + 1; // what `last` has can still become one
        } else if more {
            let count = self.count;
            for sight in self.sights.iter_mut().skip(self.others) {
                number_anew(sight, count, pages);
            }
        }
        self.count = Some(pages);
    }

    /// Undoes the sales that one picture alone showed, where this one, the next that reads the slot, has the same row for sale. Not once another page was
    /// looked at or the page has another number of rows: the piece can have gone then, and one alike can stand there.
    fn take_back(&mut self, rows: &[Option<Row>], spots: &[Option<Spot>]) {
        self.once.retain(|spot| spots.contains(&Some(*spot)));
        for (row, spot) in rows.iter().zip(spots) {
            let (Some(row), Some(spot)) = (row, *spot) else { continue };
            if !self.once.remove(&spot) || row.sold {
                continue;
            }
            let sold = (kind(row), true);
            if self.now.seen.get(&spot) == Some(&sold) && self.lengths.get(&spot.page).is_none_or(|length| *length == rows.len()) {
                for number in self.at(Some(spot), Some(&sold)) {
                    self.change(number, |held| (held.sold, held.sold_here) = (false, false));
                }
                self.now.seen.insert(spot, (sold.0, false));
            }
        }
    }

    /// When a piece is taken out, the rows below it move up, on the later pages too. Each check goes along with its piece, and ends where nobody can say where
    /// that is. Follows `_move`.
    fn follow_moves(&mut self, page: Page, rows: &[Option<Row>], now: f64) {
        let before: BTreeMap<usize, Key> = self.now.seen.iter().filter(|(spot, _)| spot.page == page).map(|(spot, key)| (spot.row, key.clone())).collect();
        let length = self.lengths.insert(page, rows.len()).unwrap_or(rows.len());
        let maybe = self.maybe.remove(&page).unwrap_or_default();
        let ways = moves(&before, length, rows, &maybe);
        let grown = page == Page::Bottom && rows.len() > length;
        if grown && rows.len() < PAGE && self.added(&before, rows) {
            return;
        }
        if !before.is_empty() && (ways.is_empty() || grown) {
            // Another page; the last one grows also by a list that became shorter. On the first page it is no other page, but pieces that went and came: `see`
            // ends those whose slot shows another
            let other = |k: usize, key: &Key| rows.get(k).is_none_or(|row| row.as_ref().is_some_and(|row| !shows(row, key)));
            let changed = if page == Page::Top { before.iter().filter(|(k, key)| other(**k, key)).map(|(k, _)| *k).collect() } else { BTreeSet::new() };
            self.loosen(&[page], now, &changed);
            self.lengths.insert(page, rows.len());
            if maybe.is_empty() {
                self.doubt_before(page);
            }
            return;
        }
        if rows.len() >= length && ways.iter().all(|way| way.iter().all(|(k, at)| *k as i64 == *at)) {
            return; // nothing moved
        }
        // So many rows went from the top of the page
        let left = ways.iter().map(|way| (0..length).find(|k| way.get(k).is_some_and(|at| *at >= 0)).unwrap_or(length));
        if left.filter(|left| *left != 0).any(|left| !maybe.contains(&left)) {
            self.doubt_before(page);
        }
        let mut gone = maybe;
        if length > rows.len() {
            gone.insert(length - rows.len());
        } else {
            gone.extend(1..length);
        }
        gone.remove(&0);
        let later: BTreeSet<Page> = self.now.seen.keys().map(|spot| spot.page).filter(|other| *other > page).collect();
        for other in later {
            self.maybe.entry(other).or_default().extend(&gone);
        }
        if self.pages != Some(1) {
            self.pages = None; // it can have one page fewer now
        }
        let to = |k: usize| -> Option<i64> {
            let mut found: BTreeSet<Option<i64>> = ways.iter().map(|way| way.get(&k).copied()).collect();
            let alone = |key: &Key| before.values().filter(|(kind, _)| *kind == key.0).count() == 1;
            if found.len() > 1 && before.get(&k).is_some_and(alone) {
                found.remove(&None); // the only one of its kind is itself, where it still can be there
            }
            if found.len() == 1 { found.pop_first().flatten() } else { None }
        };
        for number in self.live() {
            let Some(held) = self.now.held.get(number) else { continue };
            let Some(spot) = held.spot.filter(|spot| spot.page == page) else { continue };
            let place = if spot.row < length { to(spot.row) } else { None };
            match place {
                Some(place) if place >= 0 || page != Page::Top => {
                    let spot = usize::try_from(place).ok().map(|row| Spot { page, row }); // else on the page before: which row, nobody saw
                    self.change(number, |held| held.spot = spot);
                }
                _ if held.sold => self.let_go(number),
                _ => self.end_own(number, now),
            }
        }
        self.forget(page);
    }

    /// Rows went from the top of this page, and nobody saw why: they can stand on the pages before it, which are not known until they are seen again.
    fn doubt_before(&mut self, page: Page) {
        for other in self.now.rows.keys().map(|spot| spot.page).filter(|other| *other < page) {
            self.maybe.entry(other).or_default();
        }
        self.unknown_before(page);
    }

    /// For the sales, the pages before this one are not known until they are looked at again.
    fn unknown_before(&mut self, page: Page) {
        self.now.sales_only(|spot| spot.page >= page);
        self.top_gone = self.top_gone || page != Page::Top;
    }

    /// Whether rows were only added to the last page: every row seen there is read again in its place, and no other slot shows one like it. A page that is full
    /// now is never taken for it: a list that became shorter shows the page before there, which is always full after one piece.
    fn added(&self, before: &BTreeMap<usize, Key>, rows: &[Option<Row>]) -> bool {
        before.iter().all(|(k, (what, sold))| {
            let Some(row) = rows.get(*k).and_then(Option::as_ref) else { return false };
            is_kind(row, what)
                && (row.sold || !sold)
                && rows.iter().flatten().filter(|row| is_kind(row, what)).count() == 1
                && !self.now.seen.iter().any(|(spot, (kind, _))| spot.page != Page::Bottom && kind == what)
        })
    }

    fn forget(&mut self, page: Page) {
        self.now.seen.retain(|spot, _| spot.page != page);
        self.now.rows.retain(|spot, _| spot.page != page);
        self.now.sales_only(|spot| spot.page != page);
        self.now.tried.retain(|(spot, _)| spot.is_none_or(|spot| spot.page != page));
    }

    /// These places of the bar show other slots now: their checks are kept, without a slot, `but` for these rows. One ends where another slot showed such a
    /// row: nobody could tell the two apart.
    fn loosen(&mut self, pages: &[Page], now: f64, but: &BTreeSet<usize>) {
        for number in self.live() {
            let Some(held) = self.now.held.get(number) else { continue };
            if !held.spot.is_some_and(|spot| pages.contains(&spot.page) && !but.contains(&spot.row)) {
                continue;
            }
            if self.now.seen.values().filter(|(kind, _)| held.is_of_kind(kind)).count() < 2 {
                self.change(number, |held| held.spot = None);
            } else if held.sold {
                self.let_go(number);
            } else {
                self.end_own(number, now);
            }
        }
        for page in pages {
            self.forget(*page);
            self.lengths.remove(page);
            self.maybe.remove(page);
        }
    }

    /// While the bar is read, what is known is certain.
    fn keep(&mut self) {
        if self.bar {
            self.sure = self.now.clone();
        }
    }

    /// Hovered, but the numbers did not read, or are not the item's.
    pub fn tried(&mut self, row: &Row, spot: Option<Spot>) {
        let tried = (spot, key_of(row));
        if !self.now.tried.contains(&tried) {
            self.now.tried.push(tried);
        }
        self.keep();
    }

    /// Takes in a check. One that reads something else in the same slot replaces the one before. A loose one with the same numbers is taken for the same
    /// piece, hovered again.
    pub fn add(&mut self, check: Check) {
        self.take(check);
        self.keep();
    }

    fn take(&mut self, check: Check) {
        let (key, spot) = (check.key(), check.spot);
        self.now.tried.retain(|(at, tried)| *tried != key || (*at != spot && at.is_some()));
        let same = |held: &Check| held.is_of(&key) && held.shows_as(&check);
        let own: Vec<usize> = self.live().into_iter().filter(|number| self.now.held.get(*number).is_some_and(same)).collect();
        let spot_of = |number: &usize| self.now.held.get(*number).and_then(|held| held.spot);
        let over = || self.over.values().filter(|held| same(held));
        if own.iter().any(|number| spot.is_none() || spot_of(number) == spot) || over().any(|held| spot.is_none() || held.spot == spot) {
            return;
        }
        let loose = own.iter().copied().find(|number| spot_of(number).is_none());
        if spot.is_some() {
            let mut others = self.at(spot, Some(&key));
            if loose.is_none() && self.only(&key) {
                others.extend(self.at(None, Some(&key)));
            }
            for number in others {
                self.end_own(number, check.read);
            }
        }
        match loose {
            Some(number) => self.change(number, |held| held.spot = spot),
            None => self.now.held.push(check),
        }
    }

    /// Whether what was read in some slot is of the row in this one. Where either is not known, only when no other row of the shop is alike.
    fn here(&self, key: &Key, spot: Option<Spot>) -> impl Fn(Option<Spot>) -> bool + use<> {
        let only = self.only(key);
        move |at| if at.is_some() && spot.is_some() { at == spot } else { only }
    }

    /// The check of the piece in this slot, made in this visit or taken over; None where it counts as not checked. One of this very slot comes before a loose
    /// one, and then the one read last.
    pub fn held(&self, row: &Row, spot: Option<Spot>) -> Option<&Check> {
        let key = key_of(row);
        let here = self.here(&key, spot);
        let own = self.now.held.iter().filter(|held| self.holds(held));
        let mut best: Option<&Check> = None;
        for held in own.chain(self.over.values()).filter(|held| held.is_of(&key) && here(held.spot)) {
            let of = |held: &Check| (held.spot == spot, held.read);
            if best.is_none_or(|best| of(held) > of(best)) {
                best = Some(held);
            }
        }
        best
    }

    /// Whether the piece in this slot is checked; None when it is not, and was hovered in vain.
    pub fn state(&self, row: &Row, spot: Option<Spot>) -> Option<bool> {
        if self.held(row, spot).is_some() {
            return Some(true);
        }
        let key = key_of(row);
        let here = self.here(&key, spot);
        if self.now.tried.iter().any(|(at, tried)| *tried == key && here(*at)) { None } else { Some(false) }
    }

    /// The number of the check's slot in the shop, from 1; None while it is not certain.
    pub fn slot(&self, check: &Check) -> Option<i64> {
        let spot = check.spot.filter(|spot| !self.maybe.contains_key(&spot.page))?;
        slot_of(Some(spot), self.pages).filter(|(_, certain)| *certain).map(|(number, _)| number)
    }

    /// The number of the list's last slot; None while its last page was not seen as it is now. At `7?` it is as likely as the others there.
    pub fn last_slot(&self) -> Option<i64> {
        let page = if self.pages == Some(1) { Page::Top } else { Page::Bottom };
        let length = self.lengths.get(&page).filter(|_| !self.maybe.contains_key(&page))?;
        slot_of(Some(Spot { page, row: length.checked_sub(1)? }), self.pages).map(|(number, _)| number)
    }

    /// Each slot that was in sight and whose page is known, by its number. Each number once: of two places of the bar that give the same, what was seen last.
    /// A page whose rows can have moved up since it was seen is left out (`maybe`): nobody saw them where they stand now. Follows `spots` and `slots`.
    pub fn slots(&self) -> Vec<Slot<'_>> {
        let mut entries: Vec<(&Spot, &(Option<Row>, f64))> = self.now.rows.iter().filter(|(spot, _)| !self.maybe.contains_key(&spot.page)).collect();
        entries.sort_by(|(_, (_, one)), (_, (_, other))| one.total_cmp(other));
        let mut newest = BTreeMap::new();
        for (spot, (row, when)) in entries {
            if let Some((number, certain)) = slot_of(Some(*spot), self.pages) {
                newest.insert(number, (*spot, certain, row.as_ref(), *when));
            }
        }
        let found = newest.into_iter().map(|(number, (spot, certain, row, when))| {
            let fits = |held: &&Check| held.spot == Some(spot) && row.is_none_or(|row| held.is_of(&key_of(row))) && self.holds(held);
            Slot { spot, number, certain, row, when, check: self.now.held.iter().find(fits) }
        });
        found.collect()
    }

    /// What each slot showed when it was last read, and when: on a page that can have changed since, too.
    pub fn last_read(&self) -> Small<Spot, (Row, f64)> {
        self.now.rows.iter().filter_map(|(spot, (row, when))| Some((*spot, (row.clone()?, *when)))).collect()
    }

    /// A row counts for the sales once two pictures in a row that read its slot had it alike: item, price, count and whether it is sold.
    fn firmly(&mut self, spot: Spot, row: &Row) {
        if self.now.last.get(&spot).is_some_and(|last| last.shows_as(row)) {
            self.now.firm.insert(spot, Firm { row: row.clone(), counted: true });
        }
        self.now.last.insert(spot, row.clone());
    }

    /// What two pictures had alike on a full page, place by place.
    fn firm_page(of: &Small<Spot, Firm>, page: Page) -> Vec<Option<&Row>> {
        (0..PAGE).map(|row| of.get(&Spot { page, row }).map(|firm| &firm.row)).collect()
    }

    /// A row of this page that shows less than before can have been sold from. But where it and all after it show what the one below each could show now, the
    /// last one what the next page began with, a row may have been taken out and these have moved up. Then the later pages are not known, for the sales, until
    /// they are looked at again: else a stack that moved would stand there too. `length`: how many rows the picture has.
    fn doubt_after(&mut self, page: Page, length: usize, before: &Small<Spot, Firm>) {
        let firm = &self.now.firm;
        let differs = |(spot, firm): &(&Spot, &Firm)| spot.page == page && before.get(spot).is_some_and(|was| !was.row.shows_as(&firm.row));
        let Some(changed) = firm.iter().filter(differs).map(|(spot, _)| spot.row).max() else { return };
        let later: BTreeSet<Page> = firm.keys().map(|spot| spot.page).filter(|other| *other > page).collect();
        let Some(next) = later.first().filter(|_| length >= PAGE) else { return };
        let first = Spot { page: *next, row: 0 };
        // Else a page that nobody saw can lie between them, and any row can have come from it
        let follows = match (slot_of(Some(Spot { page, row: 0 }), self.pages), slot_of(Some(first), self.pages)) {
            (Some((here, true)), Some((there, true))) => there == here + PAGE as i64,
            _ => false,
        };
        let mut after = Self::firm_page(before, page).split_off(1);
        after.push(before.get(&first).filter(|_| follows).map(|firm| &firm.row));
        let now = Self::firm_page(firm, page); // not the picture's own rows: one of them can be misread
        if now.iter().zip(&after).skip(changed).all(|(now, after)| can_be(*now, *after)) {
            // What changed above it can have been sold from where it stands
            self.now.sales_only(|spot| !later.contains(&spot.page));
        }
    }

    /// The other way round: a full page that can be the one it was with every row moved up tells that a row went from a page before it. That page still counts
    /// as it was seen, with the row that is gone, so that it is not known until it is looked at again. A page between that became the last one is compared with
    /// itself. Pages with fewer rows than before are `follow_moves`'. Of several pages between, Python takes them in an order of chance; here it is the list's.
    fn doubt_moved(&mut self, page: Page, length: usize, before: &Small<Spot, Firm>) {
        if page == Page::Top || length < PAGE {
            return;
        }
        let between: BTreeSet<Page> =
            if page == Page::Bottom { before.keys().map(|spot| spot.page).filter(|at| matches!(at, Page::At(_))).collect() } else { BTreeSet::from([page]) };
        let now = Self::firm_page(&self.now.firm, page);
        let moved = |was: &Page| {
            let then = Self::firm_page(before, *was);
            let differs = |(now, then): (&Option<&Row>, &Option<&Row>)| matches!((now, then), (Some(now), Some(then)) if !now.shows_as(then));
            now.iter().zip(&then).any(differs) && now.iter().zip(then.iter().skip(1)).all(|(now, then)| can_be(*now, *then))
        };
        if let Some(was) = between.into_iter().find(moved) {
            self.unknown_before(was);
        }
    }

    /// As `doubt_after`, for a page that this visit first surely read after a later one: what it showed before is known only from the visit that this one is
    /// compared with (`then`). The later pages that are not known for that comparison. Where nobody knows what came right after the page, a row can only have
    /// moved up there if one of its kind is known somewhere else.
    pub fn doubtful(&self, then: &slot_sales::Sight) -> BTreeSet<Page> {
        let mut found = BTreeSet::new();
        for (page, first) in &self.first {
            let later: BTreeSet<Page> = self.now.firm.keys().map(|spot| spot.page).filter(|other| other > page).collect();
            let read = |other: &Page| self.now.rows.iter().filter(|(spot, _)| spot.page == *other).map(|(_, (_, when))| *when).reduce(f64::max);
            let older: BTreeSet<Page> = later.iter().copied().filter(|other| read(other).unwrap_or(*first) < *first).collect();
            let Some((at, true)) = slot_of(Some(Spot { page: *page, row: 0 }), self.pages) else { continue };
            if older.is_empty() || self.lengths.get(page).is_none_or(|length| *length < PAGE) {
                continue;
            }
            let now = Self::firm_page(&self.now.firm, *page);
            // After the first page the numbers are certain only with the pages
            let counted = |k: usize| then.pages.is_some_and(|pages| pages != 0) || (*page == Page::Top && k < PAGE);
            let was: Vec<Option<&slot_sales::Place>> = (0..=PAGE).map(|k| then.places.get(&(at + k as i64)).filter(|_| counted(k)).and_then(Option::as_ref)).collect();
            let differs = |(row, place): (&Option<&Row>, &Option<&slot_sales::Place>)| matches!((row, place), (Some(row), Some(place)) if !is_kind(row, &place.kind) || row.sold != place.sold || Some(row.count) != place.count);
            let Some(changed) = now.iter().zip(was.iter().take(PAGE)).rposition(differs) else { continue };
            let can_have_come = |(row, place): (&Option<&Row>, &Option<&slot_sales::Place>)| {
                let (Some(row), Some(place)) = (row, place) else { return true };
                is_kind(row, &place.kind) && (row.sold || (!place.sold && place.count.is_none_or(|count| row.count <= count)))
            };
            if !now.iter().zip(was.iter().skip(1)).skip(changed).all(can_have_come) {
                continue;
            }
            let elsewhere = |last: &Row| {
                let places = then.places.iter().filter(|(number, _)| **number != at + PAGE as i64 - 1).filter_map(|(_, place)| place.as_ref());
                places.map(|place| &place.kind).any(|kind| is_kind(last, kind))
                    || self.now.firm.iter().any(|(spot, firm)| later.contains(&spot.page) && kind(&firm.row) == kind(last))
            };
            let moved = match (now.last().copied().flatten(), was.get(PAGE - 1).copied().flatten(), was.get(PAGE).copied().flatten()) {
                (Some(last), Some(then), None) => !is_kind(last, &then.kind) || elsewhere(last),
                _ => true,
            };
            if moved {
                found.extend(older);
            }
        }
        found
    }

    /// What each slot surely showed last, by its number, and where it is; None for one that was in sight without a row that two pictures had alike. The numbers
    /// of a last page that are not certain are those of a shop with two pages.
    pub fn firm(&self) -> BTreeMap<i64, (Spot, Option<&Firm>)> {
        let mut when: Small<Spot, f64> = Small::default();
        for spot in self.now.firm.keys().chain(self.now.rows.keys()).filter(|spot| !self.maybe.contains_key(&spot.page)) {
            when.insert(*spot, self.now.rows.get(spot).map_or(f64::NEG_INFINITY, |(_, when)| *when));
        }
        let mut spots: Vec<(&Spot, &f64)> = when.iter().collect();
        spots.sort_by(|(_, one), (_, other)| one.total_cmp(other));
        // Of two for one number the last
        spots.into_iter().filter_map(|(spot, _)| Some((slot_of(Some(*spot), self.pages)?.0, (*spot, self.now.firm.get(spot))))).collect()
    }

    /// Takes over what is known for the sales as certain.
    fn keep_sales(&mut self) {
        self.sure.last = self.now.last.clone();
        self.sure.firm = self.now.firm.clone();
    }

    /// The own shop was stocked until now: a count read before can be old, so that only the item is known until it is read again.
    pub fn opened(&mut self) {
        self.now.last.clear();
        self.now.firm.values_mut().for_each(|firm| firm.counted = false);
        self.keep_sales();
    }

    /// These slots surely show these rows, as the parts of the own shop's visit have them.
    pub fn hold(&mut self, rows: impl IntoIterator<Item = (Spot, Row)>) {
        for (spot, row) in rows {
            self.now.firm.insert(spot, Firm { row, counted: true });
        }
        self.sure.firm = self.now.firm.clone();
    }

    /// The first page is in sight whole, and as this part of the own shop's visit has it: what is known of the other pages now goes together with it.
    pub fn together(&mut self) {
        self.with_top = (self.now.last.clone(), self.now.firm.clone(), self.pages);
    }

    /// Rows moved on the first page of the own shop, as was first read when this part `began`, and nobody saw what moved on the other pages. So the part before
    /// it (`visit`) stands as it was when its first page was last in sight, and this one knows of the other pages only what was read since: pages of before and
    /// after never stand as one list. Where the part before counts what it sees to be sold itself (`counts`), it did so on the pages as they are now, and stands
    /// as they are: what it counted would else be counted again.
    pub fn part_from(&mut self, visit: &mut Self, began: f64, counts: bool) {
        if !counts {
            (visit.now.last, visit.now.firm, visit.pages) = visit.with_top.clone();
        }
        let since: BTreeSet<Spot> = self.now.rows.iter().filter(|(_, (_, when))| *when >= began).map(|(spot, _)| *spot).collect();
        self.now.sales_only(|spot| spot.page == Page::Top || since.contains(spot));
        if counts {
            (visit.now.last, visit.now.firm) = (self.now.last.clone(), self.now.firm.clone());
            visit.now.sales_only(|spot| spot.page != Page::Top);
        }
    }

    /// For the next part of the own shop's visit: its first page surely shows these rows, as two pictures had them. `in_place`: each row stands where it stood.
    /// Else what was seen before at a place that did not read now can have moved, and is not known there.
    pub fn top_now(&mut self, rows: &[Option<Row>], in_place: bool) {
        let before = self.now.firm.clone();
        if !in_place {
            self.now.sales_only(|spot| spot.page != Page::Top);
        }
        self.hold(rows.iter().enumerate().filter_map(|(row, one)| Some((Spot { page: Page::Top, row }, one.clone()?))));
        self.doubt_after(Page::Top, rows.len(), &before);
        self.keep_sales();
    }

    /// For a part of the own shop's visit that is finished: it lists (`listed`) what sold in it as for sale, so the piece's check and its slot say so too, and
    /// the next part says sold. A check that no slot shows any more stays as it is, since no later part would say that the piece sold. A row without a check is
    /// for sale here only when it was first seen sold once the next part `began`: of an earlier sale, on another page, the next part may see nothing, when the
    /// piece was cleared before that page is seen again.
    pub fn before(&mut self, listed: &Counted<Row>, began: f64) {
        let lists = |kind: &Kind, sold: bool| listed.keys().any(|row| row.sold == sold && is_kind(row, kind));
        let rows = self.now.rows.clone();
        // The row as it is listed, where the check that it has now is of a sale that the next part tells
        let for_sale = |held: &Check| -> Option<(Spot, Row, f64)> {
            let spot = held.spot?;
            let (Some(row), when) = rows.get(&spot)? else { return None };
            let (what, _) = held.key();
            let told = lists(&what, false) && (held.sold_here || !lists(&what, true));
            (told && held.is_of(&key_of(row))).then(|| (spot, Row { sold: false, ..row.clone() }, *when))
        };
        let gone = self.now.gone.clone();
        for held in self.now.held.iter_mut().chain(self.over.values_mut()).filter(|held| held.sold && !gone.contains(held)) {
            if let Some((spot, row, when)) = for_sale(held) {
                self.now.rows.insert(spot, (Some(row), when));
                (held.sold, held.sold_here) = (false, false);
            }
        }
        for (spot, first) in &self.sold_at {
            if *first >= began
                && let Some((Some(row), _)) = self.now.rows.get_mut(spot)
            {
                row.sold = false;
            }
        }
    }

    /// For the next part of the own shop's visit: what holds, with the time it was read. What ended stays with the part it ended in. What the earlier visits
    /// saw is asked for again, since that part is one of them now. Follows `copy`.
    pub fn next_part(&self) -> Self {
        let on = |checks: &[Check]| -> Vec<Check> { checks.iter().filter(|held| held.ended.is_none()).map(|held| Check { sold_here: false, ..held.clone() }).collect() };
        let known = |known: &Known| Known { held: on(&known.held), gone: on(&known.gone), ..known.clone() };
        Self {
            now: known(&self.now),
            sure: known(&self.sure),
            page: self.page,
            pages: self.pages,
            count: self.count,
            number: self.number,
            many: self.pages != Some(1),
            first: self.first.clone(),
            once: self.once.clone(),
            lengths: self.lengths.clone(),
            maybe: self.maybe.clone(),
            ..Self::default()
        }
    }
}

/// Gives what the visit showed before the numbers that its places have in a list of so many pages. Follows `_numbered`.
fn number_anew(sight: &mut Sight, count: Option<i64>, pages: i64) {
    if sight.earlier.pages != count {
        return;
    }
    let numbered: Option<BTreeMap<i64, Shown>> = sight.at.iter().map(|(spot, shown)| Some((slot_of(Some(*spot), Some(pages))?.0, shown.clone()))).collect();
    if let Some(slots) = numbered {
        sight.earlier.slots = slots;
        sight.earlier.pages = Some(pages);
    }
}

#[cfg(test)]
mod tests {
    use super::{Checks, Picture, Row, Sight, Small, Spot};
    use crate::later::{Earlier, Shown};
    use crate::spot::Page;

    /// As the Python test of the same name: only what a visit saw of the list in sight is counted anew with the number of its pages.
    #[test]
    fn what_it_showed_of_another_list_keeps_its_old_numbers() {
        let unread = |certain| Shown { what: None, certain, check: None };
        let sight = |page, pages, certain| Sight {
            at: Small::from_iter([(Spot { page, row: 0 }, unread(true))]),
            earlier: Earlier { slots: [(7, unread(certain))].into(), pages, gives: false, ..Earlier::default() },
        };
        let blue = Row { name: "Blue Avenger".to_owned(), id: None, category: "Equip".to_owned(), price: 5, per_bundle: 1, count: 1, sold: false };
        let mut checks = Checks::default();
        let see = |checks: &mut Checks, place, now, pages| {
            let page = Page::At(place);
            checks.see(&Picture {
                rows: &[Some(blue.clone())],
                whole: false,
                spots: &[Some(Spot { page, row: 0 })],
                now,
                page: Some(page),
                pages: Some(pages),
                number: None,
                followed: true,
                taken: true,
            });
        };
        let old = sight(Page::At(93), Some(3), true);
        see(&mut checks, 93, 1.0, 3);
        checks.sights.push(old.clone());
        see(&mut checks, 62, 2.0, 4); // the list has another length
        see(&mut checks, 93, 3.0, 3);
        let early = sight(Page::Bottom, None, false); // from before the number of pages was known
        checks.sights.extend([old.clone(), early.clone()]);
        see(&mut checks, 46, 4.0, 5);
        assert_eq!(checks.sights, [old.clone(), old, early]);
    }
}
