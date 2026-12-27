//! What `leafpeek read` and `leafpeek events` share: following the running game or a recording in the terminal. Follows `leafpeek/tools/following.py`.

use std::sync::Arc;

use engine::Observation;
use engine::engine::choose_set;
use engine::inputs::{FrameInput, LocalCapture, Stopped};
use host::settings::{self, Value};
use picture::LetterSet;

use crate::arguments::Given;
use crate::around::{Around, Done};
use crate::words::FONT_SETS;

/// Is shown each observation, with the time that counts as 0 and the letters to read it with.
pub trait Show {
    fn show(&mut self, seen: &Observation, start: f64, letters: LetterSet);
}

/// `--font-set` when it is given, else the setting of that name, and `auto` when there is none or it cannot be used. Follows `font_set_setting`.
pub fn font_set(given: &Given, around: &Around) -> String {
    if let Some(given) = given.text("font_set") {
        return given.to_owned();
    }
    match around.setting("font_set") {
        Some(Value::Text(value)) if FONT_SETS.contains(&value.as_str()) => value,
        _ => "auto".to_owned(),
    }
}

/// How many pictures a second the player chose, or None without a choice that fits. Follows `rate_setting`.
fn rate(around: &Around) -> Option<f64> {
    let name = "pictures_per_second";
    let value = settings::core_setting(name)?.fit(&around.setting(name)?)?;
    match value {
        Value::Whole(number) => number.to_string().parse().ok(),
        Value::Float(number) => Some(number),
        _ => None,
    }
}

/// Follows the recording that is named, or else the running game.
pub fn run(given: &Given, around: &Around, show: &mut dyn Show) -> Done {
    let font_set = font_set(given, around);
    if let Some(name) = given.text("recording").filter(|name| !name.is_empty()) {
        let path = around.recording_path(name)?;
        return Ok(match crate::recordings::replay(&path, around) {
            Ok(replay) => follow(&replay, around, None, &font_set, &mut |seen, letters| show.show(seen, 0.0, letters)),
            Err(why) => said(around, &why),
        });
    }
    let (started, mut waiting) = ((around.clock)(), false);
    let platform = match (around.platform)() {
        Ok(platform) => platform,
        Err(why) => return Ok(said(around, &why)),
    };
    let source = LocalCapture::new(platform, rate(around), around.clock.clone());
    Ok(follow(&source, around, given.number("duration"), &font_set, &mut |seen, letters| {
        show.show(seen, started, letters);
        let none = seen.window().is_none();
        if none && !waiting {
            around.out.line("waiting for the game window");
        }
        waiting = none;
    }))
}

fn said(around: &Around, why: &str) -> i32 {
    around.out.line(format!("error: {why}"));
    1
}

fn follow(source: &dyn FrameInput, around: &Around, duration: Option<f64>, font_set: &str, show: &mut dyn FnMut(&Observation, LetterSet)) -> i32 {
    let started = (around.clock)();
    let (pause, asked) = (around.pause.clone(), around.asked);
    let stopped = Stopped::pausing(Arc::new(move |seconds| wait(seconds, &*pause, &|| asked.load(std::sync::atomic::Ordering::SeqCst))));
    let code = source.open().and_then(|()| {
        let letters = choose_set(font_set, source.pictures_from()); // a recording's computer is known once it is open
        while duration.is_none_or(|duration| (around.clock)() - started < duration) {
            let seen = source.next(&stopped);
            if around.is_asked() {
                around.out.line("\nstopped.");
                break;
            }
            let Some(seen) = seen? else { break };
            show(&seen, letters);
        }
        Ok(0)
    });
    source.close();
    code.unwrap_or_else(|why: String| said(around, &why))
}

/// Seconds after which a wait looks whether LeafPeek is asked to stop.
const LOOK: f64 = 0.1;

/// Waits so many seconds, or until LeafPeek is asked to stop.
pub fn wait(seconds: f64, pause: &(dyn Fn(f64) + Send + Sync), asked: &dyn Fn() -> bool) {
    let mut left = seconds;
    while left > LOOK && !asked() {
        pause(LOOK);
        left -= LOOK;
    }
    if !asked() {
        pause(left);
    }
}
