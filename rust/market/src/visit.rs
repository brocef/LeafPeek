//! One visit to a player's shop, gathered from every picture of it. Follows `Visit`, `Watched` and `Stack` in
//! `leafpeek/plugins/market_analyzer/visits.py`; `visits` turns what is seen into such visits, and tells the rules.

use std::collections::{BTreeMap, BTreeSet};

use crate::checks::{Checks, same_page};
use crate::counts::Counts;
use crate::pictures::{Picture, Waiting, filled, is_past_end, past_end, rows_moved_up};
use crate::rows::{Look, Row, Sale};
use crate::slot_sales::{Kind, Place, Sight};
use crate::small::{Counted, Small};
use crate::spot::{Page, ROWS, SCROLL_END, Spot};
use crate::stocking::{self, Listed};

/// The player's own shop is told by its seller, who is the character's name (`player`, as `character_name_folded` gives it: every capital I is written as a
/// lowercase l). None when either name is not known.
pub fn own(seller: Option<&str>, player: Option<&str>) -> Option<bool> {
    let (seller, player) = (seller.filter(|name| !name.is_empty())?, player.filter(|name| !name.is_empty())?);
    Some(seller.replace('I', "l") == player.replace('I', "l"))
}

/// One row of the own shop's list, through the counts seen of it.
#[derive(Debug, Clone, PartialEq)]
pub struct Stack {
    pub first: Row,
    pub newest: Row,
}

/// Whether a row can be an earlier one that some were sold from since, or nothing. From a whole stack only all can be: one with fewer is another.
fn sold_from(row: &Row, was: &Row) -> bool {
    row.left() <= was.left() && (row.sold || row.count == was.count || !row.whole_stack())
}

/// What is seen to be sold from the pages in sight, place by place, whatever is known of the other pages: a row whose count falls while its page stays as it is.
/// Each count is taken once two pictures that read the row show it.
#[derive(Debug, Clone, Default)]
pub struct Watched {
    /// By item, price and bundle.
    pub(crate) sales: Small<Kind, Sale>,
    /// By where the scroll bar stood: the rows taken so far, and those read last.
    pub(crate) pages: BTreeMap<i64, (Picture, Picture)>,
}

impl Watched {
    /// `several`: the items, prices and bundles of which the shop has more than one row, so that one can have come in another's place. `counts` is false while
    /// the whole list says what was sold: then the rows are only followed.
    fn take(&mut self, picture: &Picture, page: Option<stocking::Page>, now: f64, several: &[Kind], counts: bool) {
        let Some(page) = page else { return };
        let ends = page.last && picture.last().is_none_or(Option::is_some);
        let mut read = picture.clone();
        if read.len() < ROWS {
            read.resize(ROWS, ends.then(past_end));
        }
        let (mut before, last) = self.pages.remove(&page.position).unwrap_or_else(|| (vec![None; ROWS], vec![None; ROWS]));
        let alike = |old: &Option<Row>, new: &Row| old.as_ref().is_some_and(|old| old.shows_as(new));
        let mut taken: Picture = read.iter().zip(before.iter().zip(&last)).map(|(new, (one, other))| new.clone().filter(|new| alike(one, new) || alike(other, new))).collect();
        let both = |before: &Picture, taken: &Picture| -> Vec<(Row, Row)> { before.iter().zip(taken).filter_map(|(old, new)| Some((old.clone()?, new.clone()?))).collect() };
        let both = both(&before, &taken);
        if both.iter().any(|(old, new)| !old.same_kind(new) || new.left() > old.left()) {
            before = taken.clone(); // the page is another one now
        } else if both.iter().any(|(old, new)| !old.shows_as(new)) {
            if !rows_moved_up(&before, &taken, several) {
                for (old, new) in both.iter().filter(|_| counts) {
                    self.add(old, new, now);
                }
            } else if !rows_moved_up(&before, &filled(&taken, &before), several) {
                taken = vec![None; ROWS]; // the places not read decide it
            }
        }
        self.pages.insert(page.position, (filled(&taken, &before), filled(&read, &last)));
    }

