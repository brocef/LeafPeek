//! Where an engine's pictures come from: the running game, a recording, or a program that hands them over. Follows `leafpeek/engine/inputs.py`.

use std::collections::{BTreeMap, VecDeque};
use std::sync::{Arc, Condvar, Mutex, PoisonError};
use std::time::Duration;

use picture::Pixels;
use reader::analysis::Parts;
use system::{Clock, Platform, Rect, Size, System};

use crate::observation::{CaptureReason, GameWindow, Look, Observation, Picture};
use crate::png_files::{LARGEST, handed_over};
use crate::subscriptions::locked;

/// Pictures per second, unless the player chose.
pub const RATE: f64 = 4.0;
/// The same, where a page in a browser takes the pictures and reads them there.
pub const BROWSER_RATE: f64 = 2.0;
/// At least so many while "Select a world/channel" is shown: a double click can leave its ring in sight for less than a quarter of a second.
pub const CHANNEL_RATE: f64 = 8.0;
/// Seconds between searches for the game's window.
const SEARCH: f64 = 2.0;
/// Pictures that were handed over and may wait.
pub const MOST_WAITING: usize = 4;
/// Seconds without a picture that was handed over.
const LOST: f64 = 3.0;
/// How long the system may take for a picture.
const GRAB: Duration = Duration::from_secs(1);
/// Seconds for which a picture is waited for before asking again whether to stop.
const ONE_WAIT: f64 = 0.1;

/// Whether something is to stop. Whoever waits is woken when it is set.
#[derive(Default)]
pub struct Stopped {
    set: Mutex<bool>,
    changed: Condvar,
    pause: Option<Pause>,
}

/// Waits so many seconds.
pub type Pause = Arc<dyn Fn(f64) + Send + Sync>;

impl Stopped {
    /// One that waits by calling `pause`, for a clock that only moves when somebody waits. It is not woken when it is set.
    pub fn pausing(pause: Pause) -> Self {
        Self { pause: Some(pause), ..Self::default() }
    }

    pub fn set(&self) {
        *locked(&self.set) = true;
        self.changed.notify_all();
    }

    pub fn is_set(&self) -> bool {
        *locked(&self.set)
    }

    /// Waits so many seconds, or until it is set. Whether it is.
    pub fn wait(&self, seconds: f64) -> bool {
        if let Some(pause) = self.pause.as_ref().filter(|_| seconds > 0.0) {
            pause(seconds);
            return self.is_set();
        }
        let set = locked(&self.set);
        if *set || seconds <= 0.0 {
            return *set; // without asking for the time, which a browser's WebAssembly does not have
        }
        *self.changed.wait_timeout_while(set, Duration::from_secs_f64(seconds), |set| !*set).unwrap_or_else(PoisonError::into_inner).0
    }
}

/// The system the sharing browser runs on, from what the page tells ("Google Chrome 159 on Win32"); None for any other system, or a text that is
/// missing or cut.
pub fn system_of(browser: Option<&str>) -> Option<System> {
    let (_, named) = browser?.rsplit_once(" on ")?;
    if named.starts_with("Win") {
        return Some(System::Windows);
    }
    named.starts_with("Mac").then_some(System::Mac)
}

/// Where pictures come from. All of it may be called from any thread; `next` from one alone.
pub trait FrameInput: Send + Sync {
    /// The computer the pictures come from, or None when this input cannot tell. The engine reads them with that computer's letters.
    fn pictures_from(&self) -> Option<System> {
        None
    }

    /// How many pictures a second this input takes itself while the player chose nothing, or None when something else sets the pace.
    fn usual_rate(&self) -> Option<f64> {
        None
    }

    /// The most pictures a second from now on, but for `hurry`. Nothing, for an input whose pace is not its own.
    fn set_rate(&self, _rate: f64) {}

    /// At least so many pictures a second for a while, or None when that is over. It never slows an input down.
    fn hurry(&self, _rate: Option<f64>) {}

    /// Called once, before the first observation. The error explains what is missing.
    fn open(&self) -> Result<(), String> {
        Ok(())
    }

