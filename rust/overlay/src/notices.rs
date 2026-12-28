//! The notices under the dock, and the quiet line of what does not read now. Follows "notices" in `leafpeek/host/overlay_layout.py`.

use look::{Corners, Named, Step, Tone};
use system::{Action, RoundedBox, Shape};

use crate::buttons::{button_width, foot_height, leaf_button};
use crate::ink::{glass, ink, ink_of};
use crate::sizes::{NOTICE_LINES, cut, width, wrap};
use crate::{KeepOut, Measure, Placed, Rect, Size, Sizes};

const NOTICES_SHOWN: usize = 3;

#[derive(Debug, Clone, PartialEq)]
pub struct Notice {
    pub text: String,
    /// Bad, warning or info. Any other stands among the warnings, with their mark, in its own colour.
    pub tone: Tone,
    /// The seconds until it goes, for the screen's own reports only.
    pub left: Option<f64>,
}

impl Notice {
    /// The look's marks for bad and warning; "i" for info is LeafPeek's own and drawn only here.
    fn mark(&self) -> &'static str {
        match self.tone {
            Tone::Info => "i",
            Tone::Bad => Tone::Bad.look().mark.unwrap_or_default(),
            _ => Tone::Warning.look().mark.unwrap_or_default(),
        }
    }

    fn seconds(&self) -> String {
        self.left.map_or(String::new(), |left| format!("{} s", left.ceil() as i64))
    }
}

/// Bad ones, then warnings, then info; within a tone, as given.
pub fn ordered(mut notices: Vec<Notice>) -> Vec<Notice> {
    notices.sort_by_key(|notice| match notice.tone {
        Tone::Bad => 0,
        Tone::Info => 2,
        _ => 1,
    });
    notices
}

/// Up to three notices, each in lines, and "N more in Settings"; laid out but not placed.
#[derive(Debug, Clone, PartialEq)]
pub struct NoticeBlock {
    notices: Vec<(Notice, Vec<String>)>,
    more: usize,
    pub width: f64,
    pub height: f64,
}

impl NoticeBlock {
    fn more_text(&self) -> String {
        format!("{} more in Settings", self.more)
    }
}

/// None when there are no notices.
pub fn notice_block(notices: Vec<Notice>, sizes: &Sizes, measure: Measure) -> Option<NoticeBlock> {
    let (small, caption) = (sizes.font(Step::Small), sizes.font(Step::Caption));
    let mut shown = ordered(notices);
    let more = shown.len().saturating_sub(NOTICES_SHOWN);
    shown.truncate(NOTICES_SHOWN);
    let mut block = NoticeBlock { notices: Vec::new(), more, width: 0.0, height: 0.0 };
    for notice in shown {
        let mark = width(measure, &format!("{} ", notice.mark()), &small);
        let seconds = if notice.left.is_some() { width(measure, &notice.seconds(), &caption) + sizes.column_gap / 2.0 } else { 0.0 };
        let lines = wrap(measure, &notice.text, &small, sizes.notice_most - sizes.stripe - 2.0 * sizes.notice_h - mark - seconds, NOTICE_LINES);
        let widest = lines.iter().map(|line| width(measure, line, &small)).fold(0.0, f64::max);
        block.width = f64::max(block.width, sizes.stripe + 2.0 * sizes.notice_h + mark + seconds + widest);
        block.height += lines.len() as f64 * small.line + 2.0 * sizes.notice_v + if block.notices.is_empty() { 0.0 } else { sizes.notice_gap };
        block.notices.push((notice, lines));
    }
    if block.notices.is_empty() {
        return None;
    }
    if more > 0 {
        block.width = f64::max(block.width, width(measure, &block.more_text(), &caption) + sizes.chip_pad);
        block.height += sizes.notice_gap + foot_height(sizes);
    }
    block.width = f64::min(block.width, sizes.notice_most);
    Some(block)
}

