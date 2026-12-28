//! The check of the parts of a panel.

use super::fields::{At, colour_or_tone, field, id, is_text, kind_of, list, number, object, one_of, text, texts, toned, truth, truths, whole};
use super::words::{
    BIGGEST, CHART_KINDS, DEEPEST, EARLIEST_TIME, FEWEST_SPARK, LATEST_TIME, LONGEST_BUTTON, LONGEST_TEXT, MOST_COLUMNS, MOST_SPARK, PARTS, SERIES_STYLES, TIME_FORMS, VALUE_MAIN,
    VALUE_MORE,
};
use super::{Checked, Count};
use crate::{Json, Object};

/// A table cell, a pair's right side or a stat's figure: a text, or an object (docs/plugins.md, "Values"). Only a table's `cell` may name an item.
pub fn check_value(value: &Json, place: &At, count: &mut Count, cell: bool) -> Checked {
    if is_text(value) {
        return text(value, place, "the value", count, LONGEST_TEXT).map(|_| ());
    }
    let fields = object(value, place, &[&VALUE_MAIN[..], &VALUE_MORE[..]].concat(), &[])?;
    let has = |name| fields.has(name);
    match VALUE_MAIN.iter().filter(|name| fields.has(name)).count() {
        0 if !has("spark") => return Err(place.wrong("none of text, number, price, price_range, time, button and spark")),
        0 | 1 => {}
        _ => return Err(place.wrong("more than one of text, number, price, price_range, time and button")),
    }
    texts(fields, &["text", "unit", "note", "hint"], place, count)?;
    if let Some(value) = fields.get("number") {
        number(value, place, "number")?;
    }
    if let Some(value) = fields.get("decimals") {
        whole(value, place, "decimals", 0, 3)?;
        if !has("number") {
            return Err(place.wrong("decimals without a number"));
        }
    }
    if let Some(value) = fields.get("price")
        && number(value, place, "price")? < 0.0
    {
        return Err(place.wrong("a price below 0"));
    }
    if let Some(value) = fields.get("price_range") {
        let [low, high] = list(value, place, "price_range")? else { return Err(place.wrong("price_range is not two numbers")) };
        let (low, high) = (number(low, place, "price_range")?, number(high, place, "price_range")?);
        if low < 0.0 || low > high {
            return Err(place.wrong("price_range is not 0 ≤ low ≤ high"));
        }
    }
    if let Some(value) = fields.get("approx") {
        truth(value, place, "approx")?;
        if !has("price") && !has("price_range") {
            return Err(place.wrong("approx without a price or price_range"));
        }
    }
    if let Some(value) = fields.get("time")
        && !(EARLIEST_TIME as f64..=LATEST_TIME as f64).contains(&number(value, place, "time")?)
    {
        return Err(place.wrong("time is not in the years 1 to 9999"));
    }
    if let Some(value) = fields.get("time_form") {
        one_of(value, &TIME_FORMS, place, "a time form")?;
        if !has("time") {
            return Err(place.wrong("time_form without a time"));
        }
    }
    if let Some(value) = fields.get("button") {
        let place = place.part("button");
        let button = object(value, &place, &["text", "id"], &["text", "id"])?;
        text(field(button, "text"), &place, "text", count, LONGEST_BUTTON)?;
        id(field(button, "id"), &place, "id", count)?;
    }
    if let Some(value) = fields.get("spark") {
        let numbers = list(value, place, "spark")?;
        if !(FEWEST_SPARK..=MOST_SPARK).contains(&numbers.len()) {
            return Err(place.wrong(format!("a spark has not {FEWEST_SPARK} to {MOST_SPARK} numbers")));
        }
        numbers.iter().try_for_each(|one| number(one, place, "spark").map(|_| ()))?;
        count.points += numbers.len();
    }
    truths(fields, &["chip"], place)?;
    if let Some(item) = fields.get("item") {
        if !cell {
            return Err(place.wrong("an item outside a table's cell"));
        }
        if !has("text") && !has("button") {
            return Err(place.wrong("an item without a text or button"));
        }
        if is_text(item) {
            text(item, place, "item", count, LONGEST_TEXT)?;
        } else {
            whole(item, place, "item", 1, BIGGEST)?;
        }
    }
    toned(fields, place)
}

