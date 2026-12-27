//! Sizes in pixels of the game's picture, and texts made to fit. Follows "sizes" in `leafpeek/host/overlay_layout.py`.

use look::{Corners, Face, Step};
use system::{Colour, Text};

/// How wide the canvas draws a text, in pixels of the game's picture: the text, its size in such pixels, its face and its weight (`Canvas::measure`).
/// Nothing in this package knows a font.
pub type Measure<'a> = &'a dyn Fn(&str, f64, Face, u16) -> f64;

/// What a text that was cut ends in.
pub(crate) const MORE: &str = "…";
/// Between cards, and between columns, in interface pixels.
const GAP: f64 = 8.0;
/// Every area that is read is kept clear by this much on each side, in interface pixels.
const AREA_MARGIN: f64 = 4.0;
/// The most lines of a notice.
pub(crate) const NOTICE_LINES: usize = 3;

/// A step of the look's type, in pixels of the picture.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Font {
    pub size: f64,
    pub line: f64,
    pub face: Face,
    pub weight: u16,
}

impl Font {
    /// A text in this font on a surface, its letters in the middle of a line of the font's own height. Follows `_text`.
    pub(crate) fn text(&self, x: f64, y: f64, text: impl Into<String>, colour: Colour) -> Text {
        self.text_in(x, y, text, colour, self.line)
    }

    /// The same in a line that is `line` high.
    pub(crate) fn text_in(&self, x: f64, y: f64, text: impl Into<String>, colour: Colour, line: f64) -> Text {
        Text { colour, size: self.size, face: self.face, weight: self.weight, backed: false, line, ..Text::new(x, y, text) }
    }
}

/// Every size of the overlay, in pixels of the picture, for one scale and one text size.
///
/// Sizes are interface pixels times the view's scale (`u`); type and the space round it times the text size too (`t`). Borders, outlines, the mark's
/// corners and what can be clicked are not multiplied by the text size.
#[derive(Debug, Clone, PartialEq)]
pub struct Sizes {
    pub u: f64,
    pub t: f64,
    /// The smallest thing to click.
    pub hit: f64,
    pub border: f64,
    /// The dock's items: chips, buttons and the grip's square.
    pub item: f64,
    pub dock_pad: f64,
    pub dock_left: f64,
    pub dock_right: f64,
    pub dock_gap: f64,
    /// How much wider than its text a chip or a button is.
    pub chip_pad: f64,
    pub dot: f64,
    pub dot_gap: f64,
    /// A chip's title is cut to this.
    pub chip_title: f64,
    pub card_least: f64,
    pub card_most: f64,
    pub card_side: f64,
    /// A card's title bar.
    pub bar: f64,
    pub body_top: f64,
    pub body_bottom: f64,
    pub part_gap: f64,
    /// The square place of an item's icon in a table.
    pub icon: f64,
    /// Between a table's columns; half of it between a row's pieces.
    pub column_gap: f64,
    pub notice_most: f64,
    pub notice_v: f64,
    pub notice_h: f64,
    pub stripe: f64,
    pub notice_gap: f64,
    pub track: f64,
    pub gap: f64,
    pub margin: f64,
}

impl Sizes {
    pub fn new(scale: f64, text_size: f64) -> Self {
        let (u, t) = (scale, text_size);
        let hit = look::HIT_TARGET * u;
        Self {
            u,
            t,
            hit,
            border: look::BORDER * u,
            item: f64::max(20.0, 16.0 * t + 4.0) * u,
            dock_pad: 3.0 * u,
            dock_left: 6.0 * u,
            dock_right: 4.0 * u,
            dock_gap: 4.0 * u,
            chip_pad: 16.0 * t * u,
            dot: 7.0 * u,
            dot_gap: 5.0 * u,
            chip_title: 96.0 * t * u,
            card_least: 180.0 * t * u,
            card_most: 360.0 * t * u,
            card_side: 10.0 * t * u,
            bar: f64::max(24.0 * t * u, hit),
            body_top: 8.0 * t * u,
            body_bottom: 10.0 * t * u,
            part_gap: 8.0 * t * u,
            icon: 20.0 * t * u,
            column_gap: 12.0 * t * u,
            notice_most: 400.0 * t * u,
            notice_v: 5.0 * t * u,
            notice_h: 10.0 * t * u,
            stripe: 3.0 * u,
            notice_gap: 4.0 * u,
            track: 4.0 * u,
            gap: GAP * u,
            margin: AREA_MARGIN * u,
        }
    }

    pub fn font(&self, step: Step) -> Font {
        let found = step.look();
        Font { size: found.size * self.u * self.t, line: found.line * self.u * self.t, face: found.face, weight: found.weight }
    }

    /// The radius of the large corners and of the small ones.
    pub fn corners(&self, kind: Corners) -> (f64, f64) {
        let found = kind.look();
        (found.large * self.u, found.small * self.u)
    }
}

/// The width of a text; an empty one is not measured.
pub fn width(measure: Measure, text: &str, font: &Font) -> f64 {
    if text.is_empty() { 0.0 } else { measure(text, font.size, font.face, font.weight) }
}

/// The largest number from `low` to `high` that fits, when whatever is above one that does not fit does not fit either. `low` is not asked about.
pub(crate) fn largest(mut low: usize, mut high: usize, fits: impl Fn(usize) -> bool) -> usize {
    while low < high {
        let middle = (low + high).div_ceil(2);
        if fits(middle) { low = middle } else { high = middle - 1 }
    }
    low
}

/// The text, or its longest start that fits in `most` with "…" after it.
pub fn cut(measure: Measure, text: &str, font: &Font, most: f64) -> String {
    let most = most + 1e-6; // a text exactly as wide as the room fits
    if width(measure, text, font) <= most {
        return text.to_string();
    }
    let started = |letters| python::start(text, letters).trim_end_matches(python::is_space).to_string() + MORE;
    started(largest(0, python::count(text), |letters| width(measure, &started(letters), font) <= most))
}

/// The longest start of the text that fits in `most`, at least one letter, and the rest.
pub(crate) fn break_word<'a>(measure: Measure, text: &'a str, font: &Font, most: f64) -> (&'a str, &'a str) {
    let most = most + 1e-6;
    python::split_at(text, largest(1, python::count(text), |letters| width(measure, python::start(text, letters), font) <= most))
}

/// The text in lines that fit in `most`, broken at spaces, at most `lines` of them, the last ending in "…" when more is left. A word too long for a
/// line of its own is cut.
pub fn wrap(measure: Measure, text: &str, font: &Font, most: f64, lines: usize) -> Vec<String> {
    let mut found: Vec<String> = Vec::new();
    let mut words = python::words(text).peekable();
    while found.len() < lines {
        let Some(first) = words.next() else { break };
        let mut line = first.to_string();
        while let Some(longer) = words.peek().map(|next| format!("{line} {next}")).filter(|longer| width(measure, longer, font) <= most) {
            line = longer;
            words.next();
        }
        found.push(cut(measure, &line, font, most));
    }
    let rest: Vec<&str> = words.collect();
    if let Some(last) = found.last_mut().filter(|_| !rest.is_empty()) {
        *last = cut(measure, &format!("{last} {}", rest.join(" ")), font, most); // its next word did not fit
    }
    if found.is_empty() { vec![String::new()] } else { found }
}
