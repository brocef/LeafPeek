//! The ways in which a part of a path can be written, and the letters that codes stand for.

use python::json::{code, quoted, repr_text};
use python::pattern::{Match, Pattern};
use python::{apart, is_shown, together};

use super::patterns::{MAC_LONGEST, SLASHES_LONGEST};
use super::{Decoded, Letters, slice};

/// Stands for a byte that is no letter: Python has half letters for that, which Rust's texts cannot hold. No text has this one, and no pattern knows it.
const NO_LETTER: char = '\u{fdd0}';

/// As `re.escape`: the text as a pattern that finds it.
pub(super) fn escaped(text: &str) -> String {
    let mut found = String::new();
    for letter in text.chars() {
        if "()[]{}?*+-|^$\\.&~# \t\n\r\u{b}\u{c}".contains(letter) {
            found.push('\\');
        }
        found.push(letter);
    }
    found
}

/// A pattern for one part of a path in the ways in which it can be written: as it is, with its accents apart or together (a Mac gives either), and as Python,
/// JSON and an address escape it. How many backslashes stand before a quote or an escaped letter depends on how many times the text round it was quoted.
/// Follows `_written`.
pub(super) fn way_patterns(part: &str, escaped_signs: &Pattern) -> String {
    let mut ways: Vec<String> = Vec::new();
    for form in [part.to_string(), together(part), apart(part)] {
        for way in [
            form.clone(),
            inner(repr_text(&form)),
            inner(ascii(&form)),
            inner(quoted(&form, true)),
            inner(quoted(&form, false)),
            of_bytes(&form),
            address(&form, "/"),
            address(&form, " ").replace(' ', "+"),
        ] {
            let letters: Vec<char> = escaped(&way).chars().collect();
            let any_number = escaped_signs.replace(&letters, |found| match found.group(1) {
                Some(quote) => r"\\{0,7}".chars().chain(slice(&letters, quote).iter().copied()).collect(),
                None => r"\\{1,8}".chars().collect(),
            });
            let any_number = any_number.into_iter().collect();
            if !ways.contains(&any_number) {
                ways.push(any_number);
            }
        }
    }
    format!("(?:{})", ways.join("|"))
}

/// Without the quotes round it.
fn inner(quoted: String) -> String {
    let mut letters = quoted.chars();
    letters.next();
    letters.next_back();
    letters.collect()
}

/// As Python's `ascii`: `repr` with every letter beyond ASCII as its code.
fn ascii(text: &str) -> String {
    // What has no picture is a code already.
    repr_text(text).chars().map(|letter| if letter.is_ascii() || !is_shown(letter) { letter.to_string() } else { code(letter) }).collect()
}

/// As Python's `repr` writes the text's bytes, without the quotes.
fn of_bytes(text: &str) -> String {
    let quote = if text.contains('\'') && !text.contains('"') { '"' } else { '\'' };
    let mut found = String::new();
    for byte in text.bytes() {
        match byte {
            b'\\' => found.push_str("\\\\"),
            b'\n' => found.push_str("\\n"),
            b'\r' => found.push_str("\\r"),
            b'\t' => found.push_str("\\t"),
            _ if char::from(byte) == quote => found.extend(['\\', quote]),
            b' '..=b'~' => found.push(char::from(byte)),
            _ => found.push_str(&format!("\\x{byte:02x}")),
        }
    }
    found
}

/// As Python's `urllib.parse.quote`, with the signs that stay as they are.
fn address(text: &str, stay: &str) -> String {
    let mut found = String::new();
    for byte in text.bytes() {
        let letter = char::from(byte);
        if letter.is_ascii_alphanumeric() || "_.-~".contains(letter) || stay.contains(letter) {
            found.push(letter);
        } else {
            found.push_str(&format!("%{byte:02X}"));
        }
    }
    found
}

