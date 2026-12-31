//! Taking a picture of the game's window, step by step: whether it can be taken, how large, and what is done with it. No call of the system: `capture`
//! makes them, and here they are the trait `Asks`. Follows `leafpeek/platform/mac/capture.py`, and `cgimage_to_bgr` in `_bridge.py`.
//!
//! The game draws at the window's size in points. On a Retina screen macOS shows each of its pixels as a block of 2 x 2, and the blocks can start half a
//! point off, so a picture at the size in points mixes neighbours. The window is therefore pictured at the screen's own size, and one pixel of each block
//! is kept.
//!
//! Such a picture has up to 17 MB. So nothing is copied on the way: what is left out is only noted (`Taken`), and the game's pixels are written once.

use std::time::Duration;

use picture::Pixels;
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
    /// macOS' own memory, or what a test made up.
    pub bytes: Box<dyn AsRef<[u8]>>,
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
        // A title is read when the window is looked for, and not for each picture.
        let current = GameWindow { title: window.title.clone(), ..current };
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
        let taken = shot.taken().map_err(failed)?.game_pixels(self.scale).drawing_area(&self.current, self.bounds).map_err(failed)?;
        Frame::new(taken.pixels(), shot.time, self.current).map_err(|error| failed(error.to_string()))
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

/// How often a pixel equals the next one: `[equal, all]` for the pairs that begin on an even pixel, and for those that begin on an odd one.
#[derive(Default)]
struct Pairs([[u64; 2]; 2]);

impl Pairs {
    /// `at`: where the pairs' first pixels are.
    fn count(&mut self, at: usize, equal: usize, all: usize) {
        let [even, odd] = &mut self.0;
        let [known_equal, known_all] = if at % 2 == 0 { even } else { odd };
        *known_equal += equal as u64;
        *known_all += all as u64;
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

/// In which order the four bytes of a pixel stand.
#[derive(Debug, Clone, Copy)]
enum Order {
    BlueGreenRedOther,
    OtherRedGreenBlue,
    RedGreenBlueOther,
}

/// The pixels of a shot, read where they are. What is left out of them is only noted, and `pixels` writes the others.
#[derive(Debug, Clone, Copy)]
pub struct Taken<'a> {
    bytes: &'a [u8],
    bytes_per_row: usize,
    order: Order,
    /// The shot's pixel that is the first one here.
    top: usize,
    left: usize,
    /// Of so many of the shot's pixels one is kept, across and down.
    step: usize,
    height: usize,
    width: usize,
}

impl Shot {
    /// Its pixels, or why they cannot be read. The last row may lack the bytes that only fill up the others, but no pixel may be missing: what is not there would be
    /// read as black, and could move the place where the blocks start.
    pub fn taken(&self) -> Result<Taken<'_>, String> {
        if self.bits_per_pixel != 32 {
            return Err(format!("unexpected pixel format: {} bits per pixel", self.bits_per_pixel));
        }
        let bytes = (*self.bytes).as_ref();
        let needed = if self.width == 0 { 0 } else { self.height.checked_sub(1).map_or(0, |rows| rows.saturating_mul(self.bytes_per_row).saturating_add(4 * self.width)) };
        if bytes.len() < needed {
            return Err(format!("the picture ended early: {} bytes, expected {needed}", bytes.len()));
        }
        let order = match (self.arranged & BYTE_ORDER == LITTLE_32, OPACITY_FIRST.contains(&(self.arranged & OPACITY))) {
            (true, _) => Order::BlueGreenRedOther,
            (false, true) => Order::OtherRedGreenBlue,
            (false, false) => Order::RedGreenBlueOther,
        };
        Ok(Taken { bytes, bytes_per_row: self.bytes_per_row, order, top: 0, left: 0, step: 1, height: self.height, width: self.width })
    }
}

