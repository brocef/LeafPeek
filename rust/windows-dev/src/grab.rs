//! Taking a picture of the game's window, step by step. No call of the system: `capture` and `look` make them, and here they are the trait `Asks`. Follows
//! `leafpeek/platform/win/capture.py` and `session.py`.
//!
//! Windows sends a picture only when something in the window changes. So the newest one is taken whatever its age, if it came after the window last changed
//! its size or place. A session that sent nothing for `SILENCE` is started again once, since a new one always sends a first picture.
//!
//! A picture must have the size of the window's frame. One of another size (while the size changes, or when Windows enlarges a program that knows nothing of
//! scaling) is never resized.

use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::channel;
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::time::{Duration, Instant};
use std::{io, thread};

use picture::{Area, Pixels};
use system::{CaptureFailure, CaptureReason, Clock, Frame, FrameSource, GameWindow, Peeked, Rect, Size};

use crate::choose::{Seen, reason, window_from};

/// Seconds without a picture after which a session is started again, once.
pub const SILENCE: f64 = 10.0;
/// How long `close` waits for the session to stop, so that it is back within a second.
const CLOSING: Duration = Duration::from_millis(800);
/// How long one wait for a picture lasts before the source looks again whether it was closed.
const SLICE: Duration = Duration::from_millis(50);
const CLOSED: &str = "the frame source is closed";
const REFUSED: &str = "Windows refused screen capture; check Settings › Privacy & security › Screen capture (or Screenshots) and allow desktop apps to capture the screen";

/// What went wrong while Windows takes pictures.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Trouble {
    pub text: String,
    /// Whether Windows refused, as by its setting for screen capture.
    pub refused: bool,
}

/// One picture, as long as somebody holds it.
pub trait Picture: Send + Sync {
    fn arrived(&self) -> f64;
    fn size(&self) -> Size;
    /// This part of it: blue, green and red.
    fn read(&self, area: Area) -> Result<Pixels, Trouble>;
}

/// One running capture of one window.
pub trait Session: Send + Sync {
    fn started(&self) -> f64;
    /// When its newest picture came.
    fn last_arrival(&self) -> Option<f64>;
    /// Whether Windows says that the window is closed.
    fn window_closed(&self) -> bool;
    /// What went wrong in it.
    fn trouble(&self) -> Option<Trouble>;
    /// The newest picture, if it came after `since`; waits so long for one.
    fn newest_after(&self, since: f64, timeout: Duration) -> Option<Arc<dyn Picture>>;
    /// It has stopped when this returns. May be repeated.
    fn stop(&self);
}

/// What is asked of Windows for a picture.
pub trait Asks: Send + Sync {
    fn look(&self, handle: u64) -> io::Result<Option<Seen>>;
    fn session(&self, handle: u64) -> Result<Arc<dyn Session>, Trouble>;
}

/// Keeps one session for the window that was asked for last.
pub struct WinFrameSource {
    windows: Box<dyn Asks>,
    clock: Clock,
    silence: f64,
    closed: AtomicBool,
    /// Held only for moments, so that `close` never waits for a session.
    state: Mutex<State>,
    /// One `grab` at a time starts a session.
    starting: Mutex<()>,
}

struct State {
    session: Option<Arc<dyn Session>>,
    handle: Option<u64>,
    /// The window's inside and frame.
    place: Option<(Rect, Option<Rect>)>,
    /// When the window was last seen at that place.
    seen_at: f64,
    /// No picture from before this is used.
    changed_at: f64,
    /// A session that fell silent was started again, and the new one has sent nothing yet.
    restarted: bool,
    /// When the last picture given came, by `grab` or `peek`. `grab` never goes by it.
    given_at: f64,
}

/// The value also when a thread crashed while it held it: nothing here is left half done.
pub(crate) fn held<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(PoisonError::into_inner)
}

fn failed(detail: impl Into<String>) -> CaptureFailure {
    CaptureFailure::new(CaptureReason::Failed, detail)
}

fn failure(trouble: Trouble, before: &str) -> CaptureFailure {
    if trouble.refused { CaptureFailure::new(CaptureReason::PermissionMissing, REFUSED) } else { failed(format!("{before}{}", trouble.text)) }
}

/// The window of a picture: where it is now, with the title of the one that was asked for, as taking a picture reads none.
pub(crate) fn pictured(asked: &GameWindow, seen: &Seen) -> GameWindow {
    GameWindow { title: asked.title.clone(), ..window_from(seen) }
}

impl WinFrameSource {
    pub fn new(windows: Box<dyn Asks>, clock: Clock) -> Self {
        let state = State { session: None, handle: None, place: None, seen_at: f64::NEG_INFINITY, changed_at: f64::NEG_INFINITY, restarted: false, given_at: f64::NEG_INFINITY };
        Self { windows, clock, silence: SILENCE, closed: AtomicBool::new(false), state: Mutex::new(state), starting: Mutex::new(()) }
    }

