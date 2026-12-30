//! Where the dock, the notices and the cards stand. Follows "placement" in `leafpeek/host/overlay_layout.py`.

use std::collections::{BTreeMap, BTreeSet};
use std::rc::Rc;

use crate::keep_out::{COLUMN_TOP, HOLD, Held, MinimapPicture, band_of};
use crate::sizes::largest;
use crate::{KeepOut, Rect, Size, Sizes, Steady, beside_the_minimap};

/// Places in interface pixels. The dock stands this far from the top, and right of the minimap, or here when there is none.
pub const DOCK_Y: f64 = 6.0;
pub const DOCK_FALLBACK_X: f64 = 182.0;
const DOCK_AFTER_MINIMAP: f64 = 10.0;

/// The dock's left edge where nothing is in its way, in pixels of the picture.
pub fn dock_x(minimap_right: Option<f64>, sizes: &Sizes) -> f64 {
    minimap_right.map_or(DOCK_FALLBACK_X * sizes.u, |right| right + DOCK_AFTER_MINIMAP * sizes.u)
}

/// The cards' first column.
const COLUMN_X: f64 = 8.0;
/// The chat box: how high and how wide it may be. A column right of it runs down to the band.
const CHAT: f64 = 150.0;
const CHAT_WIDTH: f64 = 500.0;
/// The most lines that a card shows, and the fewest that it shrinks to in a short column.
pub const MOST_LINES: usize = 14;
const FEWEST_LINES: usize = 4;
/// How far a sum of sizes may pass a limit because of rounding.
const HAIR: f64 = 1e-6;

/// How high a card is when it shows at most so many lines.
pub type Height<'a> = Rc<dyn Fn(usize) -> f64 + 'a>;

/// A card to place.
#[derive(Clone)]
pub struct CardBox<'a> {
    pub name: String,
    pub width: f64,
    pub height: Height<'a>,
    /// Its height with "N more" open: its "Fewer" button in place of "N more".
    pub open_height: Height<'a>,
    /// Its lines, as the cap counts them.
    pub units: usize,
    pub folded: bool,
    pub more_open: bool,
    /// Where the player dragged it.
    pub dragged: Option<(f64, f64)>,
    /// The player unfolded it while it was folded for want of room: it is placed open, dimmed if need be.
    pub unfold: bool,
}

impl CardBox<'_> {
    /// The fewest lines that it shows open: 4, or all when it has fewer, at least 1.
    fn fewest(&self) -> usize {
        self.units.clamp(1, FEWEST_LINES)
    }

    /// The most lines that it shows with "N more" closed.
    fn most(&self) -> usize {
        self.units.clamp(1, MOST_LINES)
    }

    /// Its height at this cap, as it is drawn: with "N more" open or not.
    fn drawn_height(&self, opened: bool, cap: usize) -> f64 {
        if opened { (self.open_height)(cap) } else { (self.height)(cap) }
    }

    /// The key under which its height is held: also whether the player opened its "N more". Not whether that is drawn open, which changes as its lines
    /// cross its cap: the height would then change with each picture and never be held.
    fn key(&self) -> HeightKey {
        HeightKey { name: self.name.clone(), of: HeightOf::Drawn { folded: self.folded, more_open: self.more_open } }
    }
}

