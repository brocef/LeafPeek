//! The title of the game's window, for `doctor`. The overlay reads no title (docs/design.md, section 5.3a).

use std::io;

use system::{GameWindow, WindowFinder};
use windows::Win32::UI::WindowsAndMessaging::InternalGetWindowText;

use crate::WinWindowFinder;
use crate::look::window as handle_of;

/// Finds the window as the plain finder does, and then asks for the title of that one window alone.
#[derive(Default)]
pub struct TitledFinder(pub WinWindowFinder);

impl WindowFinder for TitledFinder {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        Ok(self.0.find_game_window()?.map(titled))
    }

    fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>> {
        Ok(self.0.refresh(window)?.map(titled))
    }

    fn backing_scale(&self, window: &GameWindow) -> Option<f64> {
        self.0.backing_scale(window)
    }
}

/// Nothing is sent to the window: `InternalGetWindowText` reads what Windows keeps, while the usual function may send the window a message.
fn titled(window: GameWindow) -> GameWindow {
    let mut letters = [0; 512];
    // SAFETY: the call writes no more letters than there are places. Windows takes any number for a window here.
    let length = unsafe { InternalGetWindowText(handle_of(window.id), &mut letters) };
    let title = String::from_utf16_lossy(letters.get(..length.max(0) as usize).unwrap_or_default());
    GameWindow { title, ..window }
}
