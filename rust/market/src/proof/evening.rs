//! Plays an evening of the book `rust/books/market.jsonl.gz` (tools/answers_market.py): the messages of the host, one after another, on a database in memory.

use std::cell::Cell;
use std::collections::BTreeMap;
use std::rc::Rc;
use std::sync::Arc;

use plugin::{Around, Runner};
use rusqlite::Connection;
use rusqlite::types::Value;
use types::{Json, Object};

use crate::analyzer::Analyzer;
use crate::field::Field;
use crate::store::{Outside, Store};

pub type Tables = BTreeMap<String, Vec<Json>>;

pub struct Evening {
    runner: Runner<Analyzer>,
    store: Rc<Store>,
    clock: Rc<Cell<f64>>,
    known: Tables,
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
fn made(database: &Json) -> Result<Connection, String> {
    let said = |error: rusqlite::Error| error.to_string();
    let connection = Connection::open_in_memory().map_err(said)?;
    let list = |of: Option<&Json>| of.and_then(Json::list).unwrap_or_default().to_vec();
    connection.execute_batch("pragma foreign_keys = off; begin").map_err(said)?;
    for sql in list(database.get("schema")) {
        connection.execute_batch(sql.text().unwrap_or_default()).map_err(said)?;
    }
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
    connection.execute_batch("commit").map_err(said)?;
    Ok(connection)
}

fn told(field: Field) -> Json {
    match field {
        Field::Null => Json::Null,
        Field::Int(number) => number.into(),
        Field::Real(number) => number.into(),
        Field::Text(text) => text.into(),
    }
}

impl Evening {
    pub fn new(line: &Json) -> Result<Self, String> {
        let clock = Rc::new(Cell::new(0.0));
        let now: Rc<dyn Fn() -> f64> = {
            let clock = Rc::clone(&clock);
            Rc::new(move || clock.get())
        };
        let outside = Outside::new(Rc::clone(&now), Arc::new(files::Memory::new(|| 0.0)));
        let database = line.get("database").filter(|database| **database != Json::Null);
        let store = match database {
            None => Store::in_memory(outside),
            Some(database) => Store::on(made(database)?, outside),
        };
        let store = Rc::new(store.map_err(|error| format!("{error:?}"))?);
        let known = database.and_then(|database| database.get("rows")?.object()).into_iter().flat_map(Object::iter);
        let known = known.map(|(table, rows)| (table.to_owned(), rows.list().unwrap_or_default().to_vec())).collect();
        let mut runner = Runner::new(Analyzer::new(now), Around::for_tests());
        let notice = line.get("notice").and_then(Json::text).unwrap_or_default().to_owned();
        runner.plugin().open(Rc::clone(&store), notice).map_err(|why| why.to_string())?;
        Ok(Self { runner, store, clock, known })
    }

    /// The drawing that answers a message, if one does.
    pub fn answer(&mut self, at: f64, message: &Json) -> Result<Option<Json>, String> {
        self.clock.set(at);
        Ok(self.runner.receive(message)?.pop())
    }

    /// The rows that are gone and new since the last time it was asked. Follows `changes`.
    pub fn changes(&mut self) -> Result<Json, String> {
        let after = in_form(self.store.tables().map_err(|why| why.to_string())?);
        let found = changed(&self.known, &after);
        self.known = after;
        Ok(found)
    }
}

pub fn in_form(tables: BTreeMap<String, Vec<Vec<Field>>>) -> Tables {
    tables.into_iter().map(|(table, rows)| (table, rows.into_iter().map(|row| row.into_iter().map(told).collect()).collect())).collect()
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
