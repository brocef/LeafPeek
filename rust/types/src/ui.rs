//! The parts and shapes that a plugin draws, on their way to a display (docs/plugins.md, "UI parts"; docs/displays.md). Follows
//! `leafpeek/host/ui_parts.py`.
//!
//! - `check` is the host's: strict. It refuses anything that it does not know, and turns today's rows and shapes into the new forms.
//! - `read` is the displays': lenient. It gives every part and shape with every field filled in, and never fails.
//! - `format` writes numbers, prices and times.

pub mod check;
pub mod format;
mod number;
mod read;

pub use number::Number;
pub use read::*;
