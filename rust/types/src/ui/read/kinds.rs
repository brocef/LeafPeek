//! What a display draws, with every field filled in, and its JSON as Python's dictionaries are, field by field.

use crate::ui::Number;
use crate::{Json, Object, ToJson};

/// A struct with its fields in Python's order, and its JSON.
macro_rules! shown {
    ($($(#[$about:meta])* $kind:ident { $($(#[$of_field:meta])* $field:ident: $of:ty),* $(,)? })*) => {$(
        $(#[$about])*
        #[derive(Debug, Clone, PartialEq)]
        pub struct $kind { $($(#[$of_field])* pub $field: $of),* }

        impl ToJson for $kind {
            fn to_json(&self) -> Json {
                Object::new()$(.with(stringify!($field), self.$field.to_json()))*.into()
            }
        }
    )*};
}

shown! {
    /// A button in a table's cell, a pair or a figure.
    ShownButton { text: String, id: String }

    /// A line of label and value.
    Pair { label: String, value: Shown }

    TableRow { cells: Vec<Shown>, id: Option<String>, detail: Vec<Part>, tone: &'static str }

    /// Which column, from 0, a table is sorted by.
    Sort { column: i64, descending: bool }

    Table {
        title: Option<String>,
        columns: Vec<String>,
        rows: Vec<TableRow>,
        sort: Option<Sort>,
        empty: Option<String>,
        /// `id`, `total` and `offset` are all there for a paged table, and none of them for any other.
        id: Option<String>,
        total: Option<i64>,
        offset: Option<i64>,
    }

    Series { name: String, points: Vec<(Number, Number)>, style: &'static str, tone: &'static str, mark: &'static str }

    /// Points of time, low and high.
    Band { name: String, points: Vec<(Number, Number, Number)> }

    Reference { name: String, value: Number, tone: &'static str }

    TimeRange { text: String, seconds: Option<Number> }

    /// At least one of the two is there.
    Clip { low: Option<Number>, high: Option<Number> }

    Chart {
        title: Option<String>,
        kind: &'static str,
        unit: Option<String>,
        series: Vec<Series>,
        band: Option<Band>,
        references: Vec<Reference>,
        ranges: Vec<TimeRange>,
        range: i64,
        end: Option<Number>,
        empty: Option<String>,
        clip: Option<Clip>,
    }

    Choice { id: String, text: String, count: Option<Number> }

    /// What a display draws of one plugin.
    Read {
        panel: Vec<Part>,
        /// The parts for web pages alone. None when the plugin sends none, or the host is an older one: a page then draws `panel`.
        web_panel: Option<Vec<Part>>,
        /// The parts of the plugin's own card on a web page's Overview, None in the same way.
        overview: Option<Vec<Part>>,
        shapes: Vec<Shape>,
    }
}

/// A value. At most one of text, number, price, price_range, time and button is there; when none is, there is a spark.
#[derive(Debug, Clone, PartialEq)]
pub struct Shown {
    pub text: Option<String>,
    pub number: Option<Number>,
    pub decimals: i64,
    pub price: Option<Number>,
    pub approx: bool,
    pub price_range: Option<(Number, Number)>,
    pub time: Option<Number>,
    pub time_form: &'static str,
    pub button: Option<ShownButton>,
    pub spark: Option<Vec<Number>>,
    pub unit: Option<String>,
    pub note: Option<String>,
    pub tone: &'static str,
    pub strength: i64,
    pub mark: &'static str,
    pub chip: bool,
    pub hint: Option<String>,
    /// The ID whose icon stands beside the text or the button.
    pub item: Option<i64>,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Piece {
    Button { button: String, id: String },
    Text(String),
}

#[derive(Debug, Clone, PartialEq)]
pub struct Part {
    pub tone: &'static str,
    pub kind: PartKind,
}

#[derive(Debug, Clone, PartialEq)]
pub enum PartKind {
    Row { pieces: Vec<Piece>, mono: bool, mark: &'static str, colour: Option<String>, wrap: bool },
    Pairs(Vec<Pair>),
    Stat { label: String, value: Shown },
    Progress { label: String, fraction: Option<Number>, text: Option<String> },
    Notice { text: String },
    Table(Table),
    Section { title: String, parts: Vec<Part>, folded: bool },
    Chart(Chart),
    Chips { choices: Vec<Choice>, chosen: Option<String> },
    Input { id: String, button: String, placeholder: Option<String>, value: Option<String> },
}

/// A shape on the game's picture, in its pixels.
#[derive(Debug, Clone, PartialEq)]
pub struct Shape {
    pub tone: &'static str,
    pub colour: Option<String>,
    pub kind: ShapeKind,
}

#[derive(Debug, Clone, PartialEq)]
pub enum ShapeKind {
    Outline { x: Number, y: Number, width: Number, height: Number, thickness: Number },
    Label { x: Number, y: Number, text: String, strength: i64, mark: &'static str, style: &'static str, size: Number, anchor: &'static str, background: Option<String> },
    Line { x1: Number, y1: Number, x2: Number, y2: Number, thickness: Number },
}

/// A group of drawings that the player can hide and show.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Group {
    pub name: String,
    pub description: String,
    /// Whether it is shown at first.
    pub shown: bool,
}

impl ToJson for Number {
    fn to_json(&self) -> Json {
        (*self).into()
    }
}

/// These fields after those that are there.
fn joined(start: Object, rest: &Json) -> Object {
    rest.object().into_iter().flat_map(Object::iter).fold(start, |found, (name, value)| found.with(name, value.clone()))
}

impl ToJson for Shown {
    fn to_json(&self) -> Json {
        let mut found = Object::new()
            .with("text", self.text.to_json())
            .with("number", self.number.to_json())
            .with("decimals", self.decimals)
            .with("price", self.price.to_json())
            .with("approx", self.approx)
            .with("price_range", self.price_range.to_json())
            .with("time", self.time.to_json())
            .with("time_form", self.time_form)
            .with("button", self.button.to_json())
            .with("spark", self.spark.to_json())
            .with("unit", self.unit.to_json())
            .with("note", self.note.to_json())
            .with("tone", self.tone)
            .with("strength", self.strength)
            .with("mark", self.mark)
            .with("chip", self.chip)
            .with("hint", self.hint.to_json());
        if let Some(item) = self.item {
            found.set("item", item);
        }
        found.into()
    }
}

impl ToJson for Piece {
    fn to_json(&self) -> Json {
        match self {
            Self::Button { button, id } => Object::new().with("button", button.as_str()).with("id", id.as_str()),
            Self::Text(text) => Object::new().with("text", text.as_str()),
        }
        .into()
    }
}

impl ToJson for Part {
    fn to_json(&self) -> Json {
        let of = |kind: &str| Object::new().with("type", kind).with("tone", self.tone);
        match &self.kind {
            PartKind::Row { pieces, mono, mark, colour, wrap } => {
                let mut found = of("row").with("pieces", pieces.to_json()).with("mono", *mono).with("mark", *mark).with("colour", colour.to_json());
                if *wrap {
                    found.set("wrap", true); // given only when asked for, as in Python
                }
                found
            }
            PartKind::Pairs(pairs) => of("pairs").with("pairs", pairs.to_json()),
            PartKind::Stat { label, value } => of("stat").with("label", label.as_str()).with("value", value.to_json()),
            PartKind::Progress { label, fraction, text } => of("progress").with("label", label.as_str()).with("fraction", fraction.to_json()).with("text", text.to_json()),
            PartKind::Notice { text } => of("notice").with("text", text.as_str()),
            PartKind::Table(table) => joined(of("table"), &table.to_json()),
            PartKind::Section { title, parts, folded } => of("section").with("title", title.as_str()).with("parts", parts.to_json()).with("folded", *folded),
            PartKind::Chart(chart) => joined(of("chart"), &chart.to_json()),
            PartKind::Chips { choices, chosen } => of("chips").with("choices", choices.to_json()).with("chosen", chosen.to_json()),
            PartKind::Input { id, button, placeholder, value } => {
                of("input").with("id", id.as_str()).with("button", button.as_str()).with("placeholder", placeholder.to_json()).with("value", value.to_json())
            }
        }
        .into()
    }
}

impl ToJson for Shape {
    fn to_json(&self) -> Json {
        let placed = |kind: &str, places: &[(&str, Number)]| {
            let found = places.iter().fold(Object::new().with("shape", kind), |found, (name, place)| found.with(*name, *place));
            found.with("tone", self.tone).with("colour", self.colour.to_json())
        };
        match &self.kind {
            ShapeKind::Outline { x, y, width, height, thickness } => {
                placed("outline", &[("x", *x), ("y", *y), ("width", *width), ("height", *height)]).with("thickness", *thickness)
            }
            ShapeKind::Line { x1, y1, x2, y2, thickness } => placed("line", &[("x1", *x1), ("y1", *y1), ("x2", *x2), ("y2", *y2)]).with("thickness", *thickness),
            ShapeKind::Label { x, y, text, strength, mark, style, size, anchor, background } => placed("label", &[("x", *x), ("y", *y)])
                .with("text", text.as_str())
                .with("strength", *strength)
                .with("mark", *mark)
                .with("style", *style)
                .with("size", *size)
                .with("anchor", *anchor)
                .with("background", background.to_json()),
        }
        .into()
    }
}
