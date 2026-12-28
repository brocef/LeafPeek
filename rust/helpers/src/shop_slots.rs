//! The true place of each row in a player's shop: 7 to 12 on its second page, not 1 to 6 again. Follows `leafpeek/helpers/shop_slots.py`.
//!
//! A player's shop shows six slots at a time and its scroll bar turns whole pages. The bar's thumb has the same size whatever the list's length, so where
//! it stands says the page only once the number of pages is known: with P pages, page k of 0 to P - 1 stands at `SCROLL_END` x k / (P - 1). A position
//! between the ends gives P, the fewest pages that have one there. At the bottom, with nothing between seen yet, the shop has two pages or more, and the
//! slot is a likely one only: `7?`.
//!
//! A description lies over the bar. Where the item's picture or a window hides the thumb, the page is the one before, while every row read is one that
//! page had; two pages that look alike cannot be told apart so. A program that keeps something for a slot must allow for that when the bar is read again
//! (`read`, `page`).
//!
//! A description also covers the empty places below a short list, and one that cannot be seen to be empty looks like a row that does not read. So unread
//! rows at a page's end may be none: the page is the same while its rows can be as many as before (`length`). One whose text is in plain view is a row.

use std::collections::{BTreeMap, BTreeSet};
use std::fmt;

use types::protocol::State;
use types::{PlayerShop, PlayerShopRow};

use crate::shop_window::{ROWS, SCROLL_END, in_sight};

/// Where the list stands, as the bar shows it.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Page {
    Top,
    /// The bar's position between its ends.
    At(i64),
    Bottom,
}

/// As Python has the page: `top`, `bottom` or the position.
impl fmt::Display for Page {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Top => f.write_str("top"),
            Self::At(position) => write!(f, "{position}"),
            Self::Bottom => f.write_str("bottom"),
        }
    }
}

impl Page {
    /// The page that the bar shows; None when it does not read.
    pub fn shown(first_row_visible: Option<bool>, last_row_visible: Option<bool>, position: Option<i64>) -> Option<Self> {
        match (first_row_visible?, last_row_visible?, position) {
            (true, ..) => Some(Self::Top),
            (_, true, _) => Some(Self::Bottom),
            (.., position) => position.map(Self::At),
        }
    }
}

/// A slot as the picture shows it: its page, and the row there from 0.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Spot {
    pub page: Page,
    pub row: usize,
}

/// The page, from 0, whose thumb stands there in a list of this many; None when none does. `pages` is more than 1.
fn stands(position: i64, pages: i64) -> Option<i64> {
    let (position, last) = (position as f64, (pages - 1) as f64);
    let page = (position * last / SCROLL_END as f64).round_ties_even();
    ((page * SCROLL_END as f64 / last - position).abs() <= 1.0).then_some(page as i64)
}

/// The slot's number in the shop, from 1, and whether it is certain; None when the page is not known.
pub fn slot_of(spot: Option<Spot>, pages: Option<i64>) -> Option<(i64, bool)> {
    let Spot { page, row } = spot?;
    let (row, rows) = (row as i64 + 1, ROWS as i64);
    let known = pages.filter(|pages| *pages > 1);
    match page {
        Page::Top => Some((row, true)),
        Page::Bottom => Some((rows * (known.unwrap_or(2) - 1) + row, known.is_some())),
        Page::At(position) => Some((rows * stands(position, known?)? + row, true)),
    }
}

/// What stays the same in a row while it is in the shop: its count falls, and it can become sold.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
pub(crate) struct What {
    name: String,
    price: i64,
    per_bundle: i64,
}

impl What {
    pub(crate) fn of(row: &PlayerShopRow) -> Self {
        Self { name: row.name.clone(), price: row.price, per_bundle: row.per_bundle }
    }
}

/// How many there are of each of these rows.
pub(crate) fn counted<'a>(rows: impl Iterator<Item = &'a What>) -> BTreeMap<&'a What, usize> {
    let mut counts = BTreeMap::new();
    for row in rows {
        *counts.entry(row).or_insert(0) += 1;
    }
    counts
}

/// The rows that no other row of the page is like.
fn alone(rows: &BTreeMap<usize, What>) -> BTreeSet<&What> {
    counted(rows.values()).into_iter().filter(|(_, count)| *count == 1).map(|(row, _)| row).collect()
}

/// Follows the open player's shop, state by state.
#[derive(Debug, Clone, Default)]
pub struct ShopSlots {
    /// How often all was forgotten: what a program keeps by page is of another list when this has changed.
    pub number: i64,
    /// None while not known.
    pub pages: Option<i64>,
    /// The page in the last picture; None when not known.
    pub page: Option<Page>,
    /// Whether the bar was read in that picture.
    pub read: bool,
    /// How many of that picture's rows can be rows of the list: the others are empty places, by what the page showed before.
    pub length: usize,
    /// When the shop last taken in was read.
    seen: Option<f64>,
    seller: Option<String>,
    title: Option<String>,
    /// What each page showed.
    rows: BTreeMap<Page, BTreeMap<usize, What>>,
    /// And how many rows it had: the fewest and the most.
    counts: BTreeMap<Page, (usize, usize)>,
    /// Where the thumb stood between its ends.
    between: BTreeSet<i64>,
}

/// Python takes an empty text for none.
pub(crate) fn known(text: Option<&String>) -> Option<String> {
    text.filter(|text| !text.is_empty()).cloned()
}

/// Whether both are known and are not the same.
pub(crate) fn differ(one: &Option<String>, other: &Option<String>) -> bool {
    one.is_some() && other.is_some() && one != other
}

impl ShopSlots {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn forget(&mut self) {
        *self = Self { number: self.number + 1, seen: self.seen, ..Self::default() };
    }

