//! LeafPeek on Windows: the game's window, pictures of it, starting programs, and the few things of files and ports that Rust's own library lacks. It
//! fulfils what the package `system` asks of an operating system. Follows `leafpeek/platform/win/`.
//!
//! LeafPeek only looks: the window is found and its picture is taken. Nothing is sent to the game, nothing else of it is read, no other program's process is
//! opened or asked about, and no key and no movement of the mouse is ever made (docs/design.md, section 2).
//!
//! `unsafe` marks a call whose correctness Rust cannot check by itself, which holds for most calls of a system. It is allowed in this package and in `mac`
//! alone, and beside each use stands why it is right.

pub mod choose;
pub mod grab;
pub mod mouse;
pub mod paint;
pub mod stacking;

#[cfg(windows)]
mod canvas;
#[cfg(windows)]
mod capture;
#[cfg(windows)]
pub mod console;
#[cfg(windows)]
pub mod details;
#[cfg(windows)]
pub mod disk;
#[cfg(windows)]
mod jobs;
#[cfg(windows)]
pub mod letters;
#[cfg(windows)]
mod look;
#[cfg(windows)]
pub mod opener;
#[cfg(windows)]
mod own;
#[cfg(windows)]
pub mod permissions;
#[cfg(windows)]
pub mod ports;
#[cfg(windows)]
pub mod processes;
#[cfg(windows)]
pub mod scaling;
#[cfg(windows)]
pub mod web;

#[cfg(windows)]
pub use here::{WinCanvas, WinWindowFinder, frame_source, platform};

#[cfg(windows)]
mod here {
    use std::sync::Arc;

    use system::{Canvas, Clock, Platform};

    pub use crate::canvas::WinCanvas;

    use crate::capture::WgcSession;
    use crate::grab::{Asks, Session, Trouble, WinFrameSource};
    pub use crate::look::WinWindowFinder;

    struct Windows(WinWindowFinder, Clock);

    impl Asks for Windows {
        fn look(&self, handle: u64) -> std::io::Result<Option<crate::choose::Seen>> {
            self.0.look(handle)
        }

        fn session(&self, handle: u64) -> Result<std::sync::Arc<dyn Session>, Trouble> {
            Ok(std::sync::Arc::new(WgcSession::start(handle, self.1.clone())?))
        }
    }

    /// Everything of Windows. `clock` gives the time of each picture. From here on Windows gives this program sizes in the screen's own pixels.
    pub fn platform(clock: Clock) -> Platform {
        crate::scaling::prepare_process();
        Platform {
            windows: Arc::new(WinWindowFinder::default()),
            frames: Arc::new(frame_source(clock)),
            permissions: Arc::new(crate::permissions::WinPermissions),
            overlay: || WinCanvas::new().map(|canvas| Box::new(canvas) as Box<dyn Canvas>),
        }
    }

    /// Takes the pictures of the game's window. `clock` gives the time of each.
    pub fn frame_source(clock: Clock) -> WinFrameSource {
        WinFrameSource::new(Box::new(Windows(WinWindowFinder::default(), clock.clone())), clock)
    }
}
