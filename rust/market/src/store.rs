//! Where the Market Analyzer keeps its visits, listings and sales: an SQLite database on a file in the plugin's data folder, or in memory for a run
//! only. Seller names and shop titles are other players' words, so they stay here, never in the repository or the plugin's log. Follows `store.py`,
//! with the same statements, since a LeafPeek in Python may use the same file before, afterwards and at the same time.
//!
//! - `opening` opens a file, brings an older one up to date, and says what became of one that cannot be used.
//! - `writing` writes a visit, and sees to it that two LeafPeeks on one database count a sale once.
//! - `earlier` gives what the shop's visits before this one saw.
//! - `reading` gives the listings and sales that prices are made from.
//! - `unnamed` writes and gives the shops of other players whose seller's name did not read.

mod earlier;
mod opening;
mod reading;
mod unnamed;
mod writing;

use std::cell::{Cell, RefCell};
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet};
use std::fmt;
use std::path::PathBuf;
use std::rc::Rc;
use std::sync::Arc;

pub use crate::db::{Answer, Trouble};
use files::Files;
pub use opening::{Closed, OpenError};
pub(crate) use reading::each;
pub use reading::{CheckedListing, InPlaces, Item, Listing, Noticed, OwnRow, SoldPiece};

use crate::db::{Db, Given, Line};
use crate::names::{APART, ByName, Name, Names};
use crate::visits::WRITE_EVERY;
use crate::worlds::{Worlds, counts_for};

/// Milliseconds another program's lock is waited for at most.
pub const USUAL_WAIT: u32 = 5000;
/// The same after `Store::hurry`.
pub const SHORT_WAIT: u32 = 1000;

/// What the queries take of one name's records, as `Name` has them.
const SUMMED: &str = "min(l.item_id), max(l.item_id), max(coalesce(l.category, '')), max(v.seen), count(*), sum(l.rows)";

/// What the store needs from outside.
#[derive(Clone)]
pub struct Outside {
    /// The time now, in seconds since 1970.
    pub clock: Rc<dyn Fn() -> f64>,
    pub files: Arc<dyn Files>,
    /// How many of the newest visits stand by themselves in memory: `names::APART`, and fewer in a test.
    pub apart: usize,
    /// How long another program's lock is waited for: `USUAL_WAIT` and `SHORT_WAIT`, and less in a test.
    pub waits: (u32, u32),
}

impl Outside {
    pub fn new(clock: Rc<dyn Fn() -> f64>, files: Arc<dyn Files>) -> Self {
        Self { clock, files, apart: APART, waits: (USUAL_WAIT, SHORT_WAIT) }
    }
}

impl fmt::Debug for Outside {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        to.debug_struct("Outside").field("files", &self.files).field("apart", &self.apart).finish_non_exhaustive()
    }
}

/// A shop, by its seller and world.
pub type Shop = (String, Option<String>);

/// The records. The plugin and its web page both ask it, so everything is done through a shared reference.
#[derive(Debug)]
pub struct Store {
    outside: Outside,
    /// None while the file is held by another program since the start (`awaited`).
    db: RefCell<Option<Db>>,
    awaited: RefCell<Option<PathBuf>>,
    /// Where the file lies for SQLite that has no disk: its bytes are written there after each change.
    in_files: RefCell<Option<PathBuf>>,
    /// Why they could not be written there last, though the database here has the changes (`Store::kept`).
    unkept: RefCell<Option<String>>,
    until: Cell<&'static str>,
    late: RefCell<Option<String>>,
    stocked: RefCell<BTreeSet<Shop>>,
    unread: RefCell<Option<String>>,
    /// When it refused last; None: it is asked at the next read.
    unread_since: Cell<Option<f64>>,
    /// Milliseconds a lock is waited for otherwise, while `hurry` holds.
    usual_wait: Cell<Option<u32>>,
    /// What is kept of all visits, None until they are read, and what SQLite counted of other programs' writes then.
    every: RefCell<Option<Names>>,
    version: Cell<Option<i64>>,
    /// In which worlds each seller was seen, and the same count for these.
    worlds_kept: RefCell<Option<Worlds>>,
    worlds_version: Cell<Option<i64>>,
    /// What the looks say of each item's name, and the same count for it.
    in_looks: RefCell<Option<ByName>>,
    in_looks_version: Cell<Option<i64>>,
    changes: Cell<u64>,
    /// How many of the writes were of each seller.
    written: RefCell<HashMap<String, u64>>,
    /// And how many were looks with each title.
    written_looks: RefCell<HashMap<String, u64>>,
    /// The visits written in this run; the others are of runs before it, or of another LeafPeek on the same database.
    mine: RefCell<HashSet<i64>>,
    /// Which write was each seller's last, the newest at the end.
    last: RefCell<Vec<(String, u64)>>,
    /// The items each seller was ever written with in this run, those of rows since corrected too.
    names: RefCell<HashMap<String, HashSet<String>>>,
    /// What an older file that is only read lacks.
    lacks: Lacks,
    /// Whether it lacks the tables of the looks (`unnamed`): one that is only read, or a disk that was full when it was opened.
    no_looks: Cell<bool>,
    read_only: bool,
    /// Every question so far, for tests of how much is read.
    #[cfg(feature = "proof")]
    asked: RefCell<Vec<String>>,
}

