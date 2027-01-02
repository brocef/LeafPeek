//! Plays an evening of the book `rust/books/market.jsonl.gz` (tools/answers_market.py): the messages of the host, one after another, on a database in memory. Or one
//! of `market-held.jsonl.gz` (tools/answers_market_held.py), on a real file that another connection holds now and then.

use std::cell::Cell;
use std::collections::BTreeMap;
use std::rc::Rc;
use std::sync::{Arc, Mutex};

use plugin::{Around, Runner};
use rusqlite::Connection;
use rusqlite::types::Value;
use types::{Json, Object};

use super::folder::Folder;
use crate::analyzer::Analyzer;
use crate::db::{Answer, Db};
use crate::field::Field;
use crate::store::{Outside, Store};

pub type Tables = BTreeMap<String, Vec<Json>>;

/// Another program that has the database open too.
struct Other {
    connection: Db,
    /// What it has begun.
    held: Option<String>,
    /// Behind everything that has the database open, so that it goes last.
    _folder: Folder,
}

impl Other {
    fn hold(&mut self, held: Option<&str>) -> Result<(), String> {
        if self.held.as_deref() == held {
            return Ok(());
        }
        let run = |sql: &str| self.connection.run(sql).map_err(|error| error.to_string());
        if self.held.is_some() {
            run("rollback")?;
        }
        if let Some(held) = held {
            run(held)?;
            self.connection.rows("select count(*) from visits", &[], |line| line.whole(0)).map_err(|error| error.to_string())?; // from here on it reads
        }
        self.held = held.map(str::to_owned);
        Ok(())
    }
}

/// The plugin and the store stand before `other`, whose folder goes when both have closed the database.
pub struct Evening {
    runner: Runner<Analyzer>,
    store: Rc<Store>,
    clock: Rc<Cell<f64>>,
    known: Tables,
    other: Option<Other>,
    log: Arc<Mutex<Vec<String>>>,
}

pub fn value(given: &Json) -> Result<Value, String> {
    Ok(match given {
        Json::Null => Value::Null,
        Json::Whole(_) => given.whole().map(Value::Integer).ok_or("a number too large")?,
        Json::Object(bytes) => {
            let digits = bytes.get("bytes").and_then(Json::text).ok_or("bytes without their digits")?;
            let byte = |at| digits.get(at..at + 2).and_then(|two| u8::from_str_radix(two, 16).ok()).ok_or("bytes that are not hexadecimal");
            Value::Blob((0..digits.len()).step_by(2).map(byte).collect::<Result<_, _>>()?)
        }
        _ => match (given.number(), given.text()) {
            (Some(number), _) => Value::Real(number),
            (_, Some(text)) => Value::Text(text.to_owned()),
            _ => return Err("a value that no database holds".to_owned()),
        },
    })
}

/// A database as it was before LeafPeek opened it.
fn made(database: &Json, connection: Connection) -> Result<Connection, String> {
    let said = |error: rusqlite::Error| error.to_string();
    let list = |of: Option<&Json>| of.and_then(Json::list).unwrap_or_default().to_vec();
    let schema: Vec<String> = list(database.get("schema")).iter().map(|sql| sql.text().unwrap_or_default().to_owned()).collect();
    // A trigger that refuses a row is there for what the plugin writes, and not for the rows that lie there before it
    let (triggers, first): (Vec<String>, Vec<String>) =
        schema.into_iter().partition(|sql| sql.trim_start().get(..14).is_some_and(|begin| begin.eq_ignore_ascii_case("create trigger")));
    connection.execute_batch("pragma foreign_keys = off; begin").map_err(said)?;
    first.iter().try_for_each(|sql| connection.execute_batch(sql)).map_err(said)?;
    for (table, rows) in database.get("rows").and_then(Json::object).into_iter().flat_map(Object::iter) {
        let columns: Vec<String> = {
            let mut asked = connection.prepare(&format!("pragma table_info(\"{table}\")")).map_err(said)?;
            asked.query_map([], |line| line.get::<_, String>(1)).map_err(said)?.collect::<Result<_, _>>().map_err(said)?
        };
        let marks = vec!["?"; columns.len() + 1].join(", ");
        let sql = format!("insert into \"{table}\" (rowid, {}) values ({marks})", columns.iter().map(|name| format!("\"{name}\"")).collect::<Vec<_>>().join(", "));
        let mut put = connection.prepare(&sql).map_err(said)?;
        for row in list(Some(rows)) {
            let values = row.list().unwrap_or_default().iter().map(value).collect::<Result<Vec<_>, _>>()?;
            put.execute(rusqlite::params_from_iter(values)).map_err(said)?;
        }
    }
    triggers.iter().try_for_each(|sql| connection.execute_batch(sql)).map_err(said)?;
    connection.execute_batch("commit").map_err(said)?;
    Ok(connection)
}

