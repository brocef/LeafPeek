//! Which row of a player's shop the hovered description belongs to, so that what it says can be tied to that row's price (`Places`). Follows
//! `leafpeek/plugins/market_analyzer/hovers.py`; "rule" is one of its spec's section 3.
//!
//! A description covers the row it belongs to, so the row is often read only once the mouse is gone, and the list may have changed meanwhile. A row read only
//! before the hover therefore never makes a tie: it must be read in the hover's own two pictures or soon after.

use std::cell::RefCell;
use std::collections::{BTreeMap, BTreeSet};
use std::rc::Rc;

use helpers::ShopSlots;
use reader::tables::{equipment, items};
use types::{Json, Object};

use crate::checks::{Check, kind, needs_hover};
use crate::groups;
use crate::pairing::{self, Place, Point};
use crate::rows::Row;
use crate::spot::{Page, Spot};

/// Seconds a hover waits for its row to be read.
const WAIT: f64 = 3.0;
/// Interface pixels: a row that ends this far above the hovered one and the description is not covered by either.
const ROOM: f64 = 24.0;
/// How far below the mouse a description's box begins, with and without the line naming the maker, where no edge has moved it (measured on the pictures of
/// 2026-12-25).
const BOX_BELOW: f64 = 23.0;
/// A row's text, in columns from the row's left: `player_shop.TEXT_X` less the row's own place there, and its width.
const TEXT: (f64, f64) = (37.0, 198.0);
/// Where only the box says where the mouse is, it does so to a pixel or two (`Sight::on_text`).
const BOX_OFF: f64 = 3.0;
/// This many columns before a row's end, the mouse is at its right end already: to send it there would do nothing.
const NEAR_END: f64 = 8.0;
/// Where a row's text ends, in rows from the row's top.
const TEXT_END: f64 = 33.0;
/// For the rounding of the times.
const HAIR: f64 = 1e-6;
/// In how many pictures a description must stay after the list changed under it before that is told: while the player turns pages it goes sooner.
const STAYS: usize = 3;

/// Why the description in the last picture has made no check (`Places::why`), or that nothing is missing. `under_mouse` has the words, and uses more of them.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Why {
    /// Its row has its check, which `analyzer` knows.
    Kept,
    RowCovered,
    PageUnknown,
    RowUnsure,
    Edge,
    MouseMoved,
    StatsUnread,
    StatsUnfit,
    // Why there can be none however long the mouse stays there
    HoldTheEnd,
    RowAbove,
    WindowOver,
    RowUnreadable,
    PageUnreadable,
    ListChanged,
    // That nothing is missing, since the row was checked before this hover, or its piece in an earlier visit. `analyzer` finds these two
    Checked,
    CheckedEarlier,
    // Reasons that the reader gives: the pointer's hand lies on the name, no name's beginning is found in a box that is open, and a shared picture shows the
    // game's interface at its normal size, where no description reads
    NameCovered,
    NoName,
    TooSmall,
}

impl Why {
    pub fn code(self) -> &'static str {
        match self {
            Self::Kept => "kept",
            Self::RowCovered => "row_covered",
            Self::PageUnknown => "page_unknown",
            Self::RowUnsure => "row_unsure",
            Self::Edge => "edge",
            Self::MouseMoved => "mouse_moved",
            Self::StatsUnread => "stats_unread",
            Self::StatsUnfit => "stats_unfit",
            Self::HoldTheEnd => "hold_the_end",
            Self::RowAbove => "row_above",
            Self::WindowOver => "window_over",
            Self::RowUnreadable => "row_unreadable",
            Self::PageUnreadable => "page_unreadable",
            Self::ListChanged => "list_changed",
            Self::Checked => "checked",
            Self::CheckedEarlier => "checked_earlier",
            Self::NameCovered => "name_covered",
            Self::NoName => "no_name",
            Self::TooSmall => "too_small",
        }
    }
}

/// For a report alone, where nothing is told.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Untold {
    /// One picture says nothing yet.
    OnePicture,
    /// No row in question can be the item's.
    NoRow,
    /// And none reads, also without a description, while something may lie over it, as the player's own inventory does whose piece it then mostly is.
    NeverSeen,
}

impl Untold {
    pub fn code(self) -> &'static str {
        match self {
            Self::OnePicture => "one_picture",
            Self::NoRow => "no_row_can_be_it",
            Self::NeverSeen => "row_never_seen",
        }
    }
}

/// Whether an item without stats has a piece's name too: Hero's Gladius is a sword and an Etc item, and some of the Cash Shop's hats are called as others are.
fn of_another(name: &str) -> bool {
    items::all_named(name).flat_map(|item| item.ids).any(|id| !equipment::of(name, None, None).any(|piece| piece.id == *id))
}

/// What a description says of the piece under the mouse, from the reader's `equipment_numbers`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Numbers {
    pub name: Option<String>,
    pub improved: Option<i64>,
    pub gender: Option<String>,
    /// The word after Type.
    pub type_shown: Option<String>,
    /// Name, total and what was added; None when any number did not read.
    pub stats: Option<Vec<(String, i64, i64)>>,
    pub slots: Option<i64>,
}

/// The stats of a description's value; None when it has none.
pub fn stats_of(given: &Json) -> Option<Vec<(String, i64, i64)>> {
    let stat = |one: &Json| Some((one.get("name")?.text()?.to_owned(), one.get("total")?.whole()?, one.get("added")?.whole()?));
    given.get("stats")?.list()?.iter().map(stat).collect()
}

impl Numbers {
    pub fn of(given: &Json) -> Self {
        let text = |name: &str| given.get(name).and_then(Json::text).map(str::to_owned);
        let whole = |name: &str| given.get(name).and_then(Json::whole);
        Self { name: text("name"), improved: whole("improved"), gender: text("gender"), type_shown: text("type"), stats: stats_of(given), slots: whole("enhancements") }
    }

    /// The name, where it read.
    fn named(&self) -> Option<&str> {
        self.name.as_deref().filter(|name| !name.is_empty())
    }

    /// Whether they can be those of a piece of this name (rule 4).
    pub fn fit(&self, name: &str) -> bool {
        let (Some(stats), Some(slots)) = (&self.stats, self.slots) else { return false };
        let kind = equipment::kind_of_type(self.type_shown.as_deref());
        equipment::of(name, self.gender.as_deref(), kind).any(|piece| groups::misfit(piece, stats, slots).is_none())
    }

