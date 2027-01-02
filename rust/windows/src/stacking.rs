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
//! Another program can have a see-through window over the whole game that lets clicks through and puts itself on top again and again. Two that both insist change places
//! many times a second, and the overlay flickers. `Contest` ends that: ours rise above such a window once, and then leave it where it is.
//!
//! Hidden windows are passed over: they cover nothing, and Windows refuses to place ours beneath the game's own hidden windows for typing, which lie
//! directly above it. The overlay of another LeafPeek is passed over too: two that took each other for a cover would each go beneath the other at every
//! drawing.

use std::time::{Duration, Instant};

use system::Rect;

/// By how many pixels each way a window must overlap the game's area to cover it.
const OVERLAP: f64 = 8.0;
/// The most windows that are looked at, since Windows' documentation warns that such a walk can go on forever.
pub const LONGEST: usize = 1000;

/// Between two times that ours rise above windows that let clicks through, whichever those are: a program may make its window anew again and again.
const RESTS: Duration = Duration::from_secs(10);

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

fn first_two<'a>(windows: &mut dyn Iterator<Item = &'a Above>) -> Option<(&'a Above, &'a Above)> {
    Some((windows.next()?, windows.next()?))
}

/// Whether both of ours are topmost and in their order.
fn both_topmost(above: &[Above], drawing: isize, controls: isize) -> bool {
    first_two(&mut above.iter().filter(|window| window.own && window.topmost)).is_some_and(|(one, two)| (one.handle, two.handle) == (drawing, controls))
}

/// The windows above the drawing that touch the game's area.
fn over<'a>(above: &'a [Above], game: &'a Rect, drawing: isize) -> impl Iterator<Item = &'a Above> {
    above.iter().skip_while(move |window| window.handle != drawing).filter(|window| window.touches(game))
}

/// What is remembered of the windows that let clicks through and touch the game, so that ours do not strive with them for the top.
#[derive(Debug, Default)]
pub struct Contest {
    /// Those above the game for which ours have risen already. One that is gone or hidden is forgotten.
    known: Vec<isize>,
    /// When ours last rose while there was such a window.
    rose: Option<Instant>,
}

impl Contest {
    /// What is to be done instead of `decided`, which is what `moved` says of the same windows. Where both of ours are topmost and in order, and only windows that let
    /// clicks through lie above them, ours rise once for each that is new, and at most once in `RESTS`. All else stays as decided.
    pub fn eased(&mut self, decided: Move, above: &[Above], game: &Rect, (drawing, controls): (isize, isize), now: Instant) -> Move {
        let through: Vec<isize> = above.iter().filter(|window| window.click_through && window.touches(game)).map(|window| window.handle).collect();
        self.known.retain(|handle| through.contains(handle));
        if decided != Move::Topmost {
            return decided;
        }
        if both_topmost(above, drawing, controls) && over(above, game, drawing).all(|window| window.click_through) {
            let is_new = over(above, game, drawing).any(|window| !self.known.contains(&window.handle));
            let rested = self.rose.is_none_or(|rose| now.saturating_duration_since(rose) >= RESTS);
            if !(is_new && rested) {
                return Move::Stay;
            }
        }
        if !through.is_empty() {
            (self.known, self.rose) = (through, Some(now));
        }
        decided
    }
}

