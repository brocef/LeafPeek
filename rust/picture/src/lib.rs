//! Pictures of the game's screen and the work on their pixels, without any package from outside. It runs on a computer and in a browser.

mod blur;
mod counting;
mod grey;
mod grid;
mod masks;
mod matching;
mod numbers;
mod pixels;
mod resize;

pub use blur::blurred;
pub use counting::{Bits, Counted, Shape, Test, places_holding};
pub use grey::grey;
pub use grid::Grid;
pub use masks::{Components, Neighbours, Piece, any, both, components, count, dilated, dilated_cross, either, eroded, in_range, marked, opposite};
pub use matching::{Best, best_match, matched};
pub use numbers::{first_largest, mean, median, order, percentile};
pub mod colours;
mod find;
mod glyphs;
mod letters;
mod pixels;
pub mod spacing;

pub use find::{Finder, Place, ROUGH};
pub use glyphs::{Font, Glyph, LetterError, SPACE, columns};
pub use letters::{DigitFile, FontFile, LetterSet, PerSet, TitleLetters, digits, title};
pub use pixels::{Area, Mask, Pixels, View};
pub use resize::{every_other, halved, resized, resized_doubles};