#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
struct HeightKey {
    name: String,
    of: HeightOf,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum HeightOf {
    Drawn {
        folded: bool,
        more_open: bool,
    },
    /// Of its fewest lines, by which it is judged whether it fits.
    Least,
    /// While it is drawn dimmed for want of any place.
    Dimmed,
}

fn least_key(name: &str) -> HeightKey {
    HeightKey { name: name.to_string(), of: HeightOf::Least }
}

/// Where something is drawn, and how.
#[derive(Debug, Clone, PartialEq)]
pub struct Placed {
    pub rect: Rect,
    pub dimmed: bool,
    /// The most lines that the card shows.
    pub cap: usize,
    /// Folded to its title bar because the open card had no free place.
    pub folded: bool,
    /// "N more" is open with more lines than the card shows closed here: drawn with "Fewer".
    pub opened: bool,
}

impl Placed {
    pub(crate) fn at(rect: Rect, dimmed: bool) -> Self {
        Self { rect, dimmed, cap: MOST_LINES, folded: false, opened: false }
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct Placement {
    pub dock: Placed,
    pub notices: Option<Placed>,
    /// By the card's name.
    pub cards: BTreeMap<String, Placed>,
}

/// What is to be placed in one picture.
pub struct ToPlace<'a> {
    pub picture: Size,
    pub keep: &'a [KeepOut],
    pub sizes: &'a Sizes,
    /// The dock's width and height, and where the player dragged it.
    pub dock: (f64, f64),
    pub dock_dragged: Option<(f64, f64)>,
    pub minimap_right: Option<f64>,
    /// The notices' width and height.
    pub notices: Option<(f64, f64)>,
    pub cards: &'a [CardBox<'a>],
    /// The open settings window, which only the notices keep clear of.
    pub window: Option<Rect>,
    pub now: f64,
}

#[derive(Debug, Clone)]
struct Column {
    x: f64,
    /// Where the next card goes; None before the first.
    cursor: Option<f64>,
    widest: f64,
}

impl Column {
    fn at(x: f64) -> Self {
        Self { x, cursor: None, widest: 0.0 }
    }
}

/// Which end of a column counts.
#[derive(Debug, Clone, Copy, PartialEq)]
enum End {
    /// Above the room for the chat box where the column reaches over that, else the band.
    Column,
    /// The band everywhere: the last resort of a title bar that has no place before its column's end. The chat box is not read; the band, where a card
    /// with no place at all would be drawn dimmed, is.
    Band,
}

/// What is the same for all cards of one picture.
struct Ground<'a> {
    sizes: &'a Sizes,
    picture: Size,
    band: f64,
    /// What was placed or kept clear before the cards. The cards in a column never push its end down: counted, they moved it with each card, so that
    /// title bars could be stacked past a chat-box column's end.
    fixed: Vec<Rect>,
    now: f64,
}

impl Ground<'_> {
    /// Where a column ends for a card `w` wide; never above its top and a title bar.
    fn end(&self, end: End, column: &Column, w: f64) -> f64 {
        let u = self.sizes.u;
        let chat = if end == End::Column && column.x < CHAT_WIDTH * u { CHAT * u } else { 0.0 };
        f64::max(self.band - chat, self.top(column, w, &self.fixed) + self.sizes.bar)
    }

    /// A column's top: below any area or item that reaches lower across the column's width from above. Follows `_start`.
    fn top(&self, column: &Column, w: f64, obstacles: &[Rect]) -> f64 {
        let mut top = COLUMN_TOP * self.sizes.u;
        let mut changed = true;
        while changed {
            changed = false;
            for r in obstacles {
                if r.x < column.x + w && column.x < r.right() && r.y <= top && top < r.bottom() + self.sizes.gap {
                    top = r.bottom() + self.sizes.gap;
                    changed = true;
                }
            }
        }
        top
    }

    /// Where the column after the last one starts: right of its widest card, or, when it holds none (the card that it was opened for did not fit),
    /// right of what kept that card out of it between the column's top and the band.
    fn next_x(&self, last: &Column, w: f64, obstacles: &[Rect]) -> f64 {
        if last.widest != 0.0 {
            return last.x + last.widest + self.sizes.gap;
        }
        let meeting = obstacles.iter().filter(|r| r.x < last.x + w && last.x < r.right() && r.bottom() > COLUMN_TOP * self.sizes.u && r.y < self.band);
        meeting.map(Rect::right).fold(last.x + w, f64::max) + self.sizes.gap
    }

    /// The column of this number, with those before it made while they fit in the picture.
    fn column<'c>(&self, columns: &'c mut Vec<Column>, number: usize, w: f64, obstacles: &[Rect]) -> Option<&'c Column> {
        while columns.len() <= number {
            let x = self.next_x(columns.last()?, w, obstacles);
            if x + w > self.picture.0 {
                return None;
            }
            columns.push(Column::at(x));
        }
        columns.get(number)
    }
}

/// Drops the columns after column `k` that hold no card yet.
fn drop_empty(columns: &mut Vec<Column>, k: usize) {
    while columns.len() > k + 1 && columns.last().is_some_and(|last| last.cursor.is_none() && last.widest == 0.0) {
        columns.pop();
    }
}

