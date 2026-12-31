//! A macOS that tells no program which window belongs to which: the overlay then says so, and does not wait for the game without a word.

use std::io;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};

use system::{GameWindow, WindowFinder};

pub const NAMELESS: &str = "macOS does not tell the overlay which window is the game's. The overlay works from macOS 27 on; the page in your browser works without it.";

/// Finds the game's window as `finder` does, and calls `says` once when there is none and the system names no program at all.
///
/// Without the window nothing can be drawn, the dock neither: it stands on the game. So the sentence stands where the player started the overlay, and in the log.
pub struct Named<Says> {
    pub finder: Arc<dyn WindowFinder>,
    pub nameless: Arc<dyn Fn() -> bool + Send + Sync>,
    pub says: Says,
    pub said: AtomicBool,
}

impl<Says: Fn() + Send + Sync> WindowFinder for Named<Says> {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        let found = self.finder.find_game_window()?;
        if found.is_none() && !self.said.load(Ordering::SeqCst) && (self.nameless)() {
            self.said.store(true, Ordering::SeqCst);
            (self.says)();
        }
        Ok(found)
    }

    fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>> {
        self.finder.refresh(window)
    }

    fn backing_scale(&self, window: &GameWindow) -> Option<f64> {
        self.finder.backing_scale(window)
    }
}
