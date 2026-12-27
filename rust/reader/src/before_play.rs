//! The screens before play: the login, "Select a world/channel" and "Select a character". Follows `leafpeek/builtin/before_play.py`.
//!
//! The game draws the same open book on a wooden table behind all three. Four pieces of the book's edge, where no text of the game ever stands, are its
//! marks: the spine's top, the page's top right corner, the clasp and the spine's foot. They are compared in grey, so a book that fades to black is still
//! found.

use std::borrow::Cow;
use std::sync::LazyLock;

use picture::{Area, Mask, Pixels, View, grey, halved, resized};

use crate::tables::templates::{self, Picture};

/// A place in a picture: left, top, width and height.
pub type Place = (usize, usize, usize, usize);
/// A width and a height.
pub type Size = (usize, usize);

/// The size that the marks were cut at.
pub const NORMAL: Size = (1366, 768);
/// The size of a larger window on Windows, at which the game draws the same book 1.875 times as large.
pub const LARGE: Size = (2560, 1440);
/// The marks' places by the size of the game's picture. Only measured sizes: how the game draws the book at another one was not seen, so there it is not
/// recognised. The marks are never searched for anywhere else.
const PLACES: [(Size, [Place; 4]); 2] = [
    (NORMAL, [(190, 48, 70, 34), (1100, 60, 85, 70), (1085, 650, 105, 95), (150, 690, 150, 60)]),
    (LARGE, [(356, 90, 131, 64), (2062, 112, 159, 131), (2034, 1219, 197, 178), (281, 1294, 281, 112)]),
];
/// Of the correlation: 1 is the same but for brightness and contrast, 0 is unrelated.
const MATCH: f64 = 0.9;
/// Marks of the four, so that the mouse pointer or a window can cover one.
const ENOUGH: usize = 3;
/// The most rows that a browser's picture of the window can have above the game.
const TITLE_BAR: usize = 40;

/// The area at a place that lies so many pixels farther right and down.
pub(crate) fn area_at((x, y, width, height): Place, (right, down): (usize, usize)) -> Area {
    Area { top: y + down, left: x + right, height, width }
}

/// A small grey picture that others are compared with, and what the comparison needs of it: the sum of its values, and how much they vary.
pub struct Mark {
    picture: Mask,
    sum: i64,
    varies: i64,
}

/// How much values vary, from how many there are, their sum and the sum of their squares: the squared differences from the mean added up, times the number
/// of values. A whole number, so no digit is lost.
fn varying(number: i64, sum: i64, squares: i64) -> i64 {
    number * squares - sum * sum
}

impl Mark {
    /// Follows `varying`.
    pub fn new(picture: Mask) -> Self {
        let mut sums = Sums::default();
        picture.view().rows().for_each(|row| sums.add(row, row));
        let varies = varying(sums.number, sums.sum, sums.squares);
        Self { picture, sum: sums.sum, varies }
    }

    /// The part of a stored picture at this place.
    pub fn cut(picture: &Mask, place: Place) -> Self {
        Self::new(picture.view().cut(area_at(place, (0, 0))).copied())
    }

    /// How alike a piece of a picture is to the mark, as a correlation from -1 to 1; 0 for a piece of one colour, which is like nothing, and for one that
    /// is not as large as the mark. Follows `like`.
    ///
    /// Python subtracts the mean first and adds up numbers of 32 bits, so its sixth digit or so depends on the computer. Here whole numbers are added, and
    /// only the last step rounds.
    pub fn like(&self, piece: View) -> f64 {
        if (piece.height(), piece.width()) != (self.picture.height(), self.picture.width()) {
            return 0.0;
        }
        let piece = grey(piece);
        let mut sums = Sums::default();
        piece.view().rows().zip(self.picture.view().rows()).for_each(|(row, own)| sums.add(row, own));
        let varies = varying(sums.number, sums.sum, sums.squares);
        // The size of all differences from the mean together must be 1 at least
        if varies < sums.number || self.varies == 0 {
            return 0.0;
        }
        (sums.number * sums.products - sums.sum * self.sum) as f64 / ((varies as f64).sqrt() * (self.varies as f64).sqrt())
    }
}

