//! Values written as Python's `repr` writes them. A refusal quotes in this way what was sent, and a file's error its path.

use std::fmt::Write;

/// A text with its quotes.
pub fn repr_of(text: &str) -> String {
    repr_of_letters(text.chars().map(u32::from))
}

/// The same for letters given by their numbers, among which there can be half ones.
pub fn repr_of_letters(letters: impl Iterator<Item = u32> + Clone) -> String {
    let quote = if letters.clone().any(|letter| letter == 0x27) && !letters.clone().any(|letter| letter == 0x22) { '"' } else { '\'' };
    let mut out = String::from(quote);
    for number in letters {
        // Writing into a text cannot fail
        let _ = match (number, char::from_u32(number)) {
            (0x5c, _) => write!(out, "\\\\"),
            (0x0a, _) => write!(out, "\\n"),
            (0x0d, _) => write!(out, "\\r"),
            (0x09, _) => write!(out, "\\t"),
            (_, Some(letter)) if letter == quote => write!(out, "\\{letter}"),
            (_, Some(letter)) if is_printable(letter) => write!(out, "{letter}"),
            (0..=0xff, _) => write!(out, "\\x{number:02x}"),
            (0x100..=0xffff, _) => write!(out, "\\u{number:04x}"),
            _ => write!(out, "\\U{number:08x}"),
        };
    }
    out.push(quote);
    out
}

/// Python's `str.isprintable` for one letter. Rust leaves the same kinds of letters as they are. Those that join the letter before them it only leaves
/// so behind another one, hence the `a`. Each of the two knows the letters of one version of Unicode, so one that was added lately can differ.
fn is_printable(letter: char) -> bool {
    matches!(letter, ' '..='~') || letter > '\u{7f}' && String::from_iter(['a', letter]).escape_debug().nth(1) == Some(letter)
}

/// A number with a fraction: the fewest digits that give the same number again, and `1.0` for a whole one.
pub fn repr_of_fraction(value: f64) -> String {
    if value.is_nan() {
        return "nan".to_string();
    }
    if value.is_infinite() {
        return if value > 0.0 { "inf" } else { "-inf" }.to_string();
    }
    let short = format!("{value:e}");
    let (digits, power) = short.split_once('e').unwrap_or((&short, "0"));
    let power: i32 = power.parse().unwrap_or(0);
    if (-4..16).contains(&power) {
        let plain = format!("{value}");
        return if plain.contains('.') { plain } else { plain + ".0" };
    }
    format!("{digits}e{}{:02}", if power < 0 { '-' } else { '+' }, power.abs())
}
