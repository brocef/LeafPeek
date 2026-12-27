//! The reader of descriptions, for the book `rust/books/descriptions.jsonl` that `tools/answers_descriptions.py` writes.
//!
//! A picture stands there as `{"png": <base64 of the file>, "sent": null}`. With `"sent": [<system>, <down>, <across>]` it is the game's own picture, and what is
//! read is what a browser on that system would send of it (`sent`). So the book needs no pictures with a browser's many colours, which would be large.

use std::cell::Cell;

use picture::{Area, LetterSet, Pixels, colours};
use png::{ColorType, Decoder, Transformations};
use reader::descriptions::{DescriptionPanel, proof};
use reader::panels::{Context, NotFound, Panel, PanelPlace};
use serde_json::{Value, json};
use types::{Reading, Unread};

use super::Arguments;
use super::arrays::{Array, from_base64};

/// What the function of this name gives in Rust, or None when it is not one of this file's.
pub fn answer(function: &str, given: &Arguments) -> Option<Result<Value, String>> {
    match function {
        "described" => Some(asked(given, |context| Ok(described(context)))),
        "in_exact_colours" => Some(given.whole("off").and_then(|off| asked(given, |context| Ok(Array::from_pixels(&proof::in_exact_colours(context.whole, off)).written())))),
        _ => None,
    }
}

/// Asks about the picture of a case, as if nothing was remembered.
fn asked(given: &Arguments, ask: impl FnOnce(&Context) -> Result<Value, String>) -> Result<Value, String> {
    let (pixels, sent) = given.get("picture", |value| Some((decoded(value.get("png")?.as_str()?)?, value.get("sent")?.clone())))?;
    let start = given.get("start", |value| Some(serde_json::from_value::<Option<(usize, usize)>>(value.clone()).ok()))?.ok_or("a start of another form")?;
    let pixels = match serde_json::from_value::<Option<(String, usize, usize)>>(sent).map_err(|error| error.to_string())? {
        None => pixels,
        Some((system, down, across)) if system == "mac" => colours::as_sent(pixels.view(), down, across),
        Some((_, down, across)) => sent_from_windows(&pixels, down, across),
    };
    let letters = match given.get("letters", |value| value.as_str().map(str::to_owned))?.as_str() {
        "crossover" => LetterSet::Crossover,
        "windows" => LetterSet::Windows,
        other => return Err(format!("unknown letters {other}")),
    };
    ask(&Context { browser: given.truth("browser")?, letters, whole: pixels.view(), start, kept: None, pointer: &Cell::new(None) })
}

/// The place of the panel, or why there is none, and what its reader gives.
fn described(context: &Context) -> Value {
    match DescriptionPanel.locate(context) {
        Err(NotFound { reason, unread }) => json!({"place": null, "reason": reason, "unread": told(&unread)}),
        Ok(PanelPlace { x, y }) => {
            let readings: Vec<Value> = DescriptionPanel.readers().iter().flat_map(|reader| read(*reader, (x, y), context)).collect();
            json!({"place": [x, y], "readings": readings})
        }
    }
}

fn read(reader: &dyn reader::panels::Reader, (x, y): (i64, i64), context: &Context) -> Vec<Value> {
    let (Ok(left), Ok(top)) = (usize::try_from(x), usize::try_from(y)) else { return vec![json!("off_screen")] };
    let spec = reader.area();
    let area = context.whole.cut(Area { top, left, height: spec.height as usize, width: spec.width as usize });
    match reader.read(area, context) {
        Ok(found) => found.iter().map(|Reading { value, reason, unread }| json!({"value": value, "reason": reason, "unread": told(unread)})).collect(),
        Err(_) => vec![json!("failed")],
    }
}

fn told(unread: &[Unread]) -> Vec<Value> {
    unread.iter().map(|one| json!([one.part, one.code, one.facts, one.place])).collect()
}

