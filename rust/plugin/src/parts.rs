//! The parts of a panel that a plugin draws (docs/plugins.md, "UI parts"). Follows `leafpeek/ui_parts.py`.
//!
//! `A` is the plugin's own type for what a button does, usually an enum: `Button::new("Reset", Action::Reset)`. A click comes back with it to
//! `Plugin::act`. In Python a button holds a function; one that changes the plugin that drew it is not possible in Rust.
//!
//! Python checks each part when it is made. Here a part is a plain value whose fields anybody can change, and the kit checks all of them when the plugin
//! has drawn, in the order in which Python makes them: what is inside another part first. The player sees the same words.

mod messages;
mod shapes;
mod values;

use types::ui::check::{self, At, Count, OLD_ROW, Wrong};
use types::{Json, Object};

pub use messages::{Kind, Sends};
pub use shapes::{Follows, Frame, Label, Line, Outline, Shape, Text};
pub use types::ui::Number;
pub use values::{Button, Cell, Item, Value};

/// Sets a field when there is something to say.
fn put(found: &mut Object, name: &str, value: Option<impl Into<Json>>) {
    if let Some(value) = value {
        found.set(name, value);
    }
}

/// Lines of a label and a value, the values right-aligned.
#[derive(Debug, Clone, PartialEq)]
pub struct Pairs<A> {
    pub pairs: Vec<(String, Value<A>)>,
    pub tone: Option<String>,
}

/// One figure with its label; its value's `unit` and `note` show under it.
#[derive(Debug, Clone, PartialEq)]
pub struct Stat<A> {
    pub label: String,
    pub value: Value<A>,
    pub tone: Option<String>,
}

/// A bar: `fraction` from 0 to 1, or None when it is not known.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Progress {
    pub label: String,
    pub fraction: Option<Number>,
    pub text: Option<String>,
    pub tone: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Default)]
pub struct Notice {
    pub text: String,
    /// "info" when it is None.
    pub tone: Option<String>,
}

/// A table's row: one value per column. With `id`, a click on it sends that id and does `action`; `detail` holds parts shown under it when it is clicked
/// (on the web).
#[derive(Debug, Clone, PartialEq)]
pub struct TableRow<A> {
    pub cells: Vec<Value<A>>,
    pub id: Option<String>,
    pub detail: Vec<Part<A>>,
    pub tone: Option<String>,
    pub action: Option<A>,
}

/// Rows under column titles. A paged table (`id`, `total`, `offset`) holds only the page shown; a display asking for another page does `page` with the
/// wanted offset, and the plugin draws that page next. `sort` is the column (from 0) it is sorted by.
#[derive(Debug, Clone, PartialEq)]
pub struct Table<A> {
    pub columns: Vec<String>,
    pub rows: Vec<TableRow<A>>,
    pub title: Option<String>,
    pub sort: Option<i64>,
    pub descending: bool,
    pub empty: Option<String>,
    pub id: Option<String>,
    pub total: Option<i64>,
    pub offset: Option<i64>,
    pub page: Option<A>,
    pub tone: Option<String>,
}

/// A titled group of parts (a card on the web); `folded` starts it closed.
#[derive(Debug, Clone, PartialEq)]
pub struct Section<A> {
    pub title: String,
    pub parts: Vec<Part<A>>,
    pub folded: bool,
    pub tone: Option<String>,
}

/// A chart's series: `points` are time and value; `style` "line" or "dots"; its mark shows in the legend and as each dot.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Series {
    pub name: String,
    pub points: Vec<(Number, Number)>,
    pub style: Option<String>,
    pub tone: Option<String>,
    pub mark: Option<String>,
}

/// A chart's shaded usual range: `points` are time, low and high.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Band {
    pub name: String,
    pub points: Vec<(Number, Number, Number)>,
}

/// A horizontal line across a chart.
#[derive(Debug, Clone, PartialEq)]
pub struct Reference {
    pub name: String,
    pub value: Number,
    pub tone: Option<String>,
}

/// A choice of how far back a chart shows: `seconds`, or None for all of it.
#[derive(Debug, Clone, PartialEq)]
pub struct TimeRange {
    pub text: String,
    pub seconds: Option<Number>,
}

