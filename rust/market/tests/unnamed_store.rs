//! The tables of the looks at shops whose seller did not read: in a new database, in one of 0.4.0, in one that lacks a part of them, and where the disk or another
//! program refuses.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod folder;
mod records;

use std::path::Path;
use std::rc::Rc;

use folder::Folder;
use leafpeek_market::field::Field;
use leafpeek_market::page::{Action, Page, Told};
use leafpeek_market::prices;
use leafpeek_market::shops::LeftOut;
use leafpeek_market::store::{Store, USUAL_WAIT};
use plugin::Given;
use records::{NOW, look, looked, outside, row, visited};
use rusqlite::Connection;

const LOOKS: [&str; 2] = ["unnamed", "unnamed_rows"];

fn open(path: &Path) -> Store {
    open_for(path, USUAL_WAIT)
}

fn open_for(path: &Path, wait: u32) -> Store {
    Store::open(path, wait, outside()).map_err(|error| format!("{error:?}")).unwrap()
}

fn read_only(path: &Path) -> Store {
    Store::read_only(path, outside()).map_err(|error| format!("{error:?}")).unwrap()
}

fn run(path: &Path, statements: &str) {
    Connection::open(path).unwrap().execute_batch(statements).unwrap();
}

/// The listed value of Opal.
fn listed(store: &Store) -> Option<f64> {
    prices::values(store, "Opal", NOW, &LeftOut::default(), 7, None).unwrap().listed.map(|value| value.price)
}

/// Three sellers who ask 100, 200 and 300, in a database as 0.4.0 wrote it.
fn of_0_4_0(name: &str) -> Folder {
    let folder = Folder::new(name);
    let store = open(&folder.database());
    for (seller, price) in [("Seller A", 100), ("Seller B", 200), ("Seller C", 300)] {
        visited(&store, seller, "", 60.0, &[("Opal", price, false)]);
    }
    store.close();
    run(&folder.database(), "drop table unnamed_rows; drop table unnamed; vacuum");
    folder
}

#[test]
fn a_look_is_written_and_written_again_and_read() {
    let store = records::store();
    let mut one = look("Wares", 50.0, &[("Opal", 100, false), ("Opal", 100, false), ("Garnet", 7, true)]);
    (one.server, one.channel, one.map) = (Some("Windia".into()), Some(3), Some("Free Market <1>".into()));
    store.write_look(&mut one).unwrap();
    looked(&store, "Other wares", 40.0, &[("Topaz", 5, false)]);
    let changes = store.changes();
    one.seen = NOW - 10.0;
    one.rows.add(row(("Topaz", 6, false)), 1);
    store.write_look(&mut one).unwrap();
    assert_eq!((one.number, store.changes()), (Some(1), changes + 1));
    let tables = store.tables().unwrap();
    assert_eq!(LOOKS.map(|table| tables[table].len()), [2, 4]);
    assert_eq!((tables["visits"].len(), tables["listings"].len(), store.counts().unwrap()), (0, 0, (0, 0)));

    let found = store.unnamed_of("Opal", 0.0, None).unwrap();
    assert_eq!(found.len(), 1);
    let opal = &found[0];
    assert_eq!((opal.rows, opal.each, opal.sold, opal.visit, opal.time), (2, 100.0, false, -1, NOW - 10.0));
    assert_eq!((&opal.seller, opal.title.as_deref(), opal.map.as_deref(), &opal.channel), (&None, Some("Wares"), Some("Free Market <1>"), &Field::Int(3)));
    assert_eq!((opal.server.as_deref(), opal.own), (Some("Windia"), Some(false)));
    assert!(store.unnamed_of("Garnet", 0.0, None).unwrap()[0].sold);
    let of = |since: f64, world: Option<&str>| store.unnamed_of("Topaz", since, world).unwrap().iter().map(|row| row.each).collect::<Vec<_>>();
    assert_eq!(of(0.0, None), [6.0, 5.0]); // the newest first
    assert_eq!(of(NOW - 20.0, None), [6.0]);
    // The other look has no world, and counts in each
    assert_eq!((of(0.0, Some("Windia")), of(0.0, Some("Bera"))), (vec![6.0, 5.0], vec![5.0]));
}

