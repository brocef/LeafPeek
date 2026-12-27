//! The whole list of the player's own shop, followed while it is stocked. Follows `leafpeek/plugins/market_analyzer/stocking.py`.
//!
//! A player's shop turns whole pages, so at most six rows are in sight. `Listed` puts the pages together: a new row always goes to the list's end, and a
//! row taken back moves all rows after it up by one. So a row that still stands at its place on a later page says that nothing before it was taken out, and
//! the pages before are as they were seen last. Where what a picture shows has no such explanation, the list is not known until each of its pages was seen
//! again. A count is believed only once two pictures that read the row show it.

use std::collections::BTreeMap;

use crate::rows::Row;
use crate::spot::{ROWS, SCROLL_END};

/// Nobody puts up or takes back so many rows between two pictures.
const AT_ONCE: usize = 4;

/// The page that a picture shows, by the scroll bar.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Page {
    /// Whether it has the list's first row.
    pub first: bool,
    /// And its last one.
    pub last: bool,
    /// Where the bar's thumb stands.
    pub position: i64,
}

impl Page {
    /// None when the bar does not read. Follows `page_of`.
    pub fn of(first: Option<bool>, last: Option<bool>, position: Option<i64>) -> Option<Self> {
        let (first, last) = (first?, last?);
        let position = if first {
            0
        } else if last {
            SCROLL_END
        } else {
            position?
        };
        Some(Self { first, last, position })
    }
}

/// A row of the list, and whether two pictures that read it showed it alike.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Place {
    pub row: Row,
    pub twice: bool,
}

/// Rows of the list; None for one that never was read.
pub(crate) type Places = Vec<Option<Place>>;
/// What a picture shows, place by place; None for a row that does not read.
type View<'a> = &'a [Option<Row>];

/// Whether the bar's thumb stands there on this page, from 0, of a list of so many.
fn stands(position: i64, page: usize, pages: usize) -> bool {
    (page as f64 * SCROLL_END as f64 / (pages as f64 - 1.0) - position as f64).abs() <= 1.0
}

/// The rows of a page that had so many. What does not read after them is perhaps an empty place that something covers, and is left out.
fn rows_of_page(picture: View<'_>, known: usize) -> Vec<Option<Row>> {
    let read = picture.iter().rposition(Option::is_some).map_or(0, |last| last + 1);
    picture.iter().take(read.max(known)).cloned().collect()
}

/// Whether the list has a new last page: the one in sight until now was full, and too few rows are left for some of it to have been taken back.
fn next_page(old: usize, view: usize, before: Option<Page>, page: Page) -> bool {
    old == ROWS && 0 < view && view <= ROWS - AT_ONCE && before.is_some_and(|before| before.last) && page.last && !page.first
}

/// Whether a row can be the one that stood there. While the shop is stocked a row keeps its count; once it is open, some can only be sold.
fn fits(was: Option<&Place>, row: Option<&Row>, stocking: bool) -> bool {
    let (Some(was), Some(row)) = (was, row) else { return true };
    was.row.same_kind(row) && (!was.twice || was.row.shows_as(row) || (!stocking && row.left() <= was.row.left()))
}

/// A place after a picture. While the shop is stocked, a row that does not read can be changed.
fn after(was: Option<&Place>, row: Option<&Row>, stocking: bool) -> Option<Place> {
    match row {
        None => was.map(|was| Place { row: was.row.clone(), twice: was.twice && !stocking }),
        Some(row) => Some(Place { row: row.clone(), twice: was.is_some_and(|was| was.row.shows_as(row)) }),
    }
}

