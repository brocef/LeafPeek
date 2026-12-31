//! Plugins that can be turned on and off, and are started again after a crash. Follows `Running` and `Plugins`.

use std::cell::RefCell;
use std::collections::{BTreeSet, VecDeque};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, Weak};
use std::thread::JoinHandle;

use types::protocol::{PROTOCOL, send};
use types::{Json, Object};

use super::flag::Flag;
use super::{Drawing, Manifest, PART, Portion, Run, Start, Starts, VERSION, locked, threads};
use crate::core::as_json;
use crate::given::{Clock, Hide, Level, Log, PluginLog, say};
use crate::settings::{ADDED, Value};

/// Messages on their way to a plugin; more events wait in its subscription, under the rules of design section 7.6.
const MOST_WAITING: usize = 100;
/// Messages on their way to a plugin, with which no more clicks are taken.
const MOST_CLICKS: usize = 10;
/// A plugin that crashes this often in this many seconds is turned off.
const CRASHES: usize = 5;
const PERIOD: f64 = 600.0;
/// Seconds a plugin has to end.
pub const PATIENCE: f64 = 2.0;
/// Seconds until a plugin is tried again that never began though nothing is wrong with it.
const TRY_AGAIN: f64 = 10.0;
/// Seconds after which a plugin that was started again is well.
const STEADY: f64 = 10.0;
/// Seconds for which LeafPeek's line about a run's end waits for the end of that run's output.
const OUTPUT_WAIT: f64 = 1.0;

/// One event for a plugin, as its message holds it: `kind`, `stint`, `time`, `sequence` and `data`.
pub struct News {
    pub kind: String,
    pub message: Json,
}

/// A plugin's subscription to the engine's events.
pub trait Events: Send + Sync {
    fn poll(&self) -> Vec<News>;
    /// No more events; those waiting can still be polled.
    fn end(&self);
}

/// What does what the Development plugin asks (`collecting.rs`).
pub trait Collector: Send + Sync {
    fn ask(&self, message: &Json, answer: Arc<dyn Fn(Json) + Send + Sync>);
    fn folder(&self) -> PathBuf;
    fn pictures_from(&self) -> Option<String>;
    /// Ends a recording that goes on.
    fn end(&self);
}

/// Subscribes to these kinds of events.
pub type Subscribe = Arc<dyn Fn(&[String]) -> Arc<dyn Events> + Send + Sync>;
/// The present settings of the plugin with this name.
pub type SettingsOf = Arc<dyn Fn(&str) -> Vec<(String, Value)> + Send + Sync>;
/// The log of the plugin with this name.
pub type LogOf = Arc<dyn Fn(&str) -> Option<Arc<dyn PluginLog>> + Send + Sync>;

/// What all plugins of a host are handed.
#[derive(Clone)]
pub struct Given {
    pub subscribe: Subscribe,
    /// A plugin's current settings, by its name, with `started`.
    pub settings: SettingsOf,
    /// The log of the plugin of this name; None: what it writes is read and dropped.
    pub plugin_log: LogOf,
    pub collector: Option<Arc<dyn Collector>>,
    pub hide: Option<Hide>,
    pub starts: Arc<dyn Starts>,
    pub files: Arc<dyn files::Files>,
    pub log: Log,
    pub clock: Clock,
    /// The home folder is written as ~ in the core's log: `leafpeek.host.logs.shown`.
    pub shown: Arc<dyn Fn(&Path) -> String + Send + Sync>,
}

/// A plugin that can be turned on and off, and is started again after a crash. Only the player turns it on or off for good (the host writes `started`); a crash,
/// or turning it off after too many, writes nothing.
///
/// Its subscription to events is made when it is made, if it is on, so before the engine can read a picture: the first picture's events wait for its program, however
/// late that starts. Every later start subscribes just before its program is started. The subscription ends when the plugin is turned off, at every crash, also
/// when no program ever ran, and when LeafPeek stops (design section 7.6).
///
/// Every function takes `&self`, since displays and the host's step call from different threads. `state` is never locked while something else is called that could
/// come back here, as a plugin in the host's own program does.
pub struct Running {
    manifest: Manifest,
    /// What it gets of each state.
    portion: Portion,
    folder: PathBuf,
    given: Given,
    log: Option<Arc<dyn PluginLog>>,
    state: Mutex<State>,
    /// Set once the last thread that writes LeafPeek's lines into its log is done; the next waits for it.
    said: Mutex<Option<Arc<Flag>>>,
    /// The threads that wait for runs that were turned off, for which LeafPeek waits before it ends.
    ending: Mutex<Vec<JoinHandle<()>>>,
    this: Weak<Self>,
}

