//! Reads JSON as Python 3.14 does, down to its words for what is wrong: a program that drives LeafPeek gets them as the reason why its message was
//! refused. Follows `json.loads`, the functions of Python's `_json.c`, and its decoding of bytes.

use std::collections::HashMap;

use python::json::repr_text;

use crate::{Json, Object};

/// How deep lists and objects may stand in each other. Python's own limit depends on its version and its stack; nothing of LeafPeek comes near.
/// A worker of a page has less stack than a program: in Chromium and in Firefox, on a Mac, the program for web pages reads 896 of them in each way that a page can
/// send it something (27 December 2026, `release`).
const DEEPEST: usize = 900;
/// The most digits of a whole number that Python reads.
const MOST_DIGITS: usize = 4300;
/// From so many fields on, an object's names are looked up in a table, so that a message made of names alone does not take minutes.
const MANY: usize = 16;

/// Reads a text. `strict` refuses NaN, Infinity and a number too large for a fraction of 64 bits, as `leafpeek/host/process.py` does with
/// `_refuse_constant` and `_finite`.
pub fn read_text(text: &str, strict: bool) -> Result<Json, String> {
    let letters: Vec<u32> = text.chars().map(u32::from).collect();
    if letters.first() == Some(&0xfeff) {
        return Err(at("Unexpected UTF-8 BOM (decode using utf-8-sig)", &letters, 0));
    }
    read(&letters, strict)
}

/// Reads what came as bytes, in UTF-8, UTF-16 or UTF-32.
pub fn read_bytes(content: &[u8], strict: bool) -> Result<Json, String> {
    read(&decoded(content)?, strict)
}

fn read(letters: &[u32], strict: bool) -> Result<Json, String> {
    let reader = Reader { letters, strict };
    let (found, end) = reader.value(reader.past_space(0), 0)?;
    let end = reader.past_space(end);
    if end == letters.len() { Ok(found) } else { Err(at("Extra data", letters, end)) }
}

/// The message for a place in the text. Follows `json.JSONDecodeError`.
fn at(what: &str, letters: &[u32], place: usize) -> String {
    let before = letters.get(..place).unwrap_or(letters);
    let line = before.iter().filter(|&&letter| letter == 0x0a).count() + 1;
    let column = before.iter().rev().take_while(|&&letter| letter != 0x0a).count() + 1 + place.saturating_sub(letters.len());
    format!("{what}: line {line} column {column} (char {place})")
}

struct Reader<'a> {
    letters: &'a [u32],
    strict: bool,
}

/// What was read, and the place behind it.
type Found<T> = Result<(T, usize), String>;

