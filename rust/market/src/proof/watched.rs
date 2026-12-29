//! Watches the file of a plugin that runs: which rows are gone and new. For the book `rust/books/market-played.jsonl.gz`.

use std::path::Path;

use super::evening::{Tables, changed, tables, told};
use crate::db::Db;

pub struct Watched {
    file: Db,
    /// SQLite's own count of what others wrote, so that nothing is read while nothing changed.
    version: Option<i64>,
    known: Tables,
}

impl Watched {
    /// `file`: the database, which must be there.
    pub fn new(file: &Path) -> Result<Self, String> {
        Ok(Self { file: Db::read_only(file, crate::store::USUAL_WAIT).map_err(|why| why.to_string())?, version: None, known: Tables::new() })
    }

    /// The rows of every table that are gone and new since the last time, each with its number first. None where nothing changed.
    pub fn changes(&mut self) -> Result<Option<types::Json>, String> {
        let said = |why: crate::db::Trouble| why.to_string();
        let version = self.file.rows("pragma data_version", &[], |line| line.whole(0)).map_err(said)?.first().copied();
        if version == self.version && version.is_some() {
            return Ok(None);
        }
        self.version = version;
        let rows = tables(&self.file).map_err(said)?;
        let after = rows.into_iter().map(|(table, rows)| (table, rows.into_iter().map(|row| row.into_iter().map(told).collect()).collect())).collect();
        let found = changed(&self.known, &after);
        self.known = after;
        Ok(Some(found).filter(|found| found.object().is_some_and(|tables| !tables.is_empty())))
    }
}