/// Series over time, with an optional band, reference lines and range choices. `clip` is low and high, either None, to keep one far-off point from
/// flattening the rest.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Chart {
    pub series: Vec<Series>,
    pub title: Option<String>,
    pub kind: Option<String>,
    pub unit: Option<String>,
    pub band: Option<Band>,
    pub references: Vec<Reference>,
    pub ranges: Vec<TimeRange>,
    pub range: Option<i64>,
    pub end: Option<Number>,
    pub empty: Option<String>,
    pub clip: Option<(Option<Number>, Option<Number>)>,
    pub tone: Option<String>,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Choice {
    pub id: String,
    pub text: String,
    pub count: Option<Number>,
}

/// Choices, one of them `chosen`. A click on one does `action`, which is told the choice's id (`Given::Choice`).
#[derive(Debug, Clone, PartialEq)]
pub struct Chips<A> {
    pub choices: Vec<Choice>,
    pub chosen: Option<String>,
    pub action: Option<A>,
    pub tone: Option<String>,
}

/// A text box and its button. What the player types reaches `action`, after the button or Enter. The overlay draws none.
#[derive(Debug, Clone, PartialEq)]
pub struct Input<A> {
    pub id: String,
    pub button: String,
    pub action: A,
    pub placeholder: Option<String>,
    pub value: Option<String>,
    pub tone: Option<String>,
}

/// A text or a button in a row.
#[derive(Debug, Clone, PartialEq)]
pub enum Piece<A> {
    Text(String),
    Button(Button<A>),
}

impl<A> From<&str> for Piece<A> {
    fn from(text: &str) -> Self {
        Self::Text(text.to_owned())
    }
}

impl<A> From<String> for Piece<A> {
    fn from(text: String) -> Self {
        Self::Text(text)
    }
}

impl<A> From<Button<A>> for Piece<A> {
    fn from(button: Button<A>) -> Self {
        Self::Button(button)
    }
}

/// A line of the plugin's panel: text and buttons. The host decides where the panel is.
///
/// With a colour, or without colour, tone, mark, `mono` and `wrap`, it is today's row: drawn monospaced, so that columns padded with spaces line up, in
/// its colour. Otherwise it is a `row` part, drawn in the interface font unless `mono`. With `wrap`, a row too long for one line is drawn on as many
/// lines as it needs. A colour beside a tone, a mark or `wrap` is refused.
#[derive(Debug, Clone, PartialEq)]
pub struct Row<A> {
    pub parts: Vec<Piece<A>>,
    pub colour: Option<String>,
    pub tone: Option<String>,
    pub mark: Option<String>,
    pub mono: bool,
    pub wrap: bool,
}

/// A part of a panel.
#[derive(Debug, Clone, PartialEq)]
pub enum Part<A> {
    Row(Row<A>),
    Pairs(Pairs<A>),
    Stat(Stat<A>),
    Progress(Progress),
    Notice(Notice),
    Table(Table<A>),
    Section(Section<A>),
    Chart(Chart),
    Chips(Chips<A>),
    Input(Input<A>),
}

/// For each of these fields a function of its name that sets it: `Row::text("Gone").tone("bad")`.
macro_rules! setters {
    ($kind:ident<A> $($field:ident)*) => {
        impl<A> $kind<A> { setters!(@each $($field)*); }
    };
    ($kind:ident $($field:ident)*) => {
        impl $kind { setters!(@each $($field)*); }
    };
    (@each $($field:ident)*) => {$(
        pub fn $field(mut self, $field: impl Into<String>) -> Self {
            self.$field = Some($field.into());
            self
        }
    )*};
}

setters!(Cell<A> time_form unit note tone mark hint);
setters!(Row<A> colour tone mark);
setters!(Pairs<A> tone);
setters!(Stat<A> tone);
setters!(Table<A> title empty tone);
setters!(TableRow<A> tone);
setters!(Section<A> tone);
setters!(Chips<A> chosen tone);
setters!(Input<A> placeholder value tone);
setters!(Progress text tone);
setters!(Notice tone);
setters!(Series style tone mark);
setters!(Reference tone);
setters!(Chart title kind unit empty tone);
setters!(Outline tone colour);
setters!(Label tone mark colour background);
setters!(Line tone colour);

