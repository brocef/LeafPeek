//! Where the overlay's two windows lie among the others. No call of the system stands here. Follows `leafpeek/platform/win/stacking.py`.
//!
//! The overlay stays above the game when that is clicked, and below every window of another program that covers the game (docs/design.md, section 12.8). So
//! when nothing covers the game, both windows are topmost, which is Windows' word for windows that lie above all others. When something covers it, they
//! lie directly above the game.
//!
//! Hidden windows are passed over: they cover nothing, and Windows refuses to place ours beneath the game's own hidden windows for typing, which lie
//! directly above it. The overlay of another LeafPeek is passed over too: two that took each other for a cover would each go beneath the other at every
//! drawing.

use system::Rect;

/// By how many pixels each way a window must overlap the game's area to cover it.
const OVERLAP: f64 = 8.0;
/// The most windows that are looked at, since Windows' documentation warns that such a walk can go on forever.
pub const LONGEST: usize = 1000;

/// A window above the game, as Windows describes it.
#[derive(Debug, Clone, PartialEq)]
pub struct Above {
    pub handle: isize,
    /// One of the overlay's own.
    pub own: bool,
    /// Another LeafPeek's overlay. Never one of the overlay's own.
    pub overlay: bool,
    pub visible: bool,
    pub minimized: bool,
    pub cloaked: bool,
    pub click_through: bool,
    pub topmost: bool,
    /// None when Windows did not say.
    pub rect: Option<Rect>,
}

impl Above {
    fn covers(&self, game: &Rect) -> bool {
        let overlaps = |rect: &Rect| {
            let wide = (game.x + game.width).min(rect.x + rect.width) - game.x.max(rect.x);
            let high = (game.y + game.height).min(rect.y + rect.height) - game.y.max(rect.y);
            wide >= OVERLAP && high >= OVERLAP
        };
        self.is_other() && !self.minimized && !self.cloaked && !self.click_through && self.rect.as_ref().is_some_and(overlaps)
    }

    /// A window that can be seen and is no overlay.
    fn is_other(&self) -> bool {
        self.visible && !self.own && !self.overlay
    }
}

/// What is to be done. A window's number here is that of the first window above the game that can be seen and is no overlay.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Move {
    /// They lie where they should.
    Stay,
    /// Nothing covers the game: both topmost.
    Topmost,
    /// Directly beneath this window. A window becomes topmost, or no longer is, as the one that it is placed beneath.
    Beneath(isize),
    /// This window is topmost and the game is not. Beneath it ours become topmost too, and are then made ordinary, which puts them above all ordinary windows:
    /// directly above the game even after a click has raised it, and still beneath this one. Windows does nothing when a window that is ordinary already is
    /// made ordinary, so both steps are needed.
    BeneathThenOrdinary(isize),
}

/// The windows above `start`, the nearest first, or None when the walk did not reach the top: it took too long, met a window twice, or a window was gone
/// meanwhile. Then nothing is known of the windows beyond. `step` gives the window above one, and `exists` whether there still is one.
pub fn walk(start: isize, step: impl Fn(isize) -> Option<isize>, exists: impl Fn(isize) -> bool) -> Option<Vec<isize>> {
    let mut found = vec![start];
    let mut last = start;
    while let Some(next) = step(last) {
        if found.len() >= LONGEST || found.contains(&next) {
            return None;
        }
        found.push(next);
        last = next;
    }
    exists(last).then(|| found.split_off(1))
}

/// `above` are the windows above the game, the nearest first. `drawing` and `controls` are the overlay's two.
pub fn moved(above: &[Above], game: &Rect, game_topmost: bool, drawing: isize, controls: isize) -> Move {
    let ours = |windows: &mut dyn Iterator<Item = &Above>, topmost: Option<bool>| {
        let first: Vec<&Above> = windows.take(2).collect();
        matches!(first.as_slice(), [one, two] if (one.handle, two.handle) == (drawing, controls) && topmost.is_none_or(|topmost| two.topmost == topmost))
    };
    let other = above.iter().find(|window| window.is_other()).filter(|_| above.iter().any(|window| window.covers(game)));
    let Some(other) = other else {
        // Beside another LeafPeek's overlay only when it is needed, or each would go above the other at every drawing.
        let beside = above.iter().any(|window| window.overlay);
        return if beside && ours(&mut above.iter().filter(|window| window.own && window.topmost), None) { Move::Stay } else { Move::Topmost };
    };
    let topmost = other.topmost && game_topmost;
    if ours(&mut above.iter().filter(|window| window.own || window.visible && !window.overlay), Some(topmost)) {
        Move::Stay
    } else if other.topmost && !game_topmost {
        Move::BeneathThenOrdinary(other.handle)
    } else {
        Move::Beneath(other.handle)
    }
}