/// At most how many letters a folder takes in a text: 3 for a plain letter (`%61`), and for each byte of any other 20: `\xe9` with 8 backslashes, or with 2 that an
/// address wrote in code three times over (`%25255C%25255Cxe9`).
pub(super) fn longest(parts: &[String]) -> usize {
    let bytes = |text: String| text.bytes().map(|byte| if byte.is_ascii_alphanumeric() { 3 } else { 20 }).sum::<usize>();
    MAC_LONGEST + parts.iter().map(|part| SLASHES_LONGEST + bytes(together(part)).max(bytes(apart(part)))).sum::<usize>()
}

/// The letters of bytes, each with how much of the text its codes took. A byte that is no UTF-8 is a letter of its own with `latin` (`\xe9`, as Python writes one),
/// and else no letter of any word. Follows `_letters`.
fn letters_of(codes: &[(u8, usize)], latin: bool) -> Vec<Decoded> {
    let bytes: Vec<u8> = codes.iter().map(|&(byte, _)| byte).collect();
    let mut lengths = codes.iter().map(|&(_, length)| length);
    let mut found = Vec::new();
    for chunk in bytes.utf8_chunks() {
        found.extend(chunk.valid().chars().map(|letter| (letter, lengths.by_ref().take(letter.len_utf8()).sum())));
        found.extend(chunk.invalid().iter().zip(lengths.by_ref()).map(|(&byte, length)| (if latin { char::from(byte) } else { NO_LETTER }, length)));
    }
    found
}

fn hex(letters: &Letters) -> Option<u32> {
    u32::from_str_radix(&letters.iter().collect::<String>(), 16).ok()
}

/// The letters of codes as an address has them: `%C3%A9`, `%25C3%25A9`. Each code begins with a `%` that is not the end of one written twice.
pub(super) fn letters_of_address(codes: &Letters) -> Vec<Decoded> {
    let mut found = Vec::new();
    let mut rest = codes;
    while !rest.is_empty() {
        // `%`, up to two times 25, and two digits: as many 25 as leave two digits after them.
        let twice = [2, 1].into_iter().find(|&times| {
            let end = 1 + 2 * times;
            slice(rest, 1..end) == ['2', '5'].repeat(times) && rest.get(end..end + 2).is_some_and(|two| two.iter().all(char::is_ascii_hexdigit))
        });
        let start = 1 + 2 * twice.unwrap_or(0);
        let Some(byte) = rest.get(start..start + 2).and_then(hex).and_then(|byte| u8::try_from(byte).ok()) else { break };
        found.push((byte, start + 2));
        rest = slice(rest, start + 2..rest.len());
    }
    letters_of(&found, false)
}

/// The letters of a code as JSON and Python write it: bytes (`\xc3\xa9`), `\u00e9`, two halves of a letter, `\U0001f600` or `\033`.
pub(super) fn letters_of_json(text: &Letters, found: &Match) -> Vec<Decoded> {
    let length = found.end() - found.start();
    let number = |name: &str| found.named(name).and_then(|place| hex(slice(text, place)));
    if let Some(bytes) = found.named("bytes") {
        let (mut codes, mut taken) = (Vec::new(), 0);
        let bytes = slice(text, bytes);
        while let Some(x) = slice(bytes, taken..bytes.len()).iter().position(|&letter| letter == 'x') {
            let byte = hex(slice(bytes, taken + x + 1..taken + x + 3)).and_then(|byte| u8::try_from(byte).ok()).unwrap_or(0);
            codes.push((byte, x + 3));
            taken += x + 3;
        }
        return letters_of(&codes, true);
    }
    let letter = if let (Some(high), Some(low)) = (number("high"), number("low")) {
        Some(0x10000 + ((high - 0xD800) << 10) + low - 0xDC00)
    } else if let Some(octal) = found.named("octal") {
        slice(text, octal).iter().try_fold(0, |sum, digit| Some(8 * sum + digit.to_digit(8)?))
    } else {
        number("short").or_else(|| number("long"))
    };
    vec![(letter.and_then(char::from_u32).unwrap_or(NO_LETTER), length)]
}
