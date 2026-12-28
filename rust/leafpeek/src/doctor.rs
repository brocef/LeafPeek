//! `leafpeek doctor`: checks that taking pictures works, in plain words. Follows `leafpeek/tools/doctor.py`.

use std::path::Path;
use std::time::Duration;

use engine::engine::choose_set;
use picture::LetterSet;
use python::json::repr_text;
use system::{Platform, System};

use crate::arguments::Given;
use crate::around::{Around, Done, Ended};
use crate::events::general;
use crate::following;

const TIMED_CAPTURES: u32 = 20;
/// How long the system may take for a picture.
const PATIENCE: Duration = Duration::from_secs(5);

pub fn run(given: &Given, around: &Around) -> Done {
    let platform = match (around.platform)() {
        Ok(platform) => platform,
        Err(why) => {
            around.out.line(format!("error: {why}"));
            return Ok(1);
        }
    };
    let save = given.text("save").filter(|name| !name.is_empty()).map(|name| around.recording_path(name)).transpose()?;
    let found = doctor(&platform, save.as_deref(), &following::font_set(given, around), around);
    platform.frames.close();
    found
}

fn doctor(platform: &Platform, save: Option<&Path>, font_set: &str, around: &Around) -> Done {
    let out = &around.out;
    if let Some(missing) = platform.permissions.missing() {
        out.line(format!("screen recording: not allowed. {missing}"));
        if around.system == System::Mac {
            out.line("This command only looks. `leafpeek run` lets macOS ask you for it.");
        }
        return Ok(1);
    }
    out.line("screen recording: allowed");
    let Some(window) = platform.windows.find_game_window().map_err(|error| Ended(files::reason(&error)))? else {
        out.line("no game window found: open MapleStory Classic World and run this again");
        return Ok(1);
    };
    let screen = window.screen;
    out.line(format!("game window: {}, title {}, identifier {}", repr_text(&window.owner), repr_text(&window.title), window.id));
    out.line(format!("screen position: ({}, {}), size {} × {} (title bar left out)", general(screen.x), general(screen.y), general(screen.width), general(screen.height)));
    let scale = platform.windows.backing_scale(&window).filter(|scale| *scale != 0.0);
    out.line(format!("screen backing scale: {}", scale.map_or_else(|| "unknown".to_owned(), general)));
    out.line(format!("drawing size: {} × {}", window.drawing.width, window.drawing.height));
    let letters = match choose_set(font_set, Some(around.system).filter(|system| *system != System::Other)) {
        LetterSet::Crossover => "crossover",
        LetterSet::Windows => "windows",
    };
    out.line(format!("font set: {letters} ({})", if font_set == "auto" { "the letters of this computer" } else { "forced" }));
    let started = (around.clock)();
    let frame = match platform.frames.grab(&window, PATIENCE) {
        Ok(frame) => frame,
        Err(failure) => {
            let detail = if failure.detail.is_empty() { String::new() } else { format!(": {}", failure.detail) };
            out.line(format!("capture: no picture ({}{detail})", failure.reason.word()));
            return Ok(1);
        }
    };
    if let Some(save) = save
        && let Err(why) = crate::recordings::save_one(save, &window, &frame, started, around)
    {
        out.line(format!("error: {why}"));
        return Ok(1);
    }
    let (width, height) = (frame.pixels().width(), frame.pixels().height());
    let matches = (width, height) == (window.drawing.width as usize, window.drawing.height as usize);
    out.line(format!("captured: {width} × {height} ({})", if matches { "matches" } else { "does NOT match the drawing size" }));
    let mut times = Vec::new();
    for _ in 0..TIMED_CAPTURES {
        let started = (around.clock)();
        drop(platform.frames.grab(&window, PATIENCE));
        times.push((around.clock)() - started);
    }
    let (mean, slowest) = (1000.0 * python::sum(times.iter().copied()) / f64::from(TIMED_CAPTURES), 1000.0 * times.iter().copied().fold(0.0, f64::max));
    out.line(format!("{TIMED_CAPTURES} captures: mean {mean:.1} ms, slowest {slowest:.1} ms"));
    if let Some(save) = save {
        out.line(format!("saved {}", save.display()));
    }
    Ok(i32::from(!matches))
}
