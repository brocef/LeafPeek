//! One look at the game: a picture, or why there is none. Follows `Observation` in `leafpeek/engine/inputs.py` and the classes of
//! `leafpeek/platform/base.py` that it holds.

use std::sync::Arc;

use picture::Pixels;
use reader::analysis::Parts;

/// A rectangle on the screen, in the operating system's own units; x and y can be negative on a second monitor.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct Rect {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
}

/// The game's window as found at one moment.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct GameWindow {
    pub id: i64,
    pub owner: String,
    pub title: String,
    /// The drawing area, without title bar and border.
    pub screen: Rect,
    /// The width and height in pixels at which the game draws, which is the size of every picture.
    pub drawing: (i64, i64),
    /// The whole window with its title bar, which is what a browser pictures; None when the system does not say.
    pub frame: Option<Rect>,
}

/// Why there is no picture.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CaptureReason {
    WindowGone,
    Minimized,
    OffScreen,
    PermissionMissing,
    TimedOut,
    Failed,
    /// No more pictures come from a program that handed them over; the capture on this computer never gives it.
    StreamLost,
}

impl CaptureReason {
    pub const ALL: [Self; 7] = [Self::WindowGone, Self::Minimized, Self::OffScreen, Self::PermissionMissing, Self::TimedOut, Self::Failed, Self::StreamLost];

    /// The word that events, recordings and displays have for it.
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

    pub fn named(word: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|reason| reason.word() == word)
    }
}

/// What a look at the game gave.
#[derive(Debug, Clone, PartialEq)]
pub enum Look {
    Picture(Picture),
    /// The window is known when it is there and only its picture is missing.
    Nothing {
        reason: CaptureReason,
        window: Option<GameWindow>,
    },
}

#[derive(Debug, Clone, PartialEq)]
pub struct Picture {
    pub window: GameWindow,
    pub pixels: Arc<Pixels>,
    /// The same picture as the last one, sent again by its sender: no new look at the game.
    pub again: bool,
    /// How the picture was made, when it was sent as differences; None for one sent as it is.
    pub parts: Option<Arc<Parts>>,
    /// What the browser shared when the picture came, in its own word: "window", "monitor" or "browser". None when it said nothing.
    pub surface: Option<Arc<str>>,
}

/// One picture of the game, or the reason there is none, and when.
#[derive(Debug, Clone, PartialEq)]
pub struct Observation {
    pub time: f64,
    pub look: Look,
}

impl Observation {
    pub fn picture(&self) -> Option<&Picture> {
        if let Look::Picture(picture) = &self.look { Some(picture) } else { None }
    }

    pub fn reason(&self) -> Option<CaptureReason> {
        if let Look::Nothing { reason, .. } = &self.look { Some(*reason) } else { None }
    }

    pub fn window(&self) -> Option<&GameWindow> {
        match &self.look {
            Look::Picture(picture) => Some(&picture.window),
            Look::Nothing { window, .. } => window.as_ref(),
        }
    }

    /// Whether it has a picture of which only some places were sent.
    pub fn in_places(&self) -> bool {
        self.picture().and_then(|picture| picture.parts.as_ref()).is_some_and(|parts| parts.places.is_some())
    }

    /// Whether it has a picture that was sent again.
    pub fn again(&self) -> bool {
        self.picture().is_some_and(|picture| picture.again)
    }
}
