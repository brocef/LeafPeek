//! The check of single fields, and the words of a refusal.

use super::words::{BIGGEST, COLOUR_TONES, FARTHEST, LONGEST_ID, LONGEST_TEXT, MARKS, STRONGEST, TONES, WITH_STRENGTH};
use super::{Checked, Count, Wrong};
use crate::{Json, Object};

/// A place in a drawing, such as "panel 2, table, row 14". It is written out only for a refusal.
#[derive(Debug, Clone, Copy)]
pub struct At<'a> {
    up: Option<&'a At<'a>>,
    word: &'a str,
    number: Option<usize>,
}

impl<'a> At<'a> {
    /// No place: the refusal says only what is wrong.
    pub const NOWHERE: At<'static> = At { up: None, word: "", number: None };

    /// A place at the top, such as "panel" 2.
    pub fn top(word: &'a str, number: usize) -> Self {
        Self { up: None, word, number: Some(number) }
    }

    pub(super) fn part(&'a self, word: &'a str) -> Self {
        Self { up: Some(self), word, number: None }
    }

    pub(super) fn numbered(&'a self, word: &'a str, number: usize) -> Self {
        Self { up: Some(self), word, number: Some(number) }
    }

    fn written(&self) -> String {
        let above = self.up.map(Self::written).unwrap_or_default();
        let own = self.number.map_or_else(|| self.word.to_owned(), |number| format!("{} {number}", self.word));
        if above.is_empty() || own.is_empty() { above + &own } else { format!("{above}, {own}") }
    }

    /// The refusal of what stands here. Follows `_fail`.
    pub(super) fn wrong(&self, what: impl Into<String>) -> Wrong {
        let (place, what) = (self.written(), what.into());
        Wrong::new("Wrong", if place.is_empty() { what } else { format!("{place}: {what}") })
    }
}

/// The fields that an element can have, and those that it needs, in the order in which a missing one is told.
#[derive(Debug)]
pub(super) struct Fields {
    pub all: &'static [&'static str],
    pub needed: &'static [&'static str],
}

pub(super) fn kind_of(value: &Json) -> &'static str {
    match value {
        Json::Null => "nothing",
        Json::Bool(_) => "true or false",
        Json::Object(_) => "an object",
        Json::List(_) => "a list",
        Json::Text(_) | Json::HalfLetter(_) => "a text",
        Json::Whole(_) | Json::Huge(_) | Json::Fraction(_) => "a number",
    }
}

pub(super) fn object<'a>(entry: &'a Json, place: &At, known: &Fields) -> Checked<&'a Object> {
    let Json::Object(fields) = entry else { return Err(place.wrong(format!("{}, not an object", kind_of(entry)))) };
    if fields.names().any(|name| !known.all.contains(&name)) {
        return Err(place.wrong("a field LeafPeek does not know"));
    }
    match known.needed.iter().find(|name| !fields.has(name)) {
        Some(missing) => Err(place.wrong(format!("no {missing}"))),
        None => Ok(fields),
    }
}

/// A field that `object` has seen to be there.
pub(super) fn field<'a>(fields: &'a Object, name: &str) -> &'a Json {
    fields.get(name).unwrap_or(&Json::Null)
}

pub(super) fn list<'a>(value: &'a Json, place: &At, name: &str) -> Checked<&'a [Json]> {
    value.list().ok_or_else(|| place.wrong(format!("{name} is {}, not a list", kind_of(value))))
}

pub(super) fn is_text(value: &Json) -> bool {
    matches!(value, Json::Text(_) | Json::HalfLetter(_))
}

pub(super) fn text<'a>(value: &'a Json, place: &At, name: &str, count: &mut Count, longest: usize) -> Checked<&'a str> {
    match value {
        Json::Text(text) => {
            let letters = text.chars().count();
            if letters > longest {
                return Err(place.wrong(format!("{name} has more than {longest} letters")));
            }
            count.letters += letters;
            Ok(text)
        }
        Json::HalfLetter(_) => Err(place.wrong(format!("{name} has half a letter in it"))),
        _ => Err(place.wrong(format!("{name} is {}, not text", kind_of(value)))),
    }
}

/// Each of these texts, where the entry has them.
pub(super) fn texts(fields: &Object, names: &[&str], place: &At, count: &mut Count) -> Checked {
    let there = names.iter().filter_map(|name| Some((name, fields.get(name)?)));
    there.into_iter().try_for_each(|(name, value)| text(value, place, name, count, LONGEST_TEXT).map(|_| ()))
}

