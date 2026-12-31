//! Buttons drawn as leaves. Follows `leaf_button` in `leafpeek/host/overlay_layout.py`.

use look::{Corners, Named};
use system::{Action, Button, Colour, RoundedBox, Shape};

use crate::from_plugin::Drawn;
use crate::ink::ink;
use crate::sizes::{Font, Measure, width};
use crate::{Rect, Sizes};

/// How high the small buttons at a card's foot and under the notices are. Follows `more_height`.
pub(crate) fn foot_height(sizes: &Sizes) -> f64 {
    f64::max(sizes.font(look::Step::Caption).line, sizes.hit)
}

/// The width of a button with this text, never below what can be clicked.
pub(crate) fn button_width(sizes: &Sizes, measure: Measure, text: &str, font: &Font) -> f64 {
    f64::max(width(measure, text, font) + sizes.chip_pad, sizes.hit)
}

/// A button of LeafPeek's own, drawn as a leaf.
pub(crate) fn leaf_button(sizes: &Sizes, measure: Measure, place: Rect, text: &str, action: Action, font: &Font, colour: Colour) -> Button {
    drawn_button(place, text, action, font, leaf(sizes, measure, place, text, font, colour).into_shapes())
}

/// How a button looks: a leaf-cornered raised surface with a border, and its text in the middle.
pub(crate) fn leaf(sizes: &Sizes, measure: Measure, place: Rect, text: &str, font: &Font, colour: Colour) -> Drawn {
    let Rect { x, y, width: w, height: h } = place;
    let (large, small) = sizes.corners(Corners::Button);
    let text_width = width(measure, text, font);
    let surface = RoundedBox { fill: Some(ink(Named::Understory)), large, small, border: Some(ink(Named::Bark)), border_width: sizes.border, ..RoundedBox::new(x, y, w, h) };
    let mut found = Drawn::default();
    found.push(surface);
    found.push(font.text_in(x + (w - text_width) / 2.0, y, text, colour, h));
    found
}

/// A button that is drawn from these shapes.
pub(crate) fn drawn_button(place: Rect, text: &str, action: Action, font: &Font, drawn: Vec<Shape>) -> Button {
    Button { size: font.size, face: font.face, weight: font.weight, drawn, ..Button::new(place.x, place.y, place.width, place.height, text, action) }
}
