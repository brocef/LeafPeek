//! The Market Analyzer's database when its file is damaged, held, or another program's. The files of old versions are in the book `market-store`
//! (tools/answers_market_store.py); here is what needs a real disk that refuses something, or two programs at once. Follows tests/test_market_analyzer.py and
//! tests/test_market_two_writers.py.
#![allow(clippy::unwrap_used, clippy::panic)]

use std::fs;
use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::Arc;

use files::{About, Disk, Files};
use leafpeek_market::rows::{Row, Sale};
use leafpeek_market::store::{Closed, OpenError, Outside, Store, USUAL_WAIT};
use leafpeek_market::visit::Visit;

const START: f64 = 1_000_000.0;
const ME: &str = "Hero A";

/// A folder of a test's own, gone at its end.
struct Folder(PathBuf);

impl Folder {
    fn new(name: &str) -> Self {
        let path = std::env::temp_dir().join(format!("leafpeek-market-{}-{name}", std::process::id()));
        let _ = fs::remove_dir_all(&path);
        fs::create_dir_all(&path).unwrap();
        Self(path)
    }

    fn database(&self) -> PathBuf {
        self.0.join("scans.sqlite3")
    }

    fn names(&self) -> Vec<String> {
        let mut names: Vec<String> = fs::read_dir(&self.0).unwrap().map(|one| one.unwrap().file_name().into_string().unwrap()).collect();
        names.sort();
        names
    }

    /// Every file with its bytes.
    fn state(&self) -> Vec<(String, Vec<u8>)> {
        self.names().into_iter().map(|name| (name.clone(), fs::read(self.0.join(name)).unwrap())).collect()
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn outside(files: impl Files + 'static) -> Outside {
    Outside::new(Rc::new(|| START), Arc::new(files))
}

fn open(path: &Path) -> Store {
    Store::open(path, USUAL_WAIT, outside(Disk)).map_err(|error| format!("{error:?}")).unwrap()
}

/// A disk that refuses to give these files another name.
#[derive(Debug)]
struct Refuses {
    ending: &'static str,
    /// Puts a journal beside the database just before the move, as a real one would still be there: SQLite itself removes one that is not real.
    journal: bool,
}

impl Files for Refuses {
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        Disk.read(path)
    }
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        Disk.write(path, data)
    }
    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        Disk.write_new_private(path, data)
    }
    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        Disk.append(path, data)
    }
    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()> {
        Disk.append_line(path, line)
    }
    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        Disk.replace(from, to)
    }
    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        let from_name = from.to_string_lossy().into_owned();
        if self.journal && from_name.ends_with("scans.sqlite3") {
            fs::write(format!("{from_name}-journal"), "journal")?;
        }
        if from_name.ends_with(self.ending) { Err(io::Error::new(ErrorKind::PermissionDenied, "not allowed")) } else { Disk.move_new(from, to) }
    }
    fn remove(&self, path: &Path) -> io::Result<()> {
        Disk.remove(path)
    }
    fn make_folders(&self, path: &Path) -> io::Result<()> {
        Disk.make_folders(path)
    }
    fn make_folder(&self, path: &Path) -> io::Result<()> {
        Disk.make_folder(path)
    }
    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        Disk.remove_folder(path)
    }
    fn remove_all(&self, path: &Path) -> io::Result<()> {
        Disk.remove_all(path)
    }
    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        Disk.list(path)
    }
    fn about(&self, path: &Path) -> io::Result<About> {
        Disk.about(path)
    }
}

const NO_DATABASE: &str = "These are not the bytes of a database, only words written where one was expected to be. These are not the bytes of a database, only words.";

#[test]
fn a_damaged_database_is_set_aside_and_a_new_one_begun_each_time_under_another_name() {
    let folder = Folder::new("aside");
    for kept in ["scans-damaged.sqlite3", "scans-damaged-2.sqlite3"] {
        fs::write(folder.database(), NO_DATABASE).unwrap();
        let (store, notice) = Store::opened(&folder.database(), USUAL_WAIT, outside(Disk)).unwrap();
        assert_eq!(notice, format!("scans.sqlite3 could not be read, so a new one was begun; the old one is kept as {kept}"));
        assert_eq!((store.counts().unwrap(), store.until()), ((0, 0), ""));
        store.close();
        assert_eq!(fs::read_to_string(folder.0.join(kept)).unwrap(), NO_DATABASE);
        assert_eq!(open(&folder.database()).counts().unwrap(), (0, 0)); // the new one is on the file
    }
    assert_eq!(folder.names(), ["scans-damaged-2.sqlite3", "scans-damaged.sqlite3", "scans.sqlite3"]);
}

