//! JSON as Python's `json` module reads and writes it, to the letter: LeafPeek's files, views and messages to plugins are compared as text.
//!
//! It differs from most other JSON in Rust in five ways. An object keeps its fields in the order in which they came, and a whole number is another
//! thing than a number with a fraction (`1` and `1.0`). Every letter beyond ASCII is written as `\u…`. `NaN` and `Infinity` can be read and
//! written, as Python does. And half a letter, such as `"\ud83d"` alone, can be read, so that it can be refused with the right words.

use std::fmt::Write as _;

use python::json::{repr_number, repr_text};

use crate::json_reader;

/// Any value that JSON can hold.
#[derive(Debug, Clone, PartialEq, Default)]
pub enum Json {
    #[default]
    Null,
    Bool(bool),
    Whole(i64),
    /// A whole number that does not fit in 64 bits, by its digits.
    Huge(String),
    Fraction(f64),
    Text(String),
    /// A text with half a letter in it, by the numbers of its letters in Unicode. Rust's texts cannot hold it, nor can a display show it.
    HalfLetter(Vec<u32>),
    List(Vec<Json>),
    Object(Object),
}

/// The fields of an object, in their order.
#[derive(Debug, Clone, Default)]
pub struct Object(pub(crate) Vec<(String, Json)>);

/// As in Python, the order of the fields does not count.
impl PartialEq for Object {
    fn eq(&self, other: &Self) -> bool {
        self.0.len() == other.0.len() && self.0.iter().all(|(name, value)| other.get(name) == Some(value))
    }
}

impl Object {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn get(&self, name: &str) -> Option<&Json> {
        self.0.iter().find(|(own, _)| own == name).map(|(_, value)| value)
    }

    pub fn get_mut(&mut self, name: &str) -> Option<&mut Json> {
        self.0.iter_mut().find(|(own, _)| own == name).map(|(_, value)| value)
    }

    pub fn has(&self, name: &str) -> bool {
        self.get(name).is_some()
    }

    /// Sets a field. One that is there keeps its place, as in a Python dictionary.
    pub fn set(&mut self, name: impl Into<String>, value: impl Into<Json>) {
        let (name, value) = (name.into(), value.into());
        match self.get_mut(&name) {
            Some(old) => *old = value,
            None => self.0.push((name, value)),
        }
    }

    /// The same with this field set, to write an object in one go.
    pub fn with(mut self, name: impl Into<String>, value: impl Into<Json>) -> Self {
        self.set(name, value);
        self
    }

    /// Takes a field away and gives its value.
    pub fn remove(&mut self, name: &str) -> Option<Json> {
        let at = self.0.iter().position(|(own, _)| own == name)?;
        Some(self.0.remove(at).1)
    }

    /// Sets every field of the other one, as Python's `|=` does.
    pub fn update(&mut self, other: Object) {
        for (name, value) in other.0 {
            self.set(name, value);
        }
    }

    pub fn iter(&self) -> impl Iterator<Item = (&str, &Json)> {
        self.0.iter().map(|(name, value)| (name.as_str(), value))
    }

    pub fn names(&self) -> impl Iterator<Item = &str> {
        self.0.iter().map(|(name, _)| name.as_str())
    }

    pub fn len(&self) -> usize {
        self.0.len()
    }

    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }
}

impl IntoIterator for Object {
    type Item = (String, Json);
    type IntoIter = std::vec::IntoIter<(String, Json)>;

    fn into_iter(self) -> Self::IntoIter {
        self.0.into_iter()
    }
}

impl<N: Into<String>> FromIterator<(N, Json)> for Object {
    fn from_iter<T: IntoIterator<Item = (N, Json)>>(fields: T) -> Self {
        fields.into_iter().fold(Self::new(), |found, (name, value)| found.with(name, value))
    }
}

impl From<bool> for Json {
    fn from(value: bool) -> Self {
        Self::Bool(value)
    }
}

impl From<i64> for Json {
    fn from(value: i64) -> Self {
        Self::Whole(value)
    }
}

impl From<f64> for Json {
    fn from(value: f64) -> Self {
        Self::Fraction(value)
    }
}

impl From<&str> for Json {
    fn from(value: &str) -> Self {
        Self::Text(value.to_owned())
    }
}

impl From<String> for Json {
    fn from(value: String) -> Self {
        Self::Text(value)
    }
}

impl From<Object> for Json {
    fn from(value: Object) -> Self {
        Self::Object(value)
    }
}

impl<T: Into<Json>> From<Vec<T>> for Json {
    fn from(values: Vec<T>) -> Self {
        Self::List(values.into_iter().map(Into::into).collect())
    }
}

/// None is `null`.
impl<T: Into<Json>> From<Option<T>> for Json {
    fn from(value: Option<T>) -> Self {
        value.map_or(Self::Null, Into::into)
    }
}

