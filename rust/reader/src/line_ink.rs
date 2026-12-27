//! The ink of one line of text, eleven pixels high, as one number for each column: bit n is the pixel in row n. Python has masks of NumPy for the same.
//! The readers of the gain messages and of the minimap's title ask such lines the same questions many times, and in this form a question about a
//! whole column is one step.

use std::ops::Range;

use picture::{Font, Mask, View};

use crate::names::ROWS;
use crate::panels::Fault;

/// One column of a line.
pub type Column = u16;
/// A line's columns from left to right.
pub type Ink = Vec<Column>;

/// A column full of ink.
pub const FULL: Column = (1 << ROWS) - 1;
/// The lowest pixel of a column.
pub const LOWEST: Column = 1 << (ROWS - 1);

/// The mask's ink. Rows below the eleventh are left out.
pub fn of(mask: View<1>) -> Ink {
    let mut ink = vec![0; mask.width()];
    for (row, pixels) in mask.rows().take(ROWS).enumerate() {
        for (column, [pixel]) in ink.iter_mut().zip(pixels) {
            *column |= Column::from(*pixel != 0) << row;
        }
    }
    ink
}

/// The ink as a mask, for the search for texts (`Font::texts`).
pub fn mask(ink: &[Column]) -> Mask {
    Mask::by_rows(ROWS, ink.len(), |row, pixels| {
        for ([pixel], column) in pixels.iter_mut().zip(ink) {
            *pixel = if column >> row & 1 == 1 { 255 } else { 0 };
        }
    })
}

/// The text's ink in a line of this width, with the pen starting at `start`.
pub fn drawn(font: &Font, text: &str, width: usize, start: i32) -> Result<Ink, Fault> {
    Ok(of(font.draw(text, Some(width), Some(start))?.view()))
}

/// Each column joined with the same column of another line.
pub fn joined(one: &[Column], other: &[Column], join: impl Fn(Column, Column) -> Column) -> Ink {
    one.iter().zip(other).map(|(one, other)| join(*one, *other)).collect()
}

/// The ink one pixel down and right. What leaves the line is lost.
pub fn moved(ink: &[Column]) -> Ink {
    std::iter::once(0).chain(ink.iter().map(|column| column << 1 & FULL)).take(ink.len()).collect()
}

/// Where the ink casts its shadow: one pixel down and right, where there is no ink. Follows `_shadow` of the gain messages.
pub fn shadow(ink: &[Column]) -> Ink {
    joined(&moved(ink), ink, |moved, ink| moved & !ink)
}

/// The ink whose neighbour down and right is no ink. The lowest row and the last column are left out: their shadow lies outside the line.
pub fn edge(ink: &[Column]) -> Ink {
    let next = ink.iter().skip(1).map(|next| next >> 1 | LOWEST);
    ink.iter().zip(next.chain(std::iter::once(FULL))).map(|(column, next)| column & !next).collect()
}

/// How many pixels are set.
pub fn count(ink: impl IntoIterator<Item = Column>) -> u32 {
    ink.into_iter().map(Column::count_ones).sum()
}

pub fn any(ink: &[Column]) -> bool {
    ink.iter().any(|column| *column != 0)
}

/// The first and the last column with ink.
pub fn ends(ink: &[Column]) -> Option<(usize, usize)> {
    Some((ink.iter().position(|column| *column != 0)?, ink.iter().rposition(|column| *column != 0)?))
}

/// The stretches of columns that hold ink. Follows `columns` in `leafpeek/engine/glyphs.py`.
pub fn runs(ink: &[Column]) -> Vec<Range<usize>> {
    let mut runs: Vec<Range<usize>> = Vec::new();
    for (column, _) in ink.iter().enumerate().filter(|(_, pixels)| **pixels != 0) {
        match runs.last_mut() {
            Some(run) if run.end == column => run.end += 1,
            _ => runs.push(column..column + 1),
        }
    }
    runs
}

/// A share of so many, as NumPy's `mean` of true and false gives it. None of none.
pub fn share(some: u32, all: u32) -> Option<f64> {
    (all > 0).then(|| f64::from(some) / f64::from(all))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shadow_and_edge_end_at_the_line_s_border() {
        assert_eq!(shadow(&[0b11, 0b1, LOWEST]), [0, 0b110, 0b10]);
        assert_eq!(edge(&[0b11, 0b110, 0b1]), [0b0, 0b110, 0]);
        assert_eq!(edge(&[LOWEST | 1, 0]), [1, 0]);
    }

    #[test]
    fn ink_is_the_same_as_a_mask() {
        let ink = vec![0, 0b101, FULL, 0, LOWEST];
        assert_eq!(of(mask(&ink).view()), ink);
        assert_eq!((runs(&ink), ends(&ink), ends(&[0, 0])), (vec![1..3, 4..5], Some((1, 4)), None));
    }
}
