//! The plugins that the page shuts in, as the host sees them (docs/browser-reader.md, "How a plugin is shut in"). Each runs in a worker of its own, to which only
//! the page's worker can speak. So what the host sends gathers in a list that every call of the page's worker takes along, and what a plugin says comes in by a call
//! of its own (`heard`), with the number of its channel. That number alone says whose it is: nothing that a plugin writes is ever asked for its name.
//!
//! **One state at a time.** The next goes out only when the last was answered, and until then the newest waits here. What lies in a channel cannot be taken back, and a
//! plugin that stood still would answer all that wait there at once. Events go out at once, in their order, and none is dropped.
//!
//! **What a plugin draws is looked into only when a view is made,** and only the newest: a flood of drawings costs one look. How much of the host's time that may
//! take is limited as for a program (`Intake`).
//!
//! **The view waits for the drawings** that belong to the step it follows, and once more for those that came too late. How long is the page's worker's to keep
//! (`WAITS` in web/library/src/reader/reading.ts). A plugin that still owes an answer from an earlier step, or that still loads, is waited for in neither, until it has
//! caught up. So one that hangs holds up the views of one step and not of all.
//!
//! **Whether a plugin hangs** is found by its guard, the small worker beside it, which the page's worker asks once a second. Each answer of the guard while the plugin itself
//! owes one counts, and ten in a row are a hang. A plugin that keeps a database has sixty until it is ready, since it opens that first. Whether the guard itself is silent is the page's worker's to find out. What follows from an end is decided in
//! `blame.rs` of the host.
//!
//! **Its files** lie in LeafPeek's folder like any other (`own_files.rs`). It may ask for them before it is ready and while it ends.

pub mod own_files;

use std::borrow::Cow;
use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::thread::JoinHandle;

use files::{Files, Memory};
use host::driven::Outside;
use host::given::{Clock, PluginLog};
use host::plugins::loaded::{NOT_AGREED, NOT_APART};
use host::plugins::room::Room as AllRoom;
use host::plugins::{End, GaveUp, Intake, LONGEST, Loaded, MOST_SHARE, Manifest, OPENS_WITHIN, PATIENCE, Run, Start, Starts};
use host::settings::declarations;
use types::protocol::send;
use types::{Json, Object};

use crate::plugins::Numbers;

/// Letters of a line for a plugin's log that are kept. The kit sends no more (`web/plugin-kit/src/shut-in/log.ts`).
const LINE: usize = 2000;
/// Bytes of the longest text with such a line, each letter written as six at most. A longer one is not the kit's, and reading 2,000 of them at once would hold up the reader.
const LONGEST_SAID: usize = 6 * LINE + 100;
/// Lines of a plugin's log that are read between two steps, and their bytes: what is more is left out, and the log says how many. The kit lets out 100 lines in any
/// second, so up to 600 gather while somebody stands still for 5 seconds. The bytes are enough for that many of the longest, and the lines for twice as long a
/// standstill with shorter ones.
const MOST_SAID: i64 = 1_000;
const MOST_SAID_BYTES: i64 = 600 * LONGEST_SAID as i64;

/// So many answers of its guard in a row, one second apart, while the plugin itself leaves one out: it hangs. As long as a program may read nothing.
/// One with a database has `OPENS_WITHIN` until it is ready.
const HANGS_AFTER: u32 = 10;
/// Seconds. When looking into a plugin's drawing took longer, no other one of it is looked into before the next step. Reading the heaviest text that is taken needs some 30 ms on a quick computer, and without this two
/// could come right after each other: for the step's view, and for the one more.
const HEAVY: f64 = 0.01;
/// Letters of a plugin's own words on why it did not start that its page shows. Its log has more.
const WHY_SHOWN: usize = 300;

const READY: &str = r#"{"type":"ready"}"#;
const BYE: &str = r#"{"type":"bye"}"#;
/// How each line of a plugin's log begins. The kit writes it by these very letters; one in another form is a drawing that cannot be read.
const LOG: &str = r#"{"type":"log","#;

fn locked<T>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

/// A plugin's own words on one line, as `oneLine` in web/library/src/reader/plugins/one-line.ts: with a line's end it could write what looks like a line of
/// LeafPeek's own, and with a mark that turns the direction of writing words that read otherwise than they are.
fn one_line(text: &str) -> String {
    let ends = ['\n', '\u{b}', '\u{c}', '\r', '\u{85}', '\u{2028}', '\u{2029}'];
    let empty = |letter: char| letter.is_whitespace() || letter == '\u{feff}'; // as JavaScript's `trim` has it
    let mut line = String::with_capacity(text.len());
    for (at, part) in text.split(ends).enumerate() {
        let part = if at == 0 { part.trim_end_matches(empty) } else { part.trim_matches(empty) };
        if at > 0 && !part.is_empty() {
            line.push(' ');
        }
        line.push_str(part);
    }
    let turns = |letter| matches!(letter, '\u{61c}' | '\u{200e}' | '\u{200f}' | '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}');
    line.chars()
        .map(|letter| {
            if letter == '\t' {
                ' '
            } else if letter.is_control() || turns(letter) {
                '\u{fffd}'
            } else {
                letter
            }
        })
        .collect()
}

