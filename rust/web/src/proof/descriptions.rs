//! The reader of descriptions, for the book `rust/books/descriptions.jsonl` that `tools/answers_descriptions.py` writes.
//!
//! A picture stands there as `{"own": <a packed array>, "sent": null}`. With `"sent": [<system>, <down>, <across>]` it is the game's own picture, and what is
//! read is what a browser on that system would send of it (`sent`). So the book needs no pictures with a browser's many colours, which would be large.

use std::cell::Cell;

use picture::{Area, LetterSet, Mask, Pixels, colours, colours::Ink};
use reader::analysis::{Asked, analyse_in_steps};
use reader::descriptions::{self, DescriptionPanel, LabelledLine, ValueBox, ValueLine, proof};
use reader::inventory::InventoryWindow;
use reader::panels::{Context, NotFound, Panel, PanelPlace};
use reader::player_shop::PlayerShopWindow;
use reader::shop::ShopWindow;
use serde_json::{Value, json};
use types::{Analysis, Gender, Reading, Unread};

use super::Arguments;
use super::arrays::Array;

/// What the function of this name gives in Rust, or None when it is not one of this file's.
pub fn answer(function: &str, given: &Arguments) -> Option<Result<Value, String>> {
    match function {
        "described" => Some(asked(given, |context| Ok(described(context)))),
        "in_exact_colours" => Some(given.whole("off").and_then(|off| asked(given, |context| Ok(Array::from_pixels(&proof::in_exact_colours(context.whole, off)).written())))),
        "dots" => Some(asked(given, |context| Ok(json!(descriptions::dots(context.whole, context.browser))))),
        "line_boxes" => Some(asked(given, |context| Ok(json!(proof::white_line_boxes(context.whole, context.browser))))),
        "in_inks" => Some(in_inks(given)),
        "value_labels" => Some(value_labels(given)),
        "goes_on" => Some(goes_on(given)),
        "requirement" => Some(asked(given, |context| Ok(json!(proof::requirement(context.whole, context))))),
        "base_and_change" => Some(asked(given, |context| Ok(json!(proof::base_and_change(context.whole, context).map_err(|fault| fault.0.to_owned())?)))),
        "box_touches_edge" => Some(edge(given)),
        "why_no_line" => Some(analysed(given, |pixels, analysis, letters| {
            let line = descriptions::why_no_line(pixels, &analysis.readings, &analysis.areas, letters).map_err(|fault| fault.0.to_owned())?;
            Ok(line.map_or_else(|why| json!(why), |(ink, text)| json!([Array::from_marks(&ink).written(), text])))
        })),
        "value_boxes" => Some(analysed(given, |pixels, analysis, letters| {
            let boxes = descriptions::value_boxes(pixels, &analysis.areas, letters).map_err(|fault| fault.0.to_owned())?;
            Ok(boxes.iter().map(value_box).collect())
        })),
        "shown_forms" => Some(given.get("name", |name| Some(json!(descriptions::shown_forms(name.as_str()?))))),
        "candidates" => Some(given.get("text", |text| Some(json!(descriptions::candidates(text.as_str()?))))),
        _ => None,
    }
}

/// `inks`: for each its colour, how far in brightness and in a channel, and whether it is redder than blue. `sender`: "windows", "mac" or null.
fn in_inks(given: &Arguments) -> Result<Value, String> {
    let inks = given.get("inks", |inks| serde_json::from_value::<Vec<([u8; 3], f32, u8, bool)>>(inks.clone()).ok())?;
    let inks: Vec<Ink> = inks.into_iter().map(|(colour, light, channel, redder)| Ink { colour, light, channel, redder }).collect();
    let sender = given.get("sender", |sender| serde_json::from_value::<Option<String>>(sender.clone()).ok())?;
    let sender = sender.map(|system| if system == "mac" { colours::LIGHT_MAC } else { colours::LIGHT });
    Ok(Array::from_pixels(&colours::in_inks(own_picture(given)?.view(), &inks, sender)).written())
}

