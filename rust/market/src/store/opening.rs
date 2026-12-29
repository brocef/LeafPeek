//! Opening the database, whatever state its file is in. Follows `Store.__init__`, `read_only`, `opened` and their helpers.

use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};

use rusqlite::Connection;

use super::{Lacks, Outside, Store, USUAL_WAIT};
use crate::db::{Answer, Db, Trouble};

// `rows` of a listing: how many such rows one picture showed. 0 for a row that the own shop opened with, of an item of which not all rows were read since
// (`Visit::list_stocked`): it is there for the player's last price (`own_listings`) and for `compare`, and is no listing for all else.
// `stocked`: the player's own shops that were seen being stocked and not seen open since. It is no visit and counts nowhere: the next visit of such a shop
// is its opening, also when LeafPeek was started again meanwhile. An older LeafPeek leaves the table alone.
// `counted`: of each record since the own shop's opening was seen, when that was (`opened`), and all that had sold since then as this record knows it, those
// before it included (`sold`: each item, its price for one, and how many). By it two LeafPeeks on one database count a sale once (`Store::shared`).
// `places`: what each place of the shop surely showed last (`Visit::sight`), by which its sales are found: the pages, and of each place its number, item,
// price, bundle, count, whether it is sold and whether it is a stack that sells whole. A visit without it was written by an older LeafPeek.
//
// The text is Python's to the letter: SQLite keeps it in the file.
const SCHEMA: &str = "
create table if not exists visits (id integer primary key, seller text not null, server text, channel integer, map text,
    title text, started real not null, seen real not null, finished integer not null, own integer, pages integer);
create table if not exists listings (visit integer not null references visits(id), name text not null, item_id integer,
    category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null,
    rows integer not null, was real);
create table if not exists sales (visit integer not null references visits(id), name text not null, item_id integer,
    category text, each real not null, items integer not null, time real not null);
create table if not exists checks (visit integer not null references visits(id), name text not null, item_id integer,
    price integer not null, per_bundle integer not null, stats text not null, slots integer not null, improved integer, gender text,
    type text, read real not null, ended real, sold integer not null, slot integer);
create table if not exists slots (visit integer not null references visits(id), slot integer not null, certain integer not null, name text,
    item_id integer, price integer, per_bundle integer, count integer, sold integer, seen real not null, read real,
    primary key (visit, slot));
create table if not exists stocked (seller text not null, server text);
create table if not exists counted (visit integer primary key references visits(id), opened real not null, sold text not null);
create table if not exists places (visit integer primary key references visits(id), pages integer, shown text not null);
create index if not exists sales_by_name on sales(name);
create index if not exists checks_by_name on checks(name);
create index if not exists checks_by_visit on checks(visit);
create index if not exists visits_by_shop on visits(seller, server, finished);
";

/// What the queries find their records by, however many there are. Made after all else, since it is all a database with no room for them lacks. The first
/// does the work of the one dropped after it, which goes at once: it would take the room of the next.
const INDEXES: [&str; 4] = [
    "create index if not exists listings_by_item on listings(name, visit)",
    "drop index if exists listings_by_name",
    "create index if not exists listings_by_visit on listings(visit)",
    "create index if not exists visits_by_seen on visits(seen)",
];

/// The looks at other players' shops whose seller's name did not read, and their rows (`looks`). They are apart from the visits, since every question that finds
/// a shop by its seller would take all of them for one shop. An older LeafPeek leaves both tables alone. Made after all else too, since a full disk refuses them.
const UNNAMED: [&str; 5] = [
    "create table if not exists unnamed (id integer primary key, server text, channel integer, map text, title text not null, started real not null, seen real not null)",
    "create table if not exists unnamed_rows (unnamed integer not null references unnamed(id), name text not null, item_id integer, category text, price integer not null,
    per_bundle integer not null, count integer not null, sold integer not null, rows integer not null)",
    "create index if not exists unnamed_rows_by_item on unnamed_rows(name, unnamed)",
    "create index if not exists unnamed_rows_by_look on unnamed_rows(unnamed)",
    "create index if not exists unnamed_by_seen on unnamed(seen)",
];

/// The columns that the questions about looks read. Without one of them there are no looks.
const OF_LOOKS: [(&str, &[&str]); 2] = [
    ("unnamed", &["channel", "id", "map", "seen", "server", "started", "title"]),
    ("unnamed_rows", &["category", "count", "item_id", "name", "per_bundle", "price", "rows", "sold", "unnamed"]),
];

