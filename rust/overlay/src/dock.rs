//! The dock: a row of small buttons, one for each plugin and LeafPeek's own. Follows "dock" in `leafpeek/host/overlay_layout.py`.

use look::{Corners, Named, Step, Tone};
use system::{Action, Button, Colour, Dot, Drag, Line, RoundedBox, Shape};

use crate::buttons::{button_width, drawn_button};
use crate::ink::{bordered_glass, ink, ink_of};
use crate::sign::{SIGN, named};
use crate::sizes::{cut, width};
use crate::{Measure, Rect, Sizes, mark_shapes};

#[derive(Debug, Clone, PartialEq)]
pub enum DockItem {
    /// The mark, which drags the dock. With a text beside it, such as "4 FPS", it has room for the widest one, so that no number moves the dock's other
    /// items.
    Grip {
        drag: Option<Drag>,
        pace: Option<String>,
    },
    /// A plugin's chip.
    Chip {
        text: String,
        action: Action,
        dot: DockDot,
        /// The plugin did not come with LeafPeek: the sign stands before its name.
        from_file: bool,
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

/// The room for the pictures a second, whatever stands there: two digits, or what stands there without a number. The digits of a font need not be equally wide.
fn pace_room(sizes: &Sizes, measure: Measure) -> f64 {
    let caption = sizes.font(Step::Caption);
    let texts = (0..=9).map(|digit| fps(digit * 11)).chain([fps(0), NO_FPS.to_owned()]);
    texts.map(|text| width(measure, &text, &caption)).fold(0.0, f64::max)
}

/// What stands beside the mark while nothing is read.
pub const NO_FPS: &str = "– FPS";
/// More than two digits have no room.
const MOST_FPS: i64 = 99;

/// The pictures read each second, as the dock writes them: 0 is a pace of less than 1.
pub fn fps(per_second: i64) -> String {
    if per_second <= 0 { "<1 FPS".to_owned() } else { format!("{} FPS", per_second.min(MOST_FPS)) }
}

fn item_width(item: &DockItem, sizes: &Sizes, measure: Measure) -> f64 {
    let label = sizes.font(Step::Label);
    let dotted = |text: &str| f64::max(width(measure, text, &label) + sizes.chip_pad + (sizes.dot + sizes.dot_gap), sizes.hit);
    match item {
        DockItem::Grip { pace: None, .. } => sizes.item,
        DockItem::Grip { pace: Some(_), .. } => sizes.item + pace_room(sizes, measure) + sizes.dot_gap,
        DockItem::Divider => sizes.border,
        DockItem::Chip { text, from_file, .. } => dotted(text) + sign_width(*from_file, sizes, measure),
        DockItem::Button { text, dot: Some(_), .. } => dotted(text),
        DockItem::Quiet { text, .. } | DockItem::Button { text, dot: None, .. } => button_width(sizes, measure, text, &label),
    }
}

/// The room for the sign before a chip's text.
fn sign_width(from_file: bool, sizes: &Sizes, measure: Measure) -> f64 {
    if from_file { width(measure, SIGN, &sizes.font(Step::Caption)) + sizes.dot_gap } else { 0.0 }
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
            DockItem::Grip { drag, pace } => {
                let side = sizes.item * 0.7;
                let mut drawn = mark_shapes(at + (sizes.item - side) / 2.0, top + (sizes.item - side) / 2.0, side);
                let caption = sizes.font(Step::Caption);
                drawn.extend(pace.as_ref().map(|text| Shape::from(caption.text_in(at + sizes.item, top, text, ink(Named::Lichen), sizes.item))));
                Button { drag: drag.clone(), ..drawn_button(place, "", Action::Nothing, &label, drawn) }.into()
            }
            DockItem::Divider => {
                let line = Line::new(at, top + sizes.item * 0.15, at, top + sizes.item * 0.85);
                Line { colour: ink(Named::Bark), thickness: Some(sizes.border), ..line }.into()
            }
            DockItem::Chip { text, action, dot, from_file } => {
                let sign = sign_width(*from_file, sizes, measure);
                Button { text: named(text, *from_file), ..labelled(sizes, place, text, action, Some(*dot), sign, (Named::Understory, Named::Vellum)) }.into()
            }
            DockItem::Button { text, action, dot } => labelled(sizes, place, text, action, *dot, 0.0, (Named::Understory, Named::Vellum)).into(),
            DockItem::Quiet { text, action } => labelled(sizes, place, text, action, None, 0.0, (Named::Canopy, Named::Lichen)).into(),
        });
        at += place.width + sizes.dock_gap;
    }
    shapes
}

