//! A made computer for the real `leafpeek run`: its game, its clocks, its files and its programs, and a director that says when each part goes on.
//!
//! The director stands in the capture. Whenever the engine asks for a picture, the director first lets the host and the program's own loop make a whole step
//! at a time that it chose, and waits until every plugin has handled it. So two runs of the same looks step at the same made times, however busy the
//! computer is, and all that they tell can be compared byte for byte. Nobody else's clock moves meanwhile.

use std::backtrace::Backtrace;
use std::cell::Cell;
use std::collections::{BTreeMap, VecDeque};
use std::fs::File;
use std::io::{self, BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{RecvTimeoutError, Sender, channel};
use std::sync::{Arc, Condvar, Mutex, MutexGuard};
use std::time::{Duration, Instant};

use commands::around::{Around, Print};
use commands::ports::Own;
use commands::program;
use files::{About, Disk, Files, Hold, Open};
use host::held::Shelf;
use market::proof::folder;
use picture::Pixels;
use plugin::{Plugin, Runner};
use system::web::{Answer, Web};
use system::{
    CaptureFailure, CaptureReason, Child, CommandLine, Frame, FrameSource, GameWindow, Peeked, Permissions, Platform, Processes, Program, Rect, Size, StopRequests, System,
    WindowFinder,
};
use telling::logs::Moment;
use types::Json;

use super::common::asked;
use super::scenes::{HEIGHT, Scene, WIDTH};

/// A safety net: nothing here takes nearly so long.
const PATIENCE: Duration = Duration::from_secs(60);
/// Seconds from one look to the next, while the channels before play are shown, and after a look that found no window.
const LOOKS: f64 = 0.2;
const HURRIED: f64 = 0.125;
const SEARCH: f64 = 2.0;
/// Seconds that a look waits for a picture that does not come.
const GRAB: f64 = 1.0;
/// After a picture that came too late so many looks have none behind them.
const ALONE: usize = 4;
/// So many pictures may wait for the disk.
const WAITING: usize = 40;
/// The made time of day at which the made clock is 0.
const DAY: f64 = 1.8e9;
/// The plugin of somebody else that only writes down what it is told.
pub const RECORDER: &str = "recorder";
pub const DEBUGGER: &str = "debugger";
pub const DEVELOPMENT: &str = "development";
/// The file of the reports, which names their folders.
const EVENTS: &str = "tasks/events.jsonl";
/// So many plugins run in development mode, without Party Quester, which would need Node. Without that mode there is one fewer.
const ALL: usize = 5;

/// What the capture gives when it is asked for a picture.
#[allow(clippy::large_enum_variant)] // there are a few hundred of them
#[derive(Debug, Clone, PartialEq)]
pub enum What {
    Shows(Scene),
    /// The picture is of another size.
    OtherSize,
    /// The last picture once more.
    Same,
    /// No picture in time.
    Late,
    Fails,
    Minimized,
    /// The game's window is not there.
    Gone,
    /// Asking for the window is an error.
    Error,
    /// LeafPeek breaks off while it takes the picture. Only between two looks, after which there is none between any more.
    Breaks,
}

#[derive(Debug, Clone)]
pub struct Look {
    pub what: What,
    /// What the pictures up to the next look show.
    pub between: What,
    /// The look comes so many seconds after its time, as when the computer slept.
    pub late: f64,
    /// What a display sends once the look was read.
    pub sends: &'static [&'static str],
}

/// How many pictures lie between two looks at a pace, how long each takes and how long reading it lasts.
#[derive(Debug, Clone, Copy)]
pub struct Pace {
    pub setting: &'static str,
    pub between: usize,
    apart: f64,
    taking: f64,
    reading: f64,
}

pub const ALONE_5: Pace = Pace { setting: "5", between: 0, apart: 0.1, taking: 0.003, reading: 0.04 };
pub const AUTO: Pace = Pace { setting: "auto", between: 1, apart: 0.1, taking: 0.003, reading: 0.04 };
pub const TWENTY: Pace = Pace { setting: "20", between: 3, apart: 0.05, taking: 0.003, reading: 0.015 };
pub const NO_LIMIT: Pace = Pace { setting: "-1", between: 5, apart: 0.03, taking: 0.003, reading: 0.012 };

/// One asking, with its time.
#[derive(Debug, Clone)]
struct Ask {
    at: f64,
    /// When there is an answer.
    answered: f64,
    what: What,
    /// The number of the look, or None for a picture between two looks.
    look: Option<usize>,
    sends: &'static [&'static str],
}

