//! How Python reads a number from a text, and rounds one.

use crate::letters::{digit, is_space};

/// The most digits that Python reads into a whole number.
const MOST_DIGITS: usize = 4300;

/// The text without the space around it, with digits of any script as 0 to 9, and without the underscores that may stand between two digits. None where
/// an underscore stands elsewhere.
fn plain(text: &str) -> Option<String> {
    let mut letters = text.trim_matches(is_space).chars().map(|letter| digit(letter).and_then(|digit| char::from_digit(digit, 10)).unwrap_or(letter)).peekable();
    let (mut found, mut after_digit) = (String::new(), false);
    while let Some(letter) = letters.next() {
        if letter == '_' {
            if !after_digit || !letters.peek().is_some_and(char::is_ascii_digit) {
                return None;
            }
        } else {
            found.push(letter);
        }
        after_digit = letter.is_ascii_digit();
    }
    Some(found)
}

/// `int(text)`: the digits of the whole number, without zeros in front, and with `-` before one below 0. None where Python raises an error.
pub fn int(text: &str) -> Option<String> {
    let plain = plain(text)?;
    let digits = plain.strip_prefix(['+', '-']).unwrap_or(&plain);
    if digits.is_empty() || digits.len() > MOST_DIGITS || !digits.bytes().all(|digit| digit.is_ascii_digit()) {
        return None;
    }
    let digits = digits.trim_start_matches('0');
    Some(match digits {
        "" => "0".to_owned(),
        _ if plain.starts_with('-') => format!("-{digits}"),
        _ => digits.to_owned(),
    })
}

/// `float(text)`, or None where Python raises an error.
pub fn float(text: &str) -> Option<f64> {
    plain(text)?.parse().ok()
}

/// `round(number, digits)`: by the number's exact value, and a half goes to the even neighbour.
pub fn rounded(number: f64, digits: usize) -> f64 {
    format!("{number:.digits$}").parse().unwrap_or(number)
}

#[cfg(test)]
mod tests {
    use super::{float, int, rounded};

    #[test]
    fn whole_numbers_are_read_as_python_reads_them() {
        let same = [("12", "12"), (" +0012\n", "12"), ("-0", "0"), ("1_000", "1000"), ("\u{661}\u{662}", "12"), ("-7", "-7"), ("\u{1d7d9}", "1")];
        for (text, digits) in same {
            assert_eq!(int(text).as_deref(), Some(digits), "{text}");
        }
        for text in ["", "-", "1__0", "_1", "1_", "1.0", "4O", "1 2", "\u{b2}", "--1", "0x1"] {
            assert_eq!(int(text), None, "{text}");
        }
        assert!(int(&"1".repeat(4300)).is_some() && int(&"1".repeat(4301)).is_none());
    }

    #[test]
    fn fractions_are_read_as_python_reads_them() {
        for (text, number) in [("12.5", 12.5), (".5", 0.5), ("5.", 5.0), ("1_0.2_5", 10.25), ("1e-3", 0.001), ("-inf", f64::NEG_INFINITY), ("Infinity", f64::INFINITY)] {
            assert_eq!(float(text), Some(number), "{text}");
        }
        assert!(float("nan").is_some_and(f64::is_nan));
        for text in ["", ".", "1_.5", "1._5", "1e", "1e_5", "12,5", "one", "_inf"] {
            assert_eq!(float(text), None, "{text}");
        }
    }

    #[test]
    fn a_half_goes_to_the_even_neighbour() {
        for (number, found) in [(0.03125, 0.0312), (0.09375, 0.0938), (17.75, 17.75), (2.00005, 2.0), (1.00005, 1.0001), (-0.00001, 0.0), (1e300, 1e300)] {
            assert_eq!(rounded(number, 4), found, "{number}");
        }
    }
}