fn check_piece(piece: &Json, place: &At, count: &mut Count) -> Checked {
    if piece.get("button").is_some() {
        let fields = object(piece, place, &["button", "id"], &["button", "id"])?;
        text(field(fields, "button"), place, "button", count, LONGEST_BUTTON)?;
        id(field(fields, "id"), place, "id", count)?;
        count.row_buttons += 1;
        return Ok(());
    }
    let fields = object(piece, place, &["text"], &["text"])?;
    text(field(fields, "text"), place, "text", count, LONGEST_TEXT).map(|_| ())
}

/// A row's pieces. Those of today's rows are counted with the shapes (`Count::today`), the rest among the panel's entries.
fn check_pieces(pieces: &Json, place: &At, name: &str, count: &mut Count, today: bool) -> Checked<usize> {
    let pieces = list(pieces, place, name)?;
    for (number, piece) in (1..).zip(pieces) {
        *(if today { &mut count.today } else { &mut count.entries }) += 1;
        check_piece(piece, &place.numbered("piece", number), count)?;
    }
    Ok(pieces.len())
}

/// Today's row, with `parts` and `colour`, as a `row` part: monospaced, with no mark, its colour a tone where it is one of today's colours, or kept. It is
/// counted as before there were parts: by its pieces, with the shapes. Follows `_old_row`.
fn old_row(entry: &Json, place: &At, count: &mut Count) -> Checked<Object> {
    let place = place.part("row");
    let fields = object(entry, &place, &["parts", "colour"], &["parts", "colour"])?;
    let parts = field(fields, "parts");
    if check_pieces(parts, &place, "parts", count, true)? == 0 {
        count.today += 1;
    }
    // Python writes each piece anew, with its fields in this order.
    let again = |piece: &Json| ["button", "id", "text"].iter().filter_map(|name| Some((*name, piece.get(name)?.clone()))).collect::<Object>();
    let pieces: Json = parts.list().unwrap_or_default().iter().map(|piece| again(piece).into()).collect();
    let (name, colour) = colour_or_tone(field(fields, "colour"), &place)?;
    Ok(Object::new().with("type", "row").with("pieces", pieces).with("mono", true).with("mark", "none").with(name, colour))
}

/// One entry of a panel, checked, and converted when it is today's row.
pub fn check_part(entry: &Json, place: &At, count: &mut Count) -> Checked<Object> {
    match entry {
        Json::Object(fields) if !fields.has("type") => old_row(entry, place, count),
        _ => check_typed(entry, place, count, 1).cloned(),
    }
}

/// Parts inside another one. Today's row is checked there too, but not converted, as in Python.
fn check_parts(parts: &Json, place: &At, name: &str, each: &str, count: &mut Count, depth: usize) -> Checked {
    for (number, part) in (1..).zip(list(parts, place, name)?) {
        let here = place.numbered(each, number);
        match part {
            Json::Object(fields) if !fields.has("type") => _ = old_row(part, &here, count)?,
            _ => _ = check_typed(part, &here, count, depth)?,
        }
    }
    Ok(())
}

