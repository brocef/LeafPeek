//! What a text without quotes means: a number, a date, true, nothing, or a text. Follows `yaml/resolver.py`, and the parts of `constructor.py` that make
//! the values.

use python::json::repr_text;

use crate::data::{Date, DateTime, Item, MOST_DIGITS, Whole};
use crate::error::Error;

type Done<T> = Result<T, Error>;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Tag {
    Text,
    Null,
    Bool,
    Whole,
    Float,
    Time,
    Merge,
    Value,
}

/// `Resolver.resolve` for a text without quotes, by YAML 1.1's rules as PyYAML has them.
pub fn tag(text: &str) -> Tag {
    match text {
        "" | "~" | "null" | "Null" | "NULL" => Tag::Null,
        "yes" | "Yes" | "YES" | "no" | "No" | "NO" | "true" | "True" | "TRUE" | "false" | "False" | "FALSE" | "on" | "On" | "ON" | "off" | "Off" | "OFF" => Tag::Bool,
        "<<" => Tag::Merge,
        "=" => Tag::Value,
        _ if is_float(text) => Tag::Float,
        _ if is_whole(text) => Tag::Whole,
        _ if parts_of_time(text).is_some_and(|(_, clock)| clock.is_some() || text.len() == 10) => Tag::Time,
        _ => Tag::Text,
    }
}

/// The value of a text that is of this kind; or the tag for which PyYAML has no value.
pub fn scalar(text: &str, tag: Tag) -> Done<Result<Item, &'static str>> {
    Ok(Ok(match tag {
        Tag::Text => Item::Text(text.to_string()),
        Tag::Null => Item::Null,
        Tag::Bool => Item::Bool(matches!(text.to_ascii_lowercase().as_str(), "yes" | "true" | "on")),
        Tag::Whole => Item::Whole(whole(&text.replace('_', ""))?),
        Tag::Float => Item::Float(fraction(&text.replace('_', "").to_ascii_lowercase())?),
        Tag::Time => time(text)?,
        Tag::Merge => return Ok(Err("tag:yaml.org,2002:merge")),
        Tag::Value => return Ok(Err("tag:yaml.org,2002:value")),
    }))
}

/// Python refuses to read a longer number: `int` of so many digits.
pub fn too_many_digits(digits: usize) -> Done<()> {
    if digits <= MOST_DIGITS {
        return Ok(());
    }
    let text = "Exceeds the limit (4300 digits) for integer string conversion: value has";
    Err(Error::value(format!("{text} {digits} digits; use sys.set_int_max_str_digits() to increase the limit")))
}

/// The value of a text whose kind a word such as `!!int` names, so that it can be any text. A text for which Python stops with an error of its own
/// (`!!bool maybe`, `!!int ""`) is refused like the others.
pub fn named(text: &str, tag: Tag) -> Done<Item> {
    let bare = || text.replace('_', "");
    Ok(match tag {
        Tag::Null => Item::Null,
        Tag::Bool => match text.to_lowercase().as_str() {
            "yes" | "true" | "on" => Item::Bool(true),
            "no" | "false" | "off" => Item::Bool(false),
            _ => return Err(Error::value(format!("{} is neither true nor false", repr_text(text)))),
        },
        Tag::Whole | Tag::Float if unsigned(&bare()).is_empty() => return Err(Error::value(format!("{} is no number", repr_text(text)))),
        Tag::Whole => Item::Whole(whole(&bare())?),
        Tag::Float => Item::Float(fraction(&bare().to_lowercase())?),
        _ => Item::Text(text.to_string()),
    })
}

fn unsigned(text: &str) -> &str {
    text.strip_prefix(['-', '+']).unwrap_or(text)
}

fn all(text: &str, allowed: impl Fn(char) -> bool) -> bool {
    text.chars().all(allowed)
}

fn digit_or_line(letter: char) -> bool {
    letter.is_ascii_digit() || letter == '_'
}

/// The first part of a text such as `12:30:59`, whose later parts are below 60.
fn without_sixtieths(text: &str) -> Option<&str> {
    let (first, rest) = text.split_once(':')?;
    let sixtieth = |part: &str| matches!(part.as_bytes(), [b'0'..=b'9'] | [b'0'..=b'5', b'0'..=b'9']);
    rest.split(':').all(sixtieth).then_some(first)
}

fn is_float(text: &str) -> bool {
    let number = unsigned(text);
    if matches!(number, ".inf" | ".Inf" | ".INF") || matches!(text, ".nan" | ".NaN" | ".NAN") {
        return true;
    }
    let Some((front, back)) = number.split_once('.') else { return false };
    let first_is_digit = |part: &str| part.starts_with(|letter: char| letter.is_ascii_digit()) && all(part, digit_or_line);
    if all(back, digit_or_line) && without_sixtieths(front).is_some_and(first_is_digit) {
        return true;
    }
    let back = match back.split_once(['e', 'E']) {
        Some((back, exponent)) if exponent.strip_prefix(['-', '+']).is_some_and(|digits| !digits.is_empty() && all(digits, |letter| letter.is_ascii_digit())) => back,
        Some(_) => return false,
        None => back,
    };
    if front.is_empty() { number == text && first_is_digit(back) } else { first_is_digit(front) && all(back, digit_or_line) }
}

