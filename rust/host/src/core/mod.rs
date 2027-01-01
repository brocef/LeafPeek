//! The core and the plugins for one player, with any number of displays, or none. Follows `leafpeek/host/host.py`.
//!
//! `Host::start` steps on a thread of its own. A host that its owner steps, as in a browser, is `driven::Driven`.

mod needs;
mod sent;
mod signal;
mod view;

use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use engine::now::Showing;
use engine::view::{Looked, Shown};
use overlay::own_controls::STOPPING;
use types::protocol::send;
use types::{Data, Json, Object, ToJson};

pub use around::locked;
pub use around::log::Logs;
pub use needs::{Icons, Reads, Reporting, Reports, Saying, Subscribed, Wanted};
pub use screen::MOST_WANTED;
pub use sent::{Sent, as_json, check, font_set_of};
pub use signal::Signal;
pub use view::{NOT_DRAWN, NOT_DRAWN_OF_A_PLUGIN, Page};

use crate::data_folder;
use crate::following::Following;
use crate::given::{Clock, Hide, Level, Log, Pause, PluginLog, say};
use crate::held::{self, Problem, Shelf};
use crate::plugins::{self, Events, Loaded, Manifest, News, PANELS, Plugins, Running, Starts, ToShow};
use crate::settings::{self, Changed, File, Group, SETTLED, Setting, TURNED_OFF_ONCE, Value};

pub use crate::plugins::CORE;

/// Seconds for which `stop` waits for the host's own thread to finish its step.
pub const STOP_WAIT: f64 = 5.0;
/// Seconds between two steps, in each of which the plugins get the state. Only what is shown is passed on sooner, to the plugins that asked for every
/// picture.
pub const INTERVAL: f64 = 0.1;
/// The smallest and the largest text of an overlay, compared with the usual size.
pub const SIZES: (f64, f64) = (0.6, 2.5);
pub const RATE_SETTING: &str = "pictures_per_second";
/// Seconds for which the view's notice shows a problem with the settings.
pub const TOLD: f64 = 10.0;
/// The kinds of share that displays know, in the browser's words: a window, a whole screen, a tab.
pub const SURFACES: [&str; 3] = ["window", "monitor", "browser"];
/// How many other kinds are logged and kept, since a page can say another one with each picture.
const ODD_SURFACES: usize = 5;
/// Letters that a display may pass on from an `input` part, and in the id of a part.
pub const LONGEST_TYPED: usize = 200;
pub const LONGEST_ID: usize = 500;
/// The largest whole number that JavaScript holds exactly.
pub const BIGGEST: i64 = (1 << 53) - 1;
/// The panels that are read whoever needs them.
pub const ALWAYS_READ: [&str; 3] = ["status_bar", "minimap", "change_channel"];
/// The values of the core's setting `font_set`, and how a refusal names them.
pub const FONT_SETS: [&str; 3] = ["auto", "crossover", "windows"];
pub const FONT_SET_CHOICES: &str = "auto, crossover or windows";
/// How long `stop` waits for a report that is being saved: `leafpeek.host.collecting.REPORT_WAIT`.
pub const REPORT_WAIT: f64 = 5.0;
/// Both of these when the system ends the program soon. With a second for the settings and two for the plugins they stay below 5.
const SOON: (f64, f64) = (1.0, 0.5);
const PART: &str = "host.host";

/// For a player who is not at this computer: what cleans a text of where things are on it, and the line with which the operator can read it back.
#[derive(Clone)]
pub struct Hidden {
    pub clean: Hide,
    pub legend: String,
}

pub type PluginLogs = Box<dyn Fn(&str, (i64, i64)) -> Option<Arc<dyn PluginLog>> + Send + Sync>;
pub type MakesEngine = Box<dyn FnOnce(&Wanted) -> Result<Arc<dyn Reads>, String>>;

/// What a host is made with. Follows the arguments of `Host.__init__`, where each is explained. All folders are whole paths.
pub struct Options {
    pub folder: PathBuf,
    /// `folder / "settings"` when None.
    pub settings_folder: Option<PathBuf>,
    /// The player's home folder, for a setting that begins with ~.
    pub home: PathBuf,
    /// What `plugins::find` found: LeafPeek's own, those of the player's folders, and last those of `development`.
    pub manifests: Vec<Manifest>,
    pub development: Option<PathBuf>,
    pub browser: bool,
    pub local: bool,
    pub checking: bool,
    /// The pictures a second without a choice. None where neither this host nor a program that follows its settings sets the pace: the setting then
    /// does not exist.
    pub usual_rate: Option<i64>,
    pub log_file_kb: Option<i64>,
    pub log_files_kept: Option<i64>,
    pub font_set: Option<String>,
    pub reads: Option<Vec<String>>,
    pub hide: Option<Hidden>,
    pub collector: Option<Arc<dyn Reporting>>,
    pub icons: Option<Arc<dyn Icons>>,
    pub starts: Arc<dyn Starts>,
    /// The plugins that a player loads from files, which a web page has. Those of them that take their places at the start are among `manifests`.
    pub loaded: Option<Arc<Loaded>>,
    /// The log of a plugin, by its name and the sizes that hold for all logs.
    pub plugin_log: PluginLogs,
    pub saying: Arc<dyn Saying>,
    /// Makes the engine, once the settings are read.
    pub engine: MakesEngine,
    pub shelf: Shelf,
    pub log: Log,
    pub logs: Arc<dyn Logs>,
    pub clock: Clock,
    /// Between two tries at replacing a settings file, and the same at the start and the stop.
    pub pause: Pause,
    pub opening_pause: Pause,
}

/// Why a host cannot be made.
#[derive(Debug)]
pub enum Refused {
    /// Python's ValueError.
    Wrong(String),
    /// Another program keeps the core's settings file open: `leafpeek.held.StillHeld`.
    StillHeld(PathBuf, String),
}

/// What an owner's file can hold, and where it lies.
struct Declared {
    owner: String,
    settings: Vec<Setting>,
    path: PathBuf,
}

impl Declared {
    fn of(owner: &str, file: &File) -> Self {
        Self { owner: owner.to_owned(), settings: file.settings().to_vec(), path: file.path().to_path_buf() }
    }
}

