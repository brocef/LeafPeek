//! What a row of a player's shop shows, what one picture of the shop shows, and a sale. Follows `Row`, `Sale` and `row_of` in
//! `leafpeek/plugins/market_analyzer/visits.py`.

use types::Json;

use crate::slot_sales::Kind;
use crate::stacks::{priced_as, whole_stack};
use crate::stocking::Page;

/// What a row of a player's shop shows. Rows that show the same are counted, not told apart.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Row {
    pub name: String,
    pub id: Option<i64>,
    /// Empty when not known.
    pub category: String,
    /// For a bundle.
    pub price: i64,
    /// As the row says; of a stack of throwing stars, how many it holds.
    pub per_bundle: i64,
    /// Bundles in stock.
    pub count: i64,
    pub sold: bool,
}

impl Row {
    /// How many the price is for, where one is what can be bought (`stacks`).
    pub fn bundle(&self) -> i64 {
        priced_as(self.id, self.per_bundle)
    }

    /// The price for one.
    pub fn each(&self) -> f64 {
        self.price as f64 / self.bundle() as f64
    }

    /// What stays the same in a row while it is in the shop: its name, its price and how many that is for. A stack of throwing stars that was sold can still
    /// say how many it held, or say 1 or another number.
    pub fn kind(&self) -> Kind {
        (self.name.clone(), self.price, self.bundle())
    }

    /// Whether `kind` of both is the same.
    pub fn same_kind(&self, other: &Self) -> bool {
        self.name == other.name && self.price == other.price && self.bundle() == other.bundle()
    }

    /// Whether both rows show the same: `shows` in Python.
    pub fn shows_as(&self, other: &Self) -> bool {
        self.name == other.name && (self.price, self.per_bundle, self.count, self.sold) == (other.price, other.per_bundle, other.count, other.sold)
    }

    /// What is left of it, to be compared: a sold one has the least.
    pub fn left(&self) -> (bool, i64) {
        (!self.sold, self.count)
    }

    /// How many a row for sale has in stock. A whole stack is one, whatever number stands on its picture.
    pub fn items(&self) -> i64 {
        if self.whole_stack() { 1 } else { self.count * self.per_bundle }
    }

    pub fn whole_stack(&self) -> bool {
        whole_stack(self.id)
    }

    /// A row of a `player_shop` value, or None when it is unreadable (null), lacks a field or says something that no row can. Follows `row_of`.
    pub fn of(json: &Json) -> Option<Self> {
        let whole = |name: &str| json.get(name)?.whole();
        let row = Self {
            name: json.get("name")?.text()?.to_owned(),
            id: whole("id"),
            category: json.get("category").and_then(Json::text).unwrap_or_default().to_owned(),
            price: whole("price")?,
            per_bundle: whole("per_bundle")?,
            count: whole("count")?,
            sold: json.get("sold").and_then(Json::truth).unwrap_or(false),
        };
        (row.per_bundle > 0 && row.price > 0 && row.count >= 0).then_some(row)
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct Sale {
    pub name: String,
    pub id: Option<i64>,
    pub category: String,
    pub each: f64,
    pub items: i64,
    /// When it was seen; None: since the visit before, so the sale has the time at which its own visit began.
    pub time: Option<f64>,
}

/// What the own shop's button "Open Store" says in a picture.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum Button {
    /// The value comes from a LeafPeek that does not know the button, as in an old recording.
    #[default]
    NotAsked,
    Unread,
    Open,
    /// The shop is still being stocked, when nobody can buy.
    Stocking,
}

/// One picture of a player's shop, as far as the visits ask for it.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Look {
    /// None when it does not read; an empty text is none either.
    pub seller: Option<String>,
    pub title: Option<String>,
    /// The visible rows, None for one that does not read.
    pub rows: Vec<Option<Row>>,
    pub first_row_visible: Option<bool>,
    pub last_row_visible: Option<bool>,
    pub scroll_position: Option<i64>,
    pub button: Button,
    /// The button "BUY ITEM" is seen, which only another player's shop has.
    pub buy_item: bool,
}

impl Look {
    /// What a `player_shop` value says. A field can be missing, as in a value of an older LeafPeek.
    pub fn of(value: &Json) -> Self {
        let text = |name: &str| value.get(name).and_then(Json::text).map(str::to_owned);
        let truth = |name: &str| value.get(name).and_then(Json::truth);
        Self {
            seller: text("seller"),
            title: text("title"),
            rows: value.get("rows").and_then(Json::list).unwrap_or_default().iter().map(Row::of).collect(),
            first_row_visible: truth("first_row_visible"),
            last_row_visible: truth("last_row_visible"),
            scroll_position: value.get("scroll_position").and_then(Json::whole),
            button: match value.get("own_open") {
                None => Button::NotAsked,
                Some(open) => match open.truth() {
                    None => Button::Unread,
                    Some(true) => Button::Open,
                    Some(false) => Button::Stocking,
                },
            },
            buy_item: truth("buy_item") == Some(true),
        }
    }

    pub fn page(&self) -> Option<Page> {
        Page::of(self.first_row_visible, self.last_row_visible, self.scroll_position)
    }

    /// The rows that read. Follows `rows_of`.
    pub fn read(&self) -> impl Iterator<Item = &Row> {
        self.rows.iter().flatten()
    }
}