impl Reader<'_> {
    fn at(&self, place: usize) -> Option<char> {
        self.letters.get(place).copied().and_then(char::from_u32)
    }

    fn fail<T>(&self, what: &str, place: usize) -> Result<T, String> {
        Err(at(what, self.letters, place))
    }

    fn past_space(&self, mut place: usize) -> usize {
        while matches!(self.at(place), Some(' ' | '\t' | '\n' | '\r')) {
            place += 1;
        }
        place
    }

    fn says(&self, place: usize, word: &str) -> bool {
        word.chars().zip(place..).all(|(letter, place)| self.at(place) == Some(letter))
    }

    fn value(&self, place: usize, depth: usize) -> Found<Json> {
        if depth > DEEPEST {
            return Err("the JSON is nested too deeply".to_owned());
        }
        match self.at(place) {
            Some('"') => {
                let (letters, end) = self.quoted(place)?;
                let whole: Option<String> = letters.iter().map(|&letter| char::from_u32(letter)).collect();
                Ok((whole.map_or(Json::HalfLetter(letters), Json::Text), end))
            }
            Some('{') => self.object(place + 1, depth),
            Some('[') => self.list(place + 1, depth),
            Some('n') if self.says(place, "null") => Ok((Json::Null, place + 4)),
            Some('t') if self.says(place, "true") => Ok((Json::Bool(true), place + 4)),
            Some('f') if self.says(place, "false") => Ok((Json::Bool(false), place + 5)),
            Some('N') if self.says(place, "NaN") => self.constant("NaN", f64::NAN, place),
            Some('I') if self.says(place, "Infinity") => self.constant("Infinity", f64::INFINITY, place),
            Some('-') if self.says(place, "-Infinity") => self.constant("-Infinity", f64::NEG_INFINITY, place),
            _ => self.number(place),
        }
    }

    fn constant(&self, name: &str, value: f64, place: usize) -> Found<Json> {
        if self.strict { Err(format!("{name} is not allowed in JSON")) } else { Ok((Json::Fraction(value), place + name.len())) }
    }

    fn past_digits(&self, mut place: usize) -> usize {
        while matches!(self.at(place), Some('0'..='9')) {
            place += 1;
        }
        place
    }

    fn number(&self, start: usize) -> Found<Json> {
        let first = start + usize::from(self.at(start) == Some('-'));
        let whole = match self.at(first) {
            Some('0') => first + 1,
            Some('1'..='9') => self.past_digits(first),
            _ => return self.fail("Expecting value", start),
        };
        let mut end = whole;
        if self.at(end) == Some('.') && self.past_digits(end + 1) > end + 1 {
            end = self.past_digits(end + 1);
        }
        if matches!(self.at(end), Some('e' | 'E')) {
            let digits = end + 1 + usize::from(matches!(self.at(end + 1), Some('+' | '-')));
            if self.past_digits(digits) > digits {
                end = self.past_digits(digits);
            }
        }
        let written: String = self.letters.get(start..end).unwrap_or_default().iter().filter_map(|&letter| char::from_u32(letter)).collect();
        if end > whole {
            let value: f64 = written.parse().map_err(|_| format!("could not convert string to float: {}", repr_text(&written)))?;
            if self.strict && !value.is_finite() {
                return Err(format!("{written} is too large a number"));
            }
            return Ok((Json::Fraction(value), end));
        }
        let digits = whole - first;
        if digits > MOST_DIGITS {
            return Err(format!(
                "Exceeds the limit ({MOST_DIGITS} digits) for integer string conversion: value has {digits} digits; use sys.set_int_max_str_digits() to increase the limit"
            ));
        }
        Ok((written.parse().map_or(Json::Huge(written), Json::Whole), end))
    }

    /// The letters of the text that begins with the quote at `begin`. Follows `scanstring_unicode`.
    fn quoted(&self, begin: usize) -> Found<Vec<u32>> {
        let (mut found, mut place) = (Vec::new(), begin + 1);
        loop {
            let Some(&letter) = self.letters.get(place) else { return self.fail("Unterminated string starting at", begin) };
            place += 1;
            match letter {
                0x22 => return Ok((found, place)),
                0..=0x1f => return self.fail("Invalid control character at", place - 1),
                0x5c => {}
                _ => {
                    found.push(letter);
                    continue;
                }
            }
            let Some(&mark) = self.letters.get(place) else { return self.fail("Unterminated string starting at", begin) };
            place += 1;
            found.push(match char::from_u32(mark) {
                Some('"' | '\\' | '/') => mark,
                Some('b') => 0x08,
                Some('f') => 0x0c,
                Some('n') => 0x0a,
                Some('r') => 0x0d,
                Some('t') => 0x09,
                Some('u') => {
                    let first = self.four(place)?;
                    place += 4;
                    // The second half of a letter must follow at once
                    let second = if (0xd800..0xdc00).contains(&first) && self.says(place, "\\u") { self.four(place + 2)? } else { 0 };
                    if (0xdc00..0xe000).contains(&second) {
                        place += 6;
                        0x1_0000 + ((first - 0xd800) << 10) + (second - 0xdc00)
                    } else {
                        first
                    }
                }
                _ => return self.fail("Invalid \\escape", place - 2),
            });
        }
    }

    /// The number that four letters stand for, the first at `place`.
    fn four(&self, place: usize) -> Result<u32, String> {
        let digits = (place..place + 4).map(|place| self.at(place)?.to_digit(16)).collect::<Option<Vec<_>>>();
        match digits {
            Some(digits) => Ok(digits.into_iter().fold(0, |found, digit| found * 16 + digit)),
            None => self.fail("Invalid \\uXXXX escape", place - 1),
        }
    }

    fn object(&self, place: usize, depth: usize) -> Found<Json> {
        let (mut found, mut place) = (Vec::<(String, Json)>::new(), self.past_space(place));
        let mut places: HashMap<String, usize> = HashMap::new();
        let mut halves: Vec<usize> = Vec::new(); // the fields whose name has half a letter
        if self.at(place) == Some('}') {
            return Ok((Json::Object(Object::new()), place + 1));
        }
        loop {
            if self.at(place) != Some('"') {
                return self.fail("Expecting property name enclosed in double quotes", place);
            }
            let (letters, end) = self.quoted(place)?;
            let half = letters.iter().any(|&letter| char::from_u32(letter).is_none());
            let name: String = letters.iter().map(|&letter| char::from_u32(letter).unwrap_or(char::REPLACEMENT_CHARACTER)).collect();
            place = self.past_space(end);
            if self.at(place) != Some(':') {
                return self.fail("Expecting ':' delimiter", place);
            }
            let (value, end) = self.value(self.past_space(place + 1), depth + 1)?;
            // Nothing of LeafPeek has a name with half a letter, so its field is refused wherever fields are looked at. That it cannot be sent on, its value says
            let value = if half { Json::HalfLetter(letters) } else { value };
            if found.len() == MANY {
                places = found.iter().enumerate().map(|(number, (name, _))| (name.clone(), number)).collect();
            }
            // Of two with one name the last value counts, at the place of the first
            let before = if found.len() < MANY { found.iter().position(|(own, _)| *own == name) } else { places.get(&name).copied() };
            if half {
                halves.push(before.unwrap_or(found.len()));
            }
            match before.and_then(|number| found.get_mut(number)) {
                // With U+FFFD for the half letter two different names can look alike. The field then stays one that cannot be sent on, as Python refuses both
                Some(_) if !half && before.is_some_and(|number| halves.contains(&number)) => {}
                Some(entry) => entry.1 = value,
                None => {
                    if found.len() >= MANY {
                        places.insert(name.clone(), found.len());
                    }
                    found.push((name, value));
                }
            }
            match self.next(end, '}', "object")? {
                (true, end) => return Ok((Json::Object(Object(found)), end)),
                (false, next) => place = next,
            }
        }
    }

    fn list(&self, place: usize, depth: usize) -> Found<Json> {
        let (mut found, mut place) = (Vec::new(), self.past_space(place));
        if self.at(place) == Some(']') {
            return Ok((Json::List(found), place + 1));
        }
        loop {
            let (value, end) = self.value(place, depth + 1)?;
            let (over, next) = self.next(end, ']', "array")?;
            if over && found.is_empty() {
                found.reserve_exact(1); // or it makes room for four, and lists of one that stand deep in each other take more than twice the memory, and the time to get it
            }
            found.push(value);
            if over {
                return Ok((Json::List(found), next));
            }
            place = next;
        }
    }

    /// Behind an entry of a list or an object: whether it is over, and where to go on.
    fn next(&self, place: usize, close: char, of: &str) -> Found<bool> {
        let comma = self.past_space(place);
        if self.at(comma) == Some(close) {
            return Ok((true, comma + 1));
        }
        if self.at(comma) != Some(',') {
            return self.fail("Expecting ',' delimiter", comma);
        }
        let next = self.past_space(comma + 1);
        if self.at(next) == Some(close) {
            return self.fail(&format!("Illegal trailing comma before end of {of}"), comma);
        }
        Ok((false, next))
    }
}

