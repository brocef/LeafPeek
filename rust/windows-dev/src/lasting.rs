//! Every picture of the game's window that Windows hands over, up to so many a second, one after the other, for `cargo dev record-fast`. LeafPeek's own reading does
//! not use it: `grab` holds only the newest picture. No call of the system here: they are the traits `Asks` and `Session` of `grab`.

use std::sync::Arc;
use std::time::Duration;

use picture::Pixels;
use system::{CaptureFailure, CaptureReason, Clock, GameWindow};

use crate::choose::{reason, window_from};
use crate::grab::{Asks, Picture, Session, drawing_area, pictured, size_problem};

/// A picture may come this part of the time between two pictures too early. Windows' own times are not even.
const EARLY: f64 = 0.25;

/// What came.
#[derive(Debug, PartialEq)]
pub enum Next {
    /// When it came, and the area where the game draws.
    Picture(f64, Pixels),
    /// Its time came while this program was still at the picture before. Windows sends nothing when nothing changes, and does not say so afterwards: so these are the
    /// most that can have been lost.
    Lost(f64),
    /// The capture broke off.
    Ended(String),
}

/// One capture of one window, from the start until it is stopped or let go of.
pub struct Lasting {
    windows: Box<dyn Asks>,
    session: Arc<dyn Session>,
    clock: Clock,
    /// As it was at the start.
    window: GameWindow,
    /// Seconds between two pictures.
    every: f64,
    /// When the next one is due; None before the first.
    due: Option<f64>,
    /// When the last one came.
    last: f64,
    /// Since when this waits for the next one.
    waits: Option<f64>,
    /// Lost ones that were not told yet, and the picture after them.
    later: std::collections::VecDeque<Next>,
}

impl Lasting {
    pub fn start(windows: Box<dyn Asks>, window: &GameWindow, a_second: u32, clock: Clock) -> Result<Self, String> {
        let session = windows.session(window.id).map_err(|trouble| format!("could not start capturing the window: {}", trouble.text))?;
        let every = 1.0 / f64::from(a_second.max(1));
        Ok(Self { windows, session, clock, window: window.clone(), every, due: None, last: f64::NEG_INFINITY, waits: None, later: Default::default() })
    }

    /// The next that came, waited for so long at most.
    pub fn next(&mut self, within: Duration) -> Option<Next> {
        if let Some(next) = self.later.pop_front() {
            return Some(next);
        }
        if let Some(trouble) = self.session.trouble() {
            return Some(Next::Ended(trouble.text));
        }
        let waits = *self.waits.get_or_insert_with(|| (self.clock)());
        let since = self.due.map_or(self.last, |due| self.last.max(due - EARLY * self.every));
        let picture = self.session.newest_after(since, within)?;
        let at = picture.arrived();
        self.waits = None;
        if let Some(due) = self.due {
            let lost = ((waits.min(at) - due) / self.every + EARLY).floor().max(0.0) as u32;
            self.later.extend((0..lost).map(|one| Next::Lost(due + f64::from(one) * self.every)));
        }
        self.last = at;
        // After a gap it counts from this picture on, and does not hurry to catch up
        self.due = Some(self.due.filter(|due| at <= due + self.every).unwrap_or(at) + self.every);
        self.later.push_back(self.cut(&*picture).map_or(Next::Lost(at), |pixels| Next::Picture(at, pixels)));
        self.later.pop_front()
    }

    /// None: it has another size than the window, or could not be copied.
    fn cut(&self, picture: &dyn Picture) -> Option<Pixels> {
        let seen = self.windows.look(self.window.id).ok()??;
        let frame = seen.frame.unwrap_or(seen.inside);
        let fits = size_problem(picture.size(), frame).is_none() && window_from(&seen).drawing == self.window.drawing;
        if fits { picture.read(drawing_area(&seen, frame)?).ok() } else { None }
    }

    /// The window where it is now, or why it is not pictured as at the start any more.
    pub fn window(&self) -> Result<GameWindow, CaptureFailure> {
        let failed = |detail: String| CaptureFailure::new(CaptureReason::Failed, detail);
        let seen = self.windows.look(self.window.id).map_err(|error| failed(error.to_string()))?;
        match (reason(seen.as_ref(), &self.window.owner), seen) {
            (Some((why, detail)), _) => Err(CaptureFailure::new(why, detail)),
            (None, None) => Err(CaptureFailure::new(CaptureReason::WindowGone, "")),
            (None, Some(seen)) => {
                let now = pictured(&self.window, &seen);
                if now.drawing == self.window.drawing { Ok(now) } else { Err(failed("the game's window has another size now".to_owned())) }
            }
        }
    }

    pub fn stop(&self) {
        self.session.stop();
    }
}

impl Drop for Lasting {
    fn drop(&mut self) {
        self.stop();
    }
}
