//! The program `leafpeek-overlay`: it draws on the game what a page in the player's browser on the same computer reads (docs/displays.md, "The overlay for a page in
//! your browser"). It is the one program for a player's computer, and optional.
//!
//! **What it does not do, and holds no code for:** it takes no picture, records nothing, reads nothing of the game but where its window is, and speaks with no other
//! computer. Two things are opened, both in the player's browser and only from `opens`: its own small file that joins the page, and LeafPeek's issues page.
//!
//! Whoever adds a package to it, a place that opens something or a connection changes what players were promised (docs/design.md, section 2).

pub mod computer;
mod drawing;
mod join;
mod names;
pub mod opens;
mod page;
#[cfg(windows)]
mod ports;
pub mod start;
pub mod words;

pub use names::NAMELESS;
