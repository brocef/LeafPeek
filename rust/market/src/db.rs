//! The connection with SQLite: questions, changes and transactions as Python's `sqlite3` makes them, so that both versions take and leave the
//! database's lock at the same moments. Two LeafPeeks may write to one database at once, one of them in Python.

use std::fmt;
use std::path::Path;
use std::time::Duration;

use rusqlite::types::ValueRef;
use rusqlite::{Connection, OpenFlags, ToSql, ffi};

use crate::field::Field;

/// Statements that are kept ready, as many as Python keeps.
const READY: usize = 128;

/// Why the records gave no answer.
#[derive(Debug, Clone, PartialEq)]
pub enum Trouble {
    /// SQLite refused: another program holds the database, the disk is full, the file is damaged, or anything else that it says.
    Database {
        /// SQLite's number for it, with the details in the higher bits.
        code: i32,
        said: String,
    },
    /// A record holds something that cannot be reckoned with, such as a text for a price. Python stops with a `TypeError` or its like there.
    Broken(&'static str),
}

pub type Answer<T> = Result<T, Trouble>;

impl Trouble {
    /// As Python's own refusals that carry no number of SQLite.
    pub fn refused(said: impl Into<String>) -> Self {
        Self::Database { code: ffi::SQLITE_ERROR, said: said.into() }
    }

    /// SQLite's words for a file that it cannot open, which name no path.
    pub fn cannot_open() -> Self {
        Self::Database { code: ffi::SQLITE_CANTOPEN, said: "unable to open database file".to_owned() }
    }

    /// Whether the database only cannot be used now, which can be over soon: what Python raises as `sqlite3.OperationalError`.
    pub fn is_refusal(&self) -> bool {
        matches!(self, Self::Database { code, .. } if matches!(
            code & 0xFF,
            ffi::SQLITE_ERROR
                | ffi::SQLITE_PERM
                | ffi::SQLITE_ABORT
                | ffi::SQLITE_BUSY
                | ffi::SQLITE_LOCKED
                | ffi::SQLITE_READONLY
                | ffi::SQLITE_INTERRUPT
                | ffi::SQLITE_IOERR
                | ffi::SQLITE_FULL
                | ffi::SQLITE_CANTOPEN
                | ffi::SQLITE_PROTOCOL
                | ffi::SQLITE_EMPTY
                | ffi::SQLITE_SCHEMA
        ))
    }

    /// Whether another program holds the database. Follows `_is_lock`.
    pub fn is_lock(&self) -> bool {
        matches!(self, Self::Database { code, .. } if matches!(code & 0xFF, ffi::SQLITE_BUSY | ffi::SQLITE_LOCKED))
    }

    /// Whether SQLite says of the file that it is no database, or a broken one. Follows `DAMAGED`, which knows no details.
    pub fn is_damage(&self) -> bool {
        matches!(self, Self::Database { code, .. } if matches!(*code, ffi::SQLITE_NOTADB | ffi::SQLITE_CORRUPT))
    }

    /// Whether a journal of an interrupted write would have to be rolled back, which a connection for reading alone cannot do.
    pub fn needs_recovery(&self) -> bool {
        matches!(self, Self::Database { code: ffi::SQLITE_READONLY_ROLLBACK, .. })
    }
}

impl fmt::Display for Trouble {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Database { said, .. } => to.write_str(said),
            Self::Broken(why) => to.write_str(why),
        }
    }
}

impl std::error::Error for Trouble {}

impl From<rusqlite::Error> for Trouble {
    fn from(error: rusqlite::Error) -> Self {
        let said = error.to_string();
        match error {
            // rusqlite adds the path here, which Python does not say
            rusqlite::Error::SqliteFailure(code, _) if code.extended_code.get() & 0xFF == ffi::SQLITE_CANTOPEN => Self::cannot_open(),
            rusqlite::Error::SqliteFailure(code, message) => Self::Database { code: code.extended_code.get(), said: message.unwrap_or(said) },
            rusqlite::Error::SqlInputError { error, msg, .. } => Self::Database { code: error.extended_code.get(), said: msg },
            _ => Self::Database { code: ffi::SQLITE_MISUSE, said },
        }
    }
}

/// A row of an answer.
pub struct Line<'a>(&'a rusqlite::Row<'a>);