    /// With another time than `SILENCE`, for tests.
    pub fn silent_after(self, silence: f64) -> Self {
        Self { silence, ..self }
    }

    fn is_closed(&self) -> bool {
        self.closed.load(Ordering::Acquire)
    }

    /// The window as it is now, or why there is no picture of it. No picture from before such a moment is used later: one from before the window was
    /// minimized must not come back as new. The session of a window that is gone is stopped.
    fn look(&self, window: &GameWindow) -> Result<Seen, CaptureFailure> {
        let seen = self.windows.look(window.id).map_err(|error| failed(error.to_string()))?;
        let (why, detail) = match (reason(seen.as_ref(), &window.owner), seen) {
            (None, Some(seen)) => return Ok(seen),
            (Some(found), _) => found,
            (None, None) => (CaptureReason::WindowGone, ""),
        };
        let over = {
            let mut state = held(&self.state);
            state.changed_at = state.changed_at.max((self.clock)());
            if why == CaptureReason::WindowGone && state.handle == Some(window.id) { state.session.take() } else { None }
        };
        if let Some(session) = over {
            session.stop();
        }
        Err(CaptureFailure::new(why, detail))
    }

    /// Notes the window's place. A change is seen only by the next `grab`, so it happened after the old place was last seen: pictures from after that count.
    fn note(&self, seen: &Seen) {
        let (place, now) = (Some((seen.inside, seen.frame)), (self.clock)());
        let mut state = held(&self.state);
        if state.handle == Some(seen.handle) && state.place != place {
            state.changed_at = state.changed_at.max(state.seen_at);
        }
        (state.place, state.seen_at) = (place, now);
    }

    /// The running session of the window, started if need be; None when the source was closed meanwhile.
    fn session(&self, handle: u64) -> Result<Option<Arc<dyn Session>>, Trouble> {
        let _one = held(&self.starting);
        let (old, silent) = {
            let mut state = held(&self.state);
            let old = state.session.clone();
            if old.as_ref().is_some_and(|old| old.last_arrival().is_some()) {
                state.restarted = false; // it has sent a picture: a later silence may start it again, once
            }
            let of_another = |old: &Arc<dyn Session>| state.handle != Some(handle) || old.window_closed();
            let late = |old: &Arc<dyn Session>| (self.clock)() - old.last_arrival().unwrap_or_else(|| old.started()) > self.silence;
            let silent = old.as_ref().is_some_and(|old| !of_another(old) && !state.restarted && late(old));
            if old.as_ref().is_some_and(|old| !silent && !of_another(old)) {
                return Ok(old);
            }
            state.session = None;
            (old, silent)
        };
        if let Some(old) = old {
            old.stop(); // before the next one starts
        }
        {
            let mut state = held(&self.state);
            if state.handle != Some(handle) {
                state.changed_at = f64::NEG_INFINITY;
            }
        }
        let new = self.windows.session(handle)?;
        {
            let mut state = held(&self.state);
            if !self.is_closed() {
                (state.session, state.handle, state.restarted) = (Some(new.clone()), Some(handle), silent);
                return Ok(Some(new));
            }
        }
        new.stop();
        Ok(None)
    }

    fn gave(&self, arrived: f64) {
        let mut state = held(&self.state);
        state.given_at = state.given_at.max(arrived);
    }

    /// What `peek` answers; None when it failed.
    fn newer(&self, window: &GameWindow, until: Instant) -> Option<Peeked> {
        let seen = self.windows.look(window.id).ok()?.filter(|seen| reason(Some(seen), &window.owner).is_none())?;
        if window_from(&seen).drawing != window.drawing {
            return None; // what is read of such a picture does not belong to the last look
        }
        let (session, mut since) = {
            let state = held(&self.state);
            let session = state.session.clone().filter(|session| state.handle == Some(seen.handle) && !session.window_closed())?;
            // Whether the window moved is no question here: whatever came before the last `grab` saw its place is no newer than what that one gave
            (session, state.changed_at.max(state.given_at))
        };
        let frame = seen.frame.unwrap_or(seen.inside);
        while !self.is_closed() && !session.window_closed() && session.trouble().is_none() {
            let left = until.saturating_duration_since(Instant::now());
            if left.is_zero() {
                return Some(Peeked::Same);
            }
            let Some(picture) = session.newest_after(since, SLICE.min(left)) else { continue };
            since = picture.arrived();
            if size_problem(picture.size(), frame).is_some() {
                continue; // a later one may have the right size
            }
            let pixels = picture.read(drawing_area(&seen, frame)?).ok()?;
            self.gave(picture.arrived());
            return Frame::new(pixels, picture.arrived(), pictured(window, &seen)).ok().map(Peeked::Picture);
        }
        None
    }

