//! JSON as Python's `json` module reads and writes it, to the letter: LeafPeek's files, views and messages to plugins are compared as text.
//!
//! It differs from most other JSON in Rust in five ways. An object keeps its fields in the order in which they came, and a whole number is another
//! thing than a number with a fraction (`1` and `1.0`). Every letter beyond ASCII is written as `\u…`. `NaN` and `Infinity` can be read and
//! written, as Python does. And half a letter, such as `"\ud83d"` alone, can be read, so that it can be refused with the right words.

use std::fmt::Write as _;

/// How deep lists and objects may stand in each other. Python's own limit depends on its version and its stack; nothing of LeafPeek comes near.
const DEEPEST: usize = 900;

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
pub struct Object(Vec<(String, Json)>);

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

    /// Reads a text as Python's `json.loads` does. The error says in short what is wrong, without the text's own words.
    pub fn parse(text: &str) -> Result<Self, &'static str> {
        let mut reader = Reader { bytes: text.as_bytes(), text, at: 0 };
        reader.blank();
        let found = reader.value(0)?;
        reader.blank();
        if reader.at == text.len() { Ok(found) } else { Err("something stands after the end") }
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
            Ok(far @ '\u{80}'..) if ascii => {
                for unit in far.encode_utf16(&mut [0; 2]) {
                    _ = write!(out, "\\u{unit:04x}");
                }
            }
            Ok(plain) => out.push(plain), // also 127, as Python does
        }
    }
    out.push('"');
}

struct Reader<'a> {
    bytes: &'a [u8],
    text: &'a str,
    at: usize,
}

const UNENDED: &str = "a text without an end";