/// What follows from something that came from outside, for the page.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Then {
    Nothing,
    /// There is something to do for the plugins, or the view waits now.
    News,
    /// The view is to be made now.
    View,
}

/// How much of a plugin's log may still be read until the next step. As for its drawings (`Intake`), a step renews this only when reading took no more than
/// `MOST_SHARE` of the time since it was last renewed. It is counted apart from them, so that much to draw never costs a plugin a line.
struct Room {
    lines: i64,
    bytes: i64,
    /// Seconds spent reading since then.
    work: f64,
    renewed_at: Option<f64>,
    /// Lines that were left out and that the log does not tell of yet.
    left_out: usize,
}

impl Room {
    fn new() -> Self {
        Self { lines: MOST_SAID, bytes: MOST_SAID_BYTES, work: 0.0, renewed_at: None, left_out: 0 }
    }

    /// Whether a line of so many bytes is read. Else it counts as left out.
    fn takes(&mut self, bytes: usize) -> bool {
        let takes = self.lines > 0 && self.bytes > 0;
        if takes {
            (self.lines, self.bytes) = (self.lines - 1, self.bytes - bytes as i64);
        } else {
            self.left_out += 1;
        }
        takes
    }

    /// Whether a step at `now` renews it.
    fn stepped(&mut self, now: f64) -> bool {
        let renews = self.renewed_at.is_none_or(|before| self.work <= MOST_SHARE * (now - before));
        if renews {
            *self = Self { renewed_at: Some(now), left_out: self.left_out, ..Self::new() };
        }
        renews
    }
}

/// Why the page's worker says that a plugin is gone.
pub enum Gone<'a> {
    /// Its own words for why it could not start, and what it had written by then.
    CouldNotStart(&'a str, Vec<Cow<'a, str>>),
    /// LeafPeek's own files for it could not be loaded.
    NotLoaded(&'a str),
    /// It was ended for what it sent, in LeafPeek's words.
    Ended(&'a str),
    /// Neither it nor its guard has answered for so many seconds, and a new guard does.
    Silent(f64),
}

/// What the view waits for.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Waits {
    No,
    /// The drawings that belong to the last step.
    ForTheStep,
    /// Those that came too late for its view, together.
    ForTheLate,
}

struct View {
    waits: Waits,
    /// No drawing that came too late has brought the view once more since the last step.
    may_come_again: bool,
}

/// What a text brought for the view.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Came {
    Nothing,
    Drawing,
    /// A drawing that answers something the player did, or that the page handed over.
    AfterAClick,
}

/// What the page has to do, in its order.
type ToDo = Arc<Mutex<Vec<Json>>>;
/// A moment, in milliseconds since 1970, as the logs write it.
pub type Written = Arc<dyn Fn(f64) -> String + Send + Sync>;

/// Where it is kept what a plugin gave up of its database: beside the folder of its files, which the plugin itself can change.
fn not_kept_of(folder: &Path) -> PathBuf {
    folder.with_extension("not-kept.json")
}

/// Where a plugin's text is.
enum Source {
    /// The number of the page's file.
    OfThePage(i64),
    /// A file that the player loaded, which lies in LeafPeek's folder.
    Kept(PathBuf),
}

pub struct ShutIn {
    /// Which of the page's files each plugin is.
    files: Numbers,
    /// The plugins that the player loaded.
    loaded: Arc<Loaded>,
    /// Where everything of LeafPeek lies, and so each plugin's own files.
    held: Arc<Memory>,
    /// Who may use how much of it.
    room: Arc<AllRoom>,
    clock: Clock,
    written: Written,
    runs: Mutex<BTreeMap<i64, Arc<Shut>>>,
    last: Mutex<i64>,
    to_do: ToDo,
    view: Mutex<View>,
}

impl ShutIn {
    pub fn new(files: Numbers, loaded: Arc<Loaded>, held: Arc<Memory>, room: Arc<AllRoom>, clock: Clock, written: Written) -> Self {
        let view = Mutex::new(View { waits: Waits::No, may_come_again: true });
        Self { files, loaded, held, room, clock, written, runs: Mutex::default(), last: Mutex::new(0), to_do: ToDo::default(), view }
    }

    /// None for a plugin that is in this program.
    fn source(&self, manifest: &Manifest) -> Option<Source> {
        if self.is_kept(manifest) {
            return Some(Source::Kept(manifest.folder.clone()));
        }
        self.files.get(&(manifest.name.clone(), manifest.own)).copied().map(Source::OfThePage)
    }

    fn is_kept(&self, manifest: &Manifest) -> bool {
        !manifest.own && manifest.folder == self.loaded.file(&manifest.name)
    }

    /// Those that run or are ending. Nothing is locked afterwards.
    fn all(&self) -> Vec<Arc<Shut>> {
        locked(&self.runs).values().cloned().collect()
    }

    /// A text that came on this channel. One of a channel that is over is dropped.
    pub fn heard(&self, channel: i64, text: &[u8]) -> Then {
        let run = locked(&self.runs).get(&channel).cloned();
        let came = run.map_or(Came::Nothing, |run| run.heard(text));
        self.then(came)
    }