/// The columns and tables that a file for reading only does not have. One that may be written gets them when it is opened.
#[derive(Debug, Clone, Copy, Default)]
struct Lacks {
    /// Whether a visit was in the player's own shop.
    own: bool,
    /// Checks with their slots.
    checks: bool,
}

impl Store {
    fn made(outside: Outside, db: Option<Db>) -> Self {
        Self {
            outside,
            db: RefCell::new(db),
            awaited: RefCell::default(),
            in_files: RefCell::default(),
            unkept: RefCell::default(),
            until: Cell::new(""),
            late: RefCell::default(),
            stocked: RefCell::default(),
            unread: RefCell::default(),
            unread_since: Cell::default(),
            usual_wait: Cell::default(),
            every: RefCell::default(),
            version: Cell::default(),
            worlds_kept: RefCell::default(),
            worlds_version: Cell::default(),
            in_looks: RefCell::default(),
            in_looks_version: Cell::default(),
            changes: Cell::default(),
            written: RefCell::default(),
            written_looks: RefCell::default(),
            mine: RefCell::default(),
            last: RefCell::default(),
            names: RefCell::default(),
            lacks: Lacks::default(),
            no_looks: Cell::default(),
            read_only: false,
            #[cfg(feature = "proof")]
            asked: RefCell::default(),
        }
    }

