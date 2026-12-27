//! The checks of a shop's earlier visits: which row now is a piece whose stats were read then, so that it asks for no hover again (`taken_over`). Nothing here
//! knows the database, and nothing draws. Follows `leafpeek/plugins/market_analyzer/later.py`.
//!
//! Kept is what was seen, never what was concluded. Each earlier visit says what its own slots showed and what was hovered in it, and is compared directly with
//! the shop now: the fewest changes that explain the difference count (`ways`). A check on a wrong piece is worse than a hover too many, so where a row can be
//! one of two pieces it gets no check. A visit in between can only speak against a check, and so does what the open visit itself showed before something in it
//! changed (`Checks::sights`). The reasons and the measurements are in docs/design.md, "Checks of equipment".

use std::collections::{BTreeMap, BTreeSet};
use std::sync::Arc;

use crate::checks::{Check, Checks, Key, Kind, PAGE, Sight, kind, needs_hover};
use crate::small::Small;
use crate::spot::{Page, Spot};

/// Where a row can come from when it is no slot of then: put up since, or a slot that was not in sight.
const NEW: i64 = 0;
const UNSEEN: i64 = -1;
/// `Earlier::pages`: no shop has so few, so its numbers agree with no other visit's.
pub const NOT_STORED: i64 = 0;
/// More changes than any list has rows.
const TOO_MANY: i64 = 1_000_000;
const ROWS: i64 = PAGE as i64;

/// An item, its price and bundle, when it was read, its stats and slots left: one piece, in every visit that has it.
#[derive(Debug, Clone, PartialEq)]
pub struct Name {
    pub kind: Kind,
    pub read: f64,
    pub stats: Vec<(String, i64, i64)>,
    pub slots: i64,
}

impl Name {
    pub fn of(check: &Check) -> Self {
        Self { kind: check.key().0, read: check.read, stats: check.stats.clone(), slots: check.slots }
    }
}

/// Some pieces, each once; two are equal when they have the same, in whatever order.
#[derive(Debug, Clone, Default)]
pub struct Names(Vec<Name>);

impl Names {
    pub fn insert(&mut self, name: Name) {
        if !self.contains(&name) {
            self.0.push(name);
        }
    }

    pub fn iter(&self) -> impl Iterator<Item = &Name> {
        self.0.iter()
    }

    pub fn contains(&self, name: &Name) -> bool {
        self.0.contains(name)
    }

    fn of(checks: &[Check]) -> Self {
        checks.iter().map(Name::of).collect()
    }
}

impl PartialEq for Names {
    fn eq(&self, other: &Self) -> bool {
        self.0.len() == other.0.len() && self.0.iter().all(|name| other.contains(name))
    }
}

impl FromIterator<Name> for Names {
    fn from_iter<I: IntoIterator<Item = Name>>(names: I) -> Self {
        let mut found = Self::default();
        for name in names {
            found.insert(name);
        }
        found
    }
}

/// What a visit saw in one slot.
#[derive(Debug, Clone, PartialEq)]
pub struct Shown {
    /// The row and whether it was sold; None: in sight, and not read.
    pub what: Option<Key>,
    /// Whether the slot's number is; else it is counted as if the shop had two pages (`7?`).
    pub certain: bool,
    /// The one made by a hover there, never one that was only taken over.
    pub check: Option<Check>,
}

type Slots = BTreeMap<i64, Shown>;

/// What one earlier visit saw.
#[derive(Debug, Clone, PartialEq)]
pub struct Earlier {
    /// None in a visit from before slots were stored.
    pub slots: Slots,
    /// The checks whose slot is not known.
    pub loose: Vec<Check>,
    /// How many rows of each kind; asked only where no slot was read.
    pub listings: BTreeMap<Kind, i64>,
    /// The checks that ended in it.
    pub ended: Names,
    /// Those it had as sold, also where it only took them over.
    pub sold: Names,
    /// How many pages its numbers were counted with, None while not known; `NOT_STORED` in a visit of an older LeafPeek that needed it.
    pub pages: Option<i64>,
    /// False when its title was not read: it may be of another shop, so it can only speak against a check.
    pub gives: bool,
}

