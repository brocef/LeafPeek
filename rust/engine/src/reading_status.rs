//! How reading goes: whether pictures arrive, why not, and how many a second. Follows `leafpeek/engine/reading_status.py`.

use std::collections::VecDeque;

use crate::observation::CaptureReason;

/// Seconds over which pictures are counted, on the input's clock.
const COUNTED: f64 = 5.0;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum ReadingStatus {
    /// Nothing came yet.
    #[default]
    Waiting,
    /// Pictures arrive: so many a second over the last `COUNTED` seconds, or None until a run of pictures has gone on that long.
    Reading {
        per_second: Option<i64>,
    },
    NoPicture {
        reason: CaptureReason,
    },
}

impl ReadingStatus {
    /// The word that displays have for it.
    pub fn state(self) -> &'static str {
        match self {
            Self::Waiting => "waiting",
            Self::Reading { .. } => "reading",
            Self::NoPicture { .. } => "no_picture",
        }
    }

    pub fn is_reading(self) -> bool {
        matches!(self, Self::Reading { .. })
    }
}

/// Counts the pictures of one run. The engine says when a run ends. Times must rise.
#[derive(Default)]
pub struct PictureRate {
    /// The time of the run's first picture; None when no run is going.
    first: Option<f64>,
    /// The run's pictures of the last `COUNTED` seconds.
    times: VecDeque<f64>,
}

impl PictureRate {
    /// Adds a picture taken at this time, and gives how many come a second.
    pub fn picture(&mut self, time: f64) -> Option<i64> {
        let first = *self.first.get_or_insert(time);
        self.times.push_back(time);
        while self.times.front().is_some_and(|old| *old <= time - COUNTED) {
            self.times.pop_front();
        }
        // The count over 5 seconds, rounded to the nearest whole number
        (time - first >= COUNTED).then_some((self.times.len() as i64 + 2) / 5)
    }

    pub fn end(&mut self) {
        *self = Self::default();
    }
}
