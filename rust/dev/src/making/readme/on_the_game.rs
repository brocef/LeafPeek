//! The real overlay, drawn on a covered picture of the real game. It is drawn into memory, without a window.

use std::cell::Cell;
use std::path::Path;
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};

use host::screen::{Around, Opens, Screen, Tells};
use host::targets::Answer;
use overlay::Ask;
use overlay::settings::OverlaySettings;
use picture::{Area, Pixels};
use system::place::Target;
use system::{Action, Event, Face, Shape};
use types::Json;

use super::FINE;
use super::scenes::{Covered, Scene};
use super::shown::{Shown, now};

/// The settings window's buttons, as `leafpeek run --overlay` has them. Nobody presses one.
struct Nowhere;

impl Opens for Nowhere {
    fn local(&self) -> bool {
        true
    }

    fn page(&self) -> bool {
        true
    }

    fn of(&self, _: &str, _: &str) -> Result<Answer, String> {
        Err("nobody opens anything in a picture".to_owned())
    }

    fn open(&self, _: Target, _: Tells) {}
}

struct Quiet;

impl host::given::CoreLog for Quiet {
    fn take(&self, line: host::given::Line) {
        eprintln!("{}", line.text);
    }
}

/// What the overlay draws for this view once its cards came to rest.
fn shapes(scene: &Scene, view: &Json) -> Result<Vec<Shape>, String> {
    let mut own = OverlaySettings::unkept();
    scene.hidden.iter().for_each(|plugin| own.shown.set(plugin, false));
    if let Some([width, height]) = view.get("picture").and_then(Json::list) {
        let size = format!("{}x{}", width.whole().unwrap_or(0), height.whole().unwrap_or(0));
        scene.placed.iter().for_each(|(plugin, place)| own.put(&size, plugin, *place));
    }
    let clock = Arc::new(AtomicU64::new(0)); // tenths of a second
    let ticks = clock.clone();
    let around = Around {
        send: Box::new(|_| ()),
        capture: Some(Box::new(|| ())),
        opens: Box::new(Nowhere),
        pixels: None,
        log: Arc::new(Quiet),
        clock: Arc::new(move || ticks.load(Ordering::SeqCst) as f64 / 10.0),
        time: Arc::new(|| now().seconds),
        ahead: Box::new(|_| Some(0)),
    };
    let mut screen = Screen::new(around, own);
    let pointer = Cell::new(None);
    let at = || pointer.get();
    let ask = Ask { measure: &width, pointer: &at };
    let mut found = Vec::new();
    for step in 0..80 {
        // The cards come to rest within a few seconds
        if step == 60
            && let Some(plugin) = scene.settings
        {
            screen.act(&Event::Pressed(Action::OpenSettings));
            screen.act(&Event::Pressed(Action::Window(system::WindowAction::Choose(plugin.to_owned()))));
        }
        found = screen.shapes(view, &[], &ask).map_err(|mistake| format!("the overlay cannot be drawn: {}: {}", mistake.kind, mistake.text))?;
        clock.fetch_add(1, Ordering::SeqCst);
    }
    Ok(found)
}

pub fn picture(scene: &Scene, shown: &Shown, recordings: &Path) -> Result<Pixels, String> {
    let shapes = shapes(scene, &shown.view().into())?;
    laid_on(&scene.covered(recordings)?, scene, shapes)
}

fn laid_on(game: &Covered, scene: &Scene, shapes: Vec<Shape>) -> Result<Pixels, String> {
    let game = game.pixels().view();
    let mut under = Pixels::by_rows(game.height() * FINE, game.width() * FINE, |row, into| {
        into.chunks_mut(FINE).zip(game.row(row / FINE)).for_each(|(pixels, one)| pixels.fill(*one));
    });
    let (mut flat, mut dialogs) = (Vec::new(), Vec::new());
    for shape in shapes {
        match shape {
            Shape::Dialog(dialog) => dialogs.push(dialog),
            Shape::ScrollArea(_) => {}
            Shape::Button(button) if !button.drawn.is_empty() => flat.extend(button.drawn),
            Shape::Button(_) => {} // Python's sample draws no button that has nothing of its own
            other => flat.push(other),
        }
    }
    let size = (under.width(), under.height());
    lay(&mut under, &canvas::shapes(flat, size)?, (0.0, 0.0));
    for dialog in dialogs {
        canvas::dialog(&dialog, |drawn, place| lay(&mut under, drawn, place))?;
    }
    let (left, top, right, bottom) = scene.part;
    Ok(under.view().cut(Area { top: top * FINE, left: left * FINE, height: (bottom - top) * FINE, width: (right - left) * FINE }).copied())
}