fn check_typed<'a>(entry: &'a Json, place: &At, count: &mut Count, depth: usize) -> Checked<&'a Object> {
    let Json::Object(fields) = entry else { return Err(place.wrong(format!("{}, not a part", kind_of(entry)))) };
    let known = field(fields, "type").text().and_then(|kind| PARTS.iter().find(|(own, ..)| *own == kind));
    let Some((kind, allowed, needed)) = known else { return Err(place.wrong("a part LeafPeek does not know")) };
    let place = place.part(kind);
    if depth > DEEPEST {
        return Err(place.wrong(format!("parts nested more than {DEEPEST} deep")));
    }
    if *kind == "row" && fields.has("colour") {
        return Err(place.wrong("a colour on a row with a type: name a tone instead"));
    }
    object(entry, &place, &[&["type"], *allowed].concat(), needed)?;
    count.entries += 1;
    toned(fields, &place)?;
    match *kind {
        "row" => {
            check_pieces(field(fields, "pieces"), &place, "pieces", count, false)?;
            truths(fields, &["mono", "wrap"], &place)?;
        }
        "pairs" => check_pairs(fields, &place, count)?,
        "stat" => {
            texts(fields, &["label"], &place, count)?;
            check_value(field(fields, "value"), &place.part("value"), count, false)?;
        }
        "progress" => {
            texts(fields, &["label"], &place, count)?;
            let fraction = field(fields, "fraction");
            if !fraction.is_null() && !(0.0..=1.0).contains(&number(fraction, &place, "fraction")?) {
                return Err(place.wrong("fraction is not from 0 to 1"));
            }
            texts(fields, &["text"], &place, count)?;
        }
        "notice" => texts(fields, &["text"], &place, count)?,
        "table" => check_table(fields, &place, count, depth)?,
        "section" => {
            texts(fields, &["title"], &place, count)?;
            check_parts(field(fields, "parts"), &place, "parts", "part", count, depth + 1)?;
            truths(fields, &["folded"], &place)?;
        }
        "chart" => check_chart(fields, &place, count)?,
        "chips" => check_chips(fields, &place, count)?,
        _ => {
            id(field(fields, "id"), &place, "id", count)?;
            text(field(fields, "button"), &place, "button", count, LONGEST_BUTTON)?;
            texts(fields, &["placeholder", "value"], &place, count)?;
        }
    }
    Ok(fields)
}

fn check_pairs(fields: &Object, place: &At, count: &mut Count) -> Checked {
    for (number, pair) in (1..).zip(list(field(fields, "pairs"), place, "pairs")?) {
        let here = place.numbered("pair", number);
        let pair = object(pair, &here, &["label", "value"], &["label", "value"])?;
        count.entries += 1;
        texts(pair, &["label"], &here, count)?;
        check_value(field(pair, "value"), &here.part("value"), count, false)?;
    }
    Ok(())
}

fn check_table(fields: &Object, place: &At, count: &mut Count, depth: usize) -> Checked {
    texts(fields, &["title", "empty"], place, count)?;
    let columns = list(field(fields, "columns"), place, "columns")?;
    if !(1..=MOST_COLUMNS).contains(&columns.len()) {
        return Err(place.wrong(format!("not 1 to {MOST_COLUMNS} columns")));
    }
    columns.iter().try_for_each(|column| text(column, place, "a column's title", count, LONGEST_TEXT).map(|_| ()))?;
    let rows = list(field(fields, "rows"), place, "rows")?;
    for (number, row) in (1..).zip(rows) {
        let here = place.numbered("row", number);
        let row = object(row, &here, &["cells", "id", "detail", "tone"], &["cells"])?;
        count.entries += 1;
        let cells = list(field(row, "cells"), &here, "cells")?;
        if cells.len() != columns.len() {
            return Err(here.wrong("not one cell for each column"));
        }
        for (number, cell) in (1..).zip(cells) {
            count.entries += 1;
            check_value(cell, &here.numbered("cell", number), count, true)?;
        }
        if let Some(value) = row.get("id") {
            id(value, &here, "id", count)?;
        }
        if let Some(detail) = row.get("detail") {
            check_parts(detail, &here, "detail", "detail", count, depth + 1)?;
        }
        toned(row, &here)?;
    }
    if let Some(sort) = fields.get("sort") {
        let here = place.part("sort");
        let sort = object(sort, &here, &["column", "descending"], &["column"])?;
        whole(field(sort, "column"), &here, "column", 0, columns.len() as i64 - 1)?;
        truths(sort, &["descending"], &here)?;
    }
    match ["id", "total", "offset"].iter().filter(|name| fields.has(name)).count() {
        0 => return Ok(()),
        3 => {}
        _ => return Err(place.wrong("a paged table needs id, total and offset together")),
    }
    id(field(fields, "id"), place, "id", count)?;
    let total = whole(field(fields, "total"), place, "total", 0, BIGGEST)?;
    let offset = whole(field(fields, "offset"), place, "offset", 0, BIGGEST)?;
    if offset + rows.len() as i64 > total { Err(place.wrong("total and offset do not fit the rows sent")) } else { Ok(()) }
}

/// The numbers of a chart's point; `size` says how many it must have.
fn check_point(point: &Json, place: &At, size: usize) -> Checked<Vec<f64>> {
    let numbers = point.list().filter(|numbers| numbers.len() == size);
    let numbers = numbers.ok_or_else(|| place.wrong(format!("points holds a point that is not {size} numbers")))?;
    numbers.iter().map(|one| number(one, place, "points")).collect()
}