/// What a plugin that asked for every picture is told: the last look, and what is shown now.
pub struct ToShow<'a> {
    /// Another one for each look, so that each is told once.
    pub number: u64,
    pub look: send::State<'a>,
    /// None where the look is shown as it is.
    pub showing: Option<send::State<'a>>,
}

/// A message with its end.
type Line = Arc<Vec<u8>>;

/// One message with a state, as a line for each different portion of it. Each is made when the first plugin with that portion needs it, and there is no way
/// to a line but with a portion.
struct Lines<'a> {
    make: Box<dyn Fn(&Portion) -> Json + 'a>,
    made: RefCell<Vec<(Portion, Line)>>,
}

impl<'a> Lines<'a> {
    fn new(make: impl Fn(&Portion) -> Json + 'a) -> Self {
        Self { make: Box::new(make), made: RefCell::default() }
    }

    fn of(&self, portion: &Portion) -> Line {
        if let Some((_, line)) = self.made.borrow().iter().find(|(its, _)| its == portion) {
            return line.clone();
        }
        let mut line = (self.make)(portion).written().into_bytes();
        line.push(b'\n');
        let line = Arc::new(line);
        self.made.borrow_mut().push((portion.clone(), line.clone()));
        line
    }
}

/// The message `state`: made from looks alone.
struct OfLooks<'a>(Lines<'a>);

/// The messages `now`, for a plugin that only shows something.
struct Showings<'a> {
    /// The look's; None where every step has a look of its own.
    number: Option<u64>,
    look: Lines<'a>,
    /// What is shown now, when the plugin has the look already.
    showing: Lines<'a>,
    /// Whether that is another than the look, which it then follows at once.
    is_another: bool,
}

impl<'a> Showings<'a> {
    fn new(of: &'a ToShow<'a>) -> Self {
        let now = |to_show, look| Lines::new(move |portion| send::now(&send::Now { to_show, look }, portion));
        Self { number: Some(of.number), look: now(of.look, true), showing: now(of.showing.unwrap_or(of.look), false), is_another: of.showing.is_some() }
    }
}

/// What one step tells the plugins. Each gets one of the two.
struct Told<'a> {
    look: OfLooks<'a>,
    showings: Showings<'a>,
}

struct State {
    on: bool,
    /// Off, whatever its settings say, until `release`.
    held: bool,
    problem: String,
    events: Option<Arc<dyn Events>>,
    process: Option<Arc<dyn Run>>,
    /// The number of the last look that this run was told, when it asked for every picture.
    told_look: Option<u64>,
    /// From then on `step` touches nothing.
    closed: bool,
    crashes: VecDeque<f64>,
    start_at: f64,
    started_at: f64,
    /// The core's log has said that this plugin may not collect.
    refused: bool,
}

/// Sets a flag when it goes, also when the work that holds it breaks down.
struct Done(Arc<Flag>);

impl Drop for Done {
    fn drop(&mut self) {
        self.0.set();
    }
}

impl Running {
    fn new(manifest: Manifest, folder: PathBuf, given: Given, held: bool) -> Arc<Self> {
        let wants = !held && wanted(&manifest, &given);
        let barred = if wants { given.starts.barred(&manifest) } else { None };
        let on = wants && barred.is_none();
        let events = on.then(|| (given.subscribe)(&manifest.events));
        let log = (given.plugin_log)(&manifest.name);
        let state = State {
            on,
            held,
            problem: String::new(),
            events,
            process: None,
            told_look: None,
            closed: false,
            crashes: VecDeque::new(),
            start_at: 0.0,
            started_at: 0.0,
            refused: false,
        };
        let portion = Portion::of(&manifest);
        let new =
            Arc::new_cyclic(|this| Self { manifest, portion, folder, given, log, state: Mutex::new(state), said: Mutex::default(), ending: Mutex::default(), this: this.clone() });
        if let Some(why) = barred {
            new.is_barred(&why);
        }
        new
    }

