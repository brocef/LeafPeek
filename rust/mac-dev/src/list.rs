//! What the capture asks of macOS beside a picture: the list of windows, from the package `mac`, and the screens.

use objc2_core_graphics::{CGDisplayBounds, CGDisplayCopyDisplayMode, CGDisplayMode, CGGetActiveDisplayList};
use system::Rect;

pub use mac::list::{all_windows, window_info};

use crate::grab::Screen;

/// Every active screen.
pub(crate) fn screens() -> Vec<Screen> {
    let mut ids = [0; 16];
    let mut count = 0;
    // SAFETY: `ids` has room for the 16 numbers that the call may write at most, and both places live until it is over.
    let _ = unsafe { CGGetActiveDisplayList(ids.len() as u32, ids.as_mut_ptr(), &mut count) };
    let screen = |&id: &u32| {
        let place = CGDisplayBounds(id);
        let mode = CGDisplayCopyDisplayMode(id);
        let scale = mode.map_or(1.0, |mode| CGDisplayMode::pixel_width(Some(&mode)) as f64 / CGDisplayMode::width(Some(&mode)) as f64);
        Screen { place: Rect { x: place.origin.x, y: place.origin.y, width: place.size.width, height: place.size.height }, scale: scale.round_ties_even() as usize }
    };
    ids.iter().take(count as usize).map(screen).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn each_screen_has_a_size_and_a_scale() {
        assert!(screens().iter().all(|screen| screen.place.width > 0.0 && screen.place.height > 0.0 && (1..=3).contains(&screen.scale)));
    }
}
