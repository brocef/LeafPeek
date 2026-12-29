//! The functions of the book of the gain messages, the minimap and names, `rust/books/messages.jsonl`, which `tools/answers_messages.py` writes.

use std::cell::Cell;

use picture::{Area, LetterSet, Pixels};
use reader::gain_messages::{GainMessages, alike};
use reader::minimap::Minimap;
use reader::panels::{Context, Panel, PanelPlace};
use reader::tables::items::{self, Category};
use reader::{Asked, analyse_in_steps, names};
use serde_json::{Map, Value, json};
use types::{GainKind, GainLine};

use super::Arguments;
use super::arrays::{Array, from_base64};

/// Where the newest line begins in the area of the messages, the area's height and its width.
const NEWEST: usize = 70;
const AREA: (usize, usize) = (82, 300);

/// The answer to a case of this book; None for a function that is not its own.
pub fn answer(function: &str, given: &Arguments) -> Option<Result<Value, String>> {
    Some(match function {
        "gain_alike" => is_alike(given),
        "gain_line" => gain_line(given),
        "gains" => all_of(&GainMessages, given),
        "gains_place" => gains_place(given),
        "item_name" => item_name(given),
        "minimap" => all_of(&Minimap, given),
        _ => return None,
    })
}

/// A picture that is written as an array, or as a palette and runs: for each run, how many pixels it has, and which colour of the palette. Each number is a byte, or two in a `wide` one.
fn pixels(given: &Arguments) -> Result<Pixels, String> {
    given.get("pixels", |value| {
        if value.get("array").is_some() {
            return Array::of(value)?.pixels();
        }
        let bytes = |name| from_base64(value.get(name)?.as_str()?);
        let (palette, mut runs) = (bytes("palette")?, bytes("runs")?);
        if value.get("wide").is_none() {
            runs = runs.into_iter().flat_map(|one| [one, 0]).collect();
        }
        let (colours, runs) = (palette.as_chunks::<3>().0, runs.as_chunks::<4>().0);
        let mut values = Vec::new();
        for [length, more, colour, further] in runs {
            let (length, colour) = (u16::from_le_bytes([*length, *more]), u16::from_le_bytes([*colour, *further]));
            values.resize(values.len() + usize::from(length), *colours.get(usize::from(colour))?);
        }
        let side = |n: usize| Some(value.get("shape")?.get(n)?.as_u64()? as usize);
        Pixels::new(side(0)?, side(1)?, values)
    })
}

fn letters(given: &Arguments) -> Result<LetterSet, String> {
    given.get("letters", |value| match value.as_str()? {
        "crossover" => Some(LetterSet::Crossover),
        "windows" => Some(LetterSet::Windows),
        _ => None,
    })
}

/// What the reader says of one line, as the newest of an area that is otherwise black, and whether it tells it as unread.
fn gain_line(given: &Arguments) -> Result<Value, String> {
    let line = pixels(given)?;
    let (height, width) = AREA;
    let area = Pixels::by_rows(height, width, |row, into| {
        let own = row.checked_sub(NEWEST).map_or(&[][..], |row| line.view().row(row));
        into.iter_mut().zip(own).for_each(|(made, pixel)| *made = *pixel);
    });
    let context = Context {
        browser: given.truth("browser")?,
        letters: letters(given)?,
        whole: area.view(),
        start: None,
        kept: None,
        pointer: &Cell::new(None),
        refused: &Cell::new(None),
        shop: &Cell::default(),
    };
    let reader = GainMessages.readers().first().ok_or("the messages have no reader")?;
    let found = reader.read(area.view().cut(Area { top: 0, left: 0, height, width }), &context).map_err(|fault| format!("{fault:?}"))?;
    let values: Vec<_> = found.iter().map(|reading| reading.value.as_ref()).collect();
    let [Some(types::Value::Gains(lines)), Some(types::Value::Places(unread))] = values.as_slice() else { return Err("the reader gives other values".to_owned()) };
    Ok(json!([lines.first(), unread.contains(&0)]))
}

/// Everything that is read of a panel in a picture.
fn all_of(panel: &dyn Panel, given: &Arguments) -> Result<Value, String> {
    let asked = Asked { browser: given.truth("browser")?, letters: letters(given)?, kept: None, panels: &[panel] };
    let found = analyse_in_steps(&pixels(given)?, &asked, &mut |_| ());
    Ok(json!(found.readings))
}

/// Where the messages can be in a picture of which only parts were sent, when they were found at (x, y).
fn gains_place(given: &Arguments) -> Result<Value, String> {
    let pixels = pixels(given)?;
    let context = Context {
        browser: false,
        letters: LetterSet::Crossover,
        whole: pixels.view(),
        start: None,
        kept: None,
        pointer: &Cell::new(None),
        refused: &Cell::new(None),
        shop: &Cell::default(),
    };
    let found = GainMessages.in_a_part(&context, PanelPlace { x: given.whole("x")?, y: given.whole("y")? });
    Ok(found.into_iter().map(|place| json!([place.x, place.y])).collect())
}

fn is_alike(given: &Arguments) -> Result<Value, String> {
    let line = |name: &str| {
        given.get(name, |value: &Value| {
            let value: &Map<String, Value> = value.as_object()?;
            let text = |name| Some(value.get(name)?.as_str()?.to_owned());
            Some(GainLine { kind: GainKind::Item.into(), amount: 1, item: text("item")?, category: text("category")?, strength: 1.0, drawn: false })
        })
    };
    Ok(json!(alike(&line("one")?, &line("other")?, letters(given)?)))
}

fn item_name(given: &Arguments) -> Result<Value, String> {
    let text = |name| given.get(name, |value| Some(value.as_str().map(str::to_owned)));
    let shown = text("text")?.ok_or("no name")?;
    Ok(json!(match text("category")? {
        None => names::item_name(&shown, None),
        Some(category) => names::item_name_among(&shown, |name| Category::named(&category).is_some_and(|category| items::known(name, Some(category)))),
    }))
}
