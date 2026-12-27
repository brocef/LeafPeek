//! What the Debugger draws on the game: outlines and texts.

use crate::geometry::{Edges, rect};

#[derive(Debug, Clone, PartialEq)]
pub enum Shape {
    Outline(Outline),
    Text(Text),
}

#[derive(Debug, Clone, PartialEq)]
pub struct Outline {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    pub colour: &'static str,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Text {
    pub x: f64,
    pub y: f64,
    pub text: String,
    pub colour: &'static str,
    pub size: f64,
    /// Whether x is its right end.
    pub right: bool,
}

impl Text {
    /// Where it is drawn at most.
    pub fn edges(&self) -> Edges {
        rect(self.x, self.y, &self.text, self.size, self.right)
    }
}

impl Shape {
    /// The colour, to change it.
    pub fn colour(&mut self) -> &mut &'static str {
        match self {
            Self::Outline(outline) => &mut outline.colour,
            Self::Text(text) => &mut text.colour,
        }
    }
}