/// A free place in a column.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Fit {
    rect: Rect,
    cap: usize,
    /// "N more" is open there.
    opened: bool,
}

/// What a search found.
#[derive(Debug, Clone, Copy)]
struct Found {
    column: usize,
    fit: Fit,
    /// Whether it is in a column before the one from which the search began.
    went_back: bool,
}

/// The column that a card is held in.
#[derive(Debug, Clone, Copy)]
struct HeldColumn {
    column: usize,
    since: f64,
    /// Since when it has been wanted in an earlier column.
    wanted: Option<f64>,
}

/// Placement with its memory: the steadied areas, the open minimap as it is held, the sizes of the cards as they are held, each card's column, the
/// title bars past their column's end, and the cards folded for want of room.
#[derive(Default)]
pub struct Layout {
    pub steady: Steady,
    pub minimap_picture: MinimapPicture,
    widths: Held<String>,
    heights: Held<HeightKey>,
    columns: BTreeMap<String, HeldColumn>,
    /// The cards last drawn dimmed for want of any place, by the key of their height.
    dimmed: BTreeMap<String, HeightKey>,
    /// The cards whose title bar was last placed past its column's end.
    past_end: BTreeSet<String>,
    /// The cards folded for want of room, and since when the open card has fitted.
    for_room: BTreeMap<String, Option<f64>>,
    /// Each card's last picture, and whether it was dragged there.
    last_seen: BTreeMap<String, (f64, bool)>,
}

impl Layout {
    /// First what the player dragged, at its place; then the dock, the notices and the cards, each clear of what is kept and of everything placed
    /// before it; everything inside the picture.
    pub fn place(&mut self, given: &ToPlace) -> Placement {
        let &ToPlace { picture, keep, sizes, dock, minimap_right, cards, now, .. } = given;
        let u = sizes.u;
        let rects = |which: &dyn Fn(&KeepOut) -> bool| -> Vec<Rect> { keep.iter().filter(|one| which(one)).map(|one| one.rect).collect() };
        let blocking = rects(&|one| !one.dims);
        let dims_only = rects(&|one| one.dims);
        let every = rects(&|one| one.dims_dragged);
        let beside: Vec<Rect> = beside_the_minimap(keep, minimap_right, sizes).iter().filter(|one| !one.dims).map(|one| one.rect).collect();
        let band = band_of(keep, picture);
        self.forget_missing(cards, now);
        let mut taken: Vec<Rect> = Vec::new();

        // 1. What the player dragged.
        let mut placed: BTreeMap<String, Placed> = BTreeMap::new();
        for card in cards {
            let Some((x, y)) = card.dragged else { continue };
            let w = self.widths.keep(card.name.clone(), card.width, now);
            // With "N more" open: the lines that fit down to the band from where the player put it, never fewer than when closed.
            let opened = card.more_open && !card.folded && card.units > MOST_LINES;
            let cap = if opened { open_cap(card, y, band, MOST_LINES) } else { MOST_LINES };
            if card.folded {
                self.forget_open(&card.name);
            }
            let h = self.keep_height(card, card.drawn_height(opened, cap), now);
            let rect = Rect::new(x, y, w, h).inside(picture);
            placed.insert(card.name.clone(), Placed { cap, opened, ..Placed::at(rect, rect.first_met(&every).is_some()) });
            taken.push(rect);
        }

        // 2. The dock.
        let dock = if let Some((x, y)) = given.dock_dragged {
            let rect = Rect::new(x, y, dock.0, dock.1).inside(picture);
            Placed::at(rect, rect.first_met(&every).is_some())
        } else {
            let first = Rect::new(dock_x(minimap_right, sizes), DOCK_Y * u, dock.0, dock.1);
            let mut rect = first;
            while let Some(hit) = rect.first_met(beside.iter().chain(&taken)) {
                rect.x = hit.right() + sizes.dock_gap;
            }
            let no_room = rect.right() > picture.0;
            let rect = if no_room { first } else { rect }.inside(picture);
            Placed::at(rect, no_room || rect.first_met(&dims_only).is_some())
        };
        taken.push(dock.rect);

        // 3. The notices, which also keep clear of the open settings window.
        let notices = given.notices.map(|(width, height)| {
            let first = Rect::new(dock.rect.x, dock.rect.bottom() + sizes.notice_gap, width, height);
            let obstacles: Vec<Rect> = beside.iter().chain(&taken).chain(&given.window).copied().collect();
            match free(first, &obstacles, picture, band, sizes.gap) {
                None => Placed::at(first.inside(picture), true),
                Some(rect) => Placed::at(rect.inside(picture), rect.first_met(&dims_only).is_some()),
            }
        });
        taken.extend(notices.as_ref().map(|one| one.rect));

        // 4. The cards, in the view's order.
        let mut obstacles = blocking;
        obstacles.extend(taken);
        let ground = Ground { sizes, picture, band, fixed: obstacles.clone(), now };
        let mut columns = vec![Column::at(COLUMN_X * u)];
        let mut current = 0;
        for card in cards.iter().filter(|card| card.dragged.is_none()) {
            let mut one = self.place_card(card, &ground, &mut columns, &mut current, &obstacles);
            one.dimmed = one.dimmed || one.rect.first_met(&dims_only).is_some();
            obstacles.push(one.rect);
            placed.insert(card.name.clone(), one);
        }
        Placement { dock, notices, cards: placed }
    }