    /// Whether every number read.
    pub fn read(&self) -> bool {
        self.stats.is_some() && self.slots.is_some()
    }

    /// Whether they are of a piece that needs a check, as far as is known: one without a name shows it by its numbers, and one whose name another item has too
    /// by them or by the number behind the name.
    pub fn needs_check(&self) -> bool {
        let Some(name) = self.named() else { return self.read() };
        needs_hover(name) && (self.read() || self.improved.is_some_and(|improved| improved != 0) || !of_another(name))
    }

    /// Whether the row can be the piece's, as far as the name says, or, where it did not read, the numbers.
    pub fn may_be(&self, row: &Row) -> bool {
        self.may_be_called(&row.name)
    }

    /// The same of a row's name.
    pub fn may_be_called(&self, name: &str) -> bool {
        needs_hover(name) && self.named().map_or_else(|| self.fit(name), |own| pairing::shows(name, own))
    }

    /// Whether nothing that read speaks against this check: the name, the stats, the enhancements left, the number behind the name and the gender. These last two
    /// are read with the name, and the number is None only where that did not read, now or for the check: then neither says anything.
    pub fn agree(&self, check: &Check) -> bool {
        self.named().is_none_or(|own| pairing::shows(&check.name, own))
            && self.stats.as_ref().is_none_or(|stats| *stats == check.stats)
            && self.slots.is_none_or(|slots| slots == check.slots)
            && (self.improved.is_none() || check.improved.is_none() || (self.improved, &self.gender) == (check.improved, &check.gender))
    }
}

/// The hovered description in one picture, with the shop's row places (x, y, width, height), all in interface pixels.
#[derive(Debug, Clone)]
pub struct Sight {
    /// Where the mouse can be.
    pub points: Vec<Point>,
    /// The description's top.
    pub top: f64,
    pub places: Vec<(f64, f64, f64, f64)>,
    pub numbers: Numbers,
    pub at_edge: bool,
    /// `points` is the one point where the mouse is, by its hand; the box's place at an edge then does not matter.
    pub exact: bool,
    /// Where the box is: it says whether the mouse moved (`Places::why`), and ties nothing. Two sights are equal without it.
    pub place: Point,
}

impl PartialEq for Sight {
    fn eq(&self, other: &Self) -> bool {
        (&self.points, self.top, &self.places, &self.numbers, self.at_edge, self.exact) == (&other.points, other.top, &other.places, &other.numbers, other.at_edge, other.exact)
    }
}

impl Sight {
    /// Whether the box may have been moved away from the mouse, and nothing else says where the mouse is.
    pub fn edge(&self) -> bool {
        self.at_edge && !self.exact
    }

    /// Whether the mouse is certainly in the columns of the rows' text. A window with the item under the mouse, which reaches up to a row above, then lies over
    /// that row's text. The row goes on for one column after its text, and a window for more than that beside its item, so that column counts too.
    fn on_text(&self) -> bool {
        let Some((left, _, width, _)) = self.places.first().filter(|_| !self.edge()) else { return false };
        let (first, end) = if self.exact { (TEXT.0, *width) } else { (TEXT.0 + BOX_OFF, TEXT.1 - BOX_OFF) };
        self.points.iter().all(|(x, _)| first <= x - left && x - left < end)
    }

    /// Whether the mouse is at the right end of the rows already, by its hand.
    fn at_the_end(&self) -> bool {
        let (Some((left, _, width, _)), Some((x, _))) = (self.places.first(), self.points.first()) else { return false };
        self.exact && *x >= left + width - NEAR_END
    }

    /// The row places that decide which row the mouse is on: `pairing::pair` looks at no other.
    fn looked(&self) -> BTreeSet<usize> {
        let places: Vec<Place> = self.places.iter().copied().map(Place::new).collect();
        if self.exact {
            let Some(point) = self.points.first() else { return BTreeSet::new() };
            return places.iter().enumerate().filter(|(_, place)| pairing::holds(place, *point)).map(|(i, _)| i).collect();
        }
        self.points.iter().flat_map(|point| pairing::looked_at(*point, &places)).collect()
    }

    /// Where a row begins, from the top.
    fn row_top(&self, row: usize) -> f64 {
        self.places.get(row).map_or(f64::NAN, |place| place.1)
    }

    /// Whether the description's own box certainly begins above the end of this row's text, as it does with the mouse in the top 10 pixels of the row. The row
    /// mostly reads all the same.
    fn lies_over(&self, row: usize) -> bool {
        self.exact && !self.at_edge && self.points.first().is_some_and(|(_, y)| y + BOX_BELOW < self.row_top(row) + TEXT_END)
    }
}

type Rows = BTreeMap<usize, Row>;
type Set = BTreeSet<usize>;

/// What one picture, or either of two, does not show.
#[derive(Debug, Clone, PartialEq, Eq)]
struct Hidden {
    /// The rows that do not read.
    unread: Set,
    /// The rows, read or not, whose text is not wholly in plain view (`PlayerShop::text_in_view`); of two pictures also those that only one read. None: not known
    /// of any.
    dim: Option<Set>,
    /// The rows that read in a picture in which something lay over the end of their text.
    over: Set,
}

impl Hidden {
    fn and_in(&self, other: &Self) -> Self {
        let dim = self.dim.as_ref().zip(other.dim.as_ref()).map(|(one, two)| &(one | two) | &(&self.unread ^ &other.unread));
        Self { unread: &self.unread | &other.unread, dim, over: &self.over | &other.over }
    }
}

/// A hover that belongs to one row.
#[derive(Debug, Clone, PartialEq)]
pub struct Tie {
    /// None when the place of the list is not known.
    pub spot: Option<Spot>,
    pub row: Row,
    pub numbers: Numbers,
    /// False when its numbers did not read, or are not the item's.
    pub fits: bool,
}

/// Which row a hover belongs to, as far as that is known.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Found {
    Row(usize),
    /// None of the rows here.
    NoRow,
    NotCertain,
    /// Not yet.
    Waiting,
}