/// These rows with what the picture reads from place `at` on, or None when it shows others.
fn shown(rows: &[Option<Place>], at: usize, view: View<'_>, stocking: bool) -> Option<Places> {
    let end = (at + ROWS).min(rows.len());
    let now = rows.get(at..end).unwrap_or_default();
    let pairs = || now.iter().map(Option::as_ref).zip(view.iter().map(Option::as_ref));
    if now.len() != view.len() || !pairs().all(|(was, row)| fits(was, row, stocking)) {
        return None;
    }
    let before = rows.iter().take(at).cloned();
    Some(before.chain(pairs().map(|(was, row)| after(was, row, stocking))).chain(rows.iter().skip(at + ROWS).cloned()).collect())
}

/// The rows of the whole list, from the first to the last. It can hold a row too many, where one of two that show the same was taken out and no page looks
/// other than before; the item is then compared with nothing until both would be seen.
#[derive(Debug, Clone)]
pub struct Listed {
    /// None while the list is not known.
    pub(crate) rows: Option<Places>,
    /// Until then, what each page showed, by where the thumb stood.
    pub(crate) pages: BTreeMap<i64, Places>,
    /// The page last seen.
    pub(crate) page: Option<Page>,
    /// Whether the last page was seen to end where the list does, with nothing covered after it.
    pub(crate) ends: bool,
    /// Whether the list can have a page between its first and its last one, though none was seen since the list was last known.
    pub(crate) between: bool,
}

impl Default for Listed {
    fn default() -> Self {
        Self { rows: None, pages: BTreeMap::new(), page: None, ends: true, between: false }
    }
}

impl Listed {
    /// The shop was out of sight: every page can have changed.
    pub fn forget(&mut self) {
        self.rows = None;
        self.pages.clear();
        self.page = None;
    }

    /// All rows, or None while one is not known.
    pub fn known(&self) -> Option<Vec<Row>> {
        let rows = self.rows.as_ref().filter(|_| self.ends)?;
        rows.iter().map(|place| place.as_ref().map(|place| place.row.clone())).collect()
    }

    /// Whether all rows are known, with their counts.
    pub fn certain(&self) -> bool {
        self.ends && self.rows.as_ref().is_some_and(|rows| rows.iter().all(|place| place.as_ref().is_some_and(|place| place.twice)))
    }

    /// Takes in one picture.
    pub fn take(&mut self, picture: View<'_>, page: Option<Page>, stocking: bool) {
        let Some(page) = page else { return };
        let mut length = 0;
        if let Some(rows) = self.rows.take() {
            self.between = rows.len() >= 2 * ROWS;
            (self.rows, length) = self.follow(&rows, picture, page, stocking);
            self.pages.clear();
        }
        if self.rows.is_none() {
            length = self.gather(picture, page, stocking);
        }
        if page.last && (stocking || length == picture.len()) {
            self.ends = length == picture.len(); // nothing is put up in an open shop
        }
        self.page = Some(page);
    }

