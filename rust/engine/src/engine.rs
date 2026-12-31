//! The engine that programs embed. Follows `Engine` in `leafpeek/engine/loop.py`.
//!
//! On a computer it runs on a thread of its own (`start`). In a browser there is none: a program hands each observation over with `take`, as
//! `leafpeek/host/driven.py` does.

use std::collections::BTreeSet;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, TryLockError};
use std::thread::{self, JoinHandle};
use std::time::Duration;

use picture::LetterSet;
use reader::analysis::{Asked, Found, NOT_LOOKED_FOR, NOT_NEEDED, Wanted, analyse_wanted, corner};
use reader::display_mode::{self, Counted, DisplayModeCount};
use reader::kept::Kept;
use reader::panels::{Fault, Panel, PanelPlace};
use reader::player_shop::{self, Refusals};
use reader::{before_play, cash_shop, status_bar, world_channel};
use system::System;
use types::broke::caught;
use types::{Accepted, Event, Reading, Snapshot, UnreadPart, Value};

use crate::asking::{Asking, BADGE_READER};
use crate::before_play::BeforePlay;
use crate::glance::{Glances, With};
use crate::helping::{HelperKind, Running};
use crate::inputs::{CHANNEL_RATE, FrameInput, Stopped};
use crate::learning::{Areas, Learner, Pointing, Readings, name_learned};
use crate::log::Log;
use crate::now::Between;
use crate::observation::{CaptureReason, Observation, Picture};
use crate::reading_status::{PictureRate, ReadingStatus};
use crate::samples::{Samples, ValueSamples, Writer};
use crate::seen::{Around, LearnedPictures, NewItem, SeenItems};
use crate::state::{Beside, GameState};
use crate::subscriptions::{Subscription, Subscriptions, ended_within, locked};
use crate::view::{KeptPicture, Looked, ReadAreas, Shown, StateView};
use crate::whereabouts::{InPlay, Shows, Whereabouts, bright};

/// Seconds without pictures, for no visible reason, before saying so.
const FAILING: f64 = 3.0;
/// Seconds a kept picture lasts, counted from when it was taken on the clock of the frame input.
const KEPT_FOR: f64 = 2.0;
/// How long `stop` waits for each thing that has to end.
const PATIENCE: Duration = Duration::from_millis(800);
const NO_PICTURES: &str = "No pictures of the game are arriving. Perhaps another program, such as a second LeafPeek, is taking pictures of it; only one can at a time.";

/// The reasons for no picture that may pass by themselves. The engine's notice waits `FAILING` on them before saying so, and the reading status waits just as
/// long, so that the two change on the same observation.
fn is_brief(reason: CaptureReason) -> bool {
    matches!(reason, CaptureReason::TimedOut | CaptureReason::Failed)
}

fn is_gone(reason: CaptureReason) -> bool {
    matches!(reason, CaptureReason::WindowGone | CaptureReason::Minimized | CaptureReason::OffScreen | CaptureReason::StreamLost)
}

/// The letters to read with: those that the setting forces, or the ones of the computer the pictures come from, and a Mac's when that is not known.
/// Follows `choose_set` in `leafpeek/engine/glyphs.py`.
pub fn choose_set(setting: &str, pictures_from: Option<System>) -> LetterSet {
    match setting {
        "crossover" => LetterSet::Crossover,
        "windows" => LetterSet::Windows,
        _ if pictures_from == Some(System::Windows) => LetterSet::Windows,
        _ => LetterSet::Crossover,
    }
}

/// What an engine is made with.
#[derive(Clone)]
pub struct Options<'a> {
    /// The panels to look for.
    pub panels: &'static [&'static dyn Panel],
    /// All helpers there are, in the order in which they run, and the names of those that are wanted.
    pub helpers: (&'a [HelperKind], &'a [&'a str]),
    /// A folder for the new items that are seen, which are then recognised. Without it, nothing is learned or written.
    pub learn: Option<PathBuf>,
    /// The pictures come through a browser's screen sharing.
    pub browser: bool,
    /// The core's setting: "auto" reads with the letters of the computer the pictures come from; "crossover" and "windows" force them.
    pub font_set: String,
    /// Keeps the newest picture with what was read from it, for development mode's reports.
    pub keep_last_picture: bool,
    /// A folder for samples of the bold letters of the Windows set, kept in development mode only.
    pub keep_samples: Option<PathBuf>,
    /// A folder of items that another program learned (its `learn`), used for a browser's pictures and only ever read. Never name one player's folder for
    /// another player.
    pub learned: Option<PathBuf>,
    /// Says whether a new file of so many bytes has room, for the pictures that `learn` gets. Without it there is always room.
    pub room: Option<crate::seen::HasRoom>,
    /// Is told what was found in each picture, for a program that is sent only what changed.
    pub asking: Option<Arc<Asking>>,
    /// Pictures between the looks are read too, for showing alone (`now`), where the input gives them.
    pub showing: bool,
    /// The files, the time and the log.
    pub around: Around,
}

impl Options<'_> {
    pub fn new(around: Around) -> Self {
        let panels = reader::analysis::ALL;
        Self {
            panels,
            helpers: (&[], &[]),
            learn: None,
            browser: false,
            font_set: "auto".to_owned(),
            keep_last_picture: false,
            keep_samples: None,
            learned: None,
            room: None,
            asking: None,
            showing: false,
            around,
        }
    }
}

/// The kept picture, and when the newest one was taken.
#[derive(Default)]
struct Newest {
    kept: Option<Arc<KeptPicture>>,
    time: Option<f64>,
}