/// A list that need not be there.
fn list_or_none<'a>(fields: &'a Object, name: &str, place: &At) -> Checked<&'a [Json]> {
    fields.get(name).map_or(Ok(&[]), |all| list(all, place, name))
}

fn check_chart(fields: &Object, place: &At, count: &mut Count) -> Checked {
    texts(fields, &["title", "unit", "empty"], place, count)?;
    if let Some(kind) = fields.get("kind") {
        one_of(kind, &CHART_KINDS, place, "a chart kind")?;
    }
    for (at, series) in (1..).zip(list(field(fields, "series"), place, "series")?) {
        let here = place.numbered("series", at);
        let series = object(series, &here, &["name", "points", "style", "tone", "mark"], &["name", "points"])?;
        count.entries += 1;
        texts(series, &["name"], &here, count)?;
        let points = list(field(series, "points"), &here, "points")?;
        points.iter().try_for_each(|point| check_point(point, &here, 2).map(|_| ()))?;
        count.points += points.len();
        if let Some(style) = series.get("style") {
            one_of(style, &SERIES_STYLES, &here, "a series style")?;
        }
        toned(series, &here)?;
    }
    if let Some(band) = fields.get("band") {
        let here = place.part("band");
        let band = object(band, &here, &["name", "points"], &["name", "points"])?;
        count.entries += 1;
        texts(band, &["name"], &here, count)?;
        let triples = list(field(band, "points"), &here, "points")?;
        for triple in triples {
            if matches!(check_point(triple, &here, 3)?.as_slice(), [_, low, high] if low > high) {
                return Err(here.wrong("a point's low is above its high"));
            }
        }
        count.points += triples.len();
    }
    for (at, reference) in (1..).zip(list_or_none(fields, "references", place)?) {
        let here = place.numbered("reference", at);
        let reference = object(reference, &here, &["name", "value", "tone"], &["name", "value"])?;
        count.entries += 1;
        texts(reference, &["name"], &here, count)?;
        number(field(reference, "value"), &here, "value")?;
        toned(reference, &here)?;
    }
    let ranges = list_or_none(fields, "ranges", place)?;
    for (at, range) in (1..).zip(ranges) {
        let here = place.numbered("range", at);
        let range = object(range, &here, &["text", "seconds"], &["text", "seconds"])?;
        count.entries += 1;
        text(field(range, "text"), &here, "text", count, LONGEST_BUTTON)?;
        let seconds = field(range, "seconds");
        if !seconds.is_null() && number(seconds, &here, "seconds")? <= 0.0 {
            return Err(here.wrong("seconds is not above 0"));
        }
    }
    if let Some(range) = fields.get("range") {
        whole(range, place, "range", 0, (ranges.len() as i64 - 1).max(0))?;
    }
    if let Some(end) = fields.get("end") {
        number(end, place, "end")?;
    }
    if let Some(clip) = fields.get("clip") {
        let here = place.part("clip");
        let clip = object(clip, &here, &["low", "high"], &[])?;
        let side = |name| clip.get(name).map(|value| number(value, &here, name)).transpose();
        if let (Some(low), Some(high)) = (side("low")?, side("high")?)
            && low > high
        {
            return Err(here.wrong("low is above high"));
        }
    }
    Ok(())
}

fn check_chips(fields: &Object, place: &At, count: &mut Count) -> Checked {
    let mut ids = Vec::new();
    for (at, choice) in (1..).zip(list(field(fields, "choices"), place, "choices")?) {
        let here = place.numbered("choice", at);
        let choice = object(choice, &here, &["id", "text", "count"], &["id", "text"])?;
        count.entries += 1;
        ids.push(id(field(choice, "id"), &here, "id", count)?);
        text(field(choice, "text"), &here, "text", count, LONGEST_BUTTON)?;
        if let Some(value) = choice.get("count") {
            number(value, &here, "count")?;
        }
    }
    match fields.get("chosen") {
        Some(chosen) if !chosen.text().is_some_and(|chosen| ids.contains(&chosen)) => Err(place.wrong("chosen is not one of the choices' ids")),
        _ => Ok(()),
    }
}