/// One description at one place over the list, in the pictures that show it, and the rows read then or since.
#[derive(Debug, Clone, PartialEq)]
struct Hover {
    sight: Sight,
    /// The page, `Places::page`.
    page: Option<Page>,
    /// When it was last shown.
    last: f64,
    /// The row places known here before its first picture.
    before: Set,
    rows: Rows,
    /// In its last picture.
    unread: Set,
    /// The rows read in its last picture.
    latest: Rows,
    /// For each two pictures in a row, what either did not show: each such thing once, that of the last two at the end (`adds`).
    pairs: Vec<Hidden>,
    /// The row it was tied to, and whether that was sold.
    told: Option<(usize, bool)>,
    /// How many rows the page seemed to have then.
    length: usize,
    /// As `Hidden::dim`, of its last picture.
    dim: Option<Set>,
    /// The unread rows of its last two pictures that nothing lay over in either; of the one, where it has no more.
    plain: Set,
}

impl Hover {
    fn looked(&self) -> Set {
        self.sight.looked()
    }

    /// The row places that the mouse can be on, for what is told of the hover. An edge only moves a box up and to the left, so the mouse is not above or left of
    /// where the box puts it.
    fn in_question(&self) -> Set {
        if !self.sight.edge() {
            return self.looked();
        }
        let left = self.sight.points.iter().map(|(x, _)| *x).fold(f64::INFINITY, f64::min);
        let top = self.sight.points.iter().map(|(_, y)| *y).fold(f64::INFINITY, f64::min);
        self.sight.places.iter().enumerate().filter(|(_, (x, y, width, height))| x + width > left && y + height > top).map(|(i, _)| i).collect()
    }

    /// What the last picture did not show.
    fn seen(&self) -> Hidden {
        Hidden { unread: self.unread.clone(), dim: self.dim.clone(), over: self.dim.as_ref().map_or_else(Set::new, |dim| dim - &self.unread) }
    }

    /// Takes in what either of the last two pictures did not show. Python keeps it for every two pictures, so a mouse held still for an hour has a list of
    /// thousands that say the same. Which one is the last, and whether there is one that something holds for, is all that is ever asked.
    fn adds(&mut self, both: Hidden) {
        if self.pairs.last() != Some(&both) {
            self.pairs.retain(|one| *one != both);
            self.pairs.push(both);
        }
    }

    /// What the last two pictures did not show, or the last alone where the mouse moved between them. What is told rests on both: a cover seen in every other
    /// picture is one.
    fn lately(&self) -> Hidden {
        self.pairs.last().cloned().unwrap_or_else(|| self.seen())
    }

    /// Rule 6: in some two pictures nothing says that another window may lie over the list: no text of a row has something over its end (`window_shows`), and no
    /// row well above both the description and this row was unread. Such a row does not count where a window under the mouse would show: neither picture reads it
    /// (else a row may have gone, and those below it moved up), the mouse is on the rows' text, every row it can be on reads, and from the unread row down to it
    /// the text of each row is in plain view, but for the pointer's hand, and but for the hovered row where the description itself lies over it: a window begins
    /// well above its items, so it would show over the row above. `at_its_end`: as if the mouse were on the right end of this row, where it reads.
    fn clear_above(&self, row: usize, at_its_end: bool) -> bool {
        if self.pairs.is_empty() { self.clear_in(row, at_its_end, &self.seen()) } else { self.pairs.iter().any(|hidden| self.clear_in(row, at_its_end, hidden)) }
    }

    fn clear_in(&self, row: usize, at_its_end: bool, hidden: &Hidden) -> bool {
        self.no_cover_above(row, at_its_end, hidden) && !self.window_shows(row, hidden)
    }

    fn no_cover_above(&self, row: usize, at_its_end: bool, hidden: &Hidden) -> bool {
        let limit = self.sight.top.min(self.sight.row_top(row)) - ROOM;
        let is_above = |i: &&usize| self.sight.places.get(**i).is_some_and(|(_, y, _, height)| y + height < limit);
        let Some(first) = hidden.unread.iter().find(is_above) else { return true };
        let looked = self.looked();
        let Some(dim) = hidden.dim.as_ref().filter(|_| at_its_end || (self.sight.on_text() && looked.is_disjoint(&hidden.unread))) else { return false };
        let end = if at_its_end { row } else { looked.last().map_or(row, |last| row.max(*last)) + 1 };
        let itself = self.sight.lies_over(row);
        !(*first..end).any(|i| dim.contains(&i) && !(itself && i == row))
    }

    /// Whether something lies over the end of a row that reads, at or above this one, where neither the description nor the pointer's hand is: another window,
    /// which can be the one with the item under the mouse. Where the hand is not known, as in a browser's pictures, only rows well above are asked. Where an edge
    /// moved the box, it can begin 24 pixels above `top`, by the line naming the maker, which is not read: `ROOM` is as much.
    fn window_shows(&self, row: usize, hidden: &Hidden) -> bool {
        let sight = &self.sight;
        let limit = if sight.exact { sight.top - if sight.at_edge { ROOM } else { 0.0 } } else { sight.top.min(sight.row_top(row)) - ROOM };
        let itself = sight.exact && !sight.at_edge && !sight.lies_over(row);
        hidden.over.iter().any(|i| (*i < row && sight.row_top(*i) + TEXT_END <= limit) || (itself && *i == row))
    }

    /// The unread rows that nothing but the description lies over in the last two pictures. Where it lies over the row under the mouse, the row above says that no
    /// window does.
    fn stays_plain(&self) -> Set {
        let dim = self.lately().dim;
        let above_is_clear = |i: usize| i.checked_sub(1).is_some_and(|above| dim.as_ref().is_some_and(|dim| !dim.contains(&above)));
        let under = self.unread.iter().copied().filter(|i| above_is_clear(*i) && self.sight.lies_over(*i));
        self.plain.iter().copied().chain(under).collect()
    }

    /// The place of the row it belongs to (rules 3, 4 and 6); or why that is not known.
    fn row(&self) -> Found {
        let looked = self.looked();
        if looked.is_empty() {
            return Found::NoRow;
        }
        if !looked.iter().all(|i| self.rows.contains_key(i)) {
            return Found::Waiting;
        }
        let numbers = &self.sight.numbers;
        let may_be = |i: &usize| self.rows.get(i).is_some_and(|row| numbers.may_be(row));
        if self.sight.exact {
            // Rows lie apart, so a pixel or two makes no other row of it
            return looked.first().filter(|row| may_be(row) && self.clear_above(**row, false)).map_or(Found::NoRow, |row| Found::Row(*row));
        }
        // Every row is given as for sale, and by its place instead of its price: a sold row is a row like any other, and two alike rows are two
        let place = |(i, place): (usize, &(f64, f64, f64, f64))| match self.rows.get(&i) {
            None => Place::new(*place),
            Some(row) => Place { name: Some(row.name.clone()), price: Some(i as f64), equip: needs_hover(&row.name), ..Place::new(*place) },
        };
        let places: Vec<Place> = self.sight.places.iter().enumerate().map(place).collect();
        let names: BTreeSet<&str> = match numbers.named() {
            Some(name) => BTreeSet::from([name]),
            None => looked.iter().filter(|i| may_be(i)).filter_map(|i| self.rows.get(i)).map(|row| row.name.as_str()).collect(),
        };
        let found: Vec<usize> = names.into_iter().filter_map(|name| pairing::pair(&self.sight.points, &places, name)).collect();
        match found.as_slice() {
            [row] if self.clear_above(*row, false) => Found::Row(*row),
            [_] => Found::NoRow,
            _ if looked.iter().any(may_be) => Found::NotCertain,
            _ => Found::NoRow,
        }
    }