/// What the host holds of one owner's file, for any thread. Replaced whole.
struct Owned {
    values: Arc<Vec<(String, Value)>>,
    /// The settings that could not be written, in the order declared.
    unsaved: Vec<String>,
    /// What the player chose before the overlay kept its own settings.
    earlier: Object,
}

/// Something that the view's notice shows for some seconds.
struct Told {
    text: String,
    level: Level,
    until: f64,
}

/// What changes while the host runs, and is looked at by the views.
struct Moving {
    told: Vec<Told>,
    notice: String,
    scale: i64,
    /// What an overlay said last, None again when one goes.
    text_size: Option<f64>,
    /// The picture's size and scale, as the log last said them.
    seen: Option<((i64, i64), i64)>,
    /// What browsers said they share that no display knows, once it was logged.
    odd_surfaces: BTreeSet<Option<String>>,
    /// The panels that are not read; None before `need` first said it.
    not_needed: Option<Vec<&'static str>>,
    checking: bool,
    /// `look` was called: this host shows what is kept, and no game is shared.
    looking: bool,
    /// Why each plugin's page could not be found or read, as the log last said it.
    unread: BTreeMap<String, String>,
}

/// What displays sent and nobody has handled yet.
#[derive(Default)]
struct Messages {
    waiting: VecDeque<Sent>,
    /// The host stops: nothing more is taken, since nobody would handle it.
    over: bool,
}

/// Wakes the host's own thread, and says what for.
#[derive(Default)]
struct Waking {
    signal: Signal,
    /// Somebody sent something: a whole step, now.
    step: AtomicBool,
    /// There is something new to show.
    picture: AtomicBool,
}

impl Waking {
    fn step(&self) {
        self.step.store(true, Ordering::SeqCst);
        self.signal.set();
    }

    fn picture(&self) {
        self.picture.store(true, Ordering::SeqCst);
        self.signal.set();
    }
}

/// `view` and `send` can be called from any thread.
pub struct Host {
    folder: PathBuf,
    settings_folder: PathBuf,
    home: PathBuf,
    browser: bool,
    log_sizes: (i64, i64),
    reads: Option<Vec<String>>,
    hide: Option<Hidden>,
    icons: Option<Arc<dyn Icons>>,
    collector: Option<Arc<dyn Reporting>>,
    engine: Arc<dyn Reads>,
    saying: Arc<dyn Saying>,
    plugins: Arc<Plugins>,
    news: Arc<dyn Subscribed>,
    /// Each owner's settings, the core's first, then in the order of the plugins. Replaced whole when a plugin takes another's place.
    declared: Mutex<Arc<Vec<Declared>>>,
    files: Mutex<Vec<(String, File)>>,
    loaded: Option<Arc<Loaded>>,
    starts: Arc<dyn Starts>,
    local: bool,
    pause: Pause,
    owned: Arc<Mutex<BTreeMap<String, Owned>>>,
    moving: Mutex<Moving>,
    messages: Mutex<Messages>,
    waking: Arc<Waking>,
    /// Where the shapes are now that follow something. Locked also while the engine is asked, so that no older picture comes after a newer one.
    following: Mutex<Followed>,
    stopped: Signal,
    /// Whether the host's own thread runs, and whether it has ended.
    running: Mutex<bool>,
    ended: Signal,
    shelf: Shelf,
    log: Log,
    logs: Arc<dyn Logs>,
    clock: Clock,
    opening_pause: Pause,
}

/// The engine's events as a plugin gets them.
struct ForPlugins(Arc<dyn Subscribed>);

impl Events for ForPlugins {
    fn poll(&self) -> Vec<News> {
        self.0.poll().iter().map(|event| News { kind: event.kind.to_owned(), message: event.to_json() }).collect()
    }

    fn end(&self) {
        self.0.end();
    }
}

/// The plugins found in the development folder may collect, when there is a collector; the core's log says when that folder gave no plugin. Follows
/// `_allow_development`.
fn allow_development(mut manifests: Vec<Manifest>, development: &Path, collecting: bool, shelf: &Shelf, log: &Log) -> Vec<Manifest> {
    let own = |manifest: &Manifest| manifest.folder.parent() == Some(development);
    if manifests.iter().any(own) {
        for manifest in manifests.iter_mut().filter(|manifest| own(manifest)) {
            manifest.collects |= collecting;
        }
        return manifests;
    }
    let mut found = shelf.files.list(development).unwrap_or_default();
    found.retain(|path| shelf.files.exists(&path.join("plugin.yaml")));
    for path in &found {
        let name = path.file_name().unwrap_or_default().to_string_lossy();
        if let Some(first) = manifests.iter().find(|manifest| manifest.name == name) {
            let (first, path) = (first.folder.display(), path.display());
            say(log, Level::Warning, PART, format!("development mode is on, but the plugin {name} in {first} was found first, so the one in {path} is not used"));
        }
    }
    if found.is_empty() {
        say(log, Level::Warning, PART, "development mode is on, but this copy of LeafPeek has no Development plugin");
    }
    manifests
}

/// A whole number that a setting has, or its declared default where the setting is absent. Follows `leafpeek.host.logs.sizes`.
fn size_of(core: &File, name: &str) -> i64 {
    let default = || settings::core_setting(name).map(|setting| setting.default);
    match core.value(name).cloned().or_else(default).as_ref().map(as_json) {
        Some(Json::Whole(size)) => size,
        _ => 0,
    }
}

