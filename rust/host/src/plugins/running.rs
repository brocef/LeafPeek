//! Plugins that can be turned on and off, and are started again after a crash. Follows `Running` and `Plugins`.

use std::cell::RefCell;
use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, Weak};
use std::thread::JoinHandle;

use types::protocol::{PROTOCOL, send};
use types::{Json, Object};

use super::blame::{End, Ended, Past, REST, Stands, Then, Whose, Why, judge};
use super::flag::Flag;
use super::{Drawing, GaveUp, Loaded, Manifest, NAMES_OF_OTHERS, NamesOfOthers, OPENS_WITHIN, PART, Portion, Run, Start, Starts, VERSION, locked, shown_titles, threads};
use crate::core::as_json;
use crate::given::{Clock, Hide, Level, Log, PluginLog, say};
use crate::settings::{ADDED, Value};

/// Messages on their way to a plugin; more events wait in its subscription, under the rules of design section 7.6.
const MOST_WAITING: usize = 100;
/// Messages on their way to a plugin, with which no more clicks are taken.
const MOST_CLICKS: usize = 10;
/// What the page of a plugin from a file says that was stopped because one of LeafPeek's own ended (design section 16.3).
const OTHERS_ENDED: &str = "Stopped, because other plugins ended while it ran. It may have used too much memory. Start it again if you trust it.";
/// What the page of a plugin from a file says that the player has turned on, and that still waits (`REST`).
const RESTS: &str = "It was ended just now, and starts again within 45 seconds.";
/// The line in the log of a plugin from a file for which a page has something. It says why the plugin shows nothing, such as a copy of Party Quester that waits for its party.
const NOT_HANDED: &str =
    "The page has something for this plugin, and LeafPeek does not pass it on: other players' names may be in it, and a plugin from a file does not get those.";
/// What the page of a plugin says while the browser does not seem to start it. That is known long before it counts as one that could not be loaded.
const UNSTARTED: &str = "The browser does not seem to start it. LeafPeek goes on trying.";
/// What the page of a plugin says that is off, since it was not ready in time again and again (`End::NotInTime`).
const NOT_OPENED: &str = "Its records could not be opened in time. They are kept as they are.";
/// What helps where the browser may go on working on a plugin from a file that LeafPeek has ended. No page can see whether it does.
const MAY_GO_ON: &str = "If your computer stays busy, close all tabs with LeafPeek. Loading the page anew is not enough.";
/// Seconds after which a page says that a plugin with a database is still starting.
const STILL_STARTING: f64 = 3.0;
/// Seconds a plugin has to end.
pub const PATIENCE: f64 = 2.0;
/// Seconds until a plugin is tried again that never began though nothing is wrong with it.
const TRY_AGAIN: f64 = 10.0;
/// The same after more tries in vain, each of which can ask the page's site for files: twice as long each time, and at most this.
const TRY_AGAIN_AT_MOST: f64 = 160.0;
/// Seconds after which a plugin that was started again is well.
const STEADY: f64 = 10.0;
/// At LeafPeek's start, seconds that plugins from files wait at most until LeafPeek's own have drawn.
const OURS_FIRST: f64 = 5.0;
/// What both logs say of a plugin that gives back memory (`Running::starts_anew`).
const ANEW: &str = "started anew, to give back memory after a large change or question";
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
    /// The plugins that a player loads from files. Only a web page has any.
    pub loaded: Option<Arc<Loaded>>,
    pub log: Log,
    pub clock: Clock,
    /// The home folder is written as ~ in the core's log: `leafpeek.host.logs.shown`.
    pub shown: Arc<dyn Fn(&Path) -> String + Send + Sync>,
}

/// A plugin that can be turned on and off, and is started again after a crash. Only the player turns it on or off for good (the host writes `started`); a crash,
/// or turning it off after too many, writes nothing.
///
/// Its subscription to events is made when it is made, if it is on, so before the engine can read a picture: the first picture's events wait for its program, however
/// late that starts. Every later start subscribes just before its program is started, and one that a page shuts in is subscribed again as soon as its run has ended. The subscription ends when the plugin is turned off, at every crash, also
/// when no program ever ran, and when LeafPeek stops (design section 7.6).
///
/// Every function takes `&self`, since displays and the host's step call from different threads. `state` is never locked while something else is called that could
/// come back here, as a plugin in the host's own program does.
pub struct Running {
    manifest: Manifest,
    /// By which rule it is started again.
    whose: Whose,
    /// What it gets of each state.
    portion: Portion,
    /// Whether it gets the names of other players.
    names: NamesOfOthers,
    /// The title and the short title under which it is shown (`shown_titles`).
    titles: Mutex<(String, Option<String>)>,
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
        let mut message = (self.make)(portion);
        portion.keep_names_out(&mut message);
        let mut line = message.written().into_bytes();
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
    /// Off, whatever its settings say, until `release` (`Plugins::release`, `Plugins::look`).
    held: bool,
    problem: String,
    /// The end of `problem` that says when it starts again. It goes once it has.
    announced: String,
    events: Option<Arc<dyn Events>>,
    process: Option<Arc<dyn Run>>,
    /// The number of the last look that this run was told, when it asked for every picture.
    told_look: Option<u64>,
    /// From then on `step` touches nothing.
    closed: bool,
    /// Its earlier ends, since the player last turned it on or off.
    past: Past,
    /// When its last run ended.
    ran_until: f64,
    /// It has ended and is to be started again.
    comes_back: bool,
    /// How often in a row it could not be loaded.
    in_vain: i32,
    /// What a page handed it last, for one that a page shuts in. Its next run gets it again, and it goes when the plugin is turned off. For the parts of LeafPeek's own program the page's worker does that (`reading.ts`):
    /// in a browser a fault of one ends them all. One that stands in for LeafPeek's own and may not have it (`NamesOfOthers`) keeps it for that one, and is sent nothing of it.
    handed: Option<Json>,
    /// The last of that came while too much waited for the plugin, and is still to be sent.
    hand_waits: bool,
    /// Its log says already that a page has something for it which it does not get.
    refusal_told: bool,
    /// How often it was started again, for one that a page shuts in.
    again: u32,
    start_at: f64,
    /// For one from a file that was ended: until then what is left of that run may still keep a processor core busy (`REST`), so nothing makes it start earlier.
    rests_until: f64,
    started_at: f64,
    /// The core's log has said that this plugin may not collect.
    refused: bool,
    /// LeafPeek has turned it off, and not the player.
    given_up: bool,
    /// Runs that were told goodbye and have not ended yet.
    ending: usize,
    /// It was started anew to give back memory. Also over the player's turning it off and on: a plugin whose large question comes again and again would else never come to rest.
    was_anew: bool,
}