impl FromIterator<Json> for Json {
    fn from_iter<T: IntoIterator<Item = Json>>(values: T) -> Self {
        Self::List(values.into_iter().collect())
    }
}

impl Json {
    /// The field of an object; None also when this is no object.
    pub fn get(&self, name: &str) -> Option<&Json> {
        self.object()?.get(name)
    }

    pub fn object(&self) -> Option<&Object> {
        if let Self::Object(found) = self { Some(found) } else { None }
    }

    pub fn list(&self) -> Option<&[Json]> {
        if let Self::List(found) = self { Some(found) } else { None }
    }

    pub fn text(&self) -> Option<&str> {
        if let Self::Text(found) = self { Some(found) } else { None }
    }

    pub fn truth(&self) -> Option<bool> {
        if let Self::Bool(found) = self { Some(*found) } else { None }
    }

    /// A whole number, written without a fraction. `5.0` is none, as in Python's `isinstance(value, int)`; nor is `true`.
    pub fn whole(&self) -> Option<i64> {
        if let Self::Whole(found) = self { Some(*found) } else { None }
    }

    /// Any number, with a fraction or without.
    pub fn number(&self) -> Option<f64> {
        match self {
            Self::Whole(found) => Some(*found as f64),
            Self::Fraction(found) => Some(*found),
            Self::Huge(digits) => digits.parse().ok(),
            _ => None,
        }
    }

    pub fn is_null(&self) -> bool {
        matches!(self, Self::Null)
    }

    /// Reads a text as Python's `json.loads` does. The error is in Python's words.
    pub fn parse(text: &str) -> Result<Self, String> {
        json_reader::read_text(text, false)
    }

    /// Reads bytes as Python's `json.loads` does.
    pub fn parse_bytes(content: &[u8]) -> Result<Self, String> {
        json_reader::read_bytes(content, false)
    }

    /// Reads bytes and refuses what a browser could not read: NaN, Infinity and a number too large. Follows `parse` in `leafpeek/host/process.py`, but
    /// for its look at how deep lists stand in each other.
    pub fn parse_strictly(content: &[u8]) -> Result<Self, String> {
        json_reader::read_bytes(content, true)
    }

    /// As Python's `repr` writes the same value.
    pub fn repr(&self) -> String {
        match self {
            Self::Null => "None".to_owned(),
            Self::Bool(value) => if *value { "True" } else { "False" }.to_owned(),
            Self::Whole(number) => number.to_string(),
            Self::Huge(digits) => digits.clone(),
            Self::Fraction(number) => repr_number(*number),
            Self::Text(text) => repr_text(text),
            Self::HalfLetter(letters) => repr_of_halves(letters),
            Self::List(values) => format!("[{}]", values.iter().map(Self::repr).collect::<Vec<_>>().join(", ")),
            Self::Object(fields) => format!("{{{}}}", fields.iter().map(|(name, value)| format!("{}: {}", repr_text(name), value.repr())).collect::<Vec<_>>().join(", ")),
        }
    }

    /// As Python's `json.dumps(value)` writes it.
    pub fn written(&self) -> String {
        let mut out = String::new();
        self.write(&mut out, true);
        out
    }

    /// As Python's `json.dumps(value, ensure_ascii=False)` writes it: letters beyond ASCII stand as they are, but for half ones.
    pub fn written_in_letters(&self) -> String {
        let mut out = String::new();
        self.write(&mut out, false);
        out
    }

    /// Whether a browser can read it as well: no `NaN` or `Infinity`, and no half letter.
    pub fn is_plain(&self) -> bool {
        match self {
            Self::Fraction(number) => number.is_finite(),
            Self::HalfLetter(_) => false,
            Self::List(values) => values.iter().all(Self::is_plain),
            Self::Object(fields) => fields.iter().all(|(_, value)| value.is_plain()),
            _ => true,
        }
    }

    fn write(&self, out: &mut String, ascii: bool) {
        match self {
            Self::Null => out.push_str("null"),
            Self::Bool(true) => out.push_str("true"),
            Self::Bool(false) => out.push_str("false"),
            Self::Whole(number) => _ = write!(out, "{number}"),
            Self::Huge(digits) => out.push_str(digits),
            Self::Fraction(number) => out.push_str(&fraction_text(*number)),
            Self::Text(text) => write_text(out, text.chars().map(Ok), ascii),
            Self::HalfLetter(letters) => write_text(out, letters.iter().map(|&letter| char::from_u32(letter).ok_or(letter)), ascii),
            Self::List(values) => {
                out.push('[');
                for (number, value) in values.iter().enumerate() {
                    if number > 0 {
                        out.push_str(", ");
                    }
                    value.write(out, ascii);
                }
                out.push(']');
            }
            Self::Object(fields) => {
                out.push('{');
                for (number, (name, value)) in fields.iter().enumerate() {
                    if number > 0 {
                        out.push_str(", ");
                    }
                    write_text(out, name.chars().map(Ok), ascii);
                    out.push_str(": ");
                    value.write(out, ascii);
                }
                out.push('}');
            }
        }
    }
}

