//! What is drawn from a plugin's own drawing, held in types that can do no more than it may: show something, and tell the plugin that an element of it was
//! clicked. A button that folds a card, drags it or opens a place cannot be put among these, since that does not compile.

use system::{Action, Dot, FromPlugin, Line, Outline, Picture, RoundedBox, Shape, Text};

use crate::Rect;
use crate::buttons::drawn_button;
use crate::sizes::Font;

/// A shape that takes no press.
pub(crate) struct Still(Shape);

macro_rules! still {
    ($($kind:ident),*) => {$(
        impl From<$kind> for Still {
            fn from(shape: $kind) -> Self {
                Self(shape.into())
            }
        }
    )*};
}
still!(Outline, Line, Text, RoundedBox, Dot, Picture);

impl From<Still> for Shape {
    fn from(still: Still) -> Self {
        still.0
    }
}

/// Shapes in the order in which they are drawn.
#[derive(Default)]
pub(crate) struct Drawn(Vec<Shape>);

impl Drawn {
    pub fn push(&mut self, still: impl Into<Still>) {
        self.0.push(still.into().into());
    }

    /// An element that can be clicked, drawn from these shapes.
    pub fn push_button(&mut self, place: Rect, text: &str, does: FromPlugin, font: &Font, drawn: Self) {
        self.0.push(drawn_button(place, text, Action::FromPlugin(does), font, drawn.into_shapes()).into());
    }

    pub fn append(&mut self, other: Self) {
        self.0.extend(other.0);
    }

    pub fn into_shapes(self) -> Vec<Shape> {
        self.0
    }
}