impl Default for Earlier {
    fn default() -> Self {
        Self { slots: Slots::new(), loose: Vec::new(), listings: BTreeMap::new(), ended: Names::default(), sold: Names::default(), pages: None, gives: true }
    }
}

/// What the checks taken over were worked out from.
#[derive(Debug, Clone, PartialEq)]
pub struct Asked {
    shown: Slots,
    /// The list's last slot.
    total: Option<i64>,
    /// The visit's own checks.
    own: Names,
}

/// What `seen_then` was asked.
#[derive(Debug, Clone)]
pub struct Question {
    asked: Asked,
    pages: Option<i64>,
    slot: i64,
    sights: usize,
    earlier: Arc<Vec<Earlier>>,
}

impl Question {
    fn is(&self, other: &Self) -> bool {
        (self.pages, self.slot, self.sights) == (other.pages, other.slot, other.sights)
            && self.asked == other.asked
            && (Arc::ptr_eq(&self.earlier, &other.earlier) || self.earlier == other.earlier)
    }
}

/// Whether a row cannot be the piece it was then: another item or price, for sale after it was sold, or two hovers that read other numbers. A slot not seen or
/// not read says nothing.
pub(crate) fn changed(then: Option<&Shown>, now: Option<&Shown>) -> bool {
    let (Some(then), Some(now)) = (then, now) else { return false };
    let (Some((was, was_sold)), Some((is, is_sold))) = (&then.what, &now.what) else { return false };
    if was != is || (*was_sold && !is_sold) {
        return true;
    }
    matches!((&then.check, &now.check), (Some(then), Some(now)) if !then.shows_as(now))
}

/// Changes by rows and by how many of them were taken out.
struct Table {
    width: i64,
    cells: Vec<i64>,
}

impl Table {
    fn new(length: i64, width: i64) -> Self {
        let cells = usize::try_from((length + 1) * (width + 1)).unwrap_or(0);
        Self { width, cells: vec![TOO_MANY; cells] }
    }

    fn place(&self, row: i64, out: i64) -> usize {
        usize::try_from(row * (self.width + 1) + out).unwrap_or(usize::MAX)
    }

    fn at(&self, row: i64, out: i64) -> i64 {
        self.cells.get(self.place(row, out)).copied().unwrap_or(TOO_MANY)
    }

    fn set(&mut self, row: i64, out: i64, changes: i64) {
        let place = self.place(row, out);
        if let Some(cell) = self.cells.get_mut(place) {
            *cell = changes;
        }
    }
}

/// For each slot now the slots it can come from.
pub(crate) type Origins = BTreeMap<i64, BTreeSet<i64>>;

fn last_of<T>(slots: &BTreeMap<i64, T>) -> i64 {
    slots.last_key_value().map_or(0, |(slot, _)| *slot)
}

