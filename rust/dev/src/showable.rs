//! What of a picture may be shown to somebody else, for the book that Python wrote (`tools/answers_showable.py`).

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Arc;

use files::Memory;
use host::in_browser::what_may_be_shown;
use picture::{LetterSet, Pixels};
use reader::analysis::{Asked, analyse_in_steps};
use reader::showable::{Rect, showable};
use types::{Json, Object, ToJson, Value};
use web::page::{Page, Surroundings};

use crate::{json_book, pictures, reading};

pub fn compare(file: &Path, folder: &Path, show: bool, first: bool) -> Result<bool, String> {
    let answer = |function: &str, given: &Json| match function {
        "showable" => answer(folder, given),
        "page" => of_a_page(folder, given),
        "counts" => by_count(folder, given),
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

/// What is made of a picture for somebody else: `covered` and `nearlyWhole` in web/library/src/reader/covering.ts. `cover` is the colour of what is
/// covered.
fn made_of(pixels: &Pixels, shown: &[[i64; 4]], hidden: &[[i64; 4]], cover: [u8; 3]) -> [Pixels; 2] {
    let (mut covered, mut nearly_whole) = (Pixels::by_rows(pixels.height(), pixels.width(), |_, row| row.fill(cover)), pixels.clone());
    let rows = |place: &[i64; 4]| {
        let [x, y, width, height] = place.map(|number| number as usize);
        (y..y + height).map(move |row| (row, x..x + width))
    };
    for (row, columns) in shown.iter().flat_map(rows) {
        if let (Some(to), Some(from)) = (covered.row_mut(row).get_mut(columns.clone()), pixels.view().row(row).get(columns)) {
            to.copy_from_slice(from);
        }
    }
    for (row, columns) in hidden.iter().flat_map(rows) {
        for picture in [&mut covered, &mut nearly_whole] {
            if let Some(to) = picture.row_mut(row).get_mut(columns.clone()) {
                to.fill(cover);
            }
        }
    }
    [covered, nearly_whole]
}

/// Each value of its own, and each row and slot that reads, with its number in the list; and how many names were read. Follows `by_piece` and `_names` in
/// `tests/test_showable.py`.
fn by_piece(pixels: &Pixels, letters: LetterSet) -> Result<(BTreeMap<String, Json>, i64), String> {
    let names = ["status_bar", "shop", "player_shop", "inventory"].map(str::to_owned);
    let panels = web::panels_named(Some(&names))?;
    let analysis = analyse_in_steps(pixels, &Asked { browser: true, letters, kept: None, panels: &panels }, &mut |_| ());
    let (mut found, mut named) = (BTreeMap::new(), 0);
    let mut put = |name: String, value: Json| {
        // Where it stands does not count, as in Python
        let plain =
            value.object().map(|fields| fields.iter().filter(|(name, _)| *name != "place").map(|(name, value)| (name.to_owned(), value.clone())).collect::<Object>().into());
        if !value.is_null() {
            found.insert(name, plain.unwrap_or(value));
        }
    };
    for (name, reading) in &analysis.readings {
        match &reading.value {
            Some(Value::Inventory(its)) => {
                put("tab".to_owned(), its.tab.to_json());
                put("mesos".to_owned(), its.mesos.to_json());
                let known = its.slots.iter().enumerate().filter(|(_, slot)| slot.empty || slot.name.is_some());
                known.for_each(|(n, slot)| put(format!("slot {n}"), slot.to_json()));
            }
            Some(Value::PlayerShop(its)) => {
                put("place in the list".to_owned(), its.scroll_position.to_json());
                its.rows.iter().enumerate().for_each(|(n, row)| put(format!("row {n}"), row.to_json()));
                named += i64::from(its.title.as_ref().is_some_and(|title| !title.is_empty())) + i64::from(its.seller.as_ref().is_some_and(|seller| !seller.is_empty()));
            }
            Some(Value::Shop(its)) => {
                [("own tab", its.own_tab.to_json()), ("buy back", its.buy_back.to_json()), ("own mesos", its.mesos.to_json())]
                    .into_iter()
                    .for_each(|(name, value)| put(name.to_owned(), value));
                its.stock.iter().enumerate().for_each(|(n, row)| put(format!("stock {n}"), row.to_json()));
                its.own.iter().enumerate().for_each(|(n, row)| put(format!("own {n}"), row.to_json()));
            }
            Some(_) if *name == "character_name" => named += 1,
            Some(value) if !name.starts_with("character_name") => put((*name).to_owned(), value.to_json()),
            _ => {}
        }
    }
    Ok((found, named))
}

/// What is read in a picture and in the two that are made of it for somebody else, as numbers alone. Follows `by_count` in the generator.
fn by_count(folder: &Path, given: &Json) -> Result<Json, String> {
    let (pixels, letters) = (picture(folder, text(given, "picture")?)?, reading::letters_of(text(given, "letters")?).ok_or("letters of no known system")?);
    let Some(found) = what_may_be_shown(&pixels, letters)? else { return Ok(Json::Null) };
    let [red, green, blue] = found.cover;
    let [covered, nearly_whole] = made_of(&pixels, &found.shown, &found.hidden, [blue, green, red]);
    let ((before, in_whole), (after, in_covered), (_, in_nearly_whole)) = (by_piece(&pixels, letters)?, by_piece(&covered, letters)?, by_piece(&nearly_whole, letters)?);
    let count = |number: usize| Json::from(number as i64);
    Ok(Object::new()
        .with("shown", count(found.shown.len()))
        .with("hidden", count(found.hidden.len()))
        .with("names", vec![Json::from(in_whole), in_covered.into(), in_nearly_whole.into()])
        .with("read", count(before.len()))
        .with("lost", count(before.keys().filter(|name| !after.contains_key(*name)).count()))
        .with("other", count(after.iter().filter(|(name, value)| before.get(*name) != Some(value)).count()))
        .into())
}

#[cfg(test)]
mod tests {
    use std::path::PathBuf;

    use super::*;

    /// What somebody else would get of the picture, from the answer that the page gets.
    fn covered(pixels: &Pixels, answer: &Json) -> Result<Pixels, String> {
        let numbers = |list: &Json| list.list().map(|list| list.iter().filter_map(Json::whole).collect::<Vec<i64>>()).unwrap_or_default();
        let [red, green, blue] = numbers(answer.get("cover").ok_or("no colour")?)[..] else { return Err("no colour".to_owned()) };
        let places = |which| -> Result<Vec<[i64; 4]>, String> {
            answer.get(which).and_then(Json::list).ok_or("no places")?.iter().map(|place| numbers(place).try_into().map_err(|_| "no place".to_owned())).collect()
        };
        let [covered, _] = made_of(pixels, &places("shown")?, &places("hidden")?, [blue as u8, green as u8, red as u8]);
        Ok(covered)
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
