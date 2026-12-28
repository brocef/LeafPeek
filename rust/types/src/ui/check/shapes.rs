//! The check of the shapes on the game.

use super::fields::{At, colour, colour_or_tone, field, kind_of, object, one_of, shape_number, text, toned, truth};
use super::words::{ANCHORS, LABEL_STYLES, LONGEST_TEXT, OLD_BOX, OLD_TEXT};
use super::{Checked, Count};
use crate::{Json, Object};

/// One shape on the game, checked, and converted when it is today's `box`, `text` or a coloured `line`.
pub fn check_shape(entry: &Json, place: &At, count: &mut Count) -> Checked<Object> {
    let Json::Object(fields) = entry else { return Err(place.wrong(format!("{}, not a shape", kind_of(entry)))) };
    let kind = fields.get("shape").and_then(Json::text).unwrap_or_default();
    let (places, more, needed): (&[&str], &[&str], &[&str]) = match kind {
        "outline" => (&["x", "y", "width", "height"], &["tone", "thickness", "colour"], &[]),
        "label" => (&["x", "y"], &["text", "tone", "strength", "mark", "style", "size", "anchor", "colour", "background"], &["text"]),
        "line" => (&["x1", "y1", "x2", "y2"], &["tone", "thickness", "colour"], &[]),
        "box" => (&["x", "y", "width", "height"], &["colour"], &[]),
        "text" => (&["x", "y"], &["text", "colour", "size", "right", "background"], &["text"]),
        _ => return Err(place.wrong("a shape LeafPeek does not know")),
    };
    let place = place.part(kind);
    count.shapes += 1;
    object(entry, &place, &[&["shape"], places, more].concat(), &[places, needed].concat())?;
    places.iter().try_for_each(|name| shape_number(field(fields, name), &place, name).map(|_| ()))?;
    if kind == "box" {
        let (name, colour) = colour_or_tone(fields.get("colour").unwrap_or(&OLD_BOX.into()), &place)?;
        let found = places.iter().fold(Object::new().with("shape", "outline"), |found, name| found.with(*name, field(fields, name).clone()));
        return Ok(found.with(name, colour));
    }
    if kind == "text" {
        return old_text(fields, &place, count);
    }
    toned(fields, &place)?;
    if fields.has("tone") && (fields.has("colour") || fields.has("background")) {
        return Err(place.wrong("both a tone and a colour: name one"));
    }
    if let Some(value) = fields.get("colour") {
        colour(value, &place, "colour")?;
    }
    if let Some(thickness) = fields.get("thickness")
        && !thickness.number().is_some_and(|thickness| thickness == 1.0 || thickness == 2.0)
    {
        return Err(place.wrong("thickness is not 1 or 2"));
    }
    if kind == "label" {
        check_label(fields, &place, count)?;
    }
    let mut found = fields.clone();
    if kind == "line" && !fields.has("tone") {
        // Today's colours become tones, and today's line without a colour was green, as a box without one is.
        let given = found.remove("colour").unwrap_or_else(|| OLD_BOX.into());
        let (name, colour) = colour_or_tone(&given, &place)?;
        found.set(name, colour);
    }
    Ok(found)
}

fn check_label(fields: &Object, place: &At, count: &mut Count) -> Checked {
    text(field(fields, "text"), place, "text", count, LONGEST_TEXT)?;
    if let Some(size) = fields.get("size") {
        shape_number(size, place, "size")?;
    }
    if let Some(style) = fields.get("style") {
        one_of(style, &LABEL_STYLES, place, "a label style")?;
    }
    if let Some(anchor) = fields.get("anchor") {
        one_of(anchor, &ANCHORS, place, "an anchor")?;
    }
    if let Some(background) = fields.get("background") {
        colour(background, place, "background")?;
        if fields.get("style").and_then(Json::text) != Some("chip") {
            return Err(place.wrong("a background is only for a chip"));
        }
    }
    Ok(())
}

/// Today's text as a `label` with no mark: plain on the usual backing, or a chip that keeps both its colours. Follows `_old_text`.
fn old_text(fields: &Object, place: &At, count: &mut Count) -> Checked<Object> {
    if let Some(size) = fields.get("size") {
        shape_number(size, place, "size")?;
    }
    text(field(fields, "text"), place, "text", count, LONGEST_TEXT)?;
    let right = fields.get("right").map_or(Ok(false), |right| truth(right, place, "right"))?;
    let usual = Json::from(OLD_TEXT);
    let given = fields.get("colour").unwrap_or(&usual);
    let own = colour(given, place, "colour")?;
    let mut label = Object::new().with("shape", "label");
    for name in ["x", "y", "text"] {
        label.set(name, field(fields, name).clone());
    }
    match fields.get("background").filter(|background| !background.is_null()) {
        Some(background) => label = label.with("style", "chip").with("colour", own).with("background", colour(background, place, "background")?),
        None => {
            let (name, colour) = colour_or_tone(given, place)?;
            label.set(name, colour);
        }
    }
    label.set("mark", "none");
    if let Some(size) = fields.get("size") {
        label.set("size", size.clone());
    }
    if right {
        label.set("anchor", "top-right");
    }
    Ok(label)
}