/// A number with a fraction as Python's `repr` and `json` write it: the fewest digits that give the same number, and an exponent only below 0.0001
/// and from 1e16 on.
pub fn fraction_text(number: f64) -> String {
    if number.is_nan() {
        return "NaN".to_owned();
    }
    if number.is_infinite() {
        return if number > 0.0 { "Infinity" } else { "-Infinity" }.to_owned();
    }
    let short = format!("{number:e}");
    let (digits, power) = short.split_once('e').unwrap_or((&short, "0"));
    let power: i32 = power.parse().unwrap_or(0);
    if (-4..16).contains(&power) {
        let plain = format!("{number}");
        return if plain.contains('.') { plain } else { plain + ".0" };
    }
    format!("{digits}e{}{:02}", if power < 0 { '-' } else { '+' }, power.abs())
}

/// Python's `repr` of a text with half a letter in it, which is written as `\\ud83d`.
fn repr_of_halves(letters: &[u32]) -> String {
    let whole: String = letters.iter().filter_map(|&letter| char::from_u32(letter)).collect();
    let double = whole.contains('\'') && !whole.contains('"');
    let mut out = String::from(if double { '"' } else { '\'' });
    for &letter in letters {
        match char::from_u32(letter) {
            None => _ = write!(out, "\\u{letter:04x}"),
            Some('\'') if !double => out.push_str("\\'"),
            Some(quote @ ('\'' | '"')) => out.push(quote),
            Some(other) => out.push_str(repr_text(&other.to_string()).trim_matches('\'')),
        }
    }
    out.push(if double { '"' } else { '\'' });
    out
}

/// Writes a text in quotes. Half a letter comes as its number, and is written as `\u…` in any case.
fn write_text(out: &mut String, letters: impl Iterator<Item = Result<char, u32>>, ascii: bool) {
    out.push('"');
    for letter in letters {
        match letter {
            Err(half) => _ = write!(out, "\\u{half:04x}"),
            Ok('"') => out.push_str("\\\""),
            Ok('\\') => out.push_str("\\\\"),
            Ok('\n') => out.push_str("\\n"),
            Ok('\r') => out.push_str("\\r"),
            Ok('\t') => out.push_str("\\t"),
            Ok('\u{8}') => out.push_str("\\b"),
            Ok('\u{c}') => out.push_str("\\f"),
            Ok(control @ '\0'..='\u{1f}') => _ = write!(out, "\\u{:04x}", u32::from(control)),
            Ok(far @ '\u{7f}'..) if ascii => {
                for unit in far.encode_utf16(&mut [0; 2]) {
                    _ = write!(out, "\\u{unit:04x}");
                }
            }
            Ok(plain) => out.push(plain),
        }
    }
    out.push('"');
}

#[cfg(test)]
mod tests {
    use super::{Json, fraction_text};

    #[test]
    fn numbers_are_written_as_python_writes_them() {
        for (number, text) in [
            (1.0, "1.0"),
            (-0.0, "-0.0"),
            (0.1, "0.1"),
            (1e15, "1000000000000000.0"),
            (1e16, "1e+16"),
            (1.5e300, "1.5e+300"),
            (0.0001, "0.0001"),
            (0.00001, "1e-05"),
            (1.25e-7, "1.25e-07"),
            (123456789.125, "123456789.125"),
        ] {
            assert_eq!(fraction_text(number), text);
        }
    }

    #[test]
    fn what_is_read_is_written_the_same() {
        for text in
            [r#"{"b": 1, "a": [1.0, null, true, "\u00e9\ud83d\ude00"], "": {}}"#, "[NaN, Infinity, -Infinity, -5, 123456789012345678901234567890]", r#""a\ud83d\u00e9\ude00""#]
        {
            assert_eq!(Json::parse(text).map(|value| value.written()), Ok(text.to_owned()));
        }
    }

    #[test]
    fn half_a_letter_and_a_doubled_name() {
        assert_eq!(Json::parse(r#""a\ud83d""#), Ok(Json::HalfLetter(vec![0x61, 0xd83d])));
        assert_eq!(Json::parse(r#"{"a": 1, "b": 2, "a": 3}"#).map(|value| value.written()), Ok(r#"{"a": 3, "b": 2}"#.to_owned()));
        for wrong in ["", "[1,]", "01", "1.", "'a'", "\"a\nb\"", "{\"a\"}", "+1", "- 1", "nul", "\"\\ud83d\\uzzzz\""] {
            assert!(Json::parse(wrong).is_err(), "{wrong}");
        }
    }
}