/// `above` are the windows above the game, the nearest first. `drawing` and `controls` are the overlay's two.
pub fn moved(above: &[Above], game: &Rect, game_topmost: bool, drawing: isize, controls: isize) -> Move {
    let ours = |windows: &mut dyn Iterator<Item = &Above>, topmost: bool| {
        first_two(windows).is_some_and(|(one, two)| (one.handle, two.handle) == (drawing, controls) && two.topmost == topmost)
    };
    let other = above.iter().find(|window| window.is_other()).filter(|_| above.iter().any(|window| window.covers(game)));
    let Some(other) = other else {
        // Beside another LeafPeek's overlay nothing else is asked, or each would go above the other at every drawing.
        let beside = above.iter().any(|window| window.overlay);
        let below_another = || over(above, game, drawing).next().is_some();
        return if both_topmost(above, drawing, controls) && (beside || !below_another()) { Move::Stay } else { Move::Topmost };
    };
    let topmost = other.topmost && game_topmost;
    if ours(&mut above.iter().filter(|window| window.own || window.visible && !window.overlay), topmost) {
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

    /// Another program's window over the whole game that lets clicks through.
    fn through(handle: isize) -> Above {
        Above { handle, click_through: true, rect: Some(GAME), ..other(0.0, 0.0, 0.0, 0.0) }
    }

    /// Looks at the windows as the overlay does, at these milliseconds after the start.
    struct Looks(Contest, Instant);

    impl Looks {
        fn new() -> Self {
            Self(Contest::default(), Instant::now())
        }

        fn at(&mut self, after: u64, above: &[Above]) -> Move {
            self.0.eased(with(above), above, &GAME, (DRAWING, CONTROLS), self.1 + Duration::from_millis(after))
        }

        /// How often ours rise when they look every 125 ms until `end`, and each time find this above them.
        fn rises(&mut self, (begin, end): (u64, u64), mut theirs: impl FnMut(u64) -> Above) -> usize {
            (begin..end).step_by(125).filter(|&after| self.at(after, &[own(DRAWING), own(CONTROLS), theirs(after)]) == Move::Topmost).count()
        }
    }

    #[test]
    fn above_a_window_that_lets_clicks_through_and_insists_ours_rise_once() {
        let mut looks = Looks::new();
        assert_eq!(looks.rises((0, 60_000), |_| through(5)), 1);
        // For one look ours lie above it, and then it is back
        assert_eq!(looks.at(60_000, &[through(5), own(DRAWING), own(CONTROLS)]), Move::Stay);
        assert_eq!(looks.rises((60_125, 90_000), |_| through(5)), 0);
        // Between ours
        assert_eq!(looks.at(90_000, &[own(DRAWING), through(5), own(CONTROLS)]), Move::Stay);
        // Another beside it
        let both = [own(DRAWING), own(CONTROLS), through(5), through(6)];
        assert_eq!([looks.at(90_125, &both), looks.at(90_250, &both), looks.at(200_000, &both)], [Move::Topmost, Move::Stay, Move::Stay]);
    }

    #[test]
    fn one_that_goes_and_comes_again_is_a_new_one_and_never_twice_within_the_rest() {
        let (mut looks, rest) = (Looks::new(), RESTS.as_millis() as u64);
        let (theirs, alone) = ([own(DRAWING), own(CONTROLS), through(5)], [own(DRAWING), own(CONTROLS)]);
        assert_eq!(looks.at(0, &theirs), Move::Topmost);
        assert_eq!(looks.at(500, &[own(DRAWING), own(CONTROLS), Above { visible: false, ..through(5) }]), Move::Stay);
        assert_eq!(looks.at(1000, &theirs), Move::Stay);
        assert_eq!(looks.at(rest - 1, &theirs), Move::Stay);
        assert_eq!(looks.at(rest, &theirs), Move::Topmost); // it lies there still, and ours have not risen since it came
        assert_eq!(looks.at(3 * rest, &alone), Move::Stay);
        assert_eq!([looks.at(4 * rest, &theirs), looks.at(4 * rest + 125, &theirs)], [Move::Topmost, Move::Stay]);
        // A new window at every look
        assert_eq!(Looks::new().rises((0, 60_000), |after| through(100 + after as isize)), 6);
    }

    #[test]
    fn what_does_not_lie_right_is_put_right_at_once_also_beside_such_a_window() {
        let ordinary = |handle| Above { topmost: false, ..own(handle) };
        let mut looks = Looks::new();
        assert_eq!(looks.at(0, &[own(DRAWING), own(CONTROLS), through(5)]), Move::Topmost);
        let wrong = [
            vec![through(5)],
            vec![own(CONTROLS), own(DRAWING), through(5)],
            vec![own(DRAWING), ordinary(CONTROLS), through(5)],
            vec![ordinary(DRAWING), own(CONTROLS), through(5)],
        ];
        for (at, above) in wrong.iter().enumerate() {
            assert_eq!(looks.at(125 * (at as u64 + 1), above), Move::Topmost, "{above:?}");
        }
        // Put right is risen too: no further time follows
        let mut looks = Looks::new();
        assert_eq!(looks.at(0, &[through(5)]), Move::Topmost);
        assert_eq!(looks.rises((125, 60_000), |_| through(5)), 0);
    }

    #[test]
    fn a_window_that_takes_clicks_is_met_as_before_whatever_else_lies_there() {
        let mut looks = Looks::new();
        let touches = [own(DRAWING), own(CONTROLS), through(5), one_pixel()];
        let covers = [own(DRAWING), own(CONTROLS), through(5), other(300.0, 300.0, 50.0, 50.0)];
        for after in [0, 125, 250] {
            assert_eq!(looks.at(after, &touches), Move::Topmost);
            assert_eq!(looks.at(after, &covers), with(&covers));
            assert!(!matches!(with(&covers), Move::Stay | Move::Topmost));
        }
        // The game topmost itself, and another LeafPeek beside ours
        let decided = moved(&covers, &GAME, true, DRAWING, CONTROLS);
        assert_eq!(looks.0.eased(decided, &covers, &GAME, (DRAWING, CONTROLS), looks.1), decided);
        let theirs = Above { own: false, overlay: true, ..own(7) };
        assert_eq!(looks.at(375, &[own(DRAWING), own(CONTROLS), theirs, through(5)]), Move::Stay);
    }

    /// Else each of two overlays would go above the other at every drawing.
    #[test]
    fn beside_another_leafpeek_a_window_that_touches_the_game_moves_nothing() {
        let theirs = Above { own: false, overlay: true, ..own(7) };
        assert_eq!(with(&[own(DRAWING), own(CONTROLS), theirs.clone(), one_pixel()]), Move::Stay);
        assert_eq!(with(&[own(CONTROLS), own(DRAWING), theirs]), Move::Topmost);
    }
}