fn is_whole(text: &str) -> bool {
    let number = unsigned(text);
    let tail = |sign: &str, allowed: fn(char) -> bool| number.strip_prefix(sign).is_some_and(|rest| !rest.is_empty() && all(rest, |letter| letter == '_' || allowed(letter)));
    let plain = |part: &str| part.starts_with(|letter| ('1'..='9').contains(&letter)) && all(part, digit_or_line);
    number == "0"
        || tail("0b", |letter| matches!(letter, '0' | '1'))
        || tail("0x", |letter| letter.is_ascii_hexdigit())
        || tail("0", |letter| ('0'..='7').contains(&letter))
        || plain(number)
        || without_sixtieths(number).is_some_and(plain)
}

/// `construct_yaml_int`, of a text without `_`.
fn whole(text: &str) -> Done<Whole> {
    let (negative, number) = (text.starts_with('-'), unsigned(text));
    if let Some(rest) = number.strip_prefix("0b") {
        return digits_of(rest, 2, negative);
    }
    if let Some(rest) = number.strip_prefix("0x") {
        return digits_of(rest, 16, negative);
    }
    if number.starts_with('0') && number != "0" {
        return digits_of(number, 8, negative);
    }
    let mut parts = number.split(':');
    let first = parts.next().unwrap_or_default();
    if first.len() == number.len() {
        return digits_of(number, 10, negative);
    }
    let (below, first) = plain_digits(first, 10)?;
    let mut found = Large::of(first);
    for part in parts {
        let (below, digits) = plain_digits(part, 10)?;
        if below || digits.len() > 9 {
            return Err(Error::value(format!("{} is no number of sixtieths", repr_text(part)))); // Python adds such ones up as well
        }
        found.add_digit(60, digits.parse().unwrap_or_default());
    }
    Ok(found.whole(negative != below))
}

/// The number that Python's `int(text, radix)` gives, with the other sign when `negative`.
fn digits_of(text: &str, radix: u32, negative: bool) -> Done<Whole> {
    let (below, digits) = plain_digits(text, radix)?;
    let negative = negative != below;
    if radix == 10 {
        return Ok(Whole::new(negative, digits));
    }
    let mut found = Large(Vec::new());
    for digit in digits.trim_start_matches('0').chars() {
        found.add_digit(u64::from(radix), digit.to_digit(radix).map(u64::from).unwrap_or_default());
    }
    Ok(found.whole(negative))
}

/// Whether the number is below zero, and its digits, as `int(text, radix)` reads them: with blanks around, a sign, and the radix's own mark in front.
fn plain_digits(text: &str, radix: u32) -> Done<(bool, &str)> {
    let number = text.trim_matches(python::is_space);
    let (below, number) = (number.starts_with('-'), unsigned(number));
    let marks = match radix {
        2 => ["0b", "0B"],
        8 => ["0o", "0O"],
        16 => ["0x", "0X"],
        _ => ["", ""],
    };
    let digits = marks.iter().find_map(|mark| number.strip_prefix(mark)).unwrap_or(number);
    if digits.is_empty() || !all(digits, |letter| letter.is_digit(radix)) {
        return Err(Error::value(format!("invalid literal for int() with base {radix}: {}", repr_text(text))));
    }
    if radix == 10 {
        too_many_digits(digits.len())?;
    }
    Ok((below, digits))
}

/// A whole number in pieces of nine digits, the lowest first. Once it has more digits than Python writes out, it grows no more: only that is asked of
/// it then, and a long text cannot make the reader work for ever.
struct Large(Vec<u64>);

impl Large {
    const PIECE: u64 = 1_000_000_000;

    fn of(digits: &str) -> Self {
        Self(digits.as_bytes().rchunks(9).map(|piece| piece.iter().fold(0, |number, digit| number * 10 + u64::from(digit.saturating_sub(b'0')))).collect())
    }

    /// The number times `base`, and one more digit of that base.
    fn add_digit(&mut self, base: u64, digit: u64) {
        if self.0.len() * 9 > MOST_DIGITS + 18 {
            return;
        }
        let mut over = digit;
        for piece in &mut self.0 {
            let number = *piece * base + over;
            (*piece, over) = (number % Self::PIECE, number / Self::PIECE);
        }
        if over > 0 {
            self.0.push(over);
        }
    }

    fn whole(&self, negative: bool) -> Whole {
        let found = Whole::new(negative, &self.0.iter().rev().map(|piece| format!("{piece:09}")).collect::<String>());
        if found.too_long() { Whole::some_too_long(negative) } else { found }
    }
}

