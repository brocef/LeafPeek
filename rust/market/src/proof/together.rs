//! Plays several LeafPeeks and other programs on one database, step by step: the book of `tools/answers_market_together.py`, which tells the form of a step.

use std::cell::Cell;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::Arc;
use std::time::Duration;

use plugin::{Around, Runner};
use rusqlite::{Connection, OpenFlags};
use types::{Json, Object};

use super::evening::{Tables, changed, in_form, value};
use crate::analyzer::Analyzer;
use crate::store::{Outside, Store};

/// What happens in one evening, in this folder. A store, an analyzer and another program are called by their numbers.
pub struct Together {
    folder: PathBuf,
    clock: Rc<Cell<f64>>,
    stores: BTreeMap<i64, Rc<Store>>,
    games: BTreeMap<i64, Runner<Analyzer>>,
    others: BTreeMap<i64, Connection>,
    /// The file of each store and of each analyzer.
    files: BTreeMap<(&'static str, i64), i64>,
    known: BTreeMap<i64, Tables>,
}

fn whole(step: &Json, name: &str) -> Option<i64> {
    step.get(name).and_then(Json::whole)
}

impl Together {
    pub fn new(folder: &Path) -> Self {
        Self {
            folder: folder.to_owned(),
            clock: Rc::new(Cell::new(0.0)),
            stores: BTreeMap::new(),
            games: BTreeMap::new(),
            others: BTreeMap::new(),
            files: BTreeMap::new(),
            known: BTreeMap::new(),
        }
    }

    fn path(&self, file: i64) -> PathBuf {
        self.folder.join(format!("{file}.sqlite3"))
    }

    /// Does a step, and gives what it said: `draw` (whole), `notice_said` and `error`. `put`: the bytes that stand in the file's place before it.
    pub fn play(&mut self, step: &Json, put: Option<&[u8]>) -> Result<Object, String> {
        self.clock.set(step.get("at").and_then(Json::number).ok_or("a step without a time")?);
        let (store, game, file) = (whole(step, "store"), whole(step, "game"), whole(step, "file"));
        if let (Some(store), Some(file)) = (store, file) {
            self.files.insert(("store", store), file);
            if let Some(bytes) = put {
                std::fs::write(self.path(file), bytes).map_err(|error| error.to_string())?;
                self.known.insert(file, self.rows(file).unwrap_or_default());
            }
        }
        if let (Some(store), Some(game)) = (store, game)
            && let Some(file) = self.files.get(&("store", store))
        {
            self.files.insert(("game", game), *file);
        }
        Ok(self.done(step).unwrap_or_else(|_| Object::new().with("error", true)))
    }

    fn done(&mut self, step: &Json) -> Result<Object, String> {
        let mut found = Object::new();
        let (store, game, file) = (whole(step, "store"), whole(step, "game"), whole(step, "file"));
        let closes = step.get("close").is_some();
        if let Some(other) = whole(step, "other") {
            if closes {
                self.others.remove(&other);
                return Ok(found);
            }
            let refused = |error: rusqlite::Error| error.to_string();
            if !self.others.contains_key(&other) {
                let connection = Connection::open(self.path(file.ok_or("no file")?)).map_err(refused)?;
                connection.busy_timeout(Duration::ZERO).map_err(refused)?;
                self.others.insert(other, connection);
            }
            let connection = self.others.get(&other).ok_or("no such program")?;
            let mut asked = connection.prepare(step.get("sql").and_then(Json::text).unwrap_or_default()).map_err(refused)?;
            let given = step.get("given").and_then(Json::list).unwrap_or_default().iter().map(value).collect::<Result<Vec<_>, _>>()?;
            let mut rows = asked.query(rusqlite::params_from_iter(given)).map_err(refused)?;
            while rows.next().map_err(refused)?.is_some() {}
        } else if let (Some(store), Some(file)) = (store, file) {
            let clock = Rc::clone(&self.clock);
            let mut outside = Outside::new(Rc::new(move || clock.get()), Arc::new(files::Disk));
            if let Some([usual, short]) = step.get("waits").and_then(Json::list) {
                outside.waits = (usual.whole().unwrap_or(0) as u32, short.whole().unwrap_or(0) as u32);
            }
            let (path, wait) = (self.path(file), step.get("wait").and_then(Json::number).unwrap_or(0.0) as u32);
            let made = if step.get("opened").and_then(Json::truth) == Some(true) {
                let (made, notice) = Store::opened(&path, wait, outside).map_err(|error| format!("{error:?}"))?;
                found.set("notice_said", notice);
                made
            } else {
                Store::open(&path, wait, outside).map_err(|error| format!("{error:?}"))?
            };
            self.stores.insert(store, Rc::new(made));
        } else if let (Some(store), true) = (store, closes) {
            self.stores.get(&store).ok_or("no such store")?.close();
        } else if let (Some(store), Some(game)) = (store, game) {
            let clock = Rc::clone(&self.clock);
            let mut runner = Runner::new(Analyzer::new(Rc::new(move || clock.get())).without_npc_prices(), Around::for_tests());
            let store = Rc::clone(self.stores.get(&store).ok_or("no such store")?);
            let opened = runner.plugin().open(store, step.get("notice").and_then(Json::text).unwrap_or_default().to_owned());
            self.games.insert(game, runner);
            opened.map_err(|trouble| trouble.to_string())?;
        } else {
            let runner = game.and_then(|game| self.games.get_mut(&game)).ok_or("no such analyzer")?;
            if step.get("stop").is_some() {
                runner.plugin().close().map_err(|trouble| trouble.to_string())?;
            } else if let Some(draw) = runner.receive(step.get("message").ok_or("no message")?)?.pop() {
                found.set("draw", draw);
            }
        }
        Ok(found)
    }

    /// None while another program holds the file, or when it is damaged.
    fn rows(&self, file: i64) -> Option<Tables> {
        let path = self.path(file);
        if !path.exists() {
            return Some(Tables::new());
        }
        let connection = Connection::open_with_flags(&path, OpenFlags::SQLITE_OPEN_READ_ONLY).ok()?;
        let outside = Outside::new(Rc::new(|| 0.0), Arc::new(files::Disk));
        Store::tables_in(connection, outside).ok().map(in_form)
    }

    /// What changed in the file of this step, or "refused"; None for a step without one.
    pub fn changes(&mut self, step: &Json) -> Option<Json> {
        let of = |name: &'static str| whole(step, name).and_then(|number| self.files.get(&(name, number)).copied());
        let file = whole(step, "file").or_else(|| of("store")).or_else(|| of("game"))?;
        let Some(after) = self.rows(file) else { return Some("refused".into()) };
        let found = changed(self.known.get(&file).unwrap_or(&Tables::new()), &after);
        self.known.insert(file, after);
        Some(found)
    }
}
