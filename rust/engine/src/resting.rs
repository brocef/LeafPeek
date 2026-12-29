//! Whether the mouse has rested over the inventory's list, so that the place of its hand may say which of two slots, one above the other, a description belongs
//! to (`Learner::under_mouse`). Follows `Resting` of `leafpeek/engine/learning.py` on the branch where Python had it.
//!
//! Only new pictures count: one that is given again, or the same to the last pixel, as a game that stalls gives them, says what it said before.
//!
//! A list can change under a resting mouse: it is scrolled or sorted, or another tab opens. The description can then still be of the item that lay there
//! before, for as long as the game is late. So the one that shows when the list changes, or comes within `SETTLES` looks, counts for nothing until it has
//! gone, says another name or hangs elsewhere, as it does when the mouse moves. Any change of a slot's picture counts, also a count or a cooldown's band: what
//! these cost is only a name that the hand would have given. One that comes later still cannot be told from a new one.

use std::cell::OnceCell;
use std::sync::Arc;

use picture::{Area, LetterSet, Mask, Pixels};
use reader::descriptions::box_begins;
use reader::inventory::{COLUMNS, FIRST, InventoryWindow, PITCH, ROWS};
use reader::panels::{Fault, Panel};
use reader::pointer::BESIDE;
use reader::tables::item_pictures::SIZE;
use types::Word;

use crate::learning::{Pointed, at, hand_in};

/// A description that comes in so many looks can be of the list before it changed. The look in which the change is seen is the first of them.
const SETTLES: usize = 3;

/// A description's name, and the place of that name in the picture.
pub(crate) type Named = (String, (i64, i64));

#[derive(Default)]
pub(crate) struct Resting {
    /// The place in the window that the hand has pointed at since the new picture before.
    mouse: Option<(i64, i64)>,
    /// The same in the last new picture alone.
    at: Option<(i64, i64)>,
    /// That picture's list, open tab and descriptions.
    last: Option<List>,
    tab: Option<Word>,
    boxes: Vec<Named>,
    /// The description that showed when the list last changed.
    late: Option<Named>,
    /// In so many looks, this one counted, a description that comes can be of the list before.
    settling: usize,
    /// What the hand said in the last new picture, and in the one before.
    said: Option<Pointed>,
    before: Option<Pointed>,
}

impl Resting {
    pub fn mouse(&self) -> Option<(i64, i64)> {
        self.mouse
    }

    /// What the hand said until now counts no more.
    pub fn stir(&mut self) {
        (self.mouse, self.at, self.said, self.before) = (None, None, None, None);
    }

    /// A picture with the inventory open: as it came, and at the interface's size. `boxes`: its descriptions, the one of the item under the mouse first.
    /// `mouse`: where the hand and that one say it points.
    pub fn see(
        &mut self,
        (whole, pixels): (&Arc<Pixels>, &Pixels),
        (corner, tab): ((i64, i64), &Option<Word>),
        boxes: Vec<Named>,
        mouse: Option<(i64, i64)>,
        again: bool,
    ) -> Result<(), Fault> {
        let alike = |last: &List| mouse.is_some() && mouse == self.at && boxes == self.boxes && same(&last.whole, whole);
        if self.last.as_ref().is_some_and(|last| again || alike(last)) {
            return Ok(());
        }
        let now = List::of(whole, pixels, corner);
        let described = boxes.first().cloned();
        let stays = boxes == self.boxes;
        // One that has just come, or moved, lies over a part of the list.
        let over: Vec<_> = if stays { Vec::new() } else { self.boxes.iter().chain(&boxes).map(|(_, place)| *place).collect() };
        let changed = match &self.last {
            Some(last) => *tab != self.tab || last.changed(&now, &over)?,
            None => true, // nobody knows what was before
        };
        self.settling = if changed { SETTLES } else { self.settling.saturating_sub(1) };
        match &described {
            Some(one) if changed || self.settling > 0 && !stays => self.late = Some(one.clone()),
            Some(one) if self.late.as_ref().is_some_and(|late| late.1 == one.1) => {}
            _ => self.late = None,
        }
        self.mouse = mouse.filter(|_| mouse == self.at && described != self.late);
        self.at = mouse;
        self.last = Some(now);
        self.tab.clone_from(tab);
        self.boxes = boxes;
        self.before = self.said.take();
        Ok(())
    }

