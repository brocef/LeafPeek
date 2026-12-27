//! Starting plugins, talking to them, and surviving them. Follows `leafpeek/host/plugins.py`.

mod drawing;
mod manifest;
mod run;
mod running;

pub use drawing::Drawing;
pub use manifest::{Manifest, find};
pub use run::{Intake, Run, Start, Starts};
pub use running::{Collector, Events, Given, News, Plugins, Running};

/// The owner of the core's settings, so no plugin may have this name.
pub const CORE: &str = "core";
pub const PROTOCOL: u64 = 1;
/// Bytes in one message from a plugin.
pub const LONGEST: usize = 1_000_000;
/// What a plugin's `reads` may name.
pub const PANELS: [&str; 0] = [];
