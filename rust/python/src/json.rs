//! JSON whose objects keep the order of their keys, and written as Python's `json.dumps` and `repr` write it.
//!
//! Python's dictionaries keep the order in which a file has its keys, and what is made from the file (`look.css`, `overlay.json`) follows it.
//! `serde_json::Value` sorts them, so this has a type of its own.

use std::fmt;

use serde::Deserialize;
use serde::de::{Deserializer, Error, MapAccess, SeqAccess, Visitor};

use crate::is_shown;

#[derive(Debug, Clone, PartialEq)]
pub enum Json {
    Null,
    Truth(bool),
    Whole(i64),
    Fraction(f64),
    Text(String),
    List(Vec<Json>),
    Object(Object),
}

/// The keys and values of an object. Of a key that is written twice the last value counts, at the place of the first, as in Python.
#[derive(Debug, Clone, Default)]
pub struct Object {
    entries: Vec<(String, Json)>,
    /// The first key that was written a second time.
    twice: Option<String>,
}

impl PartialEq for Object {
    /// The same keys with the same values, in any order, as Python compares dictionaries.
    fn eq(&self, other: &Self) -> bool {
        self.entries.len() == other.entries.len() && self.entries.iter().all(|(key, value)| other.get(key) == Some(value))
    }
}

impl Object {
    pub fn get(&self, key: &str) -> Option<&Json> {
        self.entries.iter().find(|(name, _)| name == key).map(|(_, value)| value)
    }

    pub fn set(&mut self, key: &str, value: Json) {
        match self.entries.iter_mut().find(|(name, _)| name == key) {
            Some((_, old)) => *old = value,
            None => self.entries.push((key.to_string(), value)),
        }
    }

    pub fn iter(&self) -> impl Iterator<Item = (&str, &Json)> {
        self.entries.iter().map(|(key, value)| (key.as_str(), value))
    }

    pub fn is_empty(&self) -> bool {
        self.entries.is_empty()
    }
}

impl FromIterator<(String, Json)> for Object {
    fn from_iter<I: IntoIterator<Item = (String, Json)>>(entries: I) -> Self {
        let mut found = Self::default();
        for (key, value) in entries {
            found.set(&key, value);
        }
        found
    }
}

impl Json {
    pub fn parse(text: &str) -> Result<Self, String> {
        serde_json::from_str(text).map_err(|error| error.to_string())
    }

    /// The value under a key; None as well when this is no object.
    pub fn get(&self, key: &str) -> Option<&Json> {
        self.object()?.get(key)
    }

    pub fn object(&self) -> Option<&Object> {
        if let Self::Object(object) = self { Some(object) } else { None }
    }

    pub fn list(&self) -> Option<&[Json]> {
        if let Self::List(list) = self { Some(list) } else { None }
    }

    pub fn text(&self) -> Option<&str> {
        if let Self::Text(text) = self { Some(text) } else { None }
    }

    /// A number, whole or not. `true` is none, though Python counts it as 1.
    pub fn number(&self) -> Option<f64> {
        match self {
            Self::Whole(number) => Some(*number as f64),
            Self::Fraction(number) => Some(*number),
            _ => None,
        }
    }

    /// The way to the first key that is written twice in one object, from the top down.
    pub fn twice(&self) -> Option<Vec<String>> {
        let within = |(key, value): (String, &Json)| {
            value.twice().map(|mut way| {
                way.insert(0, key);
                way
            })
        };
        match self {
            Self::Object(object) => match &object.twice {
                Some(key) => Some(vec![key.clone()]),
                None => object.iter().find_map(|(key, value)| within((key.to_string(), value))),
            },
            Self::List(list) => list.iter().enumerate().find_map(|(at, value)| within((at.to_string(), value))),
            _ => None,
        }
    }

    /// As `json.dumps` writes it. With `ascii`, every other letter is written as a code, which is Python's default.
    pub fn dumps(&self, ascii: bool) -> String {
        match self {
            Self::Null => "null".to_string(),
            Self::Truth(truth) => truth.to_string(),
            Self::Whole(number) => number.to_string(),
            Self::Fraction(number) => fraction(*number, "NaN", "Infinity"),
            Self::Text(text) => quoted(text, ascii),
            Self::List(list) => format!("[{}]", list.iter().map(|one| one.dumps(ascii)).collect::<Vec<_>>().join(", ")),
            Self::Object(object) => {
                format!("{{{}}}", object.iter().map(|(key, value)| format!("{}: {}", quoted(key, ascii), value.dumps(ascii))).collect::<Vec<_>>().join(", "))
            }
        }
    }

