//! JSON as Python's `repr` writes it, for refusals that quote a message: `{'type': 'x', 'size': None}`.

use python::is_shown;
use python::json::{code, repr_number, repr_text};

use crate::Json;

impl Json {
    pub fn repr(&self) -> String {
        match self {
            Self::Null => "None".to_owned(),
            Self::Bool(true) => "True".to_owned(),
            Self::Bool(false) => "False".to_owned(),
            Self::Whole(number) => number.to_string(),
            Self::Huge(digits) => digits.clone(),
            Self::Fraction(number) => repr_number(*number),
            Self::Text(text) => repr_text(text),
            Self::HalfLetter(letters) => repr_letters(letters),
            Self::List(values) => format!("[{}]", values.iter().map(Self::repr).collect::<Vec<_>>().join(", ")),
            Self::Object(fields) => format!("{{{}}}", fields.iter().map(|(name, value)| format!("{}: {}", repr_text(name), value.repr())).collect::<Vec<_>>().join(", ")),
        }
    }
}

/// A text of these letters, among them half ones, which Python writes by their number.
fn repr_letters(letters: &[u32]) -> String {
    let has = |letter: char| letters.contains(&u32::from(letter));
    let quote = if has('\'') && !has('"') { '"' } else { '\'' };
    let mut found = String::from(quote);
    for &number in letters {
        match char::from_u32(number) {
            None => found.push_str(&format!("\\u{number:04x}")),
            Some('\\') => found.push_str("\\\\"),
            Some('\n') => found.push_str("\\n"),
            Some('\r') => found.push_str("\\r"),
            Some('\t') => found.push_str("\\t"),
            Some(letter) if letter == quote => found.extend(['\\', letter]),
            Some(letter) if is_shown(letter) => found.push(letter),
            Some(letter) => found.push_str(&code(letter)),
        }
    }
    found.push(quote);
    found
}
