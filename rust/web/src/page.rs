//! LeafPeek in a web page: the host with its plugins, as the page's worker calls it (`web/library/src/reader/`). The functions that JavaScript sees are in
//! `page_exports`; everything here also runs on a computer, for the tests.
//!
//! The files that LeafPeek writes are held apart from the reader. After a fault in the reader the worker can still take them and keep them.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::{Files, Memory};
use host::given::{CoreLog, Line, Log};
use host::in_browser::{BrowserReader, Within, put_back};
use host::joining::Console;
use telling::logs::Moment;
use types::{Json, Object};

use crate::plugins;

/// Where LeafPeek writes everything. The worker names files by their path below it.
const FOLDER: &str = "/leafpeek-data";

/// What the worker gives: its clocks and its console.
#[derive(Clone)]
pub struct Surroundings {
    /// Seconds on a clock that never goes back.
    pub steady: Arc<dyn Fn() -> f64 + Send + Sync>,
    /// Milliseconds since 1970.
    pub date: Arc<dyn Fn() -> f64 + Send + Sync>,
    /// Minutes that the wall clock is ahead of UTC at a moment, in milliseconds since 1970.
    pub ahead: Arc<dyn Fn(f64) -> i32 + Send + Sync>,
    pub console: Console,
}

/// What a plugin.yaml of our own has to complain of. The tests see that there is nothing.
struct ToConsole(Console);

impl CoreLog for ToConsole {
    fn take(&self, line: Line) {
        (self.0)("error", &line.text);
    }
}

pub struct Page {
    files: Arc<Memory>,
    around: Surroundings,
    reader: Option<BrowserReader>,
}

fn text(given: &[Json], at: usize) -> Result<&str, String> {
    given.get(at).and_then(Json::text).ok_or_else(|| format!("the call needs a text as number {}", at + 1))
}

impl Page {
    pub fn new(files: Arc<Memory>, around: Surroundings) -> Self {
        Self { files, around, reader: None }
    }

    fn started(&self) -> Result<&BrowserReader, String> {
        self.reader.as_ref().ok_or_else(|| "LeafPeek has not been started".to_owned())
    }

    /// Makes the reader. What the browser kept must be back in its folder before (`file_back`).
    fn start(&mut self, system: &str, checking: bool) -> Result<(), String> {
        if self.reader.is_some() {
            return Err("LeafPeek was started before".to_owned());
        }
        let Surroundings { steady, date, ahead, console } = self.around.clone();
        let log: Log = Arc::new(ToConsole(console.clone()));
        let now: Arc<dyn Fn() -> Moment + Send + Sync> = {
            let date = date.clone();
            Arc::new(move || {
                let moment = date();
                Moment { seconds: moment / 1000.0, offset: ahead(moment) }
            })
        };
        let (days, clock): (Arc<dyn Fn() -> String + Send + Sync>, Arc<dyn Fn() -> f64 + Send + Sync>) = {
            let now = now.clone();
            (Arc::new(move || now().iso()), Arc::new(move || date() / 1000.0))
        };
        self.reader = Some(BrowserReader::new(Within {
            folder: PathBuf::from(FOLDER),
            files: self.files.clone(),
            manifests: plugins::manifests(&log)?,
            makes: Box::new(move |manifest, around| plugins::made(&manifest.name, around, &days, &clock)),
            console,
            // Nothing may be given out before it is known what covers what (`leafpeek.host.plain_view.pieces`, which is still to come in Rust)
            showable: Box::new(|_, _| None),
            clock: steady,
            now,
            version: env!("CARGO_PKG_VERSION").to_owned(),
            system: system.to_owned(),
            checking,
        })?);
        Ok(())
    }

    /// Calls a method of `BrowserReader` with texts: a JSON list with its name and what it is given. The answer is text; an error says why in words.
    pub fn call(&mut self, asked: &[u8]) -> Result<String, String> {
        let asked = Json::parse_bytes(asked)?;
        let [name, given @ ..] = asked.list().unwrap_or_default() else { return Err("a call is a list that begins with a name".to_owned()) };
        let nothing = || Ok(String::new());
        match name.text().unwrap_or_default() {
            "start" => self.start(text(given, 0)?, given.get(1) == Some(&Json::Bool(true))).and_then(|()| nothing()),
            "shared_from" => {
                self.started()?.shared_from(text(given, 0)?, given.get(1).and_then(Json::text));
                nothing()
            }
            "again" => self.started()?.again(),
            "step" => self.started()?.step(),
            "handle" => self.started()?.handle(),
            "begin" => self.started()?.begin(),
            "share_over" => {
                self.started()?.share_over();
                nothing()
            }
            "showable" => Ok(self.started()?.showable()),
            "send" => Ok(self.started()?.send(text(given, 0)?)),
            "hand" => Ok(self.started()?.hand(text(given, 0)?, text(given, 1)?).to_string()),
            "close" => {
                self.started()?.close();
                nothing()
            }
            other => Err(format!("LeafPeek knows no call {other:?}")),
        }
    }

    /// A step with a new picture: red, green, blue and opacity of each pixel, row by row.
    pub fn picture(&self, bytes: &[u8], width: usize, height: usize) -> Result<String, String> {
        self.started()?.picture(bytes, width, height)
    }
}

/// Every file, as a JSON list of `{"path", "size", "changed"}`.
pub fn walk(files: &Memory) -> String {
    let one = |file: files::Found| Json::from(Object::new().with("path", file.path).with("size", file.size as i64).with("changed", file.changed));
    files.walk(Path::new(FOLDER)).into_iter().map(one).collect::<Json>().written()
}

pub fn read_file(files: &Memory, path: &str) -> Result<Vec<u8>, String> {
    let path = Path::new(FOLDER).join(path);
    files.read(&path).map_err(|error| files::said(&error, &path))
}

/// Puts a file back that the browser kept. `given` is its path in UTF-8, `length` bytes long, and right after it what the file holds.
pub fn file_back(files: &Memory, given: &[u8], length: usize) -> Result<(), String> {
    let (path, bytes) = given.split_at_checked(length).ok_or("the path is longer than what was given")?;
    put_back(files, Path::new(FOLDER), std::str::from_utf8(path).map_err(|error| error.to_string())?, bytes)
}
