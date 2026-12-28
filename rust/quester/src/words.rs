//! Numbers in words, as Party Quester writes and reads them.

use std::ops::RangeInclusive;

/// A number with a comma after each thousand: `1,234`. As Python's `f"{number:,}"`.
pub fn grouped(number: i64) -> String {
    let digits = number.unsigned_abs().to_string();
    let mut found = String::from(if number < 0 { "-" } else { "" });
    for (place, digit) in digits.chars().enumerate() {
        if place > 0 && (digits.len() - place).is_multiple_of(3) {
            found.push(',');
        }
        found.push(digit);
    }
    found
}

/// The whole number that somebody typed: one to six digits, with a comma before the last three or without, and nothing else but blanks around it. Follows
/// the pattern in `PartyQuester.typed`.
pub fn typed(text: &str) -> Option<i64> {
    let text = text.trim_matches([' ', '\t', '\n', '\r', '\x0b', '\x0c']);
    let digits = |part: &str, few: RangeInclusive<usize>| few.contains(&part.len()) && part.bytes().all(|letter| letter.is_ascii_digit());
    let fine = match text.split_once(',') {
        Some((thousands, rest)) => digits(thousands, 1..=3) && digits(rest, 3..=3),
        None => digits(text, 1..=6),
    };
    if fine { text.replace(',', "").parse().ok() } else { None }
}

#[cfg(test)]
mod tests {
    use super::{grouped, typed};

    #[test]
    fn thousands_have_a_comma() {
        assert_eq!([0, 999, 1000, 1_234_567, -1000].map(grouped), ["0", "999", "1,000", "1,234,567", "-1,000"]);
    }

    #[test]
    fn only_a_whole_number_is_taken() {
        assert_eq!(["7", " 1,200\n", "0012", "123456"].map(typed), [Some(7), Some(1200), Some(12), Some(123_456)]);
        assert_eq!(["", "x", "1,00", "1,0000", ",100", "1234567", "+5", "٣", "\u{a0}7"].map(typed), [None; 9]);
    }
}