pub(super) fn id<'a>(value: &'a Json, place: &At, name: &str, count: &mut Count) -> Checked<&'a str> {
    let found = text(value, place, name, count, LONGEST_ID)?;
    count.ids += 1;
    Ok(found)
}

/// A number, not true or false, finite and at most `most` from 0.
pub(in crate::ui) fn within(value: &Json, most: i64) -> Option<f64> {
    match value {
        Json::Whole(number) if number.unsigned_abs() <= most.unsigned_abs() => Some(*number as f64),
        Json::Fraction(number) if number.is_finite() && number.abs() <= most as f64 => Some(*number),
        _ => None,
    }
}

/// Whether a part may hold it as a number: finite, within ±(2^53 − 1), and not true or false.
pub fn is_number(value: &Json) -> bool {
    within(value, BIGGEST).is_some()
}

fn number_within(value: &Json, place: &At, name: &str, most: i64, how: &str) -> Checked<f64> {
    if !matches!(value, Json::Whole(_) | Json::Huge(_) | Json::Fraction(_)) {
        return Err(place.wrong(format!("{name} is {}, not a number", kind_of(value))));
    }
    within(value, most).ok_or_else(|| place.wrong(format!("{name} is not a finite number {how}")))
}

pub(super) fn number(value: &Json, place: &At, name: &str) -> Checked<f64> {
    number_within(value, place, name, BIGGEST, "within ±(2^53 − 1)")
}

pub(super) fn shape_number(value: &Json, place: &At, name: &str) -> Checked<f64> {
    number_within(value, place, name, FARTHEST, &format!("at most {FARTHEST} from 0"))
}

pub(super) fn whole(value: &Json, place: &At, name: &str, least: i64, most: i64) -> Checked<i64> {
    match value {
        Json::Whole(number) if (least..=most).contains(number) => Ok(*number),
        Json::Whole(_) | Json::Huge(_) => Err(place.wrong(format!("{name} is not from {least} to {most}"))),
        _ => Err(place.wrong(format!("{name} is {}, not a whole number", kind_of(value)))),
    }
}

pub(super) fn truth(value: &Json, place: &At, name: &str) -> Checked<bool> {
    value.truth().ok_or_else(|| place.wrong(format!("{name} is {}, not true or false", kind_of(value))))
}

/// Each of these, where the entry has them.
pub(super) fn truths(fields: &Object, names: &[&str], place: &At) -> Checked {
    let there = names.iter().filter_map(|name| Some((name, fields.get(name)?)));
    there.into_iter().try_for_each(|(name, value)| truth(value, place, name).map(|_| ()))
}

/// `what` with its article, as "a tone".
pub(super) fn one_of(value: &Json, choices: &[&str], place: &At, what: &str) -> Checked {
    if value.text().is_some_and(|text| choices.contains(&text)) { Ok(()) } else { Err(place.wrong(format!("{what} LeafPeek does not know"))) }
}

/// `tone`, `strength` and `mark`, where the entry has them.
pub(super) fn toned(fields: &Object, place: &At) -> Checked {
    let tone = fields.get("tone");
    if let Some(tone) = tone {
        one_of(tone, &TONES, place, "a tone")?;
    }
    if let Some(strength) = fields.get("strength") {
        whole(strength, place, "strength", 0, STRONGEST)?;
        if !tone.and_then(Json::text).is_some_and(|tone| WITH_STRENGTH.contains(&tone)) {
            return Err(place.wrong("a strength is only for the tones good and bad"));
        }
    }
    fields.get("mark").map_or(Ok(()), |mark| one_of(mark, &MARKS, place, "a mark"))
}

/// Whether a text looks like #00ff00.
pub fn is_colour(text: &str) -> bool {
    text.len() == 7 && text.strip_prefix('#').is_some_and(|digits| digits.bytes().all(|digit| digit.is_ascii_hexdigit()))
}

pub(super) fn colour<'a>(value: &'a Json, place: &At, name: &str) -> Checked<&'a str> {
    value.text().filter(|text| is_colour(text)).ok_or_else(|| place.wrong(format!("{name} does not look like #00ff00")))
}

/// The field that stands for this colour, and what it says: its `tone`, or the `colour` itself.
pub(super) fn colour_or_tone(value: &Json, place: &At) -> Checked<(&'static str, String)> {
    let colour = colour(value, place, "colour")?;
    let tone = COLOUR_TONES.iter().find(|(own, _)| own.eq_ignore_ascii_case(colour));
    Ok(tone.map_or_else(|| ("colour", colour.to_owned()), |(_, tone)| ("tone", (*tone).to_owned())))
}
