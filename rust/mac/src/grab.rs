//! Taking a picture of the game's window, step by step: whether it can be taken, how large, and what is done with it. No call of the system: `capture`
//! makes them, and here they are the trait `Asks`. Follows `leafpeek/platform/mac/capture.py`, and `cgimage_to_bgr` in `_bridge.py`.
//!
//! The game draws at the window's size in points. On a Retina screen macOS shows each of its pixels as a block of 2 x 2, and the blocks can start half a
//! point off, so a picture at the size in points mixes neighbours. The window is therefore pictured at the screen's own size, and one pixel of each block
//! is kept.

use std::time::Duration;

use picture::{Area, Pixels};
use system::{CaptureFailure, CaptureReason, Frame, GameWindow, Rect};

use crate::choose::{WindowInfo, window_from_info};

/// What is asked of macOS for a picture.
pub trait Asks {
    /// Whether screen recording is allowed. Asking shows the player nothing.
    fn permitted(&self) -> bool;
    fn window(&self, id: u64) -> Option<WindowInfo>;
    fn screens(&self) -> Vec<Screen>;
    /// A picture of this window alone, with its title bar, so many pixels large.
    fn shot(&self, id: u64, width: usize, height: usize, timeout: Duration) -> Result<Shot, CaptureFailure>;
}

/// A picture as macOS gives it, and when it came.
pub struct Shot {
    pub bytes: Vec<u8>,
    pub height: usize,
    pub width: usize,
    pub bytes_per_row: usize,
    pub bits_per_pixel: usize,
    /// How the bytes of a pixel are arranged, as Core Graphics writes it (`CGBitmapInfo`).
    pub arranged: u32,
    pub time: f64,
}

/// Where the window is now, and how it is pictured there.
#[derive(Clone)]
pub(crate) struct Placed {
    bounds: Rect,
    current: GameWindow,
    scale: usize,
}

impl Placed {
    /// Or why the window cannot be pictured.
    pub(crate) fn of(macos: &impl Asks, window: &GameWindow) -> Result<Self, CaptureFailure> {
        if !macos.permitted() {
            return Err(CaptureFailure::new(CaptureReason::PermissionMissing, "Screen Recording is not allowed"));
        }
        let (info, screens) = (macos.window(window.id), macos.screens());
        if let Some(reason) = reason_without_capture(info.as_ref(), &screens) {
            return Err(CaptureFailure::new(reason, ""));
        }
        let gone = || CaptureFailure::new(CaptureReason::WindowGone, "");
        let info = info.ok_or_else(gone)?;
        let (bounds, current) = (info.bounds.ok_or_else(gone)?, window_from_info(&info).ok_or_else(gone)?);
        Ok(Self { bounds, current, scale: scale_at(bounds, &screens) })
    }

    /// The width and the height, in pixels, of a picture of the whole window.
    pub(crate) fn size(&self) -> (usize, usize) {
        let side = |points: f64| points.round_ties_even() as usize * self.scale;
        (side(self.bounds.width), side(self.bounds.height))
    }

    #[cfg(all(target_os = "macos", feature = "lasting"))] // for `stream` alone
    pub(crate) fn window(&self) -> &GameWindow {
        &self.current
    }

    /// Whether a picture of the window has the same size as at another moment, and the game's drawing the same place and size in it.
    #[cfg(all(target_os = "macos", feature = "lasting"))]
    pub(crate) fn is_as_large_as(&self, other: &Self) -> bool {
        let inside = |placed: &Self| (placed.size(), placed.current.drawing, placed.current.screen.y - placed.bounds.y);
        self.scale == other.scale && inside(self) == inside(other)
    }

    pub(crate) fn frame(self, shot: &Shot) -> Result<Frame, CaptureFailure> {
        let failed = |detail: String| CaptureFailure::new(CaptureReason::Failed, detail);
        // Python lets this one error through to its caller; here it is a reason like the others.
        let pixels = shot.pixels().map_err(failed)?;
        let pixels = drawing_area(&game_pixels(pixels, self.scale), &self.current, self.bounds).map_err(failed)?;
        Frame::new(pixels, shot.time, self.current).map_err(|error| failed(error.to_string()))
    }
}

/// One picture of the area where the game draws, or why there is none. Follows `MacFrameSource.grab`.
pub fn grab(macos: &impl Asks, window: &GameWindow, timeout: Duration) -> Result<Frame, CaptureFailure> {
    let placed = Placed::of(macos, window)?;
    let (width, height) = placed.size();
    let shot = macos.shot(window.id, width, height, timeout)?;
    placed.frame(&shot)
}

/// Why macOS gave no picture between two looks.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Missed {
    Failed,
    TooLate,
}

/// One more picture of `window`, which the last look showed. `shot` takes it, so many pixels wide and high: `Asks::shot`, the looks' own way, is not used.
/// It has failed also when the game draws at another size by now, since what is read of such a picture does not belong to that look. The size is asked for
/// once more after the picture: macOS scales a window that changed meanwhile into the size that was asked for. That is one more question about this one
/// window, as before each picture, and no search.
pub fn peek(macos: &impl Asks, window: &GameWindow, shot: impl FnOnce(usize, usize) -> Result<Shot, Missed>) -> Result<Frame, Missed> {
    let placed = Placed::of(macos, window).ok().filter(|placed| placed.current.drawing == window.drawing).ok_or(Missed::Failed)?;
    let (width, height) = placed.size();
    let shot = shot(width, height)?;
    let size = |bounds: Rect| (bounds.width, bounds.height);
    if macos.window(window.id).and_then(|info| info.bounds).map(size) != Some(size(placed.bounds)) {
        return Err(Missed::Failed);
    }
    placed.frame(&shot).map_err(|_| Missed::Failed)
}

