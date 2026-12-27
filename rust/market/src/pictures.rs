//! The own shop's list as pictures show it, place by place, and how two pictures of it differ. Follows the functions on pictures in
//! `leafpeek/plugins/market_analyzer/visits.py`, whose beginning tells the rules.

use crate::rows::{Look, Row};
use crate::slot_sales::Kind;
use crate::spot::ROWS;

/// The rows of one picture place by place, None where a place is not read.
pub type Picture = Vec<Option<Row>>;

/// In a picture's place: known to be empty, past the last row of a list in sight whole. No row that was read is like it, since each has a price.
pub fn past_end() -> Row {
    Row { name: String::new(), id: None, category: String::new(), price: 0, per_bundle: 1, count: 0, sold: false }
}

pub fn is_past_end(row: &Row) -> bool {
    row.price == 0
}

/// The places of a picture that shows the list's first row. When it shows the last one too, the list is in sight whole, and the places after its rows were read
/// as empty. Otherwise nothing is said of them.
pub fn places_of(look: &Look) -> Picture {
    let mut picture = look.rows.clone();
    if look.last_row_visible == Some(true) && picture.len() < ROWS {
        picture.resize(ROWS, Some(past_end()));
    }
    picture
}

/// How a picture at the top of a list differs from the last.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Change {
    Same,
    /// Every place the same item at the same price and bundle, and as many places, but a count or sold mark differs.
    InPlace,
    /// Another item, price or bundle at a place, or another number of places.
    Otherwise,
}

/// How a picture showing the list's first row differs from an earlier one, over the places read in both. Nothing before is the same, and a row put in at an
/// empty place past the end changes nothing that was there.
pub fn change(before: Option<&Picture>, now: &Picture) -> Change {
    let Some(before) = before else { return Change::Same };
    if before.len() != now.len() {
        return Change::Otherwise;
    }
    let mut found = Change::Same;
    for (old, new) in before.iter().zip(now) {
        let (Some(old), Some(new)) = (old, new) else { continue };
        if is_past_end(old) {
            continue;
        }
        if !old.same_kind(new) {
            return Change::Otherwise;
        }
        if !old.shows_as(new) {
            found = Change::InPlace;
        }
    }
    found
}

/// Whether two places do not contradict: nothing was read in the first, or both show the same.
fn unread_or_same(old: Option<&Row>, new: &Row) -> bool {
    old.is_none_or(|old| old.shows_as(new))
}

/// Whether rows taken out of the list, with the rows below them moved up, explain every place that shows something else than before. A place not read, then or
/// now, rules nothing out. A change is explained only by a row known to have been below, or, in the last places in view, by a row from below the view: one of an
/// item, price and bundle of which the visit saw `several` rows.
pub fn rows_moved_up(before: &Picture, now: &Picture, several: &[Kind]) -> bool {
    let length = before.len();
    let was = |at: usize| before.get(at).and_then(Option::as_ref);
    let explained = |at: usize, first: usize, gone: usize| {
        let Some(new) = now.get(at).and_then(Option::as_ref) else { return true };
        let old = was(at);
        if at >= first && at + gone >= length {
            // What came here was below the view
            return unread_or_same(old, new) || old.is_some_and(|old| several.contains(&old.kind()));
        }
        match if at < first { old } else { was(at + gone) } {
            Some(was) => was.shows_as(new),
            None => unread_or_same(old, new),
        }
    };
    // At the last place, one row gone
    (0..length).any(|first| (1..(length - first).max(2)).any(|gone| (0..length).all(|at| explained(at, first, gone))))
}

/// Whether a picture at the top reads anything the top view does not hold: a place showing other than the view, a place the view has never taken, or another
/// number of places. A place it does not read is no news.
pub fn news(top: Option<&Picture>, now: &Picture) -> bool {
    let Some(top) = top.filter(|top| top.len() == now.len()) else { return true };
    top.iter().zip(now).any(|(old, new)| new.as_ref().is_some_and(|new| old.as_ref().is_none_or(|old| !old.shows_as(new))))
}

