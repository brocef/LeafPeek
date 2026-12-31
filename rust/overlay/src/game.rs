//! A plugin's shapes on the game's picture, and dimming. Follows "dimming" and "shapes on the game" in `leafpeek/host/overlay_layout.py`.

use look::{Corners, Face, Step, Tone};
use system::{Button, Line, Outline, Shape, Text};
use types::ui::{Shape as Given, ShapeKind};

use crate::from_plugin::Still;
use crate::ink::{chip_inks, glass};
use crate::pieces::chip_surface;
use crate::tone::{colour_of, mark_of, marked, tone_named, tone_of};
use crate::{Measure, Rect, Size, Sizes};

/// In pixels, before the first picture; from then on a label is no larger than the picture is high.
const LARGEST_LABEL: f64 = 200.0;

/// Every shape at the look's `dimmed` opacity, a button's drawing too: the canvases cannot dim several shapes as one.
pub fn dimmed(shapes: Vec<Shape>) -> Vec<Shape> {
    let by = look::DIMMED;
    let dim = |mut shape: Shape| {
        match &mut shape {
            Shape::Button(Button { drawn, .. }) => *drawn = dimmed(std::mem::take(drawn)),
            Shape::RoundedBox(shape) => {
                shape.opacity *= by;
                shape.border_opacity *= by;
            }
            Shape::Outline(shape) => shape.opacity *= by,
            Shape::Line(shape) => shape.opacity *= by,
            Shape::Text(shape) => shape.opacity *= by,
            Shape::Dot(shape) => shape.opacity *= by,
            Shape::Picture(shape) => shape.opacity *= by,
            Shape::Dialog(_) | Shape::ScrollArea(_) => {}
        }
        shape
    };
    shapes.into_iter().map(dim).collect()
}

/// A plugin's shapes on the game, as `types::ui::read` gives them. None of them can be pressed: a click there is the game's.
pub fn game_shapes(shapes: &[Given], sizes: &Sizes, picture: Option<Size>, measure: Measure) -> Vec<Shape> {
    let mut found: Vec<Still> = Vec::new();
    for shape in shapes {
        let tone = tone_named(shape.tone);
        let given = shape.colour.as_deref();
        let colour = colour_of(tone, given);
        let line = |thickness: f64| (Some(thickness), if tone == Tone::Remembered { 3.0 * thickness } else { 0.0 });
        match &shape.kind {
            ShapeKind::Outline { x, y, width, height, thickness } => {
                let (thickness, dash) = line(thickness.value() * sizes.u);
                found.push(Outline { colour, thickness, dash, ..Outline::new(x.value(), y.value(), width.value(), height.value()) }.into());
            }
            ShapeKind::Line { x1, y1, x2, y2, thickness } => {
                let (thickness, dash) = line(thickness.value() * sizes.u);
                found.push(Line { colour, thickness, dash, ..Line::new(x1.value(), y1.value(), x2.value(), y2.value()) }.into());
            }
            ShapeKind::Label { x, y, text, strength, mark, style, size, anchor, background } => {
                let tone = tone_of(tone, *strength);
                let text = marked(mark_of(tone, mark), text);
                let size = size.value().min(picture.map_or(LARGEST_LABEL, |picture| picture.1));
                let chip = *style == "chip";
                let step = if chip { Step::Chip } else { Step::Label }.look();
                let (h, pad) = (size * step.line / step.size, size * 0.4);
                let w = measure(&text, size, Face::System, step.weight) + 2.0 * pad;
                let (mut x, mut y) = (x.value(), y.value());
                if anchor.ends_with("right") {
                    x -= w;
                }
                if anchor.starts_with("bottom") {
                    y -= h;
                }
                let place = Rect::new(x, y, w, h);
                let place = picture.map_or(place, |picture| place.inside(picture));
                let (surface, colour) = if chip {
                    let (fill, colour) = chip_inks(tone, u8::try_from(*strength).unwrap_or(3));
                    let fill = background.as_deref().and_then(|fill| fill.parse().ok()).unwrap_or(fill);
                    (chip_surface(sizes, place, Some(fill)), given.and_then(|colour| colour.parse().ok()).unwrap_or(colour))
                } else {
                    (glass(place, sizes.corners(Corners::Chip)), colour_of(tone, given))
                };
                let text = Text { colour, size, face: Face::System, weight: step.weight, backed: false, line: h, ..Text::new(place.x + pad, place.y, text) };
                found.extend([surface.into(), text.into()]);
            }
        }
    }
    found.into_iter().map(Shape::from).collect()
}