/// All that will be asked for, in its order. The looks and their times are the same at every pace.
fn asks(looks: &[Look], pace: Pace) -> Vec<Ask> {
    let (mut asks, mut at, mut alone, mut broke) = (Vec::new(), 1000.0, 0, false);
    for (number, look) in looks.iter().enumerate() {
        at += look.late;
        let waited = if look.what == What::Late { GRAB } else { 0.0 };
        asks.push(Ask { at, answered: at + waited, what: look.what.clone(), look: Some(number), sends: look.sends });
        at += waited;
        let wait = match &look.what {
            What::Shows(scene) if scene.channels.is_some() => HURRIED,
            What::Gone => SEARCH,
            _ => LOOKS,
        };
        if matches!(look.what, What::Shows(_)) && wait == LOOKS && !broke {
            if alone > 0 {
                alone -= 1;
            } else {
                // Two wrong ones in a row, which are the same where the story has it twice, then the right one, and the two again
                let next = looks.get(number + 1).map_or(&look.between, |next| &next.between);
                let turns = [&look.between, next, &look.what, &look.between, next];
                for (one, what) in turns.into_iter().take(pace.between).enumerate() {
                    let place = at + pace.apart * (one + 1) as f64;
                    asks.push(Ask { at: place, answered: place, what: what.clone(), look: None, sends: &[] });
                    alone = if *what == What::Late { ALONE } else { 0 };
                    broke = *what == What::Breaks;
                    if matches!(what, What::Late | What::Fails | What::OtherSize | What::Breaks) {
                        break;
                    }
                }
            }
        }
        at += wait;
    }
    asks
}

/// What a plugin was told, or answered, after so many looks.
pub type Told = Vec<(usize, String)>;

/// Everything that a run left behind.
#[derive(Default)]
pub struct Left {
    /// By the plugin's name: what it was told, and what it sent.
    pub told: BTreeMap<String, Told>,
    pub sent: BTreeMap<String, Told>,
    /// What the Debugger was shown between two looks, with the time of the picture.
    pub showings: Vec<(f64, Json)>,
    /// So many states each plugin was given, also the same one again.
    pub stepped: BTreeMap<String, usize>,
    /// The files after each look, but for the logs and the recordings, which are written aside.
    pub files: Vec<BTreeMap<String, u64>>,
    /// All files at the end.
    pub all: BTreeMap<String, Vec<u8>>,
    /// What a display was given after each step: the made time and the view.
    pub views: Vec<(f64, Json)>,
    /// So many pictures between two looks were given, and so many were shown.
    pub given: usize,
    pub shown: usize,
    /// The times of the looks, and of the pictures between that were read.
    pub looks: Vec<f64>,
    /// So many of them had a picture.
    pub pictures: usize,
    pub read: Vec<f64>,
    /// The time of each asking, and when there was an answer.
    pub answers: Vec<(f64, f64)>,
    /// How often the host was woken once more before a look. Each can be a step besides: whether it is depends on how quick the computer is.
    pub woken: usize,
    /// The whole steps that the director asked for, and how long the run lasted.
    pub asked: usize,
    pub lasted: f64,
}

/// What the host's thread is about to begin, while it waits at the closed gate.
#[derive(Clone, Copy, PartialEq)]
enum Begins {
    Step,
    /// To pass on what a new picture shows.
    Show,
}

impl Begins {
    /// By who asks for the time. None in the middle of a step, which is never held up: it could take a newer state with an older time.
    ///
    /// Finding the names takes long, so the depth of the stack in the middle of a step is remembered: it is always deeper there than where a step begins.
    fn asked() -> Option<Self> {
        thread_local!(static WITHIN: Cell<usize> = const { Cell::new(0) });
        let here = 0_u8;
        let depth = std::ptr::from_ref(&here).addr();
        if depth <= WITHIN.get() {
            return None;
        }
        let asks = Backtrace::force_capture().to_string();
        // "  12: one_step", or with the whole path before the last name
        let names: Vec<&str> = asks.lines().filter_map(|line| line.split_once(": ")).map(|(_, name)| name.trim().rsplit("::").next().unwrap_or_default()).collect();
        let has = |name: &str| names.contains(&name);
        assert!(has("steps"), "this build does not say who asks for the time:\n{asks}");
        if has("report") || has("step") {
            WITHIN.set(depth);
            return None;
        }
        Some(if has("one_step") { Self::Step } else { Self::Show })
    }
}

struct Inner {
    /// The next one to be asked for.
    next: usize,
    /// What the engine's next questions for the time are answered with, in seconds after the last asking. Then it is the time of the next one.
    clock: VecDeque<f64>,
    /// The time for everybody but the engine.
    now: f64,
    open: bool,
    /// The host's thread waits for the gate.
    host_waits: Option<Begins>,
    /// So often the program's loop came to its pause, and whether it may go on.
    pauses: usize,
    loop_goes: bool,
    /// The first of the two whole steps after a look is done.
    stepped: bool,
    looks: usize,
    /// What the last picture showed, and whether it lay between two looks and is to be shown.
    given: Option<Scene>,
    showing: bool,
    port: u16,
    over: bool,
    closed: bool,
    failed: Option<String>,
    /// By the plugin's name: how many states or showings it has handled, and the time of the last.
    handled: BTreeMap<String, (usize, f64)>,
    left: Left,
}

pub struct Director {
    asks: Vec<Ask>,
    pace: Pace,
    folder: Folder,
    /// Everything is recorded.
    records: bool,
    /// So many of them run.
    plugins: usize,
    inner: Mutex<Inner>,
    changed: Condvar,
    asked: &'static AtomicBool,
    begun: Instant,
    /// Nothing is sent. That the other end hears of no sender any more says that nobody holds the director.
    _goes: Sender<()>,
}

thread_local! {
    /// The next question for the time is a log's, which asks for the time of day just before.
    static LOGS: Cell<bool> = const { Cell::new(false) };
}