/// Large sorts: written to a file, as SQLite would, no read that sorts works while the disk is full.
const IN_MEMORY: &str = "pragma temp_store = memory";

/// Columns added after the first databases were made, with their type: added to an older database when it is opened. `own`: 1 the player's own shop, 0
/// another's, null not known. `pages`: how many pages the slots' numbers were counted with, null not known. `slot`: the slot's number in the shop, from 1,
/// null not certain.
const ADDED: [(&str, &str, &str); 3] = [("visits", "own", "integer"), ("visits", "pages", "integer"), ("checks", "slot", "integer")];

/// The columns that the first databases had: without one of them a file is damaged.
const REQUIRED: [(&str, &[&str]); 3] = [
    ("visits", &["channel", "finished", "id", "map", "seen", "seller", "server", "started", "title"]),
    ("listings", &["category", "count", "item_id", "name", "per_bundle", "price", "rows", "sold", "visit", "was"]),
    ("sales", &["category", "each", "item_id", "items", "name", "time", "visit"]),
];

/// Files SQLite keeps beside a database, which belong with it.
const COMPANIONS: [&str; 3] = ["-journal", "-wal", "-shm"];

/// Bytes of the file's header, where bytes 18 and 19 say its journal mode (1 rollback, 2 WAL).
const HEADER: usize = 100;

/// Why a file was not opened.
#[derive(Debug, Clone, PartialEq)]
pub enum OpenError {
    /// It is not a database the Market Analyzer can use. It is moved aside, never deleted.
    Damaged(String),
    Refused(Trouble),
}

impl From<Trouble> for OpenError {
    fn from(trouble: Trouble) -> Self {
        Self::Refused(trouble)
    }
}

/// Why a file was not opened for reading only.
#[derive(Debug, Clone, PartialEq)]
pub enum Closed {
    /// There is no database: no file, or an empty one.
    Missing(String),
    Damaged(String),
    /// It is in WAL mode (or a later format), which a read-only connection could change: SQLite would make its -wal and -shm files beside it. LeafPeek
    /// never sets that mode.
    NotRollbackMode(String),
    /// It has a journal left by an interrupted write, which only a connection that may write can roll back.
    NeedsRecovery(String),
    /// The file itself could not be read.
    Unreadable(String),
    Refused(Trouble),
}

impl From<Trouble> for Closed {
    fn from(trouble: Trouble) -> Self {
        if trouble.needs_recovery() {
            Self::NeedsRecovery(trouble.to_string())
        } else if trouble.is_damage() {
            Self::Damaged(trouble.to_string())
        } else {
            Self::Refused(trouble)
        }
    }
}

fn tables(db: &Db) -> Answer<Vec<String>> {
    db.rows("select name from sqlite_master where type = 'table'", &[], |line| line.name(0))
}

/// The first of the required tables that lacks a column, with the columns it lacks.
fn lacking(db: &Db, tables: &[String]) -> Answer<Option<(&'static str, String)>> {
    for (table, required) in REQUIRED.into_iter().filter(|(table, _)| tables.iter().any(|one| one == table)) {
        let there = db.columns(table)?;
        let missing: Vec<&str> = required.iter().copied().filter(|name| !there.iter().any(|one| one == name)).collect();
        if !missing.is_empty() {
            return Ok(Some((table, missing.join(", "))));
        }
    }
    Ok(None)
}

/// Before the schema, which would fail on a table made without its columns with an error that does not say the file is damaged. Reads every page of the
/// file, so a few hundred megabytes would take about a second. Follows `_check`.
fn check(db: &Db) -> Result<(), OpenError> {
    let found = db.rows("pragma quick_check", &[], |line| line.name(0))?;
    if found != ["ok"] {
        let said = found.first().map_or_else(|| "no answer".to_owned(), |said| said.chars().take(100).collect());
        return Err(OpenError::Damaged(format!("SQLite finds it damaged ({said})")));
    }
    match lacking(db, &tables(db)?)? {
        Some((table, missing)) => Err(OpenError::Damaged(format!("its table {table} has no {missing}"))),
        None => Ok(()),
    }
}