    /// What was sold when a row shows less than before. A whole stack is left to the comparison with the next part, since a sale of one needs a sold row beside
    /// it in its record (`Store::sales`).
    fn add(&mut self, old: &Row, new: &Row, now: f64) {
        let items = old.items() - if new.sold { 0 } else { new.items() };
        if items <= 0 || old.sold || old.whole_stack() {
            return;
        }
        let kind = old.kind();
        let before = self.sales.get(&kind).map_or(0, |sale| sale.items);
        let sale = Sale { name: old.name.clone(), id: old.id, category: old.category.clone(), each: old.each(), items: items + before, time: Some(now) };
        self.sales.insert(kind, sale);
    }

    /// The row of a page as it was taken last.
    fn row(&self, position: i64, row: usize) -> Option<&Row> {
        self.pages.get(&position)?.0.get(row)?.as_ref()
    }
}

/// One shop window from when it opens to when it closes, or one part of the own shop's.
#[derive(Debug, Clone)]
pub struct Visit {
    pub seller: String,
    pub title: String,
    pub server: Option<String>,
    pub channel: Option<i64>,
    pub map: Option<String>,
    /// Wall-clock seconds.
    pub started: f64,
    pub seen: f64,
    /// Each kind of row, as many times as most seen in one picture.
    pub rows: Counted<Row>,
    /// Each item, with its price for one, of which this part of the own shop's visit holds more rows than any one picture showed: the player may have added to a
    /// stack, which then looks like two. Follows `Rows.unsure`.
    pub unsure: Vec<(String, f64)>,
    /// Its record in the store, once written.
    pub number: Option<i64>,
    pub written: f64,
    /// The character's name, as last known during the visit, with I and l as one letter.
    pub player: Option<String>,
    /// The top view: the rows of the list's first places, each read alike in two pictures in a row.
    pub top: Option<Picture>,
    /// A picture at the top with news for the view, until confirmed.
    pub held: Option<Waiting>,
    /// What was read, and not confirmed, at the places that `held` does not read.
    pub earlier: Option<Waiting>,
    /// The rows read in the visit's newest picture.
    pub last: Counted<Row>,
    /// The rows read alike in two pictures in a row, each known through its counts.
    pub stacks: Vec<Stack>,
    /// Every row so read, as first seen: the order in which they are stored.
    pub order: Vec<Row>,
    /// The most rows of an item, price and bundle that one picture showed.
    pub together: Counted<Kind>,
    /// Whether it is cut into parts while open, from the first picture that said so.
    pub parted: bool,
    /// False for a part begun by a change otherwise, which records no sales against the part before.
    pub compared: bool,
    /// The pieces of equipment read under the mouse.
    pub checks: Checks,
    /// When the first picture of it was taken, on the pictures' own clock.
    pub began: Option<f64>,
    /// When the first of the own shop's parts that this one follows began, if there are any: it has places as they saw them.
    pub first: Option<f64>,
    /// How many rows the whole list had when this part of the own shop began, where that is known: the rows after these were put up since.
    pub length: Option<usize>,
    /// Whether the rows of the last picture were taken; not while the own shop's button does not read.
    pub taken: bool,
    /// False for the own shop while it is being stocked, or while its button has not read yet: nothing of it is written.
    pub recorded: bool,
    /// The own shop, not open yet.
    pub stocking: bool,
    /// The first part since the opening, which is not compared with the shop before it, and counts what is seen to be sold in it itself.
    pub opened: bool,
    /// Whether the button said once, and not twice yet, that a recorded shop is being stocked.
    pub orange: bool,
    /// The own shop, stocked before this visit as the store said only later: its opening was not seen.
    pub missed: bool,
    /// When the own shop was last known to be stocked still: it opened after that.
    pub shut: Option<f64>,
    /// What another LeafPeek had seen sold since the opening, when this one first saw the shop open (`Store::shared`).
    pub before: Counts,
    /// Since when the button does not read.
    pub unread: Option<f64>,
    /// The rows that the list had at the opening, each until its place reads as another item.
    pub stocked: Small<Spot, Row>,
    /// The whole list, while it is stocked and in the first part since the opening.
    pub listed: Listed,
    /// In that part: the rows of the whole list, while all are known with their counts.
    pub certain: Option<Vec<Row>>,
    /// And what was seen to be sold in it.
    pub watched: Watched,
}

