//! Which pieces of an item one shop has sold, each once, however many of its visits saw it (`sales`). The store asks it, for the web page and for
//! market prices alike. Nothing here knows the database, and nothing draws. Follows `sold.py`.
//!
//! The rule: the fewest sales that explain all that was seen. Two things tell of one. A visit that shows more sold rows of one price and bundle than
//! are known saw a sale, whether or not anybody hovered it. And a check is one piece in every visit that has it: it sold after it was last seen for
//! sale, and by the first visit that saw it sold.

use std::cmp::Reverse;
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet};

use crate::field::Exact;
use crate::ordered::Ordered;

/// The rows of a full page, as `checks.PAGE`.
const PAGE: i64 = 6;

/// A price and its bundle: an item's sold rows alike in both are only counted.
pub type Priced = (i64, i64);

/// What makes a check one piece in all visits of a shop.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Piece {
    pub priced: Priced,
    /// As the database holds them.
    pub stats: String,
    /// The slots left.
    pub left: i64,
    /// When it was read.
    pub read: Exact,
}

impl Piece {
    /// Whether two are alike in all but the time of reading.
    fn alike(&self, other: &Self) -> bool {
        self.priced == other.priced && self.looks(other)
    }

    fn looks(&self, other: &Self) -> bool {
        self.stats == other.stats && self.left == other.left
    }
}

/// How a check stands in one visit.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Stands {
    pub sold: bool,
    pub ended: bool,
}

/// What one visit saw of the item, and how much of the shop's list.
#[derive(Debug, Clone, PartialEq)]
pub struct Seen {
    /// How many sold rows.
    pub sold: Ordered<Priced, i64>,
    pub checks: Ordered<Piece, Stands>,
    /// The last slot in sight; 0 in a visit from before slots were stored.
    pub last: i64,
    /// How many slots were read.
    pub read: i64,
    /// Whether every slot's number is certain.
    pub certain: bool,
    /// The item's rows whose slot is certain, and whether each was sold.
    pub slots: BTreeMap<i64, (Priced, bool)>,
    /// The slot of each check, where it is certain.
    pub places: HashMap<Piece, i64>,
}

impl Default for Seen {
    fn default() -> Self {
        Self { sold: Ordered::default(), checks: Ordered::default(), last: 0, read: 0, certain: true, slots: BTreeMap::new(), places: HashMap::new() }
    }
}

impl Seen {
    /// It read every slot in sight, and there was one.
    fn all_read(&self) -> bool {
        0 < self.last && self.last == self.read
    }
}

/// A piece was sold after the first of these visits, and by the second. -1 is before all of them.
type Between = (i64, i64);

/// The visits that have a piece, and whether it was sold in each.
type Rows = Vec<(i64, bool)>;

/// Whether the visits before or after each one say that the shop had three pages or more then: the nearest that tells showed a certain slot past the
/// first page. In a shop of two pages none is, since its last page is never certain (`7?`). Follows `_long`.
fn long(visits: &[Seen]) -> Vec<bool> {
    let mut found = vec![false; visits.len()];
    let go = |order: &mut dyn Iterator<Item = (&Seen, &mut bool)>| {
        let mut three = false;
        for (seen, long) in order {
            *long |= three;
            if seen.certain && (seen.last > PAGE || (seen.all_read() && seen.last < PAGE)) {
                three = seen.last > PAGE;
            }
        }
    };
    go(&mut visits.iter().zip(found.iter_mut()));
    go(&mut visits.iter().zip(found.iter_mut()).rev());
    found
}

/// Whether each visit shows that sold rows it does not have were cleared: it read its whole list, to a last page that is certain and not full, or as
/// far down as any visit before it, since rows only ever move up. A last page that is not certain counts as the second, unless the shop had more.
/// Follows `_whole`.
fn whole(visits: &[Seen]) -> Vec<bool> {
    // The pages of the longest list that the rows known were seen in. A visit that says nothing of its slots can have had any number.
    let mut deepest = 0;
    let mut found = Vec::with_capacity(visits.len());
    for (seen, three) in visits.iter().zip(long(visits)) {
        let pages = (seen.last + PAGE - 1).div_euclid(PAGE);
        let whole = seen.all_read() && (seen.certain || !three) && (pages >= deepest || (seen.certain && seen.last.rem_euclid(PAGE) > 0));
        deepest = if whole { pages } else { deepest.max(if seen.last != 0 || seen.sold.is_empty() { pages } else { i64::MAX }) };
        found.push(whole);
    }
    found
}