impl Host {
    /// Reads or makes the settings files, and makes the engine and the plugins. Nothing runs before `start`.
    pub fn new(options: Options) -> Result<Arc<Self>, Refused> {
        let Options { folder, settings_folder, home, mut manifests, development, browser, local, checking, .. } = options;
        if let Some(unknown) = options.reads.iter().flatten().filter(|name| !PANELS.contains(&name.as_str())).min() {
            let named = python::json::repr_text(unknown);
            return Err(Refused::Wrong(format!("reads must name panels, which are {}, not {named}", PANELS.join(", "))));
        }
        let settings_folder = settings_folder.unwrap_or_else(|| folder.join("settings"));
        if let Some(development) = &development {
            manifests = allow_development(manifests, development, options.collector.is_some(), &options.shelf, &options.log);
        }
        let loaded = options.loaded;
        let places = Places { folder: &settings_folder, local, loaded: loaded.as_deref(), starts: options.starts.as_ref() };
        let opening = Opening { places, home: &home, icons: options.icons.is_some(), usual_rate: options.usual_rate };
        let (files, mut problems) = opening.open(&manifests, &options.shelf, &options.pause, &options.opening_pause)?;
        let Some((_, core)) = files.first() else { return Err(Refused::Wrong("there are no settings of the core".to_owned())) };
        let kept = (size_of(core, "log_file_kb"), size_of(core, "log_files_kept"));
        let log_sizes = (options.log_file_kb.unwrap_or(kept.0), options.log_files_kept.unwrap_or(kept.1));
        if let (Some(icons), Some(Value::Bool(on))) = (&options.icons, core.value("item_icons")) {
            icons.turn(*on);
        }
        let (chosen, problem) = font_set_of(core.value("font_set"));
        problems.extend(problem);
        let engine = (options.engine)(&Wanted {
            font_set: options.font_set.unwrap_or(chosen),
            learn: folder.join("items"),
            samples: options.collector.is_some().then(|| folder.join("samples")),
        })
        .map_err(Refused::Wrong)?;
        if let Some(Json::Whole(rate)) = core.value(RATE_SETTING).map(as_json) {
            engine.set_rate(rate);
        }
        let groups = |owner: &str| manifests.iter().find(|one| one.name == owner).map(|one| one.groups.as_slice()).unwrap_or_default();
        let owned: BTreeMap<String, Owned> = files.iter().map(|(owner, file)| (owner.clone(), Owned::of(owner, file, groups(owner)))).collect();
        let owned = Arc::new(Mutex::new(owned));
        let (values, subscribed, logs, plugin_log) = (owned.clone(), engine.clone(), options.logs.clone(), options.plugin_log);
        let given = plugins::Given {
            subscribe: Arc::new(move |kinds| Arc::new(ForPlugins(subscribed.subscribe(kinds)))),
            settings: Arc::new(move |name| locked(&values).get(name).map(|owned| owned.values.to_vec()).unwrap_or_default()),
            plugin_log: Arc::new(move |name| plugin_log(name, log_sizes)),
            collector: options.collector.clone().map(|collector| collector as Arc<dyn plugins::Collector>),
            hide: options.hide.as_ref().map(|hide| hide.clean.clone()),
            starts: options.starts.clone(),
            files: options.shelf.files.clone(),
            loaded: loaded.clone(),
            log: options.log.clone(),
            clock: options.clock.clone(),
            shown: Arc::new(move |path| logs.shown(path)),
        };
        let plugins = Arc::new(Plugins::new(manifests, &folder.join("plugin-data"), given, checking));
        if let Some(collector) = &options.collector {
            let plugins = Arc::downgrade(&plugins); // they hold the collector, not the other way round
            collector.hear(Arc::new(move || plugins.upgrade().map(|plugins| plugins.reports()).unwrap_or_default()));
        }
        let news = engine.subscribe(&["problem", "capture_resumed", "game_window_found", "game_window_lost"].map(str::to_owned));
        let host = Self {
            declared: Mutex::new(Arc::new(files.iter().map(|(owner, file)| Declared::of(owner, file)).collect())),
            files: Mutex::new(files),
            loaded,
            starts: options.starts,
            local,
            pause: options.pause,
            moving: Mutex::new(Moving {
                told: Vec::new(),
                notice: String::new(),
                scale: 1,
                text_size: None,
                seen: None,
                odd_surfaces: BTreeSet::new(),
                not_needed: None,
                checking,
                looking: false,
                unread: BTreeMap::new(),
            }),
            reads: options.reads,
            hide: options.hide,
            icons: options.icons,
            collector: options.collector,
            saying: options.saying,
            shelf: options.shelf,
            log: options.log,
            logs: options.logs,
            clock: options.clock,
            opening_pause: options.opening_pause,
            messages: Mutex::default(),
            waking: Arc::default(),
            following: Mutex::default(),
            stopped: Signal::default(),
            running: Mutex::new(false),
            ended: Signal::default(),
            folder,
            settings_folder,
            home,
            browser,
            log_sizes,
            engine,
            plugins,
            news,
            owned,
        };
        host.report(problems, Level::Warning);
        host.need();
        Ok(Arc::new(host))
    }

    pub fn folder(&self) -> &Path {
        &self.folder
    }

    /// Kilobytes of one log file, and how many older ones are kept.
    pub fn log_sizes(&self) -> (i64, i64) {
        self.log_sizes
    }

    /// The settings file of an owner, "core" or a plugin's name, which "Configure" opens.
    pub fn settings_file(&self, owner: &str) -> Option<PathBuf> {
        self.declared().iter().find(|one| one.owner == owner).map(|one| one.path.clone())
    }

    fn declared(&self) -> Arc<Vec<Declared>> {
        locked(&self.declared).clone()
    }

    /// The current values of the core, or of a plugin.
    pub fn values(&self, owner: &str) -> Arc<Vec<(String, Value)>> {
        locked(&self.owned).get(owner).map(|owned| owned.values.clone()).unwrap_or_default()
    }

    /// The most pictures a second that the player wants now, where this host has the setting.
    pub fn rate(&self) -> Option<i64> {
        self.values(CORE).iter().find(|(name, _)| name == RATE_SETTING).and_then(|(_, value)| as_json(value).whole())
    }

    fn say(&self, level: Level, text: impl Into<String>) {
        say(&self.log, level, PART, text);
    }

    /// Tells the engine which panels somebody needs now, and the log when that changes. It goes by which plugins are on.
    fn need(&self) {
        let needed: Option<BTreeSet<&str>> = match (&self.reads, &self.plugins.needed()) {
            (Some(own), Some(by_plugins)) => {
                let wanted = |panel: &&str| ALWAYS_READ.contains(panel) || own.iter().chain(by_plugins).any(|one| one == panel);
                Some(PANELS.into_iter().filter(wanted).collect())
            }
            _ => None,
        };
        let not_needed: Vec<&'static str> = PANELS.into_iter().filter(|panel| needed.as_ref().is_some_and(|needed| !needed.contains(panel))).collect();
        let before = locked(&self.moving).not_needed.replace(not_needed.clone());
        if before.as_ref() == Some(&not_needed) {
            return;
        }
        self.engine.need(needed.filter(|_| !not_needed.is_empty()).map(|needed| needed.into_iter().map(str::to_owned).collect()));
        if before.is_some() {
            self.say_what_is_read(); // the first time the log is not open yet: `open` says it
        }
    }