    /// What the plugin of this channel wants of its files, with the bytes that came beside it. The page's worker is told what came of it.
    pub fn file_heard(&self, channel: i64, text: &[u8], bytes: &[u8]) -> Then {
        let run = locked(&self.runs).get(&channel).cloned();
        if let Some(run) = run {
            run.wants_of_its_files(text, bytes);
        }
        self.then(Came::Nothing)
    }

    /// The guard of this channel has bytes for which there may be no room, and asks before it hands them over. The page's worker is told that they may come, or why nothing comes of it.
    pub fn room_asked(&self, channel: i64, text: &[u8]) -> Then {
        let run = locked(&self.runs).get(&channel).cloned();
        if let Some(run) = run {
            run.asks_for_room(text);
        }
        self.then(Came::Nothing)
    }

    /// LeafPeek is about to end: each plugin has `PATIENCE` seconds to save. How long that is, is the page's worker's to keep.
    pub fn goodbye(&self) {
        self.all().iter().for_each(|run| run.ask_to_end());
    }

    /// The guard of this channel has answered since it was last asked. Called once a second at most.
    pub fn guard_answered(&self, channel: i64) {
        let run = locked(&self.runs).get(&channel).cloned();
        if let Some(run) = run {
            run.guard_answered();
        }
    }

    /// The browser does not seem to start the frame of this channel's plugin, or does so after all. The next view has it.
    pub fn unstarted(&self, channel: i64, is: bool) {
        let run = locked(&self.runs).get(&channel).cloned();
        if let Some(run) = run {
            locked(&run.state).unstarted = is;
        }
    }

    /// The plugin of this channel does not run any more.
    pub fn gone(&self, channel: i64, why: &Gone) -> Then {
        let run = locked(&self.runs).get(&channel).cloned();
        if let Some(run) = run {
            run.gone(why);
        }
        self.then(Came::Nothing)
    }

    /// What follows from a drawing that is in no view yet, or from an end.
    ///
    /// One that answers a click brings the view in any case, also when a late one has already done so. Else the player would see what the click did only at the next step, a second later while the game stands still. A
    /// plugin cannot make more of these than there were clicks.
    fn then(&self, came: Came) -> Then {
        self.forget_the_ended();
        let mut view = locked(&self.view);
        let begins = view.waits == Waits::No && (came == Came::AfterAClick || came == Came::Drawing && view.may_come_again);
        if begins {
            *view = View { waits: Waits::ForTheLate, may_come_again: false };
        }
        if view.waits != Waits::No && !self.all().iter().any(|run| run.is_waited_for(view.waits)) {
            Then::View
        } else if begins || !locked(&self.to_do).is_empty() {
            Then::News
        } else {
            Then::Nothing
        }
    }

    fn forget_the_ended(&self) {
        locked(&self.runs).retain(|_, run| run.running());
    }
}

