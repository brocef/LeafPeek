//! How much is read: the store keeps the sums of the older visits in memory, the questions go by the database's lists, and the page is built again only for a
//! change. Follows tests/test_market_names.py and the tests of tests/test_market_page.py that count the questions.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod folder;

use std::cell::Cell;
use std::path::Path;
use std::rc::Rc;
use std::sync::Arc;

use files::Disk;
use folder::{Chance, Folder};
use leafpeek_market::page::{Action, Page, Told};
use leafpeek_market::rows::Row;
use leafpeek_market::store::{Outside, Store, USUAL_WAIT};
use leafpeek_market::visit::Visit;
use plugin::Given;
use rusqlite::Connection;

const DAY: f64 = 86_400.0;
const NOW: f64 = 1_790_000_000.0;
const NAMES: [&str; 9] = ["Opal", "Garnet", "Topaz", "Leaf", "Blue Moon", "opal", "Écu", "Ω ring", "Zircon"];

type Clock = Rc<Cell<f64>>;

fn outside(clock: &Clock) -> Outside {
    let clock = Rc::clone(clock);
    Outside::new(Rc::new(move || clock.get()), Arc::new(Disk))
}

fn at(now: f64) -> Clock {
    Rc::new(Cell::new(now))
}

fn open(path: &Path, clock: &Clock) -> Store {
    Store::open(path, USUAL_WAIT, outside(clock)).map_err(|error| format!("{error:?}")).unwrap()
}

fn a_row(chance: &mut Chance) -> Row {
    let name = NAMES[chance.below(9)];
    let length = i64::try_from(name.chars().count()).unwrap();
    Row {
        name: name.to_owned(),
        id: [None, Some(7), Some(length), Some(length)][chance.below(4)],
        category: ["", "Etc", "Equip"][chance.below(3)].to_owned(),
        price: [100, 200, 300, 400, 500][chance.below(5)],
        per_bundle: [1, 1, 10][chance.below(3)],
        count: [0, 1, 2, 3][chance.below(4)],
        sold: chance.below(10) < 3,
    }
}

fn fill(visit: &mut Visit, chance: &mut Chance) {
    visit.rows = Default::default();
    for _ in 0..chance.below(7) {
        visit.rows.add(a_row(chance), 1);
    }
}

fn a_visit(chance: &mut Chance, seen: f64) -> Visit {
    let mut visit = Visit::new(&format!("Seller {}", chance.below(6)), seen - 5.0);
    (visit.title, visit.channel, visit.map, visit.seen) = ("Shop".to_owned(), Some(1), Some("Free Market <1>".to_owned()), seen);
    visit.player = [None, Some(visit.seller.clone()), Some("Another".to_owned())][chance.below(3)].clone();
    fill(&mut visit, chance);
    visit
}

fn write(store: &Store, visit: &mut Visit, finished: bool) {
    store.write(visit, finished, Vec::new(), &Default::default()).unwrap();
}

/// All that the store gives of names, visits and listings.
fn given(store: &Store, since: f64) -> String {
    let of_name =
        |name: &&str| (store.listings_of(name, since, None).unwrap(), store.identity(name).unwrap(), store.had("Seller 0", name).unwrap(), store.had("Seller 3", name).unwrap());
    let whole = (store.items(since).unwrap(), store.counts().unwrap(), store.listing_count().unwrap(), store.last_seen().unwrap());
    let listings = (store.listings_since(since).unwrap(), store.newest_listings(4, 3).unwrap());
    format!("{whole:?} {listings:?} {:?}", NAMES.iter().map(of_name).collect::<Vec<_>>())
}