    fn say_what_is_read(&self) {
        let not_needed = locked(&self.moving).not_needed.clone().unwrap_or_default();
        let needed: Vec<&str> = PANELS.into_iter().filter(|panel| !not_needed.contains(panel)).collect();
        let out = if not_needed.is_empty() { "nothing".to_owned() } else { not_needed.join(", ") };
        self.say(Level::Info, format!("what is read: {}; not read, since no plugin that is on needs it: {out}", needed.join(", ")));
    }

    /// Opens the core's log, and reads and steps in the background from then on. The error says what the pictures' input lacks.
    pub fn start(self: &Arc<Self>) -> Result<(), String> {
        self.open();
        let waking = self.waking.clone(); // alone, so that the engine never holds the host
        self.engine.wake(Arc::new(move || waking.picture()));
        self.engine.start()?;
        let host = self.clone();
        let started = std::thread::Builder::new().name("leafpeek host".to_owned()).spawn(move || {
            host.steps();
            host.ended.set();
        });
        started.map_err(|error| error.to_string())?;
        *locked(&self.running) = true;
        Ok(())
    }

    /// A whole step every `INTERVAL` seconds, and at once when a display sent something. A new picture alone only has what is shown passed on, and neither
    /// brings the next step nearer nor puts it off.
    fn steps(&self) {
        let mut due = Instant::now();
        while !self.stopped.is_set() {
            if self.waking.step.swap(false, Ordering::SeqCst) || Instant::now() >= due {
                self.waking.picture.store(false, Ordering::SeqCst); // before the step, which takes the newest
                self.one_step();
                due = Instant::now() + Duration::from_secs_f64(INTERVAL);
            } else if self.waking.picture.swap(false, Ordering::SeqCst) {
                self.guarded(|| self.show((self.clock)()));
            }
            self.waking.signal.wait(due.saturating_duration_since(Instant::now()).as_secs_f64());
            self.waking.signal.clear(); // what is set from here on is found above, or ends the next wait
        }
    }

    /// Opens the core's log, which starts with two lines of its own and then what was logged before it opened. The first half of `Host.start`.
    pub(crate) fn open(&self) {
        let (settings, data) = (&self.settings_folder, &self.folder);
        let first = match &self.hide {
            None => {
                let places = format!("settings in {}, data in {}", self.logs.shown(settings), self.logs.shown(data));
                vec![self.logs.started_line(false), places]
            }
            Some(hide) => {
                let places = format!("settings in {}, data in {}", settings.display(), data.display());
                self.logs.tell_operator(&[self.logs.started_line(false), places, hide.legend.clone()]);
                vec![self.logs.started_line(true)]
            }
        };
        self.logs.open(&self.folder.join("logs").join("core.log"), self.log_sizes, self.hide.as_ref().map(|hide| hide.clean.clone()), &first);
        for plugin in self.plugins.all().iter().filter(|plugin| !plugin.manifest().says_reads) {
            let name = &plugin.manifest().name;
            self.say(Level::Info, format!("the plugin {name} does not say in its plugin.yaml which panels it uses (`reads`), so everything is read while it is on"));
        }
        self.say_what_is_read();
        let until = (self.clock)() + TOLD; // from when a display can show it
        for told in &mut locked(&self.moving).told {
            told.until = until;
        }
    }

    /// A text as this host's player may see it: without this computer's folders when it hides them, else as it is.
    pub fn for_player(&self, text: &str) -> String {
        self.hide.as_ref().map_or_else(|| text.to_owned(), |hide| (hide.clean)(text, false))
    }

    /// Handles the messages that still wait, so that a setting clicked just before is kept. Then the plugins have 2 seconds to save, and changes that
    /// waited for a held file get their last try. Waits at most `STOP_WAIT` seconds for the host's own thread to finish its step.
    pub fn stop(&self) {
        self.stop_all_but_the_log(&|| false);
        self.close_log();
    }

    /// The end of `stop`: nothing more is written into the core's log.
    pub fn close_log(&self) {
        self.logs.close();
    }

    /// `stop` for a program that still writes recordings then, which can fail and must be able to say so in the log: it calls `close_log` after them.
    ///
    /// `soon`: the system ends the program in about 5 seconds, as after its window on Windows was closed. Then nothing is waited for as long, and what the player
    /// chose is written before the plugins save, which can take all the time that is left. It is asked before each step, since that can come while LeafPeek stops already.
    pub fn stop_all_but_the_log(&self, soon: &dyn Fn() -> bool) {
        let waits = || if soon() { SOON } else { (STOP_WAIT, REPORT_WAIT) };
        let stop_wait = waits().0;
        if let Some(icons) = &self.icons {
            icons.close();
        }
        // Before the last look at them, so that none is taken and lost, and nobody who goes on sending keeps the host from its end
        locked(&self.messages).over = true;
        self.stopped.set();
        self.waking.signal.set();
        let settled = !*locked(&self.running) || self.ended.wait(stop_wait);
        if settled {
            self.handle_messages();
        } else {
            // A step is stuck, on a plugin that cannot be written to, say: the messages are left to it
            self.say(Level::Warning, format!("the host's own thread was still busy {stop_wait} seconds after it was asked to stop; stopping anyway"));
        }
        if settled && soon() {
            self.finish_settings();
        }
        if let Some(collector) = &self.collector {
            collector.close();
            collector.join(waits().1);
        }
        self.plugins.close();
        if settled {
            self.finish_settings(); // after the plugins, which must have saved by then
        }
        let done = || self.say(Level::Info, "LeafPeek shut down");
        let soon = soon();
        if soon {
            done(); // the engine may wait for pictures that are being written, and a program that is ended meanwhile says nothing
        }
        self.engine.stop();
        if !soon {
            done();
        }
    }