    /// Said beside what is kept: until when, where no file holds it. "" where one does.
    pub fn until(&self) -> &'static str {
        self.until.get()
    }

    /// The own shops that were being stocked when the file was opened; none when it is only read.
    pub fn stocked(&self) -> BTreeSet<Shop> {
        self.stocked.borrow().clone()
    }

    /// Why the database last refused to be read, until it answers again.
    pub fn unread(&self) -> Option<String> {
        self.unread.borrow().clone()
    }

    /// What there is to tell of a file that was locked at first, once it is open ("" when all is well). It is given once.
    pub fn take_late(&self) -> Option<String> {
        self.late.take()
    }

    /// Counts writes, so that what is built from the store can tell when to build it again.
    pub fn changes(&self) -> u64 {
        self.changes.get()
    }

    fn now(&self) -> f64 {
        (self.outside.clock)()
    }

    /// The connection. There is none only while the file is awaited, and then `ask` refuses first.
    fn with_db<T>(&self, work: impl FnOnce(&Db) -> Answer<T>) -> Answer<T> {
        match &*self.db.borrow() {
            Some(db) => work(db),
            None => Err(Trouble::refused(self.unread().unwrap_or_else(|| "database is locked".to_owned()))),
        }
    }

    /// Does all of `work` or nothing, and keeps the file where there is no disk. That the file could not be kept is no error here: the database has the
    /// change by then, and whoever took it for undone would make it a second time. `kept` tells of it.
    fn whole<T>(&self, work: impl FnOnce(&Db) -> Answer<T>) -> Answer<T> {
        let done = self.with_db(|db| db.whole(|| work(db)))?;
        self.unkept.replace(self.keep().err().map(|trouble| trouble.to_string()));
        Ok(done)
    }

    /// Whether the file holds every change that the database took. Where it does not, only the file is written again, and nothing is done to the records. On a
    /// computer SQLite writes the file itself, and this always holds.
    pub fn kept(&self) -> Answer<()> {
        if self.unkept.borrow().is_some() {
            self.unkept.replace(self.keep().err().map(|trouble| trouble.to_string()));
        }
        self.unkept().map_or(Ok(()), |why| Err(Trouble::refused(why)))
    }

    /// Why the file lacks changes that the database has, as last tried.
    pub fn unkept(&self) -> Option<String> {
        self.unkept.borrow().clone()
    }

    /// A question that is not told of when it is refused, as inside a write.
    fn rows<T>(&self, query: &str, given: Given, read: impl FnMut(&Line) -> Answer<T>) -> Answer<Vec<T>> {
        self.with_db(|db| db.rows(query, given, read))
    }

    /// The same for a question that has one row at most.
    fn row<T>(&self, query: &str, given: Given, read: impl FnMut(&Line) -> Answer<T>) -> Answer<Option<T>> {
        Ok(self.rows(query, given, read)?.into_iter().next())
    }

    /// Every read but those made while the file is opened, which one that was locked at the start is here. When the database refuses one (another program
    /// holds it, say), every read fails at once for `WRITE_EVERY` seconds, without asking: each try can wait for the lock, and the plugin draws nothing
    /// meanwhile. Then the next read asks again. Follows `_ask`.
    fn ask<T>(&self, query: &str, given: Given, read: impl FnMut(&Line) -> Answer<T>) -> Answer<Vec<T>> {
        if let (Some(why), Some(since)) = (self.unread(), self.unread_since.get())
            && (self.now() - since).abs() < WRITE_EVERY
        {
            return Err(Trouble::refused(why));
        }
        #[cfg(feature = "proof")]
        self.asked.borrow_mut().push(query.to_owned());
        let opened = if self.awaited.borrow().is_some() { self.open_awaited() } else { Ok(()) };
        match opened.and_then(|()| self.with_db(|db| db.question(query, given, read))) {
            Ok(found) => {
                self.unread.replace(None);
                found
            }
            Err(trouble) => {
                if trouble.is_refusal() {
                    self.unread.replace(Some(trouble.to_string()));
                    self.unread_since.set(Some(self.now()));
                    self.hurry();
                }
                Err(trouble)
            }
        }
    }

    fn ask_one<T>(&self, query: &str, given: Given, read: impl FnMut(&Line) -> Answer<T>) -> Answer<Option<T>> {
        Ok(self.ask(query, given, read)?.into_iter().next())
    }

    /// One whole number that is always there, as a count.
    fn ask_number(&self, query: &str, given: Given) -> Answer<i64> {
        self.ask_one(query, given, |line| line.whole(0))?.ok_or(Trouble::Broken("a question for a number had no answer"))
    }

    /// Fails while the file has been locked since the start. Else it does nothing.
    pub fn ready(&self) -> Answer<()> {
        if self.awaited.borrow().is_some() { self.can_be_read() } else { Ok(()) }
    }

    fn can_be_read(&self) -> Answer<()> {
        self.ask("select 1 from visits limit 1", &[], |_| Ok(())).map(|_| ())
    }

    /// From now on another program's lock is waited for 1 second at most, not the usual 5. For the tries after a refusal, since the plugin draws nothing
    /// meanwhile, and for the last writes, since the host gives a plugin 2 seconds to end.
    pub fn hurry(&self) {
        if self.usual_wait.get().is_some() || self.db.borrow().is_none() {
            return;
        }
        let usual = self.with_db(|db| db.wait()).unwrap_or(USUAL_WAIT);
        self.usual_wait.set(Some(usual));
        self.set_wait(usual.min(self.outside.waits.1));
    }

    /// A lock is waited for as long as before `hurry` again.
    pub fn unhurry(&self) {
        if self.db.borrow().is_some()
            && let Some(usual) = self.usual_wait.take()
        {
            self.set_wait(usual);
        }
    }

    fn set_wait(&self, wait: u32) {
        // SQLite refuses no such thing on an open connection
        let _ = self.with_db(|db| db.set_wait(wait));
    }

    /// The next read asks the database, however short ago it refused.
    pub fn ask_again(&self) {
        self.unread_since.set(None);
    }

    /// The writes of all sellers but this one: what is built from visits without a seller's own rows stays as it is while only that one's shop is written. A look is
    /// no visit, so its writes do not count.
    pub fn changes_of_others(&self, seller: Option<&str>) -> u64 {
        let own = seller.and_then(|seller| self.written.borrow().get(seller).copied()).unwrap_or(0);
        self.changes() - own - self.written_looks.borrow().values().sum::<u64>()
    }

    /// The writes of all but the looks with this title: what leaves those out stays as it is while only they are written.
    pub fn changes_but_looks(&self, title: Option<&str>) -> u64 {
        self.changes() - title.and_then(|title| self.written_looks.borrow().get(title).copied()).unwrap_or(0)
    }

    /// Whether, since there were so many `changes`, a seller was written who ever had this item. Else the item's records are as they were: what sold is
    /// worked out from all visits of the sellers who had it, also from those without it. A visit written again can have lost its row of the item, so what
    /// this run wrote is remembered, and only of earlier runs the tables are asked.
    pub fn written_of(&self, name: &str, changes: u64) -> Answer<bool> {
        for (seller, last) in self.last.borrow().iter().rev() {
            if *last <= changes {
                return Ok(false);
            }
            if self.names.borrow().get(seller).is_some_and(|names| names.contains(name)) || self.had(seller, name)? {
                return Ok(true);
            }
        }
        Ok(false)
    }

    /// Whether any stored visit of a seller has this item, in its listings, its checks or its slots: each can have one that the others lack.
    pub fn had(&self, seller: &str, name: &str) -> Answer<bool> {
        let query = "select exists (select 1 from visits v cross join slots s on s.visit = v.id where v.seller = ?1 and s.name = ?2)
                         or exists (select 1 from checks c cross join visits v on v.id = c.visit where c.name = ?2 and v.seller = ?1)
                         or exists (select 1 from visits v cross join listings l on l.visit = v.id where v.seller = ?1 and l.name = ?2)";
        Ok(self.ask_number(query, &[&seller, &name])? != 0)
    }

    /// What SQLite counted of other programs' writes. It refuses this too while one holds the database.
    fn others_writes(&self) -> Answer<i64> {
        self.ask_number("pragma data_version", &[])
    }

    /// In which worlds each seller was seen: read once, and again only after another program wrote to the database, as in `with_names`. Every visit that is
    /// saved asks this, so a world or a seller that is no valid text counts as none, whoever wrote it. Follows `_worlds`.
    fn with_worlds<T>(&self, use_them: impl FnOnce(&Worlds) -> T) -> Answer<T> {
        let version = self.others_writes()?;
        if self.worlds_kept.borrow().is_none() || self.worlds_version.get() != Some(version) {
            self.worlds_kept.replace(None);
            let query = "select cast(seller as blob), cast(server as blob), max(id) from visits where server is not null group by seller, server";
            let found = self.ask(query, &[], |line| Ok((line.text_if_valid(0)?, line.text_if_valid(1)?, line.whole(2)?)))?;
            self.worlds_kept.replace(Some(Worlds::new(found.into_iter().filter_map(|(seller, server, number)| Some((seller?, server?, number))))));
            self.worlds_version.set(Some(version));
        }
        Ok(use_them(self.worlds_kept.borrow().as_ref().unwrap_or(&Worlds::default())))
    }

    /// The worlds in which a seller was seen.
    pub fn worlds_of(&self, seller: &str) -> Answer<BTreeSet<String>> {
        self.with_worlds(|worlds| worlds.of(seller))
    }

    /// All worlds that a visit has.
    pub fn worlds(&self) -> Answer<BTreeSet<String>> {
        self.with_worlds(|worlds| worlds.every.clone())
    }

    /// The world of the last visit that has one, None where none has.
    pub fn newest_world(&self) -> Answer<Option<String>> {
        self.with_worlds(|worlds| worlds.newest.clone())
    }

    /// What the visits of one shop can have as their server: a world, None, or both. The shop is that of a visit of `seller` with this `server`, stored or
    /// not. Follows `_servers`.
    fn servers(&self, seller: &str, server: Option<&str>) -> Answer<Vec<Option<String>>> {
        let mut known = self.worlds_of(seller)?;
        known.extend(server.map(str::to_owned));
        let world = counts_for(server, &known).map(str::to_owned);
        let alone = world.is_some() && known.len() == 1;
        Ok(std::iter::once(world).chain(alone.then_some(None)).collect())
    }

    /// What each of these visits has of each name. Follows `_names_of`.
    fn names_of(&self, which: &str, given: Given) -> Answer<BTreeMap<i64, ByName>> {
        let query = format!("select v.id, l.name, {SUMMED} from visits v cross join listings l on l.visit = v.id where l.rows > 0 and {which} group by v.id, l.name");
        let mut found: BTreeMap<i64, ByName> = BTreeMap::new();
        for (visit, name, one) in self.rows(&query, given, |line| Ok((line.whole(0)?, line.name(1)?, summed(line, 2)?)))? {
            found.entry(visit).or_default().insert(name, one);
        }
        Ok(found)
    }

    /// What is kept of all visits. They are read once, and again only after another program wrote to the database, or when a visit is written again so late
    /// that it is summed up already. Each time SQLite is asked for other programs' writes, which it also refuses while one holds the database.
    /// Follows `_all`.
    fn with_names<T>(&self, use_them: impl FnOnce(&Names) -> T) -> Answer<T> {
        let version = self.others_writes()?; // before the visits: what is written meanwhile makes them be read again
        if self.every.borrow().is_none() || self.version.get() != Some(version) {
            self.every.replace(None);
            let apart = self.outside.apart as i64;
            let newest = self.ask("select id from visits order by id desc limit ?", &[&apart], |line| line.whole(0))?;
            let first = newest.last().copied().unwrap_or(0);
            // "not indexed": the records as they lie in the file. By name, as SQLite would take them, takes five times as long
            let query = format!("select l.name, {SUMMED} from listings l not indexed join visits v on v.id = l.visit where v.id < ? and l.rows > 0 group by l.name");
            let older: ByName = self.ask(&query, &[&first], |line| Ok((line.name(0)?, summed(line, 1)?)))?.into_iter().collect();
            let mut theirs = self.names_of("v.id >= ?", &[&first])?;
            let newest = newest.into_iter().map(|visit| (visit, theirs.remove(&visit).unwrap_or_default())).collect();
            let visits = self.ask_number("select count(*) from visits", &[])?;
            self.every.replace(Some(Names::new(older, newest, visits, self.outside.apart)));
            self.version.set(Some(version));
        }
        self.every.borrow().as_ref().map(use_them).ok_or(Trouble::Broken("the sums of the records are gone"))
    }

    /// Every table with its rows, the row's own number first in each, by the table's name. For comparing and for tests.
    pub fn tables(&self) -> Answer<BTreeMap<String, Vec<Vec<crate::field::Field>>>> {
        let names = self.rows("select name from sqlite_master where type = 'table' and name not like 'sqlite_%'", &[], |line| line.name(0))?;
        let mut found = BTreeMap::new();
        for name in names {
            let columns = self.with_db(|db| db.columns(&name))?.len();
            let rows = self.rows(&format!("select rowid, * from \"{name}\" order by rowid"), &[], |line| (0..=columns).map(|at| line.whatever(at)).collect())?;
            found.insert(name, rows);
        }
        Ok(found)
    }

    /// The statements that made each table and index: its type, its name and the text.
    pub fn schema(&self) -> Answer<Vec<[String; 3]>> {
        self.rows("select type, name, sql from sqlite_master where name not like 'sqlite_%' order by name", &[], |line| Ok([line.name(0)?, line.name(1)?, line.name(2)?]))
    }

    /// Does statements as they are given, for a test that damages records or looks into the file.
    pub fn run(&self, statements: &str) -> Answer<()> {
        self.with_db(|db| db.run(statements))?;
        self.keep()
    }
}

