//! What a database keeps that refuses a write, or that an older LeafPeek made, and which visits are of one shop though the clock was wrong. Follows the tests of
//! tests/test_market_failed_write.py, test_market_checks.py, test_market_number_of_pages.py and test_market_history_refused.py that ask the store alone.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod folder;

use std::path::Path;
use std::rc::Rc;
use std::sync::Arc;
use std::time::{Duration, Instant};

use files::Disk;
use folder::Folder;
use leafpeek_market::dates::{Dates, Visited, same_shop};
use leafpeek_market::rows::Row;
use leafpeek_market::store::{Outside, Store};
use leafpeek_market::visit::Visit;
use rusqlite::Connection;

fn open(path: &Path) -> Store {
    // Nothing here waits for a lock that will not go
    Store::open(path, 0, Outside::new(Rc::new(|| 2000.0), Arc::new(Disk))).map_err(|error| format!("{error:?}")).unwrap()
}

fn visit(seller: &str, items: usize) -> Visit {
    let mut visit = Visit::new(seller, 1000.0);
    (visit.title, visit.seen) = ("Made-up wares".to_owned(), 1000.0);
    fill(&mut visit, items);
    visit
}

fn fill(visit: &mut Visit, items: usize) {
    visit.rows = Default::default();
    for i in 0..items {
        let name = format!("{} item {i:03}", visit.seller);
        visit.rows.add(Row { name, id: None, category: "Etc".to_owned(), price: 100, per_bundle: 1, count: 1, sold: false }, 1);
    }
}

fn write(store: &Store, visit: &mut Visit, finished: bool) -> bool {
    store.write(visit, finished, Vec::new(), &Default::default()).is_ok()
}

/// Each seller with the seller whose rows stand under its visit, and how many rows.
fn kept(path: &Path) -> Vec<(String, String, i64)> {
    let db = Connection::open(path).unwrap();
    let mut asked =
        db.prepare("select coalesce(v.seller, 'nobody'), substr(l.name, 1, 8), count(*) from listings l left join visits v on l.visit = v.id group by 1, 2 order by 1, 2").unwrap();
    asked.query_map([], |line| Ok((line.get(0)?, line.get(1)?, line.get(2)?))).unwrap().collect::<Result<_, _>>().unwrap()
}

/// Another program on the file: one that reads refuses a write's end, and one that writes refuses its beginning.
fn held(path: &Path, begin: &str) -> Connection {
    let other = Connection::open(path).unwrap();
    other.execute_batch(begin).unwrap();
    let _: i64 = other.query_row("select count(*) from visits", [], |line| line.get(0)).unwrap();
    other
}

#[test]
fn a_new_visit_whose_write_failed_shares_no_number_with_the_next_shop() {
    for begin in ["begin", "begin immediate"] {
        for first_again in [false, true] {
            let folder = Folder::new("shared");
            let path = folder.database();
            let store = open(&path);
            assert!(write(&store, &mut visit("Seller Z", 1), true));
            let (mut first, mut other) = (visit("Seller A", 200), visit("Seller B", 1));
            let changes = store.changes();
            let holder = held(&path, begin);
            assert!(!write(&store, &mut first, true));
            drop(holder);
            assert_eq!((first.number, store.changes()), (None, changes));
            let order = if first_again { [&mut first, &mut other] } else { [&mut other, &mut first] };
            for one in order {
                assert!(write(&store, one, true));
            }
            assert_ne!(first.number, other.number);
            let own = |seller: &str, rows| (seller.to_owned(), seller.to_owned(), rows);
            assert_eq!(kept(&path), [own("Seller A", 200), own("Seller B", 1), own("Seller Z", 1)]);
        }
    }
}

#[test]
fn a_visit_that_had_a_number_keeps_it_and_its_rows_through_a_failed_write() {
    for begin in ["begin", "begin immediate"] {
        let folder = Folder::new("number");
        let path = folder.database();
        let store = open(&path);
        let mut first = visit("Seller A", 1);
        assert!(write(&store, &mut first, false));
        let number = first.number;
        fill(&mut first, 200);
        let counts = store.counts().unwrap();
        let holder = held(&path, begin);
        assert!(!write(&store, &mut first, true));
        drop(holder);
        assert!(number.is_some() && first.number == number && store.counts().unwrap() == counts);
        let own = |rows| [("Seller A".to_owned(), "Seller A".to_owned(), rows)];
        assert_eq!(kept(&path), own(1));
        assert!(write(&store, &mut first, true));
        assert_eq!((first.number, kept(&path)), (number, own(200).to_vec()));
    }
}