impl Starts for ShutIn {
    fn shuts_in(&self, _: &Manifest) -> bool {
        true
    }

    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        let manifest = start.manifest;
        let source = self.source(manifest).ok_or("the page has no such file")?;
        let mut asks = Object::new();
        let file = match source {
            Source::OfThePage(number) => ("file", number.into()),
            Source::Kept(path) => {
                asks.set("size", self.held.about(&path).map_err(|error| files::said(&error, &path))?.size as i64);
                ("kept", Json::from(path.to_string_lossy().into_owned()))
            }
        };
        let hello = start.hello();
        let channel = {
            let mut last = locked(&self.last);
            *last += 1;
            *last
        };
        let list = |names: Vec<&str>| names.into_iter().map(Json::from).collect::<Json>();
        let reads = manifest.names.as_ref().map_or_else(|| "all".into(), |names| list(names.iter().map(String::as_str).collect()));
        let settings = declarations(&manifest.settings.0, manifest.settings.1, &manifest.name, false).0;
        let local = settings.iter().filter(|setting| setting.local).map(|setting| setting.name.as_str()).collect();
        let mut its = Object::new().with("events", list(manifest.events.iter().map(String::as_str).collect())).with("reads", reads).with("localSettings", list(local));
        if manifest.keeps_a_database() {
            its.set("database", true);
        }
        let tables = manifest.package.iter().flat_map(|package| &package.tables).map(String::as_str).collect();
        let mut own_files = own_files::Folder::new(self.held.clone(), start.data_folder.to_path_buf(), self.room.clone());
        own_files.was_anew = start.was_anew;
        let room = if manifest.own && manifest.keeps_a_database() { own_files::ROOM_WITH_A_DATABASE } else { own_files::ROOM };
        let asks = asks
            .with("start", channel)
            .with(file.0, file.1)
            .with("name", manifest.name.as_str())
            .with("manifest", its)
            .with("tables", list(tables))
            .with("room", room as i64)
            .with("most", own_files.most() as i64);
        locked(&self.to_do).push(asks.into());
        (start.started)();
        let last_answer = (start.clock)();
        let run = Arc::new(Shut {
            channel,
            name: manifest.name.clone(),
            own: manifest.own,
            keeps_a_database: manifest.keeps_a_database(),
            files: own_files,
            lacks: Mutex::new(None),
            not_taken: Mutex::default(),
            wants_anew: Mutex::new(false),
            written: self.written.clone(),
            intake: Intake::new(manifest, start.on_collect, start.hide, start.core_log, start.clock.clone()),
            log: Mutex::new(start.log),
            room: Mutex::new(Room::new()),
            clock: start.clock,
            to_do: self.to_do.clone(),
            state: Mutex::new(State { behind: true, last_answer, ..State::default() }),
        });
        run.send(&hello);
        locked(&self.runs).insert(channel, run.clone());
        Ok(run)
    }

    /// Not while the last run of it still saves, nor before it is known whether this browser keeps plugins from files apart.
    fn ready(&self, manifest: &Manifest) -> bool {
        if self.is_kept(manifest) && self.loaded.apart().is_none() {
            return false;
        }
        !self.all().iter().any(|run| run.name == manifest.name && run.running())
    }

    fn end_at_once(&self, name: &str) {
        self.all().iter().filter(|run| !run.own && run.name == name).for_each(|run| run.finish("was ended: it was removed"));
        self.forget_the_ended();
    }

    fn gave_up(&self, folder: &Path) -> Option<GaveUp> {
        if self.all().iter().any(|run| run.files.path == folder && run.may_still_be_taken()) {
            return None;
        }
        let path = not_kept_of(folder);
        let bytes = if self.held.is_file(&path) { self.held.read(&path).ok()? } else { return None };
        let found = Json::parse_bytes(&bytes).ok()?;
        Some(GaveUp { file: found.get("file")?.text()?.to_owned(), since: found.get("since").and_then(Json::number) })
    }

    fn has_seen(&self, folder: &Path) {
        // The note that lies there now was shown to nobody (`gave_up`), as after a second click on the same notice
        if self.all().iter().any(|run| run.files.path == folder && run.may_still_be_taken()) {
            return;
        }
        let path = not_kept_of(folder);
        if self.held.is_file(&path) {
            let removed = self.held.remove(&path);
            debug_assert!(removed.is_ok(), "{removed:?}");
        }
        self.all().iter().filter(|run| run.files.path == folder).for_each(|run| run.notes_what_is_not_taken()); // what waits now is no part of what was seen
    }

    fn barred(&self, manifest: &Manifest) -> Option<String> {
        if !self.is_kept(manifest) {
            None
        } else if self.loaded.apart() == Some(false) {
            Some(NOT_APART.to_owned())
        } else {
            (!self.loaded.not_agreed(manifest).is_empty()).then(|| NOT_AGREED.to_owned())
        }
    }
}

impl Outside for ShutIn {
    fn runs(&self, manifest: &Manifest) -> bool {
        self.source(manifest).is_some()
    }

    fn stepped(&self) {
        let now = (self.clock)();
        self.all().iter().for_each(|run| run.end_if_due(now));
        self.forget_the_ended();
        let waits = if self.all().iter().any(|run| run.is_waited_for(Waits::ForTheStep)) { Waits::ForTheStep } else { Waits::No };
        *locked(&self.view) = View { waits, may_come_again: true };
    }

    fn waits(&self) -> bool {
        locked(&self.view).waits != Waits::No
    }

    fn shown(&self) {
        locked(&self.view).waits = Waits::No;
        self.all().iter().for_each(|run| run.is_shown());
    }

    fn to_do(&self) -> Option<Json> {
        let list = std::mem::take(&mut *locked(&self.to_do));
        (!list.is_empty()).then_some(Json::List(list))
    }
}

/// What a message to a plugin brings back.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Brings {
    /// Nothing, or only that it is ready.
    Nothing,
    Drawing,
    /// A drawing too. It answers a state, of which one alone may be on its way.
    AfterState,
}

#[derive(Default)]
struct State {
    /// It has said that it runs. Before that nothing else of it is taken.
    ready: bool,
    /// Whether it was ever sent a state. Before the first the kit draws nothing.
    knows_a_state: bool,
    /// What it was sent and has not shown to have taken, the oldest first.
    sent: VecDeque<Brings>,
    /// The newest state, which waits until the last was answered. For a plugin that asked for every picture, the newest look.
    state: Option<Arc<Vec<u8>>>,
    /// For such a plugin alone: what is shown since that look, which waits behind it.
    showing: Option<Arc<Vec<u8>>>,
    /// Its newest drawing, not looked into yet, with a line's end.
    newest: Option<Vec<u8>>,
    /// Looking into one took long since the last step.
    heavy: bool,
    /// A drawing came since the last view.
    drew: bool,
    /// How it ended, once it has, in words and in kind.
    over: Option<String>,
    end: End,
    /// Its own words for why it did not start.
    why: Option<String>,
    /// When it last sent anything, or was started. For one that is silent, when its guard last answered.
    last_answer: f64,
    /// Answers of its guard in a row while it owed one itself.
    left_out: u32,
    /// The last refusal of a drawing that it was told of.
    told_refusal: String,
    never_began: Option<String>,
    /// The browser does not seem to start its frame.
    unstarted: bool,
    /// It was told goodbye, and has until then.
    ends_at: Option<f64>,
    /// That time is over.
    forced: bool,
    /// The last view was made without it, or it has only just been started: no view waits for it before it has caught up.
    behind: bool,
    /// The last view waited for it and was made without it. Its drawing may come in the one view more.
    late: bool,
    /// When the state was sent that it has not drawn for yet.
    asked_at: Option<f64>,
    takes: Takes,
    /// What has to wait for its end.
    afterwards: Vec<Box<dyn FnOnce() + Send>>,
}