pub fn notice_shapes(block: &NoticeBlock, sizes: &Sizes, measure: Measure, x: f64, mut y: f64) -> Vec<Shape> {
    let (small, caption) = (sizes.font(Step::Small), sizes.font(Step::Caption));
    let (large, small_corner) = sizes.corners(Corners::Button);
    let mut shapes: Vec<Shape> = Vec::new();
    for (notice, lines) in &block.notices {
        let colour = ink_of(notice.tone);
        let height = lines.len() as f64 * small.line + 2.0 * sizes.notice_v;
        shapes.push(glass(Rect::new(x, y, block.width, height), (large, small_corner)).into());
        shapes.push(RoundedBox { fill: Some(colour), large: f64::min(large, sizes.stripe / 2.0), ..RoundedBox::new(x, y, sizes.stripe, height) }.into());
        let left = x + sizes.stripe + sizes.notice_h;
        let top = y + sizes.notice_v;
        shapes.push(small.text(left, top, notice.mark(), colour).into());
        let mark_width = width(measure, &format!("{} ", notice.mark()), &small);
        let seconds = notice.seconds();
        let seconds_width = width(measure, &seconds, &caption);
        let beside = if seconds.is_empty() { 0.0 } else { seconds_width + sizes.column_gap / 2.0 };
        let room = block.width - sizes.stripe - 2.0 * sizes.notice_h - mark_width - beside;
        for (number, line) in lines.iter().enumerate() {
            let text = cut(measure, line, &small, f64::max(room, 0.0));
            shapes.push(small.text(left + mark_width, top + number as f64 * small.line, text, ink(Named::Vellum)).into());
        }
        if !seconds.is_empty() {
            shapes.push(caption.text_in(x + block.width - sizes.notice_h - seconds_width, top, seconds, ink(Named::Moss), small.line).into());
        }
        y += height + sizes.notice_gap;
    }
    if block.more > 0 {
        let text = block.more_text();
        let place = Rect::new(x, y, button_width(sizes, measure, &text, &caption), foot_height(sizes));
        shapes.push(leaf_button(sizes, measure, place, &text, Action::OpenSettings, &caption, ink(Named::Lantern)).into());
    }
    shapes
}

/// What does not read now, in one line near the dock: quiet, without a mark and not among the notices, since nothing is wrong with LeafPeek.
#[derive(Debug, Clone, PartialEq)]
pub struct NowLine {
    pub text: String,
    pub width: f64,
    pub height: f64,
}

pub fn now_line(text: &str, sizes: &Sizes, measure: Measure) -> NowLine {
    let small = sizes.font(Step::Small);
    let text = cut(measure, text, &small, sizes.notice_most - 2.0 * sizes.notice_h);
    NowLine { width: width(measure, &text, &small) + 2.0 * sizes.notice_h, height: small.line + 2.0 * sizes.notice_v, text }
}

/// Where the line stands: under the dock, else under the notices, right of the dock, or above it. It is placed last and moves nothing, so that no card
/// jumps when it comes or goes. It lies over nothing: without a free place it is left out. Over the item details, which open anywhere, it is dimmed like
/// everything else, and does not go to another place, since they move with the mouse.
pub fn now_place(line: &NowLine, dock: Rect, notices: Option<Rect>, keep: &[KeepOut], taken: &[Rect], sizes: &Sizes, picture: Size) -> Option<Placed> {
    let gap = sizes.notice_gap;
    let places = [
        Some((dock.x, dock.bottom() + gap)),
        notices.map(|notices| (notices.x, notices.bottom() + gap)),
        Some((dock.right() + gap, dock.y + (dock.height - line.height) / 2.0)),
        Some((dock.x, dock.y - gap - line.height)),
    ];
    let clear = |rect: &Rect| {
        rect.inside(picture) == *rect && rect.first_met(keep.iter().filter(|one| !one.dims).map(|one| &one.rect).chain([&dock]).chain(&notices).chain(taken)).is_none()
    };
    let rect = places.into_iter().flatten().map(|(x, y)| Rect::new(x, y, line.width, line.height)).find(clear)?;
    Some(Placed::at(rect, rect.first_met(keep.iter().filter(|one| one.dims).map(|one| &one.rect)).is_some()))
}

pub fn now_shapes(line: &NowLine, sizes: &Sizes, x: f64, y: f64) -> Vec<Shape> {
    let text = sizes.font(Step::Small).text(x + sizes.notice_h, y + sizes.notice_v, &line.text, ink(Named::Lichen));
    vec![glass(Rect::new(x, y, line.width, line.height), sizes.corners(Corners::Button)).into(), text.into()]
}
