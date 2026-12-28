//! Pictures of the game that are kept, sent and played again: recordings, clips, labels, and pictures that a browser sends as differences. Follows
//! `leafpeek/frames/`.
//!
//! Nothing here asks the system by itself for the time, for a file or for a log: each is handed in.

pub mod clips;
pub mod cutting;
pub mod debug;
mod failed;
mod gaps;
pub mod given;
pub mod guide;
pub mod keeping;
pub mod labelling;
pub mod labels;
pub mod parts;
pub mod pictures;
pub mod problem;
pub mod recording;
pub mod replay;
pub mod sampling;
pub mod shown;
mod waiting;

pub use given::{Local, Program, Tools};
pub use problem::Problem;
