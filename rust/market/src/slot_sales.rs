//! What surely sold between two sights of a player's shop, by the places of its rows (`sold_between`). Nothing here knows the database, and nothing draws.
//! Follows `leafpeek/plugins/market_analyzer/slot_sales.py`.
//!
//! A list changes in three ways: a row is sold from, a row is taken out and those below it move up, and a row is put up at the end. Every way in which the
//! first list can have become the second is tried, and of an item only the least counts that any of them sells. So a sale is never counted that something
//! seen can explain otherwise. A row that did not read, a page that was not in sight and an end that was not seen can be anything.
//!
//! What a sight cannot tell: a shop set up anew with the same rows in the same order and fewer in stock looks sold from.

use std::collections::{BTreeMap, BTreeSet};

/// The rows of a full page.
pub const PAGE: usize = 6;
/// A themed shop has 18 places, a plain one 12.
const MOST_PAGES: usize = 3;
/// A stored slot with a higher number is damaged: it counts as one that was not in sight, and so do more pages than these fill as a number that is not
/// known. Lists as long as the numbers say are made here and in `later`, so one damaged number could take all the memory there is and end LeafPeek. No shop
/// comes near it.
pub const MOST_SLOTS: i64 = 60;
/// The same for how many alike rows one record can have. A damaged record that says more has none.
pub const MOST_ROWS: i64 = 1000;
/// Ways with so many rows more taken out than the fewest needed count too: taking out one is ordinary. With 2, fewer true sales were found.
const MORE_OUT: usize = 1;

/// Whether a slot, by its stored number, can be one of a shop.
pub fn can_be_slot(number: i64) -> bool {
    (1..=MOST_SLOTS).contains(&number)
}

/// How many pages a shop had by what is stored, where a shop can have as many.
pub fn stored_pages(pages: Option<i64>) -> Option<i64> {
    pages.filter(|pages| (0..=MOST_SLOTS / PAGE as i64).contains(pages))
}

/// Whether a record can have so many alike rows.
pub fn can_be_rows(times: i64) -> bool {
    (0..=MOST_ROWS).contains(&times)
}

/// An item, its price and its bundle: rows alike in these are not told apart.
pub type Kind = (String, i64, i64);

/// What a place of the list showed.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Place {
    pub kind: Kind,
    /// None: not known.
    pub count: Option<i64>,
    pub sold: bool,
    /// A stack of throwing stars, which sells whole: another count is another stack, and one of it is one item.
    pub whole: bool,
}

impl Place {
    /// What was sold where all of it went, in bundles: a stack that sells whole is one, and so is one of which nobody knows the count.
    fn all(&self) -> i64 {
        match self.count {
            Some(count) if count != 0 && !self.whole => count,
            _ => 1,
        }
    }
}

/// What a visit knows of the list.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Sight {
    /// Its places by number, from 1, None where one was in sight and did not read. Those of a last page whose number is not certain are numbered as if the
    /// shop had two pages, as `Checks::slots` has them, and `pages` is None then.
    pub places: BTreeMap<i64, Option<Place>>,
    pub pages: Option<i64>,
}

impl Sight {
    /// How many pages the shop had, where that is known. A damaged record can say 0, which says nothing.
    fn known_pages(&self) -> Option<usize> {
        self.pages.and_then(|pages| usize::try_from(pages).ok()).filter(|pages| *pages != 0)
    }

    fn kinds(&self) -> BTreeSet<&Kind> {
        self.places.values().flatten().map(|place| &place.kind).collect()
    }
}

type List<'a> = Vec<Option<&'a Place>>;

/// Every list that this can be a sight of, None for a row that nobody knows. `most`: the pages it can have, where the sight does not say.
fn lists(sight: &Sight, most: usize) -> Vec<List<'_>> {
    let known = sight.known_pages();
    let place = |number: usize| sight.places.get(&i64::try_from(number).ok()?).and_then(Option::as_ref);
    let seen_as = PAGE * (known.unwrap_or(2) - 1); // where the last page's numbers begin in the sight
    let numbers = sight.places.iter().filter_map(|(number, place)| Some((usize::try_from(*number).ok()?.checked_sub(seen_as)?, place.is_some())));
    let last: Vec<(usize, bool)> = numbers.filter(|(k, _)| *k > 0).collect();
    let read = last.iter().filter(|(_, read)| *read).map(|(k, _)| *k).max().unwrap_or(0);
    // What does not read after the last row that did can be a row or an empty place that something covers
    let rows = match last.iter().map(|(k, _)| *k).max() {
        Some(end) => read.max(1)..=end,
        None => 1..=PAGE,
    };
    let mut found = Vec::new();
    for pages in known.map_or(2..=most, |pages| pages..=pages) {
        for rows in rows.clone() {
            let before = if known.is_some() { PAGE * (pages - 1) } else { PAGE };
            let mut list: List = (1..=before).map(place).collect();
            if known.is_none() {
                list.extend(std::iter::repeat_n(None, PAGE * (pages - 2)));
            }
            list.extend((1..=rows).map(|k| place(seen_as + k)));
            found.push(list);
        }
    }
    found
}

