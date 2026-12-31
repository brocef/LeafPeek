//! For developers: how the game's window looks to macOS. It tells what the list of windows and ScreenCaptureKit say of every window that could be the
//! game's, and how large a picture of the game's window comes out at the size in points and in pixels. It only reads the list and takes pictures.
//! Follows `leafpeek/platform/mac/probe.py`, but for the picture by `CGWindowListCreateImage`, which Apple has withdrawn.
//!
//! It needs the game open and the permission to record the screen.

use std::fmt::Write;
use std::time::Duration;

use picture::Pixels;
use system::{Clock, WindowFinder};

use crate::capture::MacFrameSource;
use crate::choose::{WindowInfo, choose};
use crate::grab::{Asks, scale_at};
use crate::list;
use crate::titled::finder;

/// Of owners only: titles once matched a chat about the game.
const KEYWORDS: [&str; 3] = ["maplestory", "wine", "crossover"];

/// Everything that is known, as text for a person, and the pictures by their names.
pub fn told(clock: Clock) -> (String, Vec<(&'static str, Pixels)>) {
    let source = MacFrameSource::new(clock);
    let (mut text, mut pictures) = (String::new(), Vec::new());
    let mut line = |words: String| {
        let _ = writeln!(text, "{words}"); // writing into a text cannot fail
    };
    line(crate::posix::system_details());
    line(format!("screen recording permitted: {}", source.permitted()));
    let screens = source.screens();
    for screen in &screens {
        let place = screen.place;
        line(format!("  screen at ({}, {}), {} × {} points, {} pixels to a point", place.x, place.y, place.width, place.height, screen.scale));
    }
    let all = list::all_windows();
    let could_be = |info: &&WindowInfo| info.owner.as_ref().is_some_and(|owner| KEYWORDS.iter().any(|word| owner.to_lowercase().contains(word)));
    let windows: Vec<_> = all.iter().filter(could_be).collect();
    line(format!("\nwindow list: {} candidate window(s)", windows.len()));
    windows.iter().for_each(|info| line(format!("  {info:?}")));
    let game = choose(&all).and_then(|game| Some((game.clone(), all.iter().find(|info| info.number == i64::try_from(game.id).ok())?.bounds?)));
    let Some((game, bounds)) = game else {
        line("\nno window matches the game rule".to_owned());
        return (text, pictures);
    };
    let scale = scale_at(bounds, &screens);
    let id = game.id;
    let title = finder().refresh(&game).ok().flatten().unwrap_or(game).title;
    line(format!("\nlargest: id {id}, title {title:?}, {scale} pixels to a point"));
    for (label, scale) in [("at point size", 1.0), ("at pixel size", scale as f64)] {
        let shot = source.shot(id, (bounds.width * scale) as usize, (bounds.height * scale) as usize, Duration::from_secs(5));
        match shot.map_err(|failure| format!("{:?} {}", failure.reason, failure.detail)).and_then(|shot| Ok(shot.taken()?.pixels())) {
            Ok(pixels) => {
                line(format!("  ScreenCaptureKit capture {label}: {} × {} pixels", pixels.width(), pixels.height()));
                pictures.push((label, pixels));
            }
            Err(why) => line(format!("  ScreenCaptureKit capture {label}: failed: {why}")),
        }
    }
    (text, pictures)
}
