//! The pixels of a picture, a cut-out of it that copies nothing, and one-value pictures such as grey ones and masks.

/// A place in a picture, in pixels. As in Python's slices, `top` and `left` belong to it, and `top + height` and `left + width` do not.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Area {
    pub top: usize,
    pub left: usize,
    pub height: usize,
    pub width: usize,
}

/// A picture of `N` values for each pixel, row by row. Colours are blue, green, red, as OpenCV has them.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Pixels<const N: usize = 3> {
    height: usize,
    width: usize,
    values: Vec<[u8; N]>,
}

/// One value for each pixel: a grey picture, or a mask of 0 and 255.
pub type Mask = Pixels<1>;

/// A cut-out of a picture. It knows where in the whole picture it lies, which Python found out by addresses in memory.
#[derive(Debug, Clone, Copy)]
pub struct View<'a, const N: usize = 3> {
    whole: &'a Pixels<N>,
    area: Area,
}

impl<const N: usize> Pixels<N> {
    /// None when the number of values does not fit the size.
    pub fn new(height: usize, width: usize, values: Vec<[u8; N]>) -> Option<Self> {
        (height.checked_mul(width)? == values.len()).then_some(Self { height, width, values })
    }

    /// A picture whose rows are written one after the other: `write` gets the number of a row and the row, all 0. So it always has its size, and nothing can fail.
    pub fn by_rows(height: usize, width: usize, mut write: impl FnMut(usize, &mut [[u8; N]])) -> Self {
        let mut values = vec![[0; N]; height * width];
        if width > 0 {
            values.chunks_exact_mut(width).enumerate().for_each(|(row, into)| write(row, into));
        }
        Self { height, width, values }
    }

    pub fn height(&self) -> usize {
        self.height
    }

    pub fn width(&self) -> usize {
        self.width
    }

    /// One row to write in, or an empty one below the last.
    pub fn row_mut(&mut self, row: usize) -> &mut [[u8; N]] {
        if row >= self.height {
            return &mut [];
        }
        self.values.get_mut(row * self.width..(row + 1) * self.width).unwrap_or(&mut [])
    }

    pub fn view(&self) -> View<'_, N> {
        View { whole: self, area: Area { top: 0, left: 0, height: self.height, width: self.width } }
    }
}

impl<'a, const N: usize> View<'a, N> {
    pub fn height(&self) -> usize {
        self.area.height
    }

    pub fn width(&self) -> usize {
        self.area.width
    }

    /// Where it lies in the whole picture.
    pub fn area(&self) -> Area {
        self.area
    }

    /// The part of this cut-out at `area`, which is counted from its own corner. Like a slice in Python, what reaches beyond is cut off.
    pub fn cut(&self, area: Area) -> View<'a, N> {
        let (top, left) = (area.top.min(self.area.height), area.left.min(self.area.width));
        let (height, width) = (area.height.min(self.area.height - top), area.width.min(self.area.width - left));
        View { whole: self.whole, area: Area { top: self.area.top + top, left: self.area.left + left, height, width } }
    }

    /// One row, or an empty one below the last.
    pub fn row(&self, row: usize) -> &'a [[u8; N]] {
        if row >= self.area.height {
            return &[];
        }
        let start = (self.area.top + row) * self.whole.width + self.area.left;
        self.whole.values.get(start..start + self.area.width).unwrap_or(&[])
    }

    pub fn rows(&self) -> impl Iterator<Item = &'a [[u8; N]]> + use<'a, N> {
        let view = *self;
        (0..view.area.height).map(move |row| view.row(row))
    }

    pub fn pixel(&self, row: usize, column: usize) -> Option<[u8; N]> {
        self.row(row).get(column).copied()
    }

    /// A picture of its own.
    pub fn copied(&self) -> Pixels<N> {
        let mut values = Vec::with_capacity(self.area.height * self.area.width); // all of the room at once, and no more than that
        self.rows().for_each(|row| values.extend_from_slice(row));
        Pixels { height: self.area.height, width: self.area.width, values }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_cut_of_a_cut_knows_its_place_and_ends_at_the_edge() {
        let whole = Pixels::<1>::new(4, 5, (0..20).map(|n| [n]).collect()).ok_or("size").map_err(|e| e.to_string());
        let Ok(whole) = whole else { return assert!(whole.is_ok()) };
        let cut = whole.view().cut(Area { top: 1, left: 1, height: 9, width: 3 }).cut(Area { top: 1, left: 1, height: 1, width: 9 });
        assert_eq!(cut.area(), Area { top: 2, left: 2, height: 1, width: 2 });
        assert_eq!(cut.row(0), [[12], [13]]);
        assert_eq!((cut.pixel(0, 2), cut.row(1).len()), (None, 0));
        assert_eq!(cut.copied(), Pixels { height: 1, width: 2, values: vec![[12], [13]] });
        assert_eq!(Pixels::<3>::new(2, 2, vec![[0; 3]; 3]), None);
        let written = Pixels::<1>::by_rows(2, 2, |row, into| into.iter_mut().enumerate().for_each(|(column, value)| *value = [(10 * row + column) as u8]));
        assert_eq!(Some(written), Pixels::<1>::new(2, 2, vec![[0], [1], [10], [11]]));
        assert_eq!(Pixels::<1>::by_rows(3, 0, |_, _| ()).height(), 3);
        let mut changed = Pixels::<1>::by_rows(2, 2, |_, _| ());
        changed.row_mut(1).fill([7]);
        assert_eq!(changed.row_mut(2).len(), 0);
        assert_eq!((changed.view().row(0), changed.view().row(1)), (&[[0], [0]][..], &[[7], [7]][..]));
    }
}
