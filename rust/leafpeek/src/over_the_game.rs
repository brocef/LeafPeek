//! What `leafpeek run --overlay` needs to draw over the game.

use std::sync::Arc;

use host::joining::CoreLogs;
use host::screen::{self, Opens};
use overlay::Overlay;
use overlay::settings::OverlaySettings;
use server::page_link::{random, written};
use types::Json;

use crate::around::{Around, Ended};

/// What an overlay's screen is handed, but for what its buttons do.
pub fn screen_around(around: &Around, logs: &Arc<CoreLogs>, send: Box<dyn Fn(Json)>, opens: Box<dyn Opens>) -> screen::Around {
    let (now, ahead) = (around.now.clone(), around.ahead.clone());
    screen::Around {
        send,
        capture: None,
        opens,
        pixels: None,
        log: logs.clone(),
        clock: around.clock.clone(),
        time: Arc::new(move || now().seconds),
        ahead: Box::new(move |time| ahead(time)),
    }
}

/// `overlay.json` in the LeafPeek folder.
pub fn settings(around: &Around) -> Result<OverlaySettings, Ended> {
    let mark = random().map_err(|error| Ended(files::reason(&error)))?; // so that two overlays on one folder never write the same file
    Ok(OverlaySettings::read(around.shelf.files.clone(), &around.leafpeek.join("overlay.json"), python::start(&written(&mark), 8)))
}

/// The overlay's canvas on the game's window, on this computer.
pub fn over_the_game(platform: &system::Platform) -> Result<Overlay, Ended> {
    let canvas = (platform.overlay)().map_err(Ended)?;
    Ok(Overlay::new(platform.windows.clone(), canvas, true))
}
