//! What the Market Analyzer keeps when LeafPeek is killed, or when another program holds the database: the whole plugin on a real file, picture after picture.
//! Follows the tests of these names in tests/test_market_analyzer.py, test_market_own_opening.py, test_market_failed_write.py, test_market_history_refused.py,
//! test_market_locked_start.py and test_market_checks.py. Whole evenings with a file that is held at chance moments are in the book `market-held`.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod folder;

use std::cell::Cell;
use std::fs;
use std::path::Path;
use std::rc::Rc;
use std::sync::{Arc, Mutex};

use files::Disk;
use folder::Folder;
use leafpeek_market::analyzer::Analyzer;
use leafpeek_market::store::{Outside, Store};
use plugin::{Around, Runner};
use rusqlite::Connection;
use types::Json;

const START: f64 = 1_000_000.0;
const DAY: f64 = 86_400.0;
/// Seconds without the shop's window after which its visit is over, after which the next one is another visit, and after which a refused write is tried again.
const GONE: f64 = 5.0;
const JOIN: f64 = 60.0;
const AGAIN: f64 = 10.0;
const ME: &str = "Hero A";
const OTHER: &str = "Seller A";

/// The plugin with its pictures. One that is killed says no goodbye (`kill`), so nothing more is written, and another is begun on the same file.
struct Game {
    runner: Runner<Analyzer>,
    clock: Rc<Cell<f64>>,
    log: Arc<Mutex<Vec<String>>>,
    /// The last drawing, as it is sent.
    drawn: String,
}

impl Game {
    fn new(path: &Path, now: f64) -> Self {
        let clock = Rc::new(Cell::new(now));
        let time: Rc<dyn Fn() -> f64> = {
            let clock = Rc::clone(&clock);
            Rc::new(move || clock.get())
        };
        // Nothing here waits for a lock that will not go
        let (store, notice) = Store::opened(path, 0, Outside::new(Rc::clone(&time), Arc::new(Disk))).map_err(|error| format!("{error:?}")).unwrap();
        let log = Arc::new(Mutex::new(Vec::new()));
        let lines = Arc::clone(&log);
        let mut runner = Runner::new(Analyzer::new(time), Around { log: Box::new(move |line| lines.lock().unwrap().push(line.to_owned())), ..Around::for_tests() });
        runner.plugin().open(Rc::new(store), notice).unwrap();
        Self { runner, clock, log, drawn: String::new() }
    }

