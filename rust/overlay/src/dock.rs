//! The dock: a row of small buttons, two for each plugin, and LeafPeek's own. Follows "dock" in `leafpeek/host/overlay_layout.py`.

use look::{Corners, Named, Step, Tone};
use system::{Action, Button, Colour, Dot, Drag, Line, RoundedBox, Shape};

use crate::buttons::{button_width, drawn_button};
use crate::ink::{bordered_glass, ink, ink_of};
use crate::sign::{SIGN, named};
use crate::sizes::{cut, largest, width};
use crate::{Measure, Rect, Sizes, mark_shapes};

#[derive(Debug, Clone, PartialEq)]
pub enum DockItem {
    /// The mark, which drags the dock. With a text beside it, such as "4 FPS", it has room for the widest one, so that no number moves the dock's other
    /// items.
    Grip {
        drag: Option<Drag>,
        pace: Option<String>,
    },
    /// A plugin's chip: its dot, its power sign and its name. The power sign is a button that lies on the name's, which is the whole chip.
    Chip(DockChip),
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

#[derive(Debug, Clone, PartialEq)]
pub struct DockChip {
    pub name: String,
    /// What is drawn of the name: all of it, or its start where the dock has no room.
    pub drawn: String,
    /// What a press on the name does.
    pub press: Action,
    /// What a press on the power sign does.
    pub turn: Action,
    pub power: Power,
    pub dot: DockDot,
    /// Whether this overlay draws the plugin: the name is paler where it does not.
    pub shown: bool,
    /// The plugin did not come with LeafPeek: the word for it stands before its name.
    pub from_file: bool,
}

/// What the power sign says.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Power {
    On,
    Off,
    /// It was pressed, and the plugin has not answered yet.
    Waiting,
}

impl Power {
    fn ink(self) -> Colour {
        match self {
            Self::On => ink_of(Tone::Good),
            Self::Off => ink(Named::Moss),
            Self::Waiting => ink(Named::Lantern),
        }
    }
}

/// What the dot on a chip or a button says.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DockDot {
    /// Something is wrong.
    Bad,
    Warning,
    /// The plugin is off: a ring.
    Off,
    /// It is on, and this overlay does not draw it: a ring.
    Hidden,
    /// Its card is folded.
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
            Self::Hidden => (None, Some(ink_of(Tone::Good))),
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
        DockItem::Chip(chip) => name_left(sizes) + name_width(chip, sizes, measure),
        DockItem::Button { text, dot: Some(_), .. } => dotted(text),
        DockItem::Quiet { text, .. } | DockItem::Button { text, dot: None, .. } => button_width(sizes, measure, text, &label),
    }
}

/// The power sign's height and width.
fn power_side(sizes: &Sizes) -> f64 {
    f64::max(10.0, 9.0 * sizes.t) * sizes.u
}

/// From a chip's left edge to the power sign's area, which begins where the dot ends.
fn power_left(sizes: &Sizes) -> f64 {
    sizes.chip_pad / 2.0 + sizes.dot
}

/// How wide the area is that takes a press for the power sign, with the sign in its middle.
fn power_width(sizes: &Sizes) -> f64 {
    f64::max(sizes.hit, power_side(sizes) + 2.0 * sizes.dot_gap)
}

/// From a chip's left edge to its name's area, which begins where the power sign's ends.
fn name_left(sizes: &Sizes) -> f64 {
    power_left(sizes) + power_width(sizes)
}

/// So many interface pixels of the name's area lie before its letters.
const BEFORE_NAME: f64 = 3.0;

/// How wide the area is that takes a press for the name. It begins a gap before the letters: a press a little left of them is still meant for the name, and must not
/// turn the plugin off.
fn name_width(chip: &DockChip, sizes: &Sizes, measure: Measure) -> f64 {
    let text = sign_width(chip.from_file, sizes, measure) + width(measure, &chip.drawn, &sizes.font(Step::Label));
    f64::max(BEFORE_NAME * sizes.u + text + sizes.chip_pad / 2.0, sizes.hit)
}

/// The least that a name is cut to, in interface pixels at the usual text size.
const LEAST_NAME: f64 = 20.0;