/// What other threads may touch while a picture is read.
struct Shared {
    state: StateView,
    frames: Arc<dyn FrameInput>,
    subscriptions: Subscriptions,
    stopped: Stopped,
    /// The engine's thread has ended.
    ended: Stopped,
    font_set: String,
    /// The panels whose contents are read; None for all.
    needed: Mutex<Option<Arc<BTreeSet<&'static str>>>>,
    newest: Mutex<Newest>,
    /// What went wrong with the last observation, or "".
    error: Mutex<String>,
    log: Log,
}

impl Shared {
    fn font_set(&self) -> LetterSet {
        choose_set(&self.font_set, self.frames.pictures_from())
    }
}

/// Reads one observation after the other, and tells what happened.
pub struct Engine {
    shared: Arc<Shared>,
    core: Arc<Mutex<Core>>,
    panels: &'static [&'static dyn Panel],
    thread: Mutex<Option<JoinHandle<()>>>,
    /// Those that write samples, beside the engine: waiting for them needs nothing that the engine's thread holds.
    writers: Vec<Writer>,
    started: AtomicBool,
    /// A thread was begun. It has ended when `Shared::ended` is set.
    running: AtomicBool,
    /// The input is asked for pictures between the looks (`Options::showing`).
    showing: bool,
}

impl Engine {
    /// The error names two panels with one name, or a helper that does not exist.
    pub fn new(frames: Arc<dyn FrameInput>, options: Options) -> Result<Self, String> {
        let log = options.around.log.clone();
        let shared = Arc::new(Shared {
            state: StateView::default(),
            frames,
            subscriptions: Subscriptions::new(log.clone()),
            stopped: Stopped::default(),
            ended: Stopped::default(),
            font_set: options.font_set.clone(),
            needed: Mutex::default(),
            newest: Mutex::default(),
            error: Mutex::default(),
            log,
        });
        let (panels, showing) = (options.panels, options.showing);
        let core = Core::new(shared.clone(), options)?;
        let writers = core.samples.iter().flat_map(|(names, stats)| [names.writer(), stats.writer()]).collect();
        let core = Arc::new(Mutex::new(core));
        Ok(Self { shared, core, panels, thread: Mutex::default(), writers, started: AtomicBool::new(false), running: AtomicBool::new(false), showing })
    }

    /// The current values, for any thread.
    pub fn state(&self) -> &StateView {
        &self.shared.state
    }

    /// Runs in the background and returns at once. The error says what the input lacks, or that there are no threads here.
    pub fn start(&self) -> Result<(), String> {
        if self.shared.stopped.is_set() || self.started.swap(true, Ordering::SeqCst) {
            return Err("an engine runs only once; make a new one".to_owned());
        }
        let opened = self.shared.frames.open();
        let running = opened.and_then(|()| {
            let (shared, core, showing) = (self.shared.clone(), self.core.clone(), self.showing);
            let run = move || {
                run(&shared, &core, showing);
                locked(&core).forget_steps(); // no picture is being read any more
                shared.ended.set();
            };
            thread::Builder::new().name("leafpeek engine".to_owned()).spawn(run).map_err(|error| error.to_string())
        });
        match running {
            Ok(thread) => {
                *locked(&self.thread) = Some(thread);
                self.running.store(true, Ordering::SeqCst);
            }
            Err(why) => {
                self.started.store(false, Ordering::SeqCst); // it can be tried again, as in Python
                return Err(why);
            }
        }
        Ok(())
    }

    /// Waits for the end of a recording, at most so many seconds; None for as long as it takes. Whether it was reached: not while a picture is still being
    /// read, also after `stop`, which waits for that only a moment.
    pub fn wait(&self, seconds: Option<f64>) -> bool {
        if !self.running.load(Ordering::SeqCst) {
            return true;
        }
        match seconds {
            Some(seconds) => self.shared.ended.wait(seconds),
            None => {
                while !self.shared.ended.wait(3600.0) {}
                true
            }
        }
    }

    pub fn stop(&self) {
        self.shared.stopped.set();
        self.shared.frames.hurry(None); // after `stopped` is set: see `Core::hurry`
        self.shared.frames.close();
        match locked(&self.thread).take() {
            Some(thread) => drop(ended_within(vec![thread], PATIENCE)),
            // Never started: its pictures came through `process`. One that is being read now keeps its answers until the engine goes.
            None => match self.core.try_lock() {
                Ok(mut core) => core.forget_steps(),
                Err(TryLockError::Poisoned(core)) => core.into_inner().forget_steps(),
                Err(TryLockError::WouldBlock) => {}
            },
        }
        self.shared.subscriptions.close(PATIENCE);
        // A sample being written is finished, not cut off.
        self.writers.iter().for_each(|writer| writer.wait(PATIENCE));
        *locked(&self.shared.newest) = Newest::default(); // `stopped` is set: no later picture is kept
    }

    /// The newest picture with what was read from it, when it was taken at most `KEPT_FOR` seconds ago; an older one is dropped. For the host's collector
    /// only.
    pub fn kept_picture(&self) -> Option<Arc<KeptPicture>> {
        let mut newest = locked(&self.shared.newest);
        if newest.kept.as_ref().is_some_and(|kept| self.shared.frames.now() - kept.time > KEPT_FOR) {
            newest.kept = None;
        }
        newest.kept.clone()
    }

    /// How many seconds ago the newest picture was taken, even when it is too old to be kept; None when there is none, or the window went away since.
    pub fn newest_picture_age(&self) -> Option<f64> {
        locked(&self.shared.newest).time.map(|time| self.shared.frames.now() - time)
    }

    /// Events to fetch with `poll`, on the program's own thread.
    pub fn subscribe<S: Into<String>>(&self, kinds: impl IntoIterator<Item = S>) -> Arc<Subscription> {
        self.shared.subscriptions.subscribe(kinds)
    }