/// `construct_yaml_float`, of a text in small letters without `_`.
fn fraction(text: &str) -> Done<f64> {
    let (negative, number) = (text.starts_with('-'), unsigned(text));
    let size = match number {
        ".inf" => f64::INFINITY,
        ".nan" => return Ok(f64::NAN),
        _ => {
            let part = |part: &str| part.trim_matches(python::is_space).parse().map_err(|_| Error::value(format!("could not convert string to float: {}", repr_text(part))));
            let parts: Vec<f64> = number.split(':').map(part).collect::<Done<_>>()?;
            let (mut sum, mut base) = (0.0, 1.0);
            for part in parts.iter().rev() {
                if base > f64::MAX {
                    return Err(Error::value("int too large to convert to float"));
                }
                sum += part * base;
                base *= 60.0;
            }
            sum
        }
    };
    Ok(if negative { -size } else { size })
}

/// Reads a text from its start, piece by piece.
struct Cursor<'a>(&'a str);

impl Cursor<'_> {
    /// So many digits, at least `least`.
    fn digits(&mut self, least: usize, most: usize) -> Option<i64> {
        let length = self.0.bytes().take(most).take_while(u8::is_ascii_digit).count();
        let (digits, rest) = self.0.split_at_checked(length)?;
        self.0 = rest;
        if length < least { None } else { digits.parse().ok() }
    }

    fn sign(&mut self, signs: &[char]) -> Option<char> {
        let sign = self.0.chars().next().filter(|letter| signs.contains(letter))?;
        self.0 = self.0.get(sign.len_utf8()..)?;
        Some(sign)
    }

    fn blanks(&mut self) -> bool {
        let rest = self.0.trim_start_matches([' ', '\t']);
        let any = rest.len() < self.0.len();
        self.0 = rest;
        any
    }
}

/// Hour, minute, second and microsecond, and the minutes from UTC where the text names a zone.
type TimeOfDay = ([i64; 4], Option<i64>);

/// The pieces of `timestamp_regexp`.
fn parts_of_time(text: &str) -> Option<(Date, Option<TimeOfDay>)> {
    let mut at = Cursor(text);
    let year = at.digits(4, 4)?;
    at.sign(&['-'])?;
    let month = at.digits(1, 2)?;
    at.sign(&['-'])?;
    let date = Date { year, month, day: at.digits(1, 2)? };
    if at.0.is_empty() {
        return Some((date, None));
    }
    if at.sign(&['T', 't']).is_none() && !at.blanks() {
        return None;
    }
    let hour = at.digits(1, 2)?;
    at.sign(&[':'])?;
    let minute = at.digits(2, 2)?;
    at.sign(&[':'])?;
    let second = at.digits(2, 2)?;
    let mut microsecond = 0;
    if at.sign(&['.']).is_some() {
        let length = at.0.bytes().take_while(u8::is_ascii_digit).count();
        let (digits, rest) = at.0.split_at_checked(length)?;
        at.0 = rest;
        microsecond = format!("{:0<6}", digits.get(..6).unwrap_or(digits)).parse().ok()?;
    }
    let mut offset = None;
    if !at.0.is_empty() {
        at.blanks();
        let sign = at.sign(&['Z', '-', '+'])?;
        offset = Some(0);
        if sign != 'Z' {
            let hours = at.digits(1, 2)?;
            let minutes = if at.sign(&[':']).is_some() { at.digits(2, 2)? } else { 0 };
            offset = Some((hours * 60 + minutes) * if sign == '-' { -1 } else { 1 });
        }
    }
    at.0.is_empty().then_some((date, Some(([hour, minute, second, microsecond], offset))))
}

/// `construct_yaml_timestamp`, with the words of Python's `datetime` for a date that cannot be.
fn time(text: &str) -> Done<Item> {
    let Some((date, clock)) = parts_of_time(text) else { return Ok(Item::Text(text.to_string())) };
    if let Some((_, Some(offset))) = clock
        && offset.abs() >= 24 * 60
    {
        let (days, seconds) = (offset.div_euclid(24 * 60), offset.rem_euclid(24 * 60) * 60);
        let seconds = if seconds == 0 { String::new() } else { format!(", seconds={seconds}") };
        let limits = "-timedelta(hours=24) and timedelta(hours=24)";
        return Err(Error::value(format!("offset must be a timedelta strictly between {limits}, not datetime.timedelta(days={days}{seconds})")));
    }
    let Date { year, month, day } = date;
    let within = |what: &str, number: i64, least: i64, most: i64| {
        if (least..=most).contains(&number) { Ok(()) } else { Err(Error::value(format!("{what} must be in {least}..{most}, not {number}"))) }
    };
    within("year", year, 1, 9999)?;
    within("month", month, 1, 12)?;
    let days = match month {
        4 | 6 | 9 | 11 => 30,
        2 if year % 4 == 0 && (year % 100 != 0 || year % 400 == 0) => 29,
        2 => 28,
        _ => 31,
    };
    if !(1..=days).contains(&day) {
        return Err(Error::value(format!("day {day} must be in range 1..{days} for month {month} in year {year}")));
    }
    let Some(([hour, minute, second, microsecond], offset)) = clock else { return Ok(Item::Date(date)) };
    within("hour", hour, 0, 23)?;
    within("minute", minute, 0, 59)?;
    within("second", second, 0, 59)?;
    Ok(Item::DateTime(DateTime { date, hour, minute, second, microsecond, offset }))
}