/// The dock's items as they fit into the picture. `rooms` are widths, the best one first and the whole picture's last.
///
/// The plugins' names are cut, all to the same width, until the dock is no wider than the first room in which that is possible. Where the shortest names are still
/// too wide, plugins are left out, and "+N" before Settings opens the settings window, which lists them all: from the end, those with a problem last. Where
/// not even Settings has room, the mark and Hide stay. What is left out follows from the items alone, and not from the numbers of a countdown.
pub fn fit_dock(items: Vec<DockItem>, sizes: &Sizes, measure: Measure, rooms: &[f64]) -> Vec<DockItem> {
    let Some((&first, &whole)) = rooms.first().zip(rooms.last()) else { return items };
    let wide = |items: &[DockItem]| dock_size(&steady(items), sizes, measure).0;
    if wide(&items) <= first {
        return items;
    }
    if let Some(fitting) = rooms.iter().find_map(|&room| cut_names(&items, sizes, measure, |items| wide(items) <= room)) {
        return fitting;
    }
    let plugins = items.iter().filter(|item| matches!(item, DockItem::Chip(_))).count();
    if let Some(fitting) = (1..=plugins).find_map(|count| cut_names(&without(&items, count), sizes, measure, |items| wide(items) <= whole)) {
        return fitting;
    }
    // Without the countdown, then without Settings, then without the pictures a second
    let mut fewer = without(&items, plugins);
    fewer.retain(|item| !matches!(item, DockItem::Quiet { .. }));
    if wide(&fewer) > whole {
        fewer.retain(|item| matches!(item, DockItem::Grip { .. } | DockItem::Button { action: Action::ToggleDrawings, .. }));
    }
    if wide(&fewer) > whole
        && let Some(DockItem::Grip { pace, .. }) = fewer.first_mut()
    {
        *pace = None;
    }
    fewer
}

/// The items with a countdown as wide as its widest, so that the dock does not change with each second.
fn steady(items: &[DockItem]) -> Vec<DockItem> {
    let widest = |text: &str| text.trim_end_matches(|letter: char| letter.is_ascii_digit()).to_owned() + "00";
    let steady = |item: &DockItem| match item {
        DockItem::Quiet { text, action } => DockItem::Quiet { text: widest(text), action: action.clone() },
        other => other.clone(),
    };
    items.iter().map(steady).collect()
}

/// The items with the plugins' names as long as fits, or None where the shortest do not.
fn cut_names(items: &[DockItem], sizes: &Sizes, measure: Measure, fits: impl Fn(&[DockItem]) -> bool) -> Option<Vec<DockItem>> {
    let label = sizes.font(Step::Label);
    let shortened = |most: f64| -> Vec<DockItem> {
        let shorter = |item: &DockItem| match item {
            DockItem::Chip(chip) => DockItem::Chip(DockChip { drawn: cut(measure, &chip.name, &label, most), ..chip.clone() }),
            other => other.clone(),
        };
        items.iter().map(shorter).collect()
    };
    let least = LEAST_NAME * sizes.t * sizes.u;
    if !fits(&shortened(least)) {
        return None;
    }
    let widest = items.iter().map(|item| if let DockItem::Chip(chip) = item { width(measure, &chip.name, &label) } else { 0.0 }).fold(least, f64::max);
    Some(shortened(least + largest(0, (widest - least).ceil() as usize, |more| fits(&shortened(least + more as f64))) as f64))
}

/// The items without so many plugins, and with "+N" before Settings.
fn without(items: &[DockItem], count: usize) -> Vec<DockItem> {
    let wrong = |item: &DockItem| matches!(item, DockItem::Chip(chip) if chip.dot == DockDot::Bad);
    let mut plugins: Vec<usize> = items.iter().enumerate().filter(|(_, item)| matches!(item, DockItem::Chip(_))).map(|(at, _)| at).collect();
    let all = plugins.len() == count;
    plugins.sort_by_key(|&at| (items.get(at).is_some_and(wrong), std::cmp::Reverse(at))); // in the order in which they go
    plugins.truncate(count);
    let stays = |(at, item): &(usize, &DockItem)| !plugins.contains(at) && !(all && matches!(item, DockItem::Divider));
    let mut left: Vec<DockItem> = items.iter().enumerate().filter(stays).map(|(_, item)| item.clone()).collect();
    if count > 0
        && let Some(at) = left.iter().position(|item| matches!(item, DockItem::Button { action: Action::ToggleSettings, .. }))
    {
        left.insert(at, DockItem::Button { text: format!("+{count}"), action: Action::OpenSettings, dot: None });
    }
    left
}

/// The room for the word before the name of a plugin from a file.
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
        let drawn: Shape = match item {
            DockItem::Chip(chip) => {
                shapes.extend(chip_shapes(chip, sizes, measure, place));
                at += place.width + sizes.dock_gap;
                continue;
            }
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
            DockItem::Button { text, action, dot } => labelled(sizes, place, text, action, *dot, (Named::Understory, Named::Vellum)).into(),
            DockItem::Quiet { text, action } => labelled(sizes, place, text, action, None, (Named::Canopy, Named::Lichen)).into(),
        };
        shapes.push(drawn);
        at += place.width + sizes.dock_gap;
    }
    shapes
}

