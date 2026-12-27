//! Pictures of the game's screen and the work on their pixels, without any package from outside. It runs on a computer and in a browser.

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