/// With so few visits that stand by themselves that one written again is often summed up already. What a store gives that was opened a moment ago is compared with
/// Python in the book `market-store`.
#[test]
fn what_the_store_remembers_is_what_a_new_one_reads() {
    let folder = Folder::new("remembers");
    for seed in 0..12 {
        let (mut chance, path, clock) = (Chance(seed), folder.0.join(format!("{seed}.sqlite3")), at(NOW));
        let begin = || Store::open(&path, USUAL_WAIT, Outside { apart: 3, ..outside(&clock) }).map_err(|error| format!("{error:?}")).unwrap();
        let (mut store, other, mut going) = (begin(), Connection::open(&path).unwrap(), Vec::new());
        for _ in 0..60 {
            clock.set(clock.get() + [0.0, 0.0, 10.0, DAY, 3.0 * DAY, -2.0 * DAY][chance.below(6)]);
            let (now, what) = (clock.get(), chance.below(100));
            if what < 45 || going.is_empty() {
                going.push(a_visit(&mut chance, now));
            }
            let which = chance.below(going.len() as u64);
            if what < 70 {
                let (visit, finished) = (&mut going[which], chance.below(2) == 0);
                fill(visit, &mut chance);
                visit.seen = now;
                write(&store, visit, finished);
                if finished && chance.below(10) < 7 {
                    going.remove(which);
                }
            } else if what < 80 {
                other.execute_batch("create trigger refuses before insert on listings when new.name = 'Never stored' begin select raise(abort, 'no'); end").unwrap();
                let mut visit = going[which].clone();
                visit.rows.add(Row { name: "Never stored".to_owned(), ..a_row(&mut chance) }, 1);
                assert!(store.write(&mut visit, true, Vec::new(), &Default::default()).is_err()); // so all of the visit is taken back
                other.execute_batch("drop trigger refuses").unwrap();
            } else if what < 90 {
                other.execute("insert into visits (seller, started, seen, finished) values ('Another program', ?1, ?1, 1)", [now]).unwrap();
                other.execute("insert into listings select max(id), 'Topaz', 3, 'Use', 5, 1, 1, 0, 2, null from visits", []).unwrap();
            } else if what < 93 {
                store.close();
                (store, going) = (begin(), Vec::new());
            }
            let reading = Store::read_only(&path, outside(&clock)).unwrap();
            for since in [now - 7.0 * DAY, 0.0] {
                assert_eq!(given(&store, since), given(&reading, since), "seed {seed}");
            }
        }
    }
}

/// A visit a day.
fn days(path: &Path, clock: &Clock, many: i32) -> Store {
    let (store, mut chance) = (open(path, clock), Chance(1));
    for day in (1..=many).rev() {
        write(&store, &mut a_visit(&mut chance, NOW - f64::from(day) * DAY), true);
    }
    store
}

/// How the database would find the rows of a question.
fn plan(db: &Connection, query: &str) -> Vec<String> {
    let mut asked = db.prepare(&format!("explain query plan {query}")).unwrap();
    let nothing = vec![rusqlite::types::Null; asked.parameter_count()];
    asked.query_map(rusqlite::params_from_iter(nothing), |line| line.get(3)).unwrap().collect::<Result<_, _>>().unwrap()
}

#[test]
fn after_a_write_no_visit_older_than_a_week_is_read() {
    let (folder, clock) = (Folder::new("week"), at(NOW));
    let store = days(&folder.database(), &clock, 400);
    let db = Connection::open(folder.database()).unwrap();
    store.items(0.0).unwrap();
    assert_eq!(store.counts().unwrap().0, 400);
    let first: Vec<String> = store.take_asked().into_iter().filter(|query| query.contains("listings l not indexed")).collect();
    assert_eq!(first.len(), 1); // once, and as the records lie in the file
    assert!(plan(&db, &first[0]).contains(&"SCAN l".to_owned()));
    let mut visit = a_visit(&mut Chance(2), NOW);
    for finished in [false, false, true, false, true] {
        write(&store, &mut visit, finished);
        given(&store, NOW - 7.0 * DAY);
        assert_eq!(store.counts().unwrap().0, 401);
    }
    let asked: Vec<String> = store.take_asked().into_iter().filter(|query| query.starts_with("select l.") || query.contains("listings") || query.contains("seen")).collect();
    assert!(!asked.is_empty());
    for query in asked {
        let steps = plan(&db, &query);
        assert!(!steps.iter().any(|step| step.starts_with("SCAN") && step != "SCAN CONSTANT ROW"), "{query}: {steps:?}");
        assert!(!steps.iter().any(|step| step.contains("listings_by_item (name=?)") && !query.contains("limit 1")), "{query}: {steps:?}");
    }
}

fn of_an_older_leafpeek(path: &Path) -> Connection {
    let db = Connection::open(path).unwrap();
    db.execute_batch("drop index listings_by_item; drop index listings_by_visit; drop index visits_by_seen; create index listings_by_name on listings(name); vacuum").unwrap();
    db
}

fn lists(db: &Connection) -> Vec<String> {
    let mut asked = db.prepare("select name from sqlite_master where type = 'index' and sql is not null order by name").unwrap();
    asked.query_map([], |line| line.get(0)).unwrap().collect::<Result<_, _>>().unwrap()
}

#[test]
fn an_older_database_gets_the_new_lists_and_none_when_it_is_only_read() {
    let (folder, clock) = (Folder::new("lists"), at(NOW));
    let path = folder.database();
    days(&path, &clock, 3).close();
    drop(of_an_older_leafpeek(&path));
    let before = folder.state();
    let found = given(&Store::read_only(&path, outside(&clock)).unwrap(), 0.0);
    assert_eq!(folder.state(), before);
    let store = open(&path, &clock);
    assert_eq!(given(&store, 0.0), found);
    let db = Connection::open(&path).unwrap();
    let lists = lists(&db);
    assert!(["listings_by_item", "listings_by_visit", "visits_by_seen"].iter().all(|one| lists.iter().any(|list| list == one)) && !lists.contains(&"listings_by_name".to_owned()));
    assert!(plan(&db, "delete from listings where visit = 1")[0].contains("listings_by_visit"));
}

