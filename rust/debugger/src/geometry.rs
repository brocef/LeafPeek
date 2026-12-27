//! Where the Debugger's texts and outlines lie, in the picture's pixels, and how wide a text is. Follows the lower half of
//! `leafpeek/plugins/debugger/unread.py`.

use python::sum;

/// A rectangle's left, top, right and bottom.
pub type Edges = (f64, f64, f64, f64);
/// How far the picture goes to the right and down.
pub type End = (f64, f64);

/// How wide a letter is, for the text's size, since a plugin cannot measure a text. Each width is at least that of the Mac's font at 15 pixels;
/// Windows' font is narrower.
const LETTERS: [(f64, &str); 18] = [
    (0.28, " ijl|"),
    (0.32, "',./:;I\\"),
    (0.36, "!"),
    (0.40, "()[]ft{}"),
    (0.44, "r"),
    (0.48, "*-"),
    (0.52, "\"`"),
    (0.56, "?_acsvxyz"),
    (0.60, "EFJLehknou"),
    (0.65, "#$+0123456789<=>Tbdgpq~"),
    (0.69, "BKPRSVYZ"),
    (0.72, "&ACX^"),
    (0.76, "DGHNU"),
    (0.80, "OQ"),
    (0.84, "w"),
    (0.88, "M"),
    (0.92, "@m…"),
    (1.00, "%W"),
];
/// Any other letter's width.
const OTHER: f64 = 1.0;
/// Below 15 pixels the font is set wider, by so much a letter for each pixel.
const SMALLER: f64 = 0.0065;
/// A label's two sides, for its size.
const SIDES: f64 = 0.85;
/// A label's height, for its size.
pub const LINE: f64 = 4.0 / 3.0;

fn width(letter: char) -> f64 {
    LETTERS.iter().find(|(_, letters)| letters.contains(letter)).map_or(OTHER, |(width, _)| *width)
}

/// The smaller of two numbers; the first when they are equal.
pub fn lower(one: f64, other: f64) -> f64 {
    if other < one { other } else { one }
}

/// The larger of two numbers; the first when they are equal.
pub fn higher(one: f64, other: f64) -> f64 {
    if other > one { other } else { one }
}

/// The smallest number; None of none.
pub fn least(numbers: impl IntoIterator<Item = f64>) -> Option<f64> {
    numbers.into_iter().reduce(lower)
}

/// The largest number; None of none.
pub fn most(numbers: impl IntoIterator<Item = f64>) -> Option<f64> {
    numbers.into_iter().reduce(higher)
}

/// At least the width of a text's label, and at most about a seventh more.
pub fn wide(text: &str, size: f64) -> f64 {
    (sum(text.chars().map(width)) + higher(15.0 - size, 0.0) * SMALLER * python::count(text) as f64 + SIDES) * size
}

/// Where a text is drawn at most. `right`: x is its right end.
pub fn rect(x: f64, y: f64, text: &str, size: f64, right: bool) -> Edges {
    let width = wide(text, size);
    (if right { x - width } else { x }, y, if right { x } else { x + width }, y + size * LINE)
}

pub fn meet(a: Edges, b: Edges) -> bool {
    a.0 < b.2 - 0.01 && b.0 < a.2 - 0.01 && a.1 < b.3 - 0.01 && b.1 < a.3 - 0.01
}

/// Whether a text can stand there: all of it in the picture, and over nothing that is there already.
pub fn free(at: Edges, end: End, taken: &[Edges]) -> bool {
    at.0 >= 0.0 && at.1 >= 0.0 && at.2 <= end.0 + 0.01 && at.3 <= end.1 + 0.01 && !taken.iter().any(|one| meet(at, *one))
}

/// From a place's left, top, width and height.
pub fn edges((x, y, width, height): (f64, f64, f64, f64)) -> Edges {
    (x, y, x + width, y + height)
}
