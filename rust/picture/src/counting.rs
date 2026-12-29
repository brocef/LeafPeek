//! Counting, at each place of a mask, how many pixels of a small shape fall on it: what the search for the pointer's hand does. Python has a Fourier
//! transform and correlations for that (`builtin/pointer.py`), whose results it rounds to whole numbers or gives a margin; here they are counted.

use std::ops::Range;

use crate::{Grid, View};

/// The side of a shape's square: that of the pictures of the pointer's hand.
const SIDE: usize = 32;

/// How far a shape's top left corner may lie outside the area, so that at least one row and column of it is still inside: `OUT` in Python.
const OUT: usize = SIDE - 1;

/// A shape of at most 32 x 32 pixels.
#[derive(Debug, Clone)]
pub struct Shape {
    /// Each row's pixels as bits, the leftmost one lowest.
    rows: [u32; SIDE],
    /// At `[y][x]`, how many pixels it has above row y and left of column x. So the pixels in any box are found from four numbers.
    before: [[u16; SIDE + 1]; SIDE + 1],
}

impl Shape {
    /// The pixels of this mask that are not 0. What lies beyond 32 rows or columns is left out.
    pub fn new(mask: View<'_, 1>) -> Self {
        let mut shape = Self { rows: [0; SIDE], before: [[0; SIDE + 1]; SIDE + 1] };
        let mut above = [0_u16; SIDE + 1];
        for (row, (bits, before)) in shape.rows.iter_mut().zip(shape.before.iter_mut().skip(1)).enumerate() {
            let mut in_row = 0;
            let pixels = mask.row(row).iter().map(|value| value[0] != 0).chain(std::iter::repeat(false));
            for (column, (pixel, above)) in pixels.zip(above.iter_mut().skip(1)).enumerate() {
                *bits |= u32::from(pixel) << column;
                in_row += u16::from(pixel);
                *above += in_row;
            }
            *before = above;
        }
        shape
    }

    /// How many pixels it has.
    pub fn pixels(&self) -> u32 {
        self.rows.iter().map(|row| row.count_ones()).sum()
    }

    /// How many of its pixels fall inside an area of this height and width, with the shape at this place (`_Inside` in Python). As everywhere
    /// here, place (0, 0) is 31 rows above and 31 columns left of the area's corner.
    pub fn inside(&self, (height, width): (usize, usize), row: usize, column: usize) -> u32 {
        let part = |at: usize, length: usize| (OUT.saturating_sub(at).min(SIDE), (length + OUT).saturating_sub(at).min(SIDE));
        let ((top, bottom), (left, right)) = (part(row, height), part(column, width));
        if top >= bottom || left >= right {
            return 0;
        }
        let before = |y: usize, x: usize| u32::from(self.before.get(y).and_then(|row| row.get(x)).copied().unwrap_or(0));
        before(bottom, right) + before(top, left) - before(top, right) - before(bottom, left)
    }
}

/// A mask held as bits, with 31 pixels of nothing on every side, so that a shape may lie partly outside (`_padded` in Python).
#[derive(Debug, Clone)]
pub struct Bits {
    /// The mask's own height and width.
    size: (usize, usize),
    /// How many rows the mask has with its margin.
    tall: usize,
    /// For every 32nd column, one after the other: for each row, the 64 pixels from that column on, the leftmost one lowest. So the 32 pixels
    /// from any column on lie in one number, and those of the 32 rows of a shape next to each other.
    strips: Vec<u64>,
}

impl Bits {
    pub fn new(mask: View<'_, 1>) -> Self {
        let size = (mask.height(), mask.width());
        let (tall, wide) = (size.0 + 2 * OUT, size.1 + 2 * OUT);
        let mut strips = vec![0_u64; tall * (wide / SIDE + 1)];
        for (row, pixels) in mask.rows().enumerate() {
            // The row's first piece is one pixel long, so that the later ones begin at every 32nd column.
            let (first, rest) = pixels.split_at(pixels.len().min(SIDE - OUT));
            let pieces = std::iter::once((first, OUT)).chain(rest.chunks(SIDE).map(|piece| (piece, 0)));
            for (number, (piece, from)) in pieces.enumerate() {
                let bits = piece.iter().enumerate().fold(0_u64, |bits, (at, value)| bits | u64::from(value[0] != 0) << at) << from;
                if let Some(strip) = strips.get_mut(number * tall + OUT + row) {
                    *strip |= bits;
                }
                if let Some(strip) = number.checked_sub(1).and_then(|before| strips.get_mut(before * tall + OUT + row)) {
                    *strip |= bits << SIDE;
                }
            }
        }
        Self { size, tall, strips }
    }