/// What is wrong with a plugin, so that its run is over.
struct Trouble {
    how: End,
    /// When it ended. For one that fell silent, its last answer.
    at: f64,
    /// What the player is shown after its title.
    why: String,
    /// What its log says; None for how the run ended, which is known only once it was collected.
    told: Option<String>,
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
        let whose = match (given.starts.shuts_in(&manifest), manifest.own) {
            (false, _) => Whose::Program,
            (true, true) => Whose::LeafPeek,
            (true, false) => Whose::File,
        };
        // One from a file that was stopped stays off, also when LeafPeek was made anew or the page was loaded again
        let stopped = given.loaded.as_ref().filter(|_| whose == Whose::File).and_then(|loaded| loaded.stopped(&manifest.name));
        let wants = !held && stopped.is_none() && wanted(&manifest, &given);
        let barred = if wants { given.starts.barred(&manifest) } else { None };
        let on = wants && barred.is_none();
        let events = on.then(|| (given.subscribe)(&manifest.events));
        let log = (given.plugin_log)(&manifest.name);
        let state = State {
            on,
            held,
            problem: stopped.unwrap_or_default(),
            announced: String::new(),
            events,
            process: None,
            told_look: None,
            closed: false,
            past: Past::default(),
            ran_until: f64::NEG_INFINITY,
            comes_back: false,
            in_vain: 0,
            handed: None,
            hand_waits: false,
            refusal_told: false,
            again: 0,
            start_at: 0.0,
            rests_until: 0.0,
            started_at: 0.0,
            refused: false,
            given_up: false,
            ending: 0,
            was_anew: false,
        };
        let names = match whose {
            Whose::File => given.loaded.as_ref().map_or(NAMES_OF_OTHERS, |loaded| loaded.names_for(&manifest)),
            _ => NamesOfOthers::Shown,
        };
        let portion = Portion::of(&manifest).with(names);
        let titles = Mutex::new((manifest.title.clone(), manifest.short_title.clone()));
        let new = Arc::new_cyclic(|this| Self {
            manifest,
            whose,
            portion,
            names,
            titles,
            folder,
            given,
            log,
            state: Mutex::new(state),
            said: Mutex::default(),
            ending: Mutex::default(),
            this: this.clone(),
        });
        if let Some(why) = barred {
            new.is_barred(&why);
        }
        new
    }

    pub fn manifest(&self) -> &Manifest {
        &self.manifest
    }

    /// The title and the short title under which it is shown: another one's can be the same as its own.
    pub fn titles(&self) -> (String, Option<String>) {
        locked(&self.titles).clone()
    }

    fn title(&self) -> String {
        locked(&self.titles).0.clone()
    }

    /// Whether it was stopped, and the player has not started it since.
    fn is_stopped(&self) -> bool {
        self.whose == Whose::File && self.given.loaded.as_ref().is_some_and(|loaded| loaded.stopped(&self.manifest.name).is_some())
    }

    pub fn on(&self) -> bool {
        locked(&self.state).on
    }

    /// Holds it no longer: it is on if its settings say so now, and subscribed at once, before any program is started.
    fn release(&self) {
        if !std::mem::replace(&mut locked(&self.state).held, false) || self.is_stopped() || !wanted(&self.manifest, &self.given) {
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
        let problem = format!("{} is off: {why}", self.title());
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

    /// What the view shows as its problem: that its present run does not seem to start, or a crash's, when there is one, or else why its drawing was refused. Once it could not be loaded, the words for that stay while it is
    /// tried again: they say more, and what the player can do.
    pub fn shown_problem(&self) -> String {
        let (problem, in_vain) = {
            let state = locked(&self.state);
            (state.problem.clone(), state.in_vain > 0)
        };
        if !in_vain && self.process().is_some_and(|process| process.seems_unstarted()) {
            return UNSTARTED.to_owned();
        }
        if problem.is_empty() { self.process().map(|process| process.intake().refused()).unwrap_or_default() } else { problem }
    }

    /// Whether it wanted to keep a file for which there is no room.
    pub fn no_room(&self) -> bool {
        self.process().is_some_and(|process| process.no_room())
    }

    /// Whether that file is its database.
    pub fn no_room_for_records(&self) -> bool {
        self.process().is_some_and(|process| process.no_room_for_records())
    }

    /// What came in and was never kept, for want of room, until the player has seen it.
    pub fn gave_up(&self) -> Option<GaveUp> {
        if self.manifest.keeps_a_database() { self.given.starts.gave_up(&self.folder) } else { None }
    }

    /// The player has seen that.
    pub fn has_seen(&self) {
        self.given.starts.has_seen(&self.folder);
    }

    /// Whether it keeps a database and has not begun for a while: it opens its records. That is no problem. Where the browser does not seem to start it, the page says that (`shown_problem`).
    pub fn still_starting(&self) -> bool {
        let (process, started_at) = {
            let state = locked(&self.state);
            (state.process.clone(), state.started_at)
        };
        let starts = |process: Arc<dyn Run>| process.running() && !process.has_begun() && !process.seems_unstarted();
        self.manifest.keeps_a_database() && process.is_some_and(starts) && (self.given.clock)() - started_at >= STILL_STARTING
    }

    /// How many milliseconds it needs for a drawing, for one that a page shuts in, once that is known.
    pub fn takes(&self) -> Option<u32> {
        self.process().and_then(|process| process.takes())
    }

    /// How often it was started again after an end that was not the player's doing, since the host was made. Always 0 for a program, as displays know those.
    pub fn started_again(&self) -> u32 {
        locked(&self.state).again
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
            state.problem = if on && state.rests_until > (self.given.clock)() { RESTS.to_owned() } else { String::new() };
            state.start_at = state.rests_until;
            (state.on, state.given_up) = (on, false);
            (state.past, state.comes_back, state.in_vain) = (Past::default(), false, 0);
            if self.may_be_handed() {
                state.handed = None; // else it only waits for LeafPeek's own
            }
        }
        if let Some(loaded) = self.given.loaded.as_ref().filter(|_| self.whose == Whose::File) {
            loaded.is_turned(&self.manifest.name);
        }
        if on {
            return;
        }
        self.tell(Level::Info, "was turned off by the player".to_string());
        self.say(vec!["stopped (turned off by the player)".to_string()], None);
        self.let_end();
    }

    /// Whether it has left its place and nothing of it saves any more.
    fn is_gone(&self) -> bool {
        let state = locked(&self.state);
        state.closed && state.ending == 0
    }

    /// Says goodbye to its run, which has `PATIENCE` seconds to save. Nobody waits for that but `finish`.
    fn let_end(&self) {
        let Some(process) = self.forget((self.given.clock)()) else { return };
        locked(&self.state).ending += 1;
        process.ask_to_end();
        let (this, run, clock) = (self.this.clone(), process.clone(), self.given.clock.clone());
        let end = Box::new(move || {
            let forced = run.end(clock() + PATIENCE);
            let this = this.upgrade();
            if let Some(this) = &this {
                this.ended(&run, forced, "");
            }
            // Nothing is said of a run turned off (above, before it ended), so it is silenced here, once its output has ended
            run.output_ended(OUTPUT_WAIT);
            run.silence();
            if let Some(this) = this {
                let mut state = locked(&this.state);
                state.ending = state.ending.saturating_sub(1);
                if forced && this.whose == Whose::File {
                    let until = clock() + REST;
                    (state.start_at, state.rests_until) = (until, until);
                    if state.on {
                        state.problem = RESTS.to_owned();
                    }
                }
            }
        });
        // The overlay must not wait for it; `finish` does
        if let Some(thread) = process.aside(end, format!("leafpeek end {}", self.manifest.name)) {
            let mut ending = locked(&self.ending);
            ending.retain(|thread| !thread.is_finished());
            ending.push(thread);
        }
    }

    /// It leaves its place to another one, or was taken away.
    fn leaves(&self) {
        {
            let mut state = locked(&self.state);
            (state.on, state.comes_back, state.closed) = (false, false, true);
        }
        self.say(vec!["stopped (another one takes its place, or it was removed)".to_owned()], None);
        self.let_end();
    }

    /// When the next one in its place may start: not before what this one left has rested. None: at once.
    fn rests_until(&self) -> Option<f64> {
        let until = locked(&self.state).rests_until;
        (until > (self.given.clock)()).then_some(until)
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

    /// What a page hands the plugin to show. Whether it is taken: one that is off never gets it. One that ended and is started again gets the last of it then.
    pub fn hand(&self, data: Json) -> bool {
        if !self.may_be_handed() {
            let told = {
                let mut state = locked(&self.state);
                if self.stands_in() && !state.closed {
                    state.handed = Some(data); // for LeafPeek's own, should it get its place back: a page hands it once
                }
                std::mem::replace(&mut state.refusal_told, true)
            };
            if !told {
                self.say(vec![NOT_HANDED.to_owned()], None);
            }
            return false;
        }
        let runs = {
            let mut state = locked(&self.state);
            if self.whose != Whose::Program && state.on && !state.closed {
                state.handed = Some(data.clone());
            }
            state.process.is_some()
        };
        let passed = self.pass(&send::handed(data));
        locked(&self.state).hand_waits = !passed; // a page hands it once, so it would be missing until something changes
        runs || self.whose != Whose::Program && self.on()
    }

    /// Whether it is one from a file in the place of one of LeafPeek's own.
    fn stands_in(&self) -> bool {
        self.whose == Whose::File && self.given.loaded.as_ref().is_some_and(|loaded| loaded.own(&self.manifest.name).is_some())
    }

    /// Whether it gets anything that a page hands over: it can hold other players' names.
    pub fn may_be_handed(&self) -> bool {
        self.names.may_be_handed()
    }

    /// Whether it was sent: with more waiting, the goodbye would come too late.
    fn pass(&self, message: &Json) -> bool {
        let process = self.process().filter(|process| process.waiting() < MOST_CLICKS);
        process.inspect(|process| process.send(message)).is_some()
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
    /// recording ends with the Development plugin's run, so that none goes on to its longest with no panel to stop it. `at`: when the run ended.
    fn forget(&self, at: f64) -> Option<Arc<dyn Run>> {
        let (process, events) = {
            let mut state = locked(&self.state);
            if state.process.is_some() {
                state.ran_until = at;
            }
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

    /// What is wrong with its run, if anything is.
    fn trouble(&self, now: f64) -> Option<Trouble> {
        let process = {
            let state = locked(&self.state);
            state.process.clone().filter(|_| state.on && !state.closed)
        }?;
        if process.never_began().is_some() {
            return None; // that is no fault of its own: `step` tries it again
        }
        if process.stuck() && process.not_in_time() {
            let told = format!("hangs: it was not ready after {OPENS_WITHIN} seconds while its guard went on answering, so it was ended");
            return Some(Trouble { how: End::NotInTime, at: now, why: format!("was not ready after {OPENS_WITHIN} seconds"), told: Some(told) });
        }
        if process.stuck() {
            let told = if self.whose == Whose::Program {
                "read nothing for 10 seconds, so it was ended"
            } else {
                "hangs: it owed an answer for 10 seconds while its guard went on answering, so it was ended"
            };
            return Some(Trouble { how: End::Hangs, at: process.last_answer().unwrap_or(now), why: "hangs".to_owned(), told: Some(told.to_owned()) });
        }
        if process.running() {
            return None;
        }
        let how = process.end_of_it();
        let why = match (how, process.why_not_started()) {
            (End::DidNotStart, Some(why)) => format!("could not start: {why}"),
            (End::DidNotStart, None) => "could not start".to_owned(),
            (End::Sent, _) => process.how_it_ended(),
            _ => "stopped".to_owned(),
        };
        Some(Trouble { how, at: process.last_answer().filter(|_| how == End::Silent).unwrap_or(now), why, told: None })
    }

    /// Starts it when it is due, and passes on what is new. What is wrong with it, if anything is, for the caller to judge.
    fn step(&self, now: f64, told: &Told) -> Option<Trouble> {
        {
            let state = locked(&self.state);
            if state.closed || !state.on {
                return None; // closed: the host stopped waiting for a step still going on
            }
        }
        if let Some(why) = self.process().and_then(|process| process.never_began()) {
            self.put_off(now, &why);
        } else if let Some(trouble) = self.trouble(now) {
            return Some(trouble);
        }
        let running = self.process();
        let begins = running.is_none();
        let process = match running {
            Some(process) => process,
            None => {
                let start_at = locked(&self.state).start_at;
                if !self.on() || now < start_at || !self.given.starts.ready(&self.manifest) {
                    return None;
                }
                if let Some(why) = self.given.starts.barred(&self.manifest) {
                    self.is_barred(&why); // known only now. First, so that no page sees it off without its reason
                    locked(&self.state).on = false;
                    self.forget(now);
                    return None;
                }
                match self.start(now) {
                    Ok(process) => process,
                    Err(why) => {
                        let why = format!("could not start: {why}"); // whatever is wrong with its command must not end the host
                        return Some(Trouble { how: End::DidNotStart, at: now, told: Some(why.clone()), why });
                    }
                }
            }
        };
        let events = {
            let mut state = locked(&self.state);
            if now - state.started_at > STEADY && process.has_begun() {
                state.problem.clear();
                state.in_vain = 0;
            }
            state.events.clone()
        };
        let polls = process.waiting() <= MOST_WAITING;
        let news = events.filter(|_| polls).map(|events| events.poll()).unwrap_or_default();
        for News { kind, mut message } in news {
            if kind == "subscription_closed" {
                return Some(Trouble { how: End::Itself, at: now, why: "is too slow for its events".to_owned(), told: Some("was too slow for its events".to_owned()) });
            }
            if let (Some(hide), "problem" | "problem_ended") = (&self.given.hide, kind.as_str())
                && let Json::Object(message) = &mut message
                && let Some(Json::Object(data)) = message.get_mut("data")
                && let Some(Json::Text(text)) = data.get_mut("text")
            {
                *text = hide(text, false); // an error of the engine, with paths of this computer
            }
            if !self.names.keep_out_of_an_event(&mut message) {
                continue;
            }
            process.send(&Object::new().with("type", "event").with("event", message).into());
        }
        if polls && !begins && process.wants_anew() && !std::mem::replace(&mut locked(&self.state).was_anew, true) {
            self.starts_anew();
            return None;
        }
        process.stepped(now);
        if self.shows() {
            self.tell_shown(&process, &told.showings);
        } else {
            process.send_state(&told.look.0.of(&self.portion));
        }
        // Nothing can be handed over between the start above and this, which would come twice or before something older: only a page shuts plugins in, and there the program does one call at a time to its end
        let handed = {
            let mut state = locked(&self.state);
            let sends = begins || state.hand_waits && process.waiting() < MOST_CLICKS;
            state.hand_waits &= !sends;
            state.handed.clone().filter(|_| sends && self.may_be_handed())
        };
        if let Some(data) = handed {
            process.send(&send::handed(data)); // after the first state, as when it came
        }
        None
    }

    /// Ends its run as if the player turned it off, and lets the next one start by itself once that has saved. It is no crash, and nothing counts it. Every event so far was passed on just before, and what comes from here on waits for the
    /// next run.
    fn starts_anew(&self) {
        self.tell(Level::Info, format!("is {ANEW}"));
        self.say(vec![ANEW.to_owned()], None);
        self.let_end();
        self.listens();
    }

    fn start(&self, now: f64) -> Result<Arc<dyn Run>, String> {
        if locked(&self.state).events.is_none() {
            // Before its program is started, so that what comes meanwhile waits for it
            let events = (self.given.subscribe)(&self.manifest.events);
            locked(&self.state).events = Some(events);
        }
        if let Some(loaded) = self.given.loaded.as_ref().filter(|_| self.whose == Whose::File) {
            loaded.make_the_copy(&self.manifest.name)?;
        }
        let collector = self.collector();
        let (tasks, this) = (collector.map(|collector| collector.folder()), self.this.clone());
        let was_anew = locked(&self.state).was_anew; // read within the call below, the lock would be held until the plugin has started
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
            was_anew,
            core_log: self.given.log.clone(),
            clock: self.given.clock.clone(),
        })?;
        let unwanted = {
            let mut state = locked(&self.state);
            if state.on && !state.closed {
                (state.process, state.told_look, state.started_at) = (Some(process.clone()), None, now);
                let announced = std::mem::take(&mut state.announced);
                if let Some(rest) = state.problem.strip_suffix(&announced).map(str::to_owned) {
                    state.problem = rest;
                }
                if std::mem::take(&mut state.comes_back) && self.whose != Whose::Program {
                    state.again += 1;
                }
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
        self.forget(now);
        let wait = {
            let mut state = locked(&self.state);
            let wait = (TRY_AGAIN * 2f64.powi(state.in_vain)).min(TRY_AGAIN_AT_MOST);
            (state.start_at, state.in_vain) = (now + wait, state.in_vain.saturating_add(1));
            state.problem = format!("{} could not be loaded: {why} LeafPeek tries it again. If that does not help, load the page anew.", self.title());
            wait
        };
        self.listens();
        let told = format!("could not be loaded: {why}; trying it again in {wait} seconds");
        self.say(vec![told.clone()], None);
        self.tell(Level::Warning, told);
    }

    /// It is started again later: what happens until then waits for it, as at LeafPeek's start. Nothing of that was sent to the run before, so it cannot be counted twice. A subscription has limits of
    /// its own. Programs are subscribed only when they start, as ever.
    fn listens(&self) {
        if self.whose != Whose::Program && self.on() {
            let events = (self.given.subscribe)(&self.manifest.events);
            locked(&self.state).events = Some(events);
        }
    }

    /// How it stands, for the rule of `blame.rs`.
    fn stands(&self) -> Stands {
        let was_ready = self.process().is_some_and(|process| process.has_begun());
        let state = locked(&self.state);
        let mut past = state.past.clone();
        if was_ready {
            past.was_ready();
        }
        Stands { whose: self.whose, runs: state.on && state.process.is_some(), ran_until: state.ran_until, past }
    }

    /// Ends its run and does what was judged. `trouble`: what was wrong with it; None for one that is stopped because of another one's end.
    fn over(&self, now: f64, then: Then, trouble: Option<Trouble>) {
        let process = self.forget(trouble.as_ref().map_or(now, |trouble| trouble.at));
        if let Some(process) = &process {
            process.end(0.0);
        }
        let title = &self.title();
        let (why, how) = match trouble {
            Some(Trouble { why, told, .. }) => {
                let told = told.or_else(|| process.as_ref().map(|process| process.how_it_ended())).unwrap_or_else(|| why.clone());
                (format!("{title} {why}"), format!("crashed: {told}"))
            }
            None => (String::new(), "stopped: other plugins ended while it ran, and it may have used too much memory".to_owned()),
        };
        let ends = if self.whose == Whose::Program { "crashes" } else { "ends" };
        const FOR_GOOD: &str = "it stays off until the player turns it on again";
        // A program of its own is ended for certain, and LeafPeek's own are no strangers
        let may_go_on = if self.whose == Whose::File { format!(" {MAY_GO_ON}") } else { String::new() };
        let mut announced = String::new();
        let (problem, next) = match then {
            Then::Again(0.0) => (why, "starting it again at once".to_owned()),
            Then::Again(wait) if self.whose != Whose::Program => {
                announced = format!(". It starts again {wait} seconds after that.");
                (why + &announced, format!("starting it again in {wait} seconds"))
            }
            Then::Again(wait) => (why, format!("starting it again in {wait} seconds")),
            Then::Off(Why::Often(count)) => {
                let stop = if may_go_on.is_empty() { "" } else { "." };
                (format!("{why}, and was turned off{stop}{may_go_on}"), format!("turned off after {count} {ends} in 10 minutes"))
            }
            Then::Off(Why::NotInTime(count)) => (format!("{NOT_OPENED}{may_go_on}"), format!("turned off after {count} ends in a row")),
            Then::Off(Why::DidNotStart) => (why, FOR_GOOD.to_owned()),
            Then::Off(Why::Hangs) => (format!("{title} did not answer, and was turned off.{may_go_on}"), FOR_GOOD.to_owned()),
            Then::Off(Why::Silent) => {
                (format!("{title} ended without a word, and was turned off. It may have used too much memory. Start it again if you trust it."), FOR_GOOD.to_owned())
            }
            Then::Off(Why::OthersEnded) => (OTHERS_ENDED.to_owned(), FOR_GOOD.to_owned()),
        };
        if let (Then::Off(_), Some(loaded)) = (then, self.given.loaded.as_ref().filter(|_| self.whose == Whose::File)) {
            loaded.was_stopped(&self.manifest.name, &problem);
        }
        {
            let mut state = locked(&self.state);
            (state.problem, state.announced) = (problem, announced);
            match then {
                Then::Again(wait) => {
                    (state.start_at, state.comes_back) = (now + wait, true);
                    if self.whose == Whose::File {
                        state.rests_until = now + wait;
                    }
                }
                Then::Off(why) => {
                    (state.on, state.comes_back, state.given_up) = (false, false, true);
                    if !self.stands_in() {
                        state.handed = None; // else LeafPeek's own gets it, which runs again now
                    }
                    // Where the process itself has ended, or the plugin failed at its start, nothing of it goes on
                    if self.whose == Whose::File && matches!(why, Why::Often(_) | Why::Hangs | Why::NotInTime(_)) {
                        state.rests_until = now + REST;
                    }
                }
            }
        }
        self.listens();
        // Written once the run's output has ended (at most a second), on another thread: never on the host's step
        self.say(vec![how.clone(), next.clone()], process);
        self.tell(Level::Warning, format!("{how}; {next} (its log is {})", self.log_shown()));
    }
}

/// `_wanted`: whether its settings say that it is on.
fn wanted(manifest: &Manifest, given: &Given) -> bool {
    match (given.settings)(&manifest.name).into_iter().find(|(name, _)| name == ADDED) {
        Some((_, started)) => started == Value::Bool(true),
        None => manifest.on,
    }
}

/// Plugins from files that have left their places, together: when the last run of one ended. It can have caused an end that is noticed only now.
#[derive(Clone, Copy)]
struct Left {
    until: f64,
}

pub struct Plugins {
    /// Replaced whole when one takes another's place, so whoever goes through it is not disturbed.
    all: Mutex<Arc<Vec<Arc<Running>>>>,
    /// Those that have left their places and may still save.
    leaving: Mutex<Vec<Arc<Running>>>,
    left: Mutex<Left>,
    /// Until when the next plugin from a file of this name rests.
    rests: Mutex<BTreeMap<String, f64>>,
    data_folder: PathBuf,
    given: Given,
    held: Mutex<Held>,
    /// Since when plugins from files wait for LeafPeek's own to draw. None before the first step, and it is over once they need not wait any more.
    ours_first: Mutex<OursFirst>,
    closed: Mutex<bool>,
}

/// Which plugins stay off, whatever their settings say. It holds for each one that takes a place meanwhile too.
#[derive(Clone, Copy, PartialEq)]
enum Held {
    Nobody,
    All,
    /// All but those that are of use without a game (`Manifest::without_game`).
    WithAGame,
}

impl Held {
    fn holds(self, manifest: &Manifest) -> bool {
        match self {
            Self::Nobody => false,
            Self::All => true,
            Self::WithAGame => !manifest.without_game(),
        }
    }
}

#[derive(Clone, Copy, PartialEq)]
enum OursFirst {
    NotBegun,
    Since(f64),
    Over,
}

impl Plugins {
    /// While `held`, no plugin runs, until `release` or `look`. `data_folder` holds a folder for each plugin.
    pub fn new(manifests: Vec<Manifest>, data_folder: &Path, given: Given, held: bool) -> Self {
        let new = Self {
            all: Mutex::default(),
            leaving: Mutex::default(),
            left: Mutex::new(Left { until: f64::NEG_INFINITY }),
            rests: Mutex::default(),
            data_folder: data_folder.to_owned(),
            given,
            held: Mutex::new(if held { Held::All } else { Held::Nobody }),
            ours_first: Mutex::new(OursFirst::NotBegun),
            closed: Mutex::new(false),
        };
        new.are(manifests.into_iter().map(|manifest| new.made(manifest)).collect());
        new
    }

    pub fn all(&self) -> Arc<Vec<Arc<Running>>> {
        locked(&self.all).clone()
    }

    fn made(&self, manifest: Manifest) -> Arc<Running> {
        // In a page a stranger's plugin has a place of its own: there one that stands in for another gets at nothing of that one, and its room is counted apart (`room.rs`). The place goes by what the
        // plugin is and not by its name, and each run is tied to its place when it starts
        let loaded = self.given.loaded.as_ref().filter(|_| self.given.starts.shuts_in(&manifest) && !manifest.own);
        let folder = loaded.map_or_else(|| self.data_folder.join(&manifest.name), |loaded| loaded.data(&manifest.name));
        let held = locked(&self.held).holds(&manifest);
        Running::new(manifest, folder, self.given.clone(), held)
    }

    fn are(&self, all: Vec<Arc<Running>>) {
        let manifests: Vec<&Manifest> = all.iter().map(|plugin| plugin.manifest()).collect();
        for (plugin, titles) in all.iter().zip(shown_titles(&manifests)) {
            *locked(&plugin.titles) = titles;
        }
        *locked(&self.all) = Arc::new(all);
    }

    /// Puts a plugin in the place of the one with its name, which has 2 seconds to save, or adds it: one from a file behind LeafPeek's own, by its name. It starts at one of the next steps, once the one before it has ended.
    pub fn put(&self, manifest: Manifest) {
        let mut all: Vec<Arc<Running>> = self.all().to_vec();
        let at = all.iter().position(|plugin| plugin.manifest.name == manifest.name);
        let before = at.and_then(|at| all.get(at).cloned());
        if let Some(before) = &before {
            self.leaves(before);
        }
        let new = self.made(manifest);
        if let Some(before) = &before {
            let handed = locked(&before.state).handed.take();
            if new.whose != Whose::Program && (new.may_be_handed() || new.stands_in()) {
                locked(&new.state).handed = handed; // a page hands it once
            }
        }
        self.rests_as_the_one_before(&new);
        match at.and_then(|at| all.get_mut(at)) {
            Some(place) => *place = new,
            None => {
                let place = |plugin: &Running| (plugin.whose == Whose::File && !plugin.stands_in(), plugin.manifest.name.clone());
                let at = all.iter().position(|plugin| place(plugin) > place(&new));
                all.insert(at.unwrap_or(all.len()), new);
            }
        }
        self.are(all);
    }

    /// What one from a file has left may still keep a processor core busy. So the next one of its name rests, whoever had the place meanwhile.
    fn rests_as_the_one_before(&self, new: &Running) {
        let until = locked(&self.rests).get(&new.manifest.name).copied().filter(|until| *until > (self.given.clock)());
        if let Some(until) = until.filter(|_| new.whose == Whose::File) {
            let mut state = locked(&new.state);
            (state.start_at, state.rests_until) = (until, until);
            if state.on {
                state.problem = RESTS.to_owned();
            }
        }
    }

    fn note_rest_of(&self, plugin: &Running) {
        if let Some(until) = plugin.rests_until().filter(|_| plugin.whose == Whose::File) {
            let mut rests = locked(&self.rests);
            let noted = rests.entry(plugin.manifest.name.clone()).or_insert(until);
            *noted = noted.max(until);
        }
    }

    /// Takes a plugin away, which has 2 seconds to save. Whether there was one.
    pub fn take_away(&self, name: &str) -> bool {
        let all = self.all();
        let Some(plugin) = all.iter().find(|plugin| plugin.manifest.name == name) else { return false };
        self.leaves(plugin);
        self.are(all.iter().filter(|plugin| plugin.manifest.name != name).cloned().collect());
        true
    }

    fn leaves(&self, plugin: &Arc<Running>) {
        plugin.leaves();
        locked(&self.leaving).push(plugin.clone());
    }

    /// Those from files that LeafPeek has turned off and that stand in for one of its own, with the reason. That one takes its place back.
    pub fn given_up(&self) -> Vec<(String, String)> {
        let failed = |plugin: &Arc<Running>| {
            let state = locked(&plugin.state);
            (state.given_up && plugin.stands_in()).then(|| (plugin.manifest.name.clone(), state.problem.clone()))
        };
        self.all().iter().filter_map(failed).collect()
    }

    /// Closes the logs of those that have left and ended. When one from a file had to be ended, the one in its place rests before it starts, as that one itself would.
    fn forget_the_left(&self) {
        let mut leaving = locked(&self.leaving);
        if leaving.is_empty() {
            return;
        }
        let (gone, rest) = std::mem::take(&mut *leaving).into_iter().partition(|plugin| plugin.is_gone());
        *leaving = rest;
        drop(leaving);
        let gone: Vec<Arc<Running>> = gone;
        for plugin in gone {
            self.note_end_of(&plugin);
            self.note_rest_of(&plugin); // known by now, also when it had to be ended
            if let Some(next) = self.all().iter().find(|one| one.manifest.name == plugin.manifest.name && one.process().is_none()) {
                self.rests_as_the_one_before(next);
            }
            plugin.finish();
        }
    }

    fn note_end_of(&self, plugin: &Running) {
        if plugin.whose == Whose::File {
            let mut left = locked(&self.left);
            left.until = left.until.max(locked(&plugin.state).ran_until);
        }
    }

    /// Holds the plugins no longer. Every one is let go before a step starts the first program, which takes time, so none misses an event meanwhile.
    pub fn release(&self) {
        self.hold(Held::Nobody);
    }

    /// Lets go only of those that are of use without a game. All others stay held, and no plugin from a file ever starts.
    pub fn look(&self) {
        self.hold(Held::WithAGame);
    }

    fn hold(&self, held: Held) {
        *locked(&self.held) = held;
        self.all().iter().filter(|plugin| !held.holds(&plugin.manifest)).for_each(|plugin| plugin.release());
    }

    /// Whether plugins from files may start: LeafPeek's own that are on have drawn, or had `OURS_FIRST` seconds for it. That counts from LeafPeek's start on, and once.
    fn may_strangers_start(&self, now: f64, all: &[Arc<Running>]) -> bool {
        let mut ours_first = locked(&self.ours_first);
        if *locked(&self.held) != Held::Nobody {
            return false;
        }
        let since = match *ours_first {
            OursFirst::Over => return true,
            OursFirst::Since(since) => since,
            OursFirst::NotBegun => now,
        };
        // One in the host's own program answers within its step
        let has_drawn = |plugin: &Arc<Running>| match plugin.whose {
            Whose::Program => plugin.process().is_some(),
            _ => plugin.process().is_some_and(|process| process.intake().has_drawn()) || !plugin.shown_problem().is_empty(),
        };
        let over = now - since >= OURS_FIRST || all.iter().filter(|plugin| plugin.manifest.own && plugin.on()).all(has_drawn);
        *ours_first = if over { OursFirst::Over } else { OursFirst::Since(since) };
        over
    }

    /// The panels that the plugins that are on use, or None for all, while one of them does not say. One that crashed and waits to be started again is on,
    /// and keeps its panels.
    pub fn needed(&self) -> Option<BTreeSet<String>> {
        let all = self.all();
        let said: Option<Vec<_>> = all.iter().filter(|plugin| plugin.on()).map(|plugin| plugin.manifest.reads.as_ref()).collect();
        said.map(|said| said.into_iter().flatten().cloned().collect())
    }

    /// What each of LeafPeek's own plugins that is on says for a report of development mode: the `report` of its drawing, by its name. No other plugin is
    /// asked, since a report is shown to agents.
    pub fn reports(&self) -> Vec<(String, Json)> {
        let report = |plugin: &Arc<Running>| {
            let report = plugin.drawing().report.clone();
            (!report.is_null()).then(|| (plugin.manifest.name.clone(), report))
        };
        self.all().iter().filter(|plugin| plugin.manifest.own && plugin.on()).filter_map(report).collect()
    }

    /// The plugins that are on and do not say what they use, by their names.
    pub fn silent(&self) -> Vec<String> {
        self.all().iter().filter(|plugin| plugin.on() && plugin.manifest.reads.is_none()).map(|plugin| plugin.manifest.name.clone()).collect()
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
        let is_closed = || *locked(&self.closed); // a step the host stopped waiting for, going on after `close`: it touches nothing
        if is_closed() {
            return;
        }
        // One that a page shuts in can end all others of its kind with it. So they are judged together, and before any is started again
        self.forget_the_left();
        let all = self.all();
        let shut_in = all.iter().enumerate().filter(|(_, plugin)| plugin.whose != Whose::Program);
        self.judge(now, &all, shut_in.filter_map(|(at, plugin)| Some((at, plugin.trouble(now)?))).collect());
        // Those from files come last, so that they can start in the very step in which LeafPeek's own have drawn
        for strangers in [false, true] {
            if strangers && !is_closed() && !self.may_strangers_start(now, &all) {
                return;
            }
            for (at, plugin) in all.iter().enumerate().filter(|(_, plugin)| (plugin.whose == Whose::File) == strangers) {
                if is_closed() {
                    return;
                }
                if let Some(trouble) = plugin.step(now, told) {
                    self.judge(now, &all, vec![(at, trouble)]);
                }
            }
        }
    }

    /// Ends, stops and starts again as `blame.rs` says.
    fn judge(&self, now: f64, all: &[Arc<Running>], mut troubles: Vec<(usize, Trouble)>) {
        if troubles.is_empty() {
            return;
        }
        let ended: Vec<Ended> = troubles.iter().map(|(plugin, trouble)| Ended { plugin: *plugin, how: trouble.how, at: trouble.at }).collect();
        let mut stands: Vec<Stands> = all.iter().map(|plugin| plugin.stands()).collect();
        // One from a file that has just left its place can still have caused it. It has no place in the list any more, and nothing becomes of it
        let ran_until = |plugin: &Arc<Running>| if plugin.is_gone() { locked(&plugin.state).ran_until } else { now };
        let left = locked(&self.left).until;
        let leaves = locked(&self.leaving).iter().filter(|plugin| plugin.whose == Whose::File).map(ran_until).fold(left, f64::max);
        stands.push(Stands { whose: Whose::File, runs: false, ran_until: leaves, past: Past::default() });
        for (at, then) in judge(now, &mut stands, &ended) {
            let (Some(plugin), Some(stands)) = (all.get(at), stands.get_mut(at)) else { continue };
            locked(&plugin.state).past = std::mem::take(&mut stands.past);
            let trouble = troubles.iter().position(|(plugin, _)| *plugin == at).map(|found| troubles.swap_remove(found).1);
            plugin.over(now, then, trouble);
        }
    }

    /// The host was made anew after a fault of LeafPeek's own, and the runs before it were ended just now. A plugin from a file waits as after any other end.
    pub fn rest(&self) {
        let until = (self.given.clock)() + REST;
        for plugin in self.all().iter().filter(|plugin| plugin.whose == Whose::File) {
            let mut state = locked(&plugin.state);
            (state.start_at, state.rests_until) = (until, until);
        }
    }

    /// Whether a plugin that is on asked for every picture.
    pub fn shows(&self) -> bool {
        self.all().iter().any(|plugin| plugin.shows() && plugin.on())
    }

    /// Passes on what a picture that came between two steps shows, to the plugins that asked for every picture. The others are not touched, and nothing is
    /// started or ended.
    pub fn show(&self, now: f64, to_show: &ToShow) {
        let showings = Showings::new(to_show);
        for plugin in self.all().iter() {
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
        let all = self.all();
        all.iter().for_each(|plugin| plugin.close()); // first, so that a step still going on starts and ends nothing from here on
        let running: Vec<_> = all.iter().filter_map(|plugin| Some((plugin, plugin.process()?))).collect();
        running.iter().for_each(|(_, process)| process.ask_to_end());
        let until = (self.given.clock)() + PATIENCE;
        for (plugin, process) in &running {
            plugin.ended(process, process.end(until), "ended (shut down)");
        }
        let leaving = std::mem::take(&mut *locked(&self.leaving));
        all.iter().chain(&leaving).for_each(|plugin| plugin.finish());
    }
}

#[cfg(test)]
mod tests;