/// The search finds what stands there, also after a look or another program wrote.
#[test]
fn an_item_seen_only_in_looks_is_among_the_items() {
    let folder = Folder::new("unnamed-items");
    let store = open(&folder.database());
    visited(&store, "Seller A", "", 5.0 * prices::DAY, &[("Opal", 100, false)]);
    let items = |store: &Store| -> Vec<(String, f64, i64)> { store.items(NOW - prices::DAY).unwrap().into_iter().map(|one| (one.name, NOW - one.seen, one.listings)).collect() };
    assert_eq!(items(&store), [("Opal".to_owned(), 5.0 * prices::DAY, 0)]);
    let mut one = look("Wares", 90.0, &[("Opal", 100, false), ("Garnet", 7, true), ("Garnet", 7, true)]);
    store.write_look(&mut one).unwrap();
    let both = |ago: f64| [("Garnet".to_owned(), ago, 2), ("Opal".to_owned(), ago, 1)];
    assert_eq!(items(&store), both(90.0));
    one.seen = NOW - 80.0;
    store.write_look(&mut one).unwrap();
    assert_eq!(items(&store), both(80.0));
    assert_eq!((store.identity("Garnet").unwrap(), store.items(0.0).unwrap()[0].category.text()), ((Field::Null, "Etc".into()), Some("Etc")));
    let other = open(&folder.database());
    looked(&other, "Wares", 70.0, &[("Topaz", 5, false)]);
    assert_eq!((items(&store), items(&other)), (items(&read_only(&folder.database())), items(&store)));
    assert_eq!(items(&store).len(), 3);
}

#[test]
fn an_item_s_page_says_that_the_seller_was_not_read() {
    let store = Rc::new(records::store());
    visited(&store, "Seller A", "Some wares", 60.0, &[("Topaz", 5, false)]);
    looked(&store, "Made-up wares", 60.0, &[("Opal", 100, false)]);
    let mut page = Page::new(store, Rc::new(|| NOW));
    page.act(Action::Search, Given::Text("opal".to_owned()));
    let told = Told { problems: Vec::new(), shop: None, verdict: None, under: Vec::new() };
    let sections: Vec<String> = page.parts(&told, -10, 10).unwrap().iter().map(|part| types::Json::from(part.message()).written()).collect();
    let item = sections.iter().find(|section| section.contains("Made-up wares")).unwrap_or_else(|| panic!("{sections:?}"));
    assert!(item.contains("Not read") && item.contains("Opal"), "{item}");
    // The newest listings and the counts are those of shops with a seller
    let others: String = sections.iter().filter(|section| *section != item).cloned().collect();
    assert!(others.contains("Some wares") && others.contains("1 shop visit,"), "{others}");
}

#[test]
fn a_database_of_0_4_0_opens_with_all_that_it_had() {
    let folder = of_0_4_0("unnamed-old");
    let before = {
        let old = read_only(&folder.database());
        assert_eq!((listed(&old), old.unnamed_of("Opal", 0.0, None).unwrap().len(), old.items(0.0).unwrap().len()), (Some(200.0), 0, 1));
        old.tables().unwrap()
    };
    assert!(LOOKS.iter().all(|table| !before.contains_key(*table)));
    let store = open(&folder.database());
    let mut after = store.tables().unwrap();
    LOOKS.iter().for_each(|table| assert_eq!(after.remove(*table), Some(Vec::new())));
    assert_eq!((after, listed(&store)), (before, Some(200.0)));
    looked(&store, "Wares", 1.0, &[("Opal", 1000, false)]);
    assert_eq!(listed(&store), Some(250.0));
}

/// The power can go between the two, and somebody can take one out.
#[test]
fn a_file_with_a_part_of_the_tables_gives_the_prices_of_its_visits() {
    let parts = [
        ("only the first", "drop table unnamed_rows"),
        ("only the second", "drop table unnamed"),
        ("a column too few", "drop table unnamed_rows; create table unnamed_rows (unnamed integer, name text)"),
    ];
    for (which, statements) in parts {
        let folder = of_0_4_0("unnamed-part");
        open(&folder.database()).close();
        run(&folder.database(), statements);
        let before = folder.state();
        let store = read_only(&folder.database());
        assert_eq!((listed(&store), store.items(0.0).unwrap().len(), store.identity("Garnet").unwrap().0), (Some(200.0), 1, Field::Null), "{which}");
        store.close();
        assert_eq!(folder.state(), before, "{which}");
        let store = open(&folder.database());
        assert_eq!(listed(&store), Some(200.0), "{which}");
        if which != "a column too few" {
            looked(&store, "Wares", 1.0, &[("Opal", 1000, false)]);
            assert_eq!(listed(&store), Some(250.0), "{which}");
        }
    }
}