    /// The time now on the clock of its observations' times, so that a picture's age can be told.
    fn now(&self) -> f64;

    /// The next observation, or None at the end. Waits with `stopped`, so that stopping the engine ends the wait. The error is of this one look; the
    /// next can succeed.
    fn next(&self, stopped: &Stopped) -> Result<Option<Observation>, String>;

    fn close(&self) {}
}

/// The game running on this computer.
pub struct LocalCapture {
    platform: Platform,
    clock: Clock,
    usual_rate: Option<f64>,
    pace: Mutex<Pace>,
}

struct Pace {
    /// Seconds between two pictures.
    interval: f64,
    /// The longest wait for now; None for no other than the player's.
    hurried: Option<f64>,
    window: Option<GameWindow>,
    /// When the last picture was asked for, and how long from then until the next one, unless it is hurried.
    looked: Option<(f64, f64)>,
}

impl LocalCapture {
    /// `rate`: pictures a second, for a program that decides this itself; without it, `RATE` until `set_rate`.
    pub fn new(platform: Platform, rate: Option<f64>, clock: Clock) -> Self {
        let pace = Pace { interval: 1.0 / rate.unwrap_or(RATE), hurried: None, window: None, looked: None };
        Self { platform, clock, usual_rate: rate.is_none().then_some(RATE), pace: Mutex::new(pace) }
    }
}

impl FrameInput for LocalCapture {
    fn pictures_from(&self) -> Option<System> {
        Some(System::HERE).filter(|system| *system != System::Other)
    }

    fn usual_rate(&self) -> Option<f64> {
        self.usual_rate
    }

    /// Holds from the next picture on, so a slower pace before it can delay it by at most that pace's own wait.
    fn set_rate(&self, rate: f64) {
        locked(&self.pace).interval = 1.0 / rate;
    }

    /// Holds for the very next picture, as its end does. The search for a window that is gone is never hurried.
    fn hurry(&self, rate: Option<f64>) {
        locked(&self.pace).hurried = rate.map(|rate| 1.0 / rate);
    }

    fn open(&self) -> Result<(), String> {
        self.platform.permissions.missing().map_or(Ok(()), Err)
    }

    fn now(&self) -> f64 {
        (self.clock)()
    }

    fn next(&self, stopped: &Stopped) -> Result<Option<Observation>, String> {
        let (looked, hurried, window) = {
            let pace = locked(&self.pace);
            (pace.looked, pace.hurried, pace.window.clone())
        };
        if let Some((looked, wait)) = looked {
            let wait = hurried.filter(|_| window.is_some()).map_or(wait, |hurried| wait.min(hurried));
            if stopped.wait((looked + wait - self.now()).max(0.0)) {
                return Ok(None);
            }
        }
        let started = self.now();
        let windows = &self.platform.windows;
        let window = window.map_or_else(|| windows.find_game_window(), |window| windows.refresh(&window)).map_err(|error| format!("OSError: {error}"))?;
        {
            let mut pace = locked(&self.pace);
            pace.window = window.clone();
            pace.looked = Some((started, if window.is_none() { SEARCH } else { pace.interval }));
        }
        let Some(window) = window else {
            return Ok(Some(Observation { time: started, look: Look::Nothing { reason: CaptureReason::WindowGone, window: None } }));
        };
        let look = match self.platform.frames.grab(&window, GRAB) {
            Ok(frame) => Look::Picture(Picture { window: frame.window().clone(), pixels: frame.pixels().clone(), again: false, parts: None, surface: None }),
            Err(failure) => Look::Nothing { reason: failure.reason, window: Some(window) },
        };
        Ok(Some(Observation { time: started, look }))
    }

    fn close(&self) {
        self.platform.frames.close();
    }
}

/// The observations of a recording, one after the other. The package that reads recordings gives them.
pub type Recorded = Box<dyn Iterator<Item = Result<Observation, String>> + Send>;