fn on_thread(name: &str) -> bool {
    std::thread::current().name() == Some(name)
}

fn hash(data: &[u8]) -> u64 {
    data.iter().fold(0xcbf2_9ce4_8422_2325, |hash, one| (hash ^ u64::from(*one)).wrapping_mul(0x0100_0000_01b3))
}

impl Director {
    fn held(&self) -> MutexGuard<'_, Inner> {
        self.inner.lock().unwrap()
    }

    /// Waits until this holds. Never for ever: a run that does not go on fails.
    fn until<'a>(&'a self, held: MutexGuard<'a, Inner>, what: &str, mut holds: impl FnMut(&Inner) -> bool) -> MutexGuard<'a, Inner> {
        let (mut held, waited) = self.changed.wait_timeout_while(held, PATIENCE, |inner| !inner.over && !holds(inner)).unwrap();
        if waited.timed_out() {
            let why = format!("{what} (after {} looks, at {}): {:?}", held.looks, held.now, held.handled);
            held.failed.get_or_insert(why);
            self.end(&mut held);
        }
        held
    }

    /// Lets everybody go on, and asks the program to stop.
    fn end(&self, held: &mut Inner) {
        (held.over, held.open) = (true, true);
        self.asked.store(true, Ordering::SeqCst);
        self.changed.notify_all();
    }

    fn change(&self, change: impl FnOnce(&mut Inner)) {
        change(&mut self.held());
        self.changed.notify_all();
    }

    fn time(&self) -> f64 {
        let logs = LOGS.with(|logs| logs.replace(false));
        let mut held = self.held();
        if logs || held.over {
            return held.now;
        }
        if on_thread("leafpeek engine") {
            let last = held.next.checked_sub(1).map_or(0.0, |last| self.asks[last].at);
            let coming = self.asks.get(held.next).map_or(last + LOOKS, |ask| ask.at);
            return held.clock.pop_front().map_or(coming, |after| last + after);
        }
        if on_thread("leafpeek host") && !held.open {
            drop(held);
            let begins = Begins::asked();
            held = self.held();
            if begins.is_some() {
                held.host_waits = begins;
                self.changed.notify_all();
                held = self.until(held, "the gate stays closed", |inner| inner.open);
                held.host_waits = None;
            }
        }
        held.now
    }

    fn day(&self) -> Moment {
        LOGS.with(|logs| logs.set(true));
        Moment { seconds: DAY + self.held().now, offset: 60 }
    }

    /// A question to the program's page, as a display asks it.
    fn page(&self, request: &str, body: &str) -> String {
        let port = self.held().port;
        let (head, body) = asked(port, request, body);
        assert!(head.starts_with("HTTP/1.0 20"), "{request}: {head}\n{body}");
        body
    }

    fn wakes_the_host(&self) {
        self.page("POST /send", r#"{"type": "text_size", "size": 1.0}"#);
    }

    /// The host and the program's loop make a whole step at this time, and every plugin has handled it. `look`: a look comes next, so nothing of the host's step
    /// may be left.
    fn steps_at(&self, now: f64, look: bool) {
        let held = self.held();
        let held = self.until(held, "the program's loop does not begin", |inner| inner.pauses > 0 && inner.port > 0);
        if held.over {
            return;
        }
        let ready = held.host_waits == Some(Begins::Step);
        drop(held);
        self.change(|inner| (inner.now, inner.open) = (now, true));
        if !ready {
            self.wakes_the_host();
        }
        let held = self.held();
        let mut held = self.until(held, "a plugin was not stepped", |inner| inner.handled.len() == self.plugins && inner.handled.values().all(|(_, time)| *time == now));
        held.left.asked += 1;
        held.open = held.over;
        if look {
            drop(held);
            self.change(|inner| inner.left.woken += 1);
            self.wakes_the_host(); // it comes to the closed gate, so nothing of the step is left
            held = self.until(self.held(), "the host does not come back", |inner| inner.host_waits.is_some());
        }
        let pauses = held.pauses;
        held.loop_goes = true;
        self.changed.notify_all();
        drop(self.until(held, "the program's loop does not come back", |inner| inner.pauses > pauses));
        let view = Json::parse(&self.folder.hidden(&self.page("GET /view", ""))).unwrap();
        self.held().left.views.push((now, view));
    }

    /// The host passes on what a picture between two looks shows, and nothing else.
    fn shows(&self) {
        let before = self.held().handled.get(DEBUGGER).map_or(0, |(count, _)| *count);
        self.change(|inner| inner.open = true);
        let held = self.held();
        let mut held = self.until(held, "a picture between two looks is not shown", |inner| inner.handled[DEBUGGER].0 > before);
        held.left.shown += 1;
        held.open = held.over;
    }

    /// Before each asking: everybody else goes on with what is there now.
    fn between_two(&self) {
        let (looks, stepped, shows) = {
            let mut held = self.held();
            (held.looks, held.stepped, std::mem::take(&mut held.showing))
        };
        if shows {
            self.shows();
        }
        let coming = self.held().next;
        let Some(look) = self.asks[..coming].iter().rev().find(|ask| ask.look.is_some()) else {
            // The plugins start. A second step follows, by which each has drawn what it got to know from the answers to what it sent at its start
            self.steps_at(self.asks[0].at - 1.0, false);
            self.steps_at(self.asks[0].at - 0.5, true);
            return;
        };
        // After the last look everybody goes on as after any other
        let (next, is_look) = self.asks.get(coming).map_or((look.answered + LOOKS, true), |ask| (ask.at, ask.look.is_some()));
        if !stepped {
            let there = |message: &&&str| self.plugins == ALL || !message.contains(DEVELOPMENT);
            look.sends.iter().filter(there).for_each(|message| _ = self.page("POST /send", message));
            self.steps_at(look.answered + 0.002, is_look);
            self.held().stepped = true;
        }
        if is_look {
            let long = next - look.answered > 0.5;
            self.steps_at(look.answered + 0.1, !long);
            if long {
                self.steps_at(next - 0.01, true); // what is there just before the look that comes so late
            }
            self.keep_files(looks);
        }
    }

    /// Waits for the recording. The runs go much faster than the made time, and only so many pictures may wait for the disk.
    fn lets_write(&self) {
        if !self.records {
            return;
        }
        let written = || {
            let recordings = std::fs::read_dir(self.folder.0.join("recordings")).into_iter().flatten();
            recordings.map(|one| std::fs::read_dir(one.unwrap().path().join("frames")).map_or(0, Iterator::count)).sum::<usize>()
        };
        let (begun, given) = (Instant::now(), self.held().left.pictures);
        while written() + WAITING < given {
            assert!(begun.elapsed() < PATIENCE, "the recording is not written");
            std::thread::yield_now();
        }
    }

    /// Waits until the plugin has heard the answer to each report that it asked for, and has been told of the tasks as often as it is to be: once for its own question and once after
    /// each answer. Both come from threads of their own, and are to come at the same step in every run.
    fn lets_report(&self) {
        let sent =
            |inner: &Inner, kind: &str| inner.left.sent.get(DEVELOPMENT).map_or(0, |sent| sent.iter().filter(|(_, line)| line.contains(&format!("\"kind\": \"{kind}\""))).count());
        let told = |inner: &Inner| inner.left.told.get(DEVELOPMENT).map_or(0, |told| told.iter().filter(|(_, line)| line.contains("\"type\": \"tasks\"")).count());
        let answer = |line: &str| line.contains("\"type\": \"collected\"") && line.contains("\"kind\": \"report\"");
        let answered = |inner: &Inner| inner.left.told.get(DEVELOPMENT).map_or(0, |told| told.iter().filter(|(_, line)| answer(line)).count());
        let held = self.held();
        let (wanted, questions) = (sent(&held, "report"), sent(&held, "tasks"));
        drop(self.until(held, "a report is not answered", |inner| answered(inner) >= wanted && told(inner) >= questions + wanted));
    }

    fn keep_files(&self, looks: usize) {
        self.lets_write();
        self.lets_report();
        let aside = ["logs", "recordings", "debug", "samples"];
        let files = self
            .found(|path| !aside.contains(&path))
            .into_iter()
            .map(|(path, data)| if path == EVENTS { (path, hash(self.folder.hidden(&String::from_utf8(data).unwrap()).as_bytes())) } else { (path, hash(&data)) })
            .collect();
        let mut held = self.held();
        assert_eq!(held.left.files.len() + 1, looks);
        held.left.files.push(files);
    }

    /// Each file with what it holds, but for the line of the settings with the pace, by which the runs differ.
    fn found(&self, wanted: impl Fn(&str) -> bool) -> BTreeMap<String, Vec<u8>> {
        let mut found = self.folder.files(|path| !path.ends_with(".lock") && !path.ends_with("-journal") && wanted(path));
        let settings = found.get_mut("settings/core.yaml").unwrap();
        let text = String::from_utf8(std::mem::take(settings)).unwrap();
        *settings = text.lines().filter(|line| !line.starts_with("pictures_per_second:")).collect::<Vec<_>>().join("\n").into_bytes();
        found
    }

    /// The next asking: None at the end, once the program was asked to stop and has closed the capture.
    fn asked(&self, look: bool) -> Option<Ask> {
        self.between_two();
        let mut held = self.held();
        let Some(ask) = self.asks.get(held.next).filter(|_| !held.over) else {
            self.end(&mut held);
            drop(self.changed.wait_timeout_while(held, PATIENCE, |inner| !inner.closed).unwrap());
            return None;
        };
        if ask.look.is_some() != look {
            let wrong = format!("asking {} should be {:?}, at {}", held.next, ask.look, ask.at);
            held.failed.get_or_insert(wrong);
            self.end(&mut held);
            return None;
        }
        held.next += 1;
        let (waited, read) = (ask.answered - ask.at, self.pace.taking + self.pace.reading);
        held.clock = match (&ask.what, look) {
            // When it was there, when it was read, and the same before the next one is waited for
            (What::Shows(_), true) => vec![self.pace.taking, read, read],
            (_, true) => vec![waited],
            // One like the picture before is not read; `peek` adds the time that reading another takes
            (What::Shows(_) | What::Same, false) => vec![self.pace.taking],
            (_, false) => Vec::new(),
        }
        .into();
        if look {
            (held.looks, held.stepped) = (held.looks + 1, false);
        } else {
            held.left.given += 1;
        }
        Some(ask.clone())
    }
}

