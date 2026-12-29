//! Joins what the engine and the package `telling` offer to what the host wants to be handed. Nothing here decides anything.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, Weak};

use engine::Engine;
use engine::inputs::{FrameInput, PushInput};
use engine::now::Showing;
use engine::subscriptions::Subscription;
use engine::view::{Looked, Shown, Wakes};
use files::Files;
use telling::logs::Moment;
use telling::logs::{self, Core, LogFile, Record};
use telling::now::{ItemRead, Known, Now, Told};
use types::{Event, Json, Snapshot, Value};

use crate::core::{Logs, Reads, Saying, Subscribed, locked};
use crate::driven::Steps;
use crate::given::{Clock, CoreLog, Hide, Level, Line, PluginLog};
use crate::plugins::Drawing;

impl Subscribed for Subscription {
    fn poll(&self) -> Vec<Event> {
        Self::poll(self)
    }

    fn end(&self) {
        Self::end(self);
    }
}

/// An engine with its input, as the host uses the two.
pub struct Reader<I> {
    pub engine: Engine,
    pub input: Arc<I>,
}

impl<I: FrameInput> Reads for Reader<I> {
    fn now(&self) -> Shown {
        self.engine.state().now()
    }

    fn both(&self) -> (Shown, Showing) {
        self.engine.state().both()
    }

    fn wake(&self, wakes: Wakes) {
        self.engine.state().wake(wakes);
    }

    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        self.engine.subscribe(kinds)
    }

    fn need(&self, panels: Option<BTreeSet<String>>) {
        self.engine.need(panels);
    }

    fn set_rate(&self, pictures: i64) {
        self.input.set_rate(pictures as f64);
    }

    fn start(&self) -> Result<(), String> {
        self.engine.start()
    }

    fn stop(&self) {
        self.engine.stop();
    }
}

impl Steps for Reader<PushInput> {
    fn open(&self) {
        // A program hands the pictures over, so there is nothing that could be missing
        _ = self.input.open();
    }

    fn take(&self) {
        self.engine.take(|| Ok(self.input.poll()));
    }
}

/// The sentences for the view, from the engine's own form of a look.
pub struct Sentences {
    state: Mutex<(Now, Option<Arc<Looked>>, u64)>,
}

impl Sentences {
    /// The panels are those that the engine looks for.
    pub fn new(panels: &[&dyn reader::panels::Panel]) -> Self {
        let panel_of = panels.iter().flat_map(|panel| panel.readers().iter().map(|reader| (reader.name().to_owned(), panel.name().to_owned())));
        Self { state: Mutex::new((Now::new(panel_of.collect()), None, 0)) }
    }
}

/// What the sentences ask of the values of one picture.
fn asked(values: &Snapshot) -> telling::now::Values {
    let seen = |name: &str| values.get(name).filter(|accepted| accepted.visible).and_then(|accepted| accepted.value.as_ref());
    let newest = values.0.iter().map(|(_, accepted)| accepted.read_at).reduce(f64::max);
    let seller = match seen("player_shop") {
        Some(Value::PlayerShop(shop)) => Some(shop.seller.is_some()),
        _ => None,
    };
    let item = match seen("equipment_numbers") {
        Some(Value::EquipmentNumbers(numbers)) => {
            numbers.first().filter(|first| first.name.is_some()).map(|first| if first.stats.is_some() { ItemRead::Stats } else { ItemRead::Name })
        }
        _ => None,
    };
    telling::now::Values { newest, seller, item }
}

/// What a plugin tells, as its drawing holds it.
type Marked = (String, String, String, Option<Vec<(String, Json)>>);

fn known(value: &Json) -> Known {
    match value {
        Json::Whole(number) => Known::Whole(*number),
        Json::Text(word) => Known::Word(word.clone()),
        other => Known::Word(other.written()),
    }
}

impl Saying for Sentences {
    fn see(&self, looked: &Arc<Looked>, values: &Snapshot) {
        let mut state = locked(&self.state);
        let (now, last, number) = &mut *state;
        // Python asks whether it is the same record. Each look of the engine makes a new one
        if !last.as_ref().is_some_and(|last| Arc::ptr_eq(last, looked)) {
            *last = Some(looked.clone());
            *number += 1;
        }
        let looked = telling::now::Looked {
            number: *number,
            time: looked.time,
            taken: looked.taken,
            over: looked.over,
            areas: looked.areas.iter().map(|(name, area)| (*name, area.reason)).collect(),
            unread: looked.unread.clone(),
            perhaps: looked.perhaps.clone(),
        };
        now.see(&looked, asked(values));
    }

