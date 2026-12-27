//! Errors in a plugin's own code: what its log and its panel say of them.

use std::fmt;

use types::ui::check::{LONGEST_TEXT, Wrong};
use types::{Json, Object};

/// Seconds between two lines counting the same error again.
const AGAIN_EVERY: f64 = 60.0;

/// An error in a plugin's code. Its text can be shown to the player, who sees `<kind>: <text>`, so it must not quote what is private.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Failure {
    /// The name that Python's error has there, such as "ValueError".
    pub kind: String,
    pub text: String,
}

impl Failure {
    pub fn new(kind: impl Into<String>, text: impl Into<String>) -> Self {
        Self { kind: kind.into(), text: text.into() }
    }
}

impl fmt::Display for Failure {
    fn fmt(&self, out: &mut fmt::Formatter) -> fmt::Result {
        write!(out, "{}: {}", self.kind, self.text)
    }
}

impl std::error::Error for Failure {}

impl From<Wrong> for Failure {
    fn from(wrong: Wrong) -> Self {
        Self::new(wrong.kind, wrong.text)
    }
}

/// An error in the place of what could not be drawn. The host refuses a drawing whole for a text that is too long, so a long one is cut; the log has all
/// of it. A path that the cut goes through is left out, since the host could not tell which folder half of one names, and would not hide it. Follows
/// `_error_row`.
pub(crate) fn error_row(failure: &Failure) -> Json {
    let mut text = failure.to_string();
    if text.chars().count() > LONGEST_TEXT {
        text = text.chars().take(LONGEST_TEXT - 1).collect();
        let last = text.rfind(python::is_space).map_or(0, |at| at + text.get(at..).and_then(|rest| rest.chars().next()).map_or(0, char::len_utf8));
        if text.get(last..).is_some_and(|word| word.contains(['\\', '/'])) {
            text.truncate(last);
        }
        text.push('…');
    }
    let part = Object::new().with("text", text);
    Object::new().with("parts", vec![part]).with("colour", "#ff5050").into()
}

/// Gives the lines for the log. The same error again only adds to a count, which is told at most once a minute, before a different one, and at the end.
/// Follows `_Errors`, with the error's kind and text where Python has a traceback.
#[derive(Debug, Default)]
pub(crate) struct Errors {
    last: String,
    again: usize,
    said_at: f64,
}

impl Errors {
    /// The lines to write now for this error.
    pub fn met(&mut self, failure: &Failure, now: f64) -> Vec<String> {
        let text = failure.to_string();
        if text == self.last {
            self.again += 1;
            return if now - self.said_at >= AGAIN_EVERY { self.flush(now) } else { Vec::new() };
        }
        let mut lines = self.flush(now);
        lines.push(text.clone());
        (self.last, self.said_at) = (text, now);
        lines
    }

    pub fn flush(&mut self, now: f64) -> Vec<String> {
        if self.again == 0 {
            return Vec::new();
        }
        let again = std::mem::take(&mut self.again);
        self.said_at = now;
        vec![format!("the same error again, {again} times")]
    }
}