    /// Calls a function with each event of a kind, on a thread of its own.
    pub fn on(&self, kind: &str, function: impl FnMut(&Event) + Send + 'static) -> std::io::Result<()> {
        self.shared.subscriptions.on(kind, function)
    }

    /// From the next picture on only these panels are read, None for all, as at first. The others are still looked for. From any thread. For the host only,
    /// which always names the status bar: which character plays is told by it. A name that no panel has is left out.
    pub fn need<S: AsRef<str>>(&self, panels: Option<impl IntoIterator<Item = S>>) {
        let of = |name: S| self.panels.iter().map(|panel| panel.name()).find(|known| *known == name.as_ref());
        *locked(&self.shared.needed) = panels.map(|names| Arc::new(names.into_iter().filter_map(of).collect()));
    }

    /// The letters a new picture is read with now.
    pub fn font_set(&self) -> LetterSet {
        self.shared.font_set()
    }

    /// What went wrong with the last observation, or "" when it could be handled.
    pub fn last_error(&self) -> String {
        locked(&self.shared.error).clone()
    }

    /// The events of one observation, after passing them on. `start` does this for every observation. `letters`: what to read it with, for a program that
    /// follows pictures from another input; None for the engine's own.
    pub fn process(&self, seen: &Observation, letters: Option<LetterSet>) -> Vec<Event> {
        locked(&self.core).process(seen, letters)
    }

    /// Handles the observation that `find` gives. Whether it could be handled, or None when there is none or the engine has stopped. For a program that has no
    /// thread; not beside `start`.
    pub fn take(&self, find: impl FnOnce() -> Result<Option<Observation>, String>) -> Option<bool> {
        take(&self.shared, &self.core, find)
    }
}

impl Drop for Engine {
    /// The thread, if it still runs, ends by itself.
    fn drop(&mut self) {
        self.shared.stopped.set();
    }
}

/// Follows `_run`. `showing`: the pictures between the looks are read too.
fn run(shared: &Shared, core: &Mutex<Core>, mut showing: bool) {
    while !shared.stopped.is_set() {
        match take(shared, core, || shared.frames.next(&shared.stopped)) {
            None => return,
            Some(true) => showing = showing && between_looks(shared, core),
            Some(false) => drop(shared.stopped.wait(0.1)),
        }
    }
}

/// Reads the pictures that the input gives until the next look is due, for showing alone. A way of its own beside `take`: nothing that goes wrong here is an
/// event or an error of the engine, makes it wait, or clears an error that a look left. Whether there may be more: once something breaks down there are none
/// until LeafPeek starts anew, and the log says so.
fn between_looks(shared: &Shared, core: &Mutex<Core>) -> bool {
    loop {
        let found = caught(|| shared.frames.between(&shared.stopped));
        if shared.stopped.is_set() {
            return false;
        }
        let done = match found {
            Ok(None) => return true,
            Ok(Some(seen)) => {
                let mut core = locked(core);
                caught(|| core.glance(&seen)).and_then(|done| done)
            }
            Err(why) => Err(why),
        };
        if let Err(why) = done {
            shared.log.error(&format!("a picture between two looks could not be handled, so what is shown follows the looks alone until LeafPeek starts anew: {why}"));
            locked(core).glances.steps = Kept::default();
            return false;
        }
    }
}

/// Follows `_take`.
fn take(shared: &Shared, core: &Mutex<Core>, find: impl FnOnce() -> Result<Option<Observation>, String>) -> Option<bool> {
    // One bad picture must not end the engine, whatever broke.
    let found = caught(find).unwrap_or_else(Err);
    let done = match found {
        Err(why) => Err(why),
        Ok(seen) => {
            let seen = seen.filter(|_| !shared.stopped.is_set())?; // stopping ends a waiting capture with a failure that means nothing
            let mut core = locked(core);
            core.last_time = seen.time;
            caught(|| core.process(&seen, None)).map(drop)
        }
    };
    let why = done.err().unwrap_or_default();
    let handled = why.is_empty();
    if !handled {
        let mut core = locked(core);
        core.at_channels = false;
        core.hurry(false); // one that fails each time must not be tried twice as often
        core.without_a_look();
        if why != *locked(&shared.error) {
            // say it once, not four times a second
            shared.log.error(&format!("the engine could not handle a picture: {why}"));
            let time = core.last_time;
            let events = core.game.report(time, &why);
            shared.subscriptions.publish(&events);
        }
    }
    *locked(&shared.error) = why;
    Some(handled)
}

/// Which kinds of faults the log has told of.
#[derive(Default)]
struct Told {
    learning: bool,
    naming: bool,
    pointing: bool,
    samples: bool,
    value_samples: bool,
    /// The log said that a world's name could not be read.
    unknown_world: bool,
    readers: BTreeSet<(&'static str, &'static str)>,
    /// Those that said something of an unread part that their panel does not declare.
    undeclared: BTreeSet<&'static str>,
}

/// What the steps after the readers need of one picture.
struct Handled<'a> {
    picture: &'a Picture,
    letters: LetterSet,
    /// Before learning.
    readings: Readings,
    /// The inventory as learning named it, when it did.
    inventory: Option<Reading>,
    areas: Areas,
}