    pub fn manifest(&self) -> &Manifest {
        &self.manifest
    }

    pub fn on(&self) -> bool {
        locked(&self.state).on
    }

    /// Holds it no longer: it is on if its settings say so now, and subscribed at once, before any program is started.
    fn release(&self) {
        if !std::mem::replace(&mut locked(&self.state).held, false) || !wanted(&self.manifest, &self.given) {
            return;
        }
        if let Some(why) = self.given.starts.barred(&self.manifest) {
            self.is_barred(&why);
            return;
        }
        let events = (self.given.subscribe)(&self.manifest.events);
        let mut state = locked(&self.state);
        (state.on, state.events) = (true, Some(events));
    }

    /// The player wants it, and it may not run here: it stays off and says why, in the log once for as long as the page shows it. Its setting stays as it is, so
    /// that it runs again where it may.
    fn is_barred(&self, why: &str) {
        let problem = format!("{} is off: {why}", self.manifest.title);
        if std::mem::replace(&mut locked(&self.state).problem, problem.clone()) == problem {
            return;
        }
        self.tell(Level::Warning, format!("is off: {why}"));
    }

    fn process(&self) -> Option<Arc<dyn Run>> {
        locked(&self.state).process.clone()
    }

    pub fn drawing(&self) -> Arc<Drawing> {
        self.process().map(|process| process.intake().drawing()).unwrap_or_default()
    }

    /// What the view shows as its problem: a crash's, when there is one, or else why its drawing was refused.
    pub fn shown_problem(&self) -> String {
        let problem = locked(&self.state).problem.clone();
        if problem.is_empty() { self.process().map(|process| process.intake().refused()).unwrap_or_default() } else { problem }
    }

    fn tell(&self, level: Level, text: String) {
        say(&self.given.log, level, PART, format!("the plugin {} {text}", self.manifest.name));
    }

    fn log_shown(&self) -> String {
        (self.given.shown)(&self.log.as_ref().map(|log| log.path()).unwrap_or_default())
    }

    /// `_say`: LeafPeek's own lines in its log, in order. With `after`, they wait until that run's output has ended, for at most `OUTPUT_WAIT` seconds, on a thread of
    /// their own, so that the host's step never waits for them; that run is then silenced before they are written, so they are the last lines of that run.
    fn say(&self, lines: Vec<String>, after: Option<Arc<dyn Run>>) {
        let Some(log) = self.log.clone() else { return };
        let previous = locked(&self.said).clone().filter(|said| !said.is_set());
        let write = move || lines.iter().for_each(|text| log.line(&format!("LeafPeek: {text}"), false, false));
        if after.is_none() && previous.is_none() {
            write();
            return;
        }
        let (clock, done) = (self.given.clock.clone(), Arc::new(Flag::default()));
        *locked(&self.said) = Some(done.clone());
        let (until, done, run) = (clock() + OUTPUT_WAIT, Done(done), after.clone());
        let work = Box::new(move || {
            let _done = done;
            if let Some(previous) = previous {
                previous.wait(OUTPUT_WAIT + 1.0); // it waits at most OUTPUT_WAIT for output; longer only if writing the log is stuck
            }
            if let Some(run) = run {
                run.output_ended(until - clock());
                run.silence();
            }
            write();
        });
        let name = format!("leafpeek log {}", self.manifest.name);
        match after {
            Some(run) => drop(run.aside(work, name)),
            None => drop(threads::aside(work, name)),
        }
    }

    /// Says in both logs how a run that was asked to end ended. `why` is empty when nothing is to be said of one that ended by itself.
    fn ended(&self, process: &Arc<dyn Run>, forced: bool, why: &str) {
        if forced {
            self.tell(Level::Warning, format!("was ended forcibly: it did not end within {PATIENCE} seconds (its log is {})", self.log_shown()));
            self.say(vec![format!("ended forcibly; it did not end within {PATIENCE} seconds")], Some(process.clone()));
        } else if !why.is_empty() {
            self.tell(Level::Info, why.to_string());
            self.say(vec![why.to_string()], Some(process.clone()));
        }
    }

