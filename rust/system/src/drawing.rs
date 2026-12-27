//! The shapes that are drawn over the game, in pixels of its picture. They follow the classes of `leafpeek/overlay.py`, with the same defaults.
//!
//! A shape is plain data. Python refuses a wrong one where it is made; here a colour or a face cannot be wrong, and `Shape::check` finds the rest.

use std::fmt;
use std::sync::Arc;

use picture::Pixels;

use crate::{Action, Drag, Wheel};

/// A colour as red, green, blue.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Colour {
    pub red: u8,
    pub green: u8,
    pub blue: u8,
}

impl Colour {
    pub const WHITE: Self = Self::new(255, 255, 255);
    /// What an outline or a line has when no colour is given.
    pub const GREEN: Self = Self::new(0, 255, 0);

    pub const fn new(red: u8, green: u8, blue: u8) -> Self {
        Self { red, green, blue }
    }
}

impl std::str::FromStr for Colour {
    type Err = Wrong;

    /// Reads `#rrggbb`, and nothing else.
    fn from_str(text: &str) -> Result<Self, Wrong> {
        let read = || {
            let digits = text.strip_prefix('#').filter(|digits| digits.len() == 6 && digits.bytes().all(|digit| digit.is_ascii_hexdigit()))?;
            let [_, red, green, blue] = u32::from_str_radix(digits, 16).ok()?.to_be_bytes();
            Some(Self { red, green, blue })
        };
        read().ok_or_else(|| Wrong(format!("a colour must look like #00ff00, not {text:?}")))
    }
}

impl fmt::Display for Colour {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(to, "#{:02x}{:02x}{:02x}", self.red, self.green, self.blue)
    }
}

/// What is wrong with a shape.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Wrong(pub String);

impl fmt::Display for Wrong {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        to.write_str(&self.0)
    }
}

impl std::error::Error for Wrong {}

/// The system's font, whose digits are equally wide, or its font in which every letter is.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Face {
    System,
    Mono,
}

impl Face {
    pub fn word(self) -> &'static str {
        match self {
            Self::System => "system",
            Self::Mono => "mono",
        }
    }
}

impl std::str::FromStr for Face {
    type Err = Wrong;

    fn from_str(text: &str) -> Result<Self, Wrong> {
        [Self::System, Self::Mono].into_iter().find(|face| face.word() == text).ok_or_else(|| Wrong(format!("a face is one of system, mono, not {text:?}")))
    }
}

/// The outline of a rectangle (Python's `Box`, a name that Rust uses for something else).
#[derive(Debug, Clone, PartialEq)]
pub struct Outline {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    pub colour: Colour,
    /// None is one pixel of the screen at every scale (one point on a Mac); a number is in pixels of the game's picture.
    pub thickness: Option<f64>,
    /// How long each dash and each gap is, from the top left corner clockwise; 0 is a whole line.
    pub dash: f64,
    pub opacity: f64,
}