/// A stored world that is no valid text says nothing, and no question that reads it is answered. So its visits have none from now on.
/// Follows `_drop_broken_worlds`.
fn drop_broken_worlds(db: &Db) -> Answer<()> {
    for table in if lacks_looks(db)? { &["visits"][..] } else { &["visits", "unnamed"] } {
        let every = format!("select distinct cast(server as blob) from {table} where server is not null");
        let worlds = db.rows(&every, &[], |line| Ok((line.bytes(0)?, line.text_if_valid(0)?)))?;
        let broken: Vec<Vec<u8>> = worlds.into_iter().filter(|(_, text)| text.is_none()).map(|(raw, _)| raw).collect();
        if !broken.is_empty() {
            let none = format!("update {table} set server = null where cast(server as blob) = ?");
            db.whole(|| broken.iter().try_for_each(|raw| db.change(&none, &[raw]).map(|_| ())))?;
        }
    }
    Ok(())
}

/// Whether either table of the looks, or a column of one, is missing. Then neither is asked.
pub(super) fn lacks_looks(db: &Db) -> Answer<bool> {
    for (table, needed) in OF_LOOKS {
        let there = db.columns(table)?;
        if !needed.iter().all(|name| there.iter().any(|one| one == name)) {
            return Ok(true);
        }
    }
    Ok(false)
}

/// Makes the tables of the looks where they are missing, inside a change of the caller's.
pub(super) fn make_looks(db: &Db) -> Answer<()> {
    UNNAMED.iter().try_for_each(|statement| db.change(statement, &[]).map(|_| ()))
}

/// What was refused only for now is passed over.
fn unless_refused(done: Answer<()>) -> Answer<()> {
    done.or_else(|trouble| if trouble.is_refusal() { Ok(()) } else { Err(trouble) })
}

impl Store {
    /// Opens a file, or makes one, and brings it up to date. `wait`: how many milliseconds another program's lock is waited for.
    pub fn open(path: &Path, wait: u32, outside: Outside) -> Result<Self, OpenError> {
        Self::open_as(path, wait, outside, cfg!(not(target_arch = "wasm32")))
    }

    /// The same. `on_disk`: SQLite reads and writes the file itself; else it works in memory and we write its bytes, as in a browser and in a test of that.
    pub(crate) fn open_as(path: &Path, wait: u32, outside: Outside, on_disk: bool) -> Result<Self, OpenError> {
        let (db, in_files) = connected(path, wait, &outside, on_disk)?;
        let store = Self::up_to_date(db, outside)?;
        store.in_files.replace(in_files);
        store.keep()?;
        Ok(store)
    }

    /// The same for a connection that somebody else opened, as in a test that made tables and rows first.
    pub fn on(connection: Connection, outside: Outside) -> Result<Self, OpenError> {
        Self::up_to_date(Db::with(connection, USUAL_WAIT)?, outside)
    }

    /// In memory for this run alone.
    pub fn in_memory(outside: Outside) -> Result<Self, OpenError> {
        Self::up_to_date(Db::open(Path::new(":memory:"), USUAL_WAIT)?, outside)
    }

    fn up_to_date(db: Db, outside: Outside) -> Result<Self, OpenError> {
        db.run(IN_MEMORY)?;
        check(&db).and_then(|()| Ok(db.run(SCHEMA)?)).map_err(|error| match error {
            OpenError::Refused(trouble) if trouble.is_damage() => OpenError::Damaged(trouble.to_string()),
            other => other,
        })?;
        for (table, name, kind) in ADDED {
            if !db.columns(table)?.iter().any(|one| one == name) {
                match db.run(&format!("alter table {table} add column {name} {kind}")) {
                    // Another program opening the same database added it first
                    Err(trouble) if trouble.is_refusal() && trouble.to_string().contains("duplicate column name") => {}
                    done => done?,
                }
            }
        }
        let stocked = db.rows("select cast(seller as blob), cast(server as blob) from stocked", &[], |line| Ok((line.text_if_valid(0)?, line.text_if_valid(1)?)))?;
        // A visit left open by a crash has its sales already, so the next visit is compared with it
        db.whole(|| db.change("update visits set finished = 1 where finished = 0", &[]))?;
        // No room, or another program holds it: all works without them, only slower
        unless_refused(INDEXES.iter().try_for_each(|index| db.run(index)))?;
        // The same: then the store has no looks until one is written (`write_look`), and every price of the visits is there
        unless_refused(db.whole(|| make_looks(&db)))?;
        // The same: then only the questions that read such a world are refused
        unless_refused(drop_broken_worlds(&db))?;
        let no_looks = lacks_looks(&db)?;
        let store = Self::made(outside, Some(db));
        store.no_looks.set(no_looks);
        store.stocked.replace(stocked.into_iter().filter_map(|(seller, server)| Some((seller?, server))).collect());
        Ok(store)
    }