impl Line<'_> {
    fn raw(&self, at: usize) -> Answer<ValueRef<'_>> {
        Ok(self.0.get_ref(at)?)
    }

    fn decoded(&self, at: usize, bytes: &[u8]) -> Answer<String> {
        std::str::from_utf8(bytes).map(str::to_owned).map_err(|_| {
            let column = self.0.as_ref().column_name(at).unwrap_or_default();
            Trouble::refused(format!("Could not decode to UTF-8 column '{column}' with text '{}'", String::from_utf8_lossy(bytes)))
        })
    }

    /// Whatever stands there. A text that is no valid one refuses the question, as in Python.
    pub fn field(&self, at: usize) -> Answer<Field> {
        Ok(match self.raw(at)? {
            ValueRef::Null => Field::Null,
            ValueRef::Integer(number) => Field::Int(number),
            ValueRef::Real(number) => Field::Real(number),
            ValueRef::Text(bytes) => Field::Text(self.decoded(at, bytes)?),
            ValueRef::Blob(bytes) => Field::Text(String::from_utf8_lossy(bytes).into_owned()),
        })
    }

    /// The same, where a text that is no valid one is given with signs in place of what cannot be read.
    pub fn whatever(&self, at: usize) -> Answer<Field> {
        Ok(match self.raw(at)? {
            ValueRef::Text(bytes) => Field::Text(String::from_utf8_lossy(bytes).into_owned()),
            _ => self.field(at)?,
        })
    }

    pub fn text(&self, at: usize) -> Answer<Option<String>> {
        match self.field(at)? {
            Field::Null => Ok(None),
            Field::Text(text) => Ok(Some(text)),
            Field::Int(number) => Ok(Some(number.to_string())),
            Field::Real(number) => Ok(Some(python::json::repr_number(number))),
        }
    }

    /// A text of a column that is never empty.
    pub fn name(&self, at: usize) -> Answer<String> {
        Ok(self.text(at)?.unwrap_or_default())
    }

    /// A text read as its bytes, None where it is no valid one. Follows `_text`.
    pub fn text_if_valid(&self, at: usize) -> Answer<Option<String>> {
        Ok(match self.raw(at)? {
            ValueRef::Text(bytes) | ValueRef::Blob(bytes) => std::str::from_utf8(bytes).ok().map(str::to_owned),
            _ => None,
        })
    }

    /// The bytes of a text or of what was cast to a blob.
    pub fn bytes(&self, at: usize) -> Answer<Vec<u8>> {
        Ok(match self.raw(at)? {
            ValueRef::Text(bytes) | ValueRef::Blob(bytes) => bytes.to_vec(),
            _ => Vec::new(),
        })
    }

    pub fn whole_or_none(&self, at: usize) -> Answer<Option<i64>> {
        match self.raw(at)? {
            ValueRef::Null => Ok(None),
            ValueRef::Integer(number) => Ok(Some(number)),
            _ => Err(Trouble::Broken("a record holds something else where a whole number belongs")),
        }
    }

    pub fn whole(&self, at: usize) -> Answer<i64> {
        self.whole_or_none(at)?.ok_or(Trouble::Broken("a record lacks a whole number"))
    }

    pub fn number_or_none(&self, at: usize) -> Answer<Option<f64>> {
        match self.raw(at)? {
            ValueRef::Null => Ok(None),
            ValueRef::Integer(number) => Ok(Some(number as f64)),
            ValueRef::Real(number) => Ok(Some(number)),
            _ => Err(Trouble::Broken("a record holds something else where a number belongs")),
        }
    }

    pub fn number(&self, at: usize) -> Answer<f64> {
        self.number_or_none(at)?.ok_or(Trouble::Broken("a record lacks a number"))
    }

    /// Whether Python takes what stands there for true.
    pub fn truth(&self, at: usize) -> Answer<bool> {
        Ok(match self.raw(at)? {
            ValueRef::Null => false,
            ValueRef::Integer(number) => number != 0,
            ValueRef::Real(number) => number != 0.0,
            ValueRef::Text(bytes) | ValueRef::Blob(bytes) => !bytes.is_empty(),
        })
    }
}