    /// The rows the mouse can be on, and their page. At an edge nothing says which.
    fn rows_of(&self) -> OnRows {
        (if self.sight.edge() { Set::new() } else { self.looked() }, self.page)
    }
}

/// The rows the mouse can be on, and their page.
pub type OnRows = (BTreeSet<usize>, Option<Page>);

/// What a picture of the shop says of a description.
#[derive(Debug, Clone, PartialEq)]
pub enum Open {
    /// None is open.
    None,
    /// The picture does not say whether one is.
    NotSeen,
    Sight(Box<Sight>),
}

/// One new picture of the shop, for `Places::look`.
#[derive(Debug, Clone)]
pub struct Picture<'a> {
    pub now: f64,
    pub rows: &'a [Option<Row>],
    pub open: Open,
    /// The rows, read or not, whose text is wholly in plain view, but for the pointer's hand; None where that is not known.
    pub in_view: Option<BTreeSet<usize>>,
    /// Those that nothing lies over although they do not read.
    pub plain: BTreeSet<usize>,
}

/// For what is told alone, while a description is an old one: whether the page was turned.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Turn {
    Turned,
    Perhaps,
}

/// The page whose rows can be under the mouse, and the list it is of (`Places::told_page`).
type Told = (i64, Option<Page>);

/// The last description seen, with the page, the rows read and `told_page` then.
#[derive(Debug, Clone)]
struct ShownThen {
    sight: Sight,
    page: Option<Page>,
    rows: Rows,
    told: Told,
}

/// The last two of the pictures of a page.
type LastTwo = Vec<Set>;

fn keep_two<T>(list: &mut Vec<T>, one: T) {
    list.push(one);
    if list.len() > 2 {
        list.remove(0);
    }
}

type Shared = Rc<RefCell<Hover>>;

/// What was read on each page of the list, and the hovers that wait for their row. The `ShopSlots` that are given say which page is shown, and when the list may
/// be another one; then all is forgotten (rule 5).
#[derive(Debug, Default)]
pub struct Places {
    // `forget` leaves these six
    shown_then: Option<ShownThen>,
    /// For how many pictures none was open since.
    without: usize,
    /// What a description says that was there before the rows changed under it.
    old: Option<Numbers>,
    /// In how many pictures it was seen since then.
    olds: usize,
    /// And whether a row did change then, or a page was turned; else only the bar began or ceased to read.
    changed: bool,
    /// While `old` is set: whether the page was turned, or only perhaps; None where it was not.
    turn: Option<Turn>,

    /// The number of the list (`ShopSlots::number`).
    list: Option<i64>,
    /// The page when the bar was last read, and when that was.
    page_read: Option<Page>,
    read: f64,
    known: BTreeMap<Page, Rows>,
    /// The description in the last picture.
    hover: Option<Shared>,
    waiting: Vec<Shared>,
    /// When a description of the list itself was last seen.
    listed: f64,
    // For what is told alone: what the last two pictures without a description did not read, by page, and whether they read the bar; how many rows the page had
    // when it last did, and whether a picture since showed that it was turned
    bare: BTreeMap<Page, LastTwo>,
    bars: Vec<bool>,
    /// The unread rows of the last picture that nothing lies over.
    in_plain: Set,
    /// And those of the pictures in `bare`.
    plain: BTreeMap<Page, LastTwo>,
    length: usize,
    turned: bool,
    /// Why the description in the last picture has made no check, as far as that is known.
    pub why: Option<Why>,
    /// The row it belongs to, and its slot.
    pub found: Option<(Row, Option<Spot>)>,
    /// Whether these two speak of two pictures: one alone says nothing.
    pub sure: bool,
    /// Where `why` is None and no check was made.
    pub untold: Option<Untold>,
    /// The page in the last picture, None when not known.
    pub page: Option<Page>,
}

/// The two places that differ in what they show: `kind` in Python's module `checks`, with the bundle as it stands there.
fn differs(one: &Rows, other: &Rows) -> bool {
    one.iter().any(|(i, row)| other.get(i).is_some_and(|other| kind(other) != kind(row)))
}

impl Places {
    pub fn forget(&mut self, slots: &ShopSlots) {
        *self = Self {
            shown_then: self.shown_then.take(),
            without: self.without,
            old: self.old.take(),
            olds: self.olds,
            changed: self.changed,
            turn: self.turn,
            list: Some(slots.number),
            ..Self::default()
        };
    }

    fn say_nothing(&mut self) {
        (self.why, self.found, self.sure, self.untold) = (None, None, false, None);
    }

    /// Takes in where the list is, and forgets what is no longer true.
    fn see(&mut self, slots: &ShopSlots, now: f64) {
        if self.list != Some(slots.number) {
            self.forget(slots);
        }
        self.page = slots.page;
        if slots.read {
            if self.page_read.is_some() && self.page_read != self.page {
                // Turned: a hover since the bar was last read can be of either page
                let read = self.read;
                self.waiting.retain(|hover| hover.borrow().last <= read);
            }
            (self.page_read, self.read) = (self.page, now);
        }
    }