    /// How many rows and columns of places there are: every one where a part of the shape's square lies inside, as `cv2.matchTemplate` gives them.
    pub fn places(&self) -> (usize, usize) {
        (self.size.0 + OUT, self.size.1 + OUT)
    }

    /// The numbers that hold the 32 rows from this place on, and by how much to move them.
    fn window(&self, row: usize, column: usize) -> Option<(&[u64; SIDE], usize)> {
        let (rows, columns) = self.places();
        if row >= rows || column >= columns {
            return None;
        }
        Some((self.strips.get(column / SIDE * self.tall + row..)?.first_chunk()?, column % SIDE))
    }

    /// How many of the shape's pixels fall on the mask, with the shape at this place (`_counted`). 0 for a place that there is not.
    pub fn count(&self, shape: &Shape, row: usize, column: usize) -> u32 {
        let Some((window, by)) = self.window(row, column) else { return 0 };
        window.iter().zip(&shape.rows).map(|(bits, shape)| ((bits >> by) as u32 & shape).count_ones()).sum()
    }

    /// `count`, when it is at least `fewest`. It stops as soon as too many of the shape's pixels have missed the mask.
    fn count_of(&self, shape: &Shape, row: usize, column: usize, fewest: u32) -> Option<u32> {
        let (window, by) = self.window(row, column)?;
        let pixels = u32::from(*shape.before.last()?.last()?);
        let may_miss = pixels.checked_sub(fewest)?;
        let mut missed = 0;
        for (window, shape) in window.as_chunks::<8>().0.iter().zip(shape.rows.as_chunks::<8>().0) {
            missed += window.iter().zip(shape).map(|(bits, shape)| (!((bits >> by) as u32) & shape).count_ones()).sum::<u32>();
            if missed > may_miss {
                return None;
            }
        }
        Some(pixels - missed)
    }

    /// `count` at every place (`_correlated`). Slow over a large mask: `places_holding` looks only where it can matter.
    pub fn counts(&self, shape: &Shape) -> Grid<u32> {
        let (rows, columns) = self.places();
        Grid::made(rows, columns, |row, column| self.count(shape, row, column))
    }

    /// At every place, how many pixels of the mask the whole 32 x 32 square holds: the `cv2.boxFilter` in `_regions`. No shape can have more there.
    pub fn held(&self) -> Grid<u16> {
        let (rows, columns) = self.places();
        let mut found = Grid::filled(rows, columns, 0_u16);
        // Of each column, how many pixels the 32 rows of the square have there.
        let mut sums = vec![0_u8; (columns + OUT).next_multiple_of(SIDE)];
        let mut change = |row: usize, by: u8| {
            for (sums, strip) in sums.as_chunks_mut::<SIDE>().0.iter_mut().zip(self.strips.chunks_exact(self.tall)) {
                let bits = strip.get(row).copied().unwrap_or(0) as u32;
                if bits != 0 {
                    sums.iter_mut().enumerate().for_each(|(at, sum)| *sum = sum.wrapping_add((bits >> at & 1) as u8 * by));
                }
            }
            sums.clone()
        };
        for row in 0..OUT {
            change(row, 1);
        }
        for row in 0..rows {
            let sums = change(row + OUT, 1);
            let mut held: u16 = sums.iter().take(OUT).map(|sum| u16::from(*sum)).sum();
            for ((out, entering), leaving) in found.row_mut(row).iter_mut().zip(sums.iter().skip(OUT)).zip(&sums) {
                held += u16::from(*entering);
                *out = held;
                held -= u16::from(*leaving);
            }
            change(row, u8::MAX); // 255 is one less, for a number of 8 bits
        }
        found
    }
}