/// The fewest changes between two lists, and for each slot now the slots it can come from in a way with so few (`NEW`: put up since). None when they are more
/// than `most`. A row taken out, which moves those below it up, is a change, and so is each of `changed`; a sale and a row put up after the last one are none.
/// `total`: the last slot now, or None while the list's end was not seen.
pub(crate) fn ways(before: &BTreeMap<i64, &Shown>, now: &BTreeMap<i64, &Shown>, total: Option<i64>, most: i64) -> Option<(i64, Origins)> {
    let length = last_of(before);
    let end = total.filter(|total| *total != 0).unwrap_or_else(|| last_of(now).max(length));
    let cost = |then: i64, slot: i64| i64::from(changed(before.get(&then).copied(), now.get(&slot).copied()));
    if length <= end && now.keys().all(|slot| cost(*slot, *slot) == 0) {
        return Some((0, now.keys().map(|slot| (*slot, BTreeSet::from([if *slot <= length { *slot } else { NEW }]))).collect()));
    }
    if length - end > most {
        return None;
    }
    // A row moves up by one for each row taken out above it: with `out` of them, row i of then stands in slot i - out. So the table is only as wide as the rows
    // taken out, and it is made wider until it holds as many as the changes found.
    let mut width = most.min((length - end).max(2));
    let (first, whole, fewest) = loop {
        let mut first = Table::new(length, width); // the fewest changes in the rows up to i, `out` of them taken out
        first.set(0, 0, 0);
        for i in 1..=length {
            for out in 0..=i.min(width) {
                let stays = if (1..=end).contains(&(i - out)) { first.at(i - 1, out) + cost(i, i - out) } else { TOO_MANY };
                let goes = if out > 0 { first.at(i - 1, out - 1) + 1 } else { TOO_MANY };
                first.set(i, out, stays.min(goes));
            }
        }
        let whole: Vec<i64> = (0..=width).map(|out| if length - out <= end { first.at(length, out) } else { TOO_MANY }).collect();
        let fewest = whole.iter().copied().min().unwrap_or(TOO_MANY);
        if fewest <= width || width >= most {
            break (first, whole, fewest);
        }
        width = most.min(2 * width);
    };
    if fewest > most {
        return None;
    }
    let mut rest = Table::new(length, width); // the fewest changes in the rows after i, with `out` taken out up to it
    for out in 0..=width {
        rest.set(length, out, if length - out <= end { 0 } else { TOO_MANY });
    }
    for i in (0..length).rev() {
        for out in 0..=i.min(width) {
            let stays = if i + 1 - out <= end { rest.at(i + 1, out) + cost(i + 1, i + 1 - out) } else { TOO_MANY };
            let goes = if out < width { rest.at(i + 1, out + 1) + 1 } else { TOO_MANY };
            rest.set(i, out, stays.min(goes));
        }
    }
    let mut found: Origins = now.keys().map(|slot| (*slot, BTreeSet::new())).collect();
    for i in 1..=length {
        for out in 0..=(i - 1).min(width) {
            if let Some(from) = found.get_mut(&(i - out))
                && first.at(i - 1, out) + cost(i, i - out) + rest.at(i, out) == fewest
            {
                from.insert(i);
            }
        }
    }
    for (out, _) in (0..).zip(&whole).filter(|(_, changes)| **changes == fewest) {
        for (slot, from) in &mut found {
            if *slot > length - out {
                from.insert(NEW);
            }
        }
    }
    Some((fewest, found))
}

fn pages_of(slots: &Slots) -> i64 {
    (last_of(slots) + ROWS - 1) / ROWS
}

fn read(slots: &Slots) -> BTreeMap<i64, (&Shown, &Key)> {
    slots.iter().filter_map(|(slot, shown)| Some((*slot, (shown, shown.what.as_ref()?)))).collect()
}

/// Whether every slot of the list was read, up to its last one, and stands at a certain number.
fn whole(slots: &Slots, last: Option<i64>) -> bool {
    let read = read(slots);
    last == Some(read.len() as i64) && read.values().all(|(shown, _)| shown.certain)
}

/// How many rows of a kind the shop shows.
fn alike(slots: &Slots, kind: &Kind) -> i64 {
    read(slots).values().filter(|(_, (one, _))| one == kind).count() as i64
}

/// `origins` where the two visits counted other numbers of pages: every row past the first page can be any. One of the first page can come from where the first
/// pages alone say, and from where all slots say, by the numbers they have: a later page can show that rows moved up. Where all slots together say nothing, it
/// must be the only one of its kind in both visits too.
fn first_page(earlier: &Slots, now: &Slots, total: Option<i64>) -> Origins {
    let first = |slots: &Slots| -> Slots { slots.range(..=ROWS).map(|(slot, shown)| (*slot, shown.clone())).collect() };
    let (first_then, first_now) = (first(earlier), first(now));
    let came = if first_then.is_empty() || first_now.is_empty() { None } else { origins_by_number(&first_then, &first_now, None) };
    let every = origins_by_number(earlier, now, total);
    let from = |(slot, shown): (&i64, &Shown)| {
        let alone = || shown.what.as_ref().is_none_or(|(kind, _)| alike(earlier, kind) <= 1 && alike(now, kind) == 1);
        let its = came.as_ref().filter(|_| *slot <= ROWS && (every.is_some() || alone())).and_then(|came| came.get(slot));
        let from = match its {
            Some(its) => its.union(every.as_ref().and_then(|every| every.get(slot)).unwrap_or(its)).copied().collect(),
            None => earlier.keys().copied().chain([UNSEEN]).collect(),
        };
        (*slot, from)
    };
    now.iter().map(from).collect()
}

