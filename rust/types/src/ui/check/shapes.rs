//! The check of the shapes on the game.

use super::fields::{At, colour, colour_or_tone, field, is_number, kind_of, object, one_of, shape_number, text, toned, truth};
use super::words::{ANCHORS, FOLLOWS_DESCRIPTION, FOLLOWS_ROW, LABEL_STYLES, LONGEST_TEXT, OLD_BOX, OLD_TEXT, PLACES, SHAPES, SMALLEST_LABEL, THICKEST, THINNEST};
use super::{Checked, Count};
use crate::{Json, Object};

/// One shape on the game, checked, and converted when it is today's `box`, `text` or a coloured `line`.
pub fn check_shape(entry: &Json, at: &At, count: &mut Count) -> Checked<Object> {
    let Json::Object(fields) = entry else { return Err(at.wrong(format!("{}, not a shape", kind_of(entry)))) };
    let kind = fields.get("shape").and_then(Json::text).unwrap_or_default();
    let Some((kind, known)) = SHAPES.iter().find(|(own, _)| *own == kind) else { return Err(at.wrong("a shape LeafPeek does not know")) };
    let kind = *kind;
    let place = at.part(kind);
    count.shapes += 1;
    if let Some(follows) = fields.get("follows") {
        check_follows(follows, &place, count)?;
        // The rest is checked as that of any other shape
        let mut rest = fields.clone();
        rest.remove("follows");
        count.shapes -= 1; // it is counted there
        return Ok(check_shape(&rest.into(), at, count)?.with("follows", follows.clone()));
    }
    object(entry, &place, known)?;
    let places = || PLACES.iter().filter_map(|name| Some((*name, fields.get(name)?)));
    places().try_for_each(|(name, value)| shape_number(value, &place, name).map(|_| ()))?;
    if kind == "box" {
        let (name, colour) = colour_or_tone(fields.get("colour").unwrap_or(&OLD_BOX.into()), &place)?;
        let found = places().fold(Object::new().with("shape", "outline"), |found, (name, value)| found.with(name, value.clone()));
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
        && !thickness.number().is_some_and(|thickness| thickness == THINNEST as f64 || thickness == THICKEST as f64)
    {
        return Err(place.wrong(format!("thickness is not {THINNEST} or {THICKEST}")));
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

/// What a shape belongs to: `{"panel": "player_shop", "row": 2, "read_at": 812.4}`, a row of a player's shop by its number from 0 among those in sight, or
/// `{"panel": "descriptions", "read_at": 812.4}`, the description under the mouse. `read_at` is that of the value that the shape was made from.
fn check_follows(follows: &Json, place: &At, count: &Count) -> Checked {
    if !count.own {
        return Err(place.wrong("follows, which only LeafPeek's own plugins can use in this version"));
    }
    let place = place.part("follows");
    let fields = match follows.get("panel").and_then(Json::text) {
        Some("player_shop") => object(follows, &place, &FOLLOWS_ROW)?,
        Some("descriptions") => object(follows, &place, &FOLLOWS_DESCRIPTION)?,
        _ => return Err(place.wrong("a panel that no shape can follow")),
    };
    if fields.get("row").is_some_and(|row| row.whole().is_none_or(|row| row < 0)) {
        return Err(place.wrong("row is not a whole number from 0"));
    }
    if !is_number(field(fields, "read_at")) {
        return Err(place.wrong("read_at is not a number"));
    }
    Ok(())
}

/// How high a label's letters are.
fn check_size(fields: &Object, place: &At) -> Checked {
    match fields.get("size").map(|size| shape_number(size, place, "size")).transpose()? {
        Some(size) if size < SMALLEST_LABEL as f64 => Err(place.wrong(format!("size is below {SMALLEST_LABEL}"))),
        _ => Ok(()),
    }
}

fn check_label(fields: &Object, place: &At, count: &mut Count) -> Checked {
    text(field(fields, "text"), place, "text", count, LONGEST_TEXT)?;
    check_size(fields, place)?;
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
    check_size(fields, place)?;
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

#[cfg(test)]
mod tests {
    use super::check_shape;
    use crate::Json;
    use crate::ui::check::{At, Count};

    /// The shape as checked, or why it is refused.
    fn checked(shape: &str, own: bool) -> Result<String, String> {
        let mut count = Count { own, ..Count::default() };
        let found = check_shape(&Json::parse(shape).map_err(|why| why.to_string())?, &At::NOWHERE, &mut count).map_err(|wrong| wrong.to_string())?;
        assert_eq!(count.shapes, 1);
        Ok(Json::from(found).written())
    }

    #[test]
    fn a_shape_of_leafpeek_s_own_plugins_can_follow_a_row_or_a_description() {
        let shapes = [
            r#""shape": "outline", "x": 1, "y": 2, "width": 3, "height": 4, "tone": "good""#,
            r#""shape": "text", "x": 1, "y": 2, "text": "+5%""#, // it becomes a label
        ];
        for shape in shapes {
            let plain = checked(&format!("{{{shape}}}"), false).unwrap_or_default();
            let plain = plain.trim_end_matches('}');
            assert!(!plain.is_empty());
            for follows in [r#"{"panel": "player_shop", "row": 0, "read_at": 812.4}"#, r#"{"panel": "descriptions", "read_at": 812}"#] {
                let with = format!(r#"{{{shape}, "follows": {follows}}}"#);
                assert_eq!(checked(&with, true), Ok(format!(r#"{plain}, "follows": {follows}}}"#)));
                let refused = checked(&with, false).err().unwrap_or_default();
                assert!(refused.contains("which only LeafPeek's own plugins can use"), "{refused}");
            }
        }
    }

    #[test]
    fn what_a_shape_follows_must_be_whole() {
        let wrong = [
            (r#"{"panel": "shop", "read_at": 1}"#, "a panel that no shape can follow"),
            (r#"{"panel": "player_shop", "read_at": 1}"#, "no row"),
            (r#"{"panel": "player_shop", "row": -1, "read_at": 1}"#, "row is not a whole number from 0"),
            (r#"{"panel": "player_shop", "row": 1.5, "read_at": 1}"#, "row is not a whole number from 0"),
            (r#"{"panel": "descriptions", "read_at": true}"#, "read_at is not a number"),
            (r#"{"panel": "descriptions", "row": 1, "read_at": 1}"#, "a field LeafPeek does not know"),
            ("7", "a panel that no shape can follow"),
        ];
        for (follows, why) in wrong {
            let refused = checked(&format!(r#"{{"shape": "box", "x": 1, "y": 2, "width": 3, "height": 4, "follows": {follows}}}"#), true).err().unwrap_or_default();
            assert!(refused.contains(why), "{refused}");
        }
    }
}
