//! How the tracker writes numbers and lengths of time. Python's own rules where they differ from Rust's.

/// To the nearest whole number, and halves to the even one, as Python's `round` does.
pub fn rounded(number: f64) -> i64 {
    number.round_ties_even() as i64
}

/// Python's `number // of` and `number % of` for a positive `of`: down also below 0, and never a step too far through rounding.
fn divided(number: f64, of: f64) -> (i64, f64) {
    let rest = number.rem_euclid(of);
    (((number - rest) / of).round() as i64, rest)
}

/// "1 h 05 min", and below an hour "5 min 09 s". Follows `duration`.
pub fn duration(seconds: f64) -> String {
    let (minutes, rest) = divided(seconds, 60.0);
    if minutes >= 60 { format!("{} h {:02} min", minutes.div_euclid(60), minutes.rem_euclid(60)) } else { format!("{minutes} min {:02} s", rest as i64) }
}

/// The same without the seconds, which on the card would change all the time in the first hour. Follows `in_minutes`.
pub fn in_minutes(seconds: f64) -> String {
    if seconds >= 3600.0 { duration(seconds) } else { format!("{} min", divided(seconds, 60.0).0) }
}

/// A comma after each three digits: Python's `f"{number:,}"`.
pub fn grouped(number: i64) -> String {
    in_groups(&number.to_string())
}

/// Rounded to a whole number, halves to the even one, with commas: Python's `f"{number:,.0f}"`.
pub fn grouped_whole(number: f64) -> String {
    in_groups(&format!("{number:.0}"))
}

fn in_groups(number: &str) -> String {
    let (sign, digits) = number.strip_prefix('-').map_or(("", number), |digits| ("-", digits));
    let mut found = sign.to_owned();
    for (i, digit) in digits.chars().enumerate() {
        if i > 0 && (digits.len() - i).is_multiple_of(3) {
            found.push(',');
        }
        found.push(digit);
    }
    found
}

#[cfg(test)]
mod tests {
    use super::{duration, grouped, grouped_whole, in_minutes, rounded};

    #[test]
    fn numbers_are_written_as_python_writes_them() {
        assert_eq!([0, 999, 1000, -1000, -999, 1_234_567].map(grouped), ["0", "999", "1,000", "-1,000", "-999", "1,234,567"]);
        assert_eq!([0.5, 1.5, 2.5, 999.5, 1000.5, -0.4, 1234567.89].map(grouped_whole), ["0", "2", "2", "1,000", "1,000", "-0", "1,234,568"]);
        assert_eq!([0.5, 1.5, -0.5, -1.5, 59.4].map(rounded), [0, 2, 0, -2, 59]);
    }

    /// What Python gave for the same.
    #[test]
    fn lengths_of_time_are_written_as_python_writes_them() {
        assert_eq!([0.0, 59.999, 60.0, 3599.99, 3600.0, 7325.0].map(duration), ["0 min 00 s", "0 min 59 s", "1 min 00 s", "59 min 59 s", "1 h 00 min", "2 h 02 min"]);
        assert_eq!([-0.5, 179.99999999999997].map(duration), ["-1 min 59 s", "2 min 59 s"]);
        assert_eq!([0.0, 119.9, 3599.99, 3661.0].map(in_minutes), ["0 min", "1 min", "59 min", "1 h 01 min"]);
    }
}