/// A chip or a button: its surface, its dot, the sign where it has room (`sign`), and its text. `colours` are the surface's and the text's.
fn labelled(sizes: &Sizes, place: Rect, text: &str, action: &Action, dot: Option<DockDot>, sign: f64, colours: (Named, Named)) -> Button {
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
    if sign > 0.0 {
        drawn.push(sizes.font(Step::Caption).text_in(left, place.y, SIGN, ink(Named::Lichen), sizes.item).into());
        left += sign;
    }
    drawn.push(label.text_in(left, place.y, text, ink(colours.1), sizes.item).into());
    drawn_button(place, text, action.clone(), &label, drawn)
}

#[cfg(test)]
#[allow(clippy::expect_used, clippy::indexing_slicing)]
mod tests {
    use look::Face;
    use system::Dragged;

    use super::*;

    /// A made font whose digits are not equally wide.
    fn measure(text: &str, size: f64, _: Face, _: u16) -> f64 {
        text.chars().map(|letter| if letter == '1' { 0.3 } else { 0.6 }).sum::<f64>() * size
    }

    fn items(pace: Option<&str>) -> [DockItem; 3] {
        let drag = Some(Drag { what: Dragged::Dock, x: 5.0, y: 6.0, scale: 1.0 });
        let button = |text: &str| DockItem::Button { text: text.to_owned(), action: Action::ToggleDrawings, dot: None };
        [DockItem::Grip { drag, pace: pace.map(str::to_owned) }, button("Settings"), button("Hide")]
    }

    fn buttons(shapes: &[Shape]) -> Vec<&Button> {
        shapes.iter().filter_map(|shape| if let Shape::Button(button) = shape { Some(button) } else { None }).collect()
    }

    #[test]
    fn no_pace_moves_anything_at_any_text_size() {
        let (least, most) = crate::settings::TEXT_SIZES;
        for (scale, size) in [(1.0, 1.0), (1.0, least), (1.0, most), (2.5, least), (2.5, most)] {
            let sizes = Sizes::new(scale, size);
            let places = |pace: &str| buttons(&dock_shapes(&items(Some(pace)), &sizes, &measure, 0.0, 0.0)).iter().map(|one| (one.x, one.width)).collect::<Vec<_>>();
            for pace in (0..=120).map(fps) {
                assert_eq!(places(&pace), places(NO_FPS), "{pace} at {scale} and {size}");
                assert!(width(&measure, &pace, &sizes.font(Step::Caption)) <= pace_room(&sizes, &measure), "{pace} at {scale} and {size}");
            }
        }
    }

    #[test]
    fn the_dock_is_dragged_by_the_mark_and_by_the_pace() {
        let sizes = Sizes::new(1.0, 1.0);
        let shapes = dock_shapes(&items(Some("4 FPS")), &sizes, &measure, 0.0, 0.0);
        let found = buttons(&shapes);
        assert_eq!(found.iter().filter(|one| one.drag.is_some()).count(), 1);
        let text = found[0].drawn.iter().find_map(|shape| if let Shape::Text(text) = shape { Some(text) } else { None }).expect("a text in the handle");
        assert_eq!(text.text, "4 FPS");
        assert!(found[0].x <= text.x && text.x + measure(&text.text, text.size, text.face, text.weight) <= found[0].x + found[0].width);
    }

    #[test]
    fn a_grip_without_a_pace_is_the_mark_alone() {
        let sizes = Sizes::new(1.0, 1.0);
        let shapes = dock_shapes(&items(None), &sizes, &measure, 0.0, 0.0);
        let grip = buttons(&shapes)[0];
        assert_eq!(grip.width, sizes.item);
        assert!(!grip.drawn.iter().any(|shape| matches!(shape, Shape::Text(_))));
    }
}