    /// Takes in one new picture of the shop, and gives the hovers that are now known to belong to a row.
    pub fn look(&mut self, slots: &ShopSlots, picture: Picture<'_>) -> Vec<Tie> {
        let Picture { now, rows, open, in_view, plain } = picture;
        // Before anything: a later description brings none back
        let listed = self.listed;
        self.waiting.retain(|hover| !over(&hover.borrow(), now, listed));
        self.see(slots, now);
        self.in_plain = plain;
        let read: Rows = rows.iter().enumerate().filter_map(|(i, row)| Some((i, row.clone()?))).collect();
        let every: Set = (0..rows.len()).collect();
        let unread: Set = every.iter().copied().filter(|i| !read.contains_key(i)).collect();
        let dim = in_view.map(|in_view| &every - &in_view);
        // The page is shorter than it seemed during a hover: covered empty places, or a row that nobody read went and those below it moved up
        let page = self.page;
        let too_long = |hover: &Shared| hover.borrow().page == page && hover.borrow().length > rows.len();
        self.waiting.retain(|hover| !too_long(hover));
        if self.hover.as_ref().is_some_and(too_long) {
            self.hover = None;
        }
        // While the place of the list is not known, nothing read is kept, and a hover has only its own two pictures
        let before: Set = page.and_then(|page| self.known.get(&page)).map(|known| known.keys().copied().collect()).unwrap_or_default();
        let known = match page {
            Some(page) => {
                let known = self.known.entry(page).or_default();
                known.extend(read.clone());
                known.clone()
            }
            None => read.clone(),
        };
        for hover in &self.waiting {
            let hover = &mut *hover.borrow_mut();
            if hover.page == page {
                hover.rows.extend(read.clone());
            }
        }
        let mut last = self.hover.take();
        self.note(slots, &open, rows.len(), &read, &unread);
        self.follow(slots, &open, &read);
        if self.old.is_some() {
            last = None;
        }
        if let Open::Sight(sight) = open {
            // Else the list scrolled between the two
            let goes_on = |last: &Hover| last.sight == *sight && last.page == page && !differs(&read, &last.latest);
            let going_on = last.clone().filter(|last| goes_on(&last.borrow()));
            let hover = match going_on {
                Some(same) => {
                    {
                        let last = &mut *same.borrow_mut();
                        let was = last.seen();
                        if page.is_none() {
                            // The list may have scrolled unseen, so a row counts only when it reads alike in both
                            last.rows = read.iter().filter(|(i, _)| last.latest.contains_key(i)).map(|(i, row)| (*i, row.clone())).collect();
                        } else {
                            last.rows.extend(read.clone());
                        }
                        last.plain = &last.plain & &self.in_plain;
                        (last.last, last.unread, last.dim, last.latest) = (now, unread, dim, read);
                        let both = was.and_in(&last.seen());
                        last.adds(both);
                    }
                    if !self.waiting.iter().any(|hover| Rc::ptr_eq(hover, &same) || *hover.borrow() == *same.borrow()) {
                        self.waiting.push(Rc::clone(&same));
                    }
                    same
                }
                None => Rc::new(RefCell::new(Hover {
                    sight: *sight,
                    page,
                    last: now,
                    before,
                    rows: read.clone(),
                    unread,
                    latest: read,
                    pairs: Vec::new(),
                    told: None,
                    length: rows.len(),
                    dim,
                    plain: self.in_plain.clone(),
                })),
            };
            if of_the_list(&hover.borrow(), &known) {
                self.listed = now;
            }
            self.hover = Some(hover);
        }
        let mut ties = Vec::new();
        self.waiting.retain(|hover| {
            let hover = &mut *hover.borrow_mut();
            // Rule 2: moved by the edge, the box does not say where the mouse is
            let found = if hover.sight.edge() { Found::NoRow } else { hover.row() };
            if let Found::Row(number) = found
                && let Some(row) = hover.rows.get(&number)
                && hover.told != Some((number, row.sold))
            {
                let numbers = hover.sight.numbers.clone();
                ties.push(Tie { spot: hover.page.map(|page| Spot { page, row: number }), row: row.clone(), fits: numbers.fit(&row.name), numbers });
                hover.told = Some((number, row.sold));
            }
            found == Found::Waiting && hover.page.is_some()
        });
        self.say(last);
        ties
    }

    /// A page turned under the mouse leaves the old description for a moment: it belongs to no row until it is gone or says something else. One that was only not
    /// seen is not gone. A scroll bar that comes into view again with the page that it showed last has turned none, if the box moved with the mouse and the row
    /// under it reads: so it is where the mouse goes to the right end of a row, and the box leaves the bar. Else it says nothing, as when a window of the game
    /// closes. Where an edge has moved the box, the pointer can hide its dot, and it looks like none is open: such a one is gone after two pictures.
    fn follow(&mut self, slots: &ShopSlots, open: &Open, read: &Rows) {
        let sight = match open {
            Open::NotSeen => return,
            Open::None => {
                self.without += 1;
                if self.shown_then.as_ref().is_none_or(|shown| !shown.sight.at_edge) || self.without > 1 {
                    (self.shown_then, self.old, self.turn) = (None, None, None);
                }
                return;
            }
            Open::Sight(sight) => sight,
        };
        let told = self.told_page(slots);
        if self.old.as_ref().is_some_and(|old| *old != sight.numbers) {
            (self.old, self.turn) = (None, None);
        } else if let Some(then) = self.shown_then.as_ref().filter(|then| then.sight.numbers == sight.numbers) {
            let changed = differs(read, &then.rows);
            let looked = sight.looked();
            let came_out = then.sight.place != sight.place && !looked.is_empty() && looked.iter().all(|i| read.contains_key(i));
            let both_known = then.page.is_some() && self.page.is_some();
            if !changed && came_out && then.page.is_none() && self.page.is_some() && then.told == told {
                if self.turn.is_none() && !self.changed {
                    self.old = None;
                }
            } else if then.page != self.page || changed {
                self.changed = changed || both_known || (self.old.is_some() && self.changed);
                // A bar that only began or ceased to read has turned no page. While it did not read, one can have been turned unseen
                if both_known {
                    self.turn = Some(Turn::Turned);
                } else if then.told != told {
                    self.turn = self.turn.or(Some(Turn::Perhaps));
                }
                (self.old, self.olds) = (Some(sight.numbers.clone()), 0);
            }
        }
        self.olds += usize::from(self.old.is_some());
        self.shown_then = Some(ShownThen { sight: Sight::clone(sight), page: self.page, rows: read.clone(), told });
        self.without = 0;
    }

