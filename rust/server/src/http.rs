//! Taking one HTTP request apart and writing one answer: the part of Python's `http.server` that LeafPeek's pages use, as strict as that is. One
//! request for each connection, answered as HTTP/1.0, which ends with the connection.
//!
//! What is left out of an answer: the lines `Server` and `Date`. What http.server refuses by itself (a line that is no request, a method nobody
//! answers) gets the same number, and as its text only the number's meaning, not what was sent.

use std::borrow::Cow;
use std::io::{self, BufRead, Read};

/// Bytes in a line of a request, its end included.
const LONGEST_LINE: u64 = 65_536;
/// Lines after the first, the empty one at the end included.
const MOST_LINES: usize = 100;
pub const TEXT: &str = "text/plain; charset=utf-8";

/// What stands before a request's body.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct Request {
    pub method: String,
    /// As it was sent: nothing in it is decoded.
    pub path: String,
    /// HTTP/0.9, also by a first line of two words, which has no headers behind it. Its answer is the body alone.
    pub bare: bool,
    headers: Vec<(String, String)>,
}

impl Request {
    /// The first header with this name, in any case.
    pub fn header(&self, name: &str) -> Option<&str> {
        self.headers.iter().find(|(known, _)| known.eq_ignore_ascii_case(name)).map(|(_, value)| value.as_str())
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Answer {
    pub status: u16,
    /// In the order in which they are sent.
    pub headers: Vec<(&'static str, Cow<'static, str>)>,
    pub body: Vec<u8>,
}

impl Answer {
    pub fn new(status: u16, body: impl Into<Vec<u8>>, kind: impl Into<Cow<'static, str>>) -> Self {
        let body = body.into();
        let headers = vec![("Content-Type", kind.into()), ("Content-Length", body.len().to_string().into()), ("Cache-Control", "no-store".into())];
        Self { status, headers, body }
    }

    pub fn empty(status: u16) -> Self {
        Self::new(status, [], TEXT)
    }

    /// The same answer with this header, in place of one with that name.
    pub fn with(mut self, name: &'static str, value: impl Into<Cow<'static, str>>) -> Self {
        let value = value.into();
        match self.headers.iter_mut().find(|(known, _)| *known == name) {
            Some((_, old)) => *old = value,
            None => self.headers.push((name, value)),
        }
        self
    }

    pub(crate) fn refused(status: u16) -> Self {
        Self::new(status, format!("{}\n", meaning(status)), TEXT).with("Connection", "close")
    }

    /// The bytes that answer `request`; None for one that could not be taken apart.
    pub(crate) fn written(&self, request: Option<&Request>) -> Vec<u8> {
        let mut made = Vec::new();
        if !request.is_some_and(|request| request.bare) {
            made.extend_from_slice(format!("HTTP/1.0 {} {}\r\n", self.status, meaning(self.status)).as_bytes());
            for (name, value) in &self.headers {
                made.extend_from_slice(format!("{name}: {value}\r\n").as_bytes());
            }
            made.extend_from_slice(b"\r\n");
        }
        if request.is_none_or(|request| request.method != "HEAD") {
            made.extend_from_slice(&self.body);
        }
        made
    }
}

fn meaning(status: u16) -> &'static str {
    match status {
        200 => "OK",
        204 => "No Content",
        400 => "Bad Request",
        403 => "Forbidden",
        404 => "Not Found",
        409 => "Conflict",
        414 => "URI Too Long",
        431 => "Request Header Fields Too Large",
        500 => "Internal Server Error",
        501 => "Not Implemented",
        503 => "Service Unavailable",
        505 => "HTTP Version Not Supported",
        _ => "",
    }
}

/// Why there is no request to answer.
#[derive(Debug)]
pub enum NoRequest {
    /// The connection ends without a word.
    Silent,
    /// It ends with this number.
    Refused(u16),
}

impl From<io::Error> for NoRequest {
    fn from(_: io::Error) -> Self {
        Self::Silent
    }
}

/// Reads a request up to the empty line before its body.
pub fn request(from: &mut impl BufRead) -> Result<Request, NoRequest> {
    let first = line(from, 414)?;
    let first = first.trim_end_matches(['\r', '\n']);
    let words: Vec<&str> = first.split(is_space).filter(|word| !word.is_empty()).collect();
    let (method, path, bare) = match words.as_slice() {
        [] => return Err(NoRequest::Silent),
        [method @ "GET", path] => (*method, *path, true),
        [_] | [_, _] => return Err(NoRequest::Refused(400)),
        [_, _, .., version] if number(version).is_none() => return Err(NoRequest::Refused(400)),
        [_, _, .., version] if number(version) >= Some((2, 0)) => return Err(NoRequest::Refused(505)),
        [method, path, version] => (*method, *path, *version == "HTTP/0.9"),
        _ => return Err(NoRequest::Refused(400)),
    };
    let headers = if words.len() == 2 { Vec::new() } else { headers(&header_lines(from)?) };
    // A path that begins with two strokes would name another computer
    let path = if path.starts_with("//") { format!("/{}", path.trim_start_matches('/')) } else { path.to_string() };
    Ok(Request { method: method.to_string(), path, bare, headers })
}

/// A line with its end, or what is left before the connection's end. `too_long` is the answer to a longer one. Each byte is a letter (ISO 8859-1).
fn line(from: &mut impl BufRead, too_long: u16) -> Result<String, NoRequest> {
    let mut found = Vec::new();
    from.take(LONGEST_LINE + 1).read_until(b'\n', &mut found)?;
    if found.len() as u64 > LONGEST_LINE {
        return Err(NoRequest::Refused(too_long));
    }
    Ok(found.into_iter().map(char::from).collect())
}

/// What Python's `str.split()` takes for a space, of the letters that one byte can be.
fn is_space(letter: char) -> bool {
    matches!(letter, '\t'..='\r' | '\x1c'..='\x20' | '\u{85}' | '\u{a0}')
}

/// The version in `HTTP/1.1`.
fn number(version: &str) -> Option<(u64, u64)> {
    let (major, minor) = version.strip_prefix("HTTP/")?.split_once('.')?;
    let whole = |part: &str| if part.len() <= 10 && part.bytes().all(|digit| digit.is_ascii_digit()) { part.parse().ok() } else { None };
    Some((whole(major)?, whole(minor)?))
}

/// All lines up to the empty one, which is there too, as one text.
fn header_lines(from: &mut impl BufRead) -> Result<String, NoRequest> {
    let mut all = String::new();
    for _ in 0..MOST_LINES {
        let line = line(from, 431)?;
        all.push_str(&line);
        if matches!(line.as_str(), "\r\n" | "\n" | "") {
            return Ok(all);
        }
    }
    Err(NoRequest::Refused(431))
}

/// The headers in these lines, as Python's `email` package finds them: a lone `\r` ends a line too; the first line that is no header ends them all; a line
/// that begins with a space goes on with the one before. A value keeps the spaces at its end, so that "5 " is no number.
fn headers(text: &str) -> Vec<(String, String)> {
    let mut found: Vec<(String, String)> = Vec::new();
    let mut open = false; // whether the line before can go on
    for line in lines(text) {
        if line.starts_with([' ', '\t']) {
            if let Some((_, value)) = found.last_mut().filter(|_| open) {
                value.push_str(line);
            }
            continue;
        }
        if line.starts_with("From ") {
            open = false; // the first line of a mailbox, which counts for nothing
            continue;
        }
        let Some((name, value)) = line.split_once(':').filter(|(name, _)| name.bytes().all(|letter| letter.is_ascii_graphic())) else { break };
        open = !name.is_empty();
        if open {
            found.push((name.to_string(), value.to_string()));
        }
    }
    for (_, value) in &mut found {
        *value = value.trim_start_matches([' ', '\t', '\r', '\n']).trim_end_matches(['\r', '\n']).to_string();
    }
    found
}

/// The lines of a text, each with its end: `\r\n`, `\r` or `\n`.
fn lines(text: &str) -> impl Iterator<Item = &str> {
    let mut rest = text;
    std::iter::from_fn(move || {
        let end = rest.find(['\r', '\n'])?;
        let end = end + if rest.get(end..).is_some_and(|end| end.starts_with("\r\n")) { 2 } else { 1 };
        let (line, after) = rest.split_at(end);
        rest = after;
        Some(line)
    })
}