    /// As Python's `repr` writes it.
    pub fn repr(&self) -> String {
        match self {
            Self::Null => "None".to_string(),
            Self::Truth(truth) => if *truth { "True" } else { "False" }.to_string(),
            Self::Whole(number) => number.to_string(),
            Self::Fraction(number) => repr_number(*number),
            Self::Text(text) => repr_text(text),
            Self::List(list) => format!("[{}]", list.iter().map(Self::repr).collect::<Vec<_>>().join(", ")),
            Self::Object(object) => format!("{{{}}}", object.iter().map(|(key, value)| format!("{}: {}", repr_text(key), value.repr())).collect::<Vec<_>>().join(", ")),
        }
    }
}

/// A text between quotes, as `json.dumps` writes it.
pub fn quoted(text: &str, ascii: bool) -> String {
    let mut found = String::from("\"");
    for letter in text.chars() {
        match letter {
            '"' => found.push_str("\\\""),
            '\\' => found.push_str("\\\\"),
            '\n' => found.push_str("\\n"),
            '\r' => found.push_str("\\r"),
            '\t' => found.push_str("\\t"),
            '\u{8}' => found.push_str("\\b"),
            '\u{c}' => found.push_str("\\f"),
            _ if letter < ' ' || ascii && letter > '~' => {
                for unit in letter.encode_utf16(&mut [0; 2]) {
                    found.push_str(&format!("\\u{unit:04x}"));
                }
            }
            _ => found.push(letter),
        }
    }
    found.push('"');
    found
}

/// A number with a fraction as Python's `repr` writes it: 1.0, 0.0001, 1e-05, 1e+16.
pub fn repr_number(number: f64) -> String {
    fraction(number, "nan", "inf")
}

/// A number with a fraction as `json.dumps` writes it.
pub fn fraction_text(number: f64) -> String {
    fraction(number, "NaN", "Infinity")
}

fn fraction(number: f64, nan: &str, endless: &str) -> String {
    if number.is_nan() {
        return nan.to_string();
    }
    if number.is_infinite() {
        return format!("{}{endless}", if number < 0.0 { "-" } else { "" });
    }
    let short = shortest(number);
    let (digits, power) = short.split_once('e').unwrap_or((&short, "0"));
    let power: i32 = power.parse().unwrap_or(0);
    if (-4..16).contains(&power) {
        let plain = plain_digits(number);
        return if plain.contains('.') { plain } else { plain + ".0" };
    }
    format!("{digits}e{}{:02}", if power < 0 { '-' } else { '+' }, power.abs())
}

/// The fewest digits that give the same number, with an exponent: 1.5e3. Where the number lies exactly in the middle of two such texts, as
/// 878248504348782.25 does between ….2 and ….3, Python takes the one with the even digit and Rust's own `{:e}` the upper one. Rust rounds to a given
/// count of digits as Python does, so the count alone is taken from `{:e}`.
fn shortest(number: f64) -> String {
    let short = format!("{number:e}");
    let after_point = short.split_once('e').and_then(|(digits, _)| digits.split_once('.')).map_or(0, |(_, rest)| rest.len());
    same(format!("{number:.after_point$e}"), number).unwrap_or(short)
}

/// The same digits without an exponent, and without a point for a whole number.
pub fn plain_digits(number: f64) -> String {
    let plain = number.to_string();
    let after_point = plain.split_once('.').map_or(0, |(_, rest)| rest.len());
    same(format!("{number:.after_point$}"), number).unwrap_or(plain)
}

/// The text, if it still gives this number. The numbers just below a power of two lie closer to it than those above, so the nearest text of so many
/// digits can belong to the number below: for 2 to the power of -24, 5.960464477539062e-08 does, and 5.960464477539063e-08 is right.
fn same(text: String, number: f64) -> Option<String> {
    (text.parse() == Ok(number)).then_some(text)
}