    /// Draws one picture with this shop, or none, and lets the time go on.
    fn show(&mut self, shop: Option<&str>, seconds: f64) {
        let now = self.clock.get();
        let shop = shop.map(|shop| format!(r#", "player_shop": {{"value": {shop}, "read_at": {now}, "visible": true}}"#)).unwrap_or_default();
        let message = format!(
            r#"{{"type": "state", "time": {now}, "picture_time": {now}, "new_picture_time": {now}, "values": {{"character_name_folded": {{"value": "{ME}", "read_at": {now}, "visible": true}}{shop}}}, "areas": {{"player_shop": {{"x": 100, "y": 50, "width": 300, "height": 400, "reason": "", "scale": 1}}}}, "scale": 1, "text_size": 1.0, "unread": []}}"#
        );
        if let Some(drawing) = self.runner.receive(&Json::parse(&message).unwrap()).unwrap().pop() {
            self.drawn = drawing.written();
        }
        self.clock.set(now + seconds);
    }

    fn look(&mut self, shop: &str, times: usize) {
        for _ in 0..times {
            self.show(Some(shop), 0.5);
        }
    }

    /// The window is closed, for so long.
    fn close(&mut self, seconds: f64) {
        self.show(None, seconds);
        self.show(None, 0.5);
    }

    /// The program ends as it should.
    fn goodbye(mut self) -> Result<(), String> {
        self.runner.plugin().close().map_err(|why| why.to_string())
    }

    /// Lets go of the file as the system does for a program that is gone, and gives the time.
    fn kill(self) -> f64 {
        self.clock.get()
    }

    fn logged(&self) -> String {
        self.log.lock().unwrap().join("\n")
    }
}

/// The whole list of a shop in sight. `open`: what the button of the player's own shop says, null where there is none.
fn shop(seller: &str, rows: &[(&str, i64)], open: &str) -> String {
    let row = |(at, (name, count)): (usize, &(&str, i64))| {
        let y = 156 + 40 * at;
        format!(r#"{{"name": "{name}", "id": null, "category": "Etc", "count": {count}, "per_bundle": 1, "price": 800, "sold": false, "place": [5, {y}, 200, 36]}}"#)
    };
    let rows: Vec<String> = rows.iter().enumerate().map(row).collect();
    let nothing = vec!["false"; rows.len()].join(", ");
    let text = vec!["true"; rows.len()].join(", ");
    format!(
        r#"{{"title": "Wares", "seller": "{seller}", "rows": [{}], "first_row_visible": true, "last_row_visible": true, "scroll_position": 0, "covered": [{nothing}], "price_end_covered": [{nothing}], "text_in_view": [{text}], "own_open": {open}}}"#,
        rows.join(", ")
    )
}

/// Each line that the file gives for a question, its values with a space between.
fn asked(path: &Path, question: &str) -> Vec<String> {
    let db = Connection::open(path).unwrap();
    let mut asked = db.prepare(question).unwrap();
    let columns = asked.column_count();
    let line = |line: &rusqlite::Row<'_>| {
        let values = (0..columns).map(|at| {
            Ok(match line.get::<_, rusqlite::types::Value>(at)? {
                rusqlite::types::Value::Text(text) => text,
                rusqlite::types::Value::Integer(number) => number.to_string(),
                other => format!("{other:?}"),
            })
        });
        Ok(values.collect::<rusqlite::Result<Vec<_>>>()?.join(" "))
    };
    asked.query_map([], line).unwrap().collect::<Result<_, _>>().unwrap()
}

fn sold(path: &Path) -> Vec<String> {
    asked(path, "select name, items from sales order by rowid")
}

fn visits(path: &Path) -> Vec<String> {
    asked(path, "select seller, finished from visits order by id")
}

/// Another program on the file, until it is dropped.
fn held(path: &Path, begin: &str) -> Connection {
    let other = Connection::open(path).unwrap();
    other.execute_batch(begin).unwrap();
    let _: i64 = other.query_row("select count(*) from sqlite_master", [], |line| line.get(0)).unwrap();
    other
}

/// The own shop was open the day before with 100 Opal, and closed again.
fn last_shop(path: &Path) -> Game {
    let mut game = Game::new(path, START);
    game.look(&shop(ME, &[("Opal", 100)], "true"), 3);
    game.close(DAY);
    game
}

#[test]
fn a_visit_left_open_by_a_crash_does_not_make_its_sales_count_twice() {
    let folder = Folder::new("left-open");
    let path = folder.database();
    let mut game = Game::new(&path, START);
    game.look(&shop(OTHER, &[("Opal", 10)], "null"), 3);
    game.close(JOIN + 1.0);
    game.look(&shop(OTHER, &[("Opal", 6)], "null"), 30);
    assert_eq!((sold(&path), visits(&path)), (vec!["Opal 4".to_owned()], vec!["Seller A 1".to_owned(), "Seller A 0".to_owned()]));
    let mut again = Game::new(&path, game.kill() + 60.0);
    again.look(&shop(OTHER, &[("Opal", 6)], "null"), 3);
    again.close(JOIN + 1.0);
    assert_eq!(sold(&path), ["Opal 4"]);
}

#[test]
fn a_program_killed_after_the_opening_makes_up_no_sale() {
    for pictures in [1, 2, 24, 120] {
        let folder = Folder::new("opening");
        let path = folder.database();
        let mut game = last_shop(&path);
        game.look(&shop(ME, &[("Opal", 60)], "false"), 3);
        game.look(&shop(ME, &[("Opal", 60)], "true"), pictures);
        let mut again = Game::new(&path, game.kill() + 120.0);
        again.look(&shop(ME, &[("Opal", 60)], "true"), 3);
        assert_eq!(sold(&path), [""; 0], "{pictures}");
        again.look(&shop(ME, &[("Opal", 50)], "true"), 3);
        again.close(GONE + 1.0);
        assert_eq!(sold(&path), ["Opal 10"], "{pictures}");
        again.goodbye().unwrap();
    }
}

#[test]
fn a_sale_while_the_program_was_down_is_found_against_the_opening_s_record() {
    let folder = Folder::new("down");
    let path = folder.database();
    let mut game = last_shop(&path);
    game.look(&shop(ME, &[("Opal", 60)], "false"), 3);
    game.look(&shop(ME, &[("Opal", 60)], "true"), 60);
    let mut again = Game::new(&path, game.kill() + 120.0);
    again.look(&shop(ME, &[("Opal", 50)], "true"), 30);
    assert_eq!(sold(&path), ["Opal 10"]);
}

#[test]
fn a_locked_database_while_stocking_loses_nothing() {
    let folder = Folder::new("stocking");
    let path = folder.database();
    let mut game = last_shop(&path);
    let other = held(&path, "begin exclusive");
    game.look(&shop(ME, &[("Topaz", 1)], "false"), 5);
    assert!(game.drawn.contains("0 shop visits not saved yet (database is locked)"), "{}", game.drawn);
    drop(other);
    game.look(&shop(ME, &[("Topaz", 1)], "false"), 30);
    assert_eq!(asked(&path, "select count(*) from stocked"), ["1"]);
    game.close(70.0);
    game.look(&shop(ME, &[("Topaz", 1), ("Opal", 60)], "true"), 3);
    assert_eq!((visits(&path).len(), sold(&path)), (2, Vec::new()));
}

/// Of all three ways to hold a file; and each visit is written in its order.
#[test]
fn what_was_seen_while_the_database_was_locked_is_written_once_it_is_free() {
    for begin in ["begin", "begin immediate", "begin exclusive"] {
        let folder = Folder::new("free");
        let path = folder.database();
        let mut game = Game::new(&path, START);
        let other = held(&path, begin);
        for count in [10, 8, 7] {
            game.look(&shop(OTHER, &[("Opal", count)], "null"), 2);
            game.look(&shop("Seller B", &[("Garnet", 5)], "null"), 2);
            game.close(JOIN + 1.0);
        }
        assert!(game.drawn.contains("6 shop visits not saved yet (database is locked)"), "{begin}: {}", game.drawn);
        drop(other);
        assert_eq!(visits(&path), [""; 0], "{begin}");
        game.close(AGAIN);
        game.show(None, 0.5);
        assert!(!game.drawn.contains("not saved yet"), "{begin}: {}", game.drawn);
        assert_eq!(visits(&path), ["Seller A 1", "Seller B 1", "Seller A 1", "Seller B 1", "Seller A 1", "Seller B 1"], "{begin}");
        assert_eq!(sold(&path), ["Opal 2", "Opal 1"], "{begin}");
    }
}

#[test]
fn sales_already_recorded_are_not_counted_again_after_a_visit_s_end_was_refused() {
    let folder = Folder::new("counted");
    let path = folder.database();
    let mut game = Game::new(&path, START);
    game.look(&shop(OTHER, &[("Opal", 10)], "null"), 3);
    game.close(JOIN + 1.0);
    game.look(&shop(OTHER, &[("Opal", 6)], "null"), 30); // written while the shop is open
    assert_eq!(sold(&path), ["Opal 4"]);
    let other = held(&path, "begin immediate");
    game.close(JOIN + 1.0);
    assert!(game.drawn.contains("not saved yet"), "{}", game.drawn);
    drop(other);
    game.look(&shop(OTHER, &[("Opal", 5)], "null"), 3);
    game.close(AGAIN);
    game.close(JOIN + 1.0);
    assert_eq!(sold(&path), ["Opal 4", "Opal 1"]);
}

#[test]
fn what_waits_is_written_at_the_goodbye_if_the_database_is_free_then() {
    for free in [true, false] {
        let folder = Folder::new("goodbye");
        let path = folder.database();
        let mut game = Game::new(&path, START);
        let other = held(&path, "begin immediate");
        game.look(&shop(OTHER, &[("Opal", 5)], "null"), 1);
        let still = (!free).then_some(other); // or it lets go now
        let ended = game.goodbye();
        assert_eq!(ended.is_ok(), free, "{ended:?}");
        drop(still);
        assert_eq!(visits(&path), if free { vec!["Seller A 1".to_owned()] } else { Vec::new() });
    }
}

/// Locked at the start, so that nothing of it was read; and once it is free it turns out to be no database.
#[test]
fn a_file_that_is_found_damaged_after_the_lock_is_set_aside() {
    let folder = Folder::new("found-damaged");
    let path = folder.database();
    let other = held(&path, "begin exclusive");
    let mut game = Game::new(&path, START);
    game.show(Some(&shop(OTHER, &[("Opal", 7)], "null")), AGAIN);
    drop(other);
    fs::remove_file(&path).unwrap();
    fs::write(&path, "not a database ".repeat(200)).unwrap();
    for _ in 0..3 {
        game.show(None, GONE);
    }
    assert!(game.drawn.contains("scans-damaged.sqlite3") && game.logged().contains("scans-damaged.sqlite3"), "{} {}", game.drawn, game.logged());
    assert_eq!(visits(&path), ["Seller A 1"], "what was seen is in the new one");
    assert_eq!(fs::read(folder.0.join("scans-damaged.sqlite3")).unwrap(), "not a database ".repeat(200).as_bytes());
}

#[test]
fn a_file_that_cannot_be_opened_after_the_lock_is_left_and_the_panel_says_so() {
    let folder = Folder::new("not-opened");
    let path = folder.database();
    let other = held(&path, "begin exclusive");
    let mut game = Game::new(&path, START);
    game.show(Some(&shop(OTHER, &[("Opal", 7)], "null")), AGAIN);
    drop(other);
    fs::remove_file(&path).unwrap();
    fs::create_dir(&path).unwrap();
    for _ in 0..3 {
        game.show(None, GONE);
    }
    assert!(game.drawn.contains("could not be opened") && game.drawn.contains("Until it stops: 1 visit, 1 listing"), "{}", game.drawn);
    assert_eq!(folder.names(), ["scans.sqlite3"]);
}