impl<'a> Taken<'a> {
    /// The shot's pixels from the first one of this row on, up to the end of the shot. The shot's last row may lack the bytes that only fill up the others.
    fn line_from(&self, row: usize) -> &'a [[u8; 4]] {
        let line = self.bytes.get((self.top + self.step * row) * self.bytes_per_row..).unwrap_or_default();
        line.as_chunks::<4>().0.get(self.left..).unwrap_or_default()
    }

    /// The game's own pixels, where the shot has `scale` pixels to a point. On a Retina screen each of them is a block of 2 x 2, which can start on an even
    /// or an odd pixel, separately across and down: where neighbours are equal more often.
    pub fn game_pixels(self, scale: usize) -> Self {
        if scale != 2 {
            return self;
        }
        let colours = match self.order {
            Order::OtherRedGreenBlue => u32::from_le_bytes([0, 255, 255, 255]),
            Order::BlueGreenRedOther | Order::RedGreenBlueOther => u32::from_le_bytes([255, 255, 255, 0]),
        };
        let equal = |one: &[u8; 4], next: &[u8; 4]| (u32::from_le_bytes(*one) ^ u32::from_le_bytes(*next)) & colours == 0;
        let line = |row| self.line_from(row).get(..self.width).unwrap_or_default();
        let (mut across, mut down) = (Pairs::default(), Pairs::default());
        for row in (0..self.height).step_by(16) {
            for at in 0..2 {
                let twos = line(row).get(at..).unwrap_or_default().as_chunks::<2>().0;
                across.count(at, twos.iter().filter(|[one, next]| equal(one, next)).count(), twos.len());
            }
        }
        for row in 1..self.height {
            let twos = line(row - 1).iter().step_by(16).zip(line(row).iter().step_by(16));
            down.count(row - 1, twos.filter(|(one, next)| equal(one, next)).count(), self.width.div_ceil(16));
        }
        let (left, top) = (usize::from(across.start_on_odd()), usize::from(down.start_on_odd()));
        Self { top, left, step: 2, height: self.height.saturating_sub(top).div_ceil(2), width: self.width.saturating_sub(left).div_ceil(2), ..self }
    }

    /// The area where the game draws, without the title bar. The error says which size came instead.
    pub fn drawing_area(self, window: &GameWindow, bounds: Rect) -> Result<Self, String> {
        let (height, width) = (window.drawing.height as usize, window.drawing.width as usize);
        let bar = (window.screen.y - bounds.y).round_ties_even() as usize;
        let there = (self.height.saturating_sub(bar).min(height), self.width.min(width));
        if there != (height, width) {
            return Err(format!("captured {} × {}, expected {width} × {height}", there.1, there.0));
        }
        Ok(Self { top: self.top + self.step * bar, height, width, ..self })
    }

    /// Their blue, green and red.
    pub fn pixels(&self) -> Pixels {
        // The compiler makes a loop of its own for each order, one that works on many pixels at once. It does so only with the bytes taken apart like this
        let order = self.order;
        let colour = |first, second, third, fourth| match order {
            Order::BlueGreenRedOther => [first, second, third],
            Order::OtherRedGreenBlue => [fourth, third, second],
            Order::RedGreenBlueOther => [third, second, first],
        };
        Pixels::by_rows(self.height, self.width, |row, into| {
            let from = self.line_from(row);
            if self.step == 1 {
                for (pixel, &[first, second, third, fourth]) in into.iter_mut().zip(from) {
                    *pixel = colour(first, second, third, fourth);
                }
                return;
            }
            let (twos, last) = from.as_chunks::<2>();
            for (pixel, &[[first, second, third, fourth], _]) in into.iter_mut().zip(twos) {
                *pixel = colour(first, second, third, fourth);
            }
            // The shot can end with the first half of a block
            for (pixel, &[first, second, third, fourth]) in into.iter_mut().skip(twos.len()).zip(last) {
                *pixel = colour(first, second, third, fourth);
            }
        })
    }
}

#[cfg(test)]
mod tests {
    use system::Size;

    use super::*;

    /// Numbers by chance, the same in each run (xorshift).
    struct Chance(u64);

    impl Chance {
        fn below(&mut self, most: usize) -> usize {
            self.0 ^= self.0 << 13;
            self.0 ^= self.0 >> 7;
            self.0 ^= self.0 << 17;
            ((self.0 >> 20) % most.max(1) as u64) as usize
        }
    }

    /// What `taken`, `game_pixels` and `drawing_area` give together, worked out pixel by pixel with no regard to time: which pixel of the shot is the first,
    /// and its colours at every place. The start of the blocks is known here, since the test draws them.
    fn plain(shot: &Shot, colours: [usize; 3], (top, left, step): (usize, usize, usize), bar: usize, (height, width): (usize, usize)) -> Pixels {
        let bytes: &[u8] = (*shot.bytes).as_ref();
        Pixels::by_rows(height, width, |row, into| {
            for (column, pixel) in into.iter_mut().enumerate() {
                let at = (top + step * (bar + row)) * shot.bytes_per_row + 4 * (left + step * column);
                *pixel = colours.map(|value| bytes.get(at + value).copied().unwrap_or_default());
            }
        })
    }