impl Visit {
    pub fn new(seller: &str, now: f64) -> Self {
        Self {
            seller: seller.to_owned(),
            title: String::new(),
            server: None,
            channel: None,
            map: None,
            started: now,
            seen: now,
            rows: Counted::default(),
            unsure: Vec::new(),
            number: None,
            written: f64::NEG_INFINITY,
            player: None,
            top: None,
            held: None,
            earlier: None,
            last: Counted::default(),
            stacks: Vec::new(),
            order: Vec::new(),
            together: Counted::default(),
            parted: false,
            compared: true,
            checks: Checks::default(),
            began: None,
            first: None,
            length: None,
            taken: true,
            recorded: true,
            stocking: false,
            opened: false,
            orange: false,
            missed: false,
            shut: None,
            before: Counts::default(),
            unread: None,
            stocked: Small::default(),
            listed: Listed::default(),
            certain: None,
            watched: Watched::default(),
        }
    }

    /// Whether it is the player's own shop, worked out each time the visit is written, since the character's name may be read only after the visit began.
    pub fn own(&self) -> Option<bool> {
        own(Some(&self.seller), self.player.as_deref())
    }

    /// The shop was stocked and is open now: its record begins here, and nothing read before is compared with what comes. The hovers' checks stay.
    pub fn opens(&mut self, now: f64) {
        (self.stocking, self.recorded, self.opened, self.compared) = (false, true, true, true);
        (self.started, self.written) = (now, f64::NEG_INFINITY); // written at once, so that a crash leaves a record to compare the next visit with
        self.stocked = self.checks.last_read().iter().map(|(spot, (row, _))| (*spot, row.clone())).collect();
        self.checks.opened();
        (self.top, self.held, self.earlier) = (None, None, None);
        (self.rows, self.last, self.together) = (Counted::default(), Counted::default(), Counted::default());
        self.unsure.clear();
        self.stacks.clear();
        self.order.clear();
        self.certain = None;
    }

    /// Takes in what a picture shows of the whole list, while the shop is stocked and in the first part since the opening.
    pub fn follows(&mut self, look: &Look) {
        if self.stocking || self.opened {
            self.listed.take(&look.rows, look.page(), self.stocking);
        }
    }

    /// Counts what a picture of the first part since the opening shows to be sold: from the whole list, or else from the page in sight.
    pub fn watches(&mut self, look: &Look, now: f64) {
        if !self.opened {
            return;
        }
        let stocked = Counted::of(self.stocked.values().map(Row::kind));
        let several: Vec<Kind> = stocked.iter().chain(self.together.iter()).filter(|(_, times)| *times > 1).map(|(kind, _)| kind.clone()).collect();
        self.watched.take(&look.rows, look.page(), now, &several, self.certain.is_none());
        match self.listed.known() {
            None => self.certain = None,
            Some(rows) if self.listed.certain() && self.certain.as_ref() != Some(&rows) => self.sold_from_list(rows, now),
            Some(_) => {}
        }
    }

