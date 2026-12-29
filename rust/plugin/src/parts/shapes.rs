//! The shapes that a plugin draws on the game's picture, placed in its pixels.

use types::ui::check::{self, At, Count, OLD_BOX, OLD_TEXT, Wrong};
use types::{Json, Object};

use super::{Number, put};

/// A rectangle's edge: in a tone, or in `colour` for a colour that the game itself uses.
#[derive(Debug, Clone, PartialEq)]
pub struct Outline {
    pub x: Number,
    pub y: Number,
    pub width: Number,
    pub height: Number,
    pub tone: Option<String>,
    /// 1 or 2.
    pub thickness: i64,
    pub colour: Option<String>,
}

/// Text. `plain`: the tone's colour on LeafPeek's dark backing; `chip`: filled with the tone's colour (or `background`). `anchor` says which corner
/// (x, y) is.
#[derive(Debug, Clone, PartialEq)]
pub struct Label {
    pub x: Number,
    pub y: Number,
    pub text: String,
    pub tone: Option<String>,
    pub strength: Option<i64>,
    pub mark: Option<String>,
    pub style: String,
    pub size: Number,
    pub anchor: String,
    pub colour: Option<String>,
    pub background: Option<String>,
}

/// A line. With neither a tone nor a colour it is today's green.
#[derive(Debug, Clone, PartialEq)]
pub struct Line {
    pub x1: Number,
    pub y1: Number,
    pub x2: Number,
    pub y2: Number,
    pub colour: Option<String>,
    pub tone: Option<String>,
    pub thickness: i64,
}

/// An outline as plugins drew it before there were UI parts, and still can. Follows the fields of `leafpeek.overlay.Box` that the protocol has; Rust
/// itself has a `Box`.
#[derive(Debug, Clone, PartialEq)]
pub struct Frame {
    pub x: Number,
    pub y: Number,
    pub width: Number,
    pub height: Number,
    pub colour: String,
}

/// Text as plugins drew it before there were UI parts, and still can. x and y are its top-left corner, or its top-right one with `right`. Follows the
/// fields of `leafpeek.overlay.Text` that the protocol has.
#[derive(Debug, Clone, PartialEq)]
pub struct Text {
    pub x: Number,
    pub y: Number,
    pub text: String,
    pub colour: String,
    pub size: Number,
    pub right: bool,
    /// None is the usual dark one.
    pub background: Option<String>,
}

/// A shape on the game's picture.
#[derive(Debug, Clone, PartialEq)]
pub enum Shape {
    Outline(Outline),
    Label(Label),
    Line(Line),
    Frame(Frame),
    Text(Text),
    /// A shape with what it belongs to. `Shape::following` makes one.
    Following(Box<Shape>, Follows),
}

/// What a shape belongs to: the host moves it with that, and hides it when that is gone, picture by picture. Only for LeafPeek's own plugins, for now: the
/// host refuses it from any other.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Follows {
    /// A row of the open player's shop, by its number from 0 among those in sight. `read_at`: that of the value `player_shop` which the shape was made from.
    ShopRow { row: usize, read_at: f64 },
    /// The item description under the mouse. `read_at`: that of the value `descriptions` which the shape was made from.
    Description { read_at: f64 },
}

impl Outline {
    pub fn new(x: impl Into<Number>, y: impl Into<Number>, width: impl Into<Number>, height: impl Into<Number>) -> Self {
        Self { x: x.into(), y: y.into(), width: width.into(), height: height.into(), tone: None, thickness: 1, colour: None }
    }
}

impl Label {
    pub fn new(x: impl Into<Number>, y: impl Into<Number>, text: impl Into<String>) -> Self {
        let (style, anchor) = ("plain".to_owned(), "top-left".to_owned());
        let (x, y, text, size) = (x.into(), y.into(), text.into(), Number::Whole(12));
        Self { x, y, text, tone: None, strength: None, mark: None, style, size, anchor, colour: None, background: None }
    }
}

impl Line {
    pub fn new(x1: impl Into<Number>, y1: impl Into<Number>, x2: impl Into<Number>, y2: impl Into<Number>) -> Self {
        Self { x1: x1.into(), y1: y1.into(), x2: x2.into(), y2: y2.into(), colour: None, tone: None, thickness: 1 }
    }
}

impl Frame {
    pub fn new(x: impl Into<Number>, y: impl Into<Number>, width: impl Into<Number>, height: impl Into<Number>) -> Self {
        Self { x: x.into(), y: y.into(), width: width.into(), height: height.into(), colour: OLD_BOX.to_owned() }
    }
}

