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

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use std::path::Path;
    use std::sync::{Arc, Mutex};

    use engine::{GameWindow, Look, Picture};
    use files::Disk;
    use picture::Pixels;
    use system::{Rect, Size};

    use super::*;

    /// What the command prints of these looks at the game.
    fn printed(looks: impl IntoIterator<Item = (f64, Look)>) -> Vec<String> {
        let lines = Arc::new(Mutex::new(String::new()));
        let to = lines.clone();
        let out = Print(Arc::new(move |text: &str| to.lock().unwrap().push_str(text)));
        let mut printer = Printer { out, last: String::new(), count: DisplayModeCount::default() };
        for (time, look) in looks {
            printer.show(&Observation { time, look }, 0.0, LetterSet::Crossover);
        }
        let text = lines.lock().unwrap();
        text.lines().map(str::to_owned).collect()
    }

    fn look(name: &str) -> Look {
        let place = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/pictures").join(name);
        let pixels = frames::pictures::read(&Disk, &place).unwrap();
        let drawing = Size { width: pixels.width() as u32, height: pixels.height() as u32 };
        let screen = Rect { x: 0.0, y: 0.0, width: drawing.width.into(), height: drawing.height.into() };
        let window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen, drawing, frame: None };
        Look::Picture(Picture { window, pixels: Arc::<Pixels>::new(pixels), again: false, parts: None, surface: None })
    }

    const NOT_FOUND: &str = "no status bar found: it may be covered, or the game is not showing it";
    const OTHER_SIZE: &str = "the status bar is drawn at a size LeafPeek cannot read: try setting UI Size to Ideal in the game's options";

    #[test]
    fn a_ui_size_that_cannot_be_read_is_told_from_the_20th_picture_and_counted_anew_when_the_window_goes() {
        let other = look("scale-037-own-mac.png");
        let pictures = |from: u8, many: u8| (from..from + many).map(|n| (f64::from(n), other.clone())).collect::<Vec<_>>();
        assert_eq!(printed(pictures(0, 19)), [format!("    0.0 s  {NOT_FOUND}")]);
        let gone = (20.0, Look::Nothing { reason: CaptureReason::WindowGone, window: None });
        let all = printed(pictures(0, 20).into_iter().chain([gone]).chain(pictures(21, 1)));
        assert_eq!(all, [format!("    0.0 s  {NOT_FOUND}"), format!("   19.0 s  {OTHER_SIZE}"), format!("   21.0 s  {NOT_FOUND}")]);
    }

    #[test]
    fn a_game_without_a_status_bar_is_never_said_to_have_a_wrong_ui_size() {
        let without = look("none-049-own-mac.png");
        assert_eq!(printed((0..25_u8).map(|n| (f64::from(n), without.clone()))), [format!("    0.0 s  {NOT_FOUND}")]);
    }
}
