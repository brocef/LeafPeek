//! Errors in a plugin's own code: what its log and its panel say of them.

use std::fmt;
use std::panic::Location;

use types::ui::check::{LONGEST_TEXT, Wrong};
use types::{Json, Object};

/// Seconds between two lines counting the same error again.
const AGAIN_EVERY: f64 = 60.0;

/// An error in a plugin's code. Its text can be shown to the player, who sees `<kind>: <text>`, so it must not quote what is private.
#[derive(Debug, Clone)]
pub struct Failure {
    /// The name that Python's error has there, such as "ValueError".
    pub kind: String,
    pub text: String,
    /// Where in the program it was made, in place of Python's traceback.
    at: &'static Location<'static>,
}

impl Failure {
    #[track_caller]
    pub fn new(kind: impl Into<String>, text: impl Into<String>) -> Self {
        Self { kind: kind.into(), text: text.into(), at: Location::caller() }
    }

    pub(crate) fn place(&self) -> Option<String> {
        place(self.at)
    }
}

/// Two are the same wherever they were made.
impl PartialEq for Failure {
    fn eq(&self, other: &Self) -> bool {
        (&self.kind, &self.text) == (&other.kind, &other.text)
    }
}

impl Eq for Failure {}

/// `plugin/src/runner.rs:140`, below `rust/`. None for a file that is not named from the folder in which it was built, whose path could tell of somebody's
/// computer: the line that has the place can go into a player's report.
pub(crate) fn place(at: &Location) -> Option<String> {
    let file = at.file().replace('\\', "/");
    let plain = |letter: char| letter.is_ascii_lowercase() || letter.is_ascii_digit() || matches!(letter, '_' | '/' | '.');
    (!file.starts_with(['/', '.']) && file.chars().all(plain)).then(|| format!("{file}:{}", at.line()))
}

impl fmt::Display for Failure {
    fn fmt(&self, out: &mut fmt::Formatter) -> fmt::Result {
        write!(out, "{}: {}", self.kind, self.text)
    }
}

impl std::error::Error for Failure {}

impl From<Wrong> for Failure {
    #[track_caller]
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
    /// The lines to write now for this error, and its place in the program when it is another than the last.
    pub fn met(&mut self, failure: &Failure, now: f64) -> (Vec<String>, Option<String>) {
        let text = failure.to_string();
        if text == self.last {
            self.again += 1;
            return (if now - self.said_at >= AGAIN_EVERY { self.flush(now) } else { Vec::new() }, None);
        }
        let mut lines = self.flush(now);
        lines.push(text.clone());
        (self.last, self.said_at) = (text, now);
        (lines, failure.place())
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