    /// The whole list may show something else than before. The change is on one page, since a picture shows no more.
    fn sold_from_list(&mut self, mut rows: Vec<Row>, now: f64) {
        let was = self.certain.replace(rows.clone());
        let Some(was) = was.filter(|was| was.len() == rows.len() && was.iter().zip(&rows).all(|(old, new)| old.same_kind(new))) else {
            return; // a row was taken out
        };
        for (old, new) in was.iter().zip(&mut rows) {
            if old.whole_stack() {
                *new = old.clone(); // those are left to the next part (`Watched::add`)
            }
        }
        self.certain = Some(rows.clone());
        let Some(changed) = was.iter().zip(&rows).position(|(old, new)| old != new) else { return };
        let before: Picture = was.iter().cloned().map(Some).collect();
        let page: Picture = rows.iter().enumerate().map(|(k, row)| (k / ROWS == changed / ROWS).then(|| row.clone())).collect();
        if rows_moved_up(&before, &page, &[]) {
            // Perhaps no sale: then the other pages are not as they were
            self.listed.forget();
            self.certain = None;
            return;
        }
        for (old, new) in was.iter().zip(&rows) {
            self.watched.add(old, new, now);
        }
    }

    /// The top view that the next part begins with, at the counts down to which this part counted the sales itself: they would be counted once more.
    pub fn counted(&self, view: Picture) -> Picture {
        if !self.opened {
            return view;
        }
        let taken = |k: usize| match &self.certain {
            None => self.watched.row(0, k),
            Some(rows) => rows.get(k),
        };
        let less = |(k, row): (usize, Option<Row>)| {
            let row = row?;
            match taken(k) {
                Some(new) if row.same_kind(new) && new.left() < row.left() => Some(new.clone()),
                _ => Some(row),
            }
        };
        view.into_iter().enumerate().map(less).collect()
    }

    /// The sales of the first part since the opening: all that was seen to be sold in it. The next part is compared with what was left then (`places`).
    pub fn seen_sold(&self) -> Vec<Sale> {
        self.watched.sales.values().cloned().collect()
    }

    /// What each slot surely showed last, by its number: where it is, its row, and whether the count is known. In the first part since the opening each has the
    /// count down to which its sales were counted there, and while the whole list is known, all of it is. A stack of throwing stars that was sold in it is still
    /// for sale: the next part counts it, since the record of the sale needs the sold row. Follows `_places`.
    pub fn places(&self) -> BTreeMap<i64, (Spot, Option<Row>, bool)> {
        if let Some(rows) = self.known_whole() {
            let last = rows.len().saturating_sub(1) / ROWS;
            let page = |page: usize| match page {
                0 => Page::Top,
                page if page == last => Page::Bottom,
                page => Page::At((page as f64 * SCROLL_END as f64 / last as f64).round_ties_even() as i64),
            };
            return (1..).zip(rows).enumerate().map(|(k, (number, row))| (number, (Spot { page: page(k / ROWS), row: k % ROWS }, Some(row.clone()), true))).collect();
        }
        let of = |spot: Spot, row: &Row, counted: bool| {
            let (mut row, mut counted) = (row.clone(), counted);
            if self.opened {
                let at = match spot.page {
                    Page::Top => 0,
                    Page::Bottom => SCROLL_END,
                    Page::At(position) => position,
                };
                if let Some(known) = self.watched.row(at, spot.row).filter(|known| !is_past_end(known) && known.same_kind(&row))
                    && (!counted || known.left() < row.left())
                {
                    (row, counted) = (known.clone(), true);
                }
                if row.sold && row.whole_stack() && self.before.is_empty() {
                    row.sold = false; // else it can be among what another LeafPeek saw sold before this one looked
                }
                if !self.before.is_empty() && !counted {
                    return (None, counted); // so can what is gone from this place since it was seen while the shop was stocked
                }
            }
            (Some(row), counted)
        };
        let firm = self.checks.firm().into_iter().map(|(number, (spot, firm))| {
            let (row, counted) = firm.map_or((None, false), |firm| of(spot, &firm.row, firm.counted));
            (number, (spot, row, counted))
        });
        firm.collect()
    }

    /// The whole list, in the first part since the opening, while it is known.
    fn known_whole(&self) -> Option<&Vec<Row>> {
        self.certain.as_ref().filter(|_| self.opened)
    }