    /// Waits a little for LeafPeek's last lines and for runs that were just turned off, and closes its log.
    fn finish(&self) {
        for thread in std::mem::take(&mut *locked(&self.ending)) {
            let _ = thread.join();
        }
        let said = locked(&self.said).clone();
        if let Some(said) = said {
            said.wait(OUTPUT_WAIT + 1.0);
        }
        if let Some(log) = &self.log {
            log.close();
        }
    }

    pub fn turn(&self, on: bool) {
        if let Some(why) = self.given.starts.barred(&self.manifest) {
            if locked(&self.state).held {
                return;
            }
            if on {
                self.is_barred(&why);
            } else {
                locked(&self.state).problem.clear(); // nobody wants it any more
            }
            return;
        }
        {
            let mut state = locked(&self.state);
            if on == state.on || state.held {
                return;
            }
            (state.on, state.problem, state.start_at) = (on, String::new(), 0.0);
            state.crashes.clear();
        }
        if on {
            return;
        }
        self.tell(Level::Info, "was turned off by the player".to_string());
        self.say(vec!["stopped (turned off by the player)".to_string()], None);
        let Some(process) = self.forget() else { return };
        process.ask_to_end();
        let (this, run, clock) = (self.this.clone(), process.clone(), self.given.clock.clone());
        let end = Box::new(move || {
            let forced = run.end(clock() + PATIENCE);
            if let Some(this) = this.upgrade() {
                this.ended(&run, forced, "");
            }
            // Nothing is said of a run turned off (above, before it ended), so it is silenced here, once its output has ended
            run.output_ended(OUTPUT_WAIT);
            run.silence();
        });
        // The overlay must not wait for it; `finish` does
        if let Some(thread) = process.aside(end, format!("leafpeek end {}", self.manifest.name)) {
            let mut ending = locked(&self.ending);
            ending.retain(|thread| !thread.is_finished());
            ending.push(thread);
        }
    }

    /// Its declared settings, without the one the core adds.
    fn own_settings(&self) -> Vec<(String, Value)> {
        (self.given.settings)(&self.manifest.name).into_iter().filter(|(name, _)| name != ADDED).collect()
    }

    /// Passes its settings on after one changed. One that is not running gets them when it starts.
    pub fn configure(&self) {
        if let Some(process) = self.process() {
            process.send(&send::settings(self.own_settings().iter().map(|(name, value)| (name.as_str(), as_json(value))).collect::<Object>()));
        }
    }

    pub fn click(&self, button: &str) {
        self.pass(&send::click(button));
    }

    /// What a player typed in one of its `input` parts.
    pub fn input(&self, id: &str, text: &str) {
        self.pass(&send::input(id, text));
    }

    /// A display asks for the page of a paged table that starts at `offset`.
    pub fn page(&self, id: &str, offset: i64) {
        self.pass(&send::page(id, offset));
    }

    /// What a page hands the plugin to show. Whether it runs; one that does not never gets it.
    pub fn hand(&self, data: Json) -> bool {
        self.pass(&send::handed(data));
        self.process().is_some()
    }

    fn pass(&self, message: &Json) {
        if let Some(process) = self.process().filter(|process| process.waiting() < MOST_CLICKS) {
            process.send(message); // with more waiting, the goodbye would come too late
        }
    }

    /// From now on `step` touches nothing, and no more events wait for it. The subscription is only ended, not forgotten, since a step that the host stopped
    /// waiting for may still be using it.
    fn close(&self) {
        let events = {
            let mut state = locked(&self.state);
            state.closed = true;
            state.events.clone()
        };
        if let Some(events) = events {
            events.end();
        }
    }

    /// `_forget`: every run that ends while LeafPeek runs (turned off, or crashed) is forgotten here, and its subscription ends, also where no program ran. A task
    /// recording ends with the Development plugin's run, so that none goes on to its longest with no panel to stop it.
    fn forget(&self) -> Option<Arc<dyn Run>> {
        let (process, events) = {
            let mut state = locked(&self.state);
            (state.process.take(), state.events.take())
        };
        if let Some(events) = events {
            events.end();
        }
        if process.is_some()
            && let Some(collector) = self.collector()
        {
            collector.end();
        }
        process
    }

    /// What does what this plugin asks; None for one that may not ask.
    fn collector(&self) -> Option<&Arc<dyn Collector>> {
        self.given.collector.as_ref().filter(|_| self.manifest.collects)
    }