/// What the engine remembers from one observation to the next. One thread at a time has it.
struct Core {
    shared: Arc<Shared>,
    panels: &'static [&'static dyn Panel],
    browser: bool,
    keep: bool,
    asking: Option<Arc<Asking>>,
    game: GameState,
    /// The pictures in a row in which the status bar is drawn at a scale LeafPeek does not read.
    display: DisplayModeCount,
    /// The notice of that count last given in events that were passed on; "" when none stands.
    told_display: &'static str,
    helpers: Running,
    /// The answers of the readers' slow steps.
    steps: Kept,
    /// What the pictures between two looks need, for showing alone.
    glances: Glances,
    letters: Option<LetterSet>,
    learner: Option<Learner>,
    learned: Option<LearnedPictures>,
    pointing: Option<Pointing>,
    samples: Option<(Samples, ValueSamples)>,
    told: Told,
    /// Sellers' names left unread, for the log.
    refusals: Refusals,
    /// The corner of a player's shop, while it is in sight or its coin alone is hidden.
    shop_was: Option<PanelPlace>,
    /// When the newest observation was made, for the event about an error.
    last_time: f64,
    /// Since when pictures fail to come.
    failing: Option<f64>,
    explained: bool,
    rate: PictureRate,
    before_play: BeforePlay,
    whereabouts: Whereabouts,
    /// The last picture showed "Select a world/channel".
    at_channels: bool,
    /// The input was asked for more pictures.
    hurrying: bool,
    /// The channel that the log named since the window "Change Channel" was opened.
    logged: Option<i64>,
    /// Whether a name was read since the channels came; None while none was looked for.
    named: Option<bool>,
}

impl Core {
    fn new(shared: Arc<Shared>, options: Options) -> Result<Self, String> {
        let Options { panels, helpers: (known, asked), learn, browser, keep_last_picture, keep_samples, learned, room, asking, around, .. } = options;
        let mut names = BTreeSet::new();
        if let Some(twice) = panels.iter().map(|panel| panel.name()).find(|name| !names.insert(*name)) {
            return Err(format!("two panels are named {twice}"));
        }
        let log = &around.log;
        let learner = learn.and_then(|folder| {
            let left = |error: std::io::Error| log.error(&format!("new items cannot be learned, since those learned before cannot be read: {error}")); // the file is left as it is
            SeenItems::new(&folder, around.clone()).map_err(left).ok().map(|seen| Learner::new(seen.with_room(room)))
        });
        Ok(Self {
            helpers: Running::new(known, asked, log.clone())?,
            learned: learned.filter(|_| browser).map(|folder| LearnedPictures::new(&folder, around.clone())),
            shared,
            panels,
            browser,
            keep: keep_last_picture,
            asking,
            game: GameState::new(panels),
            display: DisplayModeCount::default(),
            told_display: "",
            steps: Kept::default(),
            glances: Glances::default(),
            letters: None,
            learner,
            pointing: browser.then(Pointing::default),
            samples: keep_samples.map(|folder| (Samples::new(&folder, around.clone()), ValueSamples::new(&folder, around.clone()))),
            told: Told::default(),
            refusals: Refusals::default(),
            shop_was: None,
            last_time: 0.0,
            failing: None,
            explained: false,
            rate: PictureRate::default(),
            before_play: BeforePlay::default(),
            whereabouts: Whereabouts::new(browser),
            at_channels: false,
            hurrying: false,
            logged: None,
            named: None,
        })
    }

    /// Lets the kept answers go, up to 10 MB each.
    fn forget_steps(&mut self) {
        (self.steps, self.glances.steps) = (Kept::default(), Kept::default());
    }

    /// Reads a picture between two looks, for showing alone. Of all that is remembered here only `glances` changes. The error says what broke down.
    fn glance(&mut self, seen: &Between) -> Result<(), String> {
        let needed = locked(&self.shared.needed).clone();
        let (look, now) = self.shared.state.both();
        let letters = look.letters.unwrap_or_else(|| self.shared.font_set());
        let with = With { panels: self.panels, needed: needed.as_deref(), letters, game: &self.game, learner: self.learner.as_ref() };
        if let Some(showing) = self.glances.between(seen, (&look, &now), &with)? {
            self.shared.state.show(showing);
        }
        Ok(())
    }

    /// A look broke off. The state stays as it was, and nothing from between the looks may outlast its time meanwhile.
    fn without_a_look(&mut self) {
        let (look, showing) = self.shared.state.both();
        if let Some(showing) = self.glances.without_a_look(&look, &showing, self.shared.frames.now()) {
            self.shared.state.show(showing);
        }
    }

    /// The names of the readers, each with its panel's, in the order in which they run.
    fn readers(&self) -> impl Iterator<Item = (&'static str, &'static str)> + use<> {
        self.panels.iter().flat_map(|panel| panel.readers().iter().map(|reader| (reader.name(), panel.name())))
    }

    /// The readers of the panels that nobody needs, and the values that only they give. Follows `_left_out`.
    fn left_out(&self, needed: Option<&BTreeSet<&'static str>>) -> (BTreeSet<&'static str>, BTreeSet<&'static str>) {
        let Some(needed) = needed else { return Default::default() };
        let (wanted, out): (Vec<_>, Vec<_>) = self.panels.iter().partition(|panel| needed.contains(panel.name()));
        let produced = |panels: &[&&dyn Panel]| panels.iter().flat_map(|panel| panel.readers()).flat_map(|reader| reader.produces()).copied().collect::<BTreeSet<_>>();
        let names = out.iter().flat_map(|panel: &&&dyn Panel| panel.readers()).map(|reader| reader.name()).collect();
        (names, produced(&out).difference(&produced(&wanted)).copied().collect())
    }