/// What stands in a slot, as far as a visit tells.
#[derive(Debug, Clone, Copy, PartialEq)]
enum There {
    Item(Priced, bool),
    SomethingElse,
}

/// Whether the item's rows stand in the slots they had then, as far as both visits tell: a piece can have sold since, and rows can have been put up
/// after the last one. Follows `_in_place`.
fn in_place(then: &Seen, now: &Seen) -> bool {
    let shows = |seen: &Seen, slot: i64, is_now: bool| {
        if let Some(&(priced, sold)) = seen.slots.get(&slot) {
            return Some(There::Item(priced, sold));
        }
        let read = seen.last == seen.read && (seen.certain || slot <= PAGE);
        (read && (slot <= seen.last || (is_now && seen.certain && seen.last.rem_euclid(PAGE) > 0))).then_some(There::SomethingElse)
    };
    let slots: BTreeSet<i64> = then.slots.keys().chain(now.slots.keys()).copied().collect();
    slots.into_iter().all(|slot| match (shows(then, slot, false), shows(now, slot, true)) {
        (Some(old), Some(new)) => old == new || matches!((old, new), (There::Item(was, _), There::Item(is, true)) if was == is),
        _ => true,
    })
}

/// When each checked piece was sold. Where the check's slot is certain, the visits before it say more: that slot shows the piece as long as the rows
/// stand where they stood.
///
/// A check that ended is no sale: the piece went, or another hover in its slot read something else. A row that was sold already when it was hovered is
/// a piece seen before where an earlier visit has a sold one with the same stats and slots left. Follows `_between`.
fn between(visits: &[Seen]) -> Ordered<Piece, Between> {
    let mut seen: Ordered<Piece, Rows> = Ordered::default();
    let mut ended = HashSet::new();
    for (number, visit) in (0_i64..).zip(visits) {
        for (piece, stands) in visit.checks.iter() {
            seen.or_default(piece.clone()).push((number, stands.sold));
            if stands.ended {
                ended.insert(piece);
            }
        }
    }
    let first: Vec<(&Piece, &Rows, i64)> =
        seen.iter().filter(|(piece, _)| !ended.contains(piece)).filter_map(|(piece, rows)| Some((piece, rows, rows.iter().find(|(_, sold)| *sold)?.0))).collect();
    let mut found = Ordered::default();
    for &(piece, rows, by) in &first {
        let earliest = first.iter().filter(|(other, ..)| other.alike(piece)).map(|&(.., number)| number).min();
        if rows.first().is_some_and(|(_, sold)| *sold) && earliest.is_some_and(|earliest| earliest < by) {
            continue;
        }
        let after = rows.iter().filter(|&&(at, sold)| at < by && !sold).map(|&(at, _)| at).max().unwrap_or(-1);
        found.insert(piece.clone(), followed_back(visits, piece, (after, by)));
    }
    found
}

/// Goes back from the visit that has the piece as sold, as long as its slot shows it. Follows the inner loop of `_between`.
fn followed_back(visits: &[Seen], piece: &Piece, (mut after, mut by): Between) -> Between {
    let visit = |number: i64| usize::try_from(number).ok().and_then(|number| visits.get(number));
    let Some((here, &slot)) = visit(by).and_then(|here| Some((here, here.places.get(piece)?))) else { return (after, by) };
    for number in ((after + 1)..by).rev() {
        let Some(then) = visit(number) else { break };
        let other = then.places.iter().any(|(one, &at)| at == slot && !one.looks(piece) && then.checks.get(one).is_some_and(|stands| !stands.ended));
        if other || !in_place(then, here) {
            break; // a hover there read something else: another piece
        }
        match then.slots.get(&slot) {
            Some((_, false)) => {
                after = number;
                break;
            }
            Some((_, true)) => by = number,
            None => {}
        }
    }
    (after, by)
}