#[test]
fn a_file_without_the_indexes_answers_the_same_and_gets_them() {
    let folder = of_0_4_0("unnamed-indexes");
    let store = open(&folder.database());
    looked(&store, "Wares", 1.0, &[("Opal", 1000, false)]);
    store.close();
    run(&folder.database(), "drop index unnamed_rows_by_item; drop index unnamed_rows_by_look; drop index unnamed_by_seen");
    assert_eq!(listed(&read_only(&folder.database())), Some(250.0));
    let store = open(&folder.database());
    assert_eq!((listed(&store), store.schema().unwrap().iter().filter(|[kind, name, _]| kind == "index" && name.starts_with("unnamed")).count()), (Some(250.0), 3));
}

/// In `SCHEMA` the refusal would put an empty store in memory in this one's place, and all old prices would be gone from view.
#[test]
fn on_a_full_disk_the_old_prices_are_in_view_and_a_look_waits_for_room() {
    let folder = of_0_4_0("unnamed-full");
    let connection = Connection::open(folder.database()).unwrap();
    let pages: i64 = connection.query_row("pragma page_count", [], |line| line.get(0)).unwrap();
    connection.query_row(&format!("pragma max_page_count = {pages}"), [], |line| line.get::<_, i64>(0)).unwrap();
    let store = Store::on(connection, outside()).map_err(|error| format!("{error:?}")).unwrap();
    assert_eq!((listed(&store), store.items(0.0).unwrap().len(), store.until()), (Some(200.0), 1, ""));
    let mut one = look("Wares", 1.0, &[("Opal", 1000, false)]);
    let refused = store.write_look(&mut one).unwrap_err();
    assert!(refused.is_refusal() && refused.to_string().contains("full"), "{refused}");
    assert_eq!((one.number, listed(&store)), (None, Some(200.0)));
    let _ = store.run("pragma max_page_count = 10000"); // it answers with a row
    store.write_look(&mut one).unwrap();
    assert_eq!((one.number, listed(&store)), (Some(1), Some(250.0)));
}

#[test]
fn a_look_is_written_whole_or_not_at_all() {
    let folder = Folder::new("unnamed-whole");
    let store = open_for(&folder.database(), 0);
    let mut one = look("Wares", 1.0, &[("Opal", 100, false), ("Garnet", 5, false)]);
    let count = || LOOKS.map(|table| store.tables().unwrap()[table].len());
    // Another program holds the file
    let other = Connection::open(folder.database()).unwrap();
    other.execute_batch("begin immediate").unwrap();
    assert!(store.write_look(&mut one).unwrap_err().is_lock());
    other.execute_batch("rollback").unwrap();
    // The second of its rows is refused, first anew and then again
    let refuses = "create trigger refuses before insert on unnamed_rows when new.name = 'Garnet' begin select raise(abort, 'no'); end";
    other.execute_batch(refuses).unwrap();
    assert!(store.write_look(&mut one).is_err());
    assert_eq!((one.number, count()), (None, [0, 0]));
    other.execute_batch("drop trigger refuses").unwrap();
    store.write_look(&mut one).unwrap();
    assert_eq!((one.number, count()), (Some(1), [1, 2]));
    other.execute_batch(refuses).unwrap();
    one.seen = NOW;
    assert!(store.write_look(&mut one).is_err());
    assert_eq!((one.number, count(), store.unnamed_of("Opal", 0.0, None).unwrap()[0].time), (Some(1), [1, 2], NOW - 1.0));
    assert!(read_only(&folder.database()).write_look(&mut one).is_err());
}

#[test]
fn a_world_that_is_no_text_is_none() {
    let folder = Folder::new("unnamed-world");
    let store = open(&folder.database());
    looked(&store, "Wares", 1.0, &[("Opal", 100, false)]);
    store.close();
    run(&folder.database(), "update unnamed set server = cast(x'ff' as text)");
    assert_eq!(open(&folder.database()).unnamed_of("Opal", 0.0, Some("Windia")).unwrap()[0].server, None);
}