/// How long a plugin takes from a state to its drawing. It is told anew after so many drawings, so that the number stands still between them and does not bring a view of its own.
const DRAWINGS: u32 = 10;

#[derive(Default)]
struct Takes {
    count: u32,
    seconds: f64,
    /// Milliseconds on average, over the last `DRAWINGS`.
    told: Option<u32>,
}

impl Takes {
    fn drew_after(&mut self, seconds: f64) {
        (self.count, self.seconds) = (self.count + 1, self.seconds + seconds.max(0.0));
        if self.count == DRAWINGS {
            let average = (self.seconds * 1000.0 / f64::from(DRAWINGS)).ceil();
            *self = Self { told: Some(average.clamp(1.0, 1e6) as u32), ..Self::default() };
        }
    }
}

impl State {
    fn owes(&self) -> bool {
        self.sent.iter().any(|one| *one != Brings::Nothing)
    }

    /// Whether something ought to come of it: a drawing, or its word that it has started.
    fn owes_an_answer(&self) -> bool {
        !self.ready || self.owes()
    }
}

/// The databases for whose last changes there was no room.
#[derive(Default)]
struct NotTaken {
    names: BTreeSet<String>,
    /// The one of them that the note beside the folder is about. None where there is no note, or an older one, of a loss that the player has not seen yet.
    noted: Option<String>,
}

/// One run of a plugin that is shut in.
struct Shut {
    channel: i64,
    name: String,
    /// It comes with LeafPeek.
    own: bool,
    keeps_a_database: bool,
    files: own_files::Folder,
    /// The last file for which there was no room, until there is.
    lacks: Mutex<Option<own_files::Lacks>>,
    /// For which databases' last changes there was no room. If the plugin ends before they are taken, they are lost.
    not_taken: Mutex<NotTaken>,
    /// It wants to be started anew, and has begun no hand-over since.
    wants_anew: Mutex<bool>,
    written: Written,
    intake: Intake,
    /// None once the run is silenced, and where there is no log.
    log: Mutex<Option<Arc<dyn PluginLog>>>,
    room: Mutex<Room>,
    clock: Clock,
    to_do: ToDo,
    state: Mutex<State>,
}

impl Shut {
    /// Whether a drawing of it came that belongs into a view.
    fn heard(&self, text: &[u8]) -> Came {
        let now = (self.clock)();
        let mut state = locked(&self.state);
        if state.over.is_some() {
            return Came::Nothing;
        }
        state.last_answer = now;
        if !state.ready {
            if text == READY.as_bytes() {
                (state.ready, state.left_out) = (true, 0);
                state.sent.pop_front(); // the hello
                if let Some(asked_at) = &mut state.asked_at {
                    *asked_at = now; // the state lay there while it started, and its drawing did not take that long
                }
            }
            return Came::Nothing;
        }
        if text == BYE.as_bytes() {
            drop(state);
            self.finish("stopped");
            return Came::Nothing;
        }
        if text.starts_with(LOG.as_bytes()) {
            drop(state);
            self.read_log(text);
            return Came::Nothing;
        }
        if state.ends_at.is_some() {
            return Came::Nothing; // nobody shows it any more
        }
        let mut line = text.to_vec();
        line.push(b'\n');
        line.truncate(LONGEST); // then it is refused as too long
        (state.newest, state.drew, state.left_out) = (Some(line), true, 0);
        let mut came = Came::Drawing;
        // A plugin takes its messages one after the other, so it has taken all up to the one that this answers. A drawing that nobody asked for counts as such an answer
        // too. The kit sends none, and a hostile plugin only harms what is shown of itself
        while let Some(taken) = state.sent.pop_front() {
            if taken != Brings::Nothing {
                if taken == Brings::Drawing {
                    came = Came::AfterAClick;
                } else if let Some(asked_at) = state.asked_at.take() {
                    state.takes.drew_after(now - asked_at);
                }
                break;
            }
        }
        self.pass_on(&mut state);
        state.behind &= state.owes();
        came
    }

    /// Whether it still runs. Then it has just given a sign of life.
    fn lives(&self) -> bool {
        let mut state = locked(&self.state);
        if state.over.is_none() {
            state.last_answer = (self.clock)();
        }
        state.over.is_none()
    }

    fn wants_of_its_files(&self, text: &[u8], bytes: &[u8]) {
        if self.lives() {
            self.answers(self.files.does(text, bytes));
        }
    }