/// The letters of bytes, told apart as `json.detect_encoding` does. Half letters are taken.
fn decoded(content: &[u8]) -> Result<Vec<u32>, String> {
    match content {
        [0, 0, 0xfe, 0xff, rest @ ..] => decoded_wide(rest, "utf-32-be", 4, false, 4),
        [0xff, 0xfe, 0, 0, rest @ ..] => decoded_wide(rest, "utf-32-le", 4, true, 4),
        [0xfe, 0xff, rest @ ..] => decoded_wide(rest, "utf-16-be", 2, false, 2),
        [0xff, 0xfe, rest @ ..] => decoded_wide(rest, "utf-16-le", 2, true, 2),
        [0xef, 0xbb, 0xbf, rest @ ..] => decoded_utf8(rest),
        [0, 0, _, _, ..] => decoded_wide(content, "utf-32-be", 4, false, 0),
        [0, _, _, _, ..] | [0, _] => decoded_wide(content, "utf-16-be", 2, false, 0),
        [_, 0, 0, 0, ..] => decoded_wide(content, "utf-32-le", 4, true, 0),
        [_, 0, _, _, ..] | [_, 0] => decoded_wide(content, "utf-16-le", 2, true, 0),
        _ => decoded_utf8(content),
    }
}

/// `skipped` bytes stood before the content, a mark that says how it is written.
fn decoded_wide(content: &[u8], name: &str, width: usize, little: bool, skipped: usize) -> Result<Vec<u32>, String> {
    let mut found: Vec<u32> = Vec::with_capacity(content.len() / width);
    for (number, bytes) in content.chunks(width).enumerate() {
        let place = skipped + number * width;
        let fail = |why| match bytes {
            [first] => Err(format!("'{name}' codec can't decode byte 0x{first:02x} in position {place}: {why}")),
            _ => Err(format!("'{name}' codec can't decode bytes in position {place}-{}: {why}", place + bytes.len() - 1)),
        };
        if bytes.len() < width {
            return fail("truncated data");
        }
        let add = |found: u32, &byte: &u8| found << 8 | u32::from(byte);
        let unit = if little { bytes.iter().rev().fold(0, add) } else { bytes.iter().fold(0, add) };
        if unit > 0x10_ffff {
            return fail("code point not in range(0x110000)");
        }
        match found.last() {
            Some(&first) if width == 2 && (0xd800..0xdc00).contains(&first) && (0xdc00..0xe000).contains(&unit) => {
                found.pop();
                found.push(0x1_0000 + ((first - 0xd800) << 10) + (unit - 0xdc00));
            }
            _ => found.push(unit),
        }
    }
    Ok(found)
}

