//! Whether a shop's row that could not be read is covered. Follows `leafpeek/builtin/shop_rows.py`.
//!
//! An unknown colour in a row's text is not enough to say so: the row itself may look in a way that LeafPeek does not know. What is certain is a
//! change outside the row. The rows are kept apart by a gap of one colour, which stays the same round a plain, a selected and a sold row.

use picture::{Area, Grid, Mask, Neighbours, View, components};

use crate::slots;
use crate::tables::item_pictures::{EMPTY, farthest};

const GAP: [u8; 3] = [247, 246, 245];
/// How far the gap's pixels may be from its colour in a browser's pictures.
const NEAR_GAP: u8 = 16;
/// The height of a line of text.
const LINE: usize = 11;
/// The part looked at begins this many rows above the row's name, at the gap's line above the row, and has so many rows, down to the line below it.
pub const ABOVE: usize = 7;
pub const HEIGHT: usize = 39;
/// Counted from the part's top: the empty lines above the name and between the two lines of text, and the thin line drawn between them.
const EMPTY_LINES: [usize; 6] = [4, 5, 6, 18, 20, 21];
const DIVIDER: usize = 19;
/// How many of the gap's columns are looked at, from the second after the text's box.
pub const BESIDE: usize = 4;

/// A line of text in a row: its first row below the top of the name, and its first column after the name's box begins.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Line {
    pub down: usize,
    pub right: usize,
}

/// Where the name's box begins in the window, and how wide it is.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct TextBox {
    pub left: usize,
    pub top: usize,
    pub width: usize,
}

impl TextBox {
    /// The part of the window looked at: the box and the gap. Follows `part`.
    pub fn part(self) -> Area {
        Area { top: self.top.saturating_sub(ABOVE), left: self.left, height: HEIGHT, width: self.width + 1 + BESIDE }
    }
}

/// How a row lies in the picture that it is told from.
#[derive(Debug, Clone, Copy)]
pub struct Layout {
    pub text: TextBox,
    /// Its lines of text: the name and the price.
    pub lines: [Line; 2],
    /// The whole row, which begins with its item's slot.
    pub place: Area,
}

/// True when something certainly lies over the row, false when it is certainly in plain view, None when neither is certain.
///
/// `window` has its own colours. `known` says which pixels of the row's `text.part()` have a colour that the row itself can have there. `unread` are
/// those of its lines that could not be read, and `over` is where the pointer's hand is over the window. Follows `covered`.
pub fn covered(window: View, row: &Layout, known: View<1>, unread: &[Line], over: Option<View<1>>, browser: bool) -> Option<bool> {
    let (part, width, place) = (row.text.part(), row.text.width, row.place);
    let seen = window.cut(part);
    let size = (HEIGHT, part.width);
    if (seen.height(), seen.width()) != size || (known.height(), known.width()) != size {
        return None;
    }
    let is = |mask: View<1>, row: usize, column: usize| mask.pixel(row, column).is_some_and(|pixel| pixel[0] != 0);
    let in_lines =
        |lines: &[Line], row: usize, column: usize| lines.iter().any(|line| (line.down + ABOVE..line.down + ABOVE + LINE).contains(&row) && (line.right..width).contains(&column));
    let odd = |row: usize, column: usize| in_lines(unread, row, column) && !is(known, row, column); // the gap's colour does not belong in the text either
    let gap = |row: usize, column: usize| row == 0 || row == HEIGHT - 1 || column > width;
    let is_gap = |row: usize, column: usize| seen.pixel(row, column).is_some_and(|pixel| farthest(pixel, GAP) <= if browser { NEAR_GAP } else { 0 });
    let unknown = |row: usize, column: usize| {
        if row == DIVIDER && !gap(row, column) {
            return false; // its colours are not the text's, and would join what it passes
        }
        let of_the_row = column == width || !gap(row, column);
        !is_gap(row, column) && !(of_the_row && is(known, row, column))
    };
    let mut every = (0..HEIGHT).flat_map(|row| (0..part.width).map(move |column| (row, column)));
    if every.clone().any(|(row, column)| odd(row, column)) {
        let hand = over.map(|over| over.cut(part));
        if hand.is_some_and(|hand| every.clone().any(|(row, column)| is(hand, row, column) && in_lines(unread, row, column))) {
            return Some(true);
        }
        let strange = Grid::made(HEIGHT, part.width, |row, column| [u8::from(unknown(row, column) || odd(row, column))]);
        let strange = Mask::new(HEIGHT, part.width, strange.values().to_vec())?;
        let patches = components(strange.view(), Neighbours::Corners).numbers;
        let outside: Vec<u32> = every.clone().filter(|(row, column)| gap(*row, *column) && unknown(*row, *column)).filter_map(|(row, column)| patches.at(row, column)).collect();
        let reaches_out = every.any(|(row, column)| odd(row, column) && patches.at(row, column).is_some_and(|patch| outside.contains(&patch)));
        return reaches_out.then_some(true);
    }
    let all = row.lines;
    let changed_outside = every.clone().any(|(row, column)| gap(row, column) && unknown(row, column));
    let under_hand = over.is_some_and(|over| over.cut(place).rows().flatten().any(|pixel| pixel[0] != 0));
    if changed_outside || under_hand || every.any(|(row, column)| in_lines(&all, row, column) && !is(known, row, column)) {
        return None;
    }
    if !EMPTY_LINES.iter().all(|row| (0..width.saturating_sub(2)).all(|column| is(known, *row, column))) {
        return None;
    }
    // the item's picture is 2 pixels inside the row, on the colour of an empty slot, which its frame has too in a shop
    slots::in_plain_view(window, place.left + 2, place.top + 2, EMPTY, false, browser).then_some(false)
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "shop_rows:GAP" => GAP,
    "shop_rows:NEAR_GAP" => NEAR_GAP,
    "shop_rows:LINE" => LINE,
    "shop_rows:ABOVE" => -(ABOVE as i64),
    "shop_rows:BELOW" => HEIGHT as i64 - 1 - ABOVE as i64,
    "shop_rows:EMPTY" => EMPTY_LINES.map(|row| row as i64 - ABOVE as i64),
    "shop_rows:DIVIDER" => DIVIDER as i64 - ABOVE as i64,
    "shop_rows:BESIDE" => BESIDE,
}
