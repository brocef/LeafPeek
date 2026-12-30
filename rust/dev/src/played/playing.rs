//! A plugin while a run is played: what stands around it, what it is told, and what became of that.

use std::cell::Cell;
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, PoisonError};

use files::{Files, Memory};
use market::analyzer::Analyzer;
use market::proof::watched::Watched;
use plugin::{Around, Runner};
use tracker::{Outside, Progression};
use types::{Json, Object};

/// The plugins that have such a book.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Of {
    Tracker,
    Market,
}

impl Of {
    pub const ALL: [Self; 2] = [Self::Tracker, Self::Market];

    /// As the first line of the book has it.
    pub fn book(self) -> &'static str {
        match self {
            Self::Tracker => "plugin tracker",
            Self::Market => "plugin market",
        }
    }

    /// The book's name in `rust/books/`.
    pub fn file(self) -> &'static str {
        match self {
            Self::Tracker => "tracker-played.jsonl.gz",
            Self::Market => "market-played.jsonl.gz",
        }
    }

    /// The name of its folder among LeafPeek's plugins.
    pub fn plugin(self) -> &'static str {
        match self {
            Self::Tracker => "progression_tracker",
            Self::Market => "market_analyzer",
        }
    }

    /// The folder that a `hello` names, which is only made up.
    pub fn folder(self) -> &'static str {
        match self {
            Self::Tracker => "/leafpeek/plugin-data/progression_tracker",
            Self::Market => "/leafpeek/plugin-data/market_analyzer",
        }
    }
}

pub const DATABASE: &str = "scans.sqlite3";

/// What a message is told with, beside itself.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Beside {
    /// The date and time from here on, with the zone.
    pub date: Option<String>,
    /// The computer's clock from here on. A state sets it to its own time otherwise.
    pub clock: Option<f64>,
    /// What somebody else puts into the plugin's folder before: by its name a text, null for what is taken away, `{"folder": true}`, `{"bytes": digits}`, or
    /// `{"database": …}`.
    pub laid: Object,
}

/// What became of a message.
#[derive(Debug, Default)]
pub struct Became {
    /// The drawing; null when none came.
    pub answer: Json,
    /// The files that changed, whole; null for one that is gone.
    pub files: Object,
    pub database: Option<Json>,
    pub log: Vec<String>,
}

type Send = Box<dyn FnMut(&Json) -> Result<Vec<Json>, String>>;

/// The Market Analyzer's folder, on the disk since SQLite reads and writes it itself.
struct OnDisk(PathBuf);

impl OnDisk {
    fn new() -> Result<Self, String> {
        static MADE: AtomicUsize = AtomicUsize::new(0);
        let folder = std::env::temp_dir().join(format!("leafpeek-played-{}-{}", std::process::id(), MADE.fetch_add(1, Ordering::Relaxed)));
        std::fs::create_dir_all(&folder).map_err(|error| files::said(&error, &folder))?;
        Ok(Self(folder))
    }
}

impl Drop for OnDisk {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.0); // the system clears what cannot be removed
    }
}

pub struct Playing {
    of: Of,
    web: bool,
    // The plugin and what watches its database go before the folder, which Windows could not remove else
    send: Option<Send>,
    watched: Option<Watched>,
    on_disk: Option<OnDisk>,
    in_memory: Memory,
    /// The rows of a database that was laid.
    known: Option<Json>,
    /// What the folder in memory held after the last message.
    held: Object,
    date: Arc<Mutex<String>>,
    clock: Rc<Cell<f64>>,
    log: Arc<Mutex<Vec<String>>>,
}

impl Playing {
    pub fn new(of: Of, web: bool) -> Result<Self, String> {
        let in_memory = Memory::new(|| 0.0);
        in_memory.make_folders(Path::new(of.folder())).map_err(|error| error.to_string())?;
        let on_disk = if of == Of::Market { Some(OnDisk::new()?) } else { None };
        let (date, clock, log) = Default::default();
        Ok(Self { of, web, send: None, watched: None, on_disk, in_memory, known: None, held: Object::new(), date, clock, log })
    }

    /// The plugin as it is when LeafPeek starts it.
    fn started(&self) -> Send {
        let log = Arc::clone(&self.log);
        let log = Box::new(move |line: &str| log.lock().unwrap_or_else(PoisonError::into_inner).push(line.to_owned()));
        let files: Arc<dyn Files> = if self.on_disk.is_some() { Arc::new(files::Disk) } else { Arc::new(self.in_memory.clone()) };
        let around = Around { files, log, ..Around::for_tests() };
        match self.of {
            Of::Tracker => {
                let date = Arc::clone(&self.date);
                let outside = Outside { date: Arc::new(move || date.lock().unwrap_or_else(PoisonError::into_inner).clone()), web_page: self.web };
                let mut runner = Runner::new(Progression::new(outside), around);
                Box::new(move |message| runner.receive(message))
            }
            Of::Market => {
                let clock = Rc::clone(&self.clock);
                let mut runner = Runner::new(Analyzer::new(Rc::new(move || clock.get())), around);
                Box::new(move |message| runner.receive(message))
            }
        }
    }

