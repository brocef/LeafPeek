//! The one place where this program asks the reader. A stand-in until the reader's analysis is there: it reads nothing.

use picture::Pixels;
use types::Analysis;

#[derive(Default)]
pub struct Memory;

pub fn read(_pixels: &Pixels, _browser: bool, letters: &str, _kept: Option<&Memory>, done: &mut dyn FnMut(&'static str)) -> Result<Analysis, String> {
    if !matches!(letters, "crossover" | "windows") {
        return Err(format!("unknown letters {letters:?}"));
    }
    done("size");
    Ok(Analysis { scale: 1, readings: Default::default(), areas: Default::default(), unread: Vec::new() })
}
