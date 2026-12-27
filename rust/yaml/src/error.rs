//! Why a text is no YAML, in PyYAML's own words. Follows `yaml/error.py`.

use std::fmt;

/// A place in the text: letters from the start, lines and letters of the line, each from 0.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Mark {
    pub index: usize,
    pub line: usize,
    pub column: usize,
}

/// Which of Python's kinds of errors it is, as far as LeafPeek tells them apart.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    /// `yaml.YAMLError`: the text is no YAML.
    Yaml,
    /// `ValueError`: a date or a number that cannot be.
    Value,
    /// `RecursionError`: nested deeper than Python can follow.
    Deep,
    /// YAML that PyYAML reads and this package does not (the list is in `lib.rs`).
    NotRead,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Error {
    pub kind: Kind,
    /// The name of Python's class for it, such as `ScannerError`.
    pub name: &'static str,
    /// What is wrong, in a few words.
    pub problem: Option<String>,
    /// The line of `problem`, from 0.
    pub line: Option<usize>,
    /// Everything that is said of it, as Python's `str(error)`.
    pub text: String,
}

impl fmt::Display for Error {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        to.write_str(&self.text)
    }
}

impl std::error::Error for Error {}

impl Error {
    /// Python's `ValueError(text)`.
    pub(crate) fn value(text: impl Into<String>) -> Self {
        Self { kind: Kind::Value, name: "ValueError", problem: None, line: None, text: text.into() }
    }

    pub(crate) fn deep() -> Self {
        Self { kind: Kind::Deep, name: "RecursionError", problem: None, line: None, text: "maximum recursion depth exceeded".to_string() }
    }

    /// `MarkedYAMLError`: what was being done and where, and what is wrong and where. `letters` is the whole text.
    pub(crate) fn marked(name: &'static str, letters: &[char], context: Option<(String, Mark)>, problem: String, mark: Mark) -> Self {
        let mut lines = Vec::new();
        if let Some((context, at)) = context {
            lines.push(context);
            if (at.line, at.column) != (mark.line, mark.column) {
                lines.push(place(letters, at));
            }
        }
        lines.push(problem.clone());
        lines.push(place(letters, mark));
        Self { kind: Kind::Yaml, name, problem: Some(problem), line: Some(mark.line), text: lines.join("\n") }
    }

    /// For what PyYAML reads and this package does not.
    pub(crate) fn not_read(letters: &[char], what: &str, mark: Mark) -> Self {
        Self { kind: Kind::NotRead, ..Self::marked("NotRead", letters, None, format!("LeafPeek does not read {what}"), mark) }
    }
}

/// `Mark.__str__`: the line and the column, and the piece of text with a sign below it.
fn place(letters: &[char], mark: Mark) -> String {
    const MOST: usize = 36; // letters on each side; one more and it is cut (Python: 75 / 2 - 1 = 36.5)
    let ends = |at: usize| letters.get(at).is_none_or(|&letter| "\0\r\n\u{85}\u{2028}\u{2029}".contains(letter));
    let (mut head, mut start) = ("", mark.index);
    while start > 0 && !ends(start - 1) {
        start -= 1;
        if mark.index - start > MOST {
            (head, start) = (" ... ", start + 5);
            break;
        }
    }
    let (mut tail, mut end) = ("", mark.index);
    while !ends(end) {
        end += 1;
        if end - mark.index > MOST {
            (tail, end) = (" ... ", end - 5);
            break;
        }
    }
    let piece: String = letters.get(start..end).unwrap_or_default().iter().collect();
    let sign = " ".repeat(4 + mark.index - start + head.len());
    format!("  in \"<unicode string>\", line {}, column {}:\n    {head}{piece}{tail}\n{sign}^", mark.line + 1, mark.column + 1)
}
