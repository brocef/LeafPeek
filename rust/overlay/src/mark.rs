//! LeafPeek's mark, drawn from shapes. The numbers are those of `leafpeek/look/mark.svg`, in its square of 32 units; a test compares them.

use look::{Named, Tone};
use system::{Dot, RoundedBox, Shape};

use crate::ink::{ink, ink_of};

/// The leaf's path runs round this: x, y, width, height.
const LEAF: (f64, f64, f64, f64) = (2.0, 2.0, 28.0, 28.0);
/// The corners at the top left and the bottom right.
const LARGE: f64 = 14.5;
const SMALL: f64 = 2.5;
const STROKE: f64 = 2.0;
/// Each circle: x, y, radius, colour.
const CIRCLES: [(f64, f64, f64, Named); 3] = [(16.0, 16.0, 7.5, Named::Vellum), (16.0, 16.0, 4.75, Named::Canopy), (17.5, 17.0, 2.0, Named::Lantern)];

/// The mark in a square of `side` at (x, y). The path's stroke is centred on it, so the rounded box, whose border lies inside its edge, is half the
/// stroke larger on every side.
pub fn mark_shapes(x: f64, y: f64, side: f64) -> Vec<Shape> {
    let k = side / 32.0;
    let (left, top, width, height) = LEAF;
    let half = STROKE / 2.0;
    let leaf = RoundedBox {
        fill: Some(ink(Named::Canopy)),
        large: (LARGE + half) * k,
        small: (SMALL + half) * k,
        border: Some(ink_of(Tone::Good)),
        border_width: STROKE * k,
        ..RoundedBox::new(x + (left - half) * k, y + (top - half) * k, (width + STROKE) * k, (height + STROKE) * k)
    };
    let circles = CIRCLES.map(|(cx, cy, radius, colour)| Dot { fill: Some(ink(colour)), ..Dot::new(x + cx * k, y + cy * k, 2.0 * radius * k) }.into());
    std::iter::once(leaf.into()).chain(circles).collect()
}

#[cfg(test)]
mod tests {
    use look::source::{mark_text, parse};

    use super::*;

    /// The path runs clockwise from the end of the top left corner, so each place in it follows from the leaf's rectangle and its corners.
    #[test]
    fn the_numbers_are_those_of_the_drawn_mark() -> Result<(), String> {
        let svg = mark_text(&parse(include_str!("../../../leafpeek/look/look.json"))?)?;
        let (left, top, width, height) = LEAF;
        let (right, bottom) = (left + width, top + height);
        // The path begins a unit left of where the corner's curve ends in Python's reading; its corners are what a curve goes across and down.
        let path = [
            format!("H{}C", right - SMALL),
            format!("{right} {}V{}C", top + SMALL, bottom - LARGE),
            format!("H{}C", left + SMALL),
            format!("{left} {}V{}C", bottom - SMALL, top + LARGE),
            format!("stroke-width=\"{STROKE}\""),
        ];
        let circles = CIRCLES.map(|(x, y, radius, colour)| format!("<circle cx=\"{x}\" cy=\"{y}\" r=\"{radius}\" fill=\"{}\"/>", colour.look().hex));
        for part in path.iter().chain(&circles) {
            assert!(svg.contains(part), "no {part} in {svg}");
        }
        Ok(())
    }
}
