//! LeafPeek on Windows, for developers' programs alone: all of the package `windows`, and what the players' one program, the overlay, must not hold: pictures of
//! the game's window and its title, starting programs, and https.
//!
//! As there, LeafPeek only looks: the window is found and its picture is taken. Nothing is sent to the game (docs/design.md, section 2). `unsafe` is allowed here
//! too, and beside each use stands why it is right.

pub use leafpeek_windows::*;

pub mod grab;
pub mod lasting;

#[cfg(windows)]
mod capture;
#[cfg(windows)]
mod jobs;
#[cfg(windows)]
pub mod memory;
#[cfg(windows)]
pub mod opener;
#[cfg(windows)]
pub mod permissions;
#[cfg(windows)]
pub mod processes;
#[cfg(windows)]
pub mod titled;
#[cfg(windows)]
pub mod web;
#[cfg(windows)]
pub mod work;

#[cfg(windows)]
pub use here::{frame_source, lasting, platform};

#[cfg(windows)]
mod here {
    use std::sync::Arc;
    use std::time::Duration;

    use system::{Canvas, Clock, GameWindow, Platform};

    use crate::capture::WgcSession;
    use crate::grab::{Asks, Session, Trouble, WinFrameSource};
    use crate::lasting::Lasting;
    use crate::titled::TitledFinder;
    use crate::{WinCanvas, WinWindowFinder};

    /// With the least time between two pictures; None: as Windows has it.
    struct Windows(WinWindowFinder, Clock, Option<Duration>);

    impl Asks for Windows {
        fn look(&self, handle: u64) -> std::io::Result<Option<crate::choose::Seen>> {
            self.0.look(handle)
        }

        fn session(&self, handle: u64) -> Result<std::sync::Arc<dyn Session>, Trouble> {
            Ok(std::sync::Arc::new(WgcSession::start(handle, self.1.clone(), self.2)?))
        }
    }

    /// Everything of Windows. `clock` gives the time of each picture. From here on Windows gives this program sizes in the screen's own pixels.
    pub fn platform(clock: Clock) -> Platform {
        crate::scaling::prepare_process();
        Platform {
            windows: Arc::new(TitledFinder::default()),
            frames: Arc::new(frame_source(clock)),
            permissions: Arc::new(crate::permissions::WinPermissions),
            overlay: || WinCanvas::new().map(|canvas| Box::new(canvas) as Box<dyn Canvas>),
        }
    }

    /// Every picture of this window from now on, up to so many a second. `platform` was called before.
    pub fn lasting(window: &GameWindow, a_second: u32, clock: Clock) -> Result<Lasting, String> {
        let apart = Duration::from_secs(1) / (4 * a_second.max(1)); // a quarter: the screen's own pictures seldom fall on the right moment
        Lasting::start(Box::new(Windows(WinWindowFinder::default(), clock.clone(), Some(apart))), window, a_second, clock)
    }

    /// Takes the pictures of the game's window. `clock` gives the time of each.
    pub fn frame_source(clock: Clock) -> WinFrameSource {
        WinFrameSource::new(Box::new(Windows(WinWindowFinder::default(), clock.clone(), None)), clock)
    }
}