    /// A card that is missing from this picture, or that the player dragged, is not placed: when it comes back, nothing is remembered of it having been
    /// dimmed, or past its column's end. One that is missing for 3 s, or whose drag began or ended, comes back as a new card. Missing for less, it is
    /// the same card, as after a plugin's brief restart. Times are the pictures': when these stop for 3 s, all cards are new.
    fn forget_missing(&mut self, cards: &[CardBox], now: f64) {
        let drags: BTreeMap<&str, bool> = cards.iter().map(|card| (card.name.as_str(), card.dragged.is_some())).collect();
        let is_new = |name: &str, (at, was_dragged): (f64, bool)| now - at >= HOLD || drags.get(name).is_some_and(|&dragged| dragged != was_dragged);
        let gone: Vec<String> = self.last_seen.iter().filter(|&(name, &seen)| is_new(name, seen)).map(|(name, _)| name.clone()).collect();
        for name in gone {
            self.widths.forget(&name);
            self.heights.forget_where(|key| key.name == name);
            self.columns.remove(&name);
            self.for_room.remove(&name);
            self.last_seen.remove(&name);
        }
        self.last_seen.extend(drags.iter().map(|(&name, &dragged)| (name.to_string(), (now, dragged))));
        let placing = |name: &str| drags.get(name) == Some(&false);
        self.past_end.retain(|name| placing(name));
        let not_placed: Vec<String> = self.dimmed.keys().filter(|name| !placing(name)).cloned().collect();
        for name in not_placed {
            self.dimmed.remove(&name);
            self.heights.forget(&HeightKey { name, of: HeightOf::Dimmed });
        }
    }