    /// Keeps what `say` asks for: what stays unread also with the mouse away, and whether the page is still the one of the bar's last reading.
    fn note(&mut self, slots: &ShopSlots, open: &Open, length: usize, read: &Rows, unread: &Set) {
        if *open == Open::None {
            keep_two(&mut self.bars, slots.read);
            if let Some(page) = self.page {
                keep_two(self.bare.entry(page).or_default(), unread.clone());
                keep_two(self.plain.entry(page).or_default(), self.in_plain.clone());
            }
        }
        if slots.read {
            (self.length, self.turned) = (length, false);
        } else if let (None, Some(page)) = (self.page, self.page_read) {
            self.turned = self.turned || length != self.length || self.known.get(&page).is_some_and(|before| differs(read, before));
        }
    }

    /// The page whose rows can be under the mouse: the one shown, or, while that is not known, the one before, as far as no picture speaks against it.
    fn last_page(&self) -> Option<Page> {
        if self.page.is_some() || self.turned { self.page } else { self.page_read }
    }

    /// That page and the list it is of, to be compared with those of another picture.
    fn told_page(&self, slots: &ShopSlots) -> Told {
        (slots.number, self.last_page())
    }

    /// Whether the description in the last picture can be an old one, of another page, as far as `one_row` knows.
    pub fn perhaps_turned(&self) -> bool {
        self.turn == Some(Turn::Perhaps)
    }

    /// Works out what can be said of the description in the last picture; `last` is the one in the picture before, unless that belongs to no row. It decides
    /// nothing.
    fn say(&mut self, last: Option<Shared>) {
        self.say_nothing();
        let Some(shared) = self.hover.clone() else { return };
        let hover = &*shared.borrow();
        // The same item, though the mouse moved or the bar came into view
        let again = last.filter(|last| !Rc::ptr_eq(last, &shared) && last.borrow().sight.numbers == hover.sight.numbers);
        let moved = again.as_ref().filter(|last| last.borrow().sight.place != hover.sight.place).cloned();
        self.sure = !hover.pairs.is_empty() || again.is_some() || self.old.is_some();
        if !hover.sight.numbers.needs_check() {
            return;
        }
        if self.old.is_some() && self.olds >= STAYS && self.may_be_here(hover) {
            // It belongs to no row until it is gone; for one picture the game shows it so itself
            self.why = Some(if self.changed { Why::ListChanged } else { self.page_why() });
        }
        if hover.pairs.is_empty() && moved.is_none() {
            let one = self.old.is_none() || self.olds < STAYS;
            self.untold = self.why.is_none().then_some(if one { Untold::OnePicture } else { Untold::NoRow });
            return;
        }
        let found = if hover.sight.edge() { Found::NoRow } else { hover.row() };
        if let Found::Row(number) = found {
            self.found = hover.rows.get(&number).map(|row| (row.clone(), hover.page.map(|page| Spot { page, row: number })));
        }
        let plain = moved.as_ref().map_or_else(|| hover.stays_plain(), |last| &hover.stays_plain() & &last.borrow().stays_plain());
        self.why = self.why_of(hover, found, &plain);
        if let Some(last) = moved {
            // These hold wherever the mouse is on that row
            let holds = match self.why {
                Some(Why::StatsUnread | Why::StatsUnfit | Why::HoldTheEnd | Why::RowAbove | Why::WindowOver | Why::RowUnreadable | Why::PageUnreadable) => true,
                Some(Why::Edge) => last.borrow().sight.edge(),
                Some(Why::RowCovered) => self.waits(&hover.sight.numbers, &hover.rows_of()),
                _ => false,
            };
            if !holds {
                let still = !matches!(self.why, None | Some(Why::Edge)) || (self.found.is_some() && hover.page.is_some());
                self.why = still.then_some(Why::MouseMoved);
            }
        }
        let untold = || if self.may_be_here(hover) { Untold::NeverSeen } else { Untold::NoRow };
        self.untold = (self.why.is_none() && self.found.is_none()).then(untold);
    }

    fn known_on(&self, page: Option<Page>) -> Option<&Rows> {
        self.known.get(&page?)
    }

    /// The row at this place, as the hover read it or as it was known before.
    fn row_of<'a>(&'a self, hover: &'a Hover, i: usize) -> Option<&'a Row> {
        hover.rows.get(&i).or_else(|| self.known_on(self.last_page())?.get(&i))
    }

    /// Whether a row at this place can be the item's, as far as is known.
    fn may_be(&self, hover: &Hover, i: usize) -> bool {
        self.row_of(hover, i).is_none_or(|row| hover.sight.numbers.may_be(row))
    }

    /// Whether a row in question can be the item's, as far as is known.
    fn may_be_here(&self, hover: &Hover) -> bool {
        hover.in_question().into_iter().any(|i| self.may_be(hover, i))
    }

    /// Why the page is not known: whether the bar did not read in the last two pictures without a description either.
    fn page_why(&self) -> Why {
        if self.bars.len() < 2 || self.bars.contains(&true) { Why::PageUnknown } else { Why::PageUnreadable }
    }

    /// The rows that both of the last two pictures without a description have, of what was kept of this page; None when there were not two.
    fn in_both(&self, kept: &BTreeMap<Page, LastTwo>) -> Option<Set> {
        match kept.get(&self.last_page()?)?.as_slice() {
            [one, two] => Some(one & two),
            _ => None,
        }
    }