    /// The shop as the visit surely saw it last, by which it is compared with others (`slot_sales`). No places when none is known. `doubtful`: pages of which
    /// nothing is known, for this comparison.
    pub fn sight(&self, doubtful: &BTreeSet<Page>) -> Sight {
        let mut pages = self.checks.pages;
        if let Some(rows) = self.known_whole()
            && !(ROWS + 1..=2 * ROWS).contains(&rows.len())
        {
            pages = Some(rows.len().div_ceil(ROWS).max(1) as i64); // of two pages nobody knows that no other lies between them
        }
        let rows = ROWS as i64;
        let mut found = self.places();
        for (spot, row, _) in found.values_mut() {
            if doubtful.contains(&spot.page) {
                *row = None;
            }
        }
        if let Some(first) = self.last_twice(&found, pages) {
            let moved = found.into_iter().filter(|(number, _)| *number <= rows || *number > first);
            found = moved.map(|(number, one)| (if number <= rows { number } else { number - first + rows }, one)).collect();
            pages = None;
        }
        let place = |row: Row, counted: bool| Place { kind: row.kind(), count: counted.then_some(row.count), sold: row.sold, whole: row.whole_stack() };
        let mut places: BTreeMap<i64, Option<Place>> = found.into_iter().map(|(number, (_, row, counted))| (number, row.map(|row| place(row, counted)))).collect();
        let before_last = rows * (pages.filter(|pages| *pages != 0).unwrap_or(2) - 1);
        let mut last = places.range(before_last + 1..).peekable();
        if last.peek().is_some() && last.all(|(_, place)| place.is_none()) {
            // Nothing is known of the last page since a row may have gone: not how many rows it has, and not that it is still there
            places.retain(|number, _| *number <= before_last);
            if !places.range(rows + 1..).any(|(_, place)| place.is_some()) {
                pages = None; // a page between that was seen since would say that it is
            }
        }
        if places.values().all(Option::is_none) {
            places.clear();
        }
        Sight { places, pages }
    }

    /// Where the last page begins, when it can be one that was seen between the others until then: 13 rows are 12 once one is taken out, and the second page is
    /// the last. Its rows then stand at the last places of a list of which nobody knows the length.
    fn last_twice(&self, found: &BTreeMap<i64, (Spot, Option<Row>, bool)>, pages: Option<i64>) -> Option<i64> {
        let pages = pages.filter(|pages| *pages >= 3 && self.known_whole().is_none())?;
        let rows = ROWS as i64;
        let (read, first) = (self.checks.last_read(), rows * (pages - 1));
        let of = |before: i64| (1..=rows).map(move |k| found.get(&(before + k)));
        let last: Vec<&(Spot, Option<Row>, bool)> = of(first).collect::<Option<_>>()?;
        if last.first()?.0.page != Page::Bottom {
            return None;
        }
        let when = |spot: &Spot| read.get(spot).map(|(_, when)| *when);
        let newest = last.iter().filter_map(|(spot, ..)| when(spot)).reduce(f64::max)?;
        let last_rows: Vec<Option<&Row>> = last.iter().map(|(_, row, _)| row.as_ref()).collect();
        let is_last = |page: i64| {
            let then: Vec<_> = of(rows * page).collect();
            let seen = then.iter().flatten().filter_map(|(spot, ..)| when(spot)).reduce(f64::max);
            let then_rows: Vec<Option<&Row>> = then.iter().map(|one| one.and_then(|(_, row, _)| row.as_ref())).collect();
            seen.is_some_and(|seen| seen < newest) && same_page(&last_rows, &then_rows)
        };
        (1..pages - 1).any(is_last).then_some(first)
    }

