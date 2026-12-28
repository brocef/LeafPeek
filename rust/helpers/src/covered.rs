//! Remembering the parts of a list that the mouse covers, such as a shop's rows or the inventory's slots. Follows `leafpeek/helpers/covered.py`.
//!
//! A reader gives a covered row as None: it never guesses. A program that wants to keep showing the row keeps its own memory of the earlier pictures, and
//! this module says when a covered place may take what was remembered there: only while everything read shows that the list has not moved.
//!
//! The rule, for a list read now (the picture) against the memory of the last one:
//!
//! - (a) every field of the key (what says where the list is, such as the scroll bar's position) that is known both now and in the memory is the same; a
//!   field that is None on either side is unknown, not different, unless the caller asks (`unknown_differs`) that it be taken as a change;
//! - (b) the list has the same number of places;
//! - (c) at least one place is read both now and in the memory;
//! - (d) every place read both now and in the memory holds the same entry, by the caller's `same`;
//! - (e) at no other shift do the places read match the memory, counting only shifts that compare at least one pair of places read both times.
//!
//! **The weak case.** When the scroll bar is unread, the rows alone decide, and a list that scrolled so that the rows read happen to match in place is not
//! caught. What is kept by this relaxed rule must be shown as remembered, with its age, never as read now. A program that cannot mark it asks for
//! `unknown_differs`. The Python file tells the whole story.

/// One place of a list in the memory: what is there (None where nothing is known), where it is, and when it was last read whole.
#[derive(Debug, Clone, PartialEq)]
pub struct Place<E, P> {
    pub entry: Option<E>,
    pub place: P,
    pub read_at: f64,
}

/// One place of a list as it can be shown now.
#[derive(Debug, Clone, PartialEq)]
pub struct Kept<E, P> {
    pub entry: Option<E>,
    pub place: P,
    pub read_at: f64,
    /// Whether it is shown from the memory, in whole or in part.
    pub remembered: bool,
}

/// `K` is what a field of the key can be; None is a field that did not read.
#[derive(Debug, Clone, PartialEq)]
pub struct Memory<E, P, K> {
    pub key: Vec<Option<K>>,
    pub places: Vec<Place<E, P>>,
}

/// How a caller compares its lists.
pub struct Rule<'a, E> {
    /// Whether an entry read now (first) and one remembered can be the same.
    pub same: &'a dyn Fn(&E, &E) -> bool,
    /// The entry read now (first) with its unknown fields filled from the one remembered. None when none was filled, as for entries that are always read
    /// whole.
    pub complete: &'a dyn Fn(&E, &E) -> Option<E>,
    /// The other shifts to rule out; None for every one, as for a list that scrolls by single places. 0 is left out by itself.
    pub shifts: Option<&'a [isize]>,
    /// Whether a field of the key that is unknown on either side, or on both, is a change.
    pub unknown_differs: bool,
}

impl<'a, E> Rule<'a, E> {
    /// The rule for entries that are always read whole, in a list that scrolls by single places.
    pub fn new(same: &'a dyn Fn(&E, &E) -> bool) -> Self {
        Self { same, complete: &|_, _| None, shifts: None, unknown_differs: false }
    }
}

/// The entries read now and in the memory `shift` places further on, where both are read. Follows `covered.pairs`.
pub fn pairs<'a, E, P, Q>(memory: &'a [Place<E, P>], picture: &'a [(Option<E>, Q)], shift: isize) -> impl Iterator<Item = (&'a E, &'a E)> {
    picture.iter().enumerate().filter_map(move |(at, (entry, _))| Some((entry.as_ref()?, memory.get(at.checked_add_signed(shift)?)?.entry.as_ref()?)))
}

fn same_key<K: PartialEq>(then: &[Option<K>], now: &[Option<K>], unknown_differs: bool) -> bool {
    if unknown_differs {
        return now.iter().all(Option::is_some) && then == now; // unread twice does not say that the list stands where it stood
    }
    then.len() == now.len() && then.iter().zip(now).all(|(then, now)| then.is_none() || now.is_none() || then == now)
}

/// Whether the list has surely not moved since the memory was taken: the conditions (a) to (e) above. `picture` is the list read now, each place an
/// entry (None where it is not read) and where it is. Follows `covered.unmoved`.
pub fn unmoved<E, P, Q, K: PartialEq>(memory: Option<&Memory<E, P, K>>, key: &[Option<K>], picture: &[(Option<E>, Q)], rule: &Rule<E>) -> bool {
    let Some(memory) = memory else { return false };
    if !same_key(&memory.key, key, rule.unknown_differs) || memory.places.len() != picture.len() {
        return false;
    }
    // None when a shift compares nothing
    let matches = |shift| {
        let mut compared = pairs(&memory.places, picture, shift).peekable();
        compared.peek()?;
        Some(compared.all(|(now, then)| (rule.same)(now, then)))
    };
    if matches(0) != Some(true) {
        return false;
    }
    let size = picture.len() as isize;
    let moved = |shift: isize| shift != 0 && matches(shift) == Some(true);
    !match rule.shifts {
        Some(shifts) => shifts.iter().copied().any(moved),
        None => (1 - size..size).any(moved),
    }
}

/// The memory to keep for the next picture, and the places to show now. When the list has surely not moved, a place not read now takes the remembered
/// entry, place and time; a place read in part is completed from the memory and keeps the remembered time; a place read whole takes `read_at`.
/// Otherwise every place is as read now, and a place not read is remembered as None: an entry is never brought back across a picture that showed that
/// the list may have moved. Follows `covered.remember`.
pub fn remember<E: Clone, P: Clone, K: PartialEq + Clone>(
    memory: Option<&Memory<E, P, K>>,
    key: &[Option<K>],
    picture: &[(Option<E>, P)],
    read_at: f64,
    rule: &Rule<E>,
) -> (Memory<E, P, K>, Vec<Kept<E, P>>) {
    let still = memory.filter(|_| unmoved(memory, key, picture, rule));
    let show = |(at, (entry, place)): (usize, &(Option<E>, P))| {
        let as_read = || Kept { entry: entry.clone(), place: place.clone(), read_at, remembered: false };
        let Some(before) = still.and_then(|memory| memory.places.get(at)) else { return as_read() };
        let Some(then) = &before.entry else { return as_read() };
        match entry {
            None => Kept { entry: Some(then.clone()), place: before.place.clone(), read_at: before.read_at, remembered: true },
            Some(now) => match (rule.complete)(now, then) {
                Some(filled) => Kept { entry: Some(filled), place: place.clone(), read_at: before.read_at, remembered: true },
                None => as_read(),
            },
        }
    };
    let kept: Vec<_> = picture.iter().enumerate().map(show).collect();
    let places = kept.iter().map(|one| Place { entry: one.entry.clone(), place: one.place.clone(), read_at: one.read_at }).collect();
    (Memory { key: key.to_vec(), places }, kept)
}
