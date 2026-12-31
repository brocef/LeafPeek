//! The game's window, and pictures of it.

use std::io;
use std::sync::Arc;
use std::time::{Duration, Instant};

use picture::Pixels;

use crate::Canvas;

/// A size in whole pixels.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Size {
    pub width: u32,
    pub height: u32,
}

/// A rectangle on the screen. Its corner may be below 0 on a second screen.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Rect {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
}

/// The game's window as it was found at one moment.
#[derive(Debug, Clone, PartialEq)]
pub struct GameWindow {
    pub id: u64,
    pub owner: String,
    /// Empty unless the finder reads titles. Only those of the two packages for developers do, for the game's window alone; the overlay's finders read none.
    pub title: String,
    /// The area where the game draws, without title bar and border.
    pub screen: Rect,
    /// The size in pixels at which the game draws. Every frame has this size.
    pub drawing: Size,
    /// The whole window with its title bar, as a browser pictures it; None when the system does not say.
    pub frame: Option<Rect>,
}

/// One picture of the area where the game draws: blue, green, red. It keeps the window as it was when the picture was taken, so that a frame taken
/// while the window changes its size is never read with the wrong one.
#[derive(Debug, Clone, PartialEq)]
pub struct Frame {
    pixels: Arc<Pixels>,
    time: f64,
    window: GameWindow,
}

/// Why pixels do not make a frame.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct WrongSize {
    pub height: usize,
    pub width: usize,
    pub needed: Size,
}

impl std::fmt::Display for WrongSize {
    fn fmt(&self, to: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let Self { height, width, needed } = self;
        write!(to, "frame pixels are ({height}, {width}, 3) uint8, but the drawing size needs ({}, {}, 3) uint8", needed.height, needed.width)
    }
}

impl std::error::Error for WrongSize {}

impl Frame {
    /// `time` is when the system had the picture, before it was copied, in seconds of the clock that the host hands in everywhere.
    pub fn new(pixels: Pixels, time: f64, window: GameWindow) -> Result<Self, WrongSize> {
        if (pixels.height(), pixels.width()) != (window.drawing.height as usize, window.drawing.width as usize) {
            return Err(WrongSize { height: pixels.height(), width: pixels.width(), needed: window.drawing });
        }
        Ok(Self { pixels: Arc::new(pixels), time, window })
    }

    pub fn pixels(&self) -> &Arc<Pixels> {
        &self.pixels
    }

    pub fn time(&self) -> f64 {
        self.time
    }

    pub fn window(&self) -> &GameWindow {
        &self.window
    }
}

/// Why there is no frame.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum CaptureReason {
    WindowGone,
    Minimized,
    OffScreen,
    PermissionMissing,
    TimedOut,
    Failed,
    /// Recorded by an engine that gets its frames from elsewhere; a picture taken on this computer never gives it.
    StreamLost,
}

impl CaptureReason {
    pub const ALL: [Self; 7] = [Self::WindowGone, Self::Minimized, Self::OffScreen, Self::PermissionMissing, Self::TimedOut, Self::Failed, Self::StreamLost];

    /// The word for it in recordings and logs.
    pub fn word(self) -> &'static str {
        match self {
            Self::WindowGone => "window_gone",
            Self::Minimized => "minimized",
            Self::OffScreen => "off_screen",
            Self::PermissionMissing => "permission_missing",
            Self::TimedOut => "timed_out",
            Self::Failed => "failed",
            Self::StreamLost => "stream_lost",
        }
    }
}

/// No frame: the reason, and what the system said, if anything. Python has one class for a frame or a reason; here that is a `Result`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CaptureFailure {
    pub reason: CaptureReason,
    pub detail: String,
}

impl CaptureFailure {
    pub fn new(reason: CaptureReason, detail: impl Into<String>) -> Self {
        Self { reason, detail: detail.into() }
    }
}

/// What `FrameSource::peek` answers.
#[derive(Debug, Clone, PartialEq)]
pub enum Peeked {
    Picture(Frame),
    /// The window still shows what the last picture given shows, whether `grab` or `peek` gave that one. The next change may come at once.
    Same,
    /// There is none, and before the next `grab` there will hardly be one: the window is gone, is no longer known or has another size, the system told of an
    /// error, one that was asked for too late is still under way, or this system has no such pictures. The next `grab` finds out what is wrong.
    Failed,
    /// The system did not answer before the moment came, and may still be at work on it.
    TooLate,
}

/// Finds the game's window and follows it. An error comes only when the system refuses to measure windows as the finder needs; then nothing is guessed.
pub trait WindowFinder: Send + Sync {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>>;

    /// The same window as it is now, or None if it is gone.
    fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>>;

    /// How many pixels one unit has on the screen that shows the window (2 on a Retina screen), or None if that is not known.
    fn backing_scale(&self, _window: &GameWindow) -> Option<f64> {
        None
    }
}

/// Takes pictures of the window. Several threads may use it at once: one waits in `grab`, another calls `close`.
pub trait FrameSource: Send + Sync {
    /// Whether the picture shows the game alone, whatever lies over it.
    fn sees_through_other_windows(&self) -> bool {
        true
    }

    /// One picture of the area where the game draws, or the reason there is none.
    fn grab(&self, window: &GameWindow, timeout: Duration) -> Result<Frame, CaptureFailure>;

    /// One more picture of the window that the last `grab` showed. For showing alone: it changes nothing that `grab` goes by, and starts and searches for
    /// nothing. The system is waited for until this moment at most; copying a picture that came in time may end a little later. Where the system tells of
    /// each new picture, it is waited for, and `Same` comes at that moment.
    fn peek(&self, _window: &GameWindow, _until: Instant) -> Peeked {
        Peeked::Failed
    }

    /// Gives back what it holds, within a second, also while a `grab` waits.
    fn close(&self) {}
}

pub trait Permissions: Send + Sync {
    /// What the player must still allow, in plain words, or None.
    fn missing(&self) -> Option<String>;

    /// Lets the system ask the player, if it has a question for that.
    fn request(&self) {}
}

/// The time in seconds from any fixed moment, for the time of a frame. The host hands it in.
pub type Clock = Arc<dyn Fn() -> f64 + Send + Sync>;

/// All that a system gives for the game's window. Follows `Platform` in `leafpeek/platform/__init__.py`.
pub struct Platform {
    pub windows: Arc<dyn WindowFinder>,
    pub frames: Arc<dyn FrameSource>,
    pub permissions: Arc<dyn Permissions>,
    /// Makes a canvas, on the main thread; the error says why there can be none.
    pub overlay: fn() -> Result<Box<dyn Canvas>, String>,
}