/// The old list goes only once its replacement is there, and then at once, so that the file never holds both for good.
#[test]
fn a_database_with_no_room_for_the_lists_is_used_without_them() {
    let (folder, clock) = (Folder::new("room"), at(NOW));
    let path = folder.database();
    days(&path, &clock, 300).close();
    drop(of_an_older_leafpeek(&path));
    let found = given(&Store::read_only(&path, outside(&clock)).unwrap(), 0.0);
    let mut seen = Vec::new();
    for room in 0..60 {
        let copy = folder.0.join("copy.sqlite3");
        std::fs::copy(&path, &copy).unwrap();
        let db = Connection::open(&copy).unwrap();
        let pages: i64 = db.query_row("pragma page_count", [], |line| line.get(0)).unwrap();
        db.query_row(&format!("pragma max_page_count = {}", pages + room), [], |line| line.get::<_, i64>(0)).unwrap();
        let store = Store::on(db, outside(&clock)).unwrap();
        assert_eq!(given(&store, 0.0), found, "room for {room} pages");
        store.close();
        let of_names: Vec<String> = lists(&Connection::open(&copy).unwrap()).into_iter().filter(|name| name == "listings_by_item" || name == "listings_by_name").collect();
        assert_eq!(of_names.len(), 1, "room for {room} pages: {of_names:?}");
        seen.extend(of_names);
    }
    seen.dedup();
    assert_eq!(seen, ["listings_by_name", "listings_by_item"]);
}

/// A store with a few shops, and its page.
fn page(clock: &Clock) -> (Rc<Store>, Page) {
    let store = Rc::new(Store::in_memory(outside(clock)).unwrap());
    let mut chance = Chance(5);
    for day in 0..12 {
        write(&store, &mut a_visit(&mut chance, NOW - f64::from(day) * DAY / 2.0), true);
    }
    let time = Rc::clone(clock);
    (Rc::clone(&store), Page::new(store, Rc::new(move || time.get())))
}

fn nothing() -> Told {
    Told { problems: Vec::new(), shop: None, verdict: None, under: Vec::new() }
}

fn drawn(page: &mut Page, told: &Told, good: i64) -> String {
    page.parts(told, good, 10).unwrap().iter().map(|part| types::Json::from(part.message()).written()).collect()
}

/// The questions that read many rows: a glance at the worlds or at the number of listings is none.
fn read(store: &Store) -> usize {
    store.take_asked().iter().filter(|query| query.contains("join visits") || query.contains("from sales")).count()
}

#[test]
fn ten_drawings_with_nothing_changed_read_the_store_as_one_does() {
    let clock = at(NOW);
    let (store, mut page) = page(&clock);
    let first = drawn(&mut page, &nothing(), -10);
    assert!(read(&store) > 0);
    for _ in 0..9 {
        clock.set(clock.get() + 0.1);
        assert_eq!(drawn(&mut page, &nothing(), -10), first);
    }
    let problem = Told { problems: vec!["no disk".to_owned()], ..nothing() };
    assert!(drawn(&mut page, &problem, -10).contains("no disk"));
    assert_eq!(read(&store), 0);
}

#[test]
fn each_change_builds_the_page_again() {
    type Change = fn(&Rc<Store>, &mut Page, &Clock);
    let changes: [(&str, Change); 9] = [
        ("a write", |store, _, _| write(store, &mut a_visit(&mut Chance(9), NOW), true)),
        ("a search", |_, page, _| page.act(Action::Search, Given::Text("Opal".to_owned()))),
        ("a click", |_, page, _| page.act(Action::Unfold("item 1 Opal".to_owned()), Given::Click)),
        ("a category", |_, page, _| page.act(Action::Choose, Given::Choice("kind Etc".to_owned()))),
        ("a page", |_, page, _| page.act(Action::ItemsPage, Given::Offset(3))),
        ("a newest page", |_, page, _| page.act(Action::NewestPage, Given::Offset(3))),
        ("the thresholds", |_, _, _| ()),
        ("a minute", |_, _, clock| clock.set(NOW + 60.0)),
        ("the clock set back", |_, _, clock| clock.set(NOW - 60.0)),
    ];
    for (name, change) in changes {
        let clock = at(NOW);
        let (store, mut page) = page(&clock);
        drawn(&mut page, &nothing(), -10);
        read(&store);
        change(&store, &mut page, &clock);
        store.take_asked();
        drawn(&mut page, &nothing(), if name == "the thresholds" { -30 } else { -10 });
        assert!(read(&store) > 0, "{name}");
    }
}
