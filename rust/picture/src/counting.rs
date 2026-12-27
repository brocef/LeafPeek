//! Counting, at each place of a mask, how many pixels of a small shape fall on it: what the search for the pointer's hand does. Python has a Fourier
//! transform and correlations for that (`builtin/pointer.py`), whose results it rounds to whole numbers or gives a margin; here they are counted.

use crate::{Grid, View};

/// The side of a shape's square: that of the pictures of the pointer's hand.
const SIDE: usize = 32;

/// A mask held as bits, with nothing around it so that a shape may lie partly outside. A shape's place is its top left corner in the
/// mask with that margin, as in Python: place (0, 0) is `margin` rows above and columns left of the mask's own corner.
#[derive(Debug, Clone)]
pub struct Bits {
    places: (usize, usize),
    words: Grid<u64>,
}

/// A shape of at most 32 x 32 pixels.
#[derive(Debug, Clone)]
pub struct Shape {
    rows: [u32; SIDE],
    pixels: u32,
}

/// One thing asked of a place: that at least so many of the shape's pixels fall on the mask.
#[derive(Debug, Clone, Copy)]
pub struct Test<'a> {
    pub mask: &'a Bits,
    pub shape: &'a Shape,
}

/// A place that passed every test, with the counts in the tests' order.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Counted<const T: usize> {
    pub row: usize,
    pub column: usize,
    pub counts: [u32; T],
}

impl Shape {
    /// The pixels of this mask that are not 0. What lies beyond 32 rows or columns is left out.
    pub fn new(mask: View<'_, 1>) -> Self {
        let mut rows = [0; SIDE];
        for (bits, row) in rows.iter_mut().zip(mask.rows()) {
            *bits = row.iter().take(SIDE).enumerate().fold(0, |bits, (at, value)| bits | u32::from(value[0] != 0) << at);
        }
        Self { rows, pixels: rows.iter().map(|row| row.count_ones()).sum() }
    }

    /// How many pixels it has.
    pub fn pixels(&self) -> u32 {
        self.pixels
    }
}

impl Bits {
    /// `margin` is 31 for the pointer, so that every place with at least one pixel inside is there (`_padded`).
    pub fn new(mask: View<'_, 1>, margin: usize) -> Self {
        let (height, width) = (mask.height() + 2 * margin, mask.width() + 2 * margin);
        // One word more than needed, so that the bits after any place can be read from two words.
        let mut words = Grid::filled(height, width / 64 + 2, 0_u64);
        for (row, pixels) in mask.rows().enumerate() {
            let words = words.row_mut(row + margin);
            for (at, _) in pixels.iter().enumerate().filter(|(_, value)| value[0] != 0) {
                if let Some(word) = words.get_mut((at + margin) / 64) {
                    *word |= 1 << ((at + margin) % 64);
                }
            }
        }
        Self { places: ((height + 1).saturating_sub(SIDE), (width + 1).saturating_sub(SIDE)), words }
    }

    /// How many rows and columns of places there are, as `cv2.matchTemplate` gives them for a shape of 32 x 32.
    pub fn places(&self) -> (usize, usize) {
        self.places
    }

    /// How many of the shape's pixels fall on the mask, with the shape at this place (`_counted`). 0 for a place that there is not.
    pub fn count(&self, shape: &Shape, row: usize, column: usize) -> u32 {
        if row >= self.places.0 || column >= self.places.1 {
            return 0;
        }
        let (word, shift) = (column / 64, column % 64);
        let mut count = 0;
        for (off, shape) in shape.rows.iter().enumerate() {
            let words = self.words.row(row + off);
            let (Some(&first), Some(&second)) = (words.get(word), words.get(word + 1)) else { continue };
            let bits = (first >> shift | (second << 1) << (63 - shift)) as u32;
            count += (bits & shape).count_ones();
        }
        count
    }

    /// `count` at every place (`_correlated`). Slow over a large mask: `places_holding` looks only where it can matter.
    pub fn counts(&self, shape: &Shape) -> Grid<u32> {
        Grid::made(self.places.0, self.places.1, |row, column| self.count(shape, row, column))
    }

    /// At every place, how many pixels of the mask the whole 32 x 32 square holds: the `cv2.boxFilter` in `_regions`. No shape can have more there.
    pub fn held(&self) -> Grid<u16> {
        let (rows, columns) = self.places;
        let mut found = Grid::filled(rows, columns, 0_u16);
        let bits = |row: usize| self.words.row(row).iter().flat_map(|word| (0..64).map(move |at| (word >> at & 1) as u8)).take(columns + SIDE - 1);
        let mut sums = vec![0_u8; columns + SIDE - 1];
        for row in 0..(SIDE - 1).min(self.words.height()) {
            sums.iter_mut().zip(bits(row)).for_each(|(sum, bit)| *sum += bit);
        }
        for row in 0..rows {
            sums.iter_mut().zip(bits(row + SIDE - 1)).for_each(|(sum, bit)| *sum += bit);
            let mut held: u16 = sums.iter().take(SIDE - 1).map(|sum| u16::from(*sum)).sum();
            for ((out, entering), leaving) in found.row_mut(row).iter_mut().zip(sums.iter().skip(SIDE - 1)).zip(&sums) {
                held += u16::from(*entering);
                *out = held;
                held -= u16::from(*leaving);
            }
            sums.iter_mut().zip(bits(row)).for_each(|(sum, bit)| *sum -= bit);
        }
        found
    }
}

/// The places, row by row, where every test counts at least `fewest(test, row, column)` pixels, with their counts: what `_left` finds with its Fourier
/// transforms. `held` is `Bits::held` of each test's mask: it rules out nearly every place without looking at the shape. The masks have the same size.
pub fn places_holding<const T: usize>(tests: [Test<'_>; T], held: [&Grid<u16>; T], fewest: impl Fn(usize, usize, usize) -> u32) -> Vec<Counted<T>> {
    let rows = tests.iter().map(|test| test.mask.places.0).min().unwrap_or(0);
    let columns = tests.iter().map(|test| test.mask.places.1).min().unwrap_or(0);
    let mut found = vec![];
    for row in 0..rows {
        let held = held.map(|held| held.row(row));
        'places: for column in 0..columns {
            for (test, held) in held.iter().enumerate() {
                if held.get(column).is_none_or(|held| u32::from(*held) < fewest(test, row, column)) {
                    continue 'places;
                }
            }
            let mut counts = [0; T];
            for (number, (test, count)) in tests.iter().zip(&mut counts).enumerate() {
                *count = test.mask.count(test.shape, row, column);
                if *count < fewest(number, row, column) {
                    continue 'places;
                }
            }
            found.push(Counted { row, column, counts });
        }
    }
    found
}