/// For the comparison with Python's answers: a store that takes part in the middle of a run.
#[cfg(feature = "proof")]
impl Store {
    /// On a database that another store has opened already: nothing in it is changed.
    pub fn as_it_is(connection: rusqlite::Connection, outside: Outside) -> Answer<Self> {
        let db = Db::with(connection, 0)?;
        let no_looks = opening::lacks_looks(&db).unwrap_or(true); // it can be held or damaged on purpose, and then nobody waits for it here
        db.set_wait(USUAL_WAIT)?;
        let store = Self::made(outside, Some(db));
        store.no_looks.set(no_looks);
        Ok(store)
    }

    /// What `tables` gives, of a database that no store has opened.
    pub fn tables_in(connection: rusqlite::Connection, outside: Outside) -> Answer<BTreeMap<String, Vec<Vec<crate::field::Field>>>> {
        let store = Self::as_it_is(connection, outside)?;
        store.set_wait(0);
        store.tables()
    }

    /// As if this store had written what these say: how often, how often each seller, each seller's last write with all its items, and which visits.
    pub fn pretend(&self, changes: u64, written: HashMap<String, u64>, last: Vec<(String, u64, HashSet<String>)>, mine: HashSet<i64>) {
        self.changes.set(changes);
        self.written.replace(written);
        self.written_looks.take();
        self.last.replace(last.iter().map(|(seller, number, _)| (seller.clone(), *number)).collect());
        self.names.replace(last.into_iter().map(|(seller, _, names)| (seller, names)).collect());
        self.mine.replace(mine);
    }