    /// Whether it gets what is shown, from every picture, in place of what looks alone say.
    fn shows(&self) -> bool {
        self.manifest.every_picture()
    }

    /// Passes on what a picture that came between two steps shows, to a plugin that asked for it and runs. All else waits for the next step.
    fn show(&self, now: f64, showings: &Showings) {
        let process = {
            let state = locked(&self.state);
            state.process.clone().filter(|_| state.on && !state.closed && self.shows())
        };
        if let Some(process) = process {
            process.stepped(now); // else no more than two of its drawings would be looked at between two steps
            self.tell_shown(&process, showings);
        }
    }

    /// Each look once, as it is, and what is shown right after it where that is another; between two looks only what is shown.
    fn tell_shown(&self, process: &Arc<dyn Run>, showings: &Showings) {
        let number = showings.number;
        let known = number.is_some() && std::mem::replace(&mut locked(&self.state).told_look, number) == number;
        if known {
            process.send_showing(&showings.showing.of(&self.portion));
        } else {
            let after = showings.is_another.then(|| showings.showing.of(&self.portion));
            process.send_look(&showings.look.of(&self.portion), after.as_ref());
        }
    }

    fn step(&self, now: f64, told: &Told) {
        let (process, start_at) = {
            let state = locked(&self.state);
            if state.closed || !state.on {
                return; // closed: the host stopped waiting for a step still going on
            }
            (state.process.clone(), state.start_at)
        };
        if let Some(process) = &process {
            if let Some(why) = process.never_began() {
                self.put_off(now, &why);
            } else if process.stuck() {
                self.crashed(now, "hangs", Some("read nothing for 10 seconds, so it was ended"));
            } else if !process.running() {
                self.crashed(now, "stopped", None);
            }
        }
        let process = match self.process() {
            Some(process) => process,
            None => {
                let start_at = if process.is_some() { locked(&self.state).start_at } else { start_at };
                if !self.on() || now < start_at || !self.given.starts.ready(&self.manifest) {
                    return;
                }
                if let Some(why) = self.given.starts.barred(&self.manifest) {
                    self.is_barred(&why); // known only now. First, so that no page sees it off without its reason
                    locked(&self.state).on = false;
                    self.forget();
                    return;
                }
                match self.start(now) {
                    Ok(process) => process,
                    Err(why) => {
                        let why = format!("could not start: {why}"); // whatever is wrong with its command must not end the host
                        self.crashed(now, &why, Some(&why));
                        return;
                    }
                }
            }
        };
        let events = {
            let mut state = locked(&self.state);
            if !state.problem.is_empty() && now - state.started_at > STEADY {
                state.problem.clear();
            }
            state.events.clone()
        };
        let news = events.filter(|_| process.waiting() <= MOST_WAITING).map(|events| events.poll()).unwrap_or_default();
        for News { kind, mut message } in news {
            if kind == "subscription_closed" {
                self.crashed(now, "is too slow for its events", Some("was too slow for its events"));
                return;
            }
            if let (Some(hide), "problem" | "problem_ended") = (&self.given.hide, kind.as_str())
                && let Json::Object(message) = &mut message
                && let Some(Json::Object(data)) = message.get_mut("data")
                && let Some(Json::Text(text)) = data.get_mut("text")
            {
                *text = hide(text, false); // an error of the engine, with paths of this computer
            }
            process.send(&Object::new().with("type", "event").with("event", message).into());
        }
        process.stepped(now);
        if self.shows() {
            self.tell_shown(&process, &told.showings);
        } else {
            process.send_state(&told.look.0.of(&self.portion));
        }
    }