    fn drop_session(&self, session: &Arc<dyn Session>) {
        {
            let mut state = held(&self.state);
            if state.session.as_ref().is_some_and(|own| Arc::ptr_eq(own, session)) {
                state.session = None;
            }
        }
        session.stop();
    }
}

impl FrameSource for WinFrameSource {
    fn grab(&self, window: &GameWindow, timeout: Duration) -> Result<Frame, CaptureFailure> {
        if self.is_closed() {
            return Err(failed(CLOSED));
        }
        let began = Instant::now();
        let seen = self.look(window)?;
        self.note(&seen);
        let session = self.session(window.id).map_err(|trouble| failure(trouble, "could not start capturing the window: "))?;
        let session = session.ok_or_else(|| failed(CLOSED))?;
        let frame = seen.frame.unwrap_or(seen.inside);
        let mut since = held(&self.state).changed_at;
        let mut problem = None;
        while !self.is_closed() {
            if let Some(trouble) = session.trouble() {
                self.drop_session(&session);
                return Err(failure(trouble, ""));
            }
            let left = timeout.saturating_sub(began.elapsed());
            if left.is_zero() {
                break;
            }
            let Some(picture) = session.newest_after(since, SLICE.min(left)) else { continue };
            problem = size_problem(picture.size(), frame);
            if problem.is_some() {
                since = picture.arrived(); // a later one may have the right size
                continue;
            }
            // Python keeps the session. Starting anew costs little, and helps where the graphics card was reset.
            let area = drawing_area(&seen, frame).ok_or_else(|| failed("the window moved while it was measured"))?;
            let pixels = picture.read(area).map_err(|trouble| {
                self.drop_session(&session);
                failure(trouble, "could not copy the picture: ")
            })?;
            self.gave(picture.arrived());
            return Frame::new(pixels, picture.arrived(), pictured(window, &seen)).map_err(|error| failed(error.to_string()));
        }
        if self.is_closed() {
            return Err(failed(CLOSED));
        }
        self.look(window)?; // it may have been closed or minimized meanwhile
        Err(problem.map_or_else(|| CaptureFailure::new(CaptureReason::TimedOut, format!("no picture of the window arrived within {} seconds", timeout.as_secs_f64())), failed))
    }

    /// Waits for a picture that is newer than the last one given. All that it finds out stays here: what went wrong, a window that is gone or has moved, is
    /// left for the next `grab` to find.
    fn peek(&self, window: &GameWindow, until: Instant) -> Peeked {
        self.newer(window, until).unwrap_or(Peeked::Failed)
    }

    fn close(&self) {
        self.closed.store(true, Ordering::Release);
        let Some(session) = held(&self.state).session.take() else { return };
        let (tell, stopped) = channel::<()>();
        let stopping = move || {
            session.stop();
            drop(tell);
        };
        if thread::Builder::new().name("leafpeek-win-capture-stop".to_owned()).spawn(stopping).is_ok() {
            let _ = stopped.recv_timeout(CLOSING); // it goes on by itself after that
        }
    }
}

/// Where the game draws within a picture of the window's frame: without the title bar and the border. None when it begins outside the frame:
/// Windows measures the two one after the other, and the window can move in between.
pub fn drawing_area(seen: &Seen, frame: Rect) -> Option<Area> {
    let side = |value: f64| value.round_ties_even() as usize;
    let within = seen.inside.x >= frame.x && seen.inside.y >= frame.y;
    within.then(|| Area { top: side(seen.inside.y - frame.y), left: side(seen.inside.x - frame.x), height: side(seen.inside.height), width: side(seen.inside.width) })
}

/// Why a picture of this size cannot be used, or None.
pub fn size_problem(picture: Size, frame: Rect) -> Option<String> {
    let side = |value: f64| value.round_ties_even() as u32;
    let needed = Size { width: side(frame.width), height: side(frame.height) };
    (picture != needed).then(|| format!("the picture is {} × {}, but the window's frame is {} × {}", picture.width, picture.height, needed.width, needed.height))
}

/// The pixels of blue, green, red and one more byte, in rows that begin so many bytes after each other. None when bytes are missing.
pub fn without_fourth(bytes: &[u8], row_length: usize, height: usize, width: usize) -> Option<Pixels> {
    if width * 4 > row_length || height > 0 && bytes.len() < row_length * (height - 1) + width * 4 {
        return None;
    }
    Some(Pixels::by_rows(height, width, |row, into| {
        let line = bytes.get(row * row_length..).unwrap_or_default();
        for (pixel, &[blue, green, red, _]) in into.iter_mut().zip(line.as_chunks::<4>().0) {
            *pixel = [blue, green, red];
        }
    }))
}