    /// The list after this picture of one of its pages, or None when nobody can say, and how many rows the page has.
    fn follow(&self, rows: &[Option<Place>], picture: View<'_>, page: Page, stocking: bool) -> (Option<Places>, usize) {
        let pages = rows.len().div_ceil(ROWS).max(1);
        let at = if page.first {
            Some(0)
        } else if page.last {
            Some((pages - 1) * ROWS)
        } else {
            (1..pages - 1).find(|n| stands(page.position, *n, pages)).map(|n| n * ROWS)
        };
        let new = |row: &Option<Row>| after(None, row.as_ref(), stocking);
        let Some(at) = at else {
            if pages == 2 && picture.len() == ROWS && stands(page.position, 1, 3) {
                // There is a page between the two, not seen until now
                return (Some(rows.iter().take(ROWS).cloned().chain(picture.iter().map(new)).chain(rows.iter().skip(ROWS).cloned()).collect()), ROWS);
            }
            return (None, 0);
        };
        if page.first && page.last != (pages == 1) {
            return (None, 0);
        }
        let old: Vec<Option<&Place>> = rows.iter().skip(at).take(ROWS).map(Option::as_ref).collect();
        let view = rows_of_page(picture, old.len());
        let is = |k: usize| (old.get(k).copied().flatten(), view.get(k).and_then(Option::as_ref));
        // Whether this row still stands where it was, and no other one is like it: then nothing before it was taken out
        let alone = |k: usize| {
            let (Some(was), Some(row)) = is(k) else { return false };
            fits(Some(was), Some(row), stocking)
                && rows.iter().flatten().filter(|place| place.row.same_kind(row)).count() == 1
                && view.iter().flatten().filter(|other| other.same_kind(row)).count() == 1
        };

        let mut found = shown(rows, at, &view, stocking);
        if found.is_some() {
            return (found, view.len());
        }
        if !page.last {
            // Perhaps one row was taken back
            let without = |gone: usize| -> Places { rows.iter().enumerate().filter(|(k, _)| *k != gone).map(|(_, place)| place.clone()).collect() };
            let mut ways = (0..at + ROWS).filter_map(|gone| shown(&without(gone), at, &view, stocking));
            found = ways.next().filter(|first| ways.all(|way| way == *first));
        } else if next_page(old.len(), view.len(), self.page, page) {
            found = Some(rows.iter().cloned().chain(view.iter().map(new)).collect());
        } else if at > 0 && view.len() == ROWS && old.len() <= ROWS - AT_ONCE {
            // The last page is gone, and this is the one before
            found = shown(rows.get(..at).unwrap_or_default(), at - ROWS, &view, stocking);
        } else {
            let both = old.len().min(view.len());
            let fit = |k: &usize| {
                let (was, row) = is(*k);
                fits(was, row, stocking)
            };
            let other = (0..both).find(|k| !fit(k)).unwrap_or(both);
            let again = self.page == Some(page); // the picture before showed this page too, so a row can only have been put up after the others
            if page.first || (old.len() < view.len() + AT_ONCE && (0..both).any(alone)) || (again && other == both && both < view.len()) {
                // On a page that is shorter now a row moved up from below the one taken out, so one that does not read is known only above a row that still
                // stands in its place
                let stand = if view.len() >= old.len() { other } else { (0..other).filter(|k| alone(*k)).max().unwrap_or(0) };
                let now = view.iter().enumerate().map(|(k, row)| {
                    let was = if k < other && (row.is_some() || k < stand) { is(k).0 } else { None };
                    after(was, row.as_ref(), stocking)
                });
                found = Some(rows.iter().take(at).cloned().chain(now).collect());
            }
        }
        (found, view.len())
    }

    /// Puts the list together from its pages, once each was seen, and says how many rows this one has. A list of which only the first and the last page were
    /// seen is taken to have no other, unless something said that it has.
    fn gather(&mut self, picture: View<'_>, page: Page, stocking: bool) -> usize {
        let mut old = self.pages.get(&page.position).cloned().unwrap_or_default();
        let view = rows_of_page(picture, old.len());
        if !(page.first || page.last) || next_page(old.len(), view.len(), self.page, page) {
            self.between = true;
        }
        if view.len() < old.len() || !old.iter().zip(&view).all(|(was, row)| fits(was.as_ref(), row.as_ref(), stocking)) {
            // Rows went from this page, so the others can have changed
            self.pages.clear();
            old.clear();
        }
        let now = view.iter().enumerate().map(|(k, row)| after(old.get(k).and_then(Option::as_ref), row.as_ref(), stocking)).collect();
        self.pages.insert(page.position, now);
        let whole = page.first && page.last;
        let pages: Vec<(&i64, &Places)> = self.pages.iter().filter(|(place, _)| !whole || **place == page.position).collect();
        if !whole && (pages.len() < 2 + usize::from(self.between) || !pages.iter().enumerate().all(|(n, (place, _))| stands(**place, n, pages.len()))) {
            return view.len();
        }
        if pages.iter().rev().skip(1).all(|(_, rows)| rows.len() == ROWS) {
            self.rows = Some(pages.iter().flat_map(|(_, rows)| rows.iter().cloned()).collect());
        }
        view.len()
    }
}
