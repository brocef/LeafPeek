//! Values as Python's `format` writes them into a text.

use types::Json;

use crate::memory::truthy;

/// As `str()` does.
pub fn shown(value: &Json) -> String {
    match value {
        Json::Text(text) => text.clone(),
        other => other.repr(),
    }
}

/// `value or '?'`.
pub fn either(value: &Json) -> String {
    if truthy(value) { shown(value) } else { "?".to_owned() }
}

/// With a comma after each thousand, as `f"{value:,}"`, for a whole number.
pub fn grouped(value: &Json) -> String {
    let text = shown(value);
    let (sign, digits) = text.strip_prefix('-').map_or(("", text.as_str()), |digits| ("-", digits));
    let mut found = String::from(sign);
    for (place, digit) in digits.chars().enumerate() {
        if place > 0 && (digits.len() - place).is_multiple_of(3) {
            found.push(',');
        }
        found.push(digit);
    }
    found
}

/// With its sign, as `f"{value:+}"`.
pub fn signed(value: &Json) -> String {
    let text = shown(value);
    if text.starts_with('-') { text } else { format!("+{text}") }
}

/// How long ago that was.
pub fn age(now: f64, read_at: f64) -> String {
    format!("{:.0} s ago", (now - read_at).max(0.0))
}

#[cfg(test)]
mod tests {
    use types::Json;

    use super::{age, either, grouped, signed};

    #[test]
    fn as_python_writes_them() {
        assert_eq!([0, 999, 1000, -1_234_567].map(|number| grouped(&Json::Whole(number))), ["0", "999", "1,000", "-1,234,567"]);
        assert_eq!([5, -5].map(|number| signed(&Json::Whole(number))), ["+5", "-5"]);
        assert_eq!([Json::Null, "".into(), "Etc".into()].map(|value| either(&value)), ["?", "?", "Etc"]);
        assert_eq!([0.5, 1.5, 2.5, -3.0].map(|since| age(since, 0.0)), ["0 s ago", "2 s ago", "2 s ago", "0 s ago"]);
    }
}
