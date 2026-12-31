//! Pictures of the game's screen and the work on their pixels, without any package from outside. It runs on a computer and in a browser.

mod blur;
pub mod colours;
mod counting;
mod find;
mod glyphs;
mod grey;
mod grid;
mod letters;
mod masks;
mod matching;
mod numbers;
mod pixels;
mod resize;
pub mod sent;
pub mod spacing;
pub mod video;

pub use blur::blurred;
pub use counting::{Bits, Counted, Shape, Test, places_holding, places_within};
pub use find::{Finder, Place, ROUGH};
pub use glyphs::{Font, Glyph, LetterError, SPACE, columns};
pub use grey::grey;
pub use grid::Grid;
pub use letters::{DigitFile, FontFile, LetterSet, PerSet, TitleLetters, digits, title};
pub use masks::{Components, Neighbours, Piece, any, both, components, count, dilated, dilated_cross, either, eroded, in_range, marked, opposite};
pub use matching::{Best, best_match, best_match_from, matched};
pub use numbers::{first_largest, mean, median, order, percentile};
pub use pixels::{Area, Mask, Pixels, View};
pub use resize::{every_other, halved, resized, resized_doubles, resized_part};

/// For the comparison with Python only.
pub mod proof {
    pub use crate::find::MOST;
}
