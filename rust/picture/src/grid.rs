//! A table of values of any kind, one for each pixel: scores, counts, numbers of pieces.

/// Rows of values. `Pixels` is the same for bytes; this is for everything else.
#[derive(Debug, Clone, PartialEq)]
pub struct Grid<T> {
    height: usize,
    width: usize,
    values: Vec<T>,
}

impl<T: Copy> Grid<T> {
    /// None when the number of values does not fit the size.
    pub fn new(height: usize, width: usize, values: Vec<T>) -> Option<Self> {
        (height.checked_mul(width)? == values.len()).then_some(Self { height, width, values })
    }

    pub fn filled(height: usize, width: usize, value: T) -> Self {
        Self { height, width, values: vec![value; height * width] }
    }

    /// Each value worked out from its row and column.
    pub fn made(height: usize, width: usize, mut value: impl FnMut(usize, usize) -> T) -> Self {
        let mut values = Vec::with_capacity(height * width);
        for row in 0..height {
            values.extend((0..width).map(|column| value(row, column)));
        }
        Self { height, width, values }
    }

    pub fn height(&self) -> usize {
        self.height
    }

    pub fn width(&self) -> usize {
        self.width
    }

    pub fn at(&self, row: usize, column: usize) -> Option<T> {
        self.row(row).get(column).copied()
    }

    /// One row, or an empty one below the last.
    pub fn row(&self, row: usize) -> &[T] {
        if row >= self.height {
            return &[];
        }
        self.values.get(row * self.width..(row + 1) * self.width).unwrap_or(&[])
    }

    pub fn row_mut(&mut self, row: usize) -> &mut [T] {
        if row >= self.height {
            return &mut [];
        }
        self.values.get_mut(row * self.width..(row + 1) * self.width).unwrap_or(&mut [])
    }

    pub fn rows(&self) -> impl Iterator<Item = &[T]> {
        (0..self.height).map(|row| self.row(row))
    }

    /// All values, row by row.
    pub fn values(&self) -> &[T] {
        &self.values
    }
}