    /// One card that the player did not drag. Whether it lies on what only dims is for the caller.
    fn place_card(&mut self, card: &CardBox, ground: &Ground, columns: &mut Vec<Column>, current: &mut usize, obstacles: &[Rect]) -> Placed {
        let &Ground { sizes, picture, now, .. } = ground;
        let name = &card.name;
        let w = self.widths.keep(name.clone(), card.width, now);
        if !card.folded {
            // Its height at its fewest lines, held like its other sizes: `room` judges by it whether the card fits in the room above something that it
            // meets or before its column's end, so that a card whose first lines change height does not come and go.
            self.heights.keep(least_key(name), (card.height)(card.fewest()), now);
        }
        let mut natural = self.search(card, w, columns, *current, ground, obstacles, End::Column);
        // Whether it has a free place open is whether the search found one. The column hold then chooses among places only for the way in which the card
        // is drawn, so that a card drawn folded for want of room keeps its title bar's column, and the open places where it is not drawn never count.
        let was_for_room = self.for_room.contains_key(name);
        let for_room = self.fold_for_room(card, natural.is_some(), now);
        if card.folded || for_room {
            // A card drawn folded shows no lines: its open heights are not held meanwhile. It then fits again as soon as there is room for the lines that
            // it would show, not only once there is room for the height that it had before.
            self.forget_open(name);
        }
        let mut shown = card.clone();
        if for_room {
            // No free place for it open: its title bar alone, which usually finds one.
            let bar = sizes.bar;
            shown = CardBox { folded: true, more_open: false, height: Rc::new(move |_| bar), ..shown };
            natural = self.search(&shown, w, columns, *current, ground, obstacles, End::Column);
        }
        let mut end = End::Column;
        if shown.folded && natural.is_none() {
            // No place for its title bar before any column's end: past a chat-box column's end, over the chat box, which is not read, rather than dimmed
            // in its first slot, which often lies over the band.
            end = End::Band;
            natural = self.search(&shown, w, columns, *current, ground, obstacles, end);
        }
        // The column hold, for the card as it is drawn. In the picture where the card folds for want of room, or opens again, it takes its natural place,
        // which counts as a move: the column that it held in its other form says nothing about where its new form fits.
        if let Some(found) = natural.filter(|_| for_room != was_for_room)
            && let Some(held) = self.columns.get_mut(name)
        {
            *held = HeldColumn { column: found.column, since: now, wanted: None };
        }
        // A title bar last placed past its column's end is held by the end by which it was placed: judged by the ordinary end, it would leave at once, and
        // come back as soon as its other place was gone.
        let was_past_end = self.past_end.remove(name); // forgotten also when the card is open now
        let past_end = shown.folded && was_past_end;
        let choice = natural.map(|found| self.hold(&shown, found, columns, w, ground, obstacles, if past_end { End::Band } else { end }, past_end));
        let Some((k, Fit { rect, cap, opened }, column)) = choice.and_then(|(k, fit)| Some((k, fit, columns.get(k)?.clone()))) else {
            return self.place_dimmed(&shown, for_room, w, ground, columns, current, obstacles);
        };
        if shown.folded && rect.y >= ground.end(End::Column, &column, w) {
            self.past_end.insert(name.clone());
        }
        self.dimmed.remove(name);
        let mut h = self.keep_height(&shown, shown.drawn_height(opened, cap), now);
        if h > rect.height && !opened {
            // A closed card's held height never carries it past its column's end: it is cut back to the room's end, so its height stays steady there while
            // its lines' heights change. A card with "N more" open reaches past the column's end on purpose, so only what lies below limits it. One whose
            // "N more" the player opened but whose lines are back at its cap, drawn closed, is cut at the band: cut above the chat box, it was drawn past
            // that and cut back by turns as its lines crossed its cap.
            let end = ground.end(if shown.more_open { End::Band } else { end }, &column, w);
            if rect.y + h > end {
                h = f64::max(rect.height, end - rect.y);
            }
        }
        if h > rect.height {
            // A held height never carries a card onto what lies below it either.
            let held = Rect { height: h, ..rect };
            if let Some(top) = obstacles.iter().filter(|one| held.meets(one)).map(|one| one.y).reduce(f64::min) {
                h = f64::max(rect.height, top - sizes.gap - rect.y);
            }
        }
        let rect = Rect { height: h, ..rect }.inside(picture);
        if let Some(column) = columns.get_mut(k) {
            column.cursor = Some(rect.bottom() + sizes.gap);
            column.widest = f64::max(column.widest, w);
        }
        // A column with no card yet that a search made beyond this one took its place from the column before it as it was then. Made again when it is next
        // needed, it starts right of the cards that are now in the columns before it.
        drop_empty(columns, k);
        // The cards after one that went back still go on from where it was.
        *current = if natural.is_some_and(|found| found.went_back) { (*current).max(k) } else { k };
        // It is never drawn at full strength where it meets something. The place found always lies clear; this is the safety net.
        Placed { rect, dimmed: rect.first_met(obstacles).is_some(), cap, folded: for_room, opened }
    }

