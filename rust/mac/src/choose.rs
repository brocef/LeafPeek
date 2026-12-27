//! Which window is the game's, from what macOS says of all windows. No call of the system: `list` asks it. Follows `leafpeek/platform/mac/windows.py`,
//! whose first lines tell what was seen of the game's windows, and when.
//!
//! - Only the name of the application that owns a window counts. Titles do not: a chat about the game was once taken for the game.
//! - The application also has thin strips and a hidden window of 500 x 500. What is smaller than the game's smallest size is left out, and so is the
//!   launcher, by its exact size.
//! - The title bar is what a window is higher than one of the game's sizes.

use system::{GameWindow, Rect, Size};

const NAME: &str = "maplestory";
const SMALLEST: (f64, f64) = (800.0, 600.0);
/// The launcher's whole window.
const LAUNCHER: (f64, f64) = (802.0, 600.0);
const MOST_TITLE_BAR: f64 = 40.0;
/// Every size of a window that the game offers.
const GAME_SIZES: [(f64, f64); 10] =
    [(800.0, 600.0), (1024.0, 768.0), (1280.0, 720.0), (1366.0, 768.0), (1920.0, 1080.0), (1920.0, 1200.0), (2560.0, 1440.0), (2560.0, 1600.0), (2732.0, 1536.0), (3840.0, 2160.0)];
/// Two windows that share less than this many points across or down do not cover each other.
const LEAST_SHARED: f64 = 8.0;
/// The menu bar and the signs in it.
const MENU_LAYERS: [i64; 2] = [24, 25];
/// Above this lie the mouse pointer and the system's own signs, over everything.
const LAST_LAYER: i64 = 1000;

/// What LeafPeek reads of a window in macOS' list, and nothing more. A window may lack each of these.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct WindowInfo {
    pub number: Option<i64>,
    /// The name of the application.
    pub owner: Option<String>,
    /// The number of the application's process.
    pub process: Option<i64>,
    /// Hidden by macOS until screen recording is allowed.
    pub title: Option<String>,
    pub layer: Option<i64>,
    pub alpha: Option<f64>,
    pub on_screen: bool,
    /// With the title bar.
    pub bounds: Option<Rect>,
}

/// How high the title bar of a window of this size is; 0 in full screen, and while the window grows or shrinks.
fn title_bar(width: f64, height: f64) -> f64 {
    let above = |&(game_width, game_height): &(f64, f64)| {
        let bar = height.round_ties_even() - game_height;
        (width.round_ties_even() == game_width && bar > 0.0 && bar <= MOST_TITLE_BAR).then_some(bar)
    };
    GAME_SIZES.iter().find_map(above).unwrap_or(0.0)
}

/// The window as LeafPeek knows it, or None when macOS gave no number or no place for it.
pub fn window_from_info(info: &WindowInfo) -> Option<GameWindow> {
    let bounds = info.bounds?;
    let bar = title_bar(bounds.width, bounds.height);
    let (width, height) = (bounds.width.round_ties_even(), (bounds.height - bar).round_ties_even());
    Some(GameWindow {
        id: info.number?.try_into().ok()?,
        owner: info.owner.clone().unwrap_or_default(),
        title: info.title.clone().unwrap_or_default(),
        screen: Rect { x: bounds.x, y: bounds.y + bar, width, height },
        drawing: Size { width: width as u32, height: height as u32 },
        frame: Some(bounds),
    })
}

pub fn is_game(info: &WindowInfo) -> bool {
    let (width, height) = info.bounds.map_or((0.0, 0.0), |bounds| (bounds.width, bounds.height));
    info.owner.as_deref().unwrap_or_default().to_lowercase().contains(NAME)
        && width >= SMALLEST.0
        && height >= SMALLEST.1
        && (width.round_ties_even(), height.round_ties_even()) != LAUNCHER
}

/// The game's window among those of the list: the largest that can be it, and the first of equally large ones.
pub fn choose(infos: &[WindowInfo]) -> Option<GameWindow> {
    let area = |info: &WindowInfo| info.bounds.map_or(0.0, |bounds| bounds.width * bounds.height);
    let largest = infos.iter().filter(|info| is_game(info)).reduce(|best, info| if area(info) > area(best) { info } else { best })?;
    window_from_info(largest)
}

/// Whether a window of another program, among those above the game's, lies over it. `own` is the number of LeafPeek's process.
pub fn is_covered(game: &WindowInfo, above: &[WindowInfo], own: i64) -> bool {
    let Some(place) = game.bounds else { return false };
    above.iter().any(|info| {
        let Some(bounds) = info.bounds else { return false };
        let layer = info.layer.unwrap_or(0);
        let ours = info.process == Some(own) || info.process == game.process;
        let unseen = info.alpha == Some(0.0) || layer > LAST_LAYER;
        // It appears over a full screen while another program is active.
        let menu_bar = MENU_LAYERS.contains(&layer) && bounds.height <= MOST_TITLE_BAR;
        let shared = |from: f64, size: f64, other: f64, other_size: f64| (from + size).min(other + other_size) - from.max(other);
        !ours
            && !unseen
            && !menu_bar
            && shared(place.x, place.width, bounds.x, bounds.width) >= LEAST_SHARED
            && shared(place.y, place.height, bounds.y, bounds.height) >= LEAST_SHARED
    })
}

/// The scale of the screen on which the middle of the window lies. `screens` are AppKit's, with their scale: the main one first, and y counted upwards
/// from its bottom, while the list of windows counts down from its top. Follows `MacWindowFinder._backing_scale`.
pub fn backing_scale(window: &GameWindow, screens: &[(Rect, f64)]) -> Option<f64> {
    let main_height = screens.first()?.0.height;
    let x = window.screen.x + window.screen.width / 2.0;
    let y = main_height - (window.screen.y + window.screen.height / 2.0);
    let holds = |place: &Rect| place.x <= x && x < place.x + place.width && place.y <= y && y < place.y + place.height;
    screens.iter().find(|(place, _)| holds(place)).map(|&(_, scale)| scale)
}