/// A screen: its place in points from the top left corner of the main one, and how many of its pixels make a point (2 on a Retina screen).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Screen {
    pub place: Rect,
    pub scale: usize,
}

/// Why the window cannot be pictured, judged from the list of windows alone; None when it can be tried.
pub fn reason_without_capture(info: Option<&WindowInfo>, screens: &[Screen]) -> Option<CaptureReason> {
    let Some(info) = info else { return Some(CaptureReason::WindowGone) };
    if !info.on_screen {
        return Some(CaptureReason::Minimized);
    }
    let seen = |bounds: Rect, Screen { place, .. }: &Screen| {
        bounds.x < place.x + place.width && bounds.x + bounds.width > place.x && bounds.y < place.y + place.height && bounds.y + bounds.height > place.y
    };
    match info.bounds {
        Some(bounds) if screens.iter().any(|screen| seen(bounds, screen)) => None,
        _ => Some(CaptureReason::OffScreen),
    }
}

/// The scale of the screen that most of the window is on, the first of equal ones; 1 without a screen.
///
/// ScreenCaptureKit is not asked, since it goes on giving the old screen's scale after the window was dragged to another one.
pub fn scale_at(bounds: Rect, screens: &[Screen]) -> usize {
    let shared = |Screen { place, .. }: &Screen| {
        let across = (bounds.x + bounds.width).min(place.x + place.width) - bounds.x.max(place.x);
        let down = (bounds.y + bounds.height).min(place.y + place.height) - bounds.y.max(place.y);
        across.max(0.0) * down.max(0.0)
    };
    screens.iter().reduce(|best, screen| if shared(screen) > shared(best) { screen } else { best }).map_or(1, |screen| screen.scale)
}

/// The game's own pixels from a picture with `scale` pixels to a point. On a Retina screen each of them is a block of 2 x 2, which can start on an even
/// or an odd pixel, separately across and down: where neighbours are equal more often.
pub fn game_pixels(picture: Pixels, scale: usize) -> Pixels {
    if scale != 2 {
        return picture;
    }
    let view = picture.view();
    let mut across = Pairs::default();
    view.rows().step_by(16).for_each(|row| across.count(row.iter()));
    let mut down = Pairs::default();
    for column in (0..view.width()).step_by(16) {
        down.count(view.rows().filter_map(|row| row.get(column)));
    }
    let (left, top) = (usize::from(across.start_on_odd()), usize::from(down.start_on_odd()));
    let (height, width) = (view.height().saturating_sub(top).div_ceil(2), view.width().saturating_sub(left).div_ceil(2));
    Pixels::by_rows(height, width, |row, into| {
        let from = view.row(top + 2 * row).iter().skip(left).step_by(2);
        into.iter_mut().zip(from).for_each(|(pixel, value)| *pixel = *value);
    })
}

/// How often a pixel equals the next one: `[equal, all]` for the pairs that begin on an even pixel, and for those that begin on an odd one.
#[derive(Default)]
struct Pairs([[u64; 2]; 2]);

impl Pairs {
    fn count<'a>(&mut self, mut line: impl Iterator<Item = &'a [u8; 3]>) {
        let [even, odd] = &mut self.0;
        let Some(mut one) = line.next() else { return };
        for (at, next) in line.enumerate() {
            let [equal, all] = if at % 2 == 0 { &mut *even } else { &mut *odd };
            *equal += u64::from(one == next);
            *all += 1;
            one = next;
        }
    }

    /// Without any pair the share is not a number, and nothing is larger than that: as in Python, the blocks then start on an even pixel.
    fn start_on_odd(&self) -> bool {
        let [even, odd] = self.0.map(|[equal, all]| equal as f64 / all as f64);
        odd > even
    }
}

/// Parts of `CGBitmapInfo`.
const BYTE_ORDER: u32 = 0x7000;
const LITTLE_32: u32 = 0x2000;
const OPACITY: u32 = 0x1F;
/// The opacity, or a byte without meaning in its place, stands before red: `PremultipliedFirst`, `First` and `NoneSkipFirst`.
const OPACITY_FIRST: [u32; 3] = [2, 4, 6];

impl Shot {
    /// Its blue, green and red. The last row may lack the bytes that only fill up the others.
    pub fn pixels(&self) -> Result<Pixels, String> {
        if self.bits_per_pixel != 32 {
            return Err(format!("unexpected pixel format: {} bits per pixel", self.bits_per_pixel));
        }
        let (blue_first, opacity_first) = (self.arranged & BYTE_ORDER == LITTLE_32, OPACITY_FIRST.contains(&(self.arranged & OPACITY)));
        Ok(Pixels::by_rows(self.height, self.width, |row, into| {
            let line = self.bytes.get(row * self.bytes_per_row..).unwrap_or_default();
            for (pixel, &[first, second, third, fourth]) in into.iter_mut().zip(line.as_chunks::<4>().0) {
                *pixel = match (blue_first, opacity_first) {
                    (true, _) => [first, second, third],
                    (false, true) => [fourth, third, second],
                    (false, false) => [third, second, first],
                };
            }
        }))
    }
}

/// The area where the game draws, without the title bar. The error says which size came instead.
pub fn drawing_area(pixels: &Pixels, window: &GameWindow, bounds: Rect) -> Result<Pixels, String> {
    let (height, width) = (window.drawing.height as usize, window.drawing.width as usize);
    let bar = (window.screen.y - bounds.y).round_ties_even() as usize;
    let cut = pixels.view().cut(Area { top: bar, left: 0, height, width });
    if (cut.height(), cut.width()) != (height, width) {
        return Err(format!("captured {} × {}, expected {width} × {height}", cut.width(), cut.height()));
    }
    Ok(cut.copied())
}
