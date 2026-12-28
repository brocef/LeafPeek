//! What an engine shows of its last picture and of how reading goes, for any thread. Follows `KeptPicture`, `Looked` and `StateView` in
//! `leafpeek/engine/loop.py`.

use std::sync::{Arc, Mutex};

use picture::{LetterSet, Pixels};
use system::System;
use types::{ReadArea, Snapshot, UnreadPart};

use crate::learning::Readings;
use crate::observation::GameWindow;
use crate::reading_status::ReadingStatus;
use crate::subscriptions::locked;

/// By the reader's name, in the order in which the readers ran.
pub type ReadAreas = Vec<(&'static str, ReadArea)>;

/// The newest picture the engine read, with everything read from it. Only for the host's collector, which saves it as a report in development mode;
/// plugins never see it.
#[derive(Debug, Clone)]
pub struct KeptPicture {
    /// When the picture was taken, on the clock of the frame input: its age is counted from this.
    pub time: f64,
    pub window: GameWindow,
    pub pixels: Arc<Pixels>,
    /// Those that it was read with.
    pub letters: LetterSet,
    pub pictures_from: Option<System>,
    /// What the readers read, before learning.
    pub readings: Readings,
    /// Only the readings that learning changed, with their new value.
    pub completed: Readings,
    pub areas: ReadAreas,
    /// The accepted values made at the same moment.
    pub values: Arc<Snapshot>,
}

/// Where the readers looked, and in what kind of picture: all of one picture, so that no display lays its areas on another's place.
#[derive(Debug, Clone, PartialEq)]
pub struct Looked {
    /// Empty when the last observation had no picture.
    pub areas: ReadAreas,
    /// The width and height of the last picture; None before the first.
    pub picture: Option<(i64, i64)>,
    /// What the browser shared when the last picture came.
    pub surface: Option<Arc<str>>,
    /// The parts that did not read in the last picture; none when the last observation had no picture.
    pub unread: Vec<UnreadPart>,
    /// When that picture was taken, on the clock of the values' `read_at`.
    pub time: Option<f64>,
    /// Parts of a panel without an area, from the last picture in which it was looked for: a part of a picture does not look, so nobody knows whether the
    /// panel is still open.
    pub perhaps: Vec<UnreadPart>,
    /// False when the last observation had no picture; the size, the surface and the time are then of the last one that had.
    pub taken: bool,
    /// True once LeafPeek no longer says that it reads: at once for a minimised window, and after some seconds of brief failures.
    pub over: bool,
    /// The game shows a screen before play, or the black pictures after one; without a picture, as it was.
    pub before_play: bool,
    /// This window of the game has shown a status bar.
    pub played: bool,
}

impl Default for Looked {
    fn default() -> Self {
        let (areas, unread, perhaps) = (Vec::new(), Vec::new(), Vec::new());
        Self { areas, picture: None, surface: None, unread, time: None, perhaps, taken: true, over: false, before_play: false, played: false }
    }
}

impl Looked {
    pub fn area(&self, name: &str) -> Option<&ReadArea> {
        self.areas.iter().find(|(own, _)| *own == name).map(|(_, area)| area)
    }
}

/// All that the engine shows, of one moment. A copy costs little.
#[derive(Debug, Clone, Default)]
pub struct Shown {
    pub values: Arc<Snapshot>,
    pub looked: Arc<Looked>,
    /// How reading goes.
    pub reading: ReadingStatus,
    /// When the newest picture was taken, on the clock of the values' `read_at`: a value whose `read_at` is at or after it was accepted from that picture.
    /// None before the first picture and once `reading` says that no picture arrives.
    pub picture_time: Option<f64>,
    /// The same for the newest picture that was not the last one sent again: a value whose `read_at` is later was read again in a picture already read,
    /// which is no second look at the game. None only before the first picture.
    pub new_picture_time: Option<f64>,
    /// The letters that the last picture was read with.
    pub letters: Option<LetterSet>,
}

impl Shown {
    /// Whether the last observation is the picture taken at that time, and shows play: not a screen before it, nor anything that the game's window showed
    /// before its first status bar. For the host's recordings only.
    pub fn in_play(&self, time: f64) -> bool {
        let looked = &self.looked;
        looked.taken && looked.time == Some(time) && looked.played && !looked.before_play
    }
}

/// The current values, for any thread. They are replaced all at once, so what is asked for with one `now` is of one picture; Python replaces them one
/// after the other, and looks again where that shows (`_of_one_picture`).
#[derive(Default)]
pub struct StateView(Mutex<Shown>);

impl StateView {
    pub fn now(&self) -> Shown {
        locked(&self.0).clone()
    }

    pub(crate) fn replace(&self, shown: Shown) {
        *locked(&self.0) = shown;
    }
}