    /// Writes the changes that are not written yet, within one second for all files together.
    fn finish_settings(&self) {
        let mut files = locked(&self.files);
        let waiting = files.iter().filter(|(_, file)| file.waits()).count();
        let settle = SETTLED.min(0.5 / waiting.max(1) as f64);
        let left = std::cell::Cell::new(1.0 - settle * waiting as f64);
        let pause = |seconds: f64| {
            let seconds = seconds.min(left.get());
            left.set(left.get() - seconds);
            if seconds > 0.0 {
                (self.opening_pause)(seconds);
            }
        };
        for (owner, file) in files.iter_mut().filter(|(_, file)| file.waits()) {
            let problems = file.finish(Some(&pause), Some(&|| (self.opening_pause)(settle)));
            // The view goes on with the values of before, as in Python, which passes nothing on any more
            let values = self.values(owner);
            self.take_over(owner, file);
            if let Some(owned) = locked(&self.owned).get_mut(owner) {
                owned.values = values;
            }
            self.report(problems, Level::Warning);
        }
    }

    /// What somebody did at a display: see `Sent`. The error says why it is refused. What is taken is handled, also when the host stops right after.
    pub fn send(&self, message: &Json) -> Result<(), String> {
        let all = self.declared();
        let declared = |owner: &str| all.iter().find(|one| one.owner == owner).map(|one| one.settings.as_slice());
        let message = check(message, |name| self.knows(name), declared)?;
        if let Sent::Turn { plugin: owner, .. } | Sent::Setting { owner, .. } = &message {
            self.may_change(owner)?;
        }
        self.queue(message)
    }

    /// While this host only looks at what is kept, nothing changes that belongs to a plugin which it holds back. Its file would be written before the plugin is asked (`change`). The error says so.
    fn may_change(&self, owner: &str) -> Result<(), String> {
        match self.plugin(owner).filter(|plugin| self.is_looking() && !plugin.manifest().without_game()) {
            Some(plugin) => Err(format!("{} does not run while no game is shared, so nothing of it can be changed now", plugin.titles().0)),
            None => Ok(()),
        }
    }

    /// Turns a plugin on for good, also one that is held back now. Not for a display: the player has just loaded its file, or has it start again.
    pub fn turn_on(&self, plugin: &str) -> Result<(), String> {
        self.queue(Sent::Turn { plugin: plugin.to_owned(), on: true })
    }

    fn queue(&self, message: Sent) -> Result<(), String> {
        let mut messages = locked(&self.messages);
        if messages.over {
            return Err(STOPPING.to_owned());
        }
        messages.waiting.push_back(message);
        drop(messages);
        self.waking.step();
        Ok(())
    }

    /// Ends the checking: the plugins saved as started are started, after everything sent before this. An error when the host is not checking, or no
    /// longer.
    pub fn begin(&self) -> Result<(), String> {
        if !std::mem::replace(&mut locked(&self.moving).checking, false) {
            return Err("this host is not checking".to_owned());
        }
        self.queue(Sent::Begin)
    }

    /// Ends the checking in another way: of the plugins saved as started only those start that are of use without a game (`Plugins::look`). It never begins after that. An error as from `begin`.
    pub fn look(&self) -> Result<(), String> {
        {
            let mut moving = locked(&self.moving);
            if !std::mem::replace(&mut moving.checking, false) {
                return Err("this host is not checking".to_owned());
            }
            moving.looking = true;
        }
        self.queue(Sent::Look)
    }

    fn is_looking(&self) -> bool {
        locked(&self.moving).looking
    }

    /// Whether this is the name of one of its plugins.
    pub fn knows(&self, plugin: &str) -> bool {
        self.plugin(plugin).is_some()
    }

    /// The host takes the place of one that broke over a fault of LeafPeek's own (`Plugins::rest`).
    pub fn rest_plugins(&self) {
        self.plugins.rest();
    }

    pub(crate) fn plugin(&self, name: &str) -> Option<Arc<Running>> {
        self.plugins.all().iter().find(|plugin| plugin.manifest().name == name).cloned()
    }

    /// Puts a plugin in the place of the one that has its name, or adds it, while LeafPeek runs. The one before it has 2 seconds to save, and the new one starts after that, at one of the next steps. Its settings file is
    /// opened now. `settings_from`: another file of settings, of which it takes those that have the same name and kind, but not whether it is on.
    pub fn put(&self, manifest: Manifest, settings_from: Option<&Manifest>) {
        let name = manifest.name.clone();
        let places = Places { folder: &self.settings_folder, local: self.local, loaded: self.loaded.as_deref(), starts: self.starts.as_ref() };
        // Its file may have changed when it saved, so the one before leaves first; and a file with that name opens anew
        let (mut file, mut problems) = places.file_of(&manifest, &self.shelf, &self.pause);
        problems.extend(file.open(held::TRIES, None));
        if let Some(from) = settings_from {
            let (mut its, _) = places.file_of(from, &self.shelf, &self.pause);
            _ = its.open(held::TRIES, None);
            for setting in its.settings().iter().filter(|setting| setting.name != settings::ADDED) {
                let value = file.setting(&setting.name).filter(|new| new.kind == setting.kind).and_then(|new| new.fit(its.value(&setting.name)?));
                if let Some(value) = value.filter(|value| file.value(&setting.name) != Some(value)) {
                    problems.extend(file.set(&setting.name, value).1);
                }
            }
        }
        let (declared, owned) = (Declared::of(&name, &file), Owned::of(&name, &file, &manifest.groups));
        locked(&self.owned).insert(name.clone(), owned);
        self.plugins.put(manifest);
        // In the order of the plugins, as at the start
        let order: Vec<String> = self.plugins.all().iter().map(|plugin| plugin.manifest().name.clone()).collect();
        let place = |owner: &str| order.iter().position(|name| name == owner).map_or(0, |at| at + 1); // the core's is the first
        let mut files = locked(&self.files);
        files.retain(|(owner, _)| *owner != name);
        files.push((name.clone(), file));
        files.sort_by_key(|(owner, _)| place(owner));
        drop(files);
        self.change_declared(|all| {
            all.retain(|one| one.owner != name);
            all.push(declared);
            all.sort_by_key(|one| place(&one.owner));
        });
        self.report(problems, Level::Warning);
        self.need();
    }