#[test]
fn an_older_database_gets_the_tables_columns_and_the_list_of_checks_and_keeps_its_rows() {
    for older in ["drop table checks; drop table slots", "alter table checks drop column slot", "alter table visits drop column pages", "drop index checks_by_visit"] {
        let folder = Folder::new("older");
        let path = folder.database();
        let new = open(&path);
        assert!(write(&new, &mut visit("Seller E", 3), true));
        new.close();
        let shape = |db: &Connection| -> Vec<String> {
            let asked = "select m.name || '.' || coalesce(c.name, '') from sqlite_master m left join pragma_table_info(m.name) c where m.name not like 'sqlite_%' order by 1";
            db.prepare(asked).unwrap().query_map([], |line| line.get(0)).unwrap().collect::<Result<_, _>>().unwrap()
        };
        let db = Connection::open(&path).unwrap();
        let whole = shape(&db);
        db.execute_batch(older).unwrap();
        assert_ne!(shape(&db), whole);
        drop(db);
        let store = open(&path);
        assert_eq!(store.counts().unwrap(), (1, 3));
        store.close();
        assert_eq!((shape(&Connection::open(&path).unwrap()), kept(&path)), (whole, vec![("Seller E".to_owned(), "Seller E".to_owned(), 3)]), "{older}");
    }
}

/// The numbers of those of these visits that are of the last one's shop: each its title, and the days it began and was last seen.
fn of_one_shop(visits: &[(&str, f64, f64)]) -> (Vec<i64>, Vec<f64>) {
    const DAY: f64 = 86_400.0;
    let mut given: Vec<Visited> = Vec::new();
    for (number, (title, began, seen)) in (1..).zip(visits) {
        given.insert(0, Visited { number, title: Some((*title).to_owned()), map: None, started: began * DAY, seen: seen * DAY });
    }
    let dates = Dates::new(&given, given[0].started);
    let many = same_shop(&given, None, None, given[0].started, &dates);
    (given.iter().take(many).map(|one| one.number).collect(), given.iter().rev().map(|one| dates.right(one.number, one.started) / DAY).collect())
}

#[test]
fn a_wrong_clock_ends_no_shop() {
    assert_eq!(of_one_shop(&[("Wares", 100.0, 100.0), ("Wares", 130.0, 101.0), ("Wares", 102.0, 102.0)]), (vec![3, 2, 1], vec![100.0, 100.0, 102.0]));
    assert_eq!(of_one_shop(&[("Wares", 100.0, 105.0), ("Wares", 1.0, 1.0), ("Wares", 110.0, 110.0)]).0, [3, 2, 1]);
    assert_eq!(of_one_shop(&[("Wares", 100.0, 100.0), ("", 105.0, 105.0), ("Wares", 110.0, 110.0)]).0, [3, 2]);
    assert_eq!(of_one_shop(&[("Wares", 100.0, 100.0), ("", 1.0, 1.0), ("Wares", 101.0, 101.0)]), (vec![3, 2, 1], vec![100.0, 100.0, 101.0]));
}

/// How long another program's lock is waited for: as long as usual until the database refused, then shorter, and as before again after that. Python's test asks
/// SQLite for the number; here the waiting is measured, and only that it is not shorter than it has to be.
#[test]
fn a_lock_is_waited_for_shorter_after_a_refusal() {
    const USUAL: u32 = 60;
    let folder = Folder::new("waits");
    let path = folder.database();
    let outside = Outside { waits: (USUAL, 0), ..Outside::new(Rc::new(|| 2000.0), Arc::new(Disk)) };
    let store = Store::open(&path, USUAL, outside).map_err(|error| format!("{error:?}")).unwrap();
    assert!(write(&store, &mut visit("Seller Z", 1), true));
    let holder = held(&path, "begin immediate");
    let refused = || {
        let begun = Instant::now();
        assert!(!write(&store, &mut visit("Seller A", 1), true));
        begun.elapsed()
    };
    let usual = Duration::from_millis(USUAL.into());
    assert!(refused() >= usual);
    store.hurry();
    store.hurry();
    let shortest = (0..20).map(|_| refused()).min().unwrap();
    store.unhurry();
    store.unhurry();
    assert!(refused() >= usual && shortest < usual);
    drop(holder);
}

/// Else the read that follows in the same drawing would wait too.
#[test]
fn a_write_waits_for_a_database_that_cannot_be_read_once_only() {
    let folder = Folder::new("unread");
    let path = folder.database();
    let store = open(&path);
    let holder = Connection::open(&path).unwrap();
    holder.execute_batch("begin exclusive").unwrap();
    assert!(!write(&store, &mut visit("Seller A", 1), true));
    assert_eq!(store.unread().as_deref(), Some("database is locked"));
    drop(holder);
}