/// What a question asks for with its question marks.
pub type Given<'a> = &'a [&'a dyn ToSql];

#[derive(Debug)]
pub struct Db(Connection);

impl Db {
    /// Opens a file, or makes it. `:memory:` is a database that lasts as long as this. `wait`: how many milliseconds another program's lock is waited for.
    pub fn open(path: &Path, wait: u32) -> Answer<Self> {
        if path != Path::new(":memory:") {
            system::keep_out::write(path).map_err(|why| Trouble::refused(why.to_string()))?;
        }
        Self::with(Connection::open_with_flags(path, OpenFlags::SQLITE_OPEN_READ_WRITE | OpenFlags::SQLITE_OPEN_CREATE)?, wait)
    }

    /// Opens a file so that nothing in its folder can change.
    pub fn read_only(path: &Path, wait: u32) -> Answer<Self> {
        Self::with(Connection::open_with_flags(path, OpenFlags::SQLITE_OPEN_READ_ONLY)?, wait)
    }

    pub fn with(connection: Connection, wait: u32) -> Answer<Self> {
        connection.busy_timeout(Duration::from_millis(wait.into()))?;
        connection.set_prepared_statement_cache_capacity(READY);
        let db = Self(connection);
        // The SQLite that rusqlite builds checks references between tables, which Python's does not.
        db.run("pragma foreign_keys = off")?;
        Ok(db)
    }

    #[cfg(feature = "proof")]
    pub fn connection(&self) -> &Connection {
        &self.0
    }

    /// Gives `take` the bytes of the whole database, as its file would have them. They are no copy where SQLite has them in one piece, as after `filled`:
    /// a year's records are more than 100 MB, and in a browser the memory that LeafPeek once used is never given back.
    pub fn with_bytes<T>(&mut self, take: impl FnOnce(&[u8]) -> T) -> Answer<T> {
        Ok(take(&self.0.serialize("main")?))
    }

    /// A database in memory, with these bytes of a file in place of what it had. Whether they are a database shows at the first question.
    pub fn filled(mut self, bytes: &[u8]) -> Answer<Self> {
        self.0.deserialize_read_exact("main", bytes, bytes.len(), false)?;
        Ok(self)
    }

    /// How many milliseconds another program's lock is waited for.
    pub fn wait(&self) -> Answer<u32> {
        let found = self.rows("pragma busy_timeout", &[], |line| line.whole(0))?;
        Ok(found.first().and_then(|wait| u32::try_from(*wait).ok()).unwrap_or(0))
    }

    pub fn set_wait(&self, wait: u32) -> Answer<()> {
        Ok(self.0.busy_timeout(Duration::from_millis(wait.into()))?)
    }

    /// The names of a table's columns; none where there is no such table.
    pub fn columns(&self, table: &str) -> Answer<Vec<String>> {
        self.rows(&format!("pragma table_info({table})"), &[], |line| line.name(1))
    }

    /// Statements without an answer, one after the other, each a transaction of its own. Follows `executescript`, and `execute` of what is no change
    /// of rows.
    pub fn run(&self, statements: &str) -> Answer<()> {
        Ok(self.0.execute_batch(statements)?)
    }

    /// The rows that a question gives, read by `read`. The outer refusal is one of the question itself, for which Python's `execute` raises; the inner
    /// one comes while the rows are taken.
    pub fn question<T>(&self, query: &str, given: Given, mut read: impl FnMut(&Line) -> Answer<T>) -> Answer<Answer<Vec<T>>> {
        let mut statement = self.0.prepare_cached(query)?;
        let mut rows = statement.query(given)?;
        let mut found = Vec::new();
        match rows.next()? {
            Some(row) => match read(&Line(row)) {
                Ok(one) => found.push(one),
                Err(trouble) => return Ok(Err(trouble)),
            },
            None => return Ok(Ok(found)),
        }
        Ok(loop {
            match rows.next() {
                Ok(Some(row)) => match read(&Line(row)) {
                    Ok(one) => found.push(one),
                    Err(trouble) => break Err(trouble),
                },
                Ok(None) => break Ok(found),
                Err(error) => break Err(error.into()),
            }
        })
    }

    /// The same, where it does not matter when it was refused.
    pub fn rows<T>(&self, query: &str, given: Given, read: impl FnMut(&Line) -> Answer<T>) -> Answer<Vec<T>> {
        self.question(query, given, read)?
    }

    /// Changes rows, and says how many. As Python does, it begins a transaction first where none is open, and that alone takes no lock.
    pub fn change(&self, statement: &str, given: Given) -> Answer<usize> {
        if self.0.is_autocommit() {
            self.run("BEGIN ")?;
        }
        Ok(self.0.prepare_cached(statement)?.execute(given)?)
    }

    /// The number that the last new row got.
    pub fn last_number(&self) -> i64 {
        self.0.last_insert_rowid()
    }

    /// Does all of `work` or nothing: its changes are kept when it ends well, and taken back when it does not. Follows Python's `with connection:`.
    pub fn whole<T>(&self, work: impl FnOnce() -> Answer<T>) -> Answer<T> {
        let done = work().and_then(|given| {
            if !self.0.is_autocommit() {
                self.run("COMMIT")?;
            }
            Ok(given)
        });
        if done.is_err() && !self.0.is_autocommit() {
            // What went wrong is told; that it could not be taken back would hide it
            let _ = self.run("ROLLBACK");
        }
        done
    }
}
