//! Decides how large the game draws its interface in a picture, and gives the picture with the interface at its normal size.
//! Follows `_scale`, `_spread`, `_Halved`, `_doubled` and `decided_start` in `leafpeek/engine/analysis.py`.

use std::borrow::Cow;

use picture::{Area, Pixels, View, every_other, halved};

use crate::panels::{NotFound, PanelPlace};
use crate::status_bar;

/// Below this height the game never draws its interface at double size.
const TALL: usize = 1440;
/// Where the 2 x 2 blocks of a doubled interface can start: row, column.
const STARTS: [(usize, usize); 4] = [(0, 0), (1, 0), (0, 1), (1, 1)];
/// How far above the status bar's badge `spread` begins to measure, in pixels of the interface.
pub const ABOVE: i64 = 8;

/// The size that a picture shows the interface at, and the picture with it at its normal size.
pub struct Decided<'a> {
    pub pixels: Cow<'a, Pixels>,
    /// The row and the column where the 2 x 2 blocks of a doubled interface begin; None at normal size.
    pub start: Option<(usize, usize)>,
    /// Every other pixel was taken, and not each block's average.
    pub exact: bool,
    /// Where the status bar is in `pixels`, or why it is not there; None when that was not looked for.
    pub bar: Option<Result<PanelPlace, NotFound>>,
}

/// A picture to look for the status bar in: one that is there, or a halved one of which only the pieces asked for are made. The bar is looked
/// for in a few corners of the picture, at each of the four starts, so that halving the whole picture each time would be wasted work.
#[derive(Clone, Copy)]
pub enum Source<'a> {
    Whole(View<'a>),
    Halved { doubled: View<'a>, down: usize, across: usize },
}

/// A piece of a `Source`: a cut-out, or pixels of its own.
pub enum Piece<'a> {
    Cut(View<'a>),
    Made(Pixels),
}

impl Piece<'_> {
    pub fn view(&self) -> View<'_> {
        match self {
            Self::Cut(view) => *view,
            Self::Made(pixels) => pixels.view(),
        }
    }
}

impl<'a> Source<'a> {
    pub fn height(&self) -> usize {
        match self {
            Self::Whole(view) => view.height(),
            Self::Halved { doubled, down, .. } => doubled.height().saturating_sub(*down) / 2,
        }
    }

    pub fn width(&self) -> usize {
        match self {
            Self::Whole(view) => view.width(),
            Self::Halved { doubled, across, .. } => doubled.width().saturating_sub(*across) / 2,
        }
    }

    /// The pixels from row `top` up to `bottom` and from column `left` up to `right`. As in a slice of Python, an end below 0 is counted from
    /// the picture's own end. In a picture less than 774 pixels wide such ends occur, and there the search covers more than its usual place.
    pub fn piece(&self, (top, bottom): (i64, i64), (left, right): (i64, i64)) -> Piece<'a> {
        let (top, height) = along(top, bottom, self.height());
        let (left, width) = along(left, right, self.width());
        match self {
            Self::Whole(view) => Piece::Cut(view.cut(Area { top, left, height, width })),
            Self::Halved { doubled, down, across } => Piece::Made(halved(doubled.cut(Area { top: down + 2 * top, left: across + 2 * left, height: 2 * height, width: 2 * width }))),
        }
    }
}

/// Where a slice of Python begins in something of this length, and how long it is.
fn along(start: i64, end: i64, length: usize) -> (usize, usize) {
    let length = length as i64;
    let inside = |at: i64| if at < 0 { (at + length).max(0) } else { at.min(length) };
    let (start, end) = (inside(start), inside(end));
    (start as usize, (end - start).max(0) as usize)
}

/// Whether each pixel is repeated exactly twice both ways, which the status bar's place at the bottom shows. The game draws so in tall windows
/// under UI Size Ideal. Follows `_scale`.
pub fn exactly_doubled(pixels: View) -> bool {
    let (height, width) = (pixels.height(), pixels.width());
    if height < TALL || height % 2 == 1 || width % 2 == 1 {
        return false;
    }
    // Only the bar itself: the game's world beside it is not doubled.
    let left = (width / 2).saturating_sub(790);
    let bar = pixels.cut(Area { top: height - 48, left, height: 48, width: width / 2 + 790 - left });
    let (mut same, mut all, mut brightest) = (0_usize, 0_usize, 0_u8);
    for row in (0..bar.height()).step_by(2) {
        let (upper, lower) = (bar.row(row), bar.row(row + 1));
        for ([a, _], [_, d]) in upper.as_chunks().0.iter().zip(lower.as_chunks().0) {
            same += usize::from(a == d);
            all += 1;
        }
        brightest = upper.iter().chain(lower).flatten().copied().fold(brightest, u8::max);
    }
    // A black bar of full screen looks doubled too.
    all > 0 && same as f64 / all as f64 > 0.95 && brightest > 40
}

