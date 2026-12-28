//! Counts the pictures in a row in which the status bar is drawn at a scale LeafPeek does not read. Follows `DisplayModeCount` in
//! `leafpeek/builtin/status_bar.py`.

use std::collections::BTreeMap;

use types::Reading;

use crate::status_bar::{ANOTHER_SCALE, default_scales, four_digits};

/// Pictures in a row at another scale before the setting is called unsupported.
pub const PICTURES: u32 = 20;
/// Reasons that say nothing of the size: no bar in sight, or a picture sent in parts.
const NOT_SEEN: [&str; 3] = ["display_mode_unknown", "not_looked_for", "not_in_its_place"];
/// The text of the event `problem` when the interface has been drawn at a scale LeafPeek does not read for `PICTURES` pictures.
pub const NOTICE: &str = "LeafPeek cannot read the game at this UI Size. Try setting UI Size to Ideal in the game's options.";

/// What one picture changed. The notice itself stands in `DisplayModeCount::notice`.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Counted {
    /// The setting has just been called unsupported.
    pub began: bool,
    /// The notice given before no longer holds.
    pub ended: bool,
    /// The scales tried, when it began: for the log.
    pub scales: Vec<f64>,
}

/// One for each stream of pictures. A picture with nothing of the bar found, or in which it was not looked for, neither adds nor clears; the bar found
/// at its normal size, or a new picture size, clears.
#[derive(Default)]
pub struct DisplayModeCount {
    count: u32,
    size: Option<(usize, usize)>,
    given: bool,
}

impl DisplayModeCount {
    /// Counts a picture of this height and width, and turns the analysis's own reason into a public one in its readings.
    pub fn seen(&mut self, readings: &mut BTreeMap<&'static str, Reading>, (height, width): (usize, usize)) -> Counted {
        let mut found = Counted { ended: self.size != Some((height, width)) && self.clear(), ..Counted::default() };
        self.size = Some((height, width));
        let Some(level) = readings.get("level") else { return found };
        let reason = if level.value.is_none() { level.reason } else { "" };
        if reason == ANOTHER_SCALE {
            self.count += 1;
            if self.count >= PICTURES && !self.given {
                (self.given, found.began) = (true, true);
                for one in default_scales(width as i64, height as i64) {
                    let scale = four_digits(one.scale);
                    if !found.scales.contains(&scale) {
                        found.scales.push(scale);
                    }
                }
            }
        } else if !NOT_SEEN.contains(&reason) {
            found.ended = self.clear() || found.ended;
        }
        let public = if self.given { "unsupported_display_mode" } else { "display_mode_unknown" };
        for reading in readings.values_mut().filter(|reading| reading.reason == ANOTHER_SCALE) {
            *reading = Reading::none(public);
        }
        found
    }

    /// The notice given and still holding, or "".
    pub fn notice(&self) -> &'static str {
        if self.given { NOTICE } else { "" }
    }

    /// Starts again. Whether a notice was given, which no longer holds.
    pub fn clear(&mut self) -> bool {
        self.count = 0;
        std::mem::take(&mut self.given)
    }
}
