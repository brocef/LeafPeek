//! What Python says of a letter, and texts taken by letters. The tables are Python's own (`tools/unicode_tables.py`), since Rust's follow another
//! version of Unicode.

use crate::unicode::{ALPHANUMERIC, APART, CLASSES, DIGITS, FOLDED, HIDDEN, TOGETHER, UNKNOWN};

fn within(ranges: &[(u32, u32)], letter: char) -> bool {
    let code = u32::from(letter);
    let after = ranges.partition_point(|&(first, _)| first <= code);
    after > 0 && ranges.get(after - 1).is_some_and(|&(_, last)| code <= last)
}

fn found<T: Copy>(table: &[(char, T)], letter: char) -> Option<T> {
    table.binary_search_by_key(&letter, |&(one, _)| one).ok().and_then(|at| table.get(at)).map(|&(_, value)| value)
}

/// `str.isprintable`: whether it has a picture of its own.
pub fn is_shown(letter: char) -> bool {
    !within(HIDDEN, letter)
}

/// `str.isalnum`.
pub fn is_alphanumeric(letter: char) -> bool {
    if letter.is_ascii() { letter.is_ascii_alphanumeric() } else { within(ALPHANUMERIC, letter) }
}

/// `str.isdecimal`: a digit of any script.
pub fn is_digit(letter: char) -> bool {
    if letter.is_ascii() { letter.is_ascii_digit() } else { within(DIGITS, letter) }
}

/// Which digit it is, 0 to 9, in any script. The scripts have their ten side by side.
pub fn digit(letter: char) -> Option<u32> {
    let code = u32::from(letter);
    let after = DIGITS.partition_point(|&(first, _)| first <= code);
    let (first, last) = *DIGITS.get(after.checked_sub(1)?)?;
    (code <= last).then_some((code - first) % 10)
}

/// `str.isspace`: Rust leaves out four old signs that divide records.
pub fn is_space(letter: char) -> bool {
    letter.is_whitespace() || matches!(letter, '\u{1c}'..='\u{1f}')
}

/// The one small letter of a large one, as Python's patterns compare letters.
pub fn lower(letter: char) -> char {
    if letter.is_ascii() || within(UNKNOWN, letter) { letter.to_ascii_lowercase() } else { letter.to_lowercase().next().unwrap_or(letter) }
}

/// `str.casefold`: the form in which texts are compared without regard to capitals.
pub fn case_folded(text: &str) -> String {
    let mut to = String::with_capacity(text.len());
    for letter in text.chars() {
        match found(FOLDED, letter) {
            Some(folded) => to.push_str(folded),
            None if within(UNKNOWN, letter) => to.push(letter),
            None => to.extend(letter.to_lowercase()),
        }
    }
    to
}

/// As `text.split()`.
pub fn words(text: &str) -> impl Iterator<Item = &str> {
    text.split(is_space).filter(|word| !word.is_empty())
}

/// `text.splitlines()`: Python ends a line at more signs than a file does, such as U+2028.
pub fn lines(text: &str) -> Vec<&str> {
    let ends = ['\n', '\r', '\u{b}', '\u{c}', '\u{1c}', '\u{1d}', '\u{1e}', '\u{85}', '\u{2028}', '\u{2029}'];
    let (mut found, mut rest) = (Vec::new(), text);
    while let Some(end) = rest.find(ends) {
        let (line, after) = rest.split_at(end);
        found.push(line);
        rest = after.strip_prefix("\r\n").or_else(|| after.strip_prefix(ends)).unwrap_or_default();
    }
    if !rest.is_empty() {
        found.push(rest);
    }
    found
}

/// `len`: how many letters a text has.
pub fn count(text: &str) -> usize {
    text.chars().count()
}

/// The text's first letters, so many, and the rest.
pub fn split_at(text: &str, letters: usize) -> (&str, &str) {
    text.split_at(text.char_indices().nth(letters).map_or(text.len(), |(at, _)| at))
}

/// As `text[:letters]`.
pub fn start(text: &str, letters: usize) -> &str {
    split_at(text, letters).0
}

fn class(letter: char) -> u8 {
    if letter.is_ascii() { 0 } else { found(CLASSES, letter).unwrap_or(0) }
}

/// Korean syllables are counted through: 19 beginnings, 21 vowels, and 27 ends or none.
const SYLLABLES: u32 = 0xac00;
const BEGINNINGS: u32 = 0x1100;
const VOWELS: u32 = 0x1161;
const ENDS: u32 = 0x11a7;