    /// A card with no free place in the picture, even for its title bar: in the next slot of its column, dimmed.
    #[expect(clippy::too_many_arguments, reason = "all that `place_card` knows of the card")]
    fn place_dimmed(&mut self, card: &CardBox, for_room: bool, w: f64, ground: &Ground, columns: &mut Vec<Column>, current: &mut usize, obstacles: &[Rect]) -> Placed {
        let &Ground { sizes, picture, now, .. } = ground;
        // Its column is the one in which it is held, so that it stays there while its place comes and goes; without one, or where that one is too narrow
        // for it now, the column of the card before it, where it is held from then on.
        let k = self.held_column(&card.name, columns, w, ground, obstacles).unwrap_or_else(|| {
            self.columns.insert(card.name.clone(), HeldColumn { column: *current, since: now, wanted: None });
            *current
        });
        let column = columns.get(k).cloned().unwrap_or_else(|| Column::at(COLUMN_X * sizes.u));
        let start = ground.top(&column, w, obstacles);
        let cursor = f64::max(column.cursor.unwrap_or(start), start);
        let cap = if card.folded { MOST_LINES } else { card.fewest() };
        let opened = card.more_open && !card.folded && card.units > cap; // as on a free place: "Fewer" only with something to fold
        let real = card.drawn_height(opened, cap);
        let mut h = self.keep_dimmed_height(card, real, now);
        let at = |height| Rect::new(column.x, cursor, w, height).inside(picture);
        let (rect, held) = (at(real), at(h));
        // As on a free place, a held height never carries it onto something. What it lies on at its height now does not count, since it has no place clear
        // of that: it is cut back to above what it would newly meet below, or, where it would be moved up onto something above, to the picture's bottom.
        let met: Vec<&Rect> = obstacles.iter().filter(|one| held.meets(one) && !rect.meets(one)).collect();
        if !met.is_empty() {
            let limit = met.iter().filter(|one| one.y >= rect.bottom()).map(|one| one.y - sizes.gap).fold(picture.1, f64::min);
            h = f64::max(real, limit - rect.y);
        }
        // Drawn in this column, it counts in the column's width, and the columns that its searches made beyond it are dropped, as for a card placed: the
        // next column's place then does not depend on whether it had a place.
        if let Some(column) = columns.get_mut(k) {
            column.widest = f64::max(column.widest, w);
        }
        drop_empty(columns, k);
        *current = (*current).max(k);
        Placed { rect: at(h), dimmed: true, cap, folded: for_room, opened }
    }

    /// Holds the card's height. An unfolded card's height held under the other "N more" is dropped: it is from before the player opened or closed that,
    /// and `fit` would otherwise go on judging by it with no time limit.
    fn keep_height(&mut self, card: &CardBox, value: f64, now: f64) -> f64 {
        if !card.folded {
            self.heights.forget(&HeightKey { name: card.name.clone(), of: HeightOf::Drawn { folded: false, more_open: !card.more_open } });
        }
        self.heights.keep(card.key(), value, now)
    }

    /// Holds the height of a card drawn dimmed, from the picture where it was first drawn so. The height that `keep_height` holds goes on beside it, for
    /// when the card has a place again.
    fn keep_dimmed_height(&mut self, card: &CardBox, value: f64, now: f64) -> f64 {
        let (key, dimmed) = (card.key(), HeightKey { name: card.name.clone(), of: HeightOf::Dimmed });
        self.keep_height(card, value, now);
        if self.dimmed.get(&card.name) != Some(&key) {
            self.heights.forget(&dimmed);
            self.dimmed.insert(card.name.clone(), key);
        }
        self.heights.keep(dimmed, value, now)
    }

    /// Drops the card's open heights, with "N more" closed and open, and that of its fewest lines.
    fn forget_open(&mut self, name: &str) {
        self.heights.forget_where(|key| key.name == name && matches!(key.of, HeightOf::Drawn { folded: false, .. } | HeightOf::Least));
    }

    /// The first free place from the card's column rightwards, making columns while they fit in the picture; else the first in an earlier column.
    #[expect(clippy::too_many_arguments, reason = "as Python has it")]
    fn search(&self, card: &CardBox, w: f64, columns: &mut Vec<Column>, current: usize, ground: &Ground, obstacles: &[Rect], end: End) -> Option<Found> {
        let mut k = current;
        while let Some(column) = ground.column(columns, k, w, obstacles) {
            if let Some(fit) = self.fit(column, card, w, ground, obstacles, end) {
                return Some(Found { column: k, fit, went_back: false });
            }
            k += 1;
        }
        columns.iter().take(current).enumerate().find_map(|(k, column)| Some(Found { column: k, fit: self.fit(column, card, w, ground, obstacles, end)?, went_back: true }))
    }