    fn missed(&self) -> bool {
        locked(&self.state).0.missed()
    }

    fn entries(&self, telling: &[(&str, &Drawing)]) -> Json {
        let told = |(reader, part, code, facts): &Marked| Told {
            code: (reader.clone(), part.clone(), code.clone()),
            facts: facts.as_ref().map(|facts| facts.iter().map(|(name, value)| (name.clone(), known(value))).collect()),
        };
        let of_one = |drawing: &Drawing| drawing.explains.iter().map(|(at, marks)| (*at, marks.iter().map(told).collect())).collect();
        let telling: Vec<_> = telling.iter().map(|(name, drawing)| ((*name).to_owned(), of_one(drawing))).collect();
        locked(&self.state).0.entries(&telling).iter().map(Json::from).collect()
    }
}

/// Cleans the lines of a log of what a player may not see of this computer.
pub type Hiding = Arc<dyn logs::Hiding>;

/// A browser's console: is given the name of the console's function ("log", "warn" or "error") and the line.
pub type Console = Arc<dyn Fn(&'static str, &str) + Send + Sync>;

/// Where the lines go besides the logs.
#[derive(Clone)]
pub enum Prints {
    /// Standard error: warnings, errors and what the operator must know.
    OnError(Arc<dyn Fn(&str) + Send + Sync>),
    /// Every line from information up. Follows `in_browser.ToConsole`.
    Console(Console),
}

impl Prints {
    fn at_once(&self, line: &str) {
        match self {
            Self::OnError(print) => print(line),
            Self::Console(say) => say("warn", line), // what Python writes on standard error in a browser
        }
    }
}

/// The core's log with its file: lines that come before it is opened are kept for it. Follows `leafpeek/host/early.py` too.
pub struct CoreLogs {
    core: Core,
    around: logs::Around,
    home: Option<PathBuf>,
    version: String,
    /// The operating system, as `system_details` describes it.
    system: String,
    hiding: Option<Hiding>,
    state: Mutex<Opened>,
    prints: Prints,
    /// Nothing is printed any more.
    silent: AtomicBool,
}

thread_local! {
    /// This thread is writing a line of the core's log.
    static WRITING: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

/// Lines that are kept at most before the log opens; later ones are only printed.
const KEPT: usize = 1000;

enum Opened {
    NotYet(Vec<(Record, Moment)>),
    Now(Arc<LogFile>),
    Closed,
}

/// What `CoreLogs` is made with.
pub struct Places {
    pub files: Arc<dyn Files>,
    /// The time of day with its zone.
    pub now: Arc<dyn Fn() -> Moment + Send + Sync>,
    pub clock: Clock,
    pub home: Option<PathBuf>,
    pub version: String,
    pub system: String,
    pub hiding: Option<Hiding>,
}

impl CoreLogs {
    pub fn new(places: Places, prints: Prints) -> Arc<Self> {
        let Places { files, now, clock, home, version, system, hiding } = places;
        Arc::new_cyclic(|logs: &Weak<Self>| {
            let logs = logs.clone();
            let failed = move |text: &str| {
                if let Some(logs) = logs.upgrade() {
                    logs.prints.at_once(text);
                    logs.write(&Record { printed: true, ..Record::new(logs::Level::Warning, "host.logs", text) });
                }
            };
            let around = logs::Around { files, now, clock, failures: Arc::new(logs::Failures::new(Box::new(failed))) };
            let on_error = match &prints {
                Prints::OnError(print) => print.clone(),
                Prints::Console(_) => Arc::new(|_: &str| ()),
            };
            let core = Core::new(Box::new(move |line| on_error(line)));
            Self { core, state: Mutex::new(Opened::NotYet(Vec::new())), around, home, version, system, hiding, prints, silent: AtomicBool::new(false) }
        })
    }

    /// Says where LeafPeek broke off. It can be called on the thread that broke, wherever that was: also in the middle of writing a line, whose locks that thread
    /// still holds, so that then the place is only printed.
    pub fn broke(&self, place: &str) {
        let record = Record::broke(place, std::thread::current().name());
        if WRITING.get() { self.prints.at_once(&record.text) } else { self.write(&record) }
    }

    pub fn write(&self, record: &Record) {
        let outer = WRITING.replace(true); // a log that cannot be written says so in here
        self.write_all(record);
        WRITING.set(outer);
    }

    fn write_all(&self, record: &Record) {
        if let Prints::Console(say) = &self.prints
            && record.level >= logs::Level::Info
            && !record.printed
            && !self.silent.load(Ordering::Relaxed)
        {
            let how = match record.level {
                logs::Level::Error | logs::Level::Critical => "error",
                logs::Level::Warning => "warn",
                _ => "log",
            };
            say(how, &logs::Lines { home: self.home.clone(), ..logs::Lines::default() }.format(record, (self.around.now)()));
        }
        if let Opened::NotYet(kept) = &mut *locked(&self.state)
            && record.level >= logs::Level::Info
            && kept.len() < KEPT
        {
            kept.push((record.clone(), (self.around.now)()));
        }
        self.core.write(record);
    }

    /// Nothing goes to a browser's console any more.
    pub fn silence(&self) {
        self.silent.store(true, Ordering::Relaxed);
    }

    /// The log of the plugin of this name, in the logs folder.
    pub fn plugin_log(&self, folder: &Path, name: &str, sizes: (i64, i64)) -> Arc<dyn PluginLog> {
        let path = folder.join("plugins").join(format!("{name}.log"));
        let lines = logs::Lines { plain: true, hide: self.hiding.clone(), home: self.home.clone() };
        Arc::new(OfPlugin(LogFile::new(self.around.clone(), &path, in_sizes(sizes), Some(folder), lines)))
    }
}

fn in_sizes((file_kb, kept): (i64, i64)) -> (u64, usize) {
    (u64::try_from(file_kb).unwrap_or_default(), usize::try_from(kept).unwrap_or_default())
}

impl CoreLog for CoreLogs {
    fn take(&self, line: Line) {
        let level = match line.level {
            Level::Debug => logs::Level::Debug,
            Level::Info => logs::Level::Info,
            Level::Warning => logs::Level::Warning,
            Level::Error => logs::Level::Error,
            Level::Critical => logs::Level::Critical,
        };
        self.write(&Record { printed: line.printed, ..Record::new(level, line.part, line.text) });
    }
}

impl Logs for CoreLogs {
    fn started_line(&self, short: bool) -> String {
        logs::started_line("LeafPeek", &self.version, (!short).then_some(self.system.as_str()))
    }

    fn shown(&self, path: &Path) -> String {
        logs::shown(path, self.home.as_deref())
    }

    fn open(&self, path: &Path, sizes: (i64, i64), _hide: Option<Hide>, first: &[String]) {
        let lines = logs::Lines { plain: false, hide: self.hiding.clone(), home: self.home.clone() };
        // A line that was kept has the time at which it was said
        let past = Arc::new(Mutex::new(None));
        let (now, then) = (self.around.now.clone(), past.clone());
        let around = logs::Around { now: Arc::new(move || locked(&then).unwrap_or_else(|| now())), ..self.around.clone() };
        let file = Arc::new(LogFile::new(around, path, in_sizes(sizes), None, lines));
        for line in first {
            file.write(&Record::new(logs::Level::Info, "host.host", line));
        }
        // The lock is let go before anything is written: a log that cannot be written says so through `write`
        let before = std::mem::replace(&mut *locked(&self.state), Opened::Now(file.clone()));
        if let Opened::NotYet(kept) = before {
            for (record, when) in kept {
                *locked(&past) = Some(when);
                file.write(&record);
            }
            *locked(&past) = None;
        }
        self.core.attach(&file);
    }

    fn close(&self) {
        if let Opened::Now(file) = std::mem::replace(&mut *locked(&self.state), Opened::Closed) {
            self.core.detach(&file);
        }
    }

    fn tell_operator(&self, lines: &[String]) {
        lines.iter().for_each(|line| self.prints.at_once(line));
    }
}

struct OfPlugin(LogFile);

impl PluginLog for OfPlugin {
    fn line(&self, text: &str, theirs: bool, cut: bool) {
        self.0.write(&Record::plain(text, theirs, cut));
    }

    fn path(&self) -> PathBuf {
        self.0.path().to_path_buf()
    }

    fn close(&self) {
        self.0.close();
    }
}

/// The engine's log as lines of the core's, each with the part that wrote it. Weak, since the logs outlive the engine and not the other way round.
pub fn for_engine(logs: &Arc<CoreLogs>) -> engine::Log {
    let logs: Weak<CoreLogs> = Arc::downgrade(logs);
    engine::Log::with_parts(move |level, part, line| {
        let level = match level {
            engine::Level::Debug => logs::Level::Debug,
            engine::Level::Info => logs::Level::Info,
            engine::Level::Warning => logs::Level::Warning,
            engine::Level::Error => logs::Level::Error,
        };
        if let Some(logs) = logs.upgrade() {
            logs.write(&Record::new(level, part, line));
        }
    })
}