/// A text as Python's `repr` writes it: between single quotes, or double ones when it holds only a single one.
pub fn repr_text(text: &str) -> String {
    let quote = if text.contains('\'') && !text.contains('"') { '"' } else { '\'' };
    let mut found = String::from(quote);
    for letter in text.chars() {
        match letter {
            '\\' => found.push_str("\\\\"),
            '\n' => found.push_str("\\n"),
            '\r' => found.push_str("\\r"),
            '\t' => found.push_str("\\t"),
            _ if letter == quote => found.extend(['\\', letter]),
            _ if is_shown(letter) => found.push(letter),
            _ => found.push_str(&code(letter)),
        }
    }
    found.push(quote);
    found
}

/// The letter's code as Python writes it: `\x07`, `\u200b`, `\U000e0001`.
pub fn code(letter: char) -> String {
    match u32::from(letter) {
        number @ ..=0xff => format!("\\x{number:02x}"),
        number @ ..=0xffff => format!("\\u{number:04x}"),
        number => format!("\\U{number:08x}"),
    }
}

impl<'de> Deserialize<'de> for Json {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        deserializer.deserialize_any(Reads)
    }
}

struct Reads;

impl<'de> Visitor<'de> for Reads {
    type Value = Json;

    fn expecting(&self, formatter: &mut fmt::Formatter) -> fmt::Result {
        formatter.write_str("JSON")
    }

    fn visit_unit<E: Error>(self) -> Result<Json, E> {
        Ok(Json::Null)
    }

    fn visit_bool<E: Error>(self, truth: bool) -> Result<Json, E> {
        Ok(Json::Truth(truth))
    }

    fn visit_i64<E: Error>(self, number: i64) -> Result<Json, E> {
        Ok(Json::Whole(number))
    }

    fn visit_u64<E: Error>(self, number: u64) -> Result<Json, E> {
        Ok(i64::try_from(number).map_or(Json::Fraction(number as f64), Json::Whole))
    }

    fn visit_f64<E: Error>(self, number: f64) -> Result<Json, E> {
        Ok(Json::Fraction(number))
    }

    fn visit_str<E: Error>(self, text: &str) -> Result<Json, E> {
        Ok(Json::Text(text.to_string()))
    }

    fn visit_seq<A: SeqAccess<'de>>(self, mut given: A) -> Result<Json, A::Error> {
        let mut list = Vec::new();
        while let Some(one) = given.next_element()? {
            list.push(one);
        }
        Ok(Json::List(list))
    }

    fn visit_map<A: MapAccess<'de>>(self, mut given: A) -> Result<Json, A::Error> {
        let mut object = Object::default();
        while let Some((key, value)) = given.next_entry::<String, Json>()? {
            if object.twice.is_none() && object.get(&key).is_some() {
                object.twice = Some(key.clone());
            }
            object.set(&key, value);
        }
        Ok(Json::Object(object))
    }
}

#[cfg(test)]
mod tests {
    use super::{Json, repr_number, repr_text};

    #[test]
    fn numbers_are_written_as_python_writes_them() {
        for (number, text) in [
            (1.0, "1.0"),
            (0.1, "0.1"),
            (1e16, "1e+16"),
            (1e15, "1000000000000000.0"),
            (0.0001, "0.0001"),
            (0.00001, "1e-05"),
            (-0.0, "-0.0"),
            (1.5e300, "1.5e+300"),
            (878_248_504_348_782.0 + 0.25, "878248504348782.2"),
            (586_520_885_879_612.0 + 0.25, "586520885879612.2"),
            (1_595_255_511_993_949.0 + 0.25, "1595255511993949.2"),
            (2.0_f64.powi(-24), "5.960464477539063e-08"),
        ] {
            assert_eq!(repr_number(number), text);
        }
    }

    #[test]
    fn texts_are_written_as_python_writes_them() {
        for (text, written) in [("a", "'a'"), ("o'neil", "\"o'neil\""), ("'\"", "'\\'\"'"), ("\u{200b}\u{301}é\u{7f}", "'\\u200b\u{301}é\\x7f'")] {
            assert_eq!(repr_text(text), written);
        }
    }

    #[test]
    fn a_key_written_twice_is_found_and_the_last_value_counts() -> Result<(), String> {
        let read = Json::parse(r#"{"a": {"b": [1, {"c": 1, "c": 2}]}}"#)?;
        assert_eq!(read.twice(), Some(["a", "b", "1", "c"].map(str::to_string).to_vec()));
        assert_eq!(read.dumps(true), r#"{"a": {"b": [1, {"c": 2}]}}"#);
        Ok(())
    }
}