    fn asks_for_room(&self, text: &[u8]) {
        if !self.lives() {
            return;
        }
        match self.files.asked(text) {
            Some(refused) => self.answers(refused),
            None => locked(&self.to_do).push(Object::new().with("hand_over", self.channel).into()),
        }
    }

    fn answers(&self, came: own_files::Came) {
        let own_files::Came { told, read, lacks, settled, gave_up, wants_anew } = came;
        if let Some(wants) = wants_anew {
            *locked(&self.wants_anew) = wants;
        }
        if let Some(gave_up) = gave_up {
            locked(&self.lacks).take_if(|lacked| lacked.name == gave_up.file);
            self.was_not_kept(&gave_up);
        }
        if let Some(lacks) = lacks.as_ref().filter(|lacks| lacks.is_made) {
            locked(&self.not_taken).names.insert(lacks.name.clone());
            self.notes_what_is_not_taken();
        } else if let Some(name) = &settled {
            self.is_taken_after_all(name);
        }
        if lacks.is_some() {
            *locked(&self.lacks) = lacks;
        } else if settled.is_some() {
            locked(&self.lacks).take_if(|lacked| Some(&lacked.name) == settled.as_ref()); // the plugin says with each hand-over what it still has no room for
        }
        let mut answer = Object::new().with("answers", self.channel).with("text", told.written()).with("most", self.files.most() as i64);
        if let Some((path, size)) = read {
            answer.set("read", path.to_string_lossy().into_owned());
            answer.set("size", size as i64);
        }
        locked(&self.to_do).push(answer.into());
    }

    /// Whether the note is about changes that the plugin still has, so that they can be taken yet.
    fn may_still_be_taken(&self) -> bool {
        locked(&self.not_taken).noted.is_some()
    }

    /// There was no room for the last changes of a database. The note of it is written at once, and not only at the plugin's end: when the tab is closed, the browser is killed or LeafPeek breaks, nobody is there
    /// to write one. For as long as the plugin runs no display is told of it (`ShutIn::gave_up`). It is written once, however often the same changes are refused.
    fn notes_what_is_not_taken(&self) {
        let mut not_taken = locked(&self.not_taken);
        if not_taken.noted.is_none()
            && let Some(name) = not_taken.names.first().cloned()
            && self.writes_note(&self.files.without_the_last(&name))
        {
            not_taken.noted = Some(name);
        }
    }

    /// The last changes of this database are there now. So nothing of them is lost, and the note of them goes.
    fn is_taken_after_all(&self, name: &str) {
        {
            let mut not_taken = locked(&self.not_taken);
            not_taken.names.remove(name);
            if not_taken.noted.take_if(|noted| *noted == name).is_none() {
                return;
            }
            let removed = self.files.files.remove(&not_kept_of(&self.files.path));
            debug_assert!(removed.is_ok(), "{removed:?}");
        }
        self.notes_what_is_not_taken(); // of another one
    }

    /// Whether it wrote one. The first stays, since it reaches back the furthest.
    fn writes_note(&self, gave_up: &GaveUp) -> bool {
        let path = not_kept_of(&self.files.path);
        let is_new = !self.files.files.is_file(&path);
        if is_new {
            let text = Json::from(Object::new().with("file", gave_up.file.as_str()).with("since", gave_up.since)).written();
            let above = path.parent().map_or(Ok(()), |folder| self.files.files.make_folders(folder));
            let written = above.and_then(|()| self.files.files.write(&path, text.as_bytes()));
            debug_assert!(written.is_ok(), "{written:?}"); // it lies in memory, where only a folder of this name could be in the way
        }
        is_new
    }

    /// There was no room for what came into its database lately, and nobody has it any more. The note of it is for the player from now on, who so learns of it after the plugin's end and after LeafPeek's.
    fn was_not_kept(&self, gave_up: &GaveUp) {
        {
            let mut not_taken = locked(&self.not_taken);
            not_taken.names.remove(&gave_up.file);
            not_taken.noted = None;
        }
        self.writes_note(gave_up);
        let log = locked(&self.log).clone();
        if let Some(log) = log {
            let after = gave_up.since.map_or_else(|| "What came in".to_owned(), |since| format!("What came in after {}", (self.written)(since)));
            log.line(&format!("LeafPeek: There was no room for {}. {after} was not kept.", gave_up.file), false, false);
        }
    }

    /// Its guard lives. When the plugin itself still owes an answer, that counts against it. A state that it takes and never draws for is such an answer too: the next state waits for that, so the plugin
    /// would show old numbers for ever though it lives.
    fn guard_answered(&self) {
        let mut state = locked(&self.state);
        let counts = state.over.is_none() && state.ends_at.is_none() && state.owes_an_answer();
        state.left_out = if counts { state.left_out + 1 } else { 0 };
    }

    fn ends_as(&self, end: End) {
        let mut state = locked(&self.state);
        if state.over.is_none() {
            state.end = end;
        }
    }