/// UTF-8 with half letters, as Python's `surrogatepass` takes them, and its words for bytes that are none.
fn decoded_utf8(content: &[u8]) -> Result<Vec<u32>, String> {
    let (mut found, mut place) = (Vec::with_capacity(content.len()), 0);
    while let Some(&first) = content.get(place) {
        let (length, lead) = match first {
            0..=0x7f => (1, u32::from(first)),
            0xc2..=0xdf => (2, u32::from(first & 0x1f)),
            0xe0..=0xef => (3, u32::from(first & 0x0f)),
            0xf0..=0xf4 => (4, u32::from(first & 0x07)),
            _ => return Err(format!("'utf-8' codec can't decode byte 0x{first:02x} in position {place}: invalid start byte")),
        };
        let mut letter = lead;
        for step in 1..length {
            let fits = match (step, first) {
                (1, 0xe0) => 0xa0..=0xbf,
                (1, 0xf0) => 0x90..=0xbf,
                (1, 0xf4) => 0x80..=0x8f,
                _ => 0x80..=0xbf,
            };
            match content.get(place + step) {
                Some(byte) if fits.contains(byte) => letter = letter << 6 | u32::from(byte & 0x3f),
                next => {
                    let why = if next.is_none() { "unexpected end of data" } else { "invalid continuation byte" };
                    return Err(if step == 1 {
                        format!("'utf-8' codec can't decode byte 0x{first:02x} in position {place}: {why}")
                    } else {
                        format!("'utf-8' codec can't decode bytes in position {place}-{}: {why}", place + step - 1)
                    });
                }
            }
        }
        found.push(letter);
        place += length;
    }
    Ok(found)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The room that each list has, from the outermost in, going by the first value of each.
    fn rooms(text: &str) -> Result<Vec<usize>, String> {
        let (read, mut rooms) = (read_text(text, true)?, Vec::new());
        let mut one = &read;
        while let Json::List(values) = one {
            rooms.push(values.capacity());
            let Some(first) = values.first() else { break };
            one = first;
        }
        Ok(rooms)
    }

    /// A message may hold lists 800 deep in each other, and room for four in each of them is more than twice the memory.
    #[test]
    fn a_list_of_one_has_room_for_one_and_a_longer_one_grows_as_any_list_does() {
        assert_eq!(rooms("[[[1]]]"), Ok(vec![1, 1, 1]));
        assert_eq!(rooms("[ [ ] ]"), Ok(vec![1, 0]));
        let mut pushed = Vec::new();
        for value in [Json::Null, Json::Null] {
            pushed.push(value);
        }
        assert_eq!(rooms("[[1, 2], 3]"), Ok(vec![pushed.capacity(); 2]));
    }
}