    fn start(&self, now: f64) -> Result<Arc<dyn Run>, String> {
        if locked(&self.state).events.is_none() {
            // Before its program is started, so that what comes meanwhile waits for it
            let events = (self.given.subscribe)(&self.manifest.events);
            locked(&self.state).events = Some(events);
        }
        let collector = self.collector();
        let (tasks, this) = (collector.map(|collector| collector.folder()), self.this.clone());
        let process = self.given.starts.start(Start {
            manifest: &self.manifest,
            data_folder: &self.folder,
            settings: self.own_settings(),
            log: self.log.clone(),
            started: &|| {
                self.tell(Level::Info, "started".to_string());
                self.say(vec![format!("started (LeafPeek {VERSION}, protocol {PROTOCOL})")], None);
            },
            tasks_folder: tasks.as_deref(),
            on_collect: Arc::new(move |message| {
                if let Some(this) = this.upgrade() {
                    this.collect(message);
                }
            }),
            pictures_from: collector.and_then(|collector| collector.pictures_from()),
            development: self.given.collector.is_some(), // what saves reports is there in development mode alone
            hide: self.given.hide.clone(),
            core_log: self.given.log.clone(),
            clock: self.given.clock.clone(),
        })?;
        let unwanted = {
            let mut state = locked(&self.state);
            if state.on && !state.closed {
                (state.process, state.told_look, state.started_at) = (Some(process.clone()), None, now);
            }
            !state.on || state.closed
        };
        if unwanted {
            process.end(0.0); // it was turned off, or LeafPeek stopped, while its program started: nobody else would end it
        }
        Ok(process)
    }

    /// `_collect`: a `collect` from a run of this plugin, on the thread that reads that run. The answers go to the run that is current then; one that has ended
    /// meanwhile gets nothing.
    fn collect(&self, message: &Json) {
        if let Some(collector) = self.collector() {
            let this = self.this.clone();
            let answer = move |reply: Json| {
                if let Some(process) = this.upgrade().and_then(|this| this.process()) {
                    process.send(&reply);
                }
            };
            collector.ask(message, Arc::new(answer));
        } else if !std::mem::replace(&mut locked(&self.state).refused, true) {
            self.tell(Level::Warning, "asked to collect pictures, which only the Development plugin may do".to_string());
        }
    }

    /// It never began, and not by a fault of its own. It stays on, however often that comes.
    fn put_off(&self, now: f64, why: &str) {
        self.forget();
        {
            let mut state = locked(&self.state);
            state.start_at = now + TRY_AGAIN;
            state.problem = format!("{} could not be loaded: {why}", self.manifest.title);
        }
        let told = format!("could not be loaded: {why}; trying it again in {TRY_AGAIN} seconds");
        self.say(vec![told.clone()], None);
        self.tell(Level::Warning, told);
    }

    /// `why` is what the player is shown after its title; `told`, what its log says; None for how the program ended, which is known only once it was collected.
    fn crashed(&self, now: f64, why: &str, told: Option<&str>) {
        let process = self.forget();
        if let Some(process) = &process {
            process.end(0.0);
        }
        let told = told.map(str::to_string).or_else(|| process.as_ref().map(|process| process.how_it_ended())).unwrap_or_else(|| why.to_string());
        let then = {
            let mut state = locked(&self.state);
            state.crashes.push_back(now);
            while state.crashes.front().is_some_and(|&first| first < now - PERIOD) {
                state.crashes.pop_front();
            }
            let wait = 1u32 << (state.crashes.len() - 1).min(CRASHES);
            state.start_at = now + f64::from(wait);
            state.problem = format!("{} {why}", self.manifest.title);
            if state.crashes.len() >= CRASHES {
                state.on = false;
                state.problem += ", and was turned off";
                format!("turned off after {CRASHES} crashes in {} minutes", PERIOD / 60.0)
            } else {
                format!("starting it again in {wait} seconds")
            }
        };
        // Written once the run's output has ended (at most a second), on another thread: never on the host's step
        self.say(vec![format!("crashed: {told}"), then.clone()], process);
        self.tell(Level::Warning, format!("crashed: {told}; {then} (its log is {})", self.log_shown()));
    }
}

/// `_wanted`: whether its settings say that it is on.
fn wanted(manifest: &Manifest, given: &Given) -> bool {
    match (given.settings)(&manifest.name).into_iter().find(|(name, _)| name == ADDED) {
        Some((_, started)) => started == Value::Bool(true),
        None => manifest.on,
    }
}

pub struct Plugins {
    pub all: Vec<Arc<Running>>,
    clock: Clock,
    closed: Mutex<bool>,
}

impl Plugins {
    /// While `held`, no plugin runs, until `release`. `data_folder` holds a folder for each plugin.
    pub fn new(manifests: Vec<Manifest>, data_folder: &Path, given: Given, held: bool) -> Self {
        let clock = given.clock.clone();
        let all = manifests.into_iter().map(|manifest| {
            let folder = data_folder.join(&manifest.name);
            Running::new(manifest, folder, given.clone(), held)
        });
        Self { all: all.collect(), clock, closed: Mutex::new(false) }
    }

