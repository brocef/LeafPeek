//! The one database: how it is opened, what statements do with it, and when a statement ends.

use std::sync::Arc;
use std::sync::atomic::{AtomicI64, AtomicU32, Ordering::Relaxed};

use rusqlite::config::DbConfig;
use rusqlite::fallible_iterator::FallibleIterator;
use rusqlite::limits::Limit;
use rusqlite::{Batch, Connection, Statement};

use crate::allowed::Mark;
use crate::answers::Answer;
use crate::pages::{self, Filling, Parts};
use crate::trouble::{Answered, Kind, Trouble};
use crate::values::{LONGEST, Question, statement};

/// Milliseconds since 1970.
pub type Clock = Arc<dyn Fn() -> i64 + Send + Sync>;

/// Milliseconds for each call with statements of the plugin's.
const MOST_TIME: i64 = 5000;
/// Steps of SQLite's between two looks at the clock.
const STEPS: i32 = 20_000;
/// Letters of a pattern for `like` and `glob`. A long one with many `%` is a single step to SQLite, in which nobody looks at the clock.
const PATTERN: i32 = 100;
const FIRST_LINE: &[u8] = b"SQLite format 3\0";
const SHORT: Trouble = Trouble::new(Kind::Damaged, "The file has another length than was said.");

#[derive(Default)]
enum State {
    #[default]
    Nothing,
    /// The file comes in.
    Fills {
        name: String,
        /// None until the first page has said how large a page is.
        db: Option<(Connection, usize)>,
        size: usize,
        came: usize,
        most: usize,
        filling: Box<Filling>,
    },
    Open(Open),
}

struct Open {
    db: Connection,
    parts: Parts,
    /// Within `whole`. SQLite can end a transaction by itself, and then nothing may go on as if it were still open.
    whole: bool,
}

pub struct Store {
    state: State,
    mark: Mark,
    clock: Clock,
    /// When the statement that runs has to end.
    until: Arc<AtomicI64>,
}

const OVER: Trouble = Trouble::new(Kind::Over, "No database is open.");

/// A connection to the file of this name in SQLite's memory. In a browser these are the files that rusqlite brings, and on the computer itself, for the tests, SQLite's own: nothing comes onto the disk. There a file lasts as long as one
/// connection to it.
fn connect(name: &str) -> Answered<Connection> {
    Ok(Connection::open(if cfg!(target_arch = "wasm32") { name.to_owned() } else { format!("file:/{name}?vfs=memdb") })?)
}

/// One of a kit's own pragmas that sets something. What it answers does not matter.
fn set(db: &Connection, words: &str) -> Answered<()> {
    Ok(db.execute_batch(words)?)
}

/// Bytes that the program may have in all (build.rs).
#[cfg(target_arch = "wasm32")]
const MEMORY: usize = 402_653_184;
/// Of them, those for what Rust's side needs beside the file: a question, an answer, checksums, and the few small requests in rusqlite that would end the program when they are refused.
#[cfg(target_arch = "wasm32")]
const FOR_RUST: usize = 16_777_216;
/// And those that SQLite has in any case.
#[cfg(target_arch = "wasm32")]
const FOR_SQLITE: usize = 33_554_432;

/// How large the file may become. SQLite never goes below what it has.
///
/// In a browser the file lies in Rust's part of the memory. So SQLite itself gets what is left beside the largest file, and the file never so much that nothing is left: then not even a deletion would work. SQLite's limit holds for a whole process,
/// so the tests on the computer, which run side by side in one, go without. SQLite takes it only lower and never higher again.
fn set_most(db: &Connection, most: usize) -> Answered<()> {
    #[cfg(target_arch = "wasm32")]
    let most = most.min(MEMORY - FOR_RUST - FOR_SQLITE);
    let pages = (most / pages::page_size(db)?).clamp(1, u32::MAX as usize - 1);
    set(db, &format!("pragma max_page_count = {pages}"))?;
    #[cfg(target_arch = "wasm32")]
    set(db, &format!("pragma hard_heap_limit = {}", (MEMORY - FOR_RUST).saturating_sub(most.max(pages::size(db)?)).max(FOR_SQLITE)))?;
    Ok(())
}