    fn gone(&self, why: &Gone) {
        match why {
            Gone::CouldNotStart(why, log) => {
                log.iter().map(Cow::as_ref).chain([*why]).for_each(|line| self.line(line));
                self.ends_as(End::DidNotStart);
                locked(&self.state).why = Some(one_line(why).chars().take(WHY_SHOWN).collect());
                self.over("could not start");
            }
            Gone::NotLoaded(why) => {
                locked(&self.state).never_began = Some(one_line(why));
                self.over("was not loaded");
            }
            Gone::Ended(why) => {
                self.ends_as(End::Sent);
                self.over(&format!("was ended: {}", one_line(why)));
            }
            Gone::Silent(seconds) => {
                self.ends_as(End::Silent);
                locked(&self.state).last_answer = (self.clock)() - seconds;
                self.over("is silent: neither it nor its guard answers, and a new guard does");
            }
        }
    }

    /// A message with a line for its log, as far as there is room.
    fn read_log(&self, text: &[u8]) {
        if !locked(&self.room).takes(text.len()) {
            return;
        }
        let start = (self.clock)();
        if text.len() > LONGEST_SAID {
            self.line("(a line that was too long)");
        } else if let Some(line) = Json::parse_bytes(text).ok().as_ref().and_then(|said| said.get("line")).and_then(Json::mended_text) {
            self.line(&line);
        }
        locked(&self.room).work += (self.clock)() - start;
    }

    /// Says in its log how many lines were left out since this was last said.
    fn tell_left_out(&self) {
        let count = std::mem::take(&mut locked(&self.room).left_out);
        let log = locked(&self.log).clone();
        if let Some(log) = log.filter(|_| count > 0) {
            let lines = if count == 1 { "line was" } else { "lines were" };
            log.line(&format!("LeafPeek: {count} more {lines} left out: it wrote more at once than is read"), false, false);
        }
    }

    /// One line of its log, in its own words.
    fn line(&self, text: &str) {
        let end = text.char_indices().nth(LINE).map_or(text.len(), |(at, _)| at);
        let log = locked(&self.log).clone();
        if let Some(log) = log {
            log.line(&format!("| {}", one_line(text.get(..end).unwrap_or(text))), true, end < text.len());
        }
    }

    fn post(&self, text: String) {
        locked(&self.to_do).push(Object::new().with("to", self.channel).with("text", text).into());
    }

    fn push(&self, state: &mut State, text: String, brings: Brings) {
        state.sent.push_back(brings);
        self.post(text);
    }

    /// Sends the state that waits, unless one is on its way.
    fn pass_on(&self, state: &mut State) {
        if state.ends_at.is_some() || state.sent.contains(&Brings::AfterState) {
            return;
        }
        if let Some(line) = state.state.take().or_else(|| state.showing.take()) {
            (state.knows_a_state, state.asked_at) = (true, Some((self.clock)()));
            self.push(state, String::from_utf8_lossy(&line).trim_end().to_owned(), Brings::AfterState);
        }
    }

    /// The host sends it a state, which replaces one that waits.
    fn new_state(&self, change: impl FnOnce(&mut State)) {
        let mut state = locked(&self.state);
        if state.over.is_none() {
            change(&mut state);
            self.pass_on(&mut state);
        }
    }

    fn is_waited_for(&self, waits: Waits) -> bool {
        let state = locked(&self.state);
        let counts = match waits {
            Waits::No => false,
            Waits::ForTheStep => !state.behind,
            Waits::ForTheLate => state.late && !state.drew,
        };
        counts && state.ready && state.over.is_none() && state.ends_at.is_none() && state.owes()
    }

    /// The view is made now: with its newest drawing, as far as its share of the time allows, and else with the one before.
    fn is_shown(&self) {
        let newest = {
            let mut state = locked(&self.state);
            let owes = state.owes();
            state.late = owes && !state.behind;
            state.behind = owes;
            state.drew = false;
            if self.intake.has_room() && !state.heavy { state.newest.take() } else { None }
        };
        let start = (self.clock)();
        if let Some(line) = newest {
            self.intake.read_line(&line);
        }
        self.intake.check_once(false);
        let took_long = (self.clock)() - start > HEAVY;
        locked(&self.state).heavy |= took_long;
        self.tell_refusal();
    }

    /// Why its drawing was refused, for whoever writes the plugin: the kit puts it into the browser's console. Once for the same words, so that a plugin whose every drawing is refused gets it once and not with each.
    fn tell_refusal(&self) {
        let why = self.intake.refused();
        let is_new = !why.is_empty() && std::mem::replace(&mut locked(&self.state).told_refusal, why.clone()) != why;
        if is_new {
            self.send(&send::refused(&why));
        }
    }

    fn end_if_due(&self, now: f64) {
        {
            let mut state = locked(&self.state);
            if state.over.is_some() || state.ends_at.is_none_or(|until| now < until) {
                return;
            }
            state.forced = true;
        }
        self.finish("was ended");
    }

    /// Ends it, and has the page take it away.
    fn finish(&self, how: &str) {
        if locked(&self.state).over.is_none() {
            locked(&self.to_do).push(Object::new().with("end", self.channel).into());
        }
        self.over(how);
    }