impl Outline {
    pub fn new(x: f64, y: f64, width: f64, height: f64) -> Self {
        Self { x, y, width, height, colour: Colour::GREEN, thickness: None, dash: 0.0, opacity: 1.0 }
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct Line {
    pub x1: f64,
    pub y1: f64,
    pub x2: f64,
    pub y2: f64,
    pub colour: Colour,
    /// This, the dash and the opacity as an outline's.
    pub thickness: Option<f64>,
    pub dash: f64,
    pub opacity: f64,
}

impl Line {
    pub fn new(x1: f64, y1: f64, x2: f64, y2: f64) -> Self {
        Self { x1, y1, x2, y2, colour: Colour::GREEN, thickness: None, dash: 0.0, opacity: 1.0 }
    }
}

/// Text on a backing.
#[derive(Debug, Clone, PartialEq)]
pub struct Text {
    /// The top left corner, or the top right one when `right`.
    pub x: f64,
    pub y: f64,
    pub text: String,
    pub colour: Colour,
    pub size: f64,
    pub right: bool,
    /// The backing's colour, drawn solid; None is dark and see-through.
    pub background: Option<Colour>,
    pub face: Face,
    /// As in CSS, from 100 to 900.
    pub weight: u16,
    /// Without a backing it is for text on a surface.
    pub backed: bool,
    /// Above 0: how high its line is. The letters stand in its middle, and a backing fills it.
    pub line: f64,
    /// Multiplies what its colours have themselves.
    pub opacity: f64,
}

impl Text {
    pub fn new(x: f64, y: f64, text: impl Into<String>) -> Self {
        Self { x, y, text: text.into(), colour: Colour::WHITE, size: 12.0, right: false, background: None, face: Face::Mono, weight: 500, backed: true, line: 0.0, opacity: 1.0 }
    }
}

/// A surface: filled, then its border over the fill, inside its edge.
#[derive(Debug, Clone, PartialEq)]
pub struct RoundedBox {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    pub fill: Option<Colour>,
    /// Of the fill.
    pub opacity: f64,
    /// The radius of the corners at the top left and the bottom right. Each radius is at most half the shorter side.
    pub large: f64,
    /// The radius of the other two.
    pub small: f64,
    pub border: Option<Colour>,
    pub border_width: f64,
    pub border_opacity: f64,
}

impl RoundedBox {
    pub fn new(x: f64, y: f64, width: f64, height: f64) -> Self {
        Self { x, y, width, height, fill: None, opacity: 1.0, large: 0.0, small: 0.0, border: None, border_width: 1.0, border_opacity: 1.0 }
    }
}

/// A filled circle round (x, y), a ring, or a ring round a fill. The ring lies inside the edge.
#[derive(Debug, Clone, PartialEq)]
pub struct Dot {
    pub x: f64,
    pub y: f64,
    pub diameter: f64,
    pub fill: Option<Colour>,
    pub opacity: f64,
    pub ring: Option<Colour>,
    pub ring_width: f64,
}

impl Dot {
    pub fn new(x: f64, y: f64, diameter: f64) -> Self {
        Self { x, y, diameter, fill: None, opacity: 1.0, ring: None, ring_width: 1.0 }
    }
}

/// A small picture of LeafPeek's own, such as an item's icon. Plugins cannot give one; they only name an item.
#[derive(Debug, Clone, PartialEq)]
pub struct Picture {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    /// Blue, green, red and opacity. Shared, so that a copy of a drawing list costs nothing.
    pub pixels: Arc<Pixels<4>>,
    pub opacity: f64,
}

impl Picture {
    pub fn new(x: f64, y: f64, width: f64, height: f64, pixels: Arc<Pixels<4>>) -> Self {
        Self { x, y, width, height, pixels, opacity: 1.0 }
    }

    /// The picture at another size, each colour multiplied by its opacity, as both systems' windows want it. Follows `Picture.at`.
    ///
    /// Each new pixel is the average of the part that it covers: an enlarged pixel keeps its sharp edges, and none is lost when the picture shrinks.
    pub fn at(&self, columns: usize, rows: usize) -> Pixels<4> {
        let (old_rows, old_columns) = (self.pixels.height(), self.pixels.width());
        let (down, across) = (shares(old_rows, rows), shares(old_columns, columns));
        // First all rows of the new picture with the old columns, then the columns, in the order in which Python multiplies.
        let halfway: Vec<Vec<[f64; 4]>> = down
            .iter()
            .map(|parts| {
                let mut line = vec![[0.0; 4]; old_columns];
                for &(row, share) in parts {
                    for (into, &pixel) in line.iter_mut().zip(self.pixels.view().row(row)) {
                        add(into, multiplied(pixel), share);
                    }
                }
                line
            })
            .collect();
        Pixels::by_rows(rows, columns, |row, into| {
            let Some(line) = halfway.get(row) else { return };
            for (pixel, parts) in into.iter_mut().zip(&across) {
                let mut sum = [0.0; 4];
                for &(column, share) in parts {
                    add(&mut sum, line.get(column).copied().unwrap_or_default(), share);
                }
                let opacity = sum[3];
                // No colour above its opacity. The millionth is for a sum that ends a hair below a half.
                *pixel = sum.map(|value| (value.min(opacity) + 0.5 + 1e-6).floor().clamp(0.0, 255.0) as u8);
            }
        })
    }
}

fn add(sum: &mut [f64; 4], values: [f64; 4], share: f64) {
    for (into, value) in sum.iter_mut().zip(values) {
        *into += share * value;
    }
}

/// The colours multiplied by the pixel's opacity.
fn multiplied([blue, green, red, opacity]: [u8; 4]) -> [f64; 4] {
    let share = f64::from(opacity) / 255.0;
    [f64::from(blue) * share, f64::from(green) * share, f64::from(red) * share, f64::from(opacity)]
}

/// For each of `new` pixels the old ones that it covers, and how much of it each fills.
fn shares(old: usize, new: usize) -> Vec<Vec<(usize, f64)>> {
    let (step, back) = (old as f64 / new as f64, new as f64 / old as f64);
    (0..new)
        .map(|at| {
            let (from, to) = (at as f64 * step, (at + 1) as f64 * step);
            (0..old).map(|cell| (cell, (to.min(cell as f64 + 1.0) - from.max(cell as f64)).max(0.0) * back)).filter(|&(_, share)| share > 0.0).collect()
        })
        .collect()
}

/// A place that takes the mouse. A click on it does not reach the game.
#[derive(Debug, Clone, PartialEq)]
pub struct Button {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    /// In its middle, or at its left when it has a `detail`.
    pub text: String,
    /// Told when the mouse is pressed on it.
    pub action: Action,
    pub size: f64,
    /// Told while it is dragged; None when it cannot be.
    pub drag: Option<Drag>,
    /// At its right.
    pub detail: String,
    pub face: Face,
    pub weight: u16,
    /// When there are any, these are drawn in place of its own background, border and text, cut to its rectangle. Python allows only shapes that draw
    /// something; `Shape::check` refuses the others.
    pub drawn: Vec<Shape>,
}

impl Button {
    pub fn new(x: f64, y: f64, width: f64, height: f64, text: impl Into<String>, action: Action) -> Self {
        Self { x, y, width, height, text: text.into(), action, size: 12.0, drag: None, detail: String::new(), face: Face::System, weight: 500, drawn: Vec::new() }
    }
}

/// A small window of LeafPeek's own (the settings window), above everything else. It takes every click, drag and turn of the wheel in its rectangle.
#[derive(Debug, Clone, PartialEq)]
pub struct Dialog {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    pub contents: Vec<Shape>,
    /// Whether it has a background and a border of its own.
    pub framed: bool,
}

impl Dialog {
    pub fn new(x: f64, y: f64, width: f64, height: f64, contents: Vec<Shape>) -> Self {
        Self { x, y, width, height, contents, framed: true }
    }
}

/// The rectangle of a card whose lines scroll. It draws nothing. It takes clicks and drags beside its buttons, which then do nothing, and hands on turns
/// of the wheel.
#[derive(Debug, Clone, PartialEq)]
pub struct ScrollArea {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    pub wheel: Wheel,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Shape {
    Outline(Outline),
    Line(Line),
    Text(Text),
    RoundedBox(RoundedBox),
    Dot(Dot),
    Picture(Picture),
    Button(Button),
    Dialog(Dialog),
    ScrollArea(ScrollArea),
}

macro_rules! from_each {
    ($($kind:ident),*) => {$(
        impl From<$kind> for Shape {
            fn from(shape: $kind) -> Self {
                Self::$kind(shape)
            }
        }
    )*};
}
from_each!(Outline, Line, Text, RoundedBox, Dot, Picture, Button, Dialog, ScrollArea);

impl Shape {
    /// Whether it is one that a button may be drawn from (Python's `DRAWING`).
    pub fn draws(&self) -> bool {
        !matches!(self, Self::Button(_) | Self::Dialog(_) | Self::ScrollArea(_))
    }

    /// The name of its class in Python.
    fn name(&self) -> &'static str {
        match self {
            Self::Outline(_) => "Box",
            Self::Line(_) => "Line",
            Self::Text(_) => "Text",
            Self::RoundedBox(_) => "RoundedBox",
            Self::Dot(_) => "Dot",
            Self::Picture(_) => "Picture",
            Self::Button(_) => "Button",
            Self::Dialog(_) => "Dialog",
            Self::ScrollArea(_) => "ScrollArea",
        }
    }

    /// What Python refuses when a shape is made: sizes below 0, an opacity or a weight outside its limits, and shapes that may not stand in another one.
    pub fn check(&self) -> Result<(), Wrong> {
        match self {
            Self::Outline(Outline { thickness, dash, opacity, .. }) | Self::Line(Line { thickness, dash, opacity, .. }) => {
                if let Some(thickness) = thickness {
                    sizes(&[*thickness])?;
                }
                sizes(&[*dash])?;
                opacities(&[*opacity])
            }
            Self::Text(text) => {
                weight(text.weight)?;
                sizes(&[text.line])?;
                opacities(&[text.opacity])
            }
            Self::RoundedBox(shape) => {
                sizes(&[shape.width, shape.height, shape.large, shape.small, shape.border_width])?;
                opacities(&[shape.opacity, shape.border_opacity])
            }
            Self::Dot(dot) => {
                sizes(&[dot.diameter, dot.ring_width])?;
                opacities(&[dot.opacity])
            }
            Self::Picture(picture) => {
                sizes(&[picture.width, picture.height])?;
                opacities(&[picture.opacity])?;
                match (picture.pixels.height(), picture.pixels.width()) {
                    (0, _) | (_, 0) => Err(Wrong("a picture's pixels are rows of blue, green, red and opacity, each from 0 to 255".to_owned())),
                    _ => Ok(()),
                }
            }
            Self::Button(button) => {
                weight(button.weight)?;
                button.drawn.iter().try_for_each(|shape| match shape.draws() {
                    true => shape.check(),
                    false => Err(Wrong(format!("a {} is not a Box, Line, Text, RoundedBox, Dot or Picture", shape.name()))),
                })
            }
            Self::Dialog(dialog) => dialog.contents.iter().try_for_each(|shape| match shape {
                Self::Dialog(_) => Err(Wrong("a Dialog cannot hold another Dialog".to_owned())),
                Self::ScrollArea(_) => Err(Wrong("a ScrollArea is not a Box, Line, Text, RoundedBox, Dot, Picture or Button".to_owned())),
                _ => shape.check(),
            }),
            Self::ScrollArea(_) => Ok(()),
        }
    }
}

fn sizes(sizes: &[f64]) -> Result<(), Wrong> {
    if sizes.iter().any(|&size| size < 0.0) { Err(Wrong(format!("a size cannot be below 0: {sizes:?}"))) } else { Ok(()) }
}

fn opacities(opacities: &[f64]) -> Result<(), Wrong> {
    if opacities.iter().all(|opacity| (0.0..=1.0).contains(opacity)) { Ok(()) } else { Err(Wrong(format!("an opacity is from 0 to 1: {opacities:?}"))) }
}

fn weight(weight: u16) -> Result<(), Wrong> {
    if (100..=900).contains(&weight) { Ok(()) } else { Err(Wrong(format!("a weight is from 100 to 900, not {weight}"))) }
}