/// A recording: as fast as it can be read, or paced as it was recorded.
pub struct Replay {
    from: Option<System>,
    /// The clock to pace it by; None for as fast as it can be read.
    clock: Option<Clock>,
    going: Mutex<Going>,
}

struct Going {
    entries: Recorded,
    started: Option<f64>,
    /// The time of the last observation given: a recording's own clock goes no further than that.
    last: f64,
}

impl Replay {
    /// `from`: the computer the recording was made on.
    pub fn new(entries: Recorded, from: Option<System>, paced_by: Option<Clock>) -> Self {
        Self { from, clock: paced_by, going: Mutex::new(Going { entries, started: None, last: 0.0 }) }
    }
}

impl FrameInput for Replay {
    fn pictures_from(&self) -> Option<System> {
        self.from
    }

    fn now(&self) -> f64 {
        locked(&self.going).last
    }

    fn next(&self, stopped: &Stopped) -> Result<Option<Observation>, String> {
        let (seen, wait) = {
            let mut going = locked(&self.going);
            let Some(seen) = going.entries.next().transpose()? else { return Ok(None) };
            let wait = self.clock.as_ref().map(|clock| {
                let now = clock();
                (*going.started.get_or_insert(now - seen.time) + seen.time - now).max(0.0)
            });
            (seen, wait)
        };
        if wait.is_some_and(|wait| stopped.wait(wait)) {
            return Ok(None);
        }
        locked(&self.going).last = seen.time;
        Ok(Some(seen))
    }
}

/// A picture that a program hands over.
pub enum Given<'a> {
    Png(&'a [u8]),
    /// In blue, green and red.
    Pixels(Arc<Pixels>),
}

/// Pictures that a program hands over, for example from a browser that shares the player's screen. They must show the game's window and be lossless.
pub struct PushInput {
    clock: Clock,
    most_waiting: usize,
    pushed: Mutex<Pushed>,
    arrived: Condvar,
}

/// A picture that waits for the engine.
struct Waiting {
    at: f64,
    pixels: Arc<Pixels>,
    shown: u64,
    parts: Option<Arc<Parts>>,
    surface: Option<Arc<str>>,
}

/// What each picture shows is its own number, or for one sent again the number of the picture it repeats. A picture sent again is no new look only when
/// the engine took that very picture; one that replaced or overtook it before the engine read it is new to the engine.
#[derive(Default)]
struct Pushed {
    from: Option<System>,
    surface: Option<Arc<str>>,
    waiting: VecDeque<Waiting>,
    /// What the last picture that was unpacked shows; one that was refused changes nothing.
    shown: u64,
    /// By its number, what each newer one shows that is still being unpacked.
    unpacking: BTreeMap<u64, u64>,
    /// What the last picture the engine took shows.
    read: u64,
    /// The numbers of the last picture that arrived, and of the last one that was unpacked in time.
    arrived: u64,
    taken: u64,
    /// When the last one arrived, or its absence was told.
    last: Option<f64>,
    window: Option<GameWindow>,
}

impl PushInput {
    /// `most_waiting`: how many pictures may wait for the engine; with 1, an engine slower than the pictures always reads the newest.
    pub fn new(clock: Clock, most_waiting: usize, pictures_from: Option<System>) -> Self {
        let pushed = Pushed { from: pictures_from, ..Pushed::default() };
        Self { clock, most_waiting: most_waiting.max(1), pushed: Mutex::new(pushed), arrived: Condvar::new() }
    }

    /// It can be changed at any time: set it before the first picture from there is handed over.
    pub fn set_pictures_from(&self, computer: Option<System>) {
        locked(&self.pushed).from = computer;
    }

    /// What the browser shares now. The program sets it before it hands over the first picture of a share, and each picture keeps the one it came with.
    pub fn set_surface(&self, surface: Option<&str>) {
        locked(&self.pushed).surface = surface.map(Arc::from);
    }