    /// Follows `process`. A picture sent again keeps the letters it was read with, also when the computer the pictures come from was named since: a line of
    /// text that went unread and is read again would look like a new message, and be counted twice.
    fn process(&mut self, seen: &Observation, letters: Option<LetterSet>) -> Vec<Event> {
        let used = letters.or(self.letters.filter(|_| seen.again())).unwrap_or_else(|| self.shared.font_set());
        let before = self.shared.state.now();
        let mut looked = Looked { areas: Vec::new(), unread: Vec::new(), perhaps: Vec::new(), taken: false, ..(*before.looked).clone() };
        let mut new = Vec::new();
        let (mut events, handled) = match seen.picture() {
            None => (self.nothing(seen), None),
            Some(picture) => {
                self.letters = Some(used);
                let (events, handled) = self.picture(seen.time, picture, used, &before.looked, &mut looked, &mut new);
                (events, Some(handled))
            }
        };
        let none = (Readings::new(), Areas::new());
        let (readings, areas) = handled.as_ref().map_or((&none.0, &none.1), |handled| (&handled.readings, &handled.areas));
        // The status bar's panel was found, also when its level does not read, or something covers the badge by which it is found.
        let game = areas.contains_key(BADGE_READER) || readings.get("level").is_some_and(|level| level.reason == "covered");
        events.extend(self.place(seen, game, readings));
        events.extend(self.explain(seen));
        events.extend(self.helpers.run(&mut self.game, seen.time, &events, used, self.browser));
        if let Some(learner) = &mut self.learner {
            new.extend(learner.gained(&events));
            if let Err(why) = learner.seen.save() {
                self.cannot_learn(&why);
            }
        }
        for (item, category, seen_in) in new {
            events.push(self.game.make("new_item", seen.time, false, [("item", item.into()), ("category", category.into()), ("seen_in", seen_in.into())]));
        }
        let reading = self.reading_after(seen, before.reading);
        self.hurry(self.at_channels && reading.is_reading()); // not while the window is minimized, or no picture comes for long
        let values = Arc::new(self.values());
        looked.over = !looked.taken && !reading.is_reading();
        (looked.before_play, looked.played) = (self.before_play.on, self.before_play.played);
        let mut shown = Shown { values: values.clone(), looked: Arc::new(looked), reading, letters: self.letters, ..before };
        if let Some(picture) = seen.picture() {
            shown.picture_time = Some(seen.time);
            if !picture.again {
                shown.new_picture_time = Some(seen.time);
            }
        } else if matches!(reading, ReadingStatus::NoPicture { .. }) {
            shown.picture_time = None; // not at a brief failure, which leaves `reading` as it was too
        }
        let showing = self.glances.look(seen, &shown, &self.game, self.shared.frames.now());
        self.shared.state.replace(shown, showing);
        if self.keep {
            self.keep_picture(seen, handled, values);
        }
        self.shared.subscriptions.publish(&events);
        self.told_display = self.display.notice(); // only now: when a step above breaks off, the notice is given at the next picture
        events
    }

    /// An observation without a picture.
    fn nothing(&mut self, seen: &Observation) -> Vec<Event> {
        let Some(reason) = seen.reason() else { return Vec::new() };
        if let Some((samples, _)) = &mut self.samples {
            samples.no_picture();
        }
        let mut events = self.game.no_picture(seen.time, reason);
        if is_gone(reason) {
            self.display.clear();
        }
        events.extend(self.display_mode(seen.time, &Counted::default()));
        events
    }