#[test]
fn a_folder_in_the_database_s_place_is_left_alone() {
    let folder = Folder::new("folder");
    fs::create_dir(folder.database()).unwrap();
    fs::write(folder.database().join("inside"), "kept").unwrap();
    let (store, notice) = Store::opened(&folder.database(), USUAL_WAIT, outside(Disk)).unwrap();
    assert_eq!(notice, "scans.sqlite3 could not be opened (unable to open database file); nothing is saved until the Market Analyzer starts again");
    assert_eq!((store.counts().unwrap(), store.until()), ((0, 0), " until the Market Analyzer stops"));
    assert_eq!((folder.names(), fs::read_to_string(folder.database().join("inside")).unwrap()), (vec!["scans.sqlite3".to_owned()], "kept".to_owned()));
}

/// Else SQLite would take the old one's journal for the new one's, and play it back into it.
#[test]
fn where_the_journal_cannot_be_moved_the_damaged_database_stays_with_it() {
    let folder = Folder::new("journal");
    fs::write(folder.database(), NO_DATABASE).unwrap();
    let (store, notice) = Store::opened(&folder.database(), USUAL_WAIT, outside(Refuses { ending: "-journal", journal: true })).unwrap();
    assert!(
        notice.starts_with("scans.sqlite3 is damaged and could not be moved aside (")
            && notice.ends_with("; it is left as it is, and nothing is saved until the Market Analyzer starts again")
    );
    assert_eq!((store.counts().unwrap(), store.until()), ((0, 0), " until the Market Analyzer stops"));
    let kept = [("scans.sqlite3".to_owned(), NO_DATABASE.into()), ("scans.sqlite3-journal".to_owned(), b"journal".to_vec())];
    assert_eq!(folder.state(), kept);
}

#[test]
fn a_damaged_database_that_cannot_be_moved_is_said_to_be_damaged() {
    let folder = Folder::new("unmoved");
    fs::write(folder.database(), NO_DATABASE).unwrap();
    let (_, notice) = Store::opened(&folder.database(), USUAL_WAIT, outside(Refuses { ending: "scans.sqlite3", journal: false })).unwrap();
    assert!(notice.contains("is damaged and could not be moved aside (") && notice.contains("not allowed"), "{notice}");
    assert_eq!(folder.state(), [("scans.sqlite3".to_owned(), NO_DATABASE.into())]);
}

#[test]
fn a_good_database_is_opened_as_it_is() {
    let folder = Folder::new("good");
    open(&folder.database()).close();
    let before = folder.state();
    let (_, notice) = Store::opened(&folder.database(), USUAL_WAIT, outside(Disk)).unwrap();
    assert_eq!((notice.as_str(), folder.state()), ("", before));
}

/// Between one program looking at the columns and adding one, another may add it: both must open the file.
#[test]
fn several_programs_that_upgrade_one_old_database_at_once_all_open_it() {
    let folder = Folder::new("upgrade");
    for round in 0..20 {
        let path = folder.0.join(format!("{round}.sqlite3"));
        rusqlite::Connection::open(&path)
            .unwrap()
            .execute_batch(
                "create table visits (id integer primary key, seller text not null, server text, channel integer, map text, title text, started real not null, seen real not null,
                     finished integer not null);
                 create table listings (visit integer not null, name text not null, item_id integer, category text, price integer not null, per_bundle integer not null,
                     count integer not null, sold integer not null, rows integer not null, was real);
                 create table sales (visit integer not null, name text not null, item_id integer, category text, each real not null, items integer not null, time real not null);
                 insert into visits values (1, 'Seller A', null, null, null, null, 0, 0, 0);",
            )
            .unwrap();
        let start = std::sync::Barrier::new(4);
        std::thread::scope(|scope| {
            let programs = [(); 4].map(|()| {
                scope.spawn(|| {
                    start.wait();
                    open(&path).counts().unwrap()
                })
            });
            for program in programs {
                assert_eq!(program.join().unwrap(), (1, 0));
            }
        });
    }
}

/// A folder with a database and a journal that its writer left: the power went in the middle of a write.
fn cut_off(folder: &Folder) -> PathBuf {
    let begun = folder.0.join("begun.sqlite3");
    open(&begun).close();
    let writer = rusqlite::Connection::open(&begun).unwrap();
    writer.execute_batch("pragma cache_size = 10; begin").unwrap();
    for _ in 0..5000 {
        writer.execute("insert into visits (seller, started, seen, finished) values (?, 0, 0, 1)", ["S".repeat(50)]).unwrap();
    }
    let path = folder.database();
    fs::copy(&begun, &path).unwrap();
    fs::copy(folder.0.join("begun.sqlite3-journal"), folder.0.join("scans.sqlite3-journal")).unwrap();
    writer.execute_batch("rollback").unwrap();
    drop(writer);
    fs::remove_file(&begun).unwrap();
    path
}

