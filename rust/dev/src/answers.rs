//! How long a picture's reading takes, step by step.

use std::time::Instant;

use picture::Pixels;
use reader::Kept;
use reader::panels::Panel;

use crate::reading;

/// How long one reading took.
pub struct Taken {
    pub seconds: f64,
    /// By the step's name.
    pub steps: Vec<(&'static str, f64)>,
}

/// Reads a picture against the clock.
pub fn timed(pixels: &Pixels, panels: &[&dyn Panel], browser: bool, letters: &str, memory: Option<&Kept>) -> Result<(Taken, types::Analysis), String> {
    let mut steps = Vec::new();
    let start = Instant::now();
    let mut last = start;
    let analysis = reading::read(pixels, panels, browser, letters, memory, &mut |step| {
        let now = Instant::now();
        steps.push((step, (now - last).as_secs_f64()));
        last = now;
    })?;
    Ok((Taken { seconds: start.elapsed().as_secs_f64(), steps }, analysis))
}