    /// Holds the plugins no longer. Every one is let go before a step starts the first program, which takes time, so none misses an event meanwhile.
    pub fn release(&self) {
        self.all.iter().for_each(|plugin| plugin.release());
    }

    /// The panels that the plugins that are on use, or None for all, while one of them does not say. One that crashed and waits to be started again is on,
    /// and keeps its panels.
    pub fn needed(&self) -> Option<BTreeSet<String>> {
        let said: Option<Vec<_>> = self.all.iter().filter(|plugin| plugin.on()).map(|plugin| plugin.manifest.reads.as_ref()).collect();
        said.map(|said| said.into_iter().flatten().cloned().collect())
    }

    /// What each of LeafPeek's own plugins that is on says for a report of development mode: the `report` of its drawing, by its name. No other plugin is
    /// asked, since a report is shown to agents.
    pub fn reports(&self) -> Vec<(String, Json)> {
        let report = |plugin: &Arc<Running>| {
            let report = plugin.drawing().report.clone();
            (!report.is_null()).then(|| (plugin.manifest.name.clone(), report))
        };
        self.all.iter().filter(|plugin| plugin.manifest.own && plugin.on()).filter_map(report).collect()
    }

    /// The plugins that are on and do not say what they use, by their names.
    pub fn silent(&self) -> Vec<String> {
        self.all.iter().filter(|plugin| plugin.on() && plugin.manifest.reads.is_none()).map(|plugin| plugin.manifest.name.clone()).collect()
    }

    /// Passes on what is new, where every picture is a look. `state` is the message without its `type`, for programs that have it as JSON.
    pub fn step(&self, now: f64, state: Object) {
        let message = |kind: &'static str| {
            let mut message = Object::new().with("type", kind);
            message.update(state.clone());
            move |portion: &Portion| {
                let mut message = message.clone();
                portion.cut(&mut message);
                if kind == "now" { message.with("look", true) } else { message }.into()
            }
        };
        let showings = Showings { number: None, look: Lines::new(message("now")), showing: Lines::new(message("now")), is_another: false };
        self.pass(now, &Told { look: OfLooks(Lines::new(message("state"))), showings });
    }

    /// Passes on what is new. Called several times a second. What looks alone say and what is shown stay two types up to here, where each plugin gets one of
    /// the two: `to_show` only one that asked for every picture.
    pub fn step_with(&self, now: f64, look: &send::State, to_show: &ToShow) {
        self.pass(now, &Told { look: OfLooks(Lines::new(|portion| send::state(look, portion))), showings: Showings::new(to_show) });
    }

    fn pass(&self, now: f64, told: &Told) {
        for plugin in &self.all {
            if *locked(&self.closed) {
                return; // a step the host stopped waiting for, going on after `close`: it touches nothing
            }
            plugin.step(now, told);
        }
    }

    /// Whether a plugin that is on asked for every picture.
    pub fn shows(&self) -> bool {
        self.all.iter().any(|plugin| plugin.shows() && plugin.on())
    }

    /// Passes on what a picture that came between two steps shows, to the plugins that asked for every picture. The others are not touched, and nothing is
    /// started or ended.
    pub fn show(&self, now: f64, to_show: &ToShow) {
        let showings = Showings::new(to_show);
        for plugin in &self.all {
            if *locked(&self.closed) {
                return;
            }
            plugin.show(now, &showings);
        }
    }

    /// Asks every plugin to end, gives them `PATIENCE` seconds together, and says in each log how it ended.
    pub fn close(&self) {
        if std::mem::replace(&mut *locked(&self.closed), true) {
            return;
        }
        self.all.iter().for_each(|plugin| plugin.close()); // first, so that a step still going on starts and ends nothing from here on
        let running: Vec<_> = self.all.iter().filter_map(|plugin| Some((plugin, plugin.process()?))).collect();
        running.iter().for_each(|(_, process)| process.ask_to_end());
        let until = (self.clock)() + PATIENCE;
        for (plugin, process) in &running {
            plugin.ended(process, process.end(until), "ended (shut down)");
        }
        self.all.iter().for_each(|plugin| plugin.finish());
    }
}

#[cfg(test)]
mod tests;
