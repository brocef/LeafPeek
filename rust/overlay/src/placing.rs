//! Where the overlay draws when a browser shares the game's window (docs/design.md, section 12.8, "a browser's share"). Follows `leafpeek/host/placing.py`.
//!
//! A browser's picture of a window holds its title bar, and nothing in the picture says how high that is. So the picture is laid on the window's whole
//! frame, as the system gives it, and only when its size is the frame's. A share of anything else says nothing of where the game is: then nothing is
//! drawn on the game, since a drawing in a wrong place marks the wrong thing. Nothing here asks a system or a clock.

use system::{GameWindow, Size};
use types::{Json, Object};

/// Pixels by which each side of the picture may differ from the frame's.
const NEAR: f64 = 2.0;
/// What to say of a share that cannot be placed.
const MONITOR: &str = "Share the game's window, not the whole screen.";
const TAB: &str = "Share the game's window, not a tab.";
const UNKNOWN: &str = "LeafPeek cannot tell what the browser shares. Share the game's window.";
const SIZE: &str = "The shared window is not the game's, or its size has just changed.";

/// The window to draw on.
#[derive(Debug, Clone, PartialEq)]
pub struct SharedPlace {
    /// The game's window with the picture's place and size; with a notice, the game's own.
    pub window: GameWindow,
    /// Not empty when the picture has no place; `bare` then gives what may be drawn.
    pub notice: &'static str,
    /// It can fit in a moment, as while the window is being resized.
    pub settling: bool,
}

/// Where the view's picture lies on the screen. `scale` is how many pixels the screen has for one unit of the window's places (2 on a Retina screen, 1 on
/// Windows), or None when it is not known.
pub fn place(window: &GameWindow, scale: Option<f64>, view: &Json) -> SharedPlace {
    let placed = |window: GameWindow| SharedPlace { window, notice: "", settling: false };
    let refused = |notice, settling| SharedPlace { window: window.clone(), notice, settling };
    let Some(drawing) = view.get("picture").and_then(size) else {
        return placed(window.clone()); // none has come yet
    };
    let share = view.get("share").filter(|share| !share.is_null());
    let Some(share) = share else {
        return placed(GameWindow { drawing, ..window.clone() }); // from no browser, or an older host's
    };
    match share.get("surface").and_then(Json::text) {
        Some("window") => {}
        Some("monitor") => return refused(MONITOR, false),
        Some("browser") => return refused(TAB, false),
        _ => return refused(UNKNOWN, false),
    }
    let near = |pixels: u32, units: f64, scale: f64| (f64::from(pixels) - units * scale).abs() <= NEAR;
    match (window.frame, scale) {
        (Some(frame), Some(scale)) if near(drawing.width, frame.width, scale) && near(drawing.height, frame.height, scale) => {
            placed(GameWindow { screen: frame, drawing, ..window.clone() })
        }
        _ => refused(SIZE, true),
    }
}

fn size(picture: &Json) -> Option<Size> {
    let [width, height] = picture.list()? else { return None };
    let side = |number: &Json| u32::try_from(number.whole()?).ok();
    Some(Size { width: side(width)?, height: side(height)? })
}

/// The view without all that was read, for a picture that has no place: the overlay then draws its dock alone, on the game's own window, and nothing moves
/// with what is read. `before_play` stays: the view is of the game as it is now, and without it the whole dock would come back for a moment while the
/// window is resized at the login. The settings window still lists the plugins; without a view, as before the first one, there are none.
pub fn bare(view: Option<&Json>, window: &GameWindow, scale: Option<f64>) -> Json {
    let scale = scale.filter(|&scale| scale != 0.0).unwrap_or(1.0);
    let mut bare = view.and_then(Json::object).cloned().unwrap_or_else(|| Object::new().with("scale", scale).with("plugins", Json::List(Vec::new())));
    let side = |pixels: u32| Json::from(i64::from(pixels));
    // The view's scale is in pixels of the picture, and the window is in units of the screen.
    let interface = bare.get("scale").and_then(Json::number).unwrap_or(1.0);
    let plugins = bare.get("plugins").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::object);
    let plugins = plugins.map(|plugin| Json::Object(plugin.clone().with("shapes", Json::List(Vec::new())).with("panel", Json::List(Vec::new())))).collect();
    bare.set("picture", Json::List(vec![side(window.drawing.width), side(window.drawing.height)]));
    bare.set("areas", Json::Object(Object::new()));
    for nothing in ["minimap_right", "minimap_bottom", "status_bar"] {
        bare.set(nothing, Json::Null);
    }
    bare.set("scale", (interface / scale).round_ties_even().max(1.0) as i64);
    bare.set("plugins", Json::List(plugins));
    Json::Object(bare)
}