/// For each slot now, the slots of an earlier visit it can come from, by the numbers that visit gave them (`NEW`, `UNSEEN`). None when more than a third of the
/// rows known have changed: the shop was set up anew, and slots say nothing.
///
/// `pages`: how many the shop has now, as far as known. The number is the fewest that fit the bar's places seen, so it can be too low, and then every number
/// past the first page is. Where that visit counted with another one, a row past the first page can be any other (`first_page`).
pub(crate) fn origins(earlier: &Earlier, now: &Slots, total: Option<i64>, pages: Option<i64>) -> Option<Origins> {
    if earlier.pages.is_some_and(|counted| counted != 1 && Some(counted) != pages && (pages.is_some() || counted == NOT_STORED)) {
        return Some(first_page(&earlier.slots, now, total));
    }
    origins_by_number(&earlier.slots, now, total)
}

/// `origins` where both visits counted with as many pages, or nobody knows better. A last page whose number is not certain (`7?`) is tried as each page it can
/// be. The fewest changes decide, rows put up counted too, and of places that are equally good every origin is given.
fn origins_by_number(earlier: &Slots, now: &Slots, total: Option<i64>) -> Option<Origins> {
    let guessed = |slots: &Slots| slots.values().any(|shown| !shown.certain);
    // How much further down that page stands, then and now
    let mut places: Vec<(i64, i64)> = match (guessed(earlier), guessed(now)) {
        (true, true) => vec![(0, 0), (0, ROWS), (ROWS, 0)],
        (true, false) => (0..pages_of(now).max(2)).map(|k| (ROWS * k, 0)).collect(),
        (false, true) => (0..pages_of(earlier).max(2)).map(|k| (0, ROWS * k)).collect(),
        (false, false) => vec![(0, 0)],
    };
    let most = read(earlier).len().min(read(now).len()) as i64 / 3;
    let total = total.filter(|total| *total != 0);
    // So many rows were taken out or put up at least
    let apart = |place: &(i64, i64)| total.map_or(0, |total| (last_of(earlier) + place.0 - total - place.1).abs());
    places.sort_by_key(apart);
    let at = |slot: i64, shown: &Shown, further: i64| if shown.certain { slot } else { slot + further };
    struct Way {
        changes: i64,
        numbers: BTreeMap<i64, i64>,
        further: i64,
        from: Origins,
    }
    let mut found: Vec<Way> = Vec::new();
    for place in places {
        if found.iter().map(|way| way.changes).min().is_some_and(|fewest| apart(&place) > fewest) {
            break; // no place from here on can be better
        }
        let numbers: BTreeMap<i64, i64> = earlier.iter().map(|(slot, shown)| (at(*slot, shown, place.0), *slot)).collect();
        let before: BTreeMap<i64, &Shown> = earlier.iter().map(|(slot, shown)| (at(*slot, shown, place.0), shown)).collect();
        let rows: BTreeMap<i64, &Shown> = now.iter().map(|(slot, shown)| (at(*slot, shown, place.1), shown)).collect();
        let end = total.map(|total| total + place.1);
        if let Some((changes, from)) = ways(&before, &rows, end, most) {
            let put_up = (end.unwrap_or_else(|| last_of(&rows)) - last_of(&numbers)).max(0);
            found.push(Way { changes: changes + put_up, numbers, further: place.1, from });
        }
    }
    let best = found.iter().map(|way| way.changes).min()?;
    let mut came: Origins = now.keys().map(|slot| (*slot, BTreeSet::new())).collect();
    for way in found.iter().filter(|way| way.changes == best) {
        for (slot, shown) in now {
            let from = way.from.get(&at(*slot, shown, way.further)).into_iter().flatten();
            let theirs = from.map(|from| if *from == NEW { NEW } else { way.numbers.get(from).copied().unwrap_or(UNSEEN) });
            came.entry(*slot).or_default().extend(theirs);
        }
    }
    Some(came)
}

