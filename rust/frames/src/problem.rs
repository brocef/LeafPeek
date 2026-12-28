//! What can go wrong with a recording. Python has an error of its own class for each, and which it is decides who goes on after it.

use std::fmt;
use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};

use files::{reason, said};

/// Written out it is Python's text of the error.
#[derive(Debug)]
pub enum Problem {
    /// This is not a recording, or a damaged one: `RecordingError`.
    Recording(String),
    /// Another value that is not what it should be, such as a text that is no JSON: `ValueError`.
    Value(String),
    /// There is something already, or not the folder that should be there: `FileExistsError` with words of LeafPeek's own.
    Exists(String),
    /// The system refused something with this file: `OSError`.
    File(PathBuf, io::Error),
    /// What Python stops with and nobody expects, such as a recording's entry without its time (`KeyError`).
    Fault(String),
    /// LeafPeek itself broke off (`types::broke`), and where.
    Broke(String),
}

impl Problem {
    /// For an error of the system with this file.
    pub fn with(path: &Path) -> impl FnOnce(io::Error) -> Self + '_ {
        move |error| Self::File(path.to_path_buf(), error)
    }

    /// `FileExistsError`
    pub fn is_exists(&self) -> bool {
        matches!(self, Self::Exists(_)) || matches!(self, Self::File(_, error) if files::meant(error) == ErrorKind::AlreadyExists)
    }

    /// `OSError`, of which `FileExistsError` is one kind.
    pub fn is_file(&self) -> bool {
        matches!(self, Self::Exists(_) | Self::File(..))
    }

    pub fn is_broke(&self) -> bool {
        matches!(self, Self::Broke(_))
    }

    /// There is no room left on the disk, or none for this user.
    pub fn is_full(&self) -> bool {
        matches!(self, Self::File(_, error) if matches!(error.kind(), ErrorKind::StorageFull | ErrorKind::QuotaExceeded))
    }

    /// `error.strerror or error`: without the path.
    pub fn reason(&self) -> String {
        if let Self::File(_, error) = self { reason(error) } else { self.to_string() }
    }
}

impl fmt::Display for Problem {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Recording(text) | Self::Value(text) | Self::Exists(text) | Self::Fault(text) | Self::Broke(text) => to.write_str(text),
            // Writing into an open file knows no path in Python, and a full disk is met there
            Self::File(_, error) if error.kind() == ErrorKind::StorageFull => match error.raw_os_error() {
                Some(number) => write!(to, "[Errno {number}] {}", reason(error)),
                None => to.write_str(&reason(error)),
            },
            Self::File(path, error) => to.write_str(&said(error, path)),
        }
    }
}

impl std::error::Error for Problem {}
