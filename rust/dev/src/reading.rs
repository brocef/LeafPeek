//! The one place where this program asks the reader.

use picture::{LetterSet, Pixels};
use reader::panels::Panel;
use reader::{Asked, Kept, analyse_in_steps};
use types::Analysis;

/// What a book calls the letters of a system. None for any other name.
pub fn letters_of(name: &str) -> Option<LetterSet> {
    match name {
        "crossover" => Some(LetterSet::Crossover),
        "windows" => Some(LetterSet::Windows),
        _ => None,
    }
}

/// Reads these panels in a picture. `done` is called after each step with its name.
pub fn read(pixels: &Pixels, panels: &[&dyn Panel], browser: bool, letters: &str, kept: Option<&Kept>, done: &mut dyn FnMut(&'static str)) -> Result<Analysis, String> {
    let letters = letters_of(letters).ok_or_else(|| format!("unknown letters {letters:?}"))?;
    Ok(analyse_in_steps(pixels, &Asked { browser, letters, kept, panels }, done))
}