impl Store {
    pub fn new(clock: Clock) -> Self {
        Self { state: State::Nothing, mark: Mark::default(), clock, until: Arc::new(AtomicI64::new(i64::MAX)) }
    }

    /// A file of `size` bytes will come, or none for a new database. It may become `most` bytes large.
    pub fn begin(&mut self, size: usize, most: usize) -> Answered<()> {
        static NEXT: AtomicU32 = AtomicU32::new(0);
        if !matches!(self.state, State::Nothing) {
            return Err(Trouble::refused("A database was begun already."));
        }
        let name = format!("store-{}", NEXT.fetch_add(1, Relaxed));
        self.state = State::Fills { name, db: None, size, came: 0, most, filling: Box::new(Filling::new()) };
        Ok(())
    }

    /// The next bytes of the file, whole pages.
    pub fn add_pages(&mut self, bytes: &[u8]) -> Answered<()> {
        let State::Fills { name, db, size, came, filling, .. } = &mut self.state else { return Err(OVER) };
        if *came + bytes.len() > *size {
            return Err(SHORT);
        }
        if db.is_none() {
            *db = Some(Self::empty(name, bytes)?);
        }
        let Some((db, page)) = db else { return Err(OVER) };
        if !bytes.len().is_multiple_of(*page) {
            return Err(Trouble::refused("These are no whole pages."));
        }
        let mut into = db.prepare_cached("insert into sqlite_dbpage(pgno, data) values (?, ?)")?;
        for one in bytes.chunks_exact(*page) {
            into.execute(((*came / *page + 1) as i64, one))?;
            *came += *page;
        }
        filling.add(bytes)
    }

    /// An empty database whose pages are as large as this file says.
    fn empty(name: &str, begins: &[u8]) -> Answered<(Connection, usize)> {
        let two = begins.get(16..18).and_then(|two| two.first_chunk()).filter(|_| begins.starts_with(FIRST_LINE));
        let page = two.map(|two| if *two == [0, 1] { 65_536 } else { usize::from(u16::from_be_bytes(*two)) });
        let page = page.filter(|page| *page >= 512 && page.is_power_of_two()).ok_or(Trouble::new(Kind::Damaged, "This is no database of SQLite."))?;
        let db = connect(name)?;
        set(&db, &format!("pragma page_size = {page}; pragma journal_mode = off; pragma synchronous = off; pragma cache_size = -2000; begin"))?;
        Ok((db, page))
    }