    /// The questions since the last time that this was asked.
    pub fn take_asked(&self) -> Vec<String> {
        self.asked.take()
    }

    /// As if the file could not be used.
    pub fn pretend_until(&self, until: &str) {
        self.until.set(if until.is_empty() { "" } else { " until the Market Analyzer stops" });
    }

    /// Changes rows as another program would.
    pub fn connection<T>(&self, change: impl FnOnce(&rusqlite::Connection) -> Result<T, String>) -> Result<T, String> {
        self.every.replace(None);
        self.worlds_kept.replace(None);
        self.in_looks.replace(None);
        self.db.borrow().as_ref().map(|db| change(db.connection())).unwrap_or_else(|| Err("the store is closed".to_owned()))
    }
}

/// The columns of `SUMMED` from this place on.
fn summed(line: &Line, at: usize) -> Answer<Name> {
    Ok(Name { low: line.field(at)?, high: line.field(at + 1)?, category: line.field(at + 2)?, seen: line.number(at + 3)?, records: line.whole(at + 4)?, rows: line.whole(at + 5)? })
}

/// What finds the visits with one of these servers, of which one can be None. Follows `_one_of`.
fn one_of(column: &str, servers: &[Option<String>]) -> String {
    format!("({})", vec![format!("{column} is ?"); servers.len()].join(" or "))
}