/// Which sale is which piece's: the newest that it can be. The pieces last seen for sale choose first, since the fewest are left to them; so as many
/// pieces as can be get one. Follows `_taken`.
fn taken<'a>(pieces: &'a Ordered<Piece, Between>, dates: &[i64]) -> Vec<(&'a Piece, i64)> {
    let (mut left, mut found) = (dates.to_vec(), Vec::new());
    let mut order: Vec<(&Piece, Between)> = pieces.iter().map(|(piece, &between)| (piece, between)).collect();
    order.sort_by_key(|(piece, (after, by))| (Reverse(*after), *by, piece.read));
    for (piece, (after, by)) in order {
        let newest = left.iter().enumerate().filter(|&(_, &at)| after < at && at <= by).max_by_key(|&(_, &at)| at).map(|(place, &at)| (place, at));
        if let Some((place, when)) = newest {
            left.remove(place);
            found.push((piece, when));
        }
    }
    found
}

/// A sale, or several alike ones without a check that one visit saw sold together.
#[derive(Debug, Clone, PartialEq)]
pub struct SoldTogether {
    /// The place of the visit that first saw it sold.
    pub visit: usize,
    pub priced: Priced,
    pub piece: Option<Piece>,
    pub rows: i64,
}

/// Each piece sold in one shop, from all its visits, the oldest first. Those without a check that one visit saw sold together are one entry.
/// Follows `sales`.
pub fn sales(visits: &[Seen]) -> Vec<SoldTogether> {
    let between = between(visits);
    let mut known: BTreeMap<Priced, i64> = BTreeMap::new(); // the sold rows that can still stand in the shop
    let mut dates: BTreeMap<Priced, Vec<i64>> = BTreeMap::new(); // the visit that saw each sale
    let mut pieces: BTreeMap<Priced, Ordered<Piece, Between>> = BTreeMap::new();
    for ((number, seen), whole) in (0_i64..).zip(visits).zip(whole(visits)) {
        let mut new = BTreeSet::new();
        for (piece, &its) in between.iter().filter(|(_, (_, by))| *by == number) {
            pieces.entry(piece.priced).or_default().insert(piece.clone(), its);
            new.insert(piece.priced);
        }
        let mut every: BTreeSet<Priced> = seen.sold.keys().copied().chain(new.iter().copied()).collect();
        if whole {
            every.extend(known.keys());
        }
        for priced in every {
            let (now, before) = (seen.sold.get(&priced).copied().unwrap_or(0), known.get(&priced).copied().unwrap_or(0));
            let dates = dates.entry(priced).or_default();
            dates.extend((before..now).map(|_| number));
            // A piece that is none of the sales known is one more, though so many rows were not in sight at once: no later visit counts it again
            let more = match pieces.get(&priced) {
                Some(its) if new.contains(&priced) => its.len() - taken(its, dates).len(),
                _ => 0,
            };
            dates.extend(std::iter::repeat_n(number, more));
            known.insert(priced, if whole { now } else { now.max(before) + more as i64 });
        }
    }
    let (mut found, none) = (Vec::new(), Ordered::default());
    for (priced, seen_sold) in &dates {
        let taken = taken(pieces.get(priced).unwrap_or(&none), seen_sold);
        let mut alone: BTreeMap<i64, i64> = BTreeMap::new();
        for &number in seen_sold {
            *alone.entry(number).or_default() += 1;
        }
        for &(piece, number) in &taken {
            *alone.entry(number).or_default() -= 1;
            found.push((number, *priced, Some(piece.clone()), 1));
        }
        found.extend(alone.into_iter().filter(|(_, rows)| *rows > 0).map(|(number, rows)| (number, *priced, None, rows)));
    }
    found.sort_by_key(|(number, priced, piece, _)| (*number, *priced, piece.is_none(), piece.as_ref().map(|piece| piece.read)));
    found.into_iter().filter_map(|(number, priced, piece, rows)| Some(SoldTogether { visit: usize::try_from(number).ok()?, priced, piece, rows })).collect()
}