    /// All pages are in. After an error the database is not open, and nothing else can be asked.
    pub fn open(&mut self) -> Answered<()> {
        let State::Fills { name, db: filled, size, came, most, filling } = std::mem::take(&mut self.state) else { return Err(OVER) };
        if came != size {
            return Err(SHORT);
        }
        if let Some((db, _)) = &filled {
            set(db, "commit")?;
        }
        // Another connection: the one that put the pages in goes on with what it knew of the empty first page. It closes only once the new one is there
        let mut db = connect(&name)?;
        drop(filled);
        if cfg!(not(target_arch = "wasm32")) {
            set(&db, "pragma temp_store = memory")?; // in a browser SQLite is built so
        }
        set(&db, "pragma journal_mode = memory; pragma synchronous = off; pragma locking_mode = exclusive; pragma foreign_keys = off; pragma cache_size = -2000")?;
        // What a plugin deletes is overwritten, such as another player's name. Otherwise SQLite only notes that the room is free, and the old text stays in the player's file
        set(&db, "pragma secure_delete = on")?;
        names_are_text(&db)?;
        db.set_db_config(DbConfig::SQLITE_DBCONFIG_DEFENSIVE, true)?; // from now on nobody can write a page by itself
        db.set_limit(Limit::SQLITE_LIMIT_LENGTH, LONGEST as i32)?;
        db.set_limit(Limit::SQLITE_LIMIT_SQL_LENGTH, LONGEST as i32)?;
        db.set_limit(Limit::SQLITE_LIMIT_LIKE_PATTERN_LENGTH, PATTERN)?;
        set_most(&db, most)?;
        let parts = filling.end(&db)?;
        let (mark, until, clock) = (self.mark.clone(), self.until.clone(), self.clock.clone());
        db.authorizer(Some(move |asked: rusqlite::hooks::AuthContext<'_>| mark.answer(&asked)))?;
        db.progress_handler(STEPS, Some(move || clock() > until.load(Relaxed)))?;
        self.state = State::Open(Open { db, parts, whole: false });
        Ok(())
    }

    fn opened(&mut self) -> Answered<&mut Open> {
        if let State::Open(open) = &mut self.state { Ok(open) } else { Err(OVER) }
    }

    /// What the kit asks for itself. It has no limit of time.
    fn by_the_kit<T>(&mut self, does: impl FnOnce(&mut Open) -> Answered<T>) -> Answered<T> {
        let kit = self.mark.set();
        let done = does(self.opened()?);
        drop(kit);
        done
    }

    /// What a plugin asks for. After some errors SQLite may have ended the transaction by itself, and then the whole is taken back in any case.
    ///
    /// **A plugin's statement is made anew each time** (`prepare`), and never taken from those that are kept ready (`prepare_cached`), which are the kit's alone. One that was kept from before a change to its table says the old names and has the
    /// new values. And for the kit's own, in the same words, SQLite would not ask again who wants it (`allowed.rs`).
    fn by_the_plugin<T>(&mut self, does: impl FnOnce(&Connection) -> Answered<T>) -> Answered<T> {
        self.mark.why(); // only what this call is refused counts
        let until = (self.clock)().saturating_add(MOST_TIME);
        let State::Open(open) = &self.state else { return Err(OVER) };
        if open.whole && open.db.is_autocommit() {
            return Err(Trouble::refused("The whole was taken back already. Nothing more can be done within it."));
        }
        self.until.store(until, Relaxed);
        let mut done = does(&open.db);
        self.until.store(i64::MAX, Relaxed);
        if let Err(trouble) = &mut done
            && let Some(why) = self.mark.why()
        {
            trouble.text = why.into();
        }
        if let Err(Trouble { kind, .. }) = &done
            && kind.ends_the_whole()
        {
            self.by_the_kit(|open| roll_back(&open.db))?;
        }
        done
    }

    /// The same for what changes something: after an error nothing of it is left. By itself SQLite keeps what a statement with `or fail` had done until then, and so does `raise(fail)` in a trigger and `on conflict fail` in a table. The kit
    /// counts no change that failed, so nobody would hand it over.
    fn all_or_none<T>(&mut self, does: impl FnOnce(&Connection) -> Answered<T>) -> Answered<T> {
        let (whole, mark) = (self.opened()?.whole, self.mark.clone());
        self.by_the_plugin(|db| {
            // Kept ready, since they stand around each small change
            let kit_runs = |words: &str| -> Answered<()> {
                let _kit = mark.set();
                db.prepare_cached(words)?.raw_execute()?;
                Ok(())
            };
            kit_runs(if whole { "savepoint kit" } else { "begin" })?;
            let done = does(db).and_then(|given| kit_runs(if whole { "release kit" } else { "commit" }).map(|()| given));
            if done.is_err() && !db.is_autocommit() {
                if whole {
                    kit_runs("rollback to kit").and_then(|()| kit_runs("release kit"))?;
                } else {
                    kit_runs("rollback")?;
                }
            }
            done
        })
    }

    /// SQLite looks through the whole file.
    pub fn check(&mut self) -> Answered<()> {
        self.by_the_kit(|open| {
            let found: String = open.db.query_row("pragma quick_check(1)", [], |row| row.get(0))?;
            if found == "ok" { Ok(()) } else { Err(Trouble { kind: Kind::Damaged, text: found.into() }) }
        })
    }

    /// One statement that only reads. The answer has the names of its columns, and all values one behind the other.
    pub fn ask(&mut self, question: &Question<'_>, answer: &mut Answer) -> Answered<()> {
        self.by_the_plugin(|db| {
            let mut statement = db.prepare(question.sql)?;
            if !statement.readonly() || statement.column_count() == 0 {
                return Err(Trouble::refused("`ask` is for one statement that only reads and gives rows."));
            }
            question.give(&mut statement)?;
            names(&statement, answer)?;
            let (columns, mut rows, mut first) = (statement.column_count(), statement.raw_query(), true);
            while let Some(row) = rows.next()? {
                for at in 0..columns {
                    if !std::mem::take(&mut first) {
                        answer.add(b",")?;
                    }
                    answer.add_value(row.get_ref(at)?)?;
                }
            }
            answer.add(b"]}")
        })
    }

    /// One statement that gives no rows: all of it is done, or nothing. The answer says how many rows it changed, and the number of the last new one; `null` where that is 0, or where JavaScript could not have that number.
    pub fn change(&mut self, question: &Question<'_>, answer: &mut Answer) -> Answered<()> {
        self.all_or_none(|db| {
            let mut statement = db.prepare(question.sql)?;
            if statement.column_count() > 0 {
                return Err(Trouble::refused("`change` is for one statement that gives no rows."));
            }
            question.give(&mut statement)?;
            let before = db.total_changes();
            statement.raw_execute()?;
            // SQLite goes on naming both numbers of a statement before when this one changed nothing, such as `create table` or `insert or ignore`
            let changed = if db.total_changes() == before { 0 } else { db.changes() };
            let last = Some(db.last_insert_rowid()).filter(|last| changed > 0 && last.unsigned_abs() <= crate::values::LARGEST_WHOLE.unsigned_abs());
            answer.add(b"{\"changed\":")?;
            answer.add_json(&changed)?;
            answer.add(b",\"last\":")?;
            answer.add_json(&last)?;
            answer.add(b"}")
        })
    }

    /// One or more statements without values: all or none.
    pub fn run(&mut self, sql: &str) -> Answered<()> {
        let sql = statement(sql)?;
        self.all_or_none(|db| run_all(db, sql))
    }

    pub fn begin_whole(&mut self) -> Answered<()> {
        self.by_the_kit(|open| {
            if open.whole {
                return Err(Trouble::refused("A whole cannot stand within another."));
            }
            set(&open.db, "begin")?;
            open.whole = true;
            Ok(())
        })
    }

    /// Keeps the whole. After an error nothing of it is kept, and it is over.
    pub fn commit_whole(&mut self) -> Answered<()> {
        self.by_the_kit(|open| {
            if !std::mem::take(&mut open.whole) {
                return Err(Trouble::refused("There is no whole."));
            }
            if open.db.is_autocommit() {
                return Err(Trouble::refused("The whole was taken back already."));
            }
            let done = set(&open.db, "commit");
            if done.is_err() {
                roll_back(&open.db)?;
            }
            done
        })
    }

    /// Takes the whole back. It may be gone already.
    pub fn roll_back_whole(&mut self) -> Answered<()> {
        self.by_the_kit(|open| {
            roll_back(&open.db)?;
            open.whole = false;
            Ok(())
        })
    }

    /// How large the file may become.
    pub fn may_become(&mut self, most: usize) -> Answered<()> {
        self.by_the_kit(|open| set_most(&open.db, most))
    }

    /// What the reader does not have (`Parts::look`). Within a transaction SQLite would also show what nobody has committed.
    pub fn look(&mut self, answer: &mut Answer) -> Answered<()> {
        self.by_the_kit(|open| {
            if open.whole || !open.db.is_autocommit() {
                return Err(Trouble::refused("A transaction is open."));
            }
            open.parts.look(&open.db, answer)
        })
    }

    /// The bytes of some of the parts that the look found (`Parts::bytes`).
    pub fn bytes(&mut self, from: usize, many: usize, answer: &mut Answer) -> Answered<()> {
        self.by_the_kit(|open| open.parts.bytes(&open.db, from, many, answer))
    }

    pub fn taken(&mut self) -> Answered<()> {
        self.opened().map(|open| open.parts.taken())
    }

    pub fn not_taken(&mut self) -> Answered<()> {
        self.opened().map(|open| open.parts.not_taken())
    }

    /// Bytes of the file now, and whether a transaction is open.
    pub fn size(&mut self, answer: &mut Answer) -> Answered<()> {
        self.by_the_kit(|open| {
            answer.add_number(pages::size(&open.db)?)?;
            answer.add_number(usize::from(!open.db.is_autocommit()))
        })
    }

    /// The file as SQLite itself writes it in one piece, for the tests to compare with.
    #[cfg(not(target_arch = "wasm32"))]
    pub fn whole_file(&mut self) -> Option<Vec<u8>> {
        if let State::Open(open) = &mut self.state { open.db.serialize("main").ok().map(|all| all.to_vec()) } else { None }
    }
}

/// rusqlite ends the program at a column whose name is no valid UTF-8. Every name stands in the statement that made its table or view, so each of these has to be
/// valid as a whole, also in a comment or a value within it. That refuses more than it must, but LeafPeek never made such a file. Later none can come in: a plugin's statement is valid text.
fn names_are_text(db: &Connection) -> Answered<()> {
    let mut statement = db.prepare("select sql from sqlite_schema where sql is not null")?;
    let mut rows = statement.query([])?;
    while let Some(row) = rows.next()? {
        std::str::from_utf8(row.get_ref(0)?.as_bytes()?)
            .map_err(|_| Trouble::new(Kind::Damaged, "A statement that made one of its tables, views, indexes or triggers is no valid UTF-8."))?;
    }
    Ok(())
}

fn roll_back(db: &Connection) -> Answered<()> {
    if db.is_autocommit() { Ok(()) } else { set(db, "rollback") }
}

fn run_all(db: &Connection, sql: &str) -> Answered<()> {
    let mut all = Batch::new(db, sql);
    while let Some(mut statement) = all.next()? {
        if statement.parameter_count() > 0 {
            return Err(Trouble::refused("`run` takes no values. `change` does."));
        }
        let mut rows = statement.raw_query();
        while rows.next()?.is_some() {}
        if db.is_autocommit() {
            return Err(Trouble::refused("A statement took everything back."));
        }
    }
    Ok(())
}

/// Begins the answer to a question. Two columns of one name would be one in a row's object.
fn names(statement: &Statement<'_>, answer: &mut Answer) -> Answered<()> {
    answer.add(b"{\"columns\":[")?;
    for at in 0..statement.column_count() {
        let name = statement.column_name(at)?;
        for before in 0..at {
            if statement.column_name(before)? == name {
                return Err(Trouble::refused("Two columns of the answer have the same name. Give one another name with `as`."));
            }
        }
        if at > 0 {
            answer.add(b",")?;
        }
        answer.add_json(name)?;
    }
    answer.add(b"],\"values\":[")
}

#[cfg(test)]
mod tests {
    #![allow(clippy::unwrap_used)]

    use super::*;

    /// The second guard, behind the one that asks who wants to write: no statement writes a page by itself, not even one of the kit's.
    #[test]
    fn after_opening_nobody_writes_a_page_by_itself() {
        let mut store = Store::new(Arc::new(|| 0));
        store.begin(0, 1_000_000).unwrap();
        store.open().unwrap();
        store.run("create table a(b)").unwrap();
        store.by_the_kit(|open| set(&open.db, "select data from sqlite_dbpage")).unwrap();
        assert!(store.by_the_kit(|open| set(&open.db, "insert into sqlite_dbpage(pgno, data) values (2, zeroblob(4096))")).is_err());
    }
}