impl<A> Row<A> {
    pub fn new(parts: Vec<Piece<A>>) -> Self {
        Self { parts, colour: None, tone: None, mark: None, mono: false, wrap: false }
    }

    /// A row of one text.
    pub fn text(text: impl Into<String>) -> Self {
        Self::new(vec![Piece::Text(text.into())])
    }

    pub fn mono(self) -> Self {
        Self { mono: true, ..self }
    }

    pub fn wrap(self) -> Self {
        Self { wrap: true, ..self }
    }

    /// Whether it is a `row` part, and not today's row.
    fn typed(&self) -> bool {
        self.tone.is_some() || self.mark.is_some() || self.wrap || (self.mono && self.colour.is_none())
    }
}

impl<A> Pairs<A> {
    pub fn new(pairs: Vec<(String, Value<A>)>) -> Self {
        Self { pairs, tone: None }
    }
}

impl<A> Stat<A> {
    pub fn new(label: impl Into<String>, value: impl Into<Value<A>>) -> Self {
        Self { label: label.into(), value: value.into(), tone: None }
    }
}

impl Notice {
    pub fn new(text: impl Into<String>) -> Self {
        Self { text: text.into(), tone: None }
    }
}

impl<A> TableRow<A> {
    pub fn new(cells: Vec<Value<A>>) -> Self {
        Self { cells, id: None, detail: Vec::new(), tone: None, action: None }
    }
}

impl<A> Table<A> {
    pub fn new(columns: Vec<String>, rows: Vec<TableRow<A>>) -> Self {
        Self { columns, rows, title: None, sort: None, descending: false, empty: None, id: None, total: None, offset: None, page: None, tone: None }
    }
}

impl<A> Section<A> {
    pub fn new(title: impl Into<String>, parts: Vec<Part<A>>) -> Self {
        Self { title: title.into(), parts, folded: false, tone: None }
    }
}

impl<A> Chips<A> {
    pub fn new(choices: Vec<Choice>) -> Self {
        Self { choices, chosen: None, action: None, tone: None }
    }
}

impl<A> Input<A> {
    pub fn new(id: impl Into<String>, button: impl Into<String>, action: A) -> Self {
        Self { id: id.into(), button: button.into(), action, placeholder: None, value: None, tone: None }
    }
}

macro_rules! part_from {
    ($($kind:ty => $one:ident)*) => {$(
        impl<A> From<$kind> for Part<A> {
            fn from(part: $kind) -> Self {
                Self::$one(part)
            }
        }
    )*};
}

part_from!(Row<A> => Row Pairs<A> => Pairs Stat<A> => Stat Progress => Progress Notice => Notice Table<A> => Table Section<A> => Section Chart => Chart
    Chips<A> => Chips Input<A> => Input);

impl Series {
    pub fn message(&self) -> Json {
        let points: Vec<Json> = self.points.iter().map(|&(time, value)| vec![time, value].into()).collect();
        let mut found = Object::new().with("name", self.name.as_str()).with("points", points);
        put(&mut found, "style", self.style.as_deref());
        put(&mut found, "tone", self.tone.as_deref());
        put(&mut found, "mark", self.mark.as_deref());
        found.into()
    }
}

impl Band {
    pub fn message(&self) -> Json {
        let points: Vec<Json> = self.points.iter().map(|&(time, low, high)| vec![time, low, high].into()).collect();
        Object::new().with("name", self.name.as_str()).with("points", points).into()
    }
}

impl Reference {
    pub fn message(&self) -> Json {
        let mut found = Object::new().with("name", self.name.as_str()).with("value", self.value);
        put(&mut found, "tone", self.tone.as_deref());
        found.into()
    }
}

impl TimeRange {
    pub fn message(&self) -> Json {
        Object::new().with("text", self.text.as_str()).with("seconds", self.seconds).into()
    }
}

impl Choice {
    pub fn message(&self) -> Json {
        let mut found = Object::new().with("id", self.id.as_str()).with("text", self.text.as_str());
        put(&mut found, "count", self.count);
        found.into()
    }
}
