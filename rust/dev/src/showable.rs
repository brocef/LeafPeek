//! What of a picture may be shown to somebody else, for the book that Python wrote (`tools/answers_showable.py`).

use std::path::Path;
use std::sync::Arc;

use files::Memory;
use picture::Pixels;
use reader::showable::{Rect, showable};
use types::{Json, Object, ToJson};
use web::page::{Page, Surroundings};

use crate::{json_book, pictures, reading};

pub fn compare(file: &Path, folder: &Path, show: bool, first: bool) -> Result<bool, String> {
    let answer = |function: &str, given: &Json| match function {
        "showable" => answer(folder, given),
        "page" => of_a_page(folder, given),
        other => Err(format!("no function is named {other}")),
    };
    json_book::compare(file, "showable", answer, show, first)
}

fn text<'a>(given: &'a Json, name: &str) -> Result<&'a str, String> {
    given.get(name).and_then(Json::text).ok_or_else(|| format!("no {name}"))
}

fn picture(folder: &Path, name: &str) -> Result<Pixels, String> {
    pictures::decoded(&pictures::bytes(&folder.join(name))?)
}

fn answer(folder: &Path, given: &Json) -> Result<Json, String> {
    let pixels = picture(folder, text(given, "picture")?)?;
    let letters = reading::letters_of(text(given, "letters")?).ok_or("letters of no known system")?;
    // Which pieces of a panel lie in plain view has a book of its own: here, as in the generator, one place stands for them.
    let Some(found) = showable(&pixels, letters, &|_, place, _| vec![(place.x, place.y, 30, 10)]) else { return Ok(Json::Null) };
    let mut hidden = found.hidden;
    hidden.sort_unstable();
    let list = |parts: &[Rect]| parts.iter().map(ToJson::to_json).collect::<Json>();
    Ok(Object::new().with("shown", list(&found.shown)).with("hidden", list(&hidden)).into())
}

/// The whole way from what the page's worker gives, a picture's bytes, to what it is told of it: the page's own program, called as `rust.ts` calls it.
/// Follows `of_a_page` in the generator. The order of what is hidden says nothing, so it is sorted.
fn of_a_page(folder: &Path, given: &Json) -> Result<Json, String> {
    let around = Surroundings { steady: Arc::new(|| 5.0), date: Arc::new(|| 1.8e12), ahead: Arc::new(|_| 0), console: Arc::new(|_, _| ()) };
    let mut page = Page::new(Arc::new(Memory::new(|| 1.8e12)), around);
    let call = |page: &mut Page, words: Vec<Json>| page.call(Json::List(words).written().as_bytes());
    call(&mut page, vec!["start".into(), "a book".into(), false.into()])?;
    call(&mut page, vec!["shared_from".into(), text(given, "browser")?.into(), "window".into()])?;
    let mut told = Vec::new();
    for step in given.get("steps").and_then(Json::list).ok_or("no steps")? {
        match step.text().ok_or("a step is a word")? {
            "refused" => page.picture(&[0; 7], 1, 2)?,
            step @ ("again" | "share_over" | "step") => call(&mut page, vec![step.into()])?,
            name => {
                let pixels = picture(folder, &format!("{name}.png"))?;
                let bytes: Vec<u8> = pixels.view().rows().flatten().flat_map(|&[blue, green, red]| [red, green, blue, 255]).collect();
                page.picture(&bytes, pixels.width(), pixels.height())?
            }
        };
        let answer = Json::parse(&call(&mut page, vec!["showable".into()])?)?;
        let sorted = |hidden: &[Json]| -> Json {
            let mut places: Vec<(Vec<i64>, &Json)> = hidden.iter().map(|place| (place.list().unwrap_or_default().iter().filter_map(Json::whole).collect(), place)).collect();
            places.sort_by(|(one, _), (other, _)| one.cmp(other));
            places.into_iter().map(|(_, place)| place.clone()).collect()
        };
        told.push(match answer.object() {
            None => answer,
            Some(fields) => fields
                .iter()
                .map(|(name, value)| (name.to_owned(), if name == "hidden" { sorted(value.list().unwrap_or_default()) } else { value.clone() }))
                .collect::<Object>()
                .into(),
        });
    }
    Ok(told.into())
}

#[cfg(test)]
mod tests {
    use std::path::PathBuf;

    use super::*;

    /// What somebody else would get: `covered` in web/library/src/reader/covering.ts.
    fn covered(pixels: &Pixels, places: &Json) -> Result<Vec<[u8; 3]>, String> {
        let numbers = |list: &Json| list.list().map(|list| list.iter().filter_map(|number| usize::try_from(number.whole()?).ok()).collect::<Vec<_>>()).unwrap_or_default();
        let [red, green, blue] = numbers(places.get("cover").ok_or("no colour")?)[..] else { return Err("no colour".to_owned()) };
        let cover = [blue as u8, green as u8, red as u8];
        let mut made = vec![cover; pixels.width() * pixels.height()];
        for which in ["shown", "hidden"] {
            for place in places.get(which).and_then(Json::list).ok_or("no places")? {
                let [x, y, width, height] = numbers(place)[..] else { return Err("no place".to_owned()) };
                for (row, column) in (y..y + height).flat_map(|row| (x..x + width).map(move |column| (row, column))) {
                    let seen = pixels.view().pixel(row, column).ok_or("a place reaches out of the picture")?;
                    *made.get_mut(row * pixels.width() + column).ok_or("no such pixel")? = if which == "shown" { seen } else { cover };
                }
            }
        }
        Ok(made)
    }

    /// Two pictures that differ in the names alone: players' plates, the chat, a shop's title and seller, an item's maker, the character. What is made of
    /// them for somebody else is the same, pixel for pixel, at both sizes, also when the one was read right before the other.
    #[test]
    fn a_picture_for_somebody_else_holds_no_name() -> Result<(), String> {
        let folder = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../books/showable");
        for (browser, one, other) in
            [("Google Chrome 159 on Win32", "names-1-windows", "names-2-windows"), ("Google Chrome 159 on MacIntel", "names-double-1-mac", "names-double-2-mac")]
        {
            let steps: Json = [one, other].into_iter().map(Json::from).collect();
            let told = of_a_page(&folder, &Object::new().with("browser", browser).with("steps", steps).into())?;
            let Some([first, second]) = told.list() else { return Err("not two answers".to_owned()) };
            let (one, other) = (picture(&folder, &format!("{one}.png"))?, picture(&folder, &format!("{other}.png"))?);
            let different = one.view().rows().flatten().zip(other.view().rows().flatten()).filter(|(one, other)| one != other).count();
            assert!(different > 10_000 && first.get("shown").and_then(Json::list).is_some_and(|shown| shown.len() > 10));
            assert!(covered(&one, first)? == covered(&other, second)?, "{browser}: a name can be seen");
        }
        Ok(())
    }
}