/// The text with its accents apart from their letters (`unicodedata.normalize("NFD", …)`).
pub fn apart(text: &str) -> String {
    let mut parts: Vec<char> = Vec::with_capacity(text.len());
    for letter in text.chars() {
        match u32::from(letter).checked_sub(SYLLABLES).filter(|&number| number < 19 * 21 * 28) {
            Some(number) => {
                let end = Some(number % 28).filter(|&end| end > 0).map(|end| ENDS + end);
                parts.extend([Some(BEGINNINGS + number / 588), Some(VOWELS + number % 588 / 28), end].into_iter().flatten().filter_map(char::from_u32));
            }
            None if letter.is_ascii() => parts.push(letter),
            None => match found(APART, letter) {
                Some(its) => parts.extend(its.chars()),
                None => parts.push(letter),
            },
        }
    }
    // The marks after a letter in the order of their places; those of one place stay in theirs.
    for marks in parts.split_mut(|&letter| class(letter) == 0) {
        marks.sort_by_key(|&mark| class(mark));
    }
    parts.into_iter().collect()
}

/// The text with each accent in one letter with what it stands on, where there is such a letter (`unicodedata.normalize("NFC", …)`).
pub fn together(text: &str) -> String {
    let mut to: Vec<char> = Vec::with_capacity(text.len());
    let mut base: Option<usize> = None; // the last letter that is no mark
    let mut last = 0; // the place of the mark written last since then; 0 when there is none
    for letter in apart(text).chars() {
        let place = class(letter);
        let follows = base.is_some_and(|at| at + 1 == to.len());
        // A mark of the same or a later place between the two keeps them apart.
        if follows || last != 0 && last < place {
            let one = base.and_then(|at| to.get_mut(at)).and_then(|base| Some((joined(*base, letter)?, base)));
            if let Some((one, base)) = one {
                *base = one;
                continue;
            }
        }
        if place == 0 {
            base = Some(to.len());
        }
        last = place;
        to.push(letter);
    }
    to.into_iter().collect()
}

fn joined(one: char, other: char) -> Option<char> {
    let (first, second) = (u32::from(one), u32::from(other));
    if let (Some(beginning @ 0..19), Some(vowel @ 0..21)) = (first.checked_sub(BEGINNINGS), second.checked_sub(VOWELS)) {
        return char::from_u32(SYLLABLES + (beginning * 21 + vowel) * 28);
    }
    if let (Some(number @ 0..11172), Some(end @ 1..28)) = (first.checked_sub(SYLLABLES), second.checked_sub(ENDS))
        && number % 28 == 0
    {
        return char::from_u32(first + end);
    }
    let at = TOGETHER.binary_search_by_key(&(one, other), |&(a, b, _)| (a, b)).ok()?;
    TOGETHER.get(at).map(|&(_, _, both)| both)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn texts_are_taken_by_letters() {
        assert_eq!(split_at("é▾a", 2), ("é▾", "a"));
        assert_eq!(start("ab", 5), "ab");
        assert_eq!(words(" a\u{1c}b  c ").collect::<Vec<_>>(), ["a", "b", "c"]);
    }

    #[test]
    fn accents_come_apart_and_together() {
        for (one, two) in [("é", "e\u{301}"), ("ệ", "e\u{323}\u{302}"), ("한국", "\u{1112}\u{1161}\u{11ab}\u{1100}\u{116e}\u{11a8}")] {
            assert_eq!((apart(one).as_str(), together(two).as_str()), (two, one));
        }
        assert_eq!(together("e\u{302}\u{323}"), "ệ"); // the marks in another order
        assert_eq!(together("e\u{300}\u{301}"), "è\u{301}");
        assert_eq!(apart("\u{212b}"), "A\u{30a}"); // the sign for the unit, which never comes back
        assert_eq!(together("\u{212b}"), "\u{c5}");
    }

    #[test]
    fn letters_are_told_as_python_tells_them() {
        assert!(is_shown('\u{301}') && is_shown('é') && !is_shown('\u{200b}') && !is_shown('\u{a0}') && is_shown(' '));
        assert!(is_digit('٣') && is_alphanumeric('²') && !is_alphanumeric('_') && !is_alphanumeric('\u{301}'));
        assert_eq!((lower('İ'), case_folded("Straße Σς").as_str()), ('i', "strasse σσ"));
    }
}