/// A chip. Its surface and its dot are drawn below its two buttons. The name's is the whole chip, with the dot, so that no press on a chip reaches the game. The power sign
/// lies on it: of two buttons the first lies on top.
fn chip_shapes(chip: &DockChip, sizes: &Sizes, measure: Measure, place: Rect) -> [Shape; 4] {
    let label = sizes.font(Step::Label);
    let sign = Rect::new(place.x + power_left(sizes), place.y, power_width(sizes), place.height);
    let mut texts: Vec<Shape> = Vec::new();
    let mut at = place.x + name_left(sizes) + BEFORE_NAME * sizes.u;
    if chip.from_file {
        texts.push(sizes.font(Step::Caption).text_in(at, place.y, SIGN, ink(Named::Lichen), place.height).into());
        at += sign_width(true, sizes, measure);
    }
    let letters = if chip.shown { Named::Vellum } else { Named::Lichen };
    texts.push(label.text_in(at, place.y, chip.drawn.as_str(), ink(letters), place.height).into());
    // Never drawn: what a log or a test calls it
    let turns = format!("{} {}", if chip.power == Power::Off { "Turn on" } else { "Turn off" }, chip.name);
    [
        surface(sizes, place, Named::Understory).into(),
        dot_shape(sizes, chip.dot, place.x + sizes.chip_pad / 2.0, place.y).into(),
        drawn_button(sign, &turns, chip.turn.clone(), &label, power_shapes(sizes, chip.power, sign)).into(),
        drawn_button(place, &named(&chip.name, chip.from_file), chip.press.clone(), &label, texts).into(),
    ]
}

/// So many short lines make the power sign's ring.
const RING: u8 = 12;
/// How far the ring is open on each side of its top, in degrees.
const OPEN: f64 = 42.0;

/// The usual sign for power, in the middle of its area: a ring that is open at the top, and a line that comes in there. The ring is made of lines, and not of a whole
/// one with a cover over its top: on a dock that is drawn faint such a cover is half clear, and the ring looks closed.
fn power_shapes(sizes: &Sizes, power: Power, area: Rect) -> Vec<Shape> {
    let (side, thick, colour) = (power_side(sizes), 1.5 * sizes.u * f64::max(1.0, sizes.t * 0.8), power.ink());
    let (x, y) = (area.x + area.width / 2.0, area.y + area.height / 2.0);
    let line = |from: (f64, f64), to: (f64, f64)| Line { colour, thickness: Some(thick), ..Line::new(from.0, from.1, to.0, to.1) };
    let far = (side - thick) / 2.0;
    // Each line goes a little over its ends, or a hair of the ground shows between two
    let each = (360.0 - 2.0 * OPEN).to_radians() / f64::from(RING);
    let half = far * (each / 2.0).tan() + 0.08 * thick;
    let ring = (0..RING).map(|number| {
        let (sin, cos) = (OPEN.to_radians() + each * (f64::from(number) + 0.5)).sin_cos();
        let middle = (x + far * sin, y + thick / 2.0 - far * cos);
        line((middle.0 - half * cos, middle.1 - half * sin), (middle.0 + half * cos, middle.1 + half * sin))
    });
    ring.chain([line((x, y - thick / 2.0 - side / 2.0), (x, y))]).map(Shape::from).collect()
}

fn surface(sizes: &Sizes, place: Rect, fill: Named) -> RoundedBox {
    let (large, small) = sizes.corners(Corners::Button);
    RoundedBox { fill: Some(ink(fill)), large, small, border: Some(ink(Named::Bark)), border_width: sizes.border, ..RoundedBox::new(place.x, place.y, place.width, sizes.item) }
}

/// The dot with its left edge at `left`, in the middle of an item at `top`.
fn dot_shape(sizes: &Sizes, dot: DockDot, left: f64, top: f64) -> Dot {
    let (fill, ring) = dot.inks();
    Dot { fill, ring, ring_width: sizes.border, ..Dot::new(left + sizes.dot / 2.0, top + sizes.item / 2.0, sizes.dot) }
}

/// A button: its surface, its dot, and its text. `colours` are the surface's and the text's.
fn labelled(sizes: &Sizes, place: Rect, text: &str, action: &Action, dot: Option<DockDot>, colours: (Named, Named)) -> Button {
    let label = sizes.font(Step::Label);
    let mut drawn: Vec<Shape> = vec![surface(sizes, place, colours.0).into()];
    let mut left = place.x + sizes.chip_pad / 2.0;
    if let Some(dot) = dot {
        drawn.push(dot_shape(sizes, dot, left, place.y).into());
        left += sizes.dot + sizes.dot_gap;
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