    /// Takes in a state, each picture of the shop once. Without the shop in sight all is forgotten.
    pub fn follow(&mut self, state: &State) {
        let Some(shop) = in_sight(state) else {
            if self.seen.take().is_some() {
                self.forget();
            }
            return;
        };
        let looked = state.looked_at("player_shop");
        if looked != self.seen {
            self.seen = looked;
            self.take(&shop);
        }
    }

    /// Takes in one value of a player's shop.
    pub fn take(&mut self, value: &PlayerShop) {
        let (seller, title) = (known(value.seller.as_ref()), known(value.title.as_ref()));
        if differ(&self.seller, &seller) || differ(&self.title, &title) {
            self.forget();
        }
        let read: BTreeMap<usize, What> = value.rows.iter().enumerate().filter_map(|(k, row)| Some((k, What::of(row.as_ref()?)))).collect();
        let text = value.text_in_view.iter().rposition(|plain| *plain);
        let fewest = read.keys().next_back().copied().max(text).map_or(0, |last| last + 1);
        let most = value.rows.len();
        let bar = Page::shown(value.first_row_visible, value.last_row_visible, value.scroll_position);
        let page = if let Some(page) = bar {
            if !self.alike(page, &read, fewest, most) || self.another(page, &read, most - read.len()) {
                let (seller, title) = (self.seller.take(), self.title.take());
                self.forget();
                (self.seller, self.title) = (seller, title);
            }
            let (few, many) = self.counts.get(&page).copied().unwrap_or((fewest, most));
            self.counts.insert(page, (few.max(fewest), many.min(most)));
            self.rows.entry(page).or_default().extend(read);
            let whole = value.first_row_visible == Some(true) && value.last_row_visible == Some(true);
            if whole {
                self.between.clear();
            } else if let Page::At(position) = page {
                self.between.insert(position);
            }
            self.pages = if whole { Some(1) } else { self.count() };
            Some(page)
        } else {
            let had = |page: &Page| self.rows.get(page).is_some_and(|rows| read.keys().all(|k| rows.contains_key(k)));
            self.page.filter(|page| !read.is_empty() && had(page) && self.alike(*page, &read, fewest, most))
        };
        (self.page, self.read) = (page, bar.is_some());
        self.length = page.and_then(|page| self.counts.get(&page)).map_or(most, |(_, many)| most.min(*many));
        (self.seller, self.title) = (seller.or(self.seller.take()), title.or(self.title.take()));
    }

    /// Whether this can be the page as it was: the same rows where both were read, and as many as it can have.
    fn alike(&self, page: Page, read: &BTreeMap<usize, What>, fewest: usize, most: usize) -> bool {
        let (few, many) = self.counts.get(&page).copied().unwrap_or((fewest, most));
        let before = self.rows.get(&page);
        few <= most && fewest <= many && read.iter().all(|(k, row)| before.and_then(|rows| rows.get(k)).is_none_or(|old| old == row))
    }

    /// Whether the list has another length now: the bar stands where no page of the list known stands, or a page not seen before has mostly the rows of
    /// another one, since the bar moved and not the page. Only rows that are the only one of their kind on their page say that: a shop can be full of
    /// alike ones. And most rows of that other page must be there too, or be among the `unread` ones: a last page with one row, like one of a full page,
    /// is a page of its own.
    fn another(&self, page: Page, read: &BTreeMap<usize, What>, unread: usize) -> bool {
        if let (Page::At(position), Some(pages)) = (page, self.pages)
            && (pages < 3 || stands(position, pages).is_none())
        {
            return true;
        }
        let (own, now) = (alone(read), counted(read.values()));
        let mostly_there = |rows: &BTreeMap<usize, What>| {
            let common: usize = counted(rows.values()).into_iter().map(|(row, count)| count.min(now.get(row).copied().unwrap_or(0))).sum();
            2 * own.intersection(&alone(rows)).count() > own.len() && 2 * (common + unread) > rows.len()
        };
        !self.rows.contains_key(&page) && self.rows.values().any(mostly_there)
    }

    /// The fewest pages that have one at every place seen between the ends.
    fn count(&self) -> Option<i64> {
        if self.between.is_empty() {
            return None;
        }
        // Python asks whether the page is true, and page 0 is not: a thumb at the very top that is said to be between the ends fits no count.
        let fits = |position: &i64, pages: i64| stands(*position, pages).is_some_and(|page| page != 0);
        (3..SCROLL_END).find(|pages| self.between.iter().all(|position| fits(position, *pages)))
    }

    /// The slot of a row of the last picture, from 0; None while the page is not known.
    pub fn spot(&self, row: usize) -> Option<Spot> {
        self.page.map(|page| Spot { page, row })
    }

    /// The page to show: `page 2 of 3`, `page 2? of 2?` for a last page while a longer list is possible, `page 1 of ?`, `page unknown`.
    pub fn page_text(&self) -> String {
        let Some((slot, certain)) = slot_of(self.spot(0), self.pages) else { return "page unknown".to_owned() };
        let page = (slot - 1) / ROWS as i64 + 1;
        let pages = match self.pages {
            Some(pages) => pages.to_string(),
            None if self.page == Some(Page::Bottom) => format!("{page}?"),
            None => "?".to_owned(),
        };
        format!("page {page}{} of {pages}", if certain { "" } else { "?" })
    }

    /// The number to show for a row of the last picture: `7`, `7?` when it is only likely, `?+1` when the page is not known.
    pub fn text(&self, row: usize) -> String {
        match slot_of(self.spot(row), self.pages) {
            None => format!("?+{}", row + 1),
            Some((slot, certain)) => format!("{slot}{}", if certain { "" } else { "?" }),
        }
    }
}
