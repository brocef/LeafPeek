//! Which pieces of the panels lie in plain view, in small drawn pictures.

use std::cell::Cell;

use picture::{LetterSet, Pixels};
use reader::panels::{Context, PanelPlace};
use reader::plain_view;

use super::{Json, list, number, numbers, text};
use crate::proof::arrays::Array;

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
    let packed = given.get("picture").and_then(|packed| serde_json::from_str(&packed.written()).ok());
    let whole: Pixels = packed.and_then(|packed| Array::of(&packed)?.pixels()).ok_or("the picture is not understood")?;
    let letters = if text(given, "letters")? == "windows" { LetterSet::Windows } else { LetterSet::Crossover };
    let (panel, place) = (text(given, "panel")?, PanelPlace { x: number(given, "x")? as i64, y: number(given, "y")? as i64 });
    let answers = list(given, "changes").iter().map(|change| {
        let pixels = changed(&whole, change).ok_or("a change is not understood")?;
        let context =
            Context { browser: true, letters, whole: pixels.view(), start: None, kept: None, pointer: &Cell::new(None), refused: &Cell::new(None), shop: &Cell::default() };
        let found = plain_view::pieces(&context, panel, place).ok_or("no such panel")?.map_err(|fault| fault.0)?;
        Ok(found.into_iter().map(|(x, y, width, height)| Json::from(vec![x, y, width, height])).collect::<Json>())
    });
    answers.collect::<Result<Vec<Json>, String>>().map(Json::List)
}