fn frame(scene: &Scene, at: f64) -> Frame {
    let pixels: Pixels = (*scene.pixels()).clone();
    Frame::new(pixels, at, window(WIDTH, HEIGHT)).unwrap()
}

fn window(width: usize, height: usize) -> GameWindow {
    let screen = Rect { x: 0.0, y: 0.0, width: width as f64, height: height as f64 };
    let drawing = Size { width: width as u32, height: height as u32 };
    GameWindow { id: 7, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing, frame: None }
}

/// The game, as the capture sees it. The window is asked for before each look, and there the look begins.
struct Game(Arc<Director>, Mutex<Option<Ask>>);

impl Game {
    fn looks(&self) -> io::Result<Option<GameWindow>> {
        let ask = self.0.asked(true);
        let found = match ask.as_ref().map(|ask| &ask.what) {
            None | Some(What::Gone) => Ok(None),
            Some(What::Error) => Err(io::Error::other("a made error")),
            Some(_) => Ok(Some(window(WIDTH, HEIGHT))),
        };
        *self.1.lock().unwrap() = ask;
        found
    }
}

impl WindowFinder for Game {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        self.looks()
    }

    fn refresh(&self, _: &GameWindow) -> io::Result<Option<GameWindow>> {
        self.looks()
    }
}