/// The row of an earlier visit that stands in a slot now, which can come from these slots of then (`origins`); and whether that visit speaks against any check
/// there: nobody can say which piece it is, or it was not there yet. `read`: the rows it read. `end`: whether it saw the list's end.
fn then<'a>(places: &BTreeSet<i64>, read: &BTreeMap<i64, (&'a Shown, &'a Key)>, end: bool) -> (Option<&'a Shown>, bool) {
    let mut here = places.iter().filter_map(|at| read.get(at));
    match here.next() {
        Some((shown, _)) if places.len() == 1 => (Some(*shown), false),
        Some(_) => (None, true),
        None => (None, end && places.len() == 1 && places.contains(&NEW)),
    }
}

/// What one earlier visit says of these slots now: those it speaks against, for which no older visit is asked, and the checks it has for others.
fn says<'a>(earlier: &'a Earlier, now: &Slots, total: Option<i64>, pages: Option<i64>, slots: &[i64]) -> (BTreeSet<i64>, Vec<(i64, &'a Check)>) {
    if earlier.slots.is_empty() && earlier.listings.is_empty() {
        return (slots.iter().copied().collect(), Vec::new()); // it saw the shop empty. One of which nothing read looks the same, which costs a hover only
    }
    let read = read(&earlier.slots);
    let had = |kind: &Kind| if read.is_empty() { earlier.listings.get(kind).copied().unwrap_or(0) } else { alike(&earlier.slots, kind) };
    let named = |name: &str| if read.is_empty() { earlier.listings.keys().any(|kind| kind.0 == name) } else { read.values().any(|(_, (kind, _))| kind.0 == name) };
    let came = if read.is_empty() { None } else { origins(earlier, now, total, pages) };
    let last = last_of(&earlier.slots);
    let end = last % ROWS > 0; // a last page that is not full was in sight, so nothing stood after it
    let every = end && whole(&earlier.slots, Some(last));
    // A check without a slot can be of a piece on a page not seen. A visit from before slots were stored cannot say which it saw
    let sure = whole(now, total) && (every || earlier.slots.is_empty());
    let mut closed = BTreeSet::new();
    let mut checks = Vec::new();
    for slot in slots {
        let Some((shown, (kind, sold))) = now.get(slot).and_then(|shown| Some((shown, shown.what.as_ref()?))) else { continue };
        let only = had(kind) == 1 && alike(now, kind) == 1;
        let mut piece = None; // the row then that this one is
        if let Some(came) = came.as_ref().and_then(|came| came.get(slot)) {
            let (its, against) = then(came, &read, end);
            piece = its;
            if against {
                closed.insert(*slot);
            }
        } else if had(kind) == 0 && (every || named(&kind.0)) {
            closed.insert(*slot); // not there, or at another price
        } else if only {
            piece = read.values().find(|(_, (one, _))| one == kind).map(|(shown, _)| *shown);
        }
        if piece.is_some() && changed(piece, Some(shown)) {
            closed.insert(*slot);
        }
        if closed.contains(slot) {
            continue;
        }
        if let Some(check) = piece.and_then(|piece| piece.check.as_ref()) {
            checks.push((*slot, check));
        }
        if only && sure {
            let mut loose = earlier.loose.iter().filter(|check| check.is_of_kind(kind));
            // Of two, nobody can say which is this one
            if let (Some(check), None) = (loose.next(), loose.next())
                && (*sold || !check.sold)
            {
                checks.push((*slot, check));
            }
        }
    }
    if !earlier.gives {
        closed.extend(checks.iter().map(|(slot, _)| *slot)); // a row hovered there asks: an older check can be of the piece that stood there before
        checks.clear();
    }
    (closed, checks)
}

/// The checks of the earlier visits, the newest first, by the slot now in which their piece stands, each `sold` as it is now. `total`: the last slot now, or None
/// while the list's end was not seen. `pages`: how many the shop has now, None while not known. `own`: this visit's own checks, those that ended too, which are
/// never taken over. One that a visit has as sold is given to no row for sale, however old it is and wherever the visits say that it stood.
pub fn taken_over(earlier: &[Earlier], now: &Slots, total: Option<i64>, own: &Names, pages: Option<i64>) -> Small<i64, Check> {
    let mut given: Small<i64, Check> = Small::default();
    let has_check = |visit: &Earlier| visit.slots.values().any(|shown| shown.check.is_some());
    // Those older than the oldest check have nothing to look for, and nothing to speak against
    let asked = earlier.iter().rposition(|visit| !visit.loose.is_empty() || has_check(visit)).map_or(0, |last| last + 1);
    let asks = |shown: &Shown| shown.check.is_none() && shown.what.as_ref().is_some_and(|((name, ..), _)| needs_hover(name));
    let mut waiting: Vec<i64> = now.iter().filter(|(_, shown)| asks(shown)).map(|(slot, _)| *slot).collect();
    let (mut left_out, mut sold) = (own.clone(), Names::default());
    let mut known: Vec<&Earlier> = Vec::new();
    for visit in earlier.iter().take(asked) {
        if waiting.is_empty() {
            break;
        }
        visit.ended.0.iter().for_each(|name| left_out.insert(name.clone()));
        visit.sold.0.iter().for_each(|name| sold.insert(name.clone()));
        if visit.loose.is_empty() && !has_check(visit) && visit.slots.values().any(|shown| shown.what.is_some()) {
            if known.iter().any(|one| one.pages == visit.pages && one.slots == visit.slots) {
                continue; // it shows what a newer one showed, and that one has said all it can
            }
            known.push(visit);
        }
        let (mut closed, checks) = says(visit, now, total, pages, &waiting);
        for (slot, check) in checks {
            if given.contains(&slot) {
                continue;
            }
            let sold_now = now.get(&slot).and_then(|shown| shown.what.as_ref()).is_some_and(|(_, sold)| *sold);
            let name = Name::of(check);
            if left_out.contains(&name) || (sold.contains(&name) && !sold_now) {
                closed.insert(slot); // another piece stands there now, and an older check is of one before it
                continue;
            }
            left_out.insert(name);
            given.insert(slot, Check { sold: sold_now, ..check.clone() });
        }
        waiting.retain(|slot| !given.contains(slot) && !closed.contains(slot));
    }
    given
}

/// The row that the newest earlier visit which says anything of this slot showed there, sold or not. None where it leaves open which one that is.
fn last_shown(earlier: &[Earlier], now: &Slots, total: Option<i64>, pages: Option<i64>, slot: i64) -> Option<Kind> {
    for visit in earlier {
        let read = read(&visit.slots);
        if read.is_empty() {
            if visit.slots.is_empty() && visit.listings.is_empty() {
                return None; // it saw the shop empty
            }
            continue;
        }
        let came = origins(visit, now, total, pages)?;
        let (piece, against) = then(came.get(&slot)?, &read, last_of(&visit.slots) % ROWS > 0);
        if let Some(piece) = piece {
            return piece.what.as_ref().map(|(kind, _)| kind.clone());
        }
        if against {
            return None;
        }
    }
    None
}

/// The check of an earlier visit that the piece in this slot gets once its row reads, if that is still the row last seen there: for a slot in sight whose row
/// this visit has not read, and for what is told alone. `fits`: whether a check has what the description says, which is what tests that guess. All else is
/// decided as `follow` decides it, and nothing is kept but the answer, since it is asked with every picture.
pub fn seen_then(checks: &mut Checks, spot: Spot, fits: impl Fn(&Check) -> bool) -> Option<Check> {
    let (shown, spots) = shown_by(checks);
    let slot = spots.iter().find(|(_, at)| **at == spot).map(|(slot, _)| *slot)?;
    if shown.get(&slot)?.what.is_some() {
        return None;
    }
    let asked = Asked { shown, total: checks.last_slot(), own: Names::of(checks.own()) };
    let question = Question { asked, pages: checks.pages, slot, sights: checks.sights.len(), earlier: Arc::clone(&checks.earlier) };
    if !checks.guess.as_ref().is_some_and(|(before, _)| before.is(&question)) {
        let answer = guessed(checks, &question);
        checks.guess = Some((question, answer));
    }
    checks.guess.as_ref().and_then(|(_, found)| found.clone()).filter(fits)
}

/// The answer to a new question of `seen_then`.
fn guessed(checks: &Checks, question: &Question) -> Option<Check> {
    let Question { asked: Asked { shown, total, own }, pages, slot, .. } = question;
    let what = last_shown(&checks.earlier, shown, *total, *pages, *slot)?;
    let mut now = shown.clone();
    now.get_mut(slot)?.what = Some((what, false));
    let found = taken_over(&checks.earlier, &now, *total, own, *pages).get(slot).cloned()?;
    let against = checks.sights.iter().any(|sight| says(&sight.earlier, &now, *total, *pages, &[*slot]).0.contains(slot));
    (!against).then_some(found)
}

/// Keeps what this visit's slots showed before, once what they show now does not say it any more: a slot shows another piece or is not known now, or a row
/// stands after what was the last one. Places of the bar are compared and not numbers, which change when the number of pages becomes known.
fn keep_sight(checks: &mut Checks, shown: Slots, spots: &BTreeMap<i64, Spot>) {
    if shown.is_empty() && !checks.is_empty() {
        return; // nothing is known now, which is no empty shop
    }
    let at: Small<Spot, Shown> = shown.iter().filter_map(|(slot, one)| Some((*spots.get(slot)?, one.clone()))).collect();
    let earlier = Earlier { slots: shown, pages: checks.pages, gives: false, ..Earlier::default() };
    let before = checks.last.replace(Sight { at: at.clone(), earlier });
    let Some(before) = before else { return };
    // They come in the shop's order
    let after = before.at.keys().next_back().map_or(Spot { page: Page::Top, row: 0 }, |last| Spot { row: last.row + 1, ..*last });
    let is_gone = |(spot, one): (&Spot, &Shown)| at.get(spot).is_none_or(|now| changed(Some(one), Some(now)));
    let says_more = before.at.iter().any(is_gone) || (after.row < PAGE && at.contains(&after));
    if says_more && checks.sights.iter().all(|sight| sight.earlier != before.earlier) {
        checks.sights.push(before); // a place read a pixel off is the same slot
    }
}

/// What this visit's slots show, with the checks made in it, and where each stands. Follows `_shown`.
fn shown_by(checks: &Checks) -> (Slots, BTreeMap<i64, Spot>) {
    let (mut shown, mut spots) = (Slots::new(), BTreeMap::new());
    for slot in checks.slots() {
        shown.insert(slot.number, Shown { what: slot.row.map(|row| (kind(row), row.sold)), certain: slot.certain, check: slot.check.cloned() });
        spots.insert(slot.number, slot.spot);
    }
    (shown, spots)
}

/// Gives a visit's checks those of the earlier visits, worked out anew when what its slots show or its own checks have changed. What the visit itself showed
/// before speaks against them as a visit in between does; a check that only this speaks against ends, since no later visit could tell.
pub fn follow(checks: &mut Checks, now: f64) {
    let (shown, spots) = shown_by(checks);
    if checks.certain() {
        // A row that only one picture had as sold can be misread: until the second one it counts as for sale, which a sale does not speak against
        let mut sight = shown.clone();
        for (slot, one) in &mut sight {
            if let Some((_, sold)) = &mut one.what
                && spots.get(slot).is_some_and(|spot| checks.once.contains(spot))
            {
                *sold = false;
            }
        }
        keep_sight(checks, sight, &spots);
    }
    let asked = Asked { shown, total: checks.last_slot(), own: Names::of(checks.own()) };
    if checks.asked.as_ref().is_some_and(|(before, stood)| *before == asked && *stood == spots) {
        return;
    }
    let before = std::mem::take(&mut checks.over);
    let given = taken_over(&checks.earlier, &asked.shown, asked.total, &asked.own, checks.pages);
    let slots: Vec<i64> = given.keys().copied().collect();
    let mut against = BTreeSet::new();
    if !given.is_empty() {
        for sight in &checks.sights {
            against.extend(says(&sight.earlier, &asked.shown, asked.total, checks.pages, &slots).0);
        }
    }
    for (slot, check) in given.iter() {
        if against.contains(slot) {
            checks.end(check.clone(), now);
            continue;
        }
        let Some(spot) = spots.get(slot) else { continue };
        let name = Name::of(check);
        let same = before.values().rfind(|one| Name::of(one) == name);
        let sold_here = check.sold && same.is_some_and(|same| same.sold_here || !same.sold);
        checks.over.insert(*spot, Check { spot: Some(*spot), sold_here, ..check.clone() });
    }
    // With those that ended just now: asked again, the answer is the same
    checks.asked = Some((Asked { own: Names::of(checks.own()), ..asked }, spots));
}
