//! Whether what the overlay drew still holds, so that the same shapes need not be drawn again. No call of the system stands here: `canvas` asks macOS, and this
//! decides. Each reason to draw again is one of `Why`.

use std::time::Duration;

use system::Rect;

/// After this the same shapes are drawn again in any case. LeafPeek cannot see everything that may spoil a window's picture, such as waking from sleep or another
/// colour profile; that macOS loses a picture then is only assumed. So an old or a spoiled picture is gone after this time at the latest.
pub const LASTS: Duration = Duration::from_secs(2);
/// By how many points a window may stand beside the place that was asked for, since macOS may round it.
const ROUNDED: f64 = 1.0;

/// One of the overlay's windows as macOS has it.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Window {
    pub place: Rect,
    /// Pixels to a point of the screen on which it stands.
    pub per_point: f64,
    pub visible: bool,
}

/// What macOS says of the main screen and of the windows in use, always in the same order.
#[derive(Debug, Clone, PartialEq)]
pub struct Seen {
    /// Places are counted from the main screen's bottom, so another height puts every window elsewhere.
    pub main_height: f64,
    pub windows: Vec<Window>,
}

/// What was so directly after the last drawing was handed over.
#[derive(Debug, Clone, PartialEq)]
pub struct Stood {
    /// Where each window was to stand.
    pub asked: Vec<Rect>,
    pub seen: Seen,
}

/// How the last drawing went.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Drawing {
    pub age: Duration,
    /// macOS did not give a font, a picture or a place to draw, or did not draw.
    pub lacked: bool,
    /// A window was to be drawn and has not been yet.
    pub waits: bool,
}

/// Why the shapes have to be shown again.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Why {
    /// Nothing is in sight: hidden, closed or never shown.
    NotShown,
    /// The main screen has another height.
    MainHeight,
    /// A window stands on a screen with other pixels to a point.
    PerPoint,
    /// A window does not stand where it stood.
    Elsewhere,
    /// macOS put a window elsewhere than it was asked to.
    NotAsAsked,
    NotVisible,
    /// `Drawing::lacked`.
    Lacked,
    /// `Drawing::waits`.
    NotDrawn,
    /// The last drawing is `LASTS` ago.
    Old,
}

/// The first reason to show the same shapes again; None while what was drawn holds.
pub fn again(then: &Stood, now: &Seen, drawing: Drawing) -> Option<Why> {
    let pairs = || then.seen.windows.iter().zip(&now.windows);
    let near = |asked: &Rect, place: &Rect| {
        let off = [asked.x - place.x, asked.y - place.y, asked.width - place.width, asked.height - place.height];
        off.iter().all(|off| off.abs() <= ROUNDED)
    };
    let as_many = then.asked.len() == then.seen.windows.len() && then.seen.windows.len() == now.windows.len();
    let reasons = [
        (then.seen.main_height != now.main_height, Why::MainHeight),
        (pairs().any(|(then, now)| then.per_point != now.per_point), Why::PerPoint),
        (!as_many || pairs().any(|(then, now)| then.place != now.place), Why::Elsewhere),
        (!then.asked.iter().zip(&then.seen.windows).all(|(asked, window)| near(asked, &window.place)), Why::NotAsAsked),
        (!now.windows.iter().all(|window| window.visible), Why::NotVisible),
        (drawing.lacked, Why::Lacked),
        (drawing.waits, Why::NotDrawn),
        (drawing.age >= LASTS, Why::Old),
    ];
    reasons.into_iter().find_map(|(holds, why)| holds.then_some(why))
}

#[cfg(test)]
mod tests {
    use super::*;

    const FRESH: Drawing = Drawing { age: Duration::from_millis(1999), lacked: false, waits: false };

    /// Two windows, the second at a place that macOS rounded by up to a point.
    fn stood() -> Stood {
        let one = Rect { x: 100.0, y: 200.0, width: 800.0, height: 600.0 };
        let two = Rect { x: 110.0, y: 700.0, width: 30.0, height: 20.0 };
        let asked = Rect { x: 110.6, y: 699.5, width: 31.0, height: 19.0 };
        Stood { asked: vec![one, asked], seen: Seen { main_height: 900.0, windows: [one, two].map(|place| Window { place, per_point: 2.0, visible: true }).to_vec() } }
    }

    /// What is seen when the second window is changed in this way.
    fn second(change: impl Fn(&mut Window)) -> Seen {
        let mut seen = stood().seen;
        seen.windows.iter_mut().skip(1).for_each(change);
        seen
    }

    #[test]
    fn what_was_drawn_holds_while_nothing_is_wrong() {
        assert_eq!(again(&stood(), &stood().seen, FRESH), None);
    }

    #[test]
    fn each_reason_alone_has_it_shown_again() {
        let then = stood();
        assert_eq!(again(&then, &Seen { main_height: 901.0, ..stood().seen }, FRESH), Some(Why::MainHeight));
        assert_eq!(again(&then, &second(|window| window.per_point = 1.0), FRESH), Some(Why::PerPoint));
        let moves: [fn(&mut Rect); 4] = [|place| place.x += 0.5, |place| place.y -= 0.5, |place| place.width += 0.5, |place| place.height -= 0.5];
        for moves in moves {
            assert_eq!(again(&then, &second(|window| moves(&mut window.place)), FRESH), Some(Why::Elsewhere));
        }
        assert_eq!(again(&then, &second(|window| window.visible = false), FRESH), Some(Why::NotVisible));
        assert_eq!(again(&then, &then.seen, Drawing { lacked: true, ..FRESH }), Some(Why::Lacked));
        assert_eq!(again(&then, &then.seen, Drawing { waits: true, ..FRESH }), Some(Why::NotDrawn));
        assert_eq!(again(&then, &then.seen, Drawing { age: LASTS, ..FRESH }), Some(Why::Old));
        let fewer = Seen { windows: then.seen.windows.iter().take(1).copied().collect(), ..stood().seen };
        assert_eq!(again(&then, &fewer, FRESH), Some(Why::Elsewhere));
    }

    /// It stands where it stood, and that was wrong from the first.
    #[test]
    fn a_window_that_macos_put_elsewhere_is_shown_again() {
        let moves: [fn(&mut Rect); 4] = [|asked| asked.x -= 1.7, |asked| asked.y += 1.6, |asked| asked.width += 0.1, |asked| asked.height -= 0.1];
        for moves in moves {
            let mut then = stood();
            then.asked.iter_mut().skip(1).for_each(moves);
            assert_eq!(again(&then, &then.seen, FRESH), Some(Why::NotAsAsked));
        }
    }
}
