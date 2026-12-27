//! How Python writes texts and numbers for people: its `repr`.

/// Python's `repr` of a text.
pub fn quoted(text: &str) -> String {
    let quote = if text.contains('\'') && !text.contains('"') { '"' } else { '\'' };
    let mut found = String::from(quote);
    for letter in text.chars() {
        match letter {
            '\\' => found += "\\\\",
            '\n' => found += "\\n",
            '\r' => found += "\\r",
            '\t' => found += "\\t",
            _ if letter == quote => {
                found.push('\\');
                found.push(letter);
            }
            _ if shown(letter) => found.push(letter),
            _ => match u32::from(letter) {
                code @ 0..=0xFF => found += &format!("\\x{code:02x}"),
                code @ 0x100..=0xFFFF => found += &format!("\\u{code:04x}"),
                code => found += &format!("\\U{code:08x}"),
            },
        }
    }
    found.push(quote);
    found
}

/// Whether Python writes the letter as it is (`str.isprintable`). Rust knows the same kinds of letters, when it writes a text for developers; a
/// letter in front keeps it from treating an accent, which stands on the letter before it, in another way.
fn shown(letter: char) -> bool {
    letter.is_ascii_graphic() || letter == ' ' || !letter.is_ascii() && !format!("{:?}", String::from_iter(['a', letter])).contains('\\')
}

/// Python's `repr` of a number with a fraction: the fewest digits that give the same number, with an exponent below 1e-4 and from 1e16.
pub fn float(number: f64) -> String {
    if number.is_nan() {
        return "nan".to_string();
    }
    if number.is_infinite() {
        return if number > 0.0 { "inf" } else { "-inf" }.to_string();
    }
    if number == 0.0 || (1e-4..1e16).contains(&number.abs()) {
        return format!("{number:?}");
    }
    let short = format!("{number:e}");
    let (digits, exponent) = short.split_once('e').unwrap_or((&short, "0"));
    let (sign, size) = exponent.strip_prefix('-').map_or(('+', exponent), |size| ('-', size));
    format!("{digits}e{sign}{size:0>2}")
}

#[cfg(test)]
mod tests {
    use super::{float, quoted};

    #[test]
    fn texts_as_python_quotes_them() {
        for (text, python) in [("a", "'a'"), ("'", "\"'\""), ("'\"", "'\\'\"'"), ("\t\0\u{85}\u{2028}\u{feff}", "'\\t\\x00\\x85\\u2028\\ufeff'"), ("é\u{301}ß", "'é\u{301}ß'")] {
            assert_eq!(quoted(text), python);
        }
    }

    #[test]
    fn numbers_as_python_writes_them() {
        for (number, python) in [(2.0, "2.0"), (1e16, "1e+16"), (1.5e-5, "1.5e-05"), (0.0001, "0.0001"), (-0.0, "-0.0"), (1e300, "1e+300"), (123456789012345.6, "123456789012345.6")] {
            assert_eq!(float(number), python);
        }
    }
}