impl FrameSource for Game {
    fn grab(&self, _: &GameWindow, _: Duration) -> Result<Frame, CaptureFailure> {
        let ask = self.1.lock().unwrap().take();
        match ask.as_ref().map(|ask| (&ask.what, ask.at)) {
            Some((What::Shows(scene), at)) => {
                self.0.change(|inner| {
                    inner.given = Some(scene.clone());
                    inner.left.pictures += 1;
                });
                Ok(frame(scene, at))
            }
            Some((What::Minimized, _)) => Err(CaptureFailure::new(CaptureReason::Minimized, "made")),
            Some((What::Late, _)) => Err(CaptureFailure::new(CaptureReason::TimedOut, "made")),
            _ => Err(CaptureFailure::new(CaptureReason::Failed, "made")),
        }
    }

    fn peek(&self, _: &GameWindow, _: Instant) -> Peeked {
        let Some(ask) = self.0.asked(false) else { return Peeked::Failed };
        match &ask.what {
            What::Shows(scene) => {
                self.0.change(|inner| {
                    // One like the picture before is not read again
                    if inner.given.replace(scene.clone()).as_ref() != Some(scene) {
                        inner.showing = true;
                        inner.clock.push_back(self.0.pace.taking + self.0.pace.reading);
                        inner.left.read.push(ask.at);
                    }
                });
                Peeked::Picture(frame(scene, ask.at))
            }
            What::OtherSize => {
                let pixels = Pixels::by_rows(720, 1280, |_, row| row.fill([90; 3]));
                Peeked::Picture(Frame::new(pixels, ask.at, window(1280, 720)).unwrap())
            }
            What::Same => Peeked::Same,
            What::Late => Peeked::TooLate,
            What::Breaks => panic!("a made fault"),
            _ => Peeked::Failed,
        }
    }

    fn close(&self) {
        self.0.change(|inner| inner.closed = true);
    }
}

struct Allowed;

impl Permissions for Allowed {
    fn missing(&self) -> Option<String> {
        None
    }
}

struct Nobody;

impl Web for Nobody {
    fn get(&self, _: &str) -> Result<Answer, String> {
        Err("no web site is asked in a test".to_owned())
    }
}

impl StopRequests for Nobody {
    fn handle(&self, _: &'static AtomicBool) -> io::Result<()> {
        Ok(())
    }

    fn ignore(&self) -> io::Result<()> {
        Ok(())
    }
}

/// Where the run's own folder is.
struct Folder(PathBuf);

impl Folder {
    fn of(made: &folder::Folder) -> Self {
        Self(made.path().canonicalize().unwrap())
    }

    /// The text with the folder's name made alike for all runs, as it is written plainly and in JSON.
    fn hidden(&self, text: &str) -> String {
        let path = self.0.to_string_lossy();
        text.replace(&path.replace('\\', "\\\\"), "FOLDER").replace(&*path, "FOLDER")
    }

    /// Every file below it that is wanted, by its path with `/` between the names.
    fn files(&self, wanted: impl Fn(&str) -> bool) -> BTreeMap<String, Vec<u8>> {
        let (mut found, mut folders) = (BTreeMap::new(), vec![self.0.clone()]);
        while let Some(folder) = folders.pop() {
            for one in std::fs::read_dir(folder).unwrap() {
                let path = one.unwrap().path();
                let names: Vec<_> = path.strip_prefix(&self.0).unwrap().iter().map(|name| name.to_string_lossy()).collect();
                let name = names.join("/");
                if !wanted(&name) {
                    continue;
                }
                if path.is_dir() {
                    folders.push(path);
                } else {
                    found.insert(name, std::fs::read(path).unwrap());
                }
            }
        }
        found
    }
}

/// The disk. Whoever writes a file asked for the time of day for it, and not for a log.
#[derive(Debug)]
struct Kept;