    fn lay(&self, laid: &Object) -> Result<(), String> {
        if let Some(folder) = &self.on_disk {
            return self.lay_on_disk(&folder.0, laid);
        }
        let said = |error: std::io::Error| error.to_string();
        for (name, what) in laid.iter() {
            let path = Path::new(self.of.folder()).join(name);
            if self.in_memory.is_folder(&path) {
                self.in_memory.remove_folder(&path).map_err(said)?;
            } else if self.in_memory.exists(&path) {
                self.in_memory.remove(&path).map_err(said)?;
            }
            if what.get("folder").is_some() {
                self.in_memory.make_folders(&path).map_err(said)?;
            } else if let Some(digits) = what.get("bytes").and_then(Json::text) {
                self.in_memory.write(&path, &bytes(digits)?).map_err(said)?;
            } else if let Some(text) = what.text() {
                self.in_memory.write(&path, text.as_bytes()).map_err(said)?;
            } else if !what.is_null() {
                return Err(format!("{name} is of a kind that is not known"));
            }
        }
        Ok(())
    }

    /// The Market Analyzer's: only its database, and only while the plugin does not have it open.
    fn lay_on_disk(&self, folder: &Path, laid: &Object) -> Result<(), String> {
        for (name, what) in laid.iter() {
            let path = folder.join(name);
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

    /// What lies in the folder in memory now, in the form of `Beside::laid`.
    fn holds(&self) -> Result<Object, String> {
        let said = |error: std::io::Error| error.to_string();
        let mut found = Object::new();
        for path in self.in_memory.list(Path::new(self.of.folder())).map_err(said)? {
            let name = path.file_name().unwrap_or_default().to_string_lossy().into_owned();
            let what: Json = if self.in_memory.is_folder(&path) {
                Object::new().with("folder", true).into()
            } else {
                match String::from_utf8(self.in_memory.read(&path).map_err(said)?) {
                    Ok(text) => text.into(),
                    Err(error) => Object::new().with("bytes", digits(error.as_bytes())).into(),
                }
            };
            found.set(name, what);
        }
        Ok(found)
    }

    /// Hands the plugin a message as the host does, and says what became of it. A `hello` starts it anew, on the folder as it is.
    pub fn tell(&mut self, beside: &Beside, message: &Json) -> Result<Became, String> {
        if let Some(date) = &beside.date {
            date.clone_into(&mut self.date.lock().unwrap_or_else(PoisonError::into_inner));
        }
        let kind = message.get("type").and_then(Json::text).unwrap_or_default();
        let its_own = message.get("time").and_then(Json::number).filter(|_| kind == "state");
        if let Some(clock) = beside.clock.or(its_own) {
            self.clock.set(clock);
        }
        if kind == "hello" {
            self.send = None; // what ran before has gone, with its hold on the files
        }
        self.lay(&beside.laid)?;
        let before = if beside.laid.is_empty() { std::mem::take(&mut self.held) } else { self.holds()? };
        let mut message = message.clone();
        if let Some(rows) = beside.laid.get(DATABASE).and_then(|laid| laid.get("database")?.get("rows")) {
            self.known = Some(rows.clone());
        }
        if kind == "hello" {
            self.send = Some(self.started());
            if let (Some(folder), Json::Object(message)) = (&self.on_disk, &mut message) {
                message.set("data_folder", folder.0.to_string_lossy().into_owned());
            }
        }
        let mut sent = self.send.as_mut().ok_or("a message before the first hello")?(&message)?;
        let answer = sent.pop().unwrap_or_default();
        if !sent.is_empty() {
            return Err(format!("{} messages came back, and a line has room for one", sent.len() + 1));
        }
        let mut files = Object::new();
        self.held = self.holds()?;
        self.held.iter().filter(|(name, what)| before.get(name) != Some(*what)).for_each(|(name, what)| files.set(name, what.clone()));
        before.names().filter(|name| !self.held.has(name)).for_each(|name| files.set(name, Json::Null));
        let database = self.on_disk.as_ref().map(|folder| folder.0.join(DATABASE)).filter(|path| self.watched.is_none() && path.is_file());
        if let Some(path) = database {
            self.watched = Some(Watched::new(&path, self.known.as_ref())?);
        }
        let database = self.watched.as_mut().map_or(Ok(None), Watched::changes)?;
        let log = std::mem::take(&mut *self.log.lock().unwrap_or_else(PoisonError::into_inner));
        Ok(Became { answer, files, database, log })
    }
}

fn digits(bytes: &[u8]) -> String {
    bytes.iter().map(|byte| format!("{byte:02x}")).collect()
}

fn bytes(digits: &str) -> Result<Vec<u8>, String> {
    let two = |two: &[u8]| std::str::from_utf8(two).ok().and_then(|two| u8::from_str_radix(two, 16).ok());
    digits.as_bytes().chunks(2).map(two).collect::<Option<_>>().ok_or_else(|| "no hexadecimal digits".to_owned())
}
