//! Buttons and the values that stand in tables, pairs and figures.

use types::ui::check::{self, At, Count, Wrong};
use types::{Json, Object};

use super::put;

/// What a button does, and the id by which a click names it.
#[derive(Debug, Clone, PartialEq)]
pub struct Button<A> {
    pub text: String,
    pub action: A,
    /// What the click sends; the text when it is None.
    pub id: Option<String>,
}

impl<A> Button<A> {
    pub fn new(text: impl Into<String>, action: A) -> Self {
        Self { text: text.into(), action, id: None }
    }

    pub fn id(mut self, id: impl Into<String>) -> Self {
        self.id = Some(id.into());
        self
    }

    pub fn key(&self) -> &str {
        self.id.as_deref().unwrap_or(&self.text)
    }
}

/// A number as the plugin has it: a whole one is written without a fraction, as Python's `int`, and any other with one, as `float`.
#[derive(Debug, Clone, Copy)]
pub enum Number {
    Whole(i64),
    Fraction(f64),
}

impl Number {
    pub fn value(self) -> f64 {
        match self {
            Self::Whole(number) => number as f64,
            Self::Fraction(number) => number,
        }
    }
}

/// 1 and 1.0 are equal, as in Python.
impl PartialEq for Number {
    fn eq(&self, other: &Self) -> bool {
        match (self, other) {
            (Self::Whole(one), Self::Whole(other)) => one == other,
            _ => self.value() == other.value(),
        }
    }
}

impl From<i64> for Number {
    fn from(number: i64) -> Self {
        Self::Whole(number)
    }
}

impl From<f64> for Number {
    fn from(number: f64) -> Self {
        Self::Fraction(number)
    }
}

impl From<Number> for Json {
    fn from(number: Number) -> Self {
        match number {
            Number::Whole(number) => number.into(),
            Number::Fraction(number) => number.into(),
        }
    }
}

/// The item whose icon a table's cell shows: the game's ID, or an item's exact name.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Item {
    Id(i64),
    Name(String),
}

impl From<i64> for Item {
    fn from(id: i64) -> Self {
        Self::Id(id)
    }
}

impl From<&str> for Item {
    fn from(name: &str) -> Self {
        Self::Name(name.to_owned())
    }
}

impl From<Item> for Json {
    fn from(item: Item) -> Self {
        match item {
            Item::Id(id) => id.into(),
            Item::Name(name) => name.into(),
        }
    }
}

/// A value with more than text or a number (docs/plugins.md, "Values"). At most one of text, number, price, price_range, time and button; at least one of
/// them or spark. `item` shows the item's icon beside the text or button, in a table's cell only. Follows `leafpeek.ui_parts.Cell`.
#[derive(Debug, Clone, PartialEq)]
pub struct Cell<A> {
    pub text: Option<String>,
    pub number: Option<Number>,
    pub decimals: Option<i64>,
    pub price: Option<Number>,
    pub approx: bool,
    pub price_range: Option<(Number, Number)>,
    pub time: Option<Number>,
    pub time_form: Option<String>,
    pub button: Option<Button<A>>,
    pub spark: Option<Vec<Number>>,
    pub unit: Option<String>,
    pub note: Option<String>,
    pub tone: Option<String>,
    pub strength: Option<i64>,
    pub mark: Option<String>,
    pub chip: bool,
    pub hint: Option<String>,
    pub item: Option<Item>,
}

/// Nothing in it, to set some fields by name: `Cell { price: Some(5.into()), approx: true, ..Cell::default() }`.
impl<A> Default for Cell<A> {
    fn default() -> Self {
        Self {
            text: None,
            number: None,
            decimals: None,
            price: None,
            approx: false,
            price_range: None,
            time: None,
            time_form: None,
            button: None,
            spark: None,
            unit: None,
            note: None,
            tone: None,
            strength: None,
            mark: None,
            chip: false,
            hint: None,
            item: None,
        }
    }
}