macro_rules! as_the_disk {
    ($(fn $name:ident($($argument:ident: $kind:ty),*) -> $gives:ty;)*) => {
        $(fn $name(&self, $($argument: $kind),*) -> $gives {
            LOGS.with(|logs| logs.set(false));
            Disk.$name($($argument),*)
        })*
    };
}

impl Files for Kept {
    as_the_disk! {
        fn read(path: &Path) -> io::Result<Vec<u8>>;
        fn write(path: &Path, data: &[u8]) -> io::Result<()>;
        fn write_new_private(path: &Path, data: &[u8]) -> io::Result<()>;
        fn append(path: &Path, data: &[u8]) -> io::Result<()>;
        fn open(path: &Path, anew: bool) -> io::Result<Box<dyn Open>>;
        fn append_line(path: &Path, line: &[u8]) -> io::Result<()>;
        fn replace(from: &Path, to: &Path) -> io::Result<()>;
        fn move_new(from: &Path, to: &Path) -> io::Result<()>;
        fn remove(path: &Path) -> io::Result<()>;
        fn make_folders(path: &Path) -> io::Result<()>;
        fn make_folder(path: &Path) -> io::Result<()>;
        fn remove_folder(path: &Path) -> io::Result<()>;
        fn remove_all(path: &Path) -> io::Result<()>;
        fn list(path: &Path) -> io::Result<Vec<PathBuf>>;
        fn sync(path: &Path) -> io::Result<()>;
        fn about(path: &Path) -> io::Result<About>;
        fn link(from: &Path, to: &Path) -> io::Result<()>;
        fn hold(path: &Path, new: bool) -> io::Result<Hold>;
    }
}

/// Runs each plugin on a thread of this test, behind pipes as a program has them, and writes down every line that goes in and comes out.
struct Plugins(Arc<Director>);

struct Running {
    pipes: [Mutex<Option<File>>; 3],
    ended: Arc<(Mutex<bool>, Condvar)>,
}

#[cfg(unix)]
fn pipe() -> io::Result<(File, File)> {
    let (from, to) = io::pipe()?;
    Ok((std::os::fd::OwnedFd::from(from).into(), std::os::fd::OwnedFd::from(to).into()))
}

#[cfg(windows)]
fn pipe() -> io::Result<(File, File)> {
    let (from, to) = io::pipe()?;
    Ok((std::os::windows::io::OwnedHandle::from(from).into(), std::os::windows::io::OwnedHandle::from(to).into()))
}

impl Child for Running {
    fn id(&self) -> u32 {
        1
    }

    fn take_input(&self) -> Option<File> {
        self.pipes[0].lock().unwrap().take()
    }

    fn take_output(&self) -> Option<File> {
        self.pipes[1].lock().unwrap().take()
    }

    fn take_errors(&self) -> Option<File> {
        self.pipes[2].lock().unwrap().take()
    }

    fn returncode(&self) -> Option<i32> {
        (!self.running()).then_some(0)
    }

    fn running(&self) -> bool {
        !*self.ended.0.lock().unwrap()
    }

    fn wait(&self, timeout: Duration) -> io::Result<Option<i32>> {
        let ended = self.ended.0.lock().unwrap();
        let (ended, _) = self.ended.1.wait_timeout_while(ended, timeout, |ended| !*ended).unwrap();
        Ok(ended.then_some(0))
    }

    fn end_all(&self) -> io::Result<bool> {
        Ok(true)
    }

    fn ask_to_stop(&self) -> io::Result<()> {
        Ok(())
    }
}

impl Processes for Plugins {
    fn start(&self, program: Program) -> io::Result<Box<dyn Child>> {
        let CommandLine::Words(words) = &program.command else { return Err(io::ErrorKind::Unsupported.into()) };
        let own = words.get(1).is_some_and(|word| word == "plugin");
        let name = if own { words[2].to_string_lossy().into_owned() } else { RECORDER.to_owned() };
        let ((input, to), (from, output), (told, errors)) = (pipe()?, pipe()?, pipe()?);
        let ended = Arc::new((Mutex::new(false), Condvar::new()));
        let (director, ends) = (self.0.clone(), ended.clone());
        std::thread::Builder::new().name(format!("made {name}")).spawn(move || {
            speak(&name, &director, input, output, errors);
            *ends.0.lock().unwrap() = true;
            ends.1.notify_all();
        })?;
        Ok(Box::new(Running { pipes: [Mutex::new(Some(to)), Mutex::new(Some(from)), Mutex::new(Some(told))], ended }))
    }
}

/// Is the plugin of this name until its goodbye.
fn speak(name: &str, director: &Arc<Director>, input: File, output: File, errors: File) {
    let (send, written) = channel::<String>();
    // On a thread of its own, so that a host which does not read yet holds nobody up
    let writes = std::thread::spawn(move || {
        let mut output = output;
        written.iter().take_while(|line| output.write_all(line.as_bytes()).is_ok()).for_each(drop);
    });
    let time = Rc::new(Cell::new(0.0));
    let day = time.clone();
    match name {
        "debugger" => serve(debugger::Debugger::default(), name, director, input, &send, errors, &time),
        "market_analyzer" => serve(market::analyzer::Analyzer::new(Rc::new(move || DAY + day.get())), name, director, input, &send, errors, &time),
        "progression_tracker" => {
            let shared = director.clone();
            let date = Arc::new(move || Moment { seconds: DAY + shared.held().now, offset: 60 }.iso());
            serve(tracker::Progression::new(tracker::Outside { date, web_page: false }), name, director, input, &send, errors, &time);
        }
        DEVELOPMENT => serve(development::Development::new(1), name, director, input, &send, errors, &time),
        _ => hear(name, director, input, |_, _| Vec::new(), &send),
    }
    drop(send);
    _ = writes.join();
}

