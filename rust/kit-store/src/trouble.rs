//! Why a call failed.

use std::borrow::Cow;
use std::str::Utf8Error;

use rusqlite::{Error, ErrorCode, ffi, types::FromSqlError};

/// The number that JavaScript gets. 0 stands for a call that went well.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[repr(u32)]
pub enum Kind {
    /// A wrong statement, a wrong value, or something that is not allowed.
    Refused = 1,
    /// The database would become larger than it may.
    Full = 2,
    /// A statement took longer than it may.
    TooLong = 3,
    /// Too much memory, or an answer that is too large.
    TooMuch = 4,
    /// It is no database, or a page is wrong.
    Damaged = 5,
    /// Nothing is open.
    Over = 6,
}

impl Kind {
    /// Whether SQLite may have ended a transaction by itself. Then all of it is taken back.
    pub fn ends_the_whole(self) -> bool {
        matches!(self, Self::Full | Self::TooLong | Self::TooMuch)
    }
}

#[derive(Debug)]
pub struct Trouble {
    pub kind: Kind,
    /// For a person. It never holds a value that the plugin gave.
    pub text: Cow<'static, str>,
}

pub type Answered<T> = Result<T, Trouble>;

impl Trouble {
    pub const fn new(kind: Kind, text: &'static str) -> Self {
        Self { kind, text: Cow::Borrowed(text) }
    }

    pub const fn refused(text: &'static str) -> Self {
        Self::new(Kind::Refused, text)
    }

    /// It needs no memory to be made.
    pub const fn no_memory() -> Self {
        Self::new(Kind::TooMuch, "There is not enough memory for this.")
    }
}

fn kind_of(error: ffi::Error) -> Kind {
    match error.code {
        ErrorCode::DiskFull => Kind::Full,
        ErrorCode::OperationInterrupted => Kind::TooLong,
        ErrorCode::OutOfMemory | ErrorCode::TooBig => Kind::TooMuch,
        ErrorCode::DatabaseCorrupt | ErrorCode::NotADatabase => Kind::Damaged,
        _ if error.extended_code.get() == ffi::SQLITE_IOERR_NOMEM => Kind::TooMuch,
        _ => Kind::Refused,
    }
}

impl From<Error> for Trouble {
    fn from(error: Error) -> Self {
        match error {
            // Each statement of a plugin's stands within a transaction of the kit's, of which its author knows nothing
            Error::SqliteFailure(_, Some(text)) if text.starts_with("cannot VACUUM") => Self::refused("`vacuum` is not allowed. The room of deleted rows is used again without it"),
            // SQLite's words are "string or blob too big", without how large or what to do
            Error::SqliteFailure(error, _) | Error::SqlInputError { error, .. } if error.code == ErrorCode::TooBig => {
                Self::new(Kind::TooMuch, "a text or a row would have more than 1,000,000 bytes. Divide it into several rows.")
            }
            // rusqlite's own words for these would hold the whole statement
            Error::SqlInputError { error, msg, .. } => Self { kind: kind_of(error), text: msg.into() },
            Error::SqliteFailure(error, text) => Self { kind: kind_of(error), text: text.map_or(Cow::Borrowed("SQLite could not do this."), Cow::Owned) },
            Error::MultipleStatement => Self::refused("There is more than one statement. Only `run` takes several."),
            Error::Empty => Self::refused("There is no statement."),
            _ => Self::refused("SQLite could not do this."),
        }
    }
}

impl From<Utf8Error> for Trouble {
    fn from(_: Utf8Error) -> Self {
        Self::refused("A text is no valid UTF-8.")
    }
}

impl From<FromSqlError> for Trouble {
    fn from(_: FromSqlError) -> Self {
        Self::refused("SQLite gave a value of another kind.")
    }
}