/// Lays what was drawn (its colours are already times their opacity) over the picture, with its corner at (x, y) of the game's picture.
fn lay(under: &mut Pixels, drawn: &Pixels<4>, (x, y): (f64, f64)) {
    let at = |place: f64| (place * FINE as f64).round_ties_even().max(0.0) as usize;
    for (row, from) in (at(y)..).zip(drawn.view().rows()) {
        for (pixel, [blue, green, red, opacity]) in under.row_mut(row).iter_mut().skip(at(x)).zip(from) {
            let keeps = 1.0 - f64::from(*opacity) / 255.0;
            for (value, own) in pixel.iter_mut().zip([blue, green, red]) {
                *value = (f64::from(*own) + f64::from(*value) * keeps + 0.5).floor().clamp(0.0, 255.0) as u8;
            }
        }
    }
}

fn width(text: &str, size: f64, face: Face, weight: u16) -> f64 {
    canvas::width(text, size, face, weight)
}

#[cfg(target_os = "macos")]
mod canvas {
    use mac_dev::{Content, in_memory, text_widths};
    use picture::Pixels;
    use system::{Dialog, Face, Shape};

    use super::FINE;

    const NO_ROOM: &str = "the Mac drew nothing";

    pub fn width(text: &str, size: f64, face: Face, weight: u16) -> f64 {
        text_widths([(text, face, weight, size)]).first().copied().unwrap_or(0.0)
    }

    pub fn shapes(shapes: Vec<Shape>, size: (usize, usize)) -> Result<Pixels<4>, String> {
        in_memory(Content::Shapes(shapes, (0.0, 0.0)), size, FINE as f64, 1).ok_or_else(|| NO_ROOM.to_owned())
    }

    /// The settings window, with the Mac overlay's own views, which are windows of their own on the game.
    pub fn dialog(dialog: &Dialog, mut lay: impl FnMut(&Pixels<4>, (f64, f64))) -> Result<(), String> {
        let mut view = |content: Content, (x, y, width, height): (f64, f64, f64, f64)| {
            let size = |length: f64| (length * FINE as f64).round_ties_even() as usize;
            let drawn = in_memory(content, (size(width), size(height)), FINE as f64, 1).ok_or(NO_ROOM)?;
            lay(&drawn, (x, y));
            Ok::<(), String>(())
        };
        view(Content::Dialog(dialog.clone()), (dialog.x, dialog.y, dialog.width, dialog.height))?;
        for shape in &dialog.contents {
            if let Shape::Button(button) = shape {
                view(Content::Button(button.clone()), (button.x, button.y, button.width, button.height))?;
            }
        }
        Ok(())
    }
}

#[cfg(not(target_os = "macos"))]
mod canvas {
    use picture::Pixels;
    use system::{Dialog, Face, Shape};

    pub const ONLY_ON_A_MAC: &str = "The overlay's pictures can be made only on a Mac.";

    pub fn width(_: &str, _: f64, _: Face, _: u16) -> f64 {
        0.0
    }

    pub fn shapes(_: Vec<Shape>, _: (usize, usize)) -> Result<Pixels<4>, String> {
        Err(ONLY_ON_A_MAC.to_owned())
    }

    pub fn dialog(_: &Dialog, _: impl FnMut(&Pixels<4>, (f64, f64))) -> Result<(), String> {
        Err(ONLY_ON_A_MAC.to_owned())
    }
}