impl<A> Cell<A> {
    pub fn text(text: impl Into<String>) -> Self {
        Self { text: Some(text.into()), ..Self::default() }
    }

    pub fn number(number: impl Into<Number>) -> Self {
        Self { number: Some(number.into()), ..Self::default() }
    }

    pub fn price(price: impl Into<Number>) -> Self {
        Self { price: Some(price.into()), ..Self::default() }
    }

    pub fn time(time: impl Into<Number>) -> Self {
        Self { time: Some(time.into()), ..Self::default() }
    }

    pub fn button(button: Button<A>) -> Self {
        Self { button: Some(button), ..Self::default() }
    }

    pub fn strength(self, strength: i64) -> Self {
        Self { strength: Some(strength), ..self }
    }

    pub fn item(self, item: impl Into<Item>) -> Self {
        Self { item: Some(item.into()), ..self }
    }

    pub fn chip(self) -> Self {
        Self { chip: true, ..self }
    }

    pub fn approx(self) -> Self {
        Self { approx: true, ..self }
    }

    /// The value as the protocol sends it.
    pub fn message(&self) -> Object {
        let mut found = Object::new();
        put(&mut found, "text", self.text.as_deref());
        put(&mut found, "number", self.number);
        put(&mut found, "decimals", self.decimals);
        put(&mut found, "price", self.price);
        put(&mut found, "approx", self.approx.then_some(true));
        put(&mut found, "price_range", self.price_range.map(|(low, high)| vec![low, high]));
        put(&mut found, "time", self.time);
        put(&mut found, "time_form", self.time_form.as_deref());
        put(&mut found, "button", self.button.as_ref().map(|button| Object::new().with("text", button.text.as_str()).with("id", button.key())));
        put(&mut found, "spark", self.spark.clone());
        put(&mut found, "unit", self.unit.as_deref());
        put(&mut found, "note", self.note.as_deref());
        put(&mut found, "tone", self.tone.as_deref());
        put(&mut found, "strength", self.strength);
        put(&mut found, "mark", self.mark.as_deref());
        put(&mut found, "chip", self.chip.then_some(true));
        put(&mut found, "hint", self.hint.as_deref());
        put(&mut found, "item", self.item.clone());
        found
    }
}

/// A table's cell, a pair's right side or a stat's figure.
#[derive(Debug, Clone, PartialEq)]
pub enum Value<A> {
    Text(String),
    Number(Number),
    Cell(Box<Cell<A>>),
}

impl<A> From<&str> for Value<A> {
    fn from(text: &str) -> Self {
        Self::Text(text.to_owned())
    }
}

impl<A> From<String> for Value<A> {
    fn from(text: String) -> Self {
        Self::Text(text)
    }
}

impl<A> From<i64> for Value<A> {
    fn from(number: i64) -> Self {
        Self::Number(number.into())
    }
}

impl<A> From<f64> for Value<A> {
    fn from(number: f64) -> Self {
        Self::Number(number.into())
    }
}

impl<A> From<Cell<A>> for Value<A> {
    fn from(cell: Cell<A>) -> Self {
        Self::Cell(Box::new(cell))
    }
}

impl<A> Value<A> {
    /// Follows `value_message`.
    pub fn message(&self) -> Json {
        match self {
            Self::Text(text) => text.as_str().into(),
            Self::Number(number) => Object::new().with("number", *number).into(),
            Self::Cell(cell) => cell.message().into(),
        }
    }

    /// Python checks a cell by itself when it is made. Where it goes is not known then, so it may name an item.
    pub(super) fn check(&self) -> Result<(), Wrong> {
        if let Self::Cell(cell) = self { check::check_value(&cell.message().into(), &At::NOWHERE, &mut Count::default(), true) } else { Ok(()) }
    }

    pub(super) fn button(&self) -> Option<&Button<A>> {
        if let Self::Cell(cell) = self { cell.button.as_ref() } else { None }
    }
}
