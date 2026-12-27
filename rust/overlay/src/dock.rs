//! The dock: a row of small buttons, one for each plugin and LeafPeek's own. Follows "dock" in `leafpeek/host/overlay_layout.py`.

use look::{Corners, Named, Step, Tone};
use system::{Action, Button, Colour, Dot, Drag, Line, RoundedBox, Shape};

use crate::buttons::{button_width, drawn_button};
use crate::ink::{bordered_glass, ink, ink_of};
use crate::sizes::{cut, width};
use crate::{Measure, Rect, Sizes, mark_shapes};

#[derive(Debug, Clone, PartialEq)]
pub enum DockItem {
    /// The mark, which drags the dock.
    Grip(Option<Drag>),
    /// A plugin's chip.
    Chip {
        text: String,
        action: Action,
        dot: DockDot,
    },
    Divider,
    /// The countdown to a capture.
    Quiet {
        text: String,
        action: Action,
    },
    /// With a dot for a notice that waits.
    Button {
        text: String,
        action: Action,
        dot: Option<DockDot>,
    },
}

/// What the dot on a chip or a button says.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DockDot {
    /// Something is wrong.
    Bad,
    Warning,
    /// The plugin is off: a ring.
    Off,
    /// Its card is folded, or it is not shown.
    Folded,
    On,
}

impl DockDot {
    /// Its fill and its ring.
    fn inks(self) -> (Option<Colour>, Option<Colour>) {
        match self {
            Self::Bad => (Some(ink_of(Tone::Bad)), None),
            Self::Warning => (Some(ink_of(Tone::Warning)), None),
            Self::Off => (None, Some(ink(Named::Moss))),
            Self::Folded => (Some(ink(Named::Lichen)), None),
            Self::On => (Some(ink_of(Tone::Good)), None),
        }
    }
}

/// A plugin's short title, or its title cut to a chip's room.
pub fn chip_label(sizes: &Sizes, measure: Measure, short_title: Option<&str>, title: &str) -> String {
    match short_title {
        Some(short) if !short.is_empty() => short.to_string(),
        _ => cut(measure, title, &sizes.font(Step::Label), sizes.chip_title),
    }
}

fn item_width(item: &DockItem, sizes: &Sizes, measure: Measure) -> f64 {
    let label = sizes.font(Step::Label);
    let dotted = |text: &str| f64::max(width(measure, text, &label) + sizes.chip_pad + (sizes.dot + sizes.dot_gap), sizes.hit);
    match item {
        DockItem::Grip(_) => sizes.item,
        DockItem::Divider => sizes.border,
        DockItem::Chip { text, .. } | DockItem::Button { text, dot: Some(_), .. } => dotted(text),
        DockItem::Quiet { text, .. } | DockItem::Button { text, dot: None, .. } => button_width(sizes, measure, text, &label),
    }
}

/// The dock's width and height.
pub fn dock_size(items: &[DockItem], sizes: &Sizes, measure: Measure) -> (f64, f64) {
    let widths = python::sum(items.iter().map(|item| item_width(item, sizes, measure)));
    (sizes.dock_left + widths + sizes.dock_gap * items.len().saturating_sub(1) as f64 + sizes.dock_right, sizes.item + 2.0 * sizes.dock_pad)
}

pub fn dock_shapes(items: &[DockItem], sizes: &Sizes, measure: Measure, x: f64, y: f64) -> Vec<Shape> {
    let (w, h) = dock_size(items, sizes, measure);
    let label = sizes.font(Step::Label);
    let mut shapes: Vec<Shape> = vec![bordered_glass(Rect::new(x, y, w, h), sizes.corners(Corners::Surface), sizes).into()];
    let (mut at, top) = (x + sizes.dock_left, y + sizes.dock_pad);
    for item in items {
        let place = Rect::new(at, top, item_width(item, sizes, measure), sizes.item);
        shapes.push(match item {
            DockItem::Grip(drag) => {
                let side = sizes.item * 0.7;
                let drawn = mark_shapes(at + (place.width - side) / 2.0, top + (sizes.item - side) / 2.0, side);
                Button { drag: drag.clone(), ..drawn_button(place, "", Action::Nothing, &label, drawn) }.into()
            }
            DockItem::Divider => {
                let line = Line::new(at, top + sizes.item * 0.15, at, top + sizes.item * 0.85);
                Line { colour: ink(Named::Bark), thickness: Some(sizes.border), ..line }.into()
            }
            DockItem::Chip { text, action, dot } => labelled(sizes, place, text, action, Some(*dot), (Named::Understory, Named::Vellum)),
            DockItem::Button { text, action, dot } => labelled(sizes, place, text, action, *dot, (Named::Understory, Named::Vellum)),
            DockItem::Quiet { text, action } => labelled(sizes, place, text, action, None, (Named::Canopy, Named::Lichen)),
        });
        at += place.width + sizes.dock_gap;
    }
    shapes
}

/// A chip or a button: its surface, its dot and its text. `colours` are the surface's and the text's.
fn labelled(sizes: &Sizes, place: Rect, text: &str, action: &Action, dot: Option<DockDot>, colours: (Named, Named)) -> Shape {
    let label = sizes.font(Step::Label);
    let (large, small) = sizes.corners(Corners::Button);
    let surface = RoundedBox::new(place.x, place.y, place.width, sizes.item);
    let mut drawn: Vec<Shape> = vec![RoundedBox { fill: Some(ink(colours.0)), large, small, border: Some(ink(Named::Bark)), border_width: sizes.border, ..surface }.into()];
    let mut left = place.x + sizes.chip_pad / 2.0;
    if let Some(dot) = dot {
        let (fill, ring) = dot.inks();
        drawn.push(Dot { fill, ring, ring_width: sizes.border, ..Dot::new(left + sizes.dot / 2.0, place.y + sizes.item / 2.0, sizes.dot) }.into());
        left += sizes.dot + sizes.dot_gap;
    }
    drawn.push(label.text_in(left, place.y, text, ink(colours.1), sizes.item).into());
    drawn_button(place, text, action.clone(), &label, drawn).into()
}
