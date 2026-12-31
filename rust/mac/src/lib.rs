//! LeafPeek on a Mac: the game's window, drawing over it, being asked to stop, and a few small questions about files and the system. It fulfils part of what
//! the package `system` asks of an operating system. Follows `leafpeek/platform/mac/`, and `leafpeek/platform/posix.py`, which serves Linux too.
//!
//! **Nothing here takes a picture of the screen, asks for the permission to do so or speaks with the internet.** One program is started, the system's own
//! `/usr/bin/open`, to open an address in the player's browser (open.rs). The players' one program, the overlay, holds this package. What it must not hold is in
//! `mac-dev`, for developers.
//!
//! LeafPeek only looks: nothing is sent to the game, and no key and no movement of the mouse is ever made (docs/design.md, section 2). What it reads is macOS'
//! list of windows (list.rs): of each window that it asks for the number, the owner's name and process number, the title, the layer, how see-through it is,
//! whether it is on the screen, and its place. macOS gives titles only to a program that may take pictures of the screen. The players' overlay is not given out
//! before titles are in `mac-dev` alone.
//!
//! `unsafe` marks a call whose correctness Rust cannot check by itself, which holds for most calls of a system. It is allowed in this package, in `windows`,
//! and in the two for developers beside them alone, and beside each use stands why it is right.

pub mod choose;
#[cfg(target_os = "macos")]
pub mod disk;
pub mod keeping;
#[cfg(unix)]
pub mod posix;

#[cfg(target_os = "macos")]
pub mod canvas;
#[cfg(target_os = "macos")]
mod draw;
#[cfg(target_os = "macos")]
pub mod list;
#[cfg(target_os = "macos")]
pub mod open;
#[cfg(target_os = "macos")]
pub mod views;

#[cfg(target_os = "macos")]
pub use canvas::MacCanvas;
#[cfg(target_os = "macos")]
pub use list::MacWindowFinder;
#[cfg(target_os = "macos")]
pub use views::{Content, in_memory, text_widths};