    /// The database at `path`, opened so that nothing in its folder changes: no file is made, written or removed, and an open visit stays open. It is opened
    /// only in SQLite's rollback mode, read from its header with a plain file read first: a read-only connection to a database in WAL mode makes its -wal and
    /// -shm files. A column added after the first databases were made is read as null where it is missing; nothing is added. Only for a computer with a disk.
    pub fn read_only(path: &Path, outside: Outside) -> Result<Self, Closed> {
        let name = name_of(path);
        if !path.is_file() {
            return Err(Closed::Missing(format!("no database at {}", path.display())));
        }
        let mut header = Vec::new();
        let read = fs::File::open(path).and_then(|file| file.take(HEADER as u64).read_to_end(&mut header));
        read.map_err(|error| Closed::Unreadable(files::said(&error, path)))?;
        if header.is_empty() {
            return Err(Closed::Missing(format!("{name} is empty")));
        }
        if header.len() < HEADER || !header.starts_with(b"SQLite format 3\x00") {
            return Err(Closed::Damaged(format!("{name} is not a database")));
        }
        if header.get(18..20) != Some(&[1, 1]) {
            return Err(Closed::NotRollbackMode(format!("{name} is in a mode this command does not read")));
        }
        let db = Db::read_only(path, USUAL_WAIT)?;
        db.run(IN_MEMORY)?;
        let tables = tables(&db)?;
        // As Python: table by table, first whether it is there, then its columns
        for (table, _) in REQUIRED {
            if !tables.iter().any(|one| one == table) {
                return Err(Closed::Damaged(format!("its table {table} is missing")));
            }
            if let Some((lacks, missing)) = lacking(&db, &[table.to_owned()])? {
                return Err(Closed::Damaged(format!("its table {lacks} has no {missing}")));
            }
        }
        let has = |table: &str, name: &str| db.columns(table).map(|columns| columns.iter().any(|one| one == name));
        let lacks = Lacks { own: !has("visits", "own")?, checks: !(tables.iter().any(|one| one == "slots") && has("checks", "slot")?) };
        let no_looks = lacks_looks(&db)?;
        let mut store = Self::made(outside, Some(db));
        (store.lacks, store.read_only) = (lacks, true);
        store.no_looks.set(no_looks);
        Ok(store)
    }

    /// In memory, in place of a file that cannot be used. Follows `_for_now`.
    fn for_now(outside: Outside) -> Result<Self, OpenError> {
        let store = Self::in_memory(outside)?;
        store.until.set(" until the Market Analyzer stops");
        Ok(store)
    }

    /// In place of a file that another program holds locked: it refuses every read and write as a database does that was locked later, and with the same waits
    /// between two tries (`ask`), until the file can be opened. Follows `_locked`.
    fn locked(path: PathBuf, why: String, outside: Outside) -> Self {
        let store = Self::made(outside, None);
        store.awaited.replace(Some(path));
        store.unread.replace(Some(why));
        store.unread_since.set(Some(store.now()));
        store
    }

    /// Opens the file that was locked at the start, as `opened` would have then, or fails while it still is. Follows `_open_awaited`.
    pub(super) fn open_awaited(&self) -> Answer<()> {
        let Some(path) = self.awaited.borrow().clone() else { return Ok(()) };
        let (usual, short) = self.outside.waits;
        // The lock first, since `opened` reads the whole file before it needs it
        match Db::open(&path, short).and_then(|probe| probe.run("begin immediate")) {
            Err(trouble) if trouble.is_lock() => return Err(trouble), // what else is wrong with the file, `opened` finds and tells
            _ => {}
        }
        let (store, late) = Self::opened(&path, short, self.outside.clone()).map_err(|error| match error {
            OpenError::Damaged(said) => Trouble::refused(said),
            OpenError::Refused(trouble) => trouble,
        })?;
        if store.awaited.borrow().is_some() {
            return Err(Trouble::refused(store.unread().unwrap_or_default()));
        }
        self.late.replace(Some(late));
        self.stocked.replace(store.stocked());
        self.until.set(store.until());
        self.in_files.replace(store.in_files.take());
        self.no_looks.set(store.no_looks.get());
        self.db.replace(store.db.take());
        self.awaited.replace(None);
        self.usual_wait.set(Some(usual)); // as after any refusal, until a write is taken (`unhurry`)
        self.changes.set(self.changes() + 1);
        Ok(())
    }