    /// Why this hover makes no check, whatever is checked already (`analyzer` knows that); None where no row in question can be the item's, as with a piece of the
    /// player's own inventory. What is wrong with the numbers comes first: nothing done about the row would help then. Where the row, or the scroll bar, did not
    /// read in the last two pictures without a description either, it says so: to move the mouse away would do nothing. But of a row that something may have
    /// covered then, or lies over now, it says nothing: mostly the player's own inventory lies over it, and the item is in there. `plain`: the unread rows that
    /// nothing lies over now.
    fn why_of(&self, hover: &Hover, found: Found, plain: &Set) -> Option<Why> {
        let (numbers, edge) = (&hover.sight.numbers, hover.sight.edge());
        let mut never = self.in_both(&self.bare).unwrap_or_default();
        never.retain(|i| !hover.rows.contains_key(i));
        let unreadable = self.in_both(&self.plain).map(|both| &(&never & &both) & plain).unwrap_or_default();
        let question = hover.in_question();
        let hidden = |i: &usize| never.contains(i) && !unreadable.contains(i);
        let possible: Set = question.iter().copied().filter(|i| !hidden(i) && self.may_be(hover, *i)).collect();
        if possible.is_empty() {
            return None;
        }
        let asked: Set = question.into_iter().filter(|i| edge || hover.clear_above(*i, false)).collect();
        if !numbers.read() {
            return Some(Why::StatsUnread);
        }
        if numbers.named().is_some_and(|name| !numbers.fit(name)) {
            return Some(Why::StatsUnfit);
        }
        if possible.is_subset(&never) {
            return Some(Why::RowUnreadable);
        }
        let left = &possible - &never;
        let looked = hover.looked();
        if left.is_disjoint(&asked) {
            let lately = hover.lately();
            if left.iter().all(|i| hover.window_shows(*i, &lately)) {
                return Some(Why::WindowOver);
            }
            // Only where the hand is found: elsewhere, as in a browser's pictures, it is a cover like any other, and no place on the row would count
            let elsewhere = hover.sight.exact && !hover.sight.at_the_end() && (!hover.sight.on_text() || !looked.is_disjoint(&hover.unread));
            return Some(if elsewhere && left.iter().any(|i| hover.clear_above(*i, true)) { Why::HoldTheEnd } else { Why::RowAbove });
        }
        if edge {
            return Some(Why::Edge);
        }
        match found {
            Found::Row(_) => hover.page.is_none().then(|| self.page_why()), // its check, if it has one, is of no slot
            Found::Waiting if !asked.iter().any(|i| hover.rows.get(i).is_some_and(|row| numbers.may_be(row))) => {
                if !looked.is_disjoint(&never) {
                    (!looked.is_disjoint(&unreadable)).then_some(Why::RowUnsure)
                } else {
                    Some(if hover.page.is_none() { self.page_why() } else { Why::RowCovered })
                }
            }
            Found::NoRow => None,
            Found::Waiting | Found::NotCertain => Some(Why::RowUnsure),
        }
    }

    /// The description in the last picture, and the rows it can be of.
    pub fn shown(&self) -> Option<(Numbers, OnRows)> {
        let hover = self.hover.as_ref()?.borrow();
        Some((hover.sight.numbers.clone(), hover.rows_of()))
    }

    /// What the last picture showed of the hover, for a report: rows by their number in sight, from 1. None without a description.
    pub fn seen(&self) -> Option<Object> {
        let hover = self.hover.as_ref()?.borrow();
        let sight = &hover.sight;
        let mouse = if sight.exact {
            "hand"
        } else if sight.edge() {
            "edge"
        } else {
            "box"
        };
        let numbers = |rows: Vec<usize>| -> Json { rows.into_iter().map(|i| Json::Whole(i as i64 + 1)).collect() };
        let in_view = (0..sight.places.len()).filter(|i| hover.dim.as_ref().is_some_and(|dim| !dim.contains(i))).collect();
        let found = Object::new().with("stats_read", sight.numbers.read()).with("mouse", mouse).with("page", self.page.map(|page| page.to_string()));
        let found = found.with("rows_in_question", numbers(hover.in_question().into_iter().collect()));
        Some(found.with("rows_not_read", numbers(hover.unread.iter().copied().collect())).with("rows_with_text_in_view", numbers(in_view)))
    }

    /// The one row that the description in the last picture can belong to, by all that was read on its page now or before, with its slot: for what is told alone.
    /// None where a row in question was never read, where two can be the item's, where another window may lie there, or where the description is an old one (see
    /// `perhaps_turned` too). Where neither the name nor the numbers read, only a mouse on a single row says which it is.
    pub fn one_row(&self) -> Option<(Row, Spot)> {
        let hover = self.hover.as_ref()?.borrow();
        let page = self.last_page().filter(|_| self.turn != Some(Turn::Turned))?;
        let (numbers, mut asked) = (&hover.sight.numbers, hover.in_question());
        let row = |i: &usize| hover.latest.get(i).or_else(|| self.known.get(&page)?.get(i));
        if !asked.iter().all(|i| row(i).is_some()) || (numbers.named().is_some() && !numbers.needs_check()) {
            return None;
        }
        if numbers.named().is_some() || numbers.read() {
            asked.retain(|i| row(i).is_some_and(|row| numbers.may_be(row)));
        } else {
            hover.page?;
        }
        let found = only(&asked)?;
        let its_row = row(&found)?;
        hover.clear_above(found, false).then(|| (its_row.clone(), Spot { page, row: found }))
    }

    /// The one row in question, with its slot, where the name did not read and the numbers are of no such piece: they speak against its check. None as for
    /// `one_row`.
    pub fn unfit_row(&self) -> Option<(Row, Spot)> {
        let hover = self.hover.as_ref()?.borrow();
        let page = hover.page.filter(|_| self.turn.is_none())?;
        let numbers = &hover.sight.numbers;
        if numbers.named().is_some() || !numbers.read() {
            return None;
        }
        let found = only(&hover.in_question())?;
        let row = self.known.get(&page)?.get(&found)?;
        (!numbers.may_be(row) && hover.clear_above(found, false)).then(|| (row.clone(), Spot { page, row: found }))
    }

    /// The one slot in question, where its row was never read here and the page is known: for what is told alone. None as for `one_row`.
    pub fn unread_slot(&self) -> Option<Spot> {
        let hover = self.hover.as_ref()?.borrow();
        let page = hover.page.filter(|_| self.turn.is_none())?;
        let found = only(&hover.in_question())?;
        let never = !self.known.get(&page)?.contains_key(&found);
        (never && hover.clear_above(found, false)).then_some(Spot { page, row: found })
    }

    /// The row read last in this slot, or None.
    pub fn row_at(&self, spot: Spot) -> Option<&Row> {
        self.known.get(&spot.page)?.get(&spot.row)
    }

    /// Whether a hover with these numbers over these rows waits for one of them to be read.
    pub fn waits(&self, numbers: &Numbers, rows: &OnRows) -> bool {
        self.waiting.iter().any(|hover| hover.borrow().sight.numbers == *numbers && hover.borrow().rows_of() == *rows)
    }

    /// The rows known here, with their slots, that the description in the last picture can belong to; while the page is not known, those of the one before.
    pub fn concerned(&self) -> Vec<(Row, Spot)> {
        let (Some(hover), Some(page)) = (&self.hover, self.last_page()) else { return Vec::new() };
        let (hover, known) = (hover.borrow(), self.known.get(&page));
        let row = |i: usize| known?.get(&i).filter(|row| hover.sight.numbers.may_be(row)).map(|row| (row.clone(), Spot { page, row: i }));
        hover.in_question().into_iter().filter_map(row).collect()
    }
}

