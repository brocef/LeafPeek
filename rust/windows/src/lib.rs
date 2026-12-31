//! LeafPeek on Windows, as the overlay needs it: where the game's window is, the overlay's own windows, being asked to stop, opening an address, and the few things of files and ports
//! that Rust's own library lacks. It fulfils what the package `system` asks of an operating system. Follows `leafpeek/platform/win/`.
//!
//! Taking pictures, starting programs, https and the titles of windows are in the package `windows-dev`, which the overlay's own program must not hold.
//!
//! LeafPeek only looks: the window is found. Nothing is sent to the game, nothing else of it is read, no other program's process is
//! opened or asked about, and no key and no movement of the mouse is ever made (docs/design.md, section 2).
//!
//! `unsafe` marks a call whose correctness Rust cannot check by itself, which holds for most calls of a system. It is allowed in this package, in `mac` and in the two for developers
//! alone, and beside each use stands why it is right.

pub mod choose;
pub mod mouse;
pub mod paint;
pub mod stacking;

#[cfg(windows)]
mod canvas;
#[cfg(windows)]
pub mod console;
#[cfg(windows)]
pub mod details;
#[cfg(windows)]
pub mod disk;
#[cfg(windows)]
pub mod letters;
#[cfg(windows)]
pub mod look;
#[cfg(windows)]
pub mod open;
#[cfg(windows)]
mod own;
#[cfg(windows)]
pub mod ports;
#[cfg(windows)]
pub mod processes;
#[cfg(windows)]
pub mod scaling;

#[cfg(windows)]
pub use canvas::WinCanvas;
#[cfg(windows)]
pub use look::WinWindowFinder;
