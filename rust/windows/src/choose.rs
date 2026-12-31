//! Which window is the game's, from what Windows says of a window. No call of the system: `look` asks it. Follows the first half of
//! `leafpeek/platform/win/windows.py`.
//!
//! - The game's window has the class `MapleStoryClass`. Only that counts, and not the title: on a Mac a chat about the game was once taken for the game.
//! - It is visible, not minimized, and at least as large inside as the game's smallest size. The largest wins.
//! - Places are in the screen's own pixels, and below 0 on a screen left of the main one.

use system::{CaptureReason, GameWindow, Rect, Size};

pub const GAME_CLASS: &str = "MapleStoryClass";
const SMALLEST: (f64, f64) = (800.0, 600.0);

/// What Windows says of one window at one moment.
#[derive(Debug, Clone, PartialEq)]
pub struct Seen {
    pub handle: u64,
    pub class: String,
    pub visible: bool,
    pub minimized: bool,
    /// Kept by Windows and drawn on no screen, as on another virtual desktop.
    pub cloaked: bool,
    /// The area where the game draws; without size while minimized.
    pub inside: Rect,
    /// Whether any screen shows any of it.
    pub on_screen: bool,
    /// The window as it is drawn, without the invisible border by which its size is changed: what a picture of it shows. None when Windows did not say.
    pub frame: Option<Rect>,
}

/// The game's window among those seen: the largest, and the first of equally large ones.
pub fn choose(seen: Vec<Seen>, class: &str) -> Option<Seen> {
    let area = |seen: &Seen| seen.inside.width * seen.inside.height;
    let fits = |seen: &Seen| seen.class == class && seen.visible && !seen.minimized && seen.inside.width >= SMALLEST.0 && seen.inside.height >= SMALLEST.1;
    seen.into_iter().filter(fits).reduce(|best, seen| if area(&seen) > area(&best) { seen } else { best })
}

/// Why there can be no picture of the window, or None. A window of another class is gone: Windows gives its number to a new one.
pub fn reason(seen: Option<&Seen>, class: &str) -> Option<(CaptureReason, &'static str)> {
    let Some(seen) = seen.filter(|seen| seen.class == class) else { return Some((CaptureReason::WindowGone, "")) };
    if seen.minimized {
        Some((CaptureReason::Minimized, ""))
    } else if seen.cloaked {
        Some((CaptureReason::OffScreen, "hidden by Windows"))
    } else if !seen.on_screen {
        Some((CaptureReason::OffScreen, ""))
    } else {
        None
    }
}

/// Without a title: only developers' programs read it (`titled` in `windows-dev`).
pub fn window_from(seen: &Seen) -> GameWindow {
    GameWindow {
        id: seen.handle,
        owner: seen.class.clone(),
        title: String::new(),
        screen: seen.inside,
        drawing: Size { width: seen.inside.width as u32, height: seen.inside.height as u32 },
        frame: seen.frame,
    }
}

/// The window as it is now, or None if it is gone. A minimized one keeps its last place, since it has none then.
pub fn refreshed(window: &GameWindow, seen: Option<&Seen>, class: &str) -> Option<GameWindow> {
    let seen = seen.filter(|seen| seen.class == class)?;
    Some(if seen.minimized { window.clone() } else { window_from(seen) })
}