    /// The store to use, and what to tell the player ("" when all is well). A file that is not a database it can use is moved aside with the files SQLite
    /// keeps beside it, and a new one is begun; if it cannot be moved, it is left as it is and nothing is recorded this run. One that another program holds
    /// locked is waited for: the store says so itself (`unread`). One that cannot be opened for another reason (it may not be read, a folder is in its place) is
    /// left as it is, and nothing is recorded this run. A new database is begun only once every file of the old one has moved: begun beside the old one's
    /// journal, it would have that journal played back into it.
    ///
    /// It fails only where not even a database in memory can be made.
    pub fn opened(path: &Path, wait: u32, outside: Outside) -> Result<(Self, String), OpenError> {
        let name = name_of(path);
        let again = "nothing is saved until the Market Analyzer starts again";
        match Self::open(path, wait, outside.clone()) {
            Ok(store) => return Ok((store, String::new())),
            Err(OpenError::Damaged(_)) => {}
            Err(OpenError::Refused(trouble)) if trouble.is_lock() => return Ok((Self::locked(path.to_owned(), trouble.to_string(), outside), String::new())),
            Err(OpenError::Refused(trouble)) => return Ok((Self::for_now(outside)?, format!("{name} could not be opened ({trouble}); {again}"))),
        }
        let kept = match plugin::set_aside(&*outside.files, path, &COMPANIONS) {
            Ok(kept) => name_of(&kept),
            Err(error) => {
                let why = files::said(&error, path);
                return Ok((Self::for_now(outside)?, format!("{name} is damaged and could not be moved aside ({why}); it is left as it is, and {again}")));
            }
        };
        Ok(match Self::open(path, wait, outside.clone()) {
            Ok(store) => (store, format!("{name} could not be read, so a new one was begun; the old one is kept as {kept}")),
            Err(OpenError::Damaged(why)) => (Self::for_now(outside)?, not_begun(&name, &kept, &why)),
            Err(OpenError::Refused(trouble)) => (Self::for_now(outside)?, not_begun(&name, &kept, &trouble.to_string())),
        })
    }

    /// Where there is no disk, the file's bytes go to where the browser keeps LeafPeek's folder. On a computer SQLite has written them itself.
    pub(super) fn keep(&self) -> Answer<()> {
        let Some(path) = self.in_files.borrow().clone() else { return Ok(()) };
        let write = |bytes: &[u8]| self.outside.files.write(&path, bytes).map_err(|error| Trouble::refused(files::said(&error, &path)));
        self.db.borrow_mut().as_mut().map_or(Ok(()), |db| db.with_bytes(write)?)
    }

    /// Lets go of the file.
    pub fn close(&self) {
        self.db.replace(None);
    }
}

fn not_begun(name: &str, kept: &str, why: &str) -> String {
    format!("{name} could not be read and is kept as {kept}; a new one could not be begun ({why}), so nothing is saved until the Market Analyzer starts again")
}

/// A connection with the file, and its path where its bytes have to be written by us (`Store::open_as`).
fn connected(path: &Path, wait: u32, outside: &Outside, on_disk: bool) -> Answer<(Db, Option<PathBuf>)> {
    if on_disk {
        return Ok((Db::open(path, wait)?, None));
    }
    let db = Db::open(Path::new(":memory:"), wait)?;
    if outside.files.exists(path) {
        let bytes = outside.files.read(path).map_err(|_| Trouble::cannot_open())?;
        if !bytes.is_empty() {
            return Ok((db.filled(&bytes)?, Some(path.to_owned())));
        }
    }
    Ok((db, Some(path.to_owned())))
}

fn name_of(path: &Path) -> String {
    path.file_name().map(|name| name.to_string_lossy().into_owned()).unwrap_or_default()
}