#[test]
fn a_store_that_only_reads_says_why_it_cannot_and_changes_nothing() {
    let folder = Folder::new("only-read");
    let read_only = |path: &Path| Store::read_only(path, outside(Disk)).map(|_| ());
    let path = cut_off(&folder);
    let before = folder.state();
    assert!(matches!(read_only(&path), Err(Closed::NeedsRecovery(_))), "{:?}", read_only(&path));
    assert_eq!(folder.state(), before);
    fs::remove_file(folder.0.join("scans.sqlite3-journal")).unwrap();

    fs::remove_file(&path).unwrap();
    assert!(matches!(read_only(&path), Err(Closed::Missing(_))));
    assert!(!path.exists());

    open(&path).close();
    rusqlite::Connection::open(&path).unwrap().query_row("pragma journal_mode = wal", [], |line| line.get::<_, String>(0)).unwrap();
    let before = folder.state();
    assert!(matches!(read_only(&path), Err(Closed::NotRollbackMode(_))));
    assert_eq!(folder.state(), before);
}

#[test]
fn a_store_that_only_reads_sees_what_a_running_one_wrote_and_writes_nothing() {
    let folder = Folder::new("beside");
    let running = open(&folder.database());
    let mut visit = Visit::new("Seller C", START);
    visit.rows.add(Row { name: "Opal".into(), id: None, category: "Etc".into(), price: 700, per_bundle: 1, count: 1, sold: false }, 1);
    running.write(&mut visit, false, Vec::new(), &Default::default()).unwrap();
    let before = folder.state();
    let reader = Store::read_only(&folder.database(), outside(Disk)).unwrap();
    let listings = reader.listings_of("Opal", 0.0, None).unwrap();
    assert_eq!((listings.len(), &listings), (1, &running.listings_of("Opal", 0.0, None).unwrap()));
    assert!(reader.write(&mut visit, true, Vec::new(), &Default::default()).is_err());
    reader.close();
    assert_eq!(folder.state(), before);
}

/// Works out the same numbers in each run.
struct Chance(u64);

impl Chance {
    fn below(&mut self, most: u64) -> usize {
        self.0 = self.0.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
        usize::try_from((self.0 >> 33) % most).unwrap()
    }
}

fn sale(items: i64) -> Sale {
    Sale { name: "Opal".into(), id: None, category: String::new(), each: 900.0, items, time: Some(START) }
}

fn opening(started: f64) -> Visit {
    let mut visit = Visit::new(ME, started);
    visit.server = Some("Mapleroot".to_owned());
    (visit.seen, visit.player, visit.opened) = (started + 60.0, Some(ME.to_owned()), true);
    visit
}

fn sold(store: &Store) -> i64 {
    store.sales("Opal", 0.0, None).unwrap().iter().filter_map(|one| one.items.whole()).sum()
}

/// Each writes what it knows then, in any order, also less than before.
#[test]
fn the_total_of_two_records_of_one_opening_never_falls() {
    let (folder, mut chance) = (Folder::new("total"), Chance(1));
    for round in 0..40 {
        let path = folder.0.join(format!("{round}.sqlite3"));
        let (stores, mut visits) = ([open(&path), open(&path)], [opening(START), opening(START + 0.4)]);
        let (mut most, mut before) = ([0, 0], 0);
        for _ in 0..8 {
            let (who, items) = (chance.below(2), [0, 10, 25, 40, 55][chance.below(5)]);
            stores[who].write(&mut visits[who], true, if items > 0 { vec![sale(items)] } else { Vec::new() }, &Default::default()).unwrap();
            most[who] = most[who].max(items);
            let total = sold(&stores[0]);
            if visits.iter().all(|visit| visit.number.is_some()) {
                assert!(total >= before && total >= items);
            }
            before = total;
        }
        assert!(before <= most[0].max(most[1]));
    }
}

/// Single ones for 900 and pairs for 1,800: the records name both by the price for one.
#[test]
fn two_rows_with_one_price_for_one_are_shared_as_one_item() {
    let folder = Folder::new("pairs");
    let (stores, mut visits) = ([open(&folder.database()), open(&folder.database())], [opening(START), opening(START)]);
    let known = [vec![sale(10), sale(6)], vec![sale(12)]];
    for who in [0, 1, 0, 1] {
        stores[who].write(&mut visits[who], true, known[who].clone(), &Default::default()).unwrap();
    }
    assert_eq!(sold(&stores[0]), 16);
}

#[cfg(unix)]
#[test]
fn a_database_that_may_not_be_written_is_refused_and_not_called_damaged() {
    use std::os::unix::fs::PermissionsExt;
    let folder = Folder::new("unwritable");
    let path = folder.database();
    let store = open(&path);
    store.write(&mut opening(START), false, Vec::new(), &Default::default()).unwrap();
    store.close();
    fs::set_permissions(&path, fs::Permissions::from_mode(0o400)).unwrap();
    if fs::OpenOptions::new().write(true).open(&path).is_ok() {
        return; // the system's administrator may write anyway
    }
    assert!(matches!(Store::open(&path, USUAL_WAIT, outside(Disk)), Err(OpenError::Refused(_))));
    let (_, notice) = Store::opened(&path, USUAL_WAIT, outside(Disk)).unwrap();
    assert!(notice.starts_with("scans.sqlite3 could not be opened ("), "{notice}");
    assert_eq!(folder.names(), ["scans.sqlite3"]);
}
