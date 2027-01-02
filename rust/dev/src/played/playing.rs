//! A plugin while a run is played: what stands around it, what it is told, and what became of that.

use std::cell::Cell;
use std::rc::Rc;
use std::sync::{Arc, Mutex, PoisonError};

use market::analyzer::Analyzer;
use market::proof::folder::Folder;
use market::proof::watched::Watched;
use plugin::{Around, Runner};
use types::{Json, Object};

/// The plugins that have such a book.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Of {
    Market,
    /// The same plugin on a database that refuses each visit of one shop.
    Refused,
}

impl Of {
    pub const ALL: [Self; 2] = [Self::Market, Self::Refused];

    /// As the first line of the book has it.
    pub fn book(self) -> &'static str {
        match self {
            Self::Market => "plugin market",
            Self::Refused => "plugin market refused",
        }
    }

    /// The book's name in `rust/books/`.
    pub fn file(self) -> &'static str {
        match self {
            Self::Market => "market-played.jsonl.gz",
            Self::Refused => "market-refused.jsonl.gz",
        }
    }

    /// The name of its folder among LeafPeek's plugins.
    pub fn plugin(self) -> &'static str {
        match self {
            Self::Market | Self::Refused => "market_analyzer",
        }
    }

    /// The folder that a `hello` names, which is only made up.
    pub fn folder(self) -> &'static str {
        match self {
            Self::Market | Self::Refused => "/leafpeek/plugin-data/market_analyzer",
        }
    }
}

pub const DATABASE: &str = "scans.sqlite3";

/// What a message is told with, beside itself.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Beside {
    /// The computer's clock from here on. A state sets it otherwise, by its own time.
    pub clock: Option<f64>,
    /// What somebody else puts into the plugin's folder before: by its name null for what is taken away, `{"folder": true}`, or `{"database": …}`.
    pub laid: Object,
}

/// What became of a message.
#[derive(Debug, Default)]
pub struct Became {
    /// The drawing; null when none came.
    pub answer: Json,
    pub database: Option<Json>,
    pub log: Vec<String>,
}

type Send = Box<dyn FnMut(&Json) -> Result<Vec<Json>, String>>;

pub struct Playing {
    // The plugin and what watches its database go before the folder, which Windows could not remove else
    send: Option<Send>,
    watched: Option<Watched>,
    /// The plugin's folder, on the disk since SQLite reads and writes it itself.
    folder: Folder,
    /// The rows of a database that was laid.
    known: Option<Json>,
    /// The computer's.
    pub(super) clock: Rc<Cell<f64>>,
    /// Seconds that the computer's clock is ahead of LeafPeek's.
    ahead: i64,
    log: Arc<Mutex<Vec<String>>>,
}

impl Playing {
    /// `ahead`: seconds that the computer's clock is ahead of LeafPeek's. LeafPeek's own begins at 0, so the computer's says just that until a state or a `clock` comes.
    pub fn new(ahead: i64) -> Result<Self, String> {
        let (clock, log) = (Rc::new(Cell::new(ahead as f64)), Arc::default());
        Ok(Self { send: None, watched: None, folder: Folder::new("played")?, known: None, clock, ahead, log })
    }

    /// The plugin as it is when LeafPeek starts it.
    fn started(&self) -> Send {
        let log = Arc::clone(&self.log);
        let log = Box::new(move |line: &str| log.lock().unwrap_or_else(PoisonError::into_inner).push(line.to_owned()));
        let around = Around { files: Arc::new(files::Disk), log, ..Around::for_tests() };
        let clock = Rc::clone(&self.clock);
        let mut runner = Runner::new(Analyzer::new(Rc::new(move || clock.get())), around);
        Box::new(move |message| runner.receive(message))
    }

    /// Only its database, and only while the plugin does not have it open.
    fn lay(&self, laid: &Object) -> Result<(), String> {
        for (name, what) in laid.iter() {
            let path = self.folder.path().join(name);
            let said = |error: std::io::Error| files::said(&error, &path);
            if name != DATABASE || self.watched.is_some() {
                return Err(format!("{name} is not laid into the Market Analyzer's folder, or not at this moment"));
            }
            if path.is_dir() {
                std::fs::remove_dir(&path).map_err(said)?;
            }
            if what.get("folder").is_some() {
                std::fs::create_dir(&path).map_err(said)?;
            } else if let Some(database) = what.get("database") {
                market::proof::evening::lay(database, &path)?;
            } else if !what.is_null() {
                return Err(format!("{name} is of a kind that is not known"));
            }
        }
        Ok(())
    }

    /// Hands the plugin a message as the host does, and says what became of it. A `hello` starts it anew, on the folder as it is.
    pub fn tell(&mut self, beside: &Beside, message: &Json) -> Result<Became, String> {
        let kind = message.get("type").and_then(Json::text).unwrap_or_default();
        let its_own = message.get("time").and_then(Json::number).filter(|_| kind == "state").map(|time| time + self.ahead as f64);
        if let Some(clock) = beside.clock.or(its_own) {
            self.clock.set(clock);
        }
        if kind == "hello" {
            self.send = None; // what ran before has gone, with its hold on the files
        }
        self.lay(&beside.laid)?;
        let mut message = message.clone();
        if let Some(rows) = beside.laid.get(DATABASE).and_then(|laid| laid.get("database")?.get("rows")) {
            self.known = Some(rows.clone());
        }
        if kind == "hello" {
            self.send = Some(self.started());
            if let Json::Object(message) = &mut message {
                message.set("data_folder", self.folder.path().to_string_lossy().into_owned());
            }
        }
        let mut sent = self.send.as_mut().ok_or("a message before the first hello")?(&message)?;
        let answer = sent.pop().unwrap_or_default();
        if !sent.is_empty() {
            return Err(format!("{} messages came back, and a line has room for one", sent.len() + 1));
        }
        let path = self.folder.path().join(DATABASE);
        if self.watched.is_none() && path.is_file() {
            self.watched = Some(Watched::new(&path, self.known.as_ref())?);
        }
        let database = self.watched.as_mut().map_or(Ok(None), Watched::changes)?;
        let log = std::mem::take(&mut *self.log.lock().unwrap_or_else(PoisonError::into_inner));
        Ok(Became { answer, database, log })
    }
}