    /// Whether the card is folded to its title bar for want of room: at once when it has no free place open, and until it has fitted open again for 3 s,
    /// so that it does not fold and unfold with each picture. Never for a card that the player folded or unfolded.
    fn fold_for_room(&mut self, card: &CardBox, fits: bool, now: f64) -> bool {
        if card.folded || card.unfold {
            self.for_room.remove(&card.name);
            return false;
        }
        if !fits {
            self.for_room.insert(card.name.clone(), None);
            return true;
        }
        let Some(since) = self.for_room.get_mut(&card.name) else { return false };
        if now - *since.get_or_insert(now) >= HOLD {
            self.for_room.remove(&card.name);
            return false;
        }
        true
    }

    /// The column and the place that the card takes. It goes back to an earlier column only after it has fitted there for 3 s, and no sooner than 3 s after
    /// it last changed column. It is never kept in a column where it no longer fits: it then takes its natural place at once, and that counts as its last
    /// change of column. `card` is the card as it is drawn: one folded for want of room is held by its title bar's place, under the same record.
    ///
    /// `past_end` is for a title bar last placed past its column's ordinary end. Such a place is a last resort in whichever column it was found, so while
    /// its place in its column is still past that end, it is held there from a later column as from an earlier one.
    #[expect(clippy::too_many_arguments, reason = "as Python has it")]
    fn hold(&mut self, card: &CardBox, natural: Found, columns: &mut Vec<Column>, w: f64, ground: &Ground, obstacles: &[Rect], end: End, past_end: bool) -> (usize, Fit) {
        let Found { column: k, fit, .. } = natural;
        let now = ground.now;
        let moved = HeldColumn { column: k, since: now, wanted: None };
        let held = self.columns.entry(card.name.clone()).or_insert(moved);
        if k == held.column {
            held.wanted = None;
            return (k, fit);
        }
        // A later column at once: either the search tried the held column first and the card did not fit there, or the held column lies behind the card above
        // and the card keeps its order by moving on. An earlier column is held, so that the card does not jump between two columns as the room comes and goes.
        if (k > held.column && !past_end) || (now - *held.wanted.get_or_insert(now) >= HOLD && now - held.since >= HOLD) {
            *held = moved;
            return (k, fit);
        }
        let kept = self.held_column(&card.name, columns, w, ground, obstacles).and_then(|at| {
            let column = columns.get(at)?;
            let kept = self.fit(column, card, w, ground, obstacles, end)?;
            let within_the_end = past_end && k > at && kept.rect.y < ground.end(End::Column, column, w);
            (!within_the_end).then_some((at, kept))
        });
        kept.unwrap_or_else(|| {
            self.columns.insert(card.name.clone(), moved);
            (k, fit)
        })
    }

    /// The column in which the card is held, made again when it lies beyond those made; None when it has none or is too wide for it inside the picture.
    fn held_column(&self, name: &str, columns: &mut Vec<Column>, w: f64, ground: &Ground, obstacles: &[Rect]) -> Option<usize> {
        let number = self.columns.get(name)?.column;
        let column = ground.column(columns, number, w, obstacles)?;
        (column.x + w <= ground.picture.0 + HAIR).then_some(number)
    }

