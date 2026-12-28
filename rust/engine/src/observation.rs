//! One look at the game: a picture, or why there is none. Follows `Observation` in `leafpeek/engine/inputs.py` and the classes of
//! `leafpeek/platform/base.py` that it holds, which are in the package `system`.

use std::sync::Arc;

use picture::Pixels;
use reader::analysis::Parts;
pub use system::{CaptureReason, GameWindow};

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

/// The reason that this word stands for, or None.
pub fn reason_named(word: &str) -> Option<CaptureReason> {
    CaptureReason::ALL.into_iter().find(|reason| reason.word() == word)
}