/// The columns of each table that such a database has, in their order.
pub fn columns(database: &Json) -> Result<BTreeMap<String, Vec<String>>, String> {
    let schema = Object::new().with("schema", database.get("schema").cloned().unwrap_or_default());
    let connection = made(&schema.into(), Connection::open_in_memory().map_err(|error| error.to_string())?)?;
    let sql = "select m.name, c.name from sqlite_master m, pragma_table_info(m.name) c where m.type = 'table' order by m.name, c.cid";
    let found = || -> rusqlite::Result<Vec<(String, String)>> { connection.prepare(sql)?.query_map([], |line| Ok((line.get(0)?, line.get(1)?)))?.collect() };
    let mut columns = BTreeMap::<String, Vec<String>>::new();
    for (table, column) in found().map_err(|error| error.to_string())? {
        columns.entry(table).or_default().push(column);
    }
    Ok(columns)
}

/// Writes such a database into a file that is not there yet.
pub fn lay(database: &Json, file: &std::path::Path) -> Result<(), String> {
    made(database, Connection::open(file).map_err(|error| error.to_string())?).map(drop)
}

/// Every table's rows, as `Store::tables` gives them, through another connection.
pub(super) fn tables(db: &Db) -> Answer<BTreeMap<String, Vec<Vec<Field>>>> {
    let names = db.rows("select name from sqlite_master where type = 'table' and name not like 'sqlite_%'", &[], |line| line.name(0))?;
    let rows = |name: &String| {
        let columns = db.columns(name)?.len();
        db.rows(&format!("select rowid, * from \"{name}\" order by rowid"), &[], |line| (0..=columns).map(|at| line.field(at)).collect())
    };
    names.into_iter().map(|name| Ok((name.clone(), rows(&name)?))).collect()
}

pub(super) fn told(field: Field) -> Json {
    match field {
        Field::Null => Json::Null,
        Field::Int(number) => number.into(),
        Field::Real(number) => number.into(),
        Field::Text(text) => text.into(),
    }
}

fn into(log: &Arc<Mutex<Vec<String>>>) -> Box<dyn FnMut(&str) + Send> {
    let log = Arc::clone(log);
    Box::new(move |line| {
        if let Ok(mut log) = log.lock() {
            log.extend(line.lines().map(str::to_owned));
        }
    })
}

/// A store on a file of its own, for which it never waits, and another connection to it.
fn on_file(database: Option<&Json>, refuses: Option<&str>, now: Rc<dyn Fn() -> f64>) -> Result<(Store, Other), String> {
    let said = |error: rusqlite::Error| error.to_string();
    let folder = Folder::new("evening")?;
    let path = folder.path().join("scans.sqlite3");
    if let Some(database) = database {
        made(database, Connection::open(&path).map_err(said)?)?;
    }
    let (store, _) = Store::opened(&path, 0, Outside::new(now, Arc::new(files::Disk))).map_err(|error| format!("{error:?}"))?;
    let connection = Db::open(&path, 0).map_err(|error| error.to_string())?;
    if let Some(seller) = refuses {
        let sql = format!("create trigger refuses before insert on visits when new.seller = '{seller}' begin select raise(abort, 'no visits of this seller'); end");
        connection.run(&sql).map_err(|error| error.to_string())?;
    }
    Ok((store, Other { connection, held: None, _folder: folder }))
}

impl Evening {
    /// As version 0.3 played it, without what an NPC shop pays.
    pub fn new(line: &Json) -> Result<Self, String> {
        Self::played(line, Analyzer::without_npc_prices)
    }

