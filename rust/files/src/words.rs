//! What an error of a file is called and how it reads. LeafPeek shows these words to players and writes them in its logs, so they stay those of Python.

use std::error::Error;
use std::fmt;
use std::io::{self, ErrorKind};
use std::path::Path;

use python::json::repr_text;

/// An error of Windows by its number, from files that only stand in for Windows' own (`AsWindows`).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) struct OfWindows(pub i32);

impl fmt::Display for OfWindows {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        out.write_str(match self.0 {
            2 => "The system cannot find the file specified",
            3 => "The system cannot find the path specified",
            5 => "Access is denied",
            32 => "The process cannot access the file because it is being used by another process",
            33 => "The process cannot access the file because another process has locked a portion of the file",
            80 => "The file exists",
            145 => "The directory is not empty",
            183 => "Cannot create a file when that file already exists",
            267 => "The directory name is invalid",
            _ => "Windows refuses",
        })
    }
}

impl Error for OfWindows {}

impl OfWindows {
    /// The kind of error that Python makes of it, for those of its numbers that LeafPeek tells apart: `winerror_to_errno` in Python's `PC/errmap.h`.
    pub fn meant(self) -> Option<ErrorKind> {
        Some(match self.0 {
            2 | 3 | 15 | 18 | 53 | 67 | 161 | 206 => ErrorKind::NotFound,
            5 | 16 | 19..=36 | 65 | 82 | 83 | 108 | 132 | 158 | 167 => ErrorKind::PermissionDenied,
            80 | 183 => ErrorKind::AlreadyExists,
            145 => ErrorKind::DirectoryNotEmpty,
            267 => ErrorKind::NotADirectory,
            _ => return None,
        })
    }
}

/// The number that Windows gave the error; None on every other system.
pub fn windows_number(error: &io::Error) -> Option<i32> {
    let stands_in = error.get_ref().and_then(|inner| inner.downcast_ref::<OfWindows>()).map(|error| error.0);
    stands_in.or_else(|| error.raw_os_error().filter(|_| cfg!(windows)))
}

/// What kind of error Python takes it for. Ask this in place of `error.kind()`: for a file that another program holds (32) or has locked (33), Rust has no
/// kind on Windows, where Python has `PermissionError`, as for one that the player may not open (5). `windows_number` tells these apart.
pub fn meant(error: &io::Error) -> ErrorKind {
    windows_number(error).and_then(|number| OfWindows(number).meant()).unwrap_or_else(|| error.kind())
}

/// The numbers by which a system says that a disk cannot do what was asked, such as holding a file for one program or bringing it to the disk itself: no locks
/// available, not supported, no such call for this file.
const CANNOT: &[i32] = if cfg!(target_os = "macos") {
    &[25, 45, 77, 78, 102]
} else if cfg!(windows) {
    &[1, 50]
} else {
    &[25, 37, 38, 95]
};

/// Whether the error says that this disk can never do this, and not that it failed.
pub(crate) fn cannot(error: &io::Error) -> bool {
    error.kind() == ErrorKind::Unsupported || error.raw_os_error().is_some_and(|number| CANNOT.contains(&number))
}

/// Whether `Files::hold` failed since this disk knows no locks, as some disks of a network do, and not since somebody else holds the file. Rust has no
/// kind of error for some of their answers.
pub fn knows_no_locks(error: &io::Error) -> bool {
    cannot(error)
}

/// `str(error)` of Python's `OSError`: `[Errno 2] No such file or directory: '/a/b'`. Rust's error does not know its path, so it is given.
pub fn said(error: &io::Error, path: &Path) -> String {
    let path = repr_text(&path.to_string_lossy());
    if let Some(number) = windows_number(error) {
        return format!("[WinError {number}] {}: {path}", reason(error));
    }
    match (error.raw_os_error(), in_memory(error)) {
        (Some(number), _) => format!("[Errno {number}] {}: {path}", reason(error)),
        (None, Some((number, words))) => format!("[Errno {number}] {words}: {path}"),
        _ => error.to_string(),
    }
}

/// `error.strerror`: the reason alone.
pub fn reason(error: &io::Error) -> String {
    let text = error.to_string();
    if let Some(number) = error.raw_os_error() {
        let text = text.strip_suffix(&format!(" (os error {number})")).unwrap_or(&text);
        // Python takes the full stop away that Windows writes
        return if cfg!(windows) { text.trim_end_matches(['.', ' ', '\r', '\n']) } else { text }.to_string();
    }
    in_memory(error).map_or(text, |(_, words)| words.to_string())
}

/// `type(error).__name__`: the name of Python's class for it.
pub fn kind(error: &io::Error) -> &'static str {
    match meant(error) {
        ErrorKind::NotFound => "FileNotFoundError",
        ErrorKind::PermissionDenied => "PermissionError",
        ErrorKind::AlreadyExists => "FileExistsError",
        ErrorKind::NotADirectory => "NotADirectoryError",
        ErrorKind::IsADirectory => "IsADirectoryError",
        ErrorKind::BrokenPipe => "BrokenPipeError",
        ErrorKind::WouldBlock => "BlockingIOError",
        ErrorKind::Interrupted => "InterruptedError",
        ErrorKind::TimedOut => "TimeoutError",
        _ => "OSError",
    }
}

/// The number and the words that Python has in a browser for an error of the files in memory. None for an error that has words of its own.
fn in_memory(error: &io::Error) -> Option<(i32, &'static str)> {
    if error.get_ref().is_some() {
        return None;
    }
    Some(match error.kind() {
        ErrorKind::NotFound => (44, "No such file or directory"),
        ErrorKind::PermissionDenied => (2, "Permission denied"),
        ErrorKind::AlreadyExists => (20, "File exists"),
        ErrorKind::NotADirectory => (54, "Not a directory"),
        ErrorKind::IsADirectory => (31, "Is a directory"),
        ErrorKind::DirectoryNotEmpty => (55, "Directory not empty"),
        ErrorKind::InvalidInput => (28, "Invalid argument"),
        _ => return None,
    })
}

/// The bytes that Python's `path.write_text(text)` writes: on Windows each line ends in two letters there. Not for what Python writes with
/// `write_bytes` or with `newline="\n"`.
pub fn as_text(text: &str) -> Vec<u8> {
    if cfg!(windows) { text.replace('\n', "\r\n").into_bytes() } else { text.as_bytes().to_vec() }
}

/// The text of a file, or Python's words for bytes that are no UTF-8: `data.decode("utf-8")`.
pub fn decoded(data: &[u8]) -> Result<&str, String> {
    std::str::from_utf8(data).map_err(|error| {
        let start = error.valid_up_to();
        let rest = data.get(start..).unwrap_or_default();
        let first = rest.first().copied().unwrap_or_default();
        let length = error.error_len().unwrap_or(rest.len());
        let why = match error.error_len() {
            None => "unexpected end of data",
            Some(_) if matches!(first, 0xc2..=0xf4) => "invalid continuation byte",
            Some(_) => "invalid start byte",
        };
        match length {
            0 | 1 => format!("'utf-8' codec can't decode byte 0x{first:02x} in position {start}: {why}"),
            _ => format!("'utf-8' codec can't decode bytes in position {start}-{}: {why}", start + length - 1),
        }
    })
}

/// A text file as Python's `read_text` gives it: every end of a line is one letter, whichever system wrote it.
pub fn read_text(data: &[u8]) -> Result<String, String> {
    Ok(decoded(data)?.replace("\r\n", "\n").replace('\r', "\n"))
}