/// The top view as two pictures in a row at the top, `held` and then `now`, leave it, or None when they do not agree.
///
/// A place read in both takes that reading, and the two must show the same there. A place read in only one keeps what the view holds; but if the view holds a row
/// there and that one picture shows otherwise, the change is not confirmed (None), since a change must be read in both. So a change seen in one picture with
/// another place covered, and another change seen in the next with the first place covered, is not one change seen twice; and a place never read before takes its
/// first reading only when two pictures in a row show it. With no view, or another number of places than it, no place is known: only places read in both are
/// taken.
pub fn confirmed(top: Option<&Picture>, held: &Picture, now: &Picture) -> Option<Picture> {
    if held.len() != now.len() {
        return None;
    }
    let top = top.filter(|top| top.len() == now.len());
    let mut view = Picture::new();
    for (i, (old, new)) in held.iter().zip(now).enumerate() {
        let before = top.and_then(|top| top.get(i)).and_then(Option::as_ref);
        match (old, new) {
            (Some(old), Some(new)) if !old.shows_as(new) => return None,
            (Some(_), Some(new)) => view.push(Some(new.clone())),
            (one, other) => {
                if let (Some(read), Some(before)) = (one.as_ref().or(other.as_ref()), before)
                    && !read.shows_as(before)
                {
                    return None;
                }
                view.push(before.cloned());
            }
        }
    }
    Some(view)
}

/// The picture, with what `other` reads at the places that it does not. Both have as many places.
pub fn filled(picture: &Picture, other: &Picture) -> Picture {
    picture.iter().zip(other).map(|(new, old)| new.clone().or_else(|| old.clone())).collect()
}

/// Rows read and not confirmed yet, place by place, each with the time since when it was read so. Two that are put together have as many places.
#[derive(Debug, Clone, PartialEq)]
pub struct Waiting {
    pub rows: Picture,
    pub since: Vec<f64>,
}

impl Waiting {
    pub fn new(picture: &Picture, now: f64) -> Self {
        Self { rows: picture.clone(), since: vec![now; picture.len()] }
    }

    /// With what `older` reads at the places that this one does not. A row that both read alike is as old as in `older`.
    pub fn over(self, older: Option<&Self>) -> Self {
        let Some(older) = older else { return self };
        let since = self.rows.iter().zip(&self.since).zip(older.rows.iter().zip(&older.since)).map(|((new, since), (old, before))| {
            let keep = new.as_ref().is_none_or(|new| old.as_ref().is_some_and(|old| old.shows_as(new)));
            if keep { *before } else { *since }
        });
        Self { since: since.collect(), rows: filled(&self.rows, &older.rows) }
    }

    /// Only what lies at the places that the picture reads.
    pub fn at(&self, picture: &Picture) -> Self {
        let rows = self.rows.iter().zip(picture).map(|(row, new)| new.as_ref().and(row.clone())).collect();
        Self { rows, since: self.since.clone() }
    }

    /// Only what lies at the places that the picture does not read, or None when that is no news for the view.
    pub fn without(&self, picture: &Picture, top: Option<&Picture>) -> Option<Self> {
        let rest: Picture = self.rows.iter().zip(picture).map(|(row, new)| if new.is_none() { row.clone() } else { None }).collect();
        (rest.iter().any(Option::is_some) && news(top, &rest)).then(|| Self { rows: rest, since: self.since.clone() })
    }

    /// When the first of the changes between two views was read: of the rows that the old one knew, or of all when their number is another.
    pub fn began(&self, top: &Picture, view: &Picture) -> f64 {
        let first = |times: &mut dyn Iterator<Item = f64>| times.reduce(f64::min);
        let differs = |old: &Option<Row>, new: &Option<Row>| matches!((old, new), (Some(old), Some(new)) if !is_past_end(old) && !old.shows_as(new));
        let mut changed = top.iter().zip(view).zip(&self.since).filter(|((old, new), _)| differs(old, new)).map(|(_, since)| *since);
        let found = if top.len() == view.len() { first(&mut changed) } else { None };
        found.or_else(|| first(&mut self.since.iter().copied())).unwrap_or(0.0)
    }
}