    /// Whether the new picture before said the same slot and name by the hand as this one does.
    pub fn sure(&mut self, pointed: &Option<Pointed>) -> bool {
        self.said.clone_from(pointed);
        self.before == *pointed
    }
}

/// Whether two pictures are the same to the last pixel. A few rows tell most apart, sooner than the whole.
fn same(last: &Arc<Pixels>, now: &Arc<Pixels>) -> bool {
    Arc::ptr_eq(last, now) || (0..now.height()).step_by(32).all(|row| last.view().row(row) == now.view().row(row)) && last == now
}

/// What a picture shows of the inventory's list: the slots and the scroll bar.
struct List {
    whole: Arc<Pixels>,
    corner: (i64, i64),
    /// The list, with `BESIDE` columns more, where a hand is looked for too.
    shown: Pixels,
    /// The list in `shown`.
    area: Area,
    /// Where the pointer's hand is over the list, which is searched for when it is first asked for.
    hand: OnceCell<Option<Mask>>,
}

impl List {
    fn of(whole: &Arc<Pixels>, pixels: &Pixels, corner: (i64, i64)) -> Self {
        let ((left, top), (height, width)) = ((at(corner.0), at(corner.1) + FIRST.1), size());
        let before = BESIDE.0.min(left);
        let shown = pixels.view().cut(Area { top, left: left - before, height, width: before + width + BESIDE.1 }).copied();
        let area = Area { top: 0, left: before, height: shown.height(), width: width.min(shown.width().saturating_sub(before)) };
        Self { whole: whole.clone(), corner, shown, area, hand: OnceCell::new() }
    }

    fn hand_on(&self, (row, column): (usize, usize)) -> Result<bool, Fault> {
        if self.hand.get().is_none() {
            let _ = self.hand.set(hand_in(self.shown.view(), self.area, false, LetterSet::Crossover)?);
        }
        let mask = self.hand.get().and_then(Option::as_ref);
        Ok(mask.is_some_and(|mask| mask.view().pixel(row, column).is_some_and(|[over]| over != 0)))
    }

    /// Whether a slot or the scroll bar shows something else in the picture `now`, where neither picture has the hand over it. `boxes`: where the names of
    /// descriptions are that lie over the list in one of the two. What such a box can cover is not compared. Follows `_list_changed`, which left out all
    /// that is right of and below the mouse, also what is above the box.
    fn changed(&self, now: &Self, boxes: &[(i64, i64)]) -> Result<bool, Fault> {
        // A window that moved under a description that stays needs no check of its own: the description lies over another part of the list then.
        if (self.area.height, self.area.width) != (now.area.height, now.area.width) {
            return Ok(true);
        }
        let covered: Vec<_> = boxes
            .iter()
            .map(|place| {
                let (right, down) = box_begins(*place);
                (at(down - now.corner.1 - FIRST.1 as i64), at(right - now.corner.0))
            })
            .collect();
        for (row, (was, is)) in self.shown.view().cut(self.area).rows().zip(now.shown.view().cut(now.area).rows()).enumerate() {
            if was == is {
                continue;
            }
            for (column, _) in was.iter().zip(is).enumerate().filter(|(_, (was, is))| was != is) {
                let seen = in_the_list(row, column) && !covered.iter().any(|(down, right)| row >= *down && column >= *right);
                if seen && !self.hand_on((row, column))? && !now.hand_on((row, column))? {
                    return Ok(true);
                }
            }
        }
        Ok(false)
    }
}

/// The columns at which the scroll bar begins, and the size of the list with it.
fn bar() -> Option<(usize, usize, usize)> {
    let area = InventoryWindow.readers().iter().map(|reader| reader.area()).find(|area| area.y == FIRST.1 as i64)?;
    Some((at(area.x), at(area.height), at(area.x + area.width)))
}

fn size() -> (usize, usize) {
    bar().map_or((0, 0), |(_, height, width)| (height, width))
}

/// Whether a pixel, from the first slot's corner, belongs to a slot or to the scroll bar. Not the outermost pixels of a slot, on which a marker can run round
/// it: it moved in most of the recorded pictures in which nothing else did.
fn in_the_list(row: usize, column: usize) -> bool {
    let inside = |at: usize, pitch: usize, slots: usize| at / pitch < slots && (1..SIZE - 1).contains(&(at % pitch));
    bar().is_some_and(|(left, ..)| column >= left) || inside(column, PITCH.0, COLUMNS) && inside(row, PITCH.1, ROWS)
}
