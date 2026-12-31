//! LeafPeek on a Mac, for developers' programs alone: all of the package `mac`, and what the players' one program, the overlay, must not hold. That is taking
//! pictures of the game's window and the permission to do so, https, how much memory and room on a disk is left, the title of the game's window, and starting programs.
//!
//! LeafPeek only looks: a picture of the window is taken, and nothing is sent to the game (docs/design.md, section 2). For `unsafe` the same holds as in `mac`.
//!
//! What `mac` holds has its old place here too, so `crate::choose` is `mac::choose`. `list` and `posix` are those of `mac` with something added.

pub use mac::*;

pub mod grab;
#[cfg(target_os = "macos")]
pub mod memory;
pub mod opener;
pub mod permissions;
#[cfg(unix)]
mod processes;

#[cfg(target_os = "macos")]
mod capture;
#[cfg(target_os = "macos")]
pub mod disk;
#[cfg(target_os = "macos")]
pub mod list;
#[cfg(target_os = "macos")]
pub mod probe;
#[cfg(all(target_os = "macos", feature = "lasting"))]
pub mod stream;
pub mod titled;
#[cfg(target_os = "macos")]
pub mod web;

#[cfg(unix)]
pub mod posix {
    pub use mac::posix::*;

    pub use crate::processes::PosixProcesses;
}

#[cfg(target_os = "macos")]
pub use here::{MacFrameSource, platform};

#[cfg(target_os = "macos")]
mod here {
    use std::sync::Arc;

    use system::{Canvas, Clock, Platform};

    use crate::MacCanvas;
    pub use crate::capture::MacFrameSource;
    use crate::permissions::MacPermissions;

    /// Everything of the Mac. `clock` gives the time of each frame.
    pub fn platform(clock: Clock) -> Platform {
        Platform {
            windows: Arc::new(crate::titled::finder()),
            frames: Arc::new(MacFrameSource::new(clock)),
            permissions: Arc::new(MacPermissions),
            overlay: || MacCanvas::new().map(|canvas| Box::new(canvas) as Box<dyn Canvas>),
        }
    }
}
