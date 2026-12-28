//! Where an engine's pictures come from: the running game, a recording, or a program that hands them over. Follows `leafpeek/engine/inputs.py`.

use std::collections::{BTreeMap, VecDeque};
use std::sync::{Arc, Condvar, Mutex, PoisonError};
use std::time::{Duration, Instant};

use picture::Pixels;
use reader::analysis::Parts;
use system::{Clock, Frame, Peeked, Platform, Rect, Size, System};

use crate::now::Between;
use crate::observation::{CaptureReason, GameWindow, Look, Observation, Picture};
use crate::png_files::{LARGEST, handed_over};
use crate::schedule::{Schedule, between_looks};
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
        *self.changed.wait_timeout_while(set, Duration::try_from_secs_f64(seconds).unwrap_or(Duration::MAX), |set| !*set).unwrap_or_else(PoisonError::into_inner).0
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

    /// The most pictures a second from now on, but for `hurry`; below 0 for no limit. Nothing, for an input whose pace is not its own.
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

    /// The next picture between the last look and the one that `next` gives, or None when there is none any more before that. For showing alone, and asked
    /// for only by an engine that shows (`Options::showing`), after it has read the picture before. Waits with `stopped`, as `next` does. It changes nothing
    /// that `next` goes by, and what goes wrong in it is not told.
    fn between(&self, _stopped: &Stopped) -> Option<Between> {
        None
    }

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
    /// When the pictures between two looks are taken.
    schedule: Schedule,
    /// The last picture given, a look or one between, so that the same one is not read again. Kept only while there are pictures between.
    given: Option<Arc<Pixels>>,
}

impl LocalCapture {
    /// `rate`: pictures a second, for a program that decides this itself; without it, `RATE` until `set_rate`. All of them are looks, so there are never more
    /// than `schedule::LOOKS`: only `set_rate` brings pictures between.
    pub fn new(platform: Platform, rate: Option<f64>, clock: Clock) -> Self {
        let interval = between_looks(rate.unwrap_or(RATE));
        let pace = Pace { interval, hurried: None, window: None, looked: None, schedule: Schedule::default(), given: None };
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
        let mut pace = locked(&self.pace);
        pace.interval = between_looks(rate);
        pace.schedule.set_rate(rate);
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
            let mut pace = locked(&self.pace);
            pace.schedule.back(self.now());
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
            pace.schedule.end(); // until this look has given a picture
            pace.given = None;
        }
        let Some(window) = window else {
            return Ok(Some(Observation { time: started, look: Look::Nothing { reason: CaptureReason::WindowGone, window: None } }));
        };
        let look = match self.platform.frames.grab(&window, GRAB) {
            Ok(frame) => {
                let mut pace = locked(&self.pace);
                let due = pace.looked.map_or(started, |(looked, wait)| looked + wait);
                pace.schedule.looked(started, frame.time(), self.now(), due);
                pace.given = pace.schedule.has_between().then(|| frame.pixels().clone());
                Look::Picture(Picture { window: frame.window().clone(), pixels: frame.pixels().clone(), again: false, parts: None, surface: None })
            }
            Err(failure) => Look::Nothing { reason: failure.reason, window: Some(window) },
        };
        Ok(Some(Observation { time: started, look }))
    }

    fn between(&self, stopped: &Stopped) -> Option<Between> {
        loop {
            let now = self.now();
            let (window, given, at) = {
                let mut pace = locked(&self.pace);
                pace.schedule.back(now);
                if pace.hurried.is_some() {
                    return None; // looks come faster now, and take all the time there is
                }
                (pace.window.clone()?, pace.given.clone()?, pace.schedule.next(now)?)
            };
            if stopped.wait((at - now).max(0.0)) {
                return None;
            }
            let asked = self.now();
            let until = locked(&self.pace).schedule.ask(asked)?;
            let until = Instant::now() + Duration::try_from_secs_f64(until - asked).unwrap_or_default();
            // One of another size belongs to a window that changed: the next look finds out
            let same_size = |frame: &Frame| (frame.pixels().height(), frame.pixels().width()) == (given.height(), given.width());
            let peeked = self.platform.frames.peek(&window, until);
            if matches!(&peeked, Peeked::Same) || matches!(&peeked, Peeked::Picture(frame) if *frame.pixels() == given) {
                let now = self.now();
                locked(&self.pace).schedule.unchanged(now);
                continue; // the next one at its place, since the change may come at once
            }
            let frame = match peeked {
                Peeked::Picture(frame) if same_size(&frame) => frame,
                Peeked::TooLate => {
                    locked(&self.pace).schedule.too_late();
                    return None;
                }
                Peeked::Picture(_) | Peeked::Failed | Peeked::Same => {
                    locked(&self.pace).schedule.end();
                    return None;
                }
            };
            let now = self.now();
            let mut pace = locked(&self.pace);
            if !pace.schedule.came(frame.time(), now) {
                return None;
            }
            pace.given = Some(frame.pixels().clone());
            return Some(Between { time: asked, window: frame.window().clone(), pixels: frame.pixels().clone() });
        }
    }

    fn close(&self) {
        self.platform.frames.close();
    }
}