/// The only one of these, if there is just one.
fn only(places: &Set) -> Option<usize> {
    places.first().copied().filter(|_| places.len() == 1)
}

/// Rule 5: whether the time of a row still missing is over. One known here before the hover has it from the last picture with a description of the list, so that
/// rows can be hovered one after another.
fn over(hover: &Hover, now: f64, listed: f64) -> bool {
    let since = |i: &usize| if hover.before.contains(i) { hover.last.max(listed) } else { hover.last };
    hover.looked().iter().filter(|i| !hover.rows.contains_key(i)).any(|i| now - since(i) > WAIT + HAIR)
}

/// Whether the description has the name of a row known at its place, with no unread row well above. A window over the list seldom shows one that has.
fn of_the_list(hover: &Hover, known: &Rows) -> bool {
    let Some(name) = hover.sight.numbers.named() else { return false };
    let under = |place: (f64, f64, f64, f64)| hover.sight.points.iter().any(|point| pairing::holds(&Place::new(place), *point));
    let is_named = |i: &usize| known.get(i).is_some_and(|row| pairing::shows(&row.name, name));
    let named: Vec<usize> = hover.sight.places.iter().enumerate().filter(|(_, place)| under(**place)).map(|(i, _)| i).filter(is_named).collect();
    let seen = hover.seen();
    !named.is_empty() && named.into_iter().all(|i| hover.clear_in(i, false, &seen))
}

#[cfg(test)]
mod tests {
    use super::{Hidden, Hover, Numbers, Rows, Set, Sight, pairing};
    use crate::checks::Check;

    fn stats(dex: i64) -> Vec<(String, i64, i64)> {
        vec![("DEX".to_owned(), dex, dex - 6), ("Weapon Def.".to_owned(), 83, 0)]
    }

    /// As `test_a_check_is_spoken_against_only_by_what_both_know`: the (+N) and the gender are read with the name. None is "not read" where the (+N) is None,
    /// and else "no gender"; a (+0) is "no (+N)".
    #[test]
    fn a_check_is_spoken_against_only_by_what_both_know() {
        type Said = (Option<i64>, Option<&'static str>);
        let numbers = |name: Option<&str>, (improved, gender): Said, dex: i64, slots| Numbers {
            name: name.map(str::to_owned),
            improved,
            gender: gender.map(str::to_owned),
            type_shown: None,
            stats: Some(stats(dex)),
            slots: Some(slots),
        };
        let check = |(improved, gender): Said| {
            let gender = gender.map(str::to_owned);
            Check {
                name: "Blue Avenger".to_owned(),
                id: None,
                price: 1_200_000,
                per_bundle: 1,
                stats: stats(9),
                slots: 0,
                improved,
                gender,
                type_shown: None,
                read: 1.0,
                sold: false,
                ended: None,
                spot: None,
                sold_here: false,
            }
        };
        let agree = |here: Said, there: Said| numbers(here.0.map(|_| "Blue Avenger"), here, 9, 0).agree(&check(there));
        let unread = (None, None);
        assert!(agree(unread, unread) && agree((Some(6), None), unread) && agree((Some(0), Some("M")), unread) && agree(unread, (Some(6), Some("M"))));
        let every = [(Some(6), None), (Some(0), None), (Some(6), Some("M")), (Some(0), Some("F"))];
        for one in every {
            for other in every {
                assert_eq!(agree(one, other), one == other);
            }
        }
        let six = (Some(6), None);
        let nothing_read = Numbers { stats: None, slots: None, ..numbers(Some("Blue Avenger"), six, 9, 0) };
        assert!(!numbers(Some("Blue Avenger"), six, 6, 0).agree(&check(unread)) && !numbers(None, unread, 9, 1).agree(&check(unread)));
        assert!(!numbers(Some("Steel Shield"), six, 9, 0).agree(&check(unread)) && nothing_read.agree(&check(unread)));
    }

    /// For an hour there is one entry for each thing that two pictures did not show, and the last stands at the end.
    #[test]
    fn a_mouse_held_still_makes_no_long_list() {
        let sight = Sight {
            points: vec![(5.0, 130.0)],
            top: 300.0,
            places: Vec::new(),
            numbers: Numbers { name: None, improved: None, gender: None, type_shown: None, stats: None, slots: None },
            at_edge: false,
            exact: false,
            place: (0.0, 0.0),
        };
        let mut hover = Hover {
            sight,
            page: None,
            last: 1.0,
            before: Set::new(),
            rows: Rows::new(),
            unread: Set::new(),
            latest: Rows::new(),
            pairs: Vec::new(),
            told: None,
            length: 0,
            dim: None,
            plain: Set::new(),
        };
        let without = |row: usize| Hidden { unread: Set::from([row]), dim: None, over: Set::new() };
        for picture in 0..14_400 {
            hover.adds(without(picture % 7 / 6)); // something lies over another row in every seventh
        }
        assert_eq!((hover.pairs.len(), hover.lately()), (2, without(14_399 % 7 / 6)));
    }

    /// As `test_rows_between_the_description_and_the_hovered_row_may_be_covered_by_it`: row 0 is not read, and ends at 36. A box that reaches up to it can cover it.
    #[test]
    fn rows_between_the_description_and_the_hovered_row_may_be_covered_by_it() {
        for (top, clear) in [(300.0, false), (50.0, true)] {
            let places = [0.0, 40.0, 80.0, 120.0].map(|y| (0.0, y, 199.0, 36.0)).to_vec();
            let numbers = Numbers { name: None, improved: None, gender: None, type_shown: None, stats: None, slots: None };
            let sight = Sight { points: vec![(5.0, 130.0)], top, places, numbers, at_edge: false, exact: false, place: (0.0, 0.0) };
            let nothing = Set::new();
            let hover = |unread: Set| Hover {
                sight: sight.clone(),
                page: Some(super::Page::Top),
                last: 1.0,
                before: nothing.clone(),
                rows: Rows::new(),
                unread,
                latest: Rows::new(),
                pairs: Vec::new(),
                told: None,
                length: 0,
                dim: None,
                plain: nothing.clone(),
            };
            assert!(pairing::looked_at((5.0, 130.0), &sight.places.iter().copied().map(pairing::Place::new).collect::<Vec<_>>()).contains(&3));
            assert_eq!((hover(Set::from([0])).clear_above(3, false), hover(nothing.clone()).clear_above(3, false)), (clear, true));
        }
    }
}