/// The time that the plugin's own clocks show: that of the last state.
struct Time(Arc<Mutex<f64>>);

fn serve(plugin: impl Plugin, name: &str, director: &Arc<Director>, input: File, send: &Sender<String>, mut errors: File, day: &Rc<Cell<f64>>) {
    let time = Time(Arc::new(Mutex::new(0.0)));
    let (steady, clock) = (time.0.clone(), time.0.clone());
    let within = plugin::Around {
        steady: Box::new(move || *steady.lock().unwrap()),
        clock: Box::new(move || DAY + *clock.lock().unwrap()),
        files: Arc::new(Kept),
        log: Box::new(move |line| _ = writeln!(errors, "{line}")),
    };
    let mut runner = Runner::new(plugin, within);
    let answers = |message: &Json, now: Option<f64>| {
        if let Some(now) = now {
            *time.0.lock().unwrap() = now;
            day.set(now);
        }
        runner.receive(message).unwrap()
    };
    hear(name, director, input, answers, send);
    runner.finish();
}

/// Writes down each line, and hands it on.
fn hear(name: &str, director: &Director, input: File, mut answers: impl FnMut(&Json, Option<f64>) -> Vec<Json>, send: &Sender<String>) {
    for line in BufReader::new(input).lines() {
        let line = line.unwrap();
        let message = Json::parse(&line).unwrap();
        let kind = message.get("type").and_then(Json::text).unwrap_or_default().to_owned();
        let now = message.get("time").and_then(Json::number).filter(|_| kind == "state" || kind == "now");
        let answered = answers(&message, now);
        let sent: Vec<String> = answered.iter().map(Json::written).collect();
        let line = director.folder.hidden(&line);
        // What the Debugger is shown of a picture between two looks differs by its very purpose. What it is told of a look must not, nor what it says then
        let showing = message.get("look").and_then(Json::truth) == Some(false);
        let picture = message.get("picture_time").and_then(Json::number);
        director.change(|inner| {
            let looks = inner.looks;
            if showing {
                inner.left.showings.extend(picture.map(|picture| (picture, message)));
            } else {
                // The host steps by the computer's own clock too, so the same line can come again, as often as it happens. Of those only the first counts: a plugin
                // that gives its data before it draws gives newer ones for the second.
                let told = inner.left.told.entry(name.to_owned()).or_default();
                let sent = inner.left.sent.entry(name.to_owned()).or_default();
                let answers = answered.iter().map(|one| (looks, but_for_shapes(name, one)));
                if looks == 0 {
                    // While the plugins start the host steps until the last is there, and a plugin that is there already can get an answer between two such
                    // steps. So each line counts once, wherever it stands
                    let line = (looks, line);
                    if !told.contains(&line) {
                        told.push(line);
                    }
                    for answer in answers {
                        if !sent.contains(&answer) {
                            sent.push(answer);
                        }
                    }
                } else if told.last().is_none_or(|(_, last)| *last != line) {
                    told.push((looks, line));
                    sent.extend(answers);
                }
            }
            if let Some(now) = now {
                *inner.left.stepped.entry(name.to_owned()).or_default() += 1;
                let handled = inner.handled.entry(name.to_owned()).or_default();
                *handled = (handled.0 + 1, now);
            }
        });
        for line in sent {
            _ = send.send(line + "\n");
        }
        if kind == "goodbye" {
            return;
        }
    }
}

/// What a plugin sent. Without the Debugger's shapes: it may lay over a look what a picture between read less than a second ago and the look did not.
fn but_for_shapes(name: &str, sent: &Json) -> String {
    match sent.object() {
        Some(sent) if name == DEBUGGER => {
            let mut sent = sent.clone();
            sent.remove("shapes");
            Json::Object(sent).written()
        }
        _ => sent.written(),
    }
}

const SOMEBODY_ELSES: &str = "title: Recorder
command: [python, main.py]
events: [level_up, died, death_updated, revived, stint_started, stint_ended, identity_check_started, identity_check_ended, game_window_found, game_window_lost, capture_paused, capture_resumed, problem, new_item, whereabouts_changed, exp_progress, exp_received, item_not_in_table, mesos_gained, item_gained]
reads: all
";