    /// Takes a plugin away while LeafPeek runs. It has 2 seconds to save, unless it was ended (`end_at_once`). Whether there was one.
    pub fn take_away(&self, name: &str) -> bool {
        let found = self.plugins.take_away(name);
        if found {
            locked(&self.files).retain(|(owner, _)| owner != name);
            locked(&self.owned).remove(name);
            self.change_declared(|all| all.retain(|one| one.owner != name));
            self.need();
        }
        found
    }

    /// Nothing of a plugin from a file saves any more, also of one that has left its place.
    pub fn end_at_once(&self, name: &str) {
        self.starts.end_at_once(name);
    }

    /// Whether a plugin from a file runs, or would, under this name.
    pub fn is_from_a_file(&self, name: &str) -> bool {
        self.plugin(name).is_some_and(|plugin| !plugin.manifest().own)
    }

    fn change_declared(&self, change: impl FnOnce(&mut Vec<Declared>)) {
        let mut declared = locked(&self.declared);
        let mut all: Vec<Declared> = declared.iter().map(|one| Declared { owner: one.owner.clone(), settings: one.settings.clone(), path: one.path.clone() }).collect();
        change(&mut all);
        *declared = Arc::new(all);
    }

    /// LeafPeek's own plugin runs again in the place of one from a file, which keeps what it has. `why`: empty when the player wants it. False when no such one stands in for it.
    pub fn go_back(&self, name: &str, why: &str) -> bool {
        let Some((loaded, own)) = self.loaded.as_ref().filter(|_| self.is_from_a_file(name)).and_then(|loaded| Some((loaded, loaded.own(name)?.clone()))) else { return false };
        loaded.steps_aside(name, why);
        self.put(own, None);
        true
    }

    /// One from a file that LeafPeek has turned off, for whatever reason, would leave the player without LeafPeek's own as well. So that one runs again.
    fn put_back_failed(&self) {
        for (name, why) in self.plugins.given_up() {
            // Not every reason names the plugin, and on its own page none has to
            let title = self.plugin(&name).map(|plugin| plugin.titles().0).unwrap_or_else(|| name.clone());
            if self.go_back(&name, &why) {
                let why = if why.starts_with(&title) { why } else { format!("{title}: {why}") };
                // The pages know both endings by their words (web/library/src/pages/Named.tsx)
                let own = if self.plugin(&name).is_some_and(|own| own.on()) { "runs again in its place" } else { "has its place again, and stays off" };
                self.report(vec![format!("{}. LeafPeek's own {own}.", why.trim_end_matches('.'))], Level::Warning);
            }
        }
    }

    /// One step, for a host that its owner steps in place of `start`. Nothing that breaks down in it ends the host.
    pub fn one_step(&self) {
        self.guarded(|| self.step((self.clock)()));
    }

    fn guarded(&self, work: impl FnOnce()) {
        if catch_unwind(AssertUnwindSafe(work)).is_err() {
            self.say(Level::Error, "the host failed");
        }
    }

    /// The last look, and what is shown now. The shapes that follow something are in their places for it from here on.
    fn seen(&self) -> Seen {
        let mut followed = locked(&self.following);
        let (look, showing) = self.engine.both();
        followed.following.see(&look, &showing);
        if !is_same(&followed.look, &look) {
            (followed.number, followed.look) = (followed.number + 1, look.clone());
        }
        Seen { number: followed.number, look, showing }
    }

    /// Passes on what a new picture shows, and nothing else.
    fn show(&self, now: f64) {
        let seen = self.seen();
        if self.plugins.shows() {
            let (scale, text_size) = {
                let moving = locked(&self.moving);
                (moving.scale, moving.text_size)
            };
            self.plugins.show(now, &seen.to_show(now, scale, told_size(text_size)));
        }
    }

    fn step(&self, now: f64) {
        self.handle_messages();
        for number in 0..self.declared().len() {
            let checked = locked(&self.files).get_mut(number).map(|(owner, file)| {
                let (changed, problems) = file.check(now);
                self.take_over(owner, file);
                (owner.clone(), changed, problems)
            });
            if let Some((owner, changed, problems)) = checked {
                self.report(problems, Level::Warning);
                self.act(&owner, &changed);
            }
        }
        self.need(); // before the state is taken: from the next picture on, a plugin that was just turned on has what it uses
        self.take_news();
        let seen = self.seen();
        let Shown { values, looked, picture_time, new_picture_time, .. } = &seen.look;
        self.saying.see(looked, values);
        let (scale, text_size) = self.take_scale(looked);
        let text_size = told_size(text_size);
        let (picture_time, new_picture_time) = (*picture_time, *new_picture_time);
        let state = send::State { time: now, picture_time, new_picture_time, values, areas: &looked.areas, scale, text_size, unread: &looked.unread };
        self.plugins.step_with(now, &state, &seen.to_show(now, scale, text_size));
        self.put_back_failed();
    }

    /// The scale of the picture, or without a status bar the last one known, and the overlay's size of text. The log is told of each new size.
    fn take_scale(&self, looked: &Looked) -> (i64, Option<f64>) {
        let (scale, text_size, new) = {
            let mut moving = locked(&self.moving);
            moving.scale = scale_of(looked).unwrap_or(moving.scale);
            let scale = moving.scale;
            let new = looked.picture.filter(|picture| moving.seen != Some((*picture, scale)));
            if let Some(size) = new {
                moving.seen = Some((size, scale));
            }
            (scale, moving.text_size, new)
        };
        // Once nothing is locked: the log can be slow, and each drawing needs `moving`
        if let Some((width, height)) = new {
            self.say(Level::Info, format!("the game's picture is {width}×{height}, at scale {scale}"));
        }
        (scale, text_size)
    }