/// What `read` gives of the records, or `refused` while the database cannot be read (`Store::unread`). Follows `asked`.
pub fn asked<T>(read: Answer<T>, refused: T) -> Answer<T> {
    match read {
        Err(trouble) if trouble.is_refusal() => Ok(refused),
        other => other,
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]
mod tests {
    use std::path::{Path, PathBuf};
    use std::rc::Rc;
    use std::sync::Arc;

    use files::{Files, Memory};
    use rusqlite::Connection;

    use super::{Outside, Store};
    use crate::rows::Row;
    use crate::visit::Visit;

    const FOLDER: &str = "/data";

    fn path() -> PathBuf {
        Path::new(FOLDER).join("scans.sqlite3")
    }

    fn outside(files: &Arc<Memory>) -> Outside {
        Outside::new(Rc::new(|| 1_000_000.0), files.clone())
    }

    /// As in a browser: SQLite works in memory, and the file is written by us.
    fn in_a_browser(files: &Arc<Memory>) -> Store {
        Store::open_as(&path(), 0, outside(files), false).map_err(|error| format!("{error:?}")).unwrap()
    }

    fn files() -> Arc<Memory> {
        let files = Arc::new(Memory::new(|| 1.0));
        files.make_folders(Path::new(FOLDER)).unwrap();
        files
    }

    fn a_visit() -> Visit {
        let mut visit = Visit::new("Seller", 1_000_000.0);
        visit.rows.add(Row { name: "Opal".into(), id: None, category: "Etc".into(), price: 700, per_bundle: 1, count: 1, sold: false }, 1);
        visit
    }

    fn write(store: &Store, visit: &mut Visit) {
        store.write(visit, false, Vec::new(), &Default::default()).unwrap();
    }

    /// The database has the visit by then. Were its number taken back, the next try would write it as another one.
    #[test]
    fn a_visit_whose_file_could_not_be_written_is_written_once_and_only_the_file_is_tried_again() {
        let files = files();
        let (store, mut visit) = (in_a_browser(&files), a_visit());
        files.remove_all(Path::new(FOLDER)).unwrap(); // so there is no place for the file
        write(&store, &mut visit);
        assert!(visit.number.is_some() && store.unkept().is_some() && store.kept().is_err());
        assert_eq!((store.counts().unwrap(), store.changes()), ((1, 1), 1));
        files.make_folders(Path::new(FOLDER)).unwrap();
        assert_eq!((store.kept(), store.unkept(), store.changes()), (Ok(()), None, 1));
        assert_eq!(in_a_browser(&files).counts().unwrap(), (1, 1)); // from the file
        write(&store, &mut visit);
        assert_eq!((store.counts().unwrap(), in_a_browser(&files).counts().unwrap()), ((1, 1), (1, 1)));
    }

    /// A file on the disk whose records somebody damaged. Each number would be the length of a list: more than there is memory for, which ends the program.
    #[test]
    fn a_damaged_number_makes_no_long_list() {
        const HUGE: i64 = 1 << 45;
        let damages = [
            format!("update visits set pages = {HUGE}"),
            format!("update places set pages = {HUGE}"),
            format!("update places set shown = '[[{HUGE}, \"Opal\", 700, 1, 1, 0, 0]]'"),
            "update places set shown = '[[-9223372036854775808], [1, \"Opal\", 700, 1, 1, 0, 0]]'".to_owned(),
            format!("delete from places; insert into slots values (1, {HUGE}, 1, 'Opal', null, 700, 1, 1, 0, 1.0, null)"),
            format!("insert into slots values (1, {HUGE}, 0, 'Opal', null, 700, 1, 1, 0, 1.0, null)"),
            format!("update listings set rows = {HUGE}"),
            format!("update listings set rows = -{HUGE}"),
            format!("update listings set rows = {HUGE}, sold = 1"),
            format!("update listings set rows = -{HUGE}, sold = 1"),
        ];
        for damage in damages {
            let connection = Connection::open_in_memory().unwrap();
            let store = Store::on(connection, outside(&files())).map_err(|error| format!("{error:?}")).unwrap();
            let mut first = a_visit();
            first.title = "Shop".into();
            store.write(&mut first, true, Vec::new(), &Default::default()).unwrap();
            store.run(&damage).unwrap();
            let mut later = Visit { started: 1_000_100.0, seen: 1_000_100.0, ..first.clone() };
            later.number = None;
            later.rows.add(Row { sold: true, ..first.rows.keys().next().unwrap().clone() }, 1);
            store.write(&mut later, true, Vec::new(), &Default::default()).unwrap(); // a sold row in a visit after the damaged one
            let mut third = Visit { started: 1_000_200.0, seen: 1_000_200.0, number: None, ..later.clone() };
            see(&mut third);
            let record = store.previous(&Visit { number: later.number, ..third.clone() }).unwrap().unwrap(); // of the damaged one
            crate::visits::sold_since(Some(&record), &third);
            crate::visits::compare(Some(&record.rows), &third.rows, &[]);
            let earlier = store.earlier(&third).unwrap();
            assert_eq!(earlier.len(), 2, "{damage}");
            third.checks.earlier = Arc::new(earlier);
            crate::later::follow(&mut third.checks, 1_000_200.0);
            assert!(store.sold("Opal", 0.0, None).unwrap().iter().map(|one| one.rows).sum::<i64>() <= 1, "{damage}");
        }
    }

    /// Two pictures of its first page.
    fn see(visit: &mut Visit) {
        use crate::spot::{Page, Spot};
        let row = |name: &str| Some(Row { name: name.into(), ..a_visit().rows.keys().next().unwrap().clone() });
        let rows = [row("Opal"), row("Blue Avenger")];
        let spots = [0, 1].map(|row| Some(Spot { page: Page::Top, row }));
        for _ in 0..2 {
            let picture =
                crate::checks::Picture { rows: &rows, whole: false, spots: &spots, now: 1.0, page: Some(Page::Top), pages: Some(2), number: Some(1), followed: true, taken: true };
            visit.checks.see(&picture);
        }
    }
}