    /// In the first part since the opening, lists the whole shop as it is now, where that is known. Else it lists each item of which the part did not surely read
    /// every row once more, 0 times and with none in stock. All were read when the whole list is known and has no more of them than the part. So the price of a
    /// row that the shop opened with is known, though it was not read since, and no sale of the item is counted against this part (`compare`): its other row,
    /// seen for the first time, would pass for the one that was read, sold from.
    pub fn list_stocked(&mut self) {
        if !self.opened {
            return;
        }
        if let Some(rows) = &self.certain {
            self.rows = Counted::of(rows.iter().cloned());
            return;
        }
        let (there, shows) = (self.listed.known(), self.checks.last_read());
        self.stocked.retain(|spot, row| shows.get(spot).is_some_and(|(shown, _)| shown.same_kind(row)));
        let mut rows: Small<Kind, Row> = self.stocked.values().map(|row| (row.kind(), row.clone())).collect();
        let mut read = Counted::default();
        for (row, times) in self.rows.iter() {
            read.add(row.kind(), times);
            if times != 0 {
                rows.insert(row.kind(), row.clone());
            }
        }
        self.rows.retain(|_, times| times != 0);
        let listed = there.map(|there| Counted::of(there.iter().map(Row::kind)));
        for (kind, row) in rows.iter() {
            if listed.as_ref().is_none_or(|listed| listed.count(kind) > read.count(kind)) {
                self.rows.set(Row { count: 0, sold: false, ..row.clone() }, 0);
            }
        }
    }

    pub fn add(&mut self, rows: &Counted<Row>) {
        for (row, times) in rows.iter() {
            self.rows.at_least(row.clone(), times);
        }
    }

    /// Gives the rows read in one picture to the stacks, the highest count first, each to another stack. A count no higher than a stack's newest is that stack,
    /// sold from; of several such stacks, the one with the least left. Any other count is a stack of its own. If it is no higher than some stack's first count,
    /// it is that stack, seen again: the lower count taken for it meanwhile was another's. Follows `match`.
    pub fn match_stacks(&mut self, rows: &Counted<Row>) {
        for row in rows.keys() {
            if !self.order.contains(row) {
                self.order.push(row.clone());
            }
        }
        for (kind, times) in Counted::of(rows.elements().map(Row::kind)).iter() {
            self.together.at_least(kind.clone(), times);
        }
        let mut free: Vec<usize> = (0..self.stacks.len()).collect();
        let mut read: Vec<&Row> = rows.elements().collect();
        read.sort_by_key(|row| std::cmp::Reverse(row.left()));
        for row in read {
            let least = |of: fn(&Stack) -> &Row| {
                let same = free.iter().filter_map(|n| Some((*n, self.stacks.get(*n)?))).filter(|(_, stack)| stack.first.same_kind(row) && sold_from(row, of(stack)));
                same.min_by_key(|(_, stack)| stack.newest.left()).map(|(n, _)| n)
            };
            let found = if let Some(found) = least(|stack| &stack.newest) {
                found
            } else if let Some(found) = least(|stack| &stack.first) {
                if let Some(newest) = self.stacks.get(found).map(|stack| stack.newest.clone()) {
                    free.push(self.stacks.len()); // this picture may show it too
                    self.stacks.push(Stack { first: newest.clone(), newest });
                }
                found
            } else {
                self.stacks.push(Stack { first: row.clone(), newest: row.clone() });
                self.stacks.len() - 1
            };
            if let Some(stack) = self.stacks.get_mut(found) {
                stack.newest = row.clone();
            }
            free.retain(|n| *n != found);
        }
    }

    /// Lists each stack once, at its first count, which the next part's is compared with. Follows `gathered`.
    pub fn gather(&mut self) {
        let held = Counted::of(self.stacks.iter().map(|stack| stack.first.clone()));
        self.rows = Counted::default();
        for row in self.order.iter().filter(|row| held.contains(row)) {
            self.rows.set(row.clone(), held.count(row));
        }
        self.unsure = self
            .kinds()
            .iter()
            .filter(|(kind, times)| *times > self.together.count(kind))
            .map(|((name, price, bundle), _)| (name.clone(), *price as f64 / *bundle as f64))
            .collect();
    }

    /// How many rows the part holds of each item, price and bundle.
    pub fn kinds(&self) -> Counted<Kind> {
        Counted::of(self.stacks.iter().map(|stack| stack.first.kind()))
    }
}