/// What is added up over a piece and the mark that it is compared with.
#[derive(Default)]
struct Sums {
    number: i64,
    sum: i64,
    squares: i64,
    products: i64,
}

impl Sums {
    fn add(&mut self, piece: &[[u8; 1]], mark: &[[u8; 1]]) {
        // One row fits into 32 bits, in which the compiler adds many at once
        let (mut sum, mut squares, mut products) = (0_u32, 0_u32, 0_u32);
        for ([one], [other]) in piece.iter().zip(mark) {
            let (one, other) = (u32::from(*one), u32::from(*other));
            sum += one;
            squares += one * one;
            products += one * other;
        }
        self.number += piece.len() as i64;
        self.sum += i64::from(sum);
        self.squares += i64::from(squares);
        self.products += i64::from(products);
    }
}

/// The marks of one size side by side in a file, in the order of their places.
pub(crate) fn side_by_side(file: &Picture, places: &[Place; 4]) -> [Mask; 4] {
    let (together, mut left) = (file.grey(), 0);
    places.map(|(_, _, width, height)| {
        let mark = together.view().cut(Area { top: 0, left, height, width }).copied();
        left += width;
        mark
    })
}

/// The marks as large as the game draws them at each size of `PLACES`, made once. Follows `marks` and `_prepared`.
static MARKS: LazyLock<[[Mark; 4]; 2]> = LazyLock::new(|| {
    PLACES.map(|(size, places)| {
        let mut places = places.into_iter();
        side_by_side(&templates::BEFORE_PLAY, &PLACES[0].1).map(|mark| match places.next() {
            Some((_, _, width, height)) if size != NORMAL => Mark::new(resized(mark.view(), height, width)),
            _ => Mark::new(mark),
        })
    })
});

/// The size among `PLACES` whose places hold for a picture of this width and height, and how many pixels of it one of the game's takes; None for any other
/// size. Above the game there may be a title bar. A browser sends exactly twice the size from a Retina screen. Follows `measured`.
pub fn measured(width: usize, height: usize) -> Option<(Size, usize)> {
    [1, 2].into_iter().filter(|scale| width.is_multiple_of(*scale) && height.is_multiple_of(*scale)).find_map(|scale| {
        let fits = |&&((wide, high), _): &&(Size, [Place; 4])| width / scale == wide && (high..=high + TITLE_BAR).contains(&(height / scale));
        PLACES.iter().find(fits).map(|(size, _)| (*size, scale))
    })
}

/// Whether the book would be recognised in a picture of this size. Follows `book_known`.
pub fn book_known(pixels: &Pixels) -> bool {
    measured(pixels.width(), pixels.height()).is_some()
}

/// Whether `book_at` would give a picture of this size at 1366 x 768, for a reader whose own places on these screens are those of that size. Follows
/// `grid_known`.
pub fn grid_known(pixels: &Pixels) -> bool {
    measured(pixels.width(), pixels.height()).is_some_and(|(size, _)| size == NORMAL)
}

/// The game's part of a picture that `book_at` gave, at 1366 x 768; None when its size is not known. The game enlarges these screens smoothly at a larger
/// size, and smooth shrinking gives them back. Follows `at_normal`.
pub fn at_normal(book: &Pixels) -> Option<Cow<'_, Pixels>> {
    let (size, _) = measured(book.width(), book.height())?;
    if size == NORMAL && book.height() == NORMAL.1 {
        return Some(Cow::Borrowed(book));
    }
    let game = book.view().cut(Area { top: book.height() - size.1, left: 0, height: size.1, width: book.width() });
    Some(Cow::Owned(if size == NORMAL { game.copied() } else { resized(game, NORMAL.1, NORMAL.0) }))
}