    /// Reads one picture, and says in `looked` where.
    fn picture<'a>(&mut self, time: f64, picture: &'a Picture, letters: LetterSet, before: &Looked, looked: &mut Looked, new: &mut Vec<NewItem>) -> (Vec<Event>, Handled<'a>) {
        let pixels = &*picture.pixels;
        let parts = picture.parts.as_deref();
        let needed = locked(&self.shared.needed).clone(); // once: the host can replace it while this picture is read
        let (left_out, unneeded) = self.left_out(needed.as_deref());
        let asked = Asked { browser: self.browser, letters, kept: Some(&self.steps), panels: self.panels };
        let Found { analysis, unseen, lost, faults, undeclared, refused } =
            analyse_wanted(pixels, &asked, Wanted { parts, needed: needed.as_deref(), shop_was: self.shop_was }, &mut |_| ());
        self.shop_was = match analysis.areas.get(player_shop::NAME) {
            Some(area) => {
                let (x, y) = corner(area);
                Some(PanelPlace { x, y })
            }
            // Where its coin is hidden it is still where it was, and of one that was not looked for nothing is known
            None => self.shop_was.filter(|_| analysis.readings.get(player_shop::NAME).is_some_and(|shop| [player_shop::COIN_HIDDEN, NOT_LOOKED_FOR].contains(&shop.reason))),
        };
        self.tell_faults(&faults);
        self.tell_undeclared(&undeclared);
        if analysis.areas.contains_key(player_shop::NAME) && !left_out.contains(player_shop::NAME) {
            // Python counts by the computer's clock, for the whole program.
            if let Some(line) = self.refusals.count(refused, time) {
                self.shared.log.of("builtin.player_shop").info(&line);
            }
        }
        let (mut readings, areas, unread) = (analysis.readings, analysis.areas, analysis.unread);
        let counted = self.display.seen(&mut readings, (pixels.height(), pixels.width()));
        let mut handled = Handled { picture, letters, readings, inventory: None, areas };
        self.name_items(&mut handled, new);
        self.keep_sample(&handled);
        let mut completed = None;
        if let Some(inventory) = &handled.inventory {
            let mut all = handled.readings.clone();
            all.insert(reader::inventory::NAME, inventory.clone());
            completed = Some(all);
        }
        let beside = Beside { again: picture.again, unseen: Some(&unseen), unneeded: Some(&unneeded) };
        let mut events = self.game.observe(time, &picture.window, completed.as_ref().unwrap_or(&handled.readings), beside);
        events.extend(self.display_mode(time, &counted));
        looked.areas = self.in_order(&handled.areas);
        looked.unread = unread;
        if let Some(places) = parts.and_then(|parts| parts.places.as_deref()) {
            // A panel that was not looked for is still where it was.
            let named = |panel: &str| places.iter().any(|(name, _)| *name == panel);
            let unnamed: BTreeSet<_> = self.readers().filter(|(_, panel)| !named(panel)).map(|(reader, _)| reader).collect();
            let still = before.areas.iter().filter(|(name, _)| unnamed.contains(name)).map(|(name, area)| {
                let reason = if left_out.contains(name) { NOT_NEEDED } else { area.reason };
                (*name, types::ReadArea { reason, ..*area })
            });
            looked.areas = still.chain(std::mem::take(&mut looked.areas)).collect();
            let shown: BTreeSet<_> = looked.areas.iter().map(|(name, _)| *name).collect();
            let kept = |part: &&UnreadPart, shows: bool| unnamed.contains(part.reader) && shown.contains(part.reader) == shows && !left_out.contains(part.reader);
            // One of a panel without an area is not looked for before the next whole picture, so nobody knows whether it is still open.
            looked.perhaps = before.unread.iter().chain(&before.perhaps).filter(|part| kept(part, false)).cloned().collect();
            let still = before.unread.iter().filter(|part| kept(part, true)).cloned();
            looked.unread = still.chain(std::mem::take(&mut looked.unread)).collect();
        }
        let size = (pixels.width() as i64, pixels.height() as i64);
        (looked.picture, looked.surface, looked.time, looked.taken) = (Some(size), picture.surface.clone(), Some(time), true);
        if let Some(asking) = &self.asking {
            asking.still().seen(time, size, parts, (&handled.areas, &lost), self.panels);
        }
        (events, handled)
    }

    fn in_order(&self, areas: &Areas) -> ReadAreas {
        self.readers().filter_map(|(name, _)| Some((name, areas.get(name)?.clone()))).collect()
    }

    /// Names the inventory's items by what was learned, and learns: from the game's own pictures, then by the pictures another program learned, then by the
    /// description of the item under the mouse. A fault must not stop the reading: the readings then stay as they are. Follows the calls of `_learn`,
    /// `_name` and `_point`.
    fn name_items(&mut self, handled: &mut Handled, new: &mut Vec<NewItem>) {
        let Handled { picture, letters, readings, inventory, areas } = handled;
        let pixels = &*picture.pixels;
        if let Some(learner) = &mut self.learner {
            match learner.complete(&picture.pixels, readings, areas, picture.again) {
                Ok((named, found)) => {
                    *inventory = named;
                    new.extend(found);
                }
                Err(Fault(why)) => self.cannot_learn(why),
            }
        }
        if !self.browser {
            return; // the two below are for a browser's pictures, from which nothing was learned above
        }
        let mut now = None;
        if let Some(learned) = self.learned.as_mut().filter(|_| areas.contains_key("inventory") && readings.get("inventory").is_some_and(|inventory| inventory.value.is_some())) {
            learned.refresh();
            match name_learned(pixels, readings, areas, learned, *letters) {
                Ok(named) => now = named,
                Err(Fault(why)) => {
                    if !std::mem::replace(&mut self.told.naming, true) {
                        self.shared.log.error(&format!("the learned items could not be used: {why}"));
                    }
                }
            }
        }
        let Some(pointing) = &mut self.pointing else { return };
        let named = match &now {
            Some(inventory) => {
                let mut all = readings.clone();
                all.insert(reader::inventory::NAME, inventory.clone());
                pointing.name(pixels, &all, areas, picture.again, *letters)
            }
            None => pointing.name(pixels, readings, areas, picture.again, *letters),
        };
        match named {
            Ok(named) => now = named.or(now),
            Err(Fault(why)) => {
                if !std::mem::replace(&mut self.told.pointing, true) {
                    self.shared.log.error(&format!("the item under the mouse could not be named: {why}"));
                }
            }
        }
        *inventory = now;
    }

    /// Keeps samples of the bold letters of names and of the stat values' letters, in development mode. A fault must not stop the reading. Follows
    /// `_keep_sample`.
    fn keep_sample(&mut self, handled: &Handled) {
        let Some((names, stats)) = &mut self.samples else { return };
        let Handled { picture, letters, readings, areas, .. } = handled;
        let log = &self.shared.log;
        if let Err(Fault(why)) = names.keep(&picture.pixels, readings, areas, *letters)
            && !std::mem::replace(&mut self.told.samples, true)
        {
            log.error(&format!("a sample of the bold letters could not be kept in {}: {why}", names.folder().display()));
        }
        if let Err(Fault(why)) = stats.keep(&picture.pixels, readings, areas, *letters)
            && !std::mem::replace(&mut self.told.value_samples, true)
        {
            log.error(&format!("a sample of the stat values' letters could not be kept in {}: {why}", stats.folder().display()));
        }
    }

    fn cannot_learn(&mut self, why: &str) {
        if !std::mem::replace(&mut self.told.learning, true) {
            self.shared.log.error(&format!("new items could not be learned: {why}"));
        }
    }

    /// Logs each kind of fault of a reader once. Python does it where the reader runs (`_read` in `leafpeek/engine/analysis.py`), for the whole program.
    fn tell_faults(&mut self, faults: &[(&'static str, Fault)]) {
        for (reader, Fault(why)) in faults {
            if self.told.readers.insert((reader, why)) {
                self.shared.log.of("engine.analysis").error(&format!("the reader {reader} failed ({why}); its values are given as failed, and this is said once"));
            }
        }
    }

    /// Follows `_undeclared`. The words themselves are not logged.
    fn tell_undeclared(&mut self, readers: &BTreeSet<&'static str>) {
        for reader in readers {
            if self.told.undeclared.insert(reader) {
                let log = self.shared.log.of("engine.analysis");
                log.warning(&format!("the reader {reader} says something of an unread part that its extension does not declare; it is left out, and this is said once"));
            }
        }
    }

    /// The events that the interface is drawn at a scale LeafPeek does not read, and that this has ended, from what the count holds against what was last
    /// passed on, so that a picture whose handling failed loses neither. Follows `_display_mode`.
    fn display_mode(&mut self, time: f64, counted: &Counted) -> Vec<Event> {
        let (mut events, notice, told) = (Vec::new(), self.display.notice(), self.told_display);
        let mut tell = |kind, text: &'static str| events.push(self.game.make(kind, time, false, [("text", text.into()), ("panel", status_bar::NAME.into())]));
        if !told.is_empty() && told != notice {
            self.shared.log.info("the status bar is no longer drawn at a scale LeafPeek does not read");
            tell("problem_ended", told);
        }
        if counted.began {
            let scales = counted.scales.iter().map(f64::to_string).collect::<Vec<_>>().join(", ");
            let pictures = display_mode::PICTURES;
            self.shared.log.warning(&format!(
                "the status bar is drawn at a scale LeafPeek does not read, in {pictures} pictures without one of a readable bar between (scales tried: {scales})"
            ));
        }
        if !notice.is_empty() && notice != told {
            tell("problem", notice);
        }
        events
    }

    /// Follows the world and the channel that the player chooses before play, and the channel in play. Follows `_place`.
    fn place(&mut self, seen: &Observation, game: bool, readings: &Readings) -> Vec<Event> {
        let book = self.before_play.see(seen, game);
        let picture = seen.picture();
        let whole = picture.is_some() && !seen.in_places();
        let known = picture.is_none_or(|picture| before_play::book_known(&picture.pixels));
        // 2560 x 1440 is also a whole screen, on which the game can have another size.
        let fills = picture.is_none_or(|picture| before_play::grid_known(&picture.pixels));
        let screen = book.as_deref().map(world_channel::read);
        if picture.is_some() {
            // The world alone needs no more pictures.
            self.at_channels = fills && screen.as_ref().is_some_and(|shown| shown.screen == Some(world_channel::Screen::Channels));
        }
        if let Some(shown) = screen.as_ref().filter(|shown| shown.grid) {
            self.named = Some(self.named == Some(true) || shown.world.is_some());
        } else if whole && !screen.as_ref().is_some_and(|shown| shown.scroll == Some(true)) {
            // The channels are gone. One picture without the name says nothing: something may have covered it for a moment.
            if self.named == Some(false) && !std::mem::replace(&mut self.told.unknown_world, true) {
                self.shared.log.info("the world's name on the channel screen cannot be read: LeafPeek does not know this world yet, or something covers the name");
            }
            self.named = None;
        }
        let before = (self.whereabouts.server(), self.whereabouts.channel());
        if readings.get("channel_window").is_some_and(|window| window.reason == "not_open") {
            self.logged = None;
        }
        // Only where pictures without a status bar end the world, and only while one is known.
        let may_shop = known && !fills && !game && book.is_none() && !seen.again() && before.0.is_some() && whole;
        let cash_shop = may_shop && picture.is_some_and(|picture| cash_shop::in_sight(&picture.pixels));
        let shows = Shows { screen, game, known, fills, play: in_play(seen, readings), cash_shop };
        let entered = self.whereabouts.see(seen, &shows);
        let (server, channel) = (self.whereabouts.server(), self.whereabouts.channel());
        if entered {
            let which = channel.map_or("chosen at login; which channel could not be told".to_owned(), |channel| format!("channel {channel} chosen at login"));
            self.shared.log.info(&format!("world {}, {which}", server.as_deref().unwrap_or("None")));
        } else if self.whereabouts.in_window() && channel != self.logged {
            // Once for each time it is opened, also when the mouse on a button hides the channel meanwhile.
            self.logged = channel;
            let channel = channel.map_or("None".to_owned(), |channel| channel.to_string());
            self.shared.log.info(&format!("channel {channel}, from the change-channel window"));
        }
        if (&server, channel) == (&before.0, before.1) {
            return Vec::new();
        }
        let since = channel.and_then(|_| self.whereabouts.since());
        let data = [("server", server.into()), ("channel", channel.into()), ("since", since.into())];
        vec![self.game.make("whereabouts_changed", seen.time, false, data)]
    }

    /// Asks the input for more pictures while the player chooses a channel, when that begins and when it ends. `stop` can come from another thread at any
    /// moment and ends it too, so whether it came is asked after the input was told.
    fn hurry(&mut self, on: bool) {
        if on == self.hurrying {
            return;
        }
        self.hurrying = on;
        self.shared.frames.hurry(on.then_some(CHANNEL_RATE));
        if on && self.shared.stopped.is_set() {
            self.shared.frames.hurry(None);
        }
    }

    /// What programs read: the game state's values, and beside them the world and the channel, which no identity check ends.
    fn values(&self) -> Snapshot {
        let (mut values, its) = (self.game.snapshot(), &self.whereabouts);
        if let Some(server) = its.server() {
            values.0.push(("server", Accepted { value: Some(Value::Text(server.into_owned())), read_at: its.read_at(), visible: false }));
        }
        if let Some(channel) = its.channel() {
            values.0.push(("channel", Accepted { value: Some(Value::Whole(channel)), read_at: its.channel_at(), visible: its.in_window() }));
        }
        values
    }

    /// Keeps this picture with what was read from it, or drops the kept one when the window is gone or it is too old.
    fn keep_picture(&self, seen: &Observation, handled: Option<Handled>, values: Arc<Snapshot>) {
        let mut newest = locked(&self.shared.newest);
        if self.shared.stopped.is_set() {
            return; // an analysis that ends after `stop` keeps nothing
        }
        if let Some(Handled { picture, letters, readings, inventory, areas }) = handled {
            let changed = inventory.filter(|inventory| readings.get(reader::inventory::NAME) != Some(inventory));
            let kept = KeptPicture {
                time: seen.time,
                window: picture.window.clone(),
                pixels: picture.pixels.clone(),
                letters,
                pictures_from: self.shared.frames.pictures_from(),
                completed: changed.map(|inventory| (reader::inventory::NAME, inventory)).into_iter().collect(),
                readings,
                areas: self.in_order(&areas),
                values,
            };
            *newest = Newest { kept: Some(Arc::new(kept)), time: Some(seen.time) };
        } else if seen.reason().is_some_and(is_gone) {
            *newest = Newest::default();
        } else if newest.kept.as_ref().is_some_and(|kept| seen.time - kept.time > KEPT_FOR) {
            newest.kept = None;
        }
    }

    /// How reading goes after this observation. A brief failure changes nothing until the engine's notice is due: this runs after `explain`, so both use the
    /// same clock and `FAILING`. Follows `_reading_after`.
    fn reading_after(&mut self, seen: &Observation, before: ReadingStatus) -> ReadingStatus {
        let Some(reason) = seen.reason() else { return ReadingStatus::Reading { per_second: self.rate.picture(seen.time) } };
        if is_brief(reason) && self.failing.is_some_and(|since| seen.time - since < FAILING) {
            return before;
        }
        self.rate.end();
        ReadingStatus::NoPicture { reason }
    }

    /// Says once why there are no pictures of a window that could be seen. On a Mac, only one program at a time can take them. Follows `_explain`.
    fn explain(&mut self, seen: &Observation) -> Vec<Event> {
        if !seen.reason().is_some_and(is_brief) {
            (self.failing, self.explained) = (None, false);
            return Vec::new();
        }
        let since = *self.failing.get_or_insert(seen.time);
        if self.explained || seen.time - since < FAILING {
            return Vec::new();
        }
        self.explained = true;
        self.game.report(seen.time, NO_PICTURES)
    }
}

/// What a picture shows of play, for the channel. The readings are this picture's own, not those accepted before. Follows `_look`.
fn in_play(seen: &Observation, readings: &Readings) -> Option<InPlay> {
    let picture = seen.picture().filter(|picture| !picture.again)?;
    let light = bright(&picture.pixels, picture.parts.as_deref())?;
    let value = |name| readings.get(name).and_then(|reading| reading.value.as_ref());
    let map = if let Some(Value::MapTitle(title)) = value("map") { Some((title.street.clone(), title.name.clone())) } else { None };
    let window = if let Some(Value::ChannelWindow(window)) = value("channel_window") { Some(window.clone()) } else { None };
    Some(InPlay { bright: light, map, window })
}

#[cfg(test)]
mod tests {
    use files::Memory;

    use super::*;
    use crate::inputs::{Given, PushInput};
    use crate::observation::GameWindow;

    /// A made picture in which a shop's rows and a status bar are read, which remembers steps.
    fn pixels() -> Result<Arc<picture::Pixels>, String> {
        let path = concat!(env!("CARGO_MANIFEST_DIR"), "/../books/pictures/story-panels-004-own-mac.png");
        let data = std::fs::read(path).map_err(|error| error.to_string())?;
        crate::png_files::decoded(&data).map(Arc::new).ok_or_else(|| "it is no picture".to_owned())
    }

    fn engine(frames: Arc<PushInput>) -> Result<Engine, String> {
        let files = Arc::new(Memory::new(|| 0.0));
        let read = files.clone();
        let around = Around { files, read: Arc::new(move |path| files::Files::read(&*read, path)), now: Arc::new(String::new), log: Log::default() };
        Engine::new(frames, Options::new(around))
    }

    /// Follows `test_a_stopped_engine_holds_no_answers_once_its_last_picture_is_read` of `tests/test_kept.py`.
    #[test]
    fn a_stopped_engine_remembers_no_steps() -> Result<(), String> {
        for started in [false, true] {
            let frames = Arc::new(PushInput::new(Arc::new(|| 0.0), 4, None));
            let engine = engine(frames.clone())?;
            frames.submit(Given::Pixels(pixels()?), false, None)?;
            engine.take(|| Ok(frames.poll()));
            let screen = system::Rect { x: 0.0, y: 0.0, width: 1280.0, height: 720.0 };
            let window = GameWindow { id: 0, owner: String::new(), title: String::new(), screen, drawing: system::Size { width: 1280, height: 720 }, frame: None };
            let between = Between { time: 1.0, window, pixels: pixels()? };
            locked(&engine.core).glance(&between)?;
            assert!(!locked(&engine.core).steps.is_empty() && !locked(&engine.core).glances.steps.is_empty());
            if started {
                engine.start()?;
            }
            engine.stop();
            assert!(engine.wait(Some(20.0)) && locked(&engine.core).steps.is_empty() && locked(&engine.core).glances.steps.is_empty());
        }
        Ok(())
    }

    #[test]
    fn the_letters_are_those_of_the_setting_or_of_the_computer() {
        let all = ["auto", "crossover", "windows"].map(|setting| [None, Some(System::Mac), Some(System::Windows), Some(System::Other)].map(|from| choose_set(setting, from)));
        let (mac, windows) = (LetterSet::Crossover, LetterSet::Windows);
        assert_eq!(all, [[mac, mac, windows, mac], [mac; 4], [windows; 4]]);
    }
}
