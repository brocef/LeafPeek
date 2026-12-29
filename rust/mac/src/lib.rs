//! LeafPeek on a Mac: the game's window, pictures of it, drawing over it, the permission to do so, and starting programs. It fulfils what the package
//! `system` asks of an operating system. Follows `leafpeek/platform/mac/`, and `leafpeek/platform/posix.py`, which serves Linux too.
//!
//! LeafPeek only looks: the window is found and its picture is taken. Nothing is sent to the game, nothing else of it is read, and no key and no movement
//! of the mouse is ever made (docs/design.md, section 2).
//!
//! `unsafe` marks a call whose correctness Rust cannot check by itself, which holds for most calls of a system. It is allowed in this package and in
//! `windows` alone, and beside each use stands why it is right.

pub mod choose;
#[cfg(target_os = "macos")]
pub mod disk;
pub mod grab;
pub mod keeping;
#[cfg(target_os = "macos")]
pub mod memory;
pub mod opener;
pub mod permissions;
#[cfg(unix)]
pub mod posix;

#[cfg(target_os = "macos")]
pub mod canvas;
#[cfg(target_os = "macos")]
mod capture;
#[cfg(target_os = "macos")]
mod draw;
#[cfg(target_os = "macos")]
mod list;
#[cfg(target_os = "macos")]
pub mod probe;
#[cfg(all(target_os = "macos", feature = "lasting"))]
pub mod stream;
#[cfg(target_os = "macos")]
pub mod views;
#[cfg(target_os = "macos")]
pub mod web;

#[cfg(target_os = "macos")]
pub use here::{Content, MacCanvas, MacFrameSource, MacWindowFinder, in_memory, platform, text_widths};

#[cfg(target_os = "macos")]
mod here {
    use std::sync::Arc;

    use system::{Canvas, Clock, Platform};

    pub use crate::canvas::MacCanvas;
    pub use crate::capture::MacFrameSource;
    pub use crate::list::MacWindowFinder;
    use crate::permissions::MacPermissions;
    pub use crate::views::{Content, in_memory, text_widths};

    /// Everything of the Mac. `clock` gives the time of each frame.
    pub fn platform(clock: Clock) -> Platform {
        Platform {
            windows: Arc::new(MacWindowFinder),
            frames: Arc::new(MacFrameSource::new(clock)),
            permissions: Arc::new(MacPermissions),
            overlay: || MacCanvas::new().map(|canvas| Box::new(canvas) as Box<dyn Canvas>),
        }
    }
}