impl Text {
    pub fn new(x: impl Into<Number>, y: impl Into<Number>, text: impl Into<String>) -> Self {
        Self { x: x.into(), y: y.into(), text: text.into(), colour: OLD_TEXT.to_owned(), size: Number::Whole(12), right: false, background: None }
    }
}

/// A shape's kind and its places, which come first in its message.
fn placed<const N: usize>(kind: &str, places: [(&str, Number); N]) -> Object {
    places.into_iter().fold(Object::new().with("shape", kind), |found, (name, place)| found.with(name, place))
}

impl Follows {
    fn message(self) -> Object {
        match self {
            Self::ShopRow { row, read_at } => Object::new().with("panel", "player_shop").with("row", row as i64).with("read_at", read_at),
            Self::Description { read_at } => Object::new().with("panel", "descriptions").with("read_at", read_at),
        }
    }
}

impl Shape {
    /// The same shape, which belongs to this.
    #[must_use]
    pub fn following(self, follows: Follows) -> Self {
        let shape = if let Self::Following(shape, _) = self { shape } else { Box::new(self) };
        Self::Following(shape, follows)
    }

    /// The shape as the protocol sends it. Follows `leafpeek.plugin.shape_message`.
    pub fn message(&self) -> Object {
        match self {
            Self::Outline(one) => {
                let mut found = placed("outline", [("x", one.x), ("y", one.y), ("width", one.width), ("height", one.height)]);
                put(&mut found, "tone", one.tone.as_deref());
                put(&mut found, "thickness", (one.thickness != 1).then_some(one.thickness));
                put(&mut found, "colour", one.colour.as_deref());
                found
            }
            Self::Label(one) => {
                let mut found = placed("label", [("x", one.x), ("y", one.y)]).with("text", one.text.as_str());
                put(&mut found, "tone", one.tone.as_deref());
                put(&mut found, "strength", one.strength);
                put(&mut found, "mark", one.mark.as_deref());
                put(&mut found, "style", (one.style != "plain").then_some(one.style.as_str()));
                put(&mut found, "size", (one.size != Number::Whole(12)).then_some(one.size));
                put(&mut found, "anchor", (one.anchor != "top-left").then_some(one.anchor.as_str()));
                put(&mut found, "colour", one.colour.as_deref());
                put(&mut found, "background", one.background.as_deref());
                found
            }
            Self::Line(one) => {
                let mut found = placed("line", [("x1", one.x1), ("y1", one.y1), ("x2", one.x2), ("y2", one.y2)]);
                put(&mut found, "tone", one.tone.as_deref());
                put(&mut found, "thickness", (one.thickness != 1).then_some(one.thickness));
                put(&mut found, "colour", one.colour.as_deref().or(one.tone.is_none().then_some(OLD_BOX)));
                found
            }
            Self::Frame(one) => placed("box", [("x", one.x), ("y", one.y), ("width", one.width), ("height", one.height)]).with("colour", one.colour.as_str()),
            Self::Following(shape, follows) => shape.message().with("follows", follows.message()),
            Self::Text(one) => {
                let found = placed("text", [("x", one.x), ("y", one.y)]).with("text", one.text.as_str());
                let mut found = found.with("colour", one.colour.as_str()).with("size", one.size).with("right", one.right);
                put(&mut found, "background", one.background.as_deref());
                found
            }
        }
    }

    /// Whether Python would let it be made. A `Frame` and a `Text` are checked for their colours alone there, by `leafpeek.overlay`.
    pub fn check(&self) -> Result<(), Wrong> {
        let colours = match self {
            Self::Following(shape, _) => return shape.check(),
            Self::Frame(one) => vec![&one.colour],
            Self::Text(one) => [&one.colour].into_iter().chain(&one.background).collect(),
            _ => return check::check_shape(&self.message().into(), &At::NOWHERE, &mut Count::default()).map(|_| ()),
        };
        match colours.into_iter().find(|colour| !check::is_colour(colour)) {
            Some(wrong) => Err(Wrong::new("ValueError", format!("a colour must look like #00ff00, not {}", Json::from(wrong.as_str()).repr()))),
            None => Ok(()),
        }
    }
}

macro_rules! shape_from {
    ($($kind:ident)*) => {$(
        impl From<$kind> for Shape {
            fn from(shape: $kind) -> Self {
                Self::$kind(shape)
            }
        }
    )*};
}

shape_from!(Outline Label Line Frame Text);
