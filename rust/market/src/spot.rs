//! Where a row stands in a player's shop. For now a copy of what the package `helpers` will have (`leafpeek/helpers/shop_slots.py`).

use std::fmt;

/// The rows in sight, and where the scroll bar's thumb stands at the bottom.
pub const ROWS: usize = 6;
pub const SCROLL_END: i64 = 186;

/// A page of the list, by where the scroll bar stands. They are ordered as in the list.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Page {
    Top,
    At(i64),
    Bottom,
}

impl fmt::Display for Page {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Top => to.write_str("top"),
            Self::At(position) => write!(to, "{position}"),
            Self::Bottom => to.write_str("bottom"),
        }
    }
}

/// A slot as the picture shows it: its page, and the row there from 0.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Spot {
    pub page: Page,
    pub row: usize,
}

/// The page, from 0, whose thumb stands there in a list of this many; None when none does.
fn stands(position: i64, pages: i64) -> Option<i64> {
    let last = (pages - 1) as f64;
    let page = (position as f64 * last / SCROLL_END as f64).round_ties_even();
    ((page * SCROLL_END as f64 / last - position as f64).abs() <= 1.0).then_some(page as i64)
}

/// The slot's number in the shop, from 1, and whether it is certain; None when the page is not known.
pub fn slot_of(spot: Option<Spot>, pages: Option<i64>) -> Option<(i64, bool)> {
    let Spot { page, row } = spot?;
    let (rows, row) = (ROWS as i64, row as i64 + 1);
    let known = pages.filter(|pages| *pages > 1);
    match page {
        Page::Top => Some((row, true)),
        Page::Bottom => Some((rows * (known.unwrap_or(2) - 1) + row, known.is_some())),
        Page::At(position) => Some((rows * stands(position, known?)? + row, true)),
    }
}
