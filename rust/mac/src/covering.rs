//! Which part of the game the window has to cover that holds the drawing, when it is to cover no more than what it shows (`system::Cover::Shapes`). No call of the system
//! stands here: how large a text is drawn, the caller says.

use system::{Rect, Shape, Text};

/// So many points on each side of a shape belong to it as well: AppKit smooths edges, a line with an odd width lies half a point beside its place, and a letter can reach
/// a little out of its room.
const EDGE: f64 = 2.0;

/// The smallest part of the game that holds all shapes, in points from the game's top left corner, never larger than `game` (its width and height). `text_size` gives how
/// wide and how high a text's letters are, and how far below its place they begin, in points.
///
/// It lies on whole points, so that each shape is drawn on the same pixels as in a window over the whole game. Without a shape it is one point in the corner, since a window has
/// to have a size. Buttons, dialogs and scroll areas are windows of their own and count for nothing.
pub fn part(shapes: &[Shape], game: (f64, f64), scale: f64, text_size: impl Fn(&Text) -> (f64, f64, f64)) -> Rect {
    let none = Edges { left: f64::INFINITY, top: f64::INFINITY, right: f64::NEG_INFINITY, bottom: f64::NEG_INFINITY };
    let all = shapes.iter().filter_map(|shape| edges(shape, scale, &text_size)).fold(none, |all, one| Edges {
        left: all.left.min(one.left),
        top: all.top.min(one.top),
        right: all.right.max(one.right),
        bottom: all.bottom.max(one.bottom),
    });
    let (left, top) = ((all.left - EDGE).floor().max(0.0), (all.top - EDGE).floor().max(0.0));
    let (right, bottom) = ((all.right + EDGE).ceil().min(game.0), (all.bottom + EDGE).ceil().min(game.1));
    if right > left && bottom > top { Rect { x: left, y: top, width: right - left, height: bottom - top } } else { Rect { x: 0.0, y: 0.0, width: 1.0, height: 1.0 } }
}

struct Edges {
    left: f64,
    top: f64,
    right: f64,
    bottom: f64,
}

/// Where a shape is drawn, in points. None for one that has a window of its own.
fn edges(shape: &Shape, scale: f64, text_size: impl Fn(&Text) -> (f64, f64, f64)) -> Option<Edges> {
    // `beyond`: how far a line reaches out of the place that it runs along
    let around = |x: f64, y: f64, width: f64, height: f64, beyond: f64| Edges {
        left: x * scale - beyond,
        top: y * scale - beyond,
        right: (x + width) * scale + beyond,
        bottom: (y + height) * scale + beyond,
    };
    let half = |thickness: Option<f64>| thickness.map_or(1.0, |thickness| thickness * scale) / 2.0;
    Some(match shape {
        Shape::Outline(one) => around(one.x, one.y, one.width, one.height, half(one.thickness)),
        Shape::Line(one) => around(one.x1.min(one.x2), one.y1.min(one.y2), (one.x2 - one.x1).abs(), (one.y2 - one.y1).abs(), half(one.thickness)),
        Shape::Text(one) => {
            let (width, height, down) = text_size(one);
            let (left, top, line) = (one.x * scale - if one.right { width } else { 0.0 }, one.y * scale, one.line * scale);
            // The letters can be higher than their line, whose backing fills it
            Edges { left, top: top + down.min(0.0), right: left + width, bottom: top + line.max(down + height) }
        }
        Shape::RoundedBox(one) => around(one.x, one.y, one.width, one.height, 0.0),
        Shape::Dot(one) => around(one.x, one.y, 0.0, 0.0, one.diameter * scale / 2.0),
        Shape::Picture(one) => around(one.x, one.y, one.width, one.height, 0.0),
        Shape::Button(_) | Shape::Dialog(_) | Shape::ScrollArea(_) => return None,
    })
}

#[cfg(test)]
mod tests {
    use std::sync::Arc;

    use picture::Pixels;
    use system::{Action, Button, Dialog, Dot, Line, Outline, Picture, RoundedBox};

    use super::*;

    const GAME: (f64, f64) = (1000.0, 700.0);

    /// The part's left, top, right and bottom, where every text is 40 x 10 points large and stands in the middle of its line.
    fn covered(shapes: &[Shape], scale: f64) -> [f64; 4] {
        let part = part(shapes, GAME, scale, |text| (40.0, 10.0, if text.line > 0.0 { (text.line * scale - 10.0) / 2.0 } else { 0.0 }));
        [part.x, part.y, part.x + part.width, part.y + part.height]
    }

    #[test]
    fn each_kind_of_shape_is_held_with_its_edge() {
        let text = || Text::new(100.0, 50.0, "a");
        let picture = Picture::new(10.0, 20.0, 30.0, 40.0, Arc::new(Pixels::by_rows(1, 1, |_, _| ())));
        let cases: [(Shape, [f64; 4]); 10] = [
            (RoundedBox::new(10.0, 20.0, 30.0, 40.0).into(), [18.0, 38.0, 82.0, 122.0]),
            (picture.into(), [18.0, 38.0, 82.0, 122.0]),
            (Outline::new(10.0, 20.0, 30.0, 40.0).into(), [17.0, 37.0, 83.0, 123.0]),
            (Outline { thickness: Some(3.0), ..Outline::new(10.0, 20.0, 30.0, 40.0) }.into(), [15.0, 35.0, 85.0, 125.0]),
            (Line { thickness: Some(3.0), ..Line::new(40.0, 20.0, 10.0, 60.0) }.into(), [15.0, 35.0, 85.0, 125.0]), // from right to left
            (Dot::new(100.0, 50.0, 10.0).into(), [188.0, 88.0, 212.0, 112.0]),
            (text().into(), [198.0, 98.0, 242.0, 112.0]),
            (Text { right: true, ..text() }.into(), [158.0, 98.0, 202.0, 112.0]),
            (Text { line: 20.0, ..text() }.into(), [198.0, 98.0, 242.0, 142.0]),
            (Text { line: 2.0, ..text() }.into(), [198.0, 95.0, 242.0, 109.0]), // the letters are higher than their line
        ];
        for (shape, edges) in cases {
            assert_eq!(covered(std::slice::from_ref(&shape), 2.0), edges, "{shape:?}");
        }
    }

    #[test]
    fn it_holds_all_shapes_lies_on_whole_points_and_ends_with_the_game() {
        let one = || RoundedBox::new(100.3, 50.6, 10.0, 10.0).into();
        assert_eq!(covered(&[one()], 1.0), [98.0, 48.0, 113.0, 63.0]);
        assert_eq!(covered(&[one(), RoundedBox::new(300.0, 20.0, 5.0, 5.0).into()], 1.0), [98.0, 18.0, 307.0, 63.0]);
        assert_eq!(covered(&[RoundedBox::new(-5.0, 1.0, 2000.0, 10.0).into()], 1.0), [0.0, 0.0, 1000.0, 13.0]);
    }

    #[test]
    fn without_a_drawing_it_is_one_point() {
        let button = Button::new(100.0, 100.0, 50.0, 20.0, "a", Action::Nothing).into();
        let own_windows = [button, Dialog::new(200.0, 200.0, 300.0, 300.0, vec![RoundedBox::new(200.0, 200.0, 9.0, 9.0).into()]).into()];
        assert_eq!(covered(&own_windows, 1.0), [0.0, 0.0, 1.0, 1.0]);
        assert_eq!(covered(&[RoundedBox::new(5000.0, 5000.0, 10.0, 10.0).into()], 1.0), [0.0, 0.0, 1.0, 1.0], "it lies outside the game");
    }
}