/// `lines`: for each its label, whether anything follows its value, the base, the change and the total.
fn value_labels(given: &Arguments) -> Result<Value, String> {
    type Line = (String, bool, Option<i64>, Option<i64>, Option<i64>);
    let name = given.get("name", |name| serde_json::from_value::<Option<String>>(name.clone()).ok())?;
    let shown = given.get("gender", |gender| serde_json::from_value::<Option<String>>(gender.clone()).ok())?;
    let shown = shown.map(|gender| if gender == "F" { Gender::F } else { Gender::M });
    let lines = given.get("lines", |lines| serde_json::from_value::<Vec<Line>>(lines.clone()).ok())?;
    let line = |(label, changed, base, change, total)| ValueLine { label, ink: Mask::by_rows(1, 1, |_, _| ()), changed, base, change, at: (0, 0), total };
    let lines: Vec<ValueLine> = lines.into_iter().map(line).collect();
    let told = |labels| match labels {
        Ok((texts, table)) => json!([texts, table, ""]),
        Err(why) => json!([[], false, why]),
    };
    Ok(descriptions::value_labels(name.as_deref(), shown, &lines).into_iter().map(told).collect())
}

fn goes_on(given: &Arguments) -> Result<Value, String> {
    let end = given.whole("end")?;
    let box_end = given.get("box_end", |end| serde_json::from_value::<Option<usize>>(end.clone()).ok())?;
    asked(given, |context| Ok(json!(proof::goes_on(context.whole, end, box_end, context.browser))))
}

fn edge(given: &Arguments) -> Result<Value, String> {
    let at = given.get("at", |at| serde_json::from_value::<(usize, usize)>(at.clone()).ok())?;
    let after = given.get("after", |after| serde_json::from_value::<Option<usize>>(after.clone()).ok())?;
    let known = given.truth("known")?;
    asked(given, |context| Ok(json!(proof::box_touches_edge(context.whole, at, after, known, context.browser))))
}

fn value_box(one: &ValueBox) -> Value {
    let line = |one: &LabelledLine| {
        let line = &one.line;
        let of_line = json!([line.label, Array::from_marks(&line.ink).written(), line.changed, line.base, line.change, line.at, line.total]);
        json!([of_line, one.texts, one.table, one.item, one.why])
    };
    json!([one.at, one.name, one.read, one.lines.iter().map(line).collect::<Vec<_>>(), one.skipped])
}

/// The panels that `why_no_line` looks at, in the order in which `tools/answers_descriptions.py` has them.
static PAIRED: [&dyn Panel; 4] = [&DescriptionPanel, &PlayerShopWindow, &ShopWindow, &InventoryWindow];

/// Asks about the game's own picture of a case, after everything that `PAIRED` names was read in it.
fn analysed(given: &Arguments, ask: impl FnOnce(&Pixels, &Analysis, LetterSet) -> Result<Value, String>) -> Result<Value, String> {
    let (pixels, letters) = (own_picture(given)?, letters(given)?);
    ask(&pixels, &analyse_in_steps(&pixels, &Asked { browser: false, letters, kept: None, panels: &PAIRED }, &mut |_| ()), letters)
}

fn own_picture(given: &Arguments) -> Result<Pixels, String> {
    given.get("picture", |value| Array::of(value.get("own")?)?.pixels())
}

fn letters(given: &Arguments) -> Result<LetterSet, String> {
    match given.get("letters", |value| value.as_str().map(str::to_owned))?.as_str() {
        "crossover" => Ok(LetterSet::Crossover),
        "windows" => Ok(LetterSet::Windows),
        other => Err(format!("unknown letters {other}")),
    }
}

/// Asks about the picture of a case, as if nothing was remembered.
fn asked(given: &Arguments, ask: impl FnOnce(&Context) -> Result<Value, String>) -> Result<Value, String> {
    let (pixels, sent) = (own_picture(given)?, given.get("picture", |value| value.get("sent").cloned())?);
    let start = given.get("start", |value| Some(serde_json::from_value::<Option<(usize, usize)>>(value.clone()).ok()))?.ok_or("a start of another form")?;
    let pixels = match serde_json::from_value::<Option<(String, usize, usize)>>(sent).map_err(|error| error.to_string())? {
        None => pixels,
        Some((system, down, across)) if system == "mac" => colours::as_sent(pixels.view(), down, across),
        Some((_, down, across)) => sent_from_windows(&pixels, down, across),
    };
    ask(&Context {
        browser: given.truth("browser")?,
        letters: letters(given)?,
        whole: pixels.view(),
        start,
        kept: None,
        pointer: &Cell::new(None),
        refused: &Cell::new(None),
        shop: &Cell::default(),
    })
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