/// Runs `leafpeek run` with these words over these looks at this pace, and gives what it left. A first word `DEVELOPMENT` is development mode.
pub fn run(looks: &[Look], pace: Pace, words: &[&str]) -> Left {
    let (plugins, words) = words.strip_prefix(&[DEVELOPMENT]).map_or((ALL - 1, words), |words| (ALL, words));
    let made = folder::Folder::new("between").unwrap(); // removed at the end of this function, on this thread, where a failure fails the test
    let folder = Folder::of(&made);
    for (path, text) in [
        ("settings/core.yaml", format!("pictures_per_second: {}\nfont_set: windows\n", pace.setting)),
        ("settings/plugins/debugger.yaml", "started: true\n".to_owned()),
        ("plugins/recorder/plugin.yaml", SOMEBODY_ELSES.to_owned()),
        ("plugins/recorder/main.py", String::new()),
    ] {
        let path = folder.0.join(path);
        std::fs::create_dir_all(path.parent().unwrap()).unwrap();
        std::fs::write(path, text).unwrap();
    }
    let asked: &'static AtomicBool = Box::leak(Box::new(AtomicBool::new(false)));
    let inner = Inner {
        next: 0,
        clock: VecDeque::new(),
        now: 999.0,
        open: false,
        host_waits: None,
        pauses: 0,
        loop_goes: false,
        stepped: false,
        looks: 0,
        given: None,
        showing: false,
        port: 0,
        over: false,
        closed: false,
        failed: None,
        handled: BTreeMap::new(),
        left: Left::default(),
    };
    let (goes, gone) = channel();
    let director = Arc::new(Director {
        asks: asks(looks, pace),
        pace,
        folder,
        records: words.contains(&"--record"),
        plugins,
        inner: Mutex::new(inner),
        changed: Condvar::new(),
        asked,
        begun: Instant::now(),
        _goes: goes,
    });
    let around = around(&director, director.folder.0.clone(), plugins == ALL, asked);
    let words: Vec<String> = ["run", "--port", "0"].iter().chain(words).map(|word| (*word).to_owned()).collect();
    let code = program::main(&words, 80, &around);
    let mut all = director.found(|_| true);
    for (_, log) in all.iter_mut().filter(|(path, _)| path.starts_with("logs/") || *path == EVENTS) {
        *log = director.folder.hidden(&String::from_utf8_lossy(log)).into_bytes();
    }
    let mut held = director.held();
    if let Some(why) = held.failed.take() {
        panic!("{}: {why}", pace.setting);
    }
    assert_eq!((code, held.next), (0, director.asks.len()), "{}", pace.setting);
    let mut left = std::mem::take(&mut held.left);
    left.looks = director.asks.iter().filter(|ask| ask.look.is_some()).map(|ask| ask.at).collect();
    left.answers = director.asks.iter().map(|ask| (ask.at, ask.answered)).collect();
    (left.all, left.lasted) = (all, director.begun.elapsed().as_secs_f64());
    drop(held);
    drop((around, director));
    // LeafPeek has ended, so nothing of it holds the clock, the capture or the disk that it was handed. A thread that is just ending may do so for a moment
    let after = gone.recv_timeout(PATIENCE);
    assert_eq!(after, Err(RecvTimeoutError::Disconnected), "{}: something of LeafPeek is still there after its end, in development mode: {}", pace.setting, plugins == ALL);
    left
}

fn around(director: &Arc<Director>, folder: PathBuf, develops: bool, asked: &'static AtomicBool) -> Around {
    /// A test's own prints never end it.
    static ENDS_UNHEARD: AtomicBool = AtomicBool::new(false);
    let [prints, clocks, days, names, pauses, games] = std::array::from_fn(|_| director.clone());
    let game = Arc::new(Game(games, Mutex::new(None)));
    Around {
        out: Print(Arc::new(move |text| {
            if let Some(port) = text.trim().strip_prefix("The plugins are at http://127.0.0.1:") {
                prints.change(|inner| inner.port = port.parse().unwrap());
            }
        })),
        errors: Print(Arc::new(|text| eprint!("{text}"))),
        home: "/home".into(),
        leafpeek: folder,
        shelf: Shelf::plain(Arc::new(Kept), Arc::new(move || names.day().in_a_name())),
        clock: Arc::new(move || clocks.time()),
        ends_unheard: &ENDS_UNHEARD,
        hear_breaks: |_| (),
        pause: Arc::new(move |_| {
            let mut held = pauses.held();
            held.pauses += 1;
            pauses.changed.notify_all();
            pauses.until(held, "the program's loop is not stepped", |inner| inner.loop_goes).loop_goes = false;
        }),
        sleep: Arc::new(|_| std::thread::yield_now()),
        now: Arc::new(move || days.day()),
        ahead: Arc::new(|_| Some(3600)),
        input: Box::new(|| Box::new(io::empty())),
        messages: Box::new(|| Box::new(io::sink())),
        system: System::Mac,
        platform: Box::new(move || {
            Ok(Platform { windows: game.clone(), frames: game.clone(), permissions: Arc::new(Allowed), overlay: || Err("no window opens in a test".to_owned()) })
        }),
        details: "a test".to_owned(),
        processes: Arc::new(Plugins(director.clone())),
        opener: None,
        ports: Arc::new(Own),
        web: Arc::new(Nobody),
        program: concat!(env!("CARGO_MANIFEST_DIR"), "/made/leafpeek").into(), // in this copy of the repository, or there is no development mode
        environment: if develops { vec![("LEAFPEEK_DEVELOPMENT".into(), "1".into())] } else { Vec::new() },
        stops: Arc::new(Nobody),
        alone: false,
        asked,
    }
}