impl Reader<'_> {
    fn next(&self) -> Option<u8> {
        self.bytes.get(self.at).copied()
    }

    fn blank(&mut self) {
        while matches!(self.next(), Some(b' ' | b'\t' | b'\n' | b'\r')) {
            self.at += 1;
        }
    }

    /// Goes on past these words when they stand here.
    fn took(&mut self, words: &str) -> bool {
        let here = self.bytes.get(self.at..).is_some_and(|rest| rest.starts_with(words.as_bytes()));
        if here {
            self.at += words.len();
        }
        here
    }

    fn value(&mut self, depth: usize) -> Result<Json, &'static str> {
        if depth > DEEPEST {
            return Err("nested too deeply");
        }
        match self.next() {
            Some(b'"') => {
                self.at += 1;
                Ok(self.string()?.map_or_else(Json::HalfLetter, Json::Text))
            }
            Some(b'[') => self.list(depth),
            Some(b'{') => self.fields(depth),
            _ => {
                let words = [
                    ("null", Json::Null),
                    ("true", Json::Bool(true)),
                    ("false", Json::Bool(false)),
                    ("NaN", Json::Fraction(f64::NAN)),
                    ("Infinity", Json::Fraction(f64::INFINITY)),
                    ("-Infinity", Json::Fraction(f64::NEG_INFINITY)),
                ];
                match words.into_iter().find(|(word, _)| self.took(word)) {
                    Some((_, value)) => Ok(value),
                    None => self.number(),
                }
            }
        }
    }

    fn list(&mut self, depth: usize) -> Result<Json, &'static str> {
        self.at += 1;
        let mut found = Vec::new();
        self.blank();
        if self.took("]") {
            return Ok(Json::List(found));
        }
        loop {
            self.blank();
            found.push(self.value(depth + 1)?);
            self.blank();
            if self.took("]") {
                return Ok(Json::List(found));
            }
            if !self.took(",") {
                return Err("a comma is missing in a list");
            }
        }
    }

    fn fields(&mut self, depth: usize) -> Result<Json, &'static str> {
        self.at += 1;
        let mut found = Vec::new();
        self.blank();
        if self.took("}") {
            return Ok(Json::Object(Object::new()));
        }
        loop {
            self.blank();
            if !self.took("\"") {
                return Err("a field's name is missing");
            }
            let name = self.string()?;
            self.blank();
            if !self.took(":") {
                return Err("a colon is missing");
            }
            self.blank();
            let value = self.value(depth + 1)?;
            found.push(match name {
                Ok(name) => (name, value),
                // Nothing of LeafPeek has such a name, so its field is refused wherever fields are looked at. That it cannot be sent on, its value says.
                Err(letters) => (letters.iter().map(|&letter| char::from_u32(letter).unwrap_or('\u{fffd}')).collect(), Json::HalfLetter(letters)),
            });
            self.blank();
            if self.took("}") {
                break;
            }
            if !self.took(",") {
                return Err("a comma is missing in an object");
            }
        }
        Ok(Json::Object(once(found)))
    }

    /// The rest of a text whose first quote was read; or, when it has half a letter, the numbers of its letters.
    fn string(&mut self) -> Result<Result<String, Vec<u32>>, &'static str> {
        let mut found = String::new();
        let mut halves: Vec<(usize, u32)> = Vec::new(); // where half a letter stands, by the bytes before it
        loop {
            let start = self.at;
            while self.next().is_some_and(|byte| byte != b'"' && byte != b'\\' && byte >= 0x20) {
                self.at += 1;
            }
            found.push_str(self.text.get(start..self.at).unwrap_or_default());
            match self.next() {
                Some(b'"') => {
                    self.at += 1;
                    return Ok(if halves.is_empty() { Ok(found) } else { Err(with_halves(&found, &halves)) });
                }
                Some(b'\\') => self.at += 1,
                _ => return Err(UNENDED),
            }
            let mark = self.next().ok_or(UNENDED)?;
            self.at += 1;
            let letter = match mark {
                b'"' | b'\\' | b'/' => char::from(mark),
                b'b' => '\u{8}',
                b'f' => '\u{c}',
                b'n' => '\n',
                b'r' => '\r',
                b't' => '\t',
                b'u' => {
                    let code = self.code()?;
                    match char::from_u32(code) {
                        Some(letter) => letter,
                        None => {
                            halves.push((found.len(), code));
                            continue;
                        }
                    }
                }
                _ => return Err("an unknown sign after a backslash"),
            };
            found.push(letter);
        }
    }

    /// The letter whose `\u` was read: from its four digits, and from the next four where two halves make one letter.
    fn code(&mut self) -> Result<u32, &'static str> {
        let first = self.four()?;
        let after = self.at;
        if (0xd800..0xdc00).contains(&first) && self.took("\\u") {
            let second = self.four()?;
            if (0xdc00..0xe000).contains(&second) {
                return Ok(0x10000 + ((first - 0xd800) << 10) + (second - 0xdc00));
            }
            self.at = after;
        }
        Ok(first)
    }

    fn four(&mut self) -> Result<u32, &'static str> {
        let digits = self.text.get(self.at..self.at + 4).filter(|digits| digits.bytes().all(|digit| digit.is_ascii_hexdigit()));
        let found = digits.and_then(|digits| u32::from_str_radix(digits, 16).ok()).ok_or("four digits are missing after \\u")?;
        self.at += 4;
        Ok(found)
    }

    fn digits(&mut self) -> usize {
        let start = self.at;
        while self.next().is_some_and(|byte| byte.is_ascii_digit()) {
            self.at += 1;
        }
        self.at - start
    }

    fn number(&mut self) -> Result<Json, &'static str> {
        let start = self.at;
        self.took("-");
        if !self.took("0") && self.digits() == 0 {
            return Err("a value is missing");
        }
        let mut whole = true;
        let end = self.at;
        if self.took(".") {
            if self.digits() > 0 { whole = false } else { self.at = end }
        }
        let end = self.at;
        if self.took("e") || self.took("E") {
            _ = self.took("+") || self.took("-");
            if self.digits() > 0 { whole = false } else { self.at = end }
        }
        let digits = self.text.get(start..self.at).unwrap_or_default();
        if !whole {
            return digits.parse().map(Json::Fraction).map_err(|_| "a number that cannot be read");
        }
        if digits.trim_start_matches('-').len() > 4300 {
            return Err("a whole number with too many digits"); // Python's own limit
        }
        Ok(digits.parse().map_or_else(|_| Json::Huge(digits.to_owned()), Json::Whole))
    }
}

/// The numbers of a text's letters, with the halves at their places.
fn with_halves(text: &str, halves: &[(usize, u32)]) -> Vec<u32> {
    let mut halves = halves.iter().peekable();
    let mut found = Vec::new();
    for (at, letter) in text.char_indices() {
        while let Some((_, half)) = halves.next_if(|(before, _)| *before <= at) {
            found.push(*half);
        }
        found.push(u32::from(letter));
    }
    found.extend(halves.map(|(_, half)| *half));
    found
}

/// An object of these fields. Of two with one name the last value counts, at the place of the first, as in Python.
fn once(fields: Vec<(String, Json)>) -> Object {
    if fields.len() < 16 {
        return fields.into_iter().collect();
    }
    let mut places = std::collections::HashMap::new();
    let mut found: Vec<(String, Json)> = Vec::with_capacity(fields.len());
    for (name, value) in fields {
        match places.get(&name).and_then(|&at: &usize| found.get_mut(at)) {
            Some(old) => old.1 = value,
            None => {
                places.insert(name.clone(), found.len());
                found.push((name, value));
            }
        }
    }
    Object(found)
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