/// The observations of a recording, one after the other. The package that reads recordings gives them.
pub type Recorded = Box<dyn Iterator<Item = Result<Observation, String>> + Send>;

/// The longest that Python can wait, in seconds: what fits into 64 bits as billionths of a second.
const LONGEST: f64 = 9_223_372_036.0;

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
        if wait.is_some_and(|wait| wait > LONGEST) {
            return Err("OverflowError: timestamp out of range for C PyTime_t".to_owned()); // a time that a damaged recording has: Python's words for it
        }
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

/// A picture that is being unpacked.
struct Arriving {
    number: u64,
    shown: u64,
    at: f64,
    surface: Option<Arc<str>>,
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
        let arriving = self.arriving(again);
        let pixels = match picture {
            Given::Png(data) => handed_over(data).map(Arc::new),
            Given::Pixels(pixels) => Ok(pixels),
        };
        self.unpacked(arriving, pixels, parts)
    }

    /// The first half of `submit`: the picture gets its number, before it is unpacked.
    fn arriving(&self, again: bool) -> Arriving {
        let mut pushed = locked(&self.pushed);
        pushed.arrived += 1;
        let number = pushed.arrived;
        let last = pushed.unpacking.values().next_back().copied().unwrap_or(pushed.shown);
        let shown = if again && last > 0 { last } else { number };
        pushed.unpacking.insert(number, shown);
        Arriving { number, shown, at: (self.clock)(), surface: pushed.surface.clone() }
    }

    /// The second half of `submit`. Another picture may have come and gone since the first.
    fn unpacked(&self, arriving: Arriving, pixels: Result<Arc<Pixels>, String>, parts: Option<Arc<Parts>>) -> Result<Arc<Pixels>, String> {
        let Arriving { number, shown, at, surface } = arriving;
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

#[cfg(test)]
mod tests {
    use std::sync::atomic::{AtomicU64, Ordering};

    use super::*;

    /// A clock that stands where it is put.
    #[derive(Clone, Default)]
    struct Hands(Arc<AtomicU64>);

    impl Hands {
        fn put(&self, time: f64) {
            self.0.store(time.to_bits(), Ordering::SeqCst);
        }

        fn clock(&self) -> Clock {
            let hands = self.0.clone();
            Arc::new(move || f64::from_bits(hands.load(Ordering::SeqCst)))
        }
    }

    fn shade(shade: u8) -> Arc<Pixels> {
        Arc::new(Pixels::by_rows(20, 30, |_, row| row.fill([shade; 3])))
    }

    fn waiting(most: usize) -> PushInput {
        PushInput::new(Hands::default().clock(), most, None)
    }

    /// Hands a picture over that is unpacked at once.
    fn hand(frames: &PushInput, shown: u8, again: bool) -> Result<(), String> {
        frames.submit(Given::Pixels(shade(shown)), again, None).map(drop)
    }

    /// The shade of the picture that the engine reads next, and whether it is a repeat.
    fn read(frames: &PushInput) -> Option<(u8, bool)> {
        let seen = frames.poll()?;
        let picture = seen.picture()?;
        Some((picture.pixels.view().rows().flatten().next()?[0], picture.again))
    }

    fn shown(frames: &PushInput, one: u8, again: bool) -> Result<Option<(u8, bool)>, String> {
        hand(frames, one, again)?;
        Ok(read(frames))
    }

    #[test]
    fn the_oldest_goes_when_too_many_wait() -> Result<(), String> {
        let frames = waiting(MOST_WAITING);
        (1..7).try_for_each(|one| hand(&frames, one, false))?;
        assert_eq!([(); 5].map(|()| read(&frames)), [Some((3, false)), Some((4, false)), Some((5, false)), Some((6, false)), None]);
        let frames = waiting(1);
        assert_eq!(shown(&frames, 1, false)?, Some((1, false)));
        (2..5).try_for_each(|one| hand(&frames, one, false))?;
        assert_eq!([read(&frames), read(&frames)], [Some((4, false)), None]);
        Ok(())
    }

    #[test]
    fn a_repeat_is_new_when_the_engine_never_read_what_it_repeats() -> Result<(), String> {
        let frames = waiting(1);
        hand(&frames, 1, false)?;
        hand(&frames, 2, false)?;
        assert_eq!(shown(&frames, 2, true)?, Some((2, false))); // it took the place of the unread picture 2
        assert_eq!(shown(&frames, 2, true)?, Some((2, true)));
        assert_eq!(shown(&frames, 2, true)?, Some((2, true))); // a repeat of a repeat of what it read
        hand(&frames, 1, false)?;
        hand(&frames, 1, true)?;
        assert_eq!(shown(&frames, 2, true)?, Some((2, false)));
        Ok(())
    }

    #[test]
    fn a_refused_picture_is_not_what_a_repeat_means() -> Result<(), String> {
        let frames = waiting(MOST_WAITING);
        assert_eq!(shown(&frames, 1, false)?, Some((1, false)));
        let cut = [b"\x89PNG\r\n\x1a\n".as_slice(), &[0; 40]].concat();
        let large = [b"\x89PNG\r\n\x1a\n".as_slice(), &[0; 8], &4001_u32.to_be_bytes(), &4000_u32.to_be_bytes()].concat();
        for (wrong, why) in [(b"GIF89a".as_slice(), "PNG"), (&cut, "not a picture"), (&large, "4001 x 4000 is too large"), (b"", "PNG")] {
            assert!(frames.submit(Given::Png(wrong), false, None).is_err_and(|said| said.contains(why)));
            assert_eq!(shown(&frames, 1, true)?, Some((1, true)));
        }
        let empty = Pixels::new(0, 30, Vec::new()).map(Arc::new).ok_or("an empty picture can be made")?;
        assert!(frames.submit(Given::Pixels(empty), false, None).is_err());
        assert_eq!(shown(&frames, 1, true)?, Some((1, true)));
        Ok(())
    }

    #[test]
    fn a_repeat_that_overtakes_its_first_copy_is_new_however_that_one_ends() -> Result<(), String> {
        for late in [Err("refused".to_owned()), Ok(shade(2))] {
            let frames = waiting(MOST_WAITING);
            assert_eq!(shown(&frames, 1, false)?, Some((1, false)));
            let first = frames.arriving(false);
            assert_eq!(shown(&frames, 2, true)?, Some((2, false)));
            assert_eq!(frames.unpacked(first, late.clone(), None), late); // given back also when a newer one overtook it
            assert_eq!(read(&frames), None);
            assert_eq!(shown(&frames, 2, true)?, Some((2, true)));
            assert_eq!(shown(&frames, 3, false)?, Some((3, false)));
        }
        Ok(())
    }

    #[test]
    fn a_repeat_means_the_newest_picture_though_an_older_one_is_still_being_unpacked() -> Result<(), String> {
        let frames = waiting(MOST_WAITING);
        let first = frames.arriving(false);
        assert_eq!(shown(&frames, 2, false)?, Some((2, false)));
        assert_eq!(shown(&frames, 2, true)?, Some((2, true)));
        frames.unpacked(first, Ok(shade(1)), None)?;
        assert_eq!(shown(&frames, 2, true)?, Some((2, true)));
        Ok(())
    }

    #[test]
    fn after_several_that_were_refused_at_once_a_repeat_means_the_last_one_taken() -> Result<(), String> {
        for turned in [false, true] {
            let frames = waiting(MOST_WAITING);
            assert_eq!(shown(&frames, 1, false)?, Some((1, false)));
            let mut both = [frames.arriving(false), frames.arriving(false)];
            if turned {
                both.reverse();
            }
            for one in both {
                assert!(frames.unpacked(one, Err("refused".to_owned()), None).is_err());
            }
            assert_eq!(shown(&frames, 1, true)?, Some((1, true)));
        }
        Ok(())
    }

    #[test]
    fn that_pictures_stopped_is_told_every_three_seconds() -> Result<(), String> {
        let hands = Hands::default();
        hands.put(10.0);
        let frames = PushInput::new(hands.clock(), 1, Some(System::Windows));
        assert!(frames.poll().is_none() && frames.pictures_from() == Some(System::Windows));
        hand(&frames, 1, false)?;
        frames.set_surface(Some("window")); // for the pictures after it
        hands.put(11.0);
        let seen = frames.poll().ok_or("the picture waits")?;
        let picture = seen.picture().ok_or("it is a picture")?;
        assert_eq!((seen.time, picture.window.drawing, picture.surface.as_deref()), (10.0, Size { width: 30, height: 20 }, None));
        hand(&frames, 1, true)?;
        assert_eq!(frames.poll().and_then(|seen| seen.picture().and_then(|picture| picture.surface.clone())).as_deref(), Some("window"));
        hands.put(13.9);
        assert!(frames.poll().is_none());
        hands.put(14.0);
        let lost = frames.poll().ok_or("the pictures stopped")?;
        assert_eq!((lost.time, lost.reason()), (14.0, Some(CaptureReason::StreamLost)));
        assert!(frames.poll().is_none());
        hands.put(17.0);
        assert!(frames.poll().is_some());
        Ok(())
    }

    #[test]
    fn the_system_is_known_from_what_the_page_tells() {
        let of = |text| system_of(Some(text));
        assert_eq!([of("Google Chrome 159 on Win32"), of("Safari on this on MacIntel"), of("Firefox on Linux x86_64")], [Some(System::Windows), Some(System::Mac), None]);
        assert_eq!([of("Win32"), of(""), of("Chrome on "), system_of(None)], [None; 4]);
    }

    #[test]
    fn a_wait_ends_at_once_when_it_is_stopped() {
        let stopped = Arc::new(Stopped::default());
        assert!(!stopped.wait(0.0) && !stopped.wait(-1.0));
        let other = stopped.clone();
        let waits = std::thread::spawn(move || other.wait(60.0));
        stopped.set();
        assert!(waits.join().is_ok_and(|set| set) && stopped.wait(60.0));
    }

    #[test]
    fn a_replay_can_keep_the_recorded_pace() -> Result<(), String> {
        let (hands, waits) = (Hands::default(), Arc::new(Mutex::new(Vec::new())));
        let moved = (hands.clone(), waits.clone());
        let stopped = Stopped::pausing(Arc::new(move |seconds| {
            locked(&moved.1).push(seconds);
            moved.0.put((moved.0.clock())() + seconds);
        }));
        let nothing = |time| Ok(Observation { time, look: Look::Nothing { reason: CaptureReason::Minimized, window: None } });
        let all = [nothing(5.0), nothing(5.25), nothing(7.0), Err("the file is cut off".to_owned()), nothing(1e300), nothing(f64::INFINITY)];
        hands.put(100.0);
        let replay = Replay::new(Box::new(all.into_iter()), Some(System::Mac), Some(hands.clock()));
        for time in [5.0, 5.25, 7.0] {
            assert_eq!((replay.next(&stopped)?.map(|seen| seen.time), replay.now()), (Some(time), time));
        }
        assert_eq!(*locked(&waits), [0.25, 1.75]);
        assert_eq!(replay.next(&stopped).err().as_deref(), Some("the file is cut off"));
        for _ in 0..2 {
            assert_eq!(replay.next(&stopped).err().as_deref(), Some("OverflowError: timestamp out of range for C PyTime_t"));
        }
        assert!(replay.next(&stopped)?.is_none());
        Ok(())
    }
}