    /// Every end comes through here, and only the first counts. What waited for it is done now, with nothing locked.
    fn over(&self, how: &str) {
        self.tell_left_out(); // before the host's own words on the end
        self.files.let_go();
        let not_taken = std::mem::take(&mut *locked(&self.not_taken)).names;
        for name in not_taken {
            self.was_not_kept(&self.files.without_the_last(&name));
        }
        let afterwards = {
            let mut state = locked(&self.state);
            state.over.get_or_insert_with(|| how.to_owned());
            (state.state, state.showing, state.newest) = (None, None, None);
            std::mem::take(&mut state.afterwards)
        };
        afterwards.into_iter().for_each(|work| work());
    }
}

impl Run for Shut {
    fn intake(&self) -> &Intake {
        &self.intake
    }

    fn running(&self) -> bool {
        locked(&self.state).over.is_none()
    }

    fn never_began(&self) -> Option<String> {
        locked(&self.state).never_began.clone()
    }

    fn has_begun(&self) -> bool {
        locked(&self.state).ready
    }

    fn seems_unstarted(&self) -> bool {
        let state = locked(&self.state);
        state.over.is_none() && state.unstarted
    }

    /// One that has ended does not hang: how it ended says more, such as who can be to blame.
    fn stuck(&self) -> bool {
        let state = locked(&self.state);
        let may = if self.keeps_a_database && !state.ready { OPENS_WITHIN } else { HANGS_AFTER };
        state.over.is_none() && state.left_out >= may
    }

    fn not_in_time(&self) -> bool {
        self.keeps_a_database && !locked(&self.state).ready
    }

    fn end_of_it(&self) -> End {
        locked(&self.state).end
    }

    fn last_answer(&self) -> Option<f64> {
        Some(locked(&self.state).last_answer)
    }

    fn why_not_started(&self) -> Option<String> {
        locked(&self.state).why.clone()
    }

    fn no_room(&self) -> bool {
        locked(&self.lacks).is_some()
    }

    fn no_room_for_records(&self) -> bool {
        locked(&self.lacks).as_ref().is_some_and(own_files::Lacks::is_of_a_database)
    }

    fn wants_anew(&self) -> bool {
        *locked(&self.wants_anew) && !self.files.was_anew && self.has_begun()
    }

    fn takes(&self) -> Option<u32> {
        locked(&self.state).takes.told
    }

    fn waiting(&self) -> usize {
        locked(&self.state).sent.len()
    }

    fn send(&self, message: &Json) {
        let mut state = locked(&self.state);
        if state.over.is_some() || state.ends_at.is_some() {
            return;
        }
        let draws = matches!(message.get("type").and_then(Json::text), Some("click" | "input" | "page" | "handed"));
        let brings = if draws && state.knows_a_state { Brings::Drawing } else { Brings::Nothing };
        self.push(&mut state, message.written(), brings);
    }

    fn send_state(&self, line: &Arc<Vec<u8>>) {
        self.new_state(|state| state.state = Some(line.clone()));
    }

    fn send_look(&self, look: &Arc<Vec<u8>>, showing: Option<&Arc<Vec<u8>>>) {
        self.new_state(|state| (state.state, state.showing) = (Some(look.clone()), showing.cloned()));
    }

    fn send_showing(&self, line: &Arc<Vec<u8>>) {
        self.new_state(|state| state.showing = Some(line.clone()));
    }

    fn stepped(&self, now: f64) {
        self.intake.stepped(now);
        locked(&self.lacks).take_if(|lacked| self.files.has_room_now(lacked));
        locked(&self.state).heavy = false;
        let renewed = locked(&self.room).stepped(now); // nothing is locked while the log is written
        if renewed {
            self.tell_left_out();
        }
    }

    fn silence(&self) {
        *locked(&self.log) = None;
    }

    /// Always: what it wrote before its end came before that.
    fn output_ended(&self, _longest: f64) -> bool {
        true
    }

    fn how_it_ended(&self) -> String {
        locked(&self.state).over.clone().unwrap_or_else(|| "still running".to_owned())
    }

    /// Its goodbye. It ends once it has said "bye", or when its time is over, whichever comes first.
    fn ask_to_end(&self) {
        self.send(&send::goodbye());
        let mut state = locked(&self.state);
        state.ends_at.get_or_insert_with(|| (self.clock)() + PATIENCE);
        (state.state, state.showing) = (None, None);
    }

    /// At once, since nothing can wait here. What may wait for its end asks `aside`.
    fn end(&self, _until: f64) -> bool {
        // One that was told goodbye and is still there had its time: the page's worker waited for it
        let forced = {
            let state = locked(&self.state);
            state.forced || state.over.is_none() && state.ends_at.is_some()
        };
        self.finish("was ended");
        forced
    }

    /// Once a plugin was told goodbye, what is to be done after its end waits for that. Else it is done at once.
    fn aside(&self, work: Box<dyn FnOnce() + Send>, _name: String) -> Option<JoinHandle<()>> {
        {
            let mut state = locked(&self.state);
            if state.over.is_none() && state.ends_at.is_some() {
                state.afterwards.push(work);
                return None;
            }
        }
        work();
        None
    }
}

#[cfg(test)]
mod tests;
