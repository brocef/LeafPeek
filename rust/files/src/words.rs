//! What an error of a file is called and how it reads. LeafPeek shows these words to players and writes them in its logs, so they stay those of Python.

use std::io::{self, ErrorKind};
use std::path::Path;

use python::json::repr_text;

/// `str(error)` of Python's `OSError`: `[Errno 2] No such file or directory: '/a/b'`. Rust's error does not know its path, so it is given.
pub fn said(error: &io::Error, path: &Path) -> String {
    let path = repr_text(&path.to_string_lossy());
    match (error.raw_os_error(), in_memory(error)) {
        (Some(number), _) => format!("[{} {number}] {}: {path}", if cfg!(windows) { "WinError" } else { "Errno" }, reason(error)),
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
    match error.kind() {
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