    fn take_news(&self) {
        for event in self.news.poll() {
            match event.kind {
                "game_window_found" => {
                    if let Some(Data::Numbers(size)) = event.get("size")
                        && let [width, height, ..] = size.as_slice()
                    {
                        self.say(Level::Info, format!("the game's window was found, {width}×{height}"));
                    }
                }
                "game_window_lost" => self.say(Level::Info, "the game's window was lost"),
                // What is wrong with one panel is said by its sentence (`now`), only while the picture shows it
                _ if event.get("panel").is_some() => {}
                kind => {
                    let text = event.get("text").and_then(Data::text).filter(|_| kind == "problem").unwrap_or_default();
                    let before = std::mem::replace(&mut locked(&self.moving).notice, text.to_owned());
                    if kind == "problem" && text != before {
                        self.say(Level::Warning, format!("the overlay shows: {text}"));
                    }
                }
            }
        }
    }

    /// What the displays sent, in order. One that fails is logged, and the rest are still handled.
    fn handle_messages(&self) {
        loop {
            let next = locked(&self.messages).waiting.pop_front();
            let Some(message) = next else { return };
            if !catch_unwind(AssertUnwindSafe(|| self.handle(message))).unwrap_or(false) {
                self.say(Level::Error, "a message from a display could not be handled");
            }
        }
    }

    /// Whether it could be handled.
    fn handle(&self, message: Sent) -> bool {
        match message {
            Sent::Begin => self.plugins.release(),
            Sent::Look => self.plugins.look(),
            Sent::Click { plugin, id } => return self.plugin(&plugin).map(|plugin| plugin.click(&id)).is_some(),
            Sent::Input { plugin, id, text } => return self.plugin(&plugin).map(|plugin| plugin.input(&id, &text)).is_some(),
            Sent::Page { plugin, id, offset } => return self.plugin(&plugin).map(|plugin| plugin.page(&id, offset)).is_some(),
            Sent::Turn { plugin, on } => return self.change(&plugin, "started", Value::Bool(on)),
            Sent::Setting { owner, name, value } => return value.is_some_and(|value| self.change(&owner, &name, value)),
            Sent::Icons(ids) => {
                if let Some(icons) = &self.icons {
                    icons.want(&ids);
                }
            }
            Sent::TextSize(size) => locked(&self.moving).text_size = size.map(|size| size.clamp(SIZES.0, SIZES.1)),
        }
        true
    }

    /// A change from a display, which is written to the owner's file.
    fn change(&self, owner: &str, name: &str, value: Value) -> bool {
        let made = locked(&self.files).iter_mut().find(|(own, _)| own == owner).and_then(|(_, file)| {
            let value = file.setting(name)?.fit(&value)?; // checked when it was sent; a whole `number` becomes 2.0
            let (changed, problems) = file.set(name, value);
            self.take_over(owner, file);
            Some((changed, problems))
        });
        let Some((changed, problems)) = made else { return false };
        self.report(problems, Level::Warning);
        self.act(owner, &changed);
        // Acted on also when unchanged: a plugin that is off after crashing has `started` true
        if let (Value::Bool(on), "started", Some(plugin)) = (value, name, self.plugin(owner))
            && !changed.iter().any(|(own, _)| own == name)
        {
            plugin.turn(on);
        }
        true
    }

    /// Holds the present values of a file for every thread.
    fn take_over(&self, owner: &str, file: &File) {
        let plugin = self.plugin(owner);
        let groups = plugin.as_ref().map(|plugin| plugin.manifest().groups.as_slice()).unwrap_or_default();
        let found = Owned::of(owner, file, groups);
        locked(&self.owned).insert(owner.to_owned(), found);
    }

    /// Passes on the values that changed, from the file or from a display.
    fn act(&self, owner: &str, changed: &Changed) {
        if changed.is_empty() {
            return;
        }
        let new = |name: &str| changed.iter().find(|(own, _)| own == name).map(|(_, value)| value);
        if owner == CORE {
            let restart = |name: &str| self.declared().iter().find(|one| one.owner == CORE).is_some_and(|one| one.settings.iter().any(|one| one.name == name && one.restart));
            let later: Vec<&str> = changed.iter().map(|(name, _)| name.as_str()).filter(|name| restart(name)).collect();
            if !later.is_empty() {
                self.report(vec![format!("settings/core.yaml: {} applies when LeafPeek next starts", later.join(", "))], Level::Info);
            }
            if let Some(value) = new("data_folder") {
                self.report(data_folder_problem(Some(value), &self.settings_folder, &self.home, &self.shelf).into_iter().collect(), Level::Warning);
            }
            if let (Some(Value::Bool(on)), Some(icons)) = (new("item_icons"), &self.icons) {
                icons.turn(*on);
            }
            if let Some(Json::Whole(rate)) = new(RATE_SETTING).map(as_json) {
                self.engine.set_rate(rate);
            }
            return;
        }
        let Some(plugin) = self.plugin(owner) else { return };
        if let Some(Value::Bool(on)) = new("started") {
            plugin.turn(*on);
        }
        // Python means to leave `started` alone here, but takes the letters of its name for names. So it configures after every change
        plugin.configure();
    }

    /// A line in the log for each, and the view's notice for 10 seconds, kept apart from the engine's notice.
    fn report(&self, problems: Vec<String>, level: Level) {
        for problem in &problems {
            self.say(level, problem.clone());
        }
        let now = (self.clock)();
        let mut moving = locked(&self.moving);
        moving.told.retain(|told| told.until > now && !problems.contains(&told.text));
        moving.told.extend(problems.into_iter().map(|text| Told { text, level, until: now + TOLD }));
    }
}

/// The scale of the picture, None without a panel in it.
fn scale_of(looked: &Looked) -> Option<i64> {
    looked.areas.iter().map(|(_, area)| area.scale).max()
}

/// The size of text as plugins are told it.
fn told_size(chosen: Option<f64>) -> f64 {
    chosen.filter(|size| *size != 0.0).unwrap_or(1.0)
}

/// Whether both are the same look, and not only alike.
fn is_same(one: &Shown, other: &Shown) -> bool {
    Arc::ptr_eq(&one.values, &other.values) && Arc::ptr_eq(&one.looked, &other.looked) && one.picture_time == other.picture_time && one.new_picture_time == other.new_picture_time
}

/// Where the shapes are now that follow something, and the newest look with its number.
#[derive(Default)]
struct Followed {
    following: Following,
    look: Shown,
    number: u64,
}