fn decoded(text: &str) -> Option<Pixels> {
    let bytes = from_base64(text)?;
    let mut decoder = Decoder::new(std::io::Cursor::new(bytes));
    decoder.set_transformations(Transformations::EXPAND | Transformations::STRIP_16);
    let mut reader = decoder.read_info().ok()?;
    let mut bytes = vec![0; reader.output_buffer_size()?];
    let info = reader.next_frame(&mut bytes).ok()?;
    bytes.truncate(info.buffer_size());
    let values = match info.color_type {
        ColorType::Rgb => bytes.as_chunks::<3>().0.iter().map(|&[red, green, blue]| [blue, green, red]).collect(),
        ColorType::Grayscale => bytes.iter().map(|&grey| [grey; 3]).collect(),
        _ => return None,
    };
    Pixels::new(info.height as usize, info.width as usize, values)
}

/// The game's own picture as Chrome on Windows sends it in a doubled interface that begins `down` rows and `across` columns (0 or 1) into its 2 x 2 blocks of
/// colour, halved again as the engine does. Follows `windows_like`, `moved` and `through_browser` of `tests/chrome_like.py`, without their noise.
fn sent_from_windows(own: &Pixels, down: usize, across: usize) -> Pixels {
    let (height, width) = (own.height(), own.width());
    if height == 0 || width == 0 {
        return own.clone();
    }
    // The doubled picture has an edge up to 2 pixels wide around it, which repeats its last pixels.
    let (tall, wide) = (2 * height + 2, 2 * width + 2);
    let page = |row: usize, column: usize| {
        let source = |n: usize, start: usize, size: usize| (n.saturating_sub(start) / 2).min(size - 1);
        own.view().pixel(source(row, down, height), source(column, across, width)).unwrap_or_default().map(i32::from)
    };
    let mut blocks = [Vec::new(), Vec::new()];
    for (row, column) in (0..tall / 2).flat_map(|row| (0..wide / 2).map(move |column| (2 * row, 2 * column))) {
        let four = [page(row, column), page(row + 1, column), page(row, column + 1), page(row + 1, column + 1)];
        let [blue, green, red] = four.iter().fold([2; 3], |[b, g, r], [blue, green, red]| [b + blue, g + green, r + red]).map(|sum| sum >> 2);
        blocks[0].push(f64::from((112 * blue - 74 * green - 38 * red + 0x8000) >> 8));
        blocks[1].push(f64::from((112 * red - 94 * green - 18 * blue + 0x8000) >> 8));
    }
    let blended = blocks
        .map(|values| picture::resized_doubles(&picture::Grid::new(tall / 2, wide / 2, values).unwrap_or_else(|| picture::Grid::filled(tall / 2, wide / 2, 128.0)), tall, wide));
    let sent = Pixels::by_rows(tall, wide, |row, into| {
        for (column, made) in into.iter_mut().enumerate() {
            let [blue, green, red] = page(row, column);
            let light = (f64::from((66 * red + 129 * green + 25 * blue + 0x1080) >> 8) - 16.0) / 219.0;
            let [one, two] = [&blended[0], &blended[1]].map(|layer| (layer.at(row, column).unwrap_or(128.0) - 128.0) / 224.0);
            // The inverse of BT.601's three rows, as NumPy gives it, for blue, green and red.
            *made = FROM_VIDEO.map(|[of_light, of_one, of_two]| ((light * of_light + one * of_one + two * of_two) * 255.0).round_ties_even().clamp(0.0, 255.0) as u8);
        }
    });
    picture::halved(sent.view().cut(Area { top: down, left: across, height: 2 * height, width: 2 * width }))
}

const FROM_VIDEO: [[f64; 3]; 3] = [
    [0.9999999999999998, 1.7719999999999998, 9.836575998178886e-17],
    [1.0000000000000002, -0.3441362862010222, -0.7141362862010222],
    [1.0000000000000002, -6.035479613312818e-17, 1.4020000000000001],
];