/// How much the pixels differ inside 2 x 2 blocks that start at `start`, around the status bar found at `place` in the halved picture: the mean
/// distance of each value from its block's mean. Follows `_spread`, whose comment tells why whole numbers give the same as NumPy's mean.
pub fn spread(pixels: View, place: PanelPlace, start: (usize, usize)) -> f64 {
    let top = 2 * (place.y - ABOVE).max(0) as usize + start.0;
    let left = 2 * place.x.max(0) as usize + start.1;
    let area = pixels.cut(Area { top, left, height: 60, width: 1120 });
    let (height, width) = (area.height() / 2 * 2, area.width() / 2 * 2);
    if height == 0 || width == 0 {
        return f64::INFINITY;
    }
    let mut sum = 0_i64;
    for row in (0..height).step_by(2) {
        for ([a, b], [c, d]) in area.row(row).as_chunks().0.iter().zip(area.row(row + 1).as_chunks().0) {
            for (((a, b), c), d) in a.iter().zip(b).zip(c).zip(d) {
                let corners = [a, b, c, d].map(|value| i64::from(*value));
                let total: i64 = corners.iter().sum();
                sum += corners.iter().map(|one| (4 * one - total).abs()).sum::<i64>();
            }
        }
    }
    sum as f64 / 4.0 / (height * width * 3) as f64
}

/// The picture with each 2 x 2 block averaged into one pixel, when the status bar is found in it at one of the four starts; or None. A browser's
/// pictures are near copies only, and one can be a row lower than the next. The bar is often found at more than one start; the right one is where
/// the pixels differ least inside the blocks. Follows `_doubled`, whose comment has the measurements.
fn nearly_doubled(pixels: &Pixels) -> Option<Decided<'static>> {
    if pixels.height().min(pixels.width()) < 4 {
        return None;
    }
    let whole = pixels.view();
    let found: Vec<_> = STARTS.into_iter().filter_map(|(down, across)| Some(((down, across), status_bar::locate(Source::Halved { doubled: whole, down, across }).ok()?))).collect();
    // Measured in the same place for every start: where the first one found the bar. Of equal ones the first counts.
    let (_, first) = *found.first()?;
    let mut best: Option<(f64, (usize, usize), PanelPlace)> = None;
    for (start, place) in found {
        let differs = spread(whole, first, start);
        if best.is_none_or(|(least, ..)| differs < least) {
            best = Some((differs, start, place));
        }
    }
    let (_, start, place) = best?;
    let blocks = whole.cut(Area { top: start.0, left: start.1, height: pixels.height(), width: pixels.width() });
    Some(Decided { pixels: Cow::Owned(halved(blocks)), start: Some(start), exact: false, bar: Some(Ok(place)) })
}

/// Whether the interface is doubled in this picture, and where its blocks begin. `with_bar`: whether the status bar is among the panels; without
/// it only an exact double is known. Follows `decided_start`.
pub fn decided_start(pixels: &Pixels, with_bar: bool) -> Decided<'_> {
    if exactly_doubled(pixels.view()) {
        return Decided { pixels: Cow::Owned(every_other(pixels.view())), start: Some((0, 0)), exact: true, bar: None };
    }
    let normal = |bar| Decided { pixels: Cow::Borrowed(pixels), start: None, exact: false, bar };
    if pixels.height() < TALL || !with_bar {
        return normal(None);
    }
    // At normal size first. When the bar is found only in the halved picture, the other panels are looked for there alone.
    let bar = status_bar::locate(Source::Whole(pixels.view()));
    if bar.is_ok() {
        return normal(Some(bar));
    }
    nearly_doubled(pixels).unwrap_or_else(|| normal(Some(bar)))
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "analysis:STARTS" => STARTS,
    "analysis:ABOVE" => ABOVE,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_slice_is_cut_as_python_cuts_it() {
        for ((start, end, length), its) in [((0, 5, 9), (0, 5)), ((0, -7, 700), (0, 693)), ((3, -20, 10), (3, 0)), ((8, 20, 10), (8, 2)), ((12, 20, 10), (10, 0))] {
            assert_eq!(along(start, end, length), its);
        }
    }
}