/// The least that was sold when the one became the other, in bundles, or None when it is another row. `either`: the second sight can also be the older one of
/// the two at some places, which says of these that nothing was sold after the first.
fn least(old: Option<&Place>, new: Option<&Place>, either: bool) -> Option<i64> {
    let (Some(old), Some(new)) = (old, new) else { return Some(0) };
    let otherwise = either.then_some(0);
    if old.kind != new.kind {
        return None;
    }
    if old.sold && !new.sold {
        return otherwise;
    }
    if new.sold {
        return Some(if old.sold { 0 } else { old.all() });
    }
    let (Some(before), Some(now)) = (old.count, new.count) else { return Some(0) };
    if old.whole {
        return (before == now).then_some(0);
    }
    if now <= before { Some(before - now) } else { otherwise }
}

/// The most that can have been sold of a place of the first sight, where `least` says that it can be the same row. A place that the first sight does not know
/// counts nothing: no later sight finds a sale there against it.
fn most(old: Option<&Place>, new: Option<&Place>) -> i64 {
    let Some(old) = old.filter(|old| !old.sold) else { return 0 };
    match (old.count, new.filter(|new| !new.sold).and_then(|new| new.count)) {
        (Some(before), Some(now)) => {
            if old.whole {
                0
            } else {
                (before - now).max(0)
            }
        }
        _ => old.all(),
    }
}

/// The least and the most that was sold of a kind when `now` is `then` without some of its rows, or None when it is not. Follows `_sold`.
fn sold(then: &List, now: &List, kind: Option<&Kind>, either: bool) -> Option<(i64, i64)> {
    let out = then.len().checked_sub(now.len())?;
    // After so many rows of `then`, by how many of them were taken out
    let mut best: Vec<Option<(i64, i64)>> = vec![None; out + 1];
    *best.first_mut()? = Some((0, 0));
    for (i, old) in then.iter().enumerate() {
        let its = old.is_some_and(|old| Some(&old.kind) == kind);
        for gone in (0..=out.min(i + 1)).rev() {
            let taken_out = gone.checked_sub(1).and_then(|before| *best.get(before)?);
            let stays = best.get(gone).copied().flatten().and_then(|(fewest, greatest)| {
                let new = *now.get(i.checked_sub(gone)?)?;
                let sold = least(*old, new, either)?;
                Some(if its { (fewest + sold, greatest + most(*old, new)) } else { (fewest, greatest) })
            });
            if let Some(place) = best.get_mut(gone) {
                *place = match (taken_out, stays) {
                    (Some(one), Some(other)) => Some((one.0.min(other.0), one.1.max(other.1))),
                    (one, other) => one.or(other),
                };
            }
        }
    }
    best.last().copied().flatten()
}

/// The pairs of lists of which the second can have come from the first.
fn ways<'a>(then: &'a Sight, now: &'a Sight, either: bool) -> Vec<(List<'a>, List<'a>)> {
    let pages = match then.known_pages().max(now.known_pages()) {
        Some(pages) => pages.max(2),
        None => MOST_PAGES,
    };
    let (olds, news) = (lists(then, pages), lists(now, pages));
    let mut pairs: Vec<(&List, &List)> = olds.iter().flat_map(|old| news.iter().map(move |new| (old, new))).collect();
    pairs.sort_by_key(|(old, new)| old.len().abs_diff(new.len()));
    let mut found = Vec::new();
    let mut fewest = None;
    for (old, new) in &pairs {
        let Some(out) = old.len().checked_sub(new.len()) else { continue };
        if fewest.is_some_and(|fewest| out > fewest + MORE_OUT) {
            break;
        }
        if sold(old, new, None, either).is_some() {
            fewest = fewest.or(Some(out));
            found.push(((*old).clone(), (*new).clone()));
        }
    }
    if !found.is_empty() {
        return found;
    }
    // Else rows were put up. The list then grew at its end; where rows were taken out too, the shop was set up anew, and nothing says what sold
    let grown = pairs.iter().filter(|(old, new)| new.len() > old.len()).map(|(old, new)| ((*old).clone(), new.iter().take(old.len()).copied().collect::<List>()));
    grown.filter(|(old, new)| sold(old, new, None, either).is_some()).collect()
}

/// What surely sold of each item, price and bundle from the last sight of a shop to this one, in bundles, or in stacks of what sells whole.
pub fn sold_between(then: &Sight, now: &Sight) -> BTreeMap<Kind, i64> {
    let kinds: Vec<&Kind> = then.kinds().intersection(&now.kinds()).copied().collect();
    if kinds.is_empty() || then == now {
        return BTreeMap::new();
    }
    let ways = ways(then, now, false);
    let least = |kind: &Kind| ways.iter().filter_map(|(old, new)| sold(old, new, Some(kind), false)).map(|(least, _)| least).min();
    kinds.into_iter().filter_map(|kind| Some((kind.clone(), least(kind).filter(|sold| *sold > 0)?))).collect()
}

/// The most that can have been sold of each kind after `then`, at the places that it knows, until `beside`: another LeafPeek's sight of the same shop, which
/// can be the older one at some places. None when the one list cannot have become the other, so that nobody can tell.
pub fn most_sold(then: &Sight, beside: &Sight) -> Option<BTreeMap<Kind, i64>> {
    let kinds = then.kinds();
    if kinds.is_empty() || then == beside {
        return Some(BTreeMap::new());
    }
    let ways = ways(then, beside, true);
    if ways.is_empty() {
        return None;
    }
    let most = |kind: &Kind| ways.iter().filter_map(|(old, new)| sold(old, new, Some(kind), true)).map(|(_, most)| most).max();
    Some(kinds.into_iter().filter_map(|kind| Some((kind.clone(), most(kind).filter(|sold| *sold > 0)?))).collect())
}