    /// Takes a picture. When the engine is too slow, the oldest are dropped. `again`: it is the picture handed over last (one that was refused does not
    /// count), sent again because the game's window did not change. Gives the pixels it took, also when a newer picture overtook this one: handed over again
    /// with `again`, they need no second unpacking. The error says why it is refused.
    pub fn submit(&self, picture: Given, again: bool, parts: Option<Arc<Parts>>) -> Result<Arc<Pixels>, String> {
        let (number, shown, at, surface) = {
            let mut pushed = locked(&self.pushed);
            pushed.arrived += 1;
            let number = pushed.arrived;
            let last = pushed.unpacking.values().next_back().copied().unwrap_or(pushed.shown);
            let shown = if again && last > 0 { last } else { number };
            pushed.unpacking.insert(number, shown);
            (number, shown, (self.clock)(), pushed.surface.clone())
        };
        let pixels = match picture {
            Given::Png(data) => handed_over(data).map(Arc::new),
            Given::Pixels(pixels) => Ok(pixels),
        };
        let pixels = pixels.and_then(|pixels| match pixels.height() * pixels.width() {
            1..=LARGEST => Ok(pixels),
            _ => Err("this is not a picture that can be read".to_owned()),
        });
        let mut pushed = locked(&self.pushed);
        pushed.unpacking.remove(&number);
        let pixels = pixels?;
        if number < pushed.taken {
            return Ok(pixels); // a newer one was faster; an old one after it would look like a change back
        }
        (pushed.taken, pushed.shown) = (number, shown);
        pushed.unpacking.retain(|one, _| *one > number); // a repeat no longer means an older one
        if pushed.waiting.len() >= self.most_waiting {
            pushed.waiting.pop_front();
        }
        pushed.waiting.push_back(Waiting { at, pixels: pixels.clone(), shown, parts, surface });
        self.arrived.notify_one();
        Ok(pixels)
    }

    /// The next observation without waiting, or None when there is none now: for a program that has no thread to wait on.
    pub fn poll(&self) -> Option<Observation> {
        self.one(0.0)
    }

    /// The picture that waits, or the one that comes within `wait` seconds; else, once pictures stopped, that they did; else None.
    fn one(&self, wait: f64) -> Option<Observation> {
        let mut pushed = locked(&self.pushed);
        if pushed.waiting.is_empty() && wait > 0.0 {
            let wait = Duration::from_secs_f64(wait);
            pushed = self.arrived.wait_timeout_while(pushed, wait, |pushed| pushed.waiting.is_empty()).unwrap_or_else(PoisonError::into_inner).0;
        }
        let Some(Waiting { at, pixels, shown, parts, surface }) = pushed.waiting.pop_front() else {
            let now = (self.clock)();
            if now - *pushed.last.get_or_insert(now) < LOST {
                return None;
            }
            pushed.last = Some(now);
            return Some(Observation { time: now, look: Look::Nothing { reason: CaptureReason::StreamLost, window: None } });
        };
        pushed.last = Some(at);
        let size = Size { width: pixels.width() as u32, height: pixels.height() as u32 };
        let window = pushed.window.take().filter(|window| window.drawing == size).unwrap_or_else(|| window_of(size));
        pushed.window = Some(window.clone());
        let again = std::mem::replace(&mut pushed.read, shown) == shown;
        Some(Observation { time: at, look: Look::Picture(Picture { window, pixels, again, parts, surface }) })
    }
}

/// The window that stands for pictures of this size, of which nothing else is known.
fn window_of(size: Size) -> GameWindow {
    let screen = Rect { x: 0.0, y: 0.0, width: size.width.into(), height: size.height.into() };
    GameWindow { id: 0, owner: String::new(), title: String::new(), screen, drawing: size, frame: None }
}

impl FrameInput for PushInput {
    fn pictures_from(&self) -> Option<System> {
        locked(&self.pushed).from
    }

    fn now(&self) -> f64 {
        (self.clock)()
    }

    fn next(&self, stopped: &Stopped) -> Result<Option<Observation>, String> {
        while !stopped.is_set() {
            if let Some(seen) = self.one(ONE_WAIT) {
                return Ok(Some(seen));
            }
        }
        Ok(None)
    }
}
