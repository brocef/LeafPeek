//! `leafpeek read`: what LeafPeek reads of the player's level, EXP, HP, MP, name and job, printed whenever it changes. Follows `leafpeek/tools/read.py`.

use std::collections::BTreeMap;

use engine::{CaptureReason, Observation};
use picture::LetterSet;
use reader::analysis::{Asked, analyse_in_steps};
use reader::display_mode::DisplayModeCount;
use reader::panels::Panel;
use reader::status_bar::StatusBar;
use types::{Reading, ToJson};

use crate::arguments::Given;
use crate::around::{Around, Done, Print};
use crate::events::said;
use crate::following::{self, Show};

/// The reasons after which the game was away, so that counting begins anew: `GONE` in `leafpeek/engine/loop.py`.
const GONE: [CaptureReason; 4] = [CaptureReason::WindowGone, CaptureReason::Minimized, CaptureReason::OffScreen, CaptureReason::StreamLost];

pub fn run(given: &Given, around: &Around) -> Done {
    following::run(given, around, &mut Printer { out: around.out.clone(), last: String::new(), count: DisplayModeCount::default() })
}

/// One line for a person. A value that could not be read is "unknown".
fn describe(readings: &BTreeMap<&'static str, Reading>) -> String {
    let all = |reason| !readings.is_empty() && readings.values().all(|reading| reading.reason == reason);
    if all("display_mode_unknown") {
        return "no status bar found: it may be covered, or the game is not showing it".to_owned();
    }
    if all("unsupported_display_mode") {
        return "the status bar is drawn at a size LeafPeek cannot read: try setting UI Size to Ideal in the game's options".to_owned();
    }
    let value = |name: &str| readings.get(name).and_then(|reading| reading.value.as_ref()).map(ToJson::to_json);
    let unknown = || "unknown".to_owned();
    let show = |name: &str| value(name).map_or_else(unknown, |value| said(&value));
    let exp = value("exp").and_then(|value| value.whole()).map_or_else(unknown, types::ui::format::exact_price);
    let percent = value("exp_percent").and_then(|value| value.number()).map_or_else(unknown, |percent| format!("{percent:.2}%"));
    format!(
        "level {}  EXP {exp} ({percent})  HP {}/{}  MP {}/{}  name {}  job {}",
        show("level"),
        show("hp"),
        show("hp_max"),
        show("mp"),
        show("mp_max"),
        show("character_name"),
        show("job")
    )
}

/// Prints a line only when it differs from the last one.
struct Printer {
    out: Print,
    last: String,
    /// The pictures in a row at a size that LeafPeek does not read, as the engine counts them.
    count: DisplayModeCount,
}

impl Printer {
    fn print(&mut self, at: Option<f64>, text: String) {
        if text != self.last {
            self.out.line(at.map_or_else(|| text.clone(), |at| format!("{at:7.1} s  {text}")));
            self.last = text;
        }
    }
}

impl Show for Printer {
    fn show(&mut self, seen: &Observation, start: f64, letters: LetterSet) {
        if let Some(picture) = seen.picture() {
            let panels: [&dyn Panel; 1] = [&StatusBar];
            let mut readings = analyse_in_steps(&picture.pixels, &Asked { browser: false, letters, kept: None, panels: &panels }, &mut |_| ()).readings;
            self.count.seen(&mut readings, (picture.pixels.height(), picture.pixels.width()));
            // Python prints no time before the start, which cannot come
            self.print(Some(seen.time - start).filter(|at| *at >= 0.0), describe(&readings));
            return;
        }
        let Some(reason) = seen.reason() else { return };
        if GONE.contains(&reason) {
            self.count.clear();
        }
        if seen.window().is_some() {
            self.print(None, format!("no picture: {}", reason.word()));
        }
    }
}