/// One thing asked of a place: of the shape's pixels inside the area, at least this share, less half a pixel, must fall on the mask, and at least `least`.
#[derive(Debug, Clone, Copy)]
pub struct Test<'a> {
    pub mask: &'a Bits,
    /// `Bits::held` of the same mask.
    pub held: &'a Grid<u16>,
    pub shape: &'a Shape,
    pub share: f64,
    pub least: u32,
}

impl Test<'_> {
    /// The fewest pixels that pass at a place.
    fn fewest(&self, row: usize, column: usize) -> u16 {
        let inside = f64::from(self.shape.inside(self.mask.size, row, column));
        ((self.share * inside - 0.5).ceil().max(0.0) as u32).max(self.least).min(u32::from(u16::MAX)) as u16
    }
}

/// A place that passed every test, with the counts in the tests' order.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Counted<const T: usize> {
    pub row: usize,
    pub column: usize,
    pub counts: [u32; T],
}

/// The places, row by row, that pass every test: what `_left` finds with its Fourier transforms, and `_exact_candidates` with a share of 1. The
/// masks have the same size. It is quickest with the test first that the fewest places pass.
pub fn places_holding<const T: usize>(tests: [Test<'_>; T]) -> Vec<Counted<T>> {
    let Some(first) = tests.first() else { return vec![] };
    let ((height, _), (rows, columns)) = (first.mask.size, first.mask.places());
    let mut fewest = tests.map(|_| vec![0_u16; columns]);
    let (mut may, mut found) = (vec![false; columns], vec![]);
    for row in 0..rows {
        // From one row to the next the limits change only while the shape reaches over the area's top or bottom.
        if row <= OUT || row >= height {
            for (test, fewest) in tests.iter().zip(&mut fewest) {
                fewest.iter_mut().enumerate().for_each(|(column, fewest)| *fewest = test.fewest(row, column));
            }
        }
        // What the whole square holds rules out nearly every place, without a look at the shape.
        may.fill(true);
        for (test, fewest) in tests.iter().zip(&fewest) {
            may.iter_mut().zip(test.held.row(row)).zip(fewest).for_each(|((may, held), fewest)| *may &= held >= fewest);
        }
        'places: for (column, _) in may.iter().enumerate().filter(|(_, may)| **may) {
            let mut counts = [0; T];
            for ((test, fewest), count) in tests.iter().zip(&fewest).zip(&mut counts) {
                let fewest = fewest.get(column).copied().unwrap_or(0);
                match test.mask.count_of(test.shape, row, column, u32::from(fewest)) {
                    Some(counted) => *count = counted,
                    None => continue 'places,
                }
            }
            found.push(Counted { row, column, counts });
        }
    }
    found
}

/// The rows and columns of the places that `places_holding` finds with this one test, but only in these rows and columns, such as those where the shape
/// lies over an area's side. It has a loop of its own: when the one above could be asked for a part, every other use of it took a fifth longer (2026-12-29).
pub fn places_within(test: Test<'_>, rows: Range<usize>, columns: Range<usize>) -> Vec<(usize, usize)> {
    let ((height, _), (tall, wide)) = (test.mask.size, test.mask.places());
    let (first, columns) = (rows.start, columns.start..columns.end.min(wide));
    let (mut fewest, mut found) = (Vec::new(), Vec::new());
    for row in first..rows.end.min(tall) {
        // As above, the limits change only over the area's top and bottom.
        if row == first || row <= OUT || row >= height {
            fewest.clear();
            fewest.extend(columns.clone().map(|column| test.fewest(row, column)));
        }
        let held = test.held.row(row).iter().skip(columns.start);
        for ((column, fewest), _) in columns.clone().zip(&fewest).zip(held).filter(|((_, fewest), held)| held >= fewest) {
            if test.mask.count_of(test.shape, row, column, u32::from(*fewest)).is_some() {
                found.push((row, column));
            }
        }
    }
    found
}
