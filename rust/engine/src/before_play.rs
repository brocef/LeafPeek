//! Whether the game is before play: from the login until a character stands in the game. Follows `leafpeek/engine/before_play.py`.

use std::borrow::Cow;

use picture::Pixels;

use crate::observation::{CaptureReason, Observation};

/// Seconds of pictures that show neither the book nor a status bar, until before play is over.
const ELSE: f64 = 2.0;

/// One picture of the book, which lies behind all screens before play, begins it, and one of the status bar ends it. Pictures of something else, such as
/// the black ones before the game, end it only after `ELSE` seconds, and never begin it, since a map change is black too. A whole picture sent again can
/// show the book for the first time, after one that came in parts; but it is no second picture of something else.
#[derive(Default)]
pub struct BeforePlay {
    /// The number of the game's window.
    window: Option<u64>,
    pub on: bool,
    /// Whether this window has shown a status bar yet.
    pub played: bool,
    /// For how long something else was seen without the book between, and when it was last seen.
    other: (f64, Option<f64>),
}

impl BeforePlay {
    /// The picture as `book_at` gives it, when it shows the book. `game`: the status bar was found in this picture, or something covers its badge.
    pub fn see<'a>(&mut self, seen: &'a Observation, game: bool) -> Option<Cow<'a, Pixels>> {
        self.follow(seen, game, reader::before_play::book_at)
    }

    /// The same with another search for the book, for the comparison with Python.
    pub fn follow<'a>(&mut self, seen: &'a Observation, game: bool, book_at: impl FnOnce(&'a Pixels) -> Option<Cow<'a, Pixels>>) -> Option<Cow<'a, Pixels>> {
        let window = seen.window().map(|window| window.id);
        if seen.reason() == Some(CaptureReason::WindowGone) || window.is_some() && window != self.window {
            *self = Self { window, ..Self::default() };
        }
        let Some(picture) = seen.picture() else {
            self.other.1 = None; // the time until the next picture is not time of something else
            return None;
        };
        if game {
            (self.on, self.played, self.other) = (false, true, (0.0, None));
        } else if seen.in_places() {
            // only some places were sent, and the book's are not among them
        } else if let Some(book) = book_at(&picture.pixels) {
            (self.on, self.other) = (true, (0.0, None));
            return Some(book);
        } else if self.on && !picture.again {
            self.other = (self.other.0 + self.other.1.map_or(0.0, |last| seen.time - last), Some(seen.time));
            if self.other.0 >= ELSE {
                (self.on, self.other) = (false, (0.0, None));
            }
        }
        None
    }
}
