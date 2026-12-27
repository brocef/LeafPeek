//! Which pieces of the panels lie in plain view, in small drawn pictures.

use std::cell::Cell;

use picture::{LetterSet, Pixels};
use reader::panels::{Context, PanelPlace};
use reader::plain_view;

use super::{Json, list, number, numbers, text};
use crate::pictures;

/// The bytes behind a text in base64.
fn from_base64(text: &str) -> Option<Vec<u8>> {
    const LETTERS: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut bytes = Vec::with_capacity(text.len() / 4 * 3);
    let (mut held, mut bits) = (0_u32, 0);
    for letter in text.trim_end_matches('=').bytes() {
        held = (held << 6 | LETTERS.iter().position(|one| *one == letter)? as u32) & 0xffff;
        bits += 6;
        if bits >= 8 {
            bits -= 8;
            bytes.push((held >> bits) as u8);
        }
    }
    Some(bytes)
}

/// The picture with these rectangles of one colour laid over it, cut at its edges.
fn changed(whole: &Pixels, change: &Json) -> Option<Pixels> {
    let mut pixels = whole.clone();
    for part in change.list()? {
        let [x, y, width, height, colour] = part.list()? else { return None };
        let [x, y, width, height] = [x, y, width, height].map(|value| value.whole().and_then(|value| usize::try_from(value).ok()));
        let [blue, green, red] = numbers(Some(colour))?;
        let (x, y) = (x?, y?);
        for row in y..(y + height?).min(whole.height()) {
            pixels.row_mut(row).iter_mut().skip(x).take(width?).for_each(|pixel| *pixel = [blue as u8, green as u8, red as u8]);
        }
    }
    Some(pixels)
}

pub fn pieces(given: &Json) -> Result<Json, String> {
    let whole = pictures::decoded(&from_base64(text(given, "picture")?).ok_or("the picture is not in base64")?)?;
    let letters = if text(given, "letters")? == "windows" { LetterSet::Windows } else { LetterSet::Crossover };
    let (panel, place) = (text(given, "panel")?, PanelPlace { x: number(given, "x")? as i64, y: number(given, "y")? as i64 });
    let answers = list(given, "changes").iter().map(|change| {
        let pixels = changed(&whole, change).ok_or("a change is not understood")?;
        let context = Context { browser: true, letters, whole: pixels.view(), start: None, kept: None, pointer: &Cell::new(None), refused: &Cell::new(None) };
        let found = plain_view::pieces(&context, panel, place).ok_or("no such panel")?.map_err(|fault| fault.0)?;
        Ok(found.into_iter().map(|(x, y, width, height)| Json::from(vec![x, y, width, height])).collect::<Json>())
    });
    answers.collect::<Result<Vec<Json>, String>>().map(Json::List)
}