    /// The card's place in this column below its cursor, or None when it does not fit even at its fewest lines before the column's end.
    ///
    /// Going down the column, the first place where it fits at its fewest lines wins. At each place tried, the card's rectangle (at the lines that fit
    /// before the column's end, by held height) is checked against what lies in the column. Where it meets something whose top lies below its own, the room
    /// above that counts as a place, ending 8 u above it or at the column's end, whichever comes first. Where it meets nothing, the room ends at the
    /// column's end. Where the room above is too small, it moves past the thing that ends highest, so that no free place is skipped.
    ///
    /// A column too narrow for the card before the picture's right edge is refused: kept inside the picture, the card would be slid left onto what this
    /// place was chosen to avoid.
    fn fit(&self, column: &Column, card: &CardBox, w: f64, ground: &Ground, obstacles: &[Rect], end: End) -> Option<Fit> {
        if column.x + w > ground.picture.0 + HAIR {
            return None;
        }
        let end = ground.end(end, column, w);
        let start = ground.top(column, w, obstacles);
        let mut y = f64::max(column.cursor.unwrap_or(start), start);
        // An open card is placed by its closed height.
        let key = HeightKey { name: card.name.clone(), of: HeightOf::Drawn { folded: card.folded, more_open: false } };
        let height = |cap: usize| self.heights.see(&key, (card.height)(cap), ground.now);
        // `top` walks down past whatever reaches below the column's top, the band too, and a column's end always leaves a title bar's room below its top. A
        // place found below the picture would be lifted back over the band or a card, so none counts.
        while y < ground.picture.1 {
            let cap = if card.folded { MOST_LINES } else { (card.fewest()..=card.most()).rev().find(|&cap| y + height(cap) <= end).unwrap_or(card.fewest()) };
            let rect = Rect::new(column.x, y, w, height(cap));
            let met = || obstacles.iter().filter(|one| rect.meets(one));
            let Some(top) = met().map(|one| one.y).reduce(f64::min) else {
                if card.folded {
                    // A title bar fits where its top lies before the column's end: it may reach past that by less than its own height, so a card folded for
                    // want of room still finds a place under a column filled almost to its end, but no second title bar starts below it.
                    return (y < end).then_some(Fit { rect, cap, opened: false });
                }
                return self.room(column, card, w, y, end, obstacles, ground);
            };
            if !card.folded
                && top > y
                && let Some(found) = self.room(column, card, w, y, f64::min(top - ground.sizes.gap, end), obstacles, ground)
            {
                return Some(found);
            }
            y = met().map(Rect::bottom).fold(f64::INFINITY, f64::min) + ground.sizes.gap;
        }
        None
    }

    /// The unfolded card's place at `y` in the room down to `room_end`, or None when its fewest lines do not fit there. Whether it fits is judged by the
    /// height of its fewest lines as held, so that a card whose first lines change height does not come and go; how many lines it shows, by their heights
    /// now, so that when the room shrinks the card gets shorter in place rather than folding.
    ///
    /// A card with "N more" open is placed where it is when closed, so it stays under the mouse that opened it, and shows the lines that fit below that
    /// place, down to the band or the first thing under it. "N more" is open only for a card with more lines than its cap there.
    #[expect(clippy::too_many_arguments, reason = "as Python has it")]
    fn room(&self, column: &Column, card: &CardBox, w: f64, y: f64, room_end: f64, obstacles: &[Rect], ground: &Ground) -> Option<Fit> {
        let least = card.fewest();
        if y + self.heights.see(&least_key(&card.name), (card.height)(least), ground.now) > room_end + HAIR {
            return None;
        }
        let cap = (least..=card.most()).rev().find(|&cap| y + (card.height)(cap) <= room_end + HAIR).unwrap_or(least);
        let rect = Rect::new(column.x, y, w, (card.height)(cap));
        if !card.more_open || card.units <= cap {
            return Some(Fit { rect, cap, opened: false });
        }
        let below = obstacles.iter().filter(|r| r.x < rect.right() && rect.x < r.right() && r.bottom() > y).map(|r| r.y);
        let cap = open_cap(card, y, below.fold(ground.picture.1, f64::min), cap);
        Some(Fit { rect: Rect { height: (card.open_height)(cap), ..rect }, cap, opened: true })
    }
}

/// The most lines that an open "N more" shows with its top at `y` and its bottom at `limit` or above; never fewer than `least`, its cap when closed.
fn open_cap(card: &CardBox, y: f64, limit: f64, least: usize) -> usize {
    largest(least, card.units.max(least), |cap| y + (card.open_height)(cap) <= limit + HAIR)
}

/// The first free place going down from `first`, then in the next column to the right.
fn free(first: Rect, obstacles: &[Rect], picture: Size, bottom: f64, gap: f64) -> Option<Rect> {
    let mut x = first.x;
    while x + first.width <= picture.0 {
        let mut y = first.y;
        while y + first.height <= bottom {
            let rect = Rect { x, y, ..first };
            match rect.first_met(obstacles) {
                None => return Some(rect),
                Some(hit) => y = hit.bottom() + gap,
            }
        }
        x += first.width + gap;
    }
    None
}
