//! Where the overlay's two windows lie among the others. No call of the system stands here. Follows `leafpeek/platform/win/stacking.py`.
//!
//! The overlay stays above the game when that is clicked, and below every window of another program that covers the game (docs/design.md, section 12.8). So
//! when nothing covers the game, both windows are topmost, which is Windows' word for windows that lie above all others. When something covers it, they
//! lie directly above the game.
//!
//! Python made both topmost at every drawing while nothing covered the game, so that they rose above whatever topmost window had come meanwhile. Here that is done
//! only when they do not lie right: when one of them is not topmost or not in its order, or when another window above them touches the game's area. One that does
//! not touch it may stay above ours. The two do not meet, but its shadow, which Windows draws outside its place, may fall on the overlay.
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
            let (wide, high) = shared(rect, game);
            wide >= OVERLAP && high >= OVERLAP
        };
        self.is_other() && !self.minimized && !self.cloaked && !self.click_through && self.rect.as_ref().is_some_and(overlaps)
    }

    /// Whether anything of it may be seen over the game, so that ours have to rise above it: one pixel is enough, also of a window that lets clicks through. One
    /// whose place Windows did not say counts as well.
    fn touches(&self, game: &Rect) -> bool {
        let meets = |rect: &Rect| {
            let (wide, high) = shared(rect, game);
            wide > 0.0 && high > 0.0
        };
        self.is_other() && !self.minimized && !self.cloaked && self.rect.as_ref().is_none_or(meets)
    }

    /// A window that can be seen and is no overlay.
    fn is_other(&self) -> bool {
        self.visible && !self.own && !self.overlay
    }
}

/// How wide and how high the part is that both have; 0 or less when they do not meet.
fn shared(one: &Rect, other: &Rect) -> (f64, f64) {
    let wide = (one.x + one.width).min(other.x + other.width) - one.x.max(other.x);
    let high = (one.y + one.height).min(other.y + other.height) - one.y.max(other.y);
    (wide, high)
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
        // `ours` looks at the controls' style alone, so a window that is not topmost is left out before: both have to be.
        let in_place = ours(&mut above.iter().filter(|window| window.own && window.topmost), None);
        // Beside another LeafPeek's overlay nothing else is asked, or each would go above the other at every drawing.
        let beside = above.iter().any(|window| window.overlay);
        let below_another = || above.iter().skip_while(|window| window.handle != drawing).any(|window| window.touches(game));
        return if in_place && (beside || !below_another()) { Move::Stay } else { Move::Topmost };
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

#[cfg(test)]
mod tests {
    use super::*;

    const GAME: Rect = Rect { x: 100.0, y: 50.0, width: 800.0, height: 600.0 };
    const DRAWING: isize = 1;
    const CONTROLS: isize = 2;

    fn own(handle: isize) -> Above {
        Above { handle, own: true, overlay: false, visible: true, minimized: false, cloaked: false, click_through: false, topmost: true, rect: None }
    }

    /// Another program's topmost window at this place.
    fn other(x: f64, y: f64, width: f64, height: f64) -> Above {
        Above { own: false, rect: Some(Rect { x, y, width, height }), ..own(9) }
    }

    /// What is done with these windows above the game, the nearest first.
    fn with(above: &[Above]) -> Move {
        moved(above, &GAME, false, DRAWING, CONTROLS)
    }

    /// A window that shares one pixel with the game's area at its lower right corner: too little to cover the game.
    fn one_pixel() -> Above {
        other(899.0, 649.0, 300.0, 200.0)
    }

    #[test]
    fn in_place_with_nothing_else_over_the_game_nothing_moves() {
        assert_eq!(with(&[own(DRAWING), own(CONTROLS)]), Move::Stay);
        let below = [one_pixel(), Above { click_through: true, ..other(300.0, 300.0, 50.0, 50.0) }, Above { rect: None, ..one_pixel() }];
        for window in below {
            assert_eq!(with(&[window.clone(), own(DRAWING), own(CONTROLS)]), Move::Stay, "over the game, but below ours: {window:?}");
        }
        let over = other(300.0, 300.0, 50.0, 50.0);
        let unseen = [Above { visible: false, ..over.clone() }, Above { minimized: true, ..over.clone() }, Above { cloaked: true, ..over }];
        // They end or begin where the game does: left, right, above and below
        let edges = [other(0.0, 50.0, 100.0, 600.0), other(900.0, 50.0, 100.0, 600.0), other(100.0, 0.0, 800.0, 50.0), other(100.0, 650.0, 800.0, 50.0)];
        for window in unseen.into_iter().chain(edges).chain([other(900.0, 650.0, 10.0, 10.0), other(2000.0, 0.0, 300.0, 300.0)]) {
            assert_eq!(with(&[own(DRAWING), own(CONTROLS), window.clone()]), Move::Stay, "{window:?}");
            assert_eq!(with(&[own(DRAWING), window.clone(), own(CONTROLS)]), Move::Stay, "{window:?}");
        }
    }

    #[test]
    fn whatever_does_not_lie_right_is_put_on_top() {
        let ordinary = |handle| Above { topmost: false, ..own(handle) };
        let wrong: [(&str, &[Above]); 7] = [
            ("both below the game", &[]),
            ("the drawing below the game", &[own(CONTROLS)]),
            ("the controls below the game", &[own(DRAWING)]),
            ("exchanged", &[own(CONTROLS), own(DRAWING)]),
            ("the drawing is not topmost", &[ordinary(DRAWING), own(CONTROLS)]),
            ("the controls are not topmost", &[own(DRAWING), ordinary(CONTROLS)]),
            ("neither is topmost", &[ordinary(DRAWING), ordinary(CONTROLS)]),
        ];
        for (what, above) in wrong {
            assert_eq!(with(above), Move::Topmost, "{what}");
        }
        let through = Above { click_through: true, ..other(300.0, 300.0, 50.0, 50.0) };
        let ordinary = Above { topmost: false, ..one_pixel() };
        for window in [one_pixel(), other(0.0, 0.0, 101.0, 51.0), through, ordinary, Above { rect: None, ..one_pixel() }] {
            assert_eq!(with(&[own(DRAWING), own(CONTROLS), window.clone()]), Move::Topmost, "above ours: {window:?}");
            assert_eq!(with(&[own(DRAWING), window.clone(), own(CONTROLS)]), Move::Topmost, "between ours: {window:?}");
            // Also behind one that does not touch the game
            assert_eq!(with(&[own(DRAWING), own(CONTROLS), other(2000.0, 0.0, 300.0, 300.0), window.clone()]), Move::Topmost, "{window:?}");
        }
    }

    /// Else each of two overlays would go above the other at every drawing.
    #[test]
    fn beside_another_leafpeek_a_window_that_touches_the_game_moves_nothing() {
        let theirs = Above { own: false, overlay: true, ..own(7) };
        assert_eq!(with(&[own(DRAWING), own(CONTROLS), theirs.clone(), one_pixel()]), Move::Stay);
        assert_eq!(with(&[own(CONTROLS), own(DRAWING), theirs]), Move::Topmost);
    }
}