    /// Pictures by chance at both scales: blocks that start on each of the four places, rows with bytes to fill them up and a last one without, each order of a
    /// pixel's bytes, sizes from one pixel on, and a title bar or none.
    #[test]
    fn the_games_pixels_are_written_in_one_pass_as_they_would_be_step_by_step() {
        let mut chance = Chance(11);
        for case in 0..600 {
            let step = 1 + case % 2;
            let (top, left) = if step == 2 { (case / 2 % 2, case / 4 % 2) } else { (0, 0) };
            // On a Retina screen small pictures have too few pixels to tell where their blocks start
            let least = if step == 2 { 20 } else { 1 };
            let (height, width, bar) = (least + chance.below(40), least + chance.below(70), chance.below(12));
            let (rows, columns) = (step * (height + bar), step * width);
            let bytes_per_row = 4 * columns + 4 * chance.below(9);
            let (arranged, colours, other) = match chance.below(4) {
                0 => (0x2002, [0, 1, 2], 3),
                1 => (0x2006, [0, 1, 2], 3),
                2 => (0x4002, [3, 2, 1], 0),
                _ => (0, [2, 1, 0], 3),
            };
            let mut bytes: Vec<u8> = (0..rows * bytes_per_row).map(|_| chance.below(256) as u8).collect();
            if step == 2 {
                // Each block has the colours of its first pixel. The fourth bytes stay as they are, and must not count
                for (row, column) in (0..rows).flat_map(|row| (0..columns).map(move |column| (row, column))) {
                    let first = |at: usize, start: usize| if at < start { at } else { at - (at - start) % 2 };
                    let from = first(row, top) * bytes_per_row + 4 * first(column, left);
                    for value in (0..4).filter(|value| *value != other) {
                        bytes.copy_within(from + value..=from + value, row * bytes_per_row + 4 * column + value);
                    }
                }
            }
            bytes.truncate((rows - 1) * bytes_per_row + 4 * columns);
            let shot = Shot { bytes: Box::new(bytes), height: rows, width: columns, bytes_per_row, bits_per_pixel: 32, arranged, time: 0.0 };
            let screen = Rect { x: 5.0, y: 7.0 + bar as f64, width: width as f64, height: height as f64 };
            let window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen, drawing: Size { width: width as u32, height: height as u32 }, frame: None };
            let taken = shot.taken().map(|taken| taken.game_pixels(step)).and_then(|taken| taken.drawing_area(&window, Rect { y: 7.0, ..screen }));
            let expected = plain(&shot, colours, (top, left, step), bar, (height, width));
            assert_eq!(taken.map(|taken| taken.pixels()), Ok(expected), "case {case}: {height} x {width}, blocks at {top}, {left}");
        }
    }

    /// Small shots of odd and even sizes, where the last block, the first, or both are cut in half.
    #[test]
    fn a_block_that_is_cut_at_an_edge_counts_as_one_of_the_games_pixels() {
        for (height, width, top, left) in (0..256).map(|at| (3 + at % 8, 3 + at / 8 % 8, at / 64 % 2, at / 128)) {
            // A block that begins before the shot is half in it, and is left out
            let block = |at: usize, start: usize| (at + 2 - start) / 2;
            let colour = |row: usize, column: usize| [40 + block(row, top) as u8, 80 + block(column, left) as u8, 7];
            let bytes: Vec<u8> = (0..height).flat_map(|row| (0..width).flat_map(move |column| [colour(row, column), [0; 3]].concat().into_iter().take(4))).collect();
            let shot = Shot { bytes: Box::new(bytes), height, width, bytes_per_row: 4 * width, bits_per_pixel: 32, arranged: 0x2002, time: 0.0 };
            let expected = Pixels::by_rows((height - top).div_ceil(2), (width - left).div_ceil(2), |row, into| {
                into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = colour(top + 2 * row, left + 2 * column));
            });
            assert_eq!(shot.taken().map(|taken| taken.game_pixels(2).pixels()), Ok(expected), "{height} x {width}, blocks at {top}, {left}");
        }
    }

    #[test]
    fn a_picture_whose_bytes_end_early_is_refused() {
        let shot = |bytes: usize, height, width| Shot { bytes: Box::new(vec![9; bytes]), height, width, bytes_per_row: 16, bits_per_pixel: 32, arranged: 0x2002, time: 0.0 };
        let read = |shot: &Shot| shot.taken().map(|taken| taken.game_pixels(2).pixels().height());
        assert_eq!(read(&shot(44, 3, 3)), Ok(2)); // the last row lacks only what fills up the others
        assert_eq!(read(&shot(43, 3, 3)), Err("the picture ended early: 43 bytes, expected 44".to_owned()));
        assert_eq!(read(&shot(0, 3, 3)), Err("the picture ended early: 0 bytes, expected 44".to_owned()));
        assert_eq!((read(&shot(0, 0, 3)), read(&shot(0, 3, 0)).is_ok()), (Ok(0), true));
    }

    #[test]
    fn a_picture_that_is_too_small_says_its_size_and_another_format_is_refused() {
        let shot = |bits_per_pixel| Shot { bytes: Box::new(vec![0; 4 * 30 * 20]), height: 20, width: 30, bytes_per_row: 120, bits_per_pixel, arranged: 0x2002, time: 0.0 };
        let screen = Rect { x: 0.0, y: 8.0, width: 30.0, height: 13.0 };
        let window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen, drawing: Size { width: 30, height: 13 }, frame: None };
        let area = |shot: &Shot| shot.taken()?.drawing_area(&window, Rect { y: 0.0, ..screen }).map(|taken| taken.pixels().height());
        assert_eq!(area(&shot(32)), Err("captured 30 × 12, expected 30 × 13".to_owned()));
        assert_eq!(area(&shot(24)), Err("unexpected pixel format: 24 bits per pixel".to_owned()));
    }
}
