//! What of a picture may be shown to somebody else, for the book that Python wrote (`tools/answers_showable.py`).

use std::path::Path;

use reader::showable::{Rect, showable};
use types::{Json, Object, ToJson};

use crate::{json_book, pictures, reading};

pub fn compare(file: &Path, folder: &Path, show: bool, first: bool) -> Result<bool, String> {
    json_book::compare(file, "showable", |_: &str, given: &types::Json| answer(folder, given), show, first)
}

fn answer(folder: &Path, given: &Json) -> Result<Json, String> {
    let text = |name: &str| given.get(name).and_then(Json::text).ok_or_else(|| format!("no {name}"));
    let pixels = pictures::decoded(&pictures::bytes(&folder.join(text("picture")?))?)?;
    let letters = reading::letters_of(text("letters")?).ok_or("letters of no known system")?;
    // Which pieces of a panel lie in plain view has a book of its own: here, as in the generator, one place stands for them.
    let Some(found) = showable(&pixels, letters, &|_, place, _| vec![(place.x, place.y, 30, 10)]) else { return Ok(Json::Null) };
    let mut hidden = found.hidden;
    hidden.sort_unstable();
    let list = |parts: &[Rect]| parts.iter().map(ToJson::to_json).collect::<Json>();
    Ok(Object::new().with("shown", list(&found.shown)).with("hidden", list(&hidden)).into())
}
