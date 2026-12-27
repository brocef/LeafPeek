//! The Cash Shop's own screen, at 2560 x 1440. Follows `leafpeek/builtin/cash_shop.py`.
//!
//! It has no status bar, and no other world can be entered from it. Four pieces of it are its marks: the headings "Preview", "Cash Inventory" and "Item
//! Inventory", and the tab "CART". Each is compared in grey with its own place only. The corner of the book there is none of them, since the screens before
//! play show a book too. At 1366 x 768 nobody needs to know the screen, and at no other size was it seen.

use std::sync::LazyLock;

use picture::Pixels;

use crate::before_play::{LARGE, Mark, Place, Size, measured, scores, side_by_side};
use crate::tables::templates;

const SIZE: Size = LARGE;
/// Left, top, width and height of the marks, in the order in which they stand side by side in their file.
const PLACES: [Place; 4] = [(340, 112, 130, 46), (340, 758, 250, 52), (340, 1040, 250, 50), (2040, 155, 165, 70)];
/// Of the correlation: 0.889 or more in every form in which a browser's picture can come, and 0.412 at most in other pictures.
const MATCH: f64 = 0.8;
/// Marks of the four, so that the mouse pointer, or a cart that is open, can take one away.
const ENOUGH: usize = 3;

/// Follows `_marks`.
static MARKS: LazyLock<[Mark; 4]> = LazyLock::new(|| side_by_side(&templates::CASH_SHOP, &PLACES).map(Mark::new));

/// How alike each mark's place is to the mark; None for a picture of another size. Follows `scores`.
pub(crate) fn shop_scores(pixels: &Pixels) -> Option<[f64; 4]> {
    let (size, scale) = measured(pixels.width(), pixels.height())?;
    (size == SIZE).then(|| scores(pixels, &PLACES, &MARKS, scale, pixels.height() / scale - SIZE.1))
}

/// Whether the picture shows the Cash Shop. Follows `in_sight`.
pub fn in_sight(pixels: &Pixels) -> bool {
    shop_scores(pixels).is_some_and(|scores| scores.iter().filter(|score| **score >= MATCH).count() >= ENOUGH)
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "cash_shop:SIZE" => SIZE,
    "cash_shop:PLACES" => PLACES,
    "cash_shop:MATCH" => MATCH,
    "cash_shop:ENOUGH" => ENOUGH,
}