/// The last look, with its number, and what is shown now.
struct Seen {
    number: u64,
    look: Shown,
    showing: Showing,
}

impl Seen {
    /// What a plugin that only shows something is told. `scale`: the one for a picture without a panel in it.
    fn to_show(&self, now: f64, scale: i64, text_size: f64) -> ToShow<'_> {
        let of = |values, looked, (picture_time, new_picture_time)| {
            let looked: &Looked = looked;
            let scale = scale_of(looked).unwrap_or(scale);
            send::State { time: now, picture_time, new_picture_time, values, areas: &looked.areas, scale, text_size, unread: &looked.unread }
        };
        let Self { number, look, showing } = self;
        let newer = (!showing.look).then(|| of(&showing.values, &showing.looked, (showing.picture_time, showing.new_picture_time)));
        ToShow { number: *number, look: of(&look.values, &look.looked, (look.picture_time, look.new_picture_time)), showing: newer }
    }
}

/// The same check as for the data folder itself, which reads the setting quietly.
fn data_folder_problem(value: Option<&Value>, settings_folder: &Path, home: &Path, shelf: &Shelf) -> Option<String> {
    let Some(Value::Text(value)) = value else { return None };
    let (_, why) = data_folder::chosen(value, settings_folder.parent().unwrap_or(settings_folder), home, shelf.files.as_ref(), true);
    (!why.is_empty()).then(|| format!("settings/core.yaml: {why}"))
}

impl Owned {
    fn of(owner: &str, file: &File, groups: &[Group]) -> Self {
        let names = if owner == CORE {
            vec!["text_size".to_owned(), "capture_delay".to_owned()]
        } else {
            std::iter::once("shown".to_owned()).chain(groups.iter().map(|group| format!("show_{}", group.name))).collect()
        };
        let mut earlier = Object::new();
        for name in names.into_iter().filter(|name| file.setting(name).is_none()) {
            let kept = file.undeclared(&name).map(|value| as_json(&value));
            // No NaN, which not every display could read
            if let Some(kept) = kept.filter(|kept| kept.truth().is_some() || kept.number().is_some_and(|number| (0.0..=1000.0).contains(&number))) {
                earlier.set(name, kept);
            }
        }
        let unsaved = file.settings().iter().map(|setting| setting.name.clone()).filter(|name| file.unsaved().contains(name)).collect();
        Self { values: Arc::new(file.values().to_vec()), unsaved, earlier }
    }
}

/// Where the settings files of plugins lie, and what they can hold.
struct Places<'a> {
    folder: &'a Path,
    local: bool,
    loaded: Option<&'a Loaded>,
    starts: &'a dyn Starts,
}

impl Places<'_> {
    /// The settings file of a plugin, not opened yet, and which of its declarations are left out. One from a file has its own beside it, so that one that stands in for another changes nothing of that one's.
    fn file_of(&self, manifest: &Manifest, shelf: &Shelf, pause: &Pause) -> (File, Vec<String>) {
        let name = &manifest.name;
        let (own, mut problems) = settings::declarations(&manifest.settings.0, manifest.settings.1, name, false);
        problems.extend(manifest.group_problems.iter().cloned());
        let own = settings::for_plugin(manifest.on, own.into_iter().filter(|one| self.local || !one.local).collect());
        let loaded = self.loaded.filter(|_| !manifest.own && self.starts.shuts_in(manifest));
        let (path, label) = match loaded {
            Some(loaded) => (loaded.settings(name), format!("loaded/{name}/settings.yaml")),
            None => (self.folder.join("plugins").join(format!("{name}.yaml")), format!("settings/plugins/{name}.yaml")),
        };
        let off_once = loaded.is_none() && TURNED_OFF_ONCE.contains(&name.as_str());
        (File::new(&path, &label, &manifest.title, own, shelf.clone(), pause.clone(), off_once), problems)
    }
}

/// How the settings files are opened. Follows `Host._open_settings`.
struct Opening<'a> {
    places: Places<'a>,
    home: &'a Path,
    icons: bool,
    usual_rate: Option<i64>,
}

/// Each owner's file, and the problems to tell.
type Opened = (Vec<(String, File)>, Vec<String>);

impl Opening<'_> {
    /// Makes or reads the core's file and each plugin's, and tells which of its groups are left out. Settings marked `local` are left out unless the
    /// host is local, `item_icons` from a host that has no icons, and `pictures_per_second` without a usual rate, which is its default here. Until the
    /// player chooses, its file says `auto`, since the next host to use the file may have another usual rate.
    fn open(&self, manifests: &[Manifest], shelf: &Shelf, pause: &Pause, opening_pause: &Pause) -> Result<Opened, Refused> {
        let wait = |seconds: f64| opening_pause(seconds);
        let (core, mut problems) = settings::core_declarations();
        let core = core.into_iter().filter(|one| (self.places.local || !one.local) && (one.name != "item_icons" || self.icons)).filter_map(|mut one| {
            if one.name == RATE_SETTING {
                one.default = Value::Whole(self.usual_rate?.into());
                one.automatic = true;
            }
            Some(one)
        });
        let path = self.places.folder.join("core.yaml");
        let core = File::new(&path, "settings/core.yaml", "LeafPeek's core", core.collect(), shelf.clone(), pause.clone(), false);
        let mut files = vec![(CORE.to_owned(), core)];
        for manifest in manifests {
            let (file, refused) = self.places.file_of(manifest, shelf, pause);
            problems.extend(refused);
            files.push((manifest.name.clone(), file));
        }
        let mut tries = held::TRIES;
        for (owner, file) in &mut files {
            problems.extend(file.open(tries, Some(&wait)));
            if file.held_back() {
                if owner == CORE {
                    // The defaults would delete, record or download against what the player chose
                    return Err(match held::still(file.path(), "your settings") {
                        Problem::StillHeld(path, text) => Refused::StillHeld(path, text),
                        Problem::Other(error) => Refused::Wrong(error.to_string()),
                    });
                }
                tries = 1; // one second in all, also when a program holds the whole folder
            }
        }
        let folder = files.first().and_then(|(_, core)| data_folder_problem(core.value("data_folder"), self.places.folder, self.home, shelf));
        problems.extend(folder);
        Ok((files, problems))
    }
}
