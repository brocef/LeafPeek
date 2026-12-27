//! Recordings, for the commands that read or write one. The package for them is not written yet: until then each says so.

use std::path::Path;

use engine::inputs::Replay;
use system::{Frame, GameWindow};

use crate::around::Around;

const NOT_YET: &str = "this version of LeafPeek cannot read or write recordings yet";

/// The recording's observations, as fast as they can be read. The error is what `leafpeek read` prints behind "error: ".
pub fn replay(_path: &Path, _around: &Around) -> Result<Replay, String> {
    Err(NOT_YET.to_owned())
}

/// Writes a recording of one picture, for `leafpeek doctor --save`. `started`: just before the picture was taken, which is the recording's time 0.
pub fn save_one(_path: &Path, _window: &GameWindow, _frame: &Frame, _started: f64, _around: &Around) -> Result<(), String> {
    Err(NOT_YET.to_owned())
}