/// How alike each mark is to its place in a picture of the game, which begins `above` rows below the picture's top. Only the pieces are halved, which is
/// quicker than the whole picture.
pub(crate) fn scores(pixels: &Pixels, places: &[Place; 4], marks: &[Mark; 4], scale: usize, above: usize) -> [f64; 4] {
    let mut marks = marks.iter();
    places.map(|(x, y, width, height)| {
        let piece = pixels.view().cut(Area { top: scale * (above + y), left: scale * x, height: scale * height, width: scale * width });
        marks.next().map_or(0.0, |mark| if scale == 2 { mark.like(halved(piece).view()) } else { mark.like(piece) })
    })
}

/// How alike each of the four marks is to its place; None when the picture has no known size. For `book_at` and the comparison with Python.
pub(crate) fn book_scores(pixels: &Pixels) -> Option<[f64; 4]> {
    let (size, scale) = measured(pixels.width(), pixels.height())?;
    let ((_, places), marks) = PLACES.iter().zip(MARKS.iter()).find(|((one, _), _)| *one == size)?;
    Some(scores(pixels, places, marks, scale, pixels.height() / scale - size.1))
}

/// The picture when it shows the book, else None. Follows `book_at`.
///
/// It is given at the size that the game drew it: one that a browser sent at twice the size is halved. So a game at 1366 x 768 gives its normal size, and a
/// game at 2560 x 1440 a picture 2560 wide, in which everything stands 1.875 times as far from the corner. `grid_known` tells the two apart. A title bar
/// above the game stays in it, so places in it are counted from the bottom.
pub fn book_at(pixels: &Pixels) -> Option<Cow<'_, Pixels>> {
    let (_, scale) = measured(pixels.width(), pixels.height())?;
    if book_scores(pixels)?.iter().filter(|score| **score >= MATCH).count() < ENOUGH {
        return None;
    }
    Some(if scale == 2 { Cow::Owned(halved(pixels.view())) } else { Cow::Borrowed(pixels) })
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "before_play:NORMAL" => NORMAL,
    "before_play:PLACES" => PLACES,
    "before_play:MATCH" => MATCH,
    "before_play:ENOUGH" => ENOUGH,
    "before_play:TITLE_BAR" => TITLE_BAR,
}

#[cfg(test)]
mod tests {
    use super::*;

    fn one_colour(width: usize, height: usize) -> Pixels {
        Pixels::by_rows(height, width, |_, row| row.fill([90; 3]))
    }

    #[test]
    fn a_mark_is_like_itself_and_nothing_is_like_one_colour() {
        for mark in MARKS.iter().flatten() {
            let own = Pixels::by_rows(mark.picture.height(), mark.picture.width(), |row, into| {
                into.iter_mut().zip(mark.picture.view().row(row)).for_each(|(into, [value])| *into = [*value; 3]);
            });
            assert!((mark.like(own.view()) - 1.0).abs() < 1e-12);
            assert!(mark.like(one_colour(own.width(), own.height()).view()).abs() < 1e-12);
            assert!(mark.like(one_colour(own.width(), own.height() - 1).view()).abs() < 1e-12);
        }
    }

    #[test]
    fn a_picture_that_came_at_its_own_size_is_not_copied() {
        let mut book = one_colour(NORMAL.0, NORMAL.1).view().copied();
        for ((x, y, ..), mark) in PLACES[0].1.iter().zip(side_by_side(&templates::BEFORE_PLAY, &PLACES[0].1)) {
            book = Pixels::by_rows(NORMAL.1, NORMAL.0, |row, into| {
                into.copy_from_slice(book.view().row(row));
                let marked = row.checked_sub(*y).map_or(&[][..], |row| mark.view().row(row));
                into.iter_mut().skip(*x).zip(marked).for_each(|(into, [value])| *into = [*value; 3]);
            });
        }
        assert!(matches!(book_at(&book), Some(Cow::Borrowed(same)) if std::ptr::eq(same, &book)));
        let doubled = Pixels::by_rows(2 * NORMAL.1, 2 * NORMAL.0, |row, into| {
            into.chunks_mut(2).zip(book.view().row(row / 2)).for_each(|(two, pixel)| two.fill(*pixel));
        });
        assert_eq!(book_at(&doubled).as_deref(), Some(&book));
        assert!(book_at(&one_colour(NORMAL.0, NORMAL.1)).is_none());
    }
}
