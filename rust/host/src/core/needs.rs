//! What the host is handed by the other parts: the engine, the log, the words for what does not read, the icons, and what saves reports.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use types::{Event, Json, ReadArea, Snapshot, UnreadPart};

use crate::given::Hide;
use crate::plugins::{Collector, Drawing};

/// Where the readers looked, and in what kind of picture: all of one picture. Follows `leafpeek.engine.loop.Looked`, where each field is explained.
#[derive(Debug, Clone, PartialEq)]
pub struct Looked {
    /// In the order in which the readers ran.
    pub areas: Vec<(&'static str, ReadArea)>,
    /// The width and height of the last picture.
    pub picture: Option<(i64, i64)>,
    pub surface: Option<String>,
    pub unread: Vec<UnreadPart>,
    pub time: Option<f64>,
    pub perhaps: Vec<UnreadPart>,
    pub taken: bool,
    pub over: bool,
    pub before_play: bool,
    pub played: bool,
}

impl Default for Looked {
    fn default() -> Self {
        let (areas, unread, perhaps) = (Vec::new(), Vec::new(), Vec::new());
        Self { areas, picture: None, surface: None, unread, time: None, perhaps, taken: true, over: false, before_play: false, played: false }
    }
}

impl Looked {
    pub fn area(&self, name: &str) -> Option<&ReadArea> {
        self.areas.iter().find(|(own, _)| *own == name).map(|(_, area)| area)
    }
}

/// How reading goes. Follows `leafpeek.engine.reading_status.ReadingStatus`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Reading {
    /// "waiting", "reading" or "no_picture".
    pub state: &'static str,
    /// Why there is none, by the word of `CaptureReason`.
    pub reason: Option<&'static str>,
    pub per_second: Option<i64>,
}

/// News of the engine that wait to be fetched. Follows `leafpeek.engine.subscriptions.Subscription`.
pub trait Subscribed: Send + Sync {
    fn poll(&self) -> Vec<Event>;
    /// No more of them; those waiting can still be fetched.
    fn end(&self);
}

/// The engine as the host uses it, with its state. Every function can be called from any thread.
pub trait Reads: Send + Sync {
    /// `engine.state._looked`
    fn looked(&self) -> Arc<Looked>;
    /// `engine.state.snapshot()`
    fn values(&self) -> Arc<Snapshot>;
    /// `engine.state._of_one_picture()`
    fn of_one_picture(&self) -> (Arc<Snapshot>, Arc<Looked>);
    fn reading(&self) -> Reading;
    fn picture_time(&self) -> Option<f64>;
    fn new_picture_time(&self) -> Option<f64>;
    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed>;
    /// Only these panels are read from the next picture on; None for all.
    fn need(&self, panels: Option<BTreeSet<String>>);
    /// The most pictures a second: `FrameInput.set_rate`.
    fn set_rate(&self, pictures: i64);
    /// Reads in the background from now on. The error says what the input lacks.
    fn start(&self) -> Result<(), String>;
    fn stop(&self);
}

/// How the host has its engine made, once the settings are read.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Wanted {
    /// "auto", "crossover" or "windows".
    pub font_set: String,
    /// The folder for the items that are learned.
    pub learn: PathBuf,
    /// Development mode's folder for samples of letters. With it, the newest picture is kept too.
    pub samples: Option<PathBuf>,
}

/// What LeafPeek reads now, panel by panel: `leafpeek.host.now.Now`.
pub trait Saying: Send + Sync {
    fn see(&self, looked: &Arc<Looked>, values: &Snapshot);
    fn missed(&self) -> bool;
    /// The view's `now`. `telling`: the plugins that run and have no problem, with what they draw now.
    fn entries(&self, telling: &[(&str, &Drawing)]) -> Json;
}

/// The items' icons: `leafpeek.host.item_icons.ItemIcons`.
pub trait Icons: Send + Sync {
    fn turn(&self, on: bool);
    fn want(&self, ids: &[i64]);
    /// The version of each icon that is there, by its number and in Python's order; None while icons are off.
    fn versions(&self, ids: &BTreeSet<i64>) -> Option<Vec<(i64, String)>>;
    fn png(&self, id: i64, version: &str) -> Option<Arc<[u8]>>;
    fn close(&self);
}

/// The core's log file and its first lines: `leafpeek.host.logs` and `leafpeek.host.early`.
pub trait Logs: Send + Sync {
    /// `started_line(short=…)`
    fn started_line(&self, short: bool) -> String;
    /// A path with the home folder as ~.
    fn shown(&self, path: &Path) -> String;
    /// Opens the core's log at this path, writes these lines first, as information, then what was logged before (`early.release`), and from now on
    /// all that is logged. `sizes`: kilobytes of one file, and how many older ones are kept.
    fn open(&self, path: &Path, sizes: (i64, i64), hide: Option<Hide>, first: &[String]);
    /// Takes the log off again and closes it.
    fn close(&self);
    /// For the operator alone, on standard error.
    fn tell_operator(&self, lines: &[String]);
}

/// What a report of development mode says of each plugin: `Plugins.reports`.
pub type Reports = Arc<dyn Fn() -> Vec<(String, Json)> + Send + Sync>;

/// What saves reports and collection tasks, as the host itself uses it. Follows `leafpeek.host.collecting.Collecting`.
pub trait Reporting: Collector {
    fn hear(&self, reports: Reports);
    /// Starts no report any more.
    fn close(&self);
    /// Waits at most so many seconds for a report that is being saved.
    fn join(&self, seconds: f64);
}