    /// As LeafPeek is now, with what an NPC shop pays.
    pub fn with_npc_prices(line: &Json) -> Result<Self, String> {
        Self::played(line, |analyzer| analyzer)
    }

    fn played(line: &Json, choose: fn(Analyzer) -> Analyzer) -> Result<Self, String> {
        let clock = Rc::new(Cell::new(0.0));
        let now: Rc<dyn Fn() -> f64> = {
            let clock = Rc::clone(&clock);
            Rc::new(move || clock.get())
        };
        let database = line.get("database").filter(|database| **database != Json::Null);
        let (store, other) = match line.get("refuses") {
            None => {
                let outside = Outside::new(Rc::clone(&now), Arc::new(files::Memory::new(|| 0.0)));
                let store = match database {
                    None => Store::in_memory(outside),
                    Some(database) => Store::on(made(database, Connection::open_in_memory().map_err(|error| error.to_string())?)?, outside),
                };
                (store.map_err(|error| format!("{error:?}"))?, None)
            }
            Some(refuses) => {
                let (store, other) = on_file(database, refuses.text(), Rc::clone(&now))?;
                (store, Some(other))
            }
        };
        let store = Rc::new(store);
        let known = database.and_then(|database| database.get("rows")?.object()).into_iter().flat_map(Object::iter);
        let known = known.map(|(table, rows)| (table.to_owned(), rows.list().unwrap_or_default().to_vec())).collect();
        let log = Arc::new(Mutex::new(Vec::new()));
        let mut runner = Runner::new(choose(Analyzer::new(now)), Around { log: into(&log), ..Around::for_tests() });
        let notice = line.get("notice").and_then(Json::text).unwrap_or_default().to_owned();
        runner.plugin().open(Rc::clone(&store), notice).map_err(|why| why.to_string())?;
        Ok(Self { runner, store, clock, known, other, log })
    }

    /// The drawing that answers a message, if one does.
    pub fn answer(&mut self, at: f64, message: &Json) -> Result<Option<Json>, String> {
        self.clock.set(at);
        Ok(self.runner.receive(message)?.pop())
    }

    /// What the other program has begun from now on.
    pub fn hold(&mut self, held: Option<&str>) -> Result<(), String> {
        self.other.as_mut().map_or(Ok(()), |other| other.hold(held))
    }

    /// The lines of the plugin's log since the last time it was asked.
    pub fn log(&mut self) -> Vec<String> {
        self.log.lock().map(|mut log| std::mem::take(&mut *log)).unwrap_or_default()
    }

    /// The rows that are gone and new since the last time it was asked. Follows `changes`.
    pub fn changes(&mut self) -> Result<Json, String> {
        let after = match &self.other {
            None => self.store.tables(),
            Some(other) => tables(&other.connection),
        };
        let after = in_form(after.map_err(|why| why.to_string())?);
        let found = changed(&self.known, &after);
        self.known = after;
        Ok(found)
    }
}

/// The tables as the books have them, without those of the looks, which Python never had.
pub fn in_form(tables: BTreeMap<String, Vec<Vec<Field>>>) -> Tables {
    tables
        .into_iter()
        .filter(|(table, _)| !super::is_of_looks(table))
        .map(|(table, rows)| (table, rows.into_iter().map(|row| row.into_iter().map(told).collect()).collect()))
        .collect()
}

/// Which rows are gone and new. Follows `changes`.
pub fn changed(known: &Tables, after: &Tables) -> Json {
    let none = Vec::new();
    let mut found = Object::new();
    let mut names: Vec<&String> = known.keys().chain(after.keys()).collect();
    names.sort();
    names.dedup();
    for table in names {
        let (before, now) = (known.get(table).unwrap_or(&none), after.get(table).unwrap_or(&none));
        if before == now {
            continue;
        }
        let written = |rows: &[Json]| rows.iter().map(Json::written).collect::<std::collections::BTreeSet<_>>();
        let (old, new) = (written(before), written(now));
        let without = |rows: &[Json], other: &std::collections::BTreeSet<String>| rows.iter().filter(|row| !other.contains(&row.written())).cloned().collect::<Json>();
        found.set(table.as_str(), Object::new().with("gone", without(before, &new)).with("new", without(now, &old)));
    }
    found.into()
}
