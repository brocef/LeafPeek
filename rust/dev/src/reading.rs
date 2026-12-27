//! The one place where this program asks the reader.

use picture::{LetterSet, Pixels};
use reader::panels::Panel;
use reader::{Asked, Kept, analyse_in_steps};
use types::Analysis;

/// What a book calls the letters of a system. None for any other name.
fn letters_of(name: &str) -> Option<LetterSet> {
    match name {
        "crossover" => Some(LetterSet::Crossover),
        "windows" => Some(LetterSet::Windows),
        _ => None,
    }
}

/// The panels of these names; without names those of the trial's books.
pub fn panels(names: Option<&[String]>) -> Result<Vec<&'static dyn Panel>, String> {
    let Some(names) = names else { return Ok(reader::analysis::PANELS.to_vec()) };
    let every = reader::analysis::ALL;
    names.iter().map(|name| every.iter().find(|panel| panel.name() == name).copied().ok_or_else(|| format!("Rust has no panel {name:?}"))).collect()
}

/// Reads these panels of a picture. `done` is called after each step with its name.
pub fn read(pixels: &Pixels, browser: bool, letters: &str, panels: &[&dyn Panel], kept: Option<&Kept>, done: &mut dyn FnMut(&'static str)) -> Result<Analysis, String> {
    let letters = letters_of(letters).ok_or_else(|| format!("unknown letters {letters:?}"))?;
    Ok(analyse_in_steps(pixels, &Asked { browser, letters, kept, panels }, done))
}
