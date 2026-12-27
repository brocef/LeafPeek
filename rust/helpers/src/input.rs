//! What the helpers for plugins take in. **For now:** these types stand here until `types` has them (`types::protocol::State` and the typed values).

use serde_json::Value as Json;

/// The places of a player's shop that are in sight at once. As `ROWS` in `leafpeek/builtin/player_shop.py`.
pub const SHOP_ROWS: usize = 6;
/// Where the bar's thumb stands at the bottom of its track. As `SCROLL_END` there.
pub const SCROLL_END: i64 = 186;
/// The first row of the shop's list in its window: x, y, width and height. As `ROW_PLACE` there.
pub const ROW_PLACE: (f64, f64, f64, f64) = (5.0, 156.0, 199.0, 36.0);
/// How far apart the rows begin. As `PITCH` there.
pub const PITCH: f64 = 40.0;

/// A row of a player's shop. Two are equal only when they also stand in the same place.
#[derive(Debug, Clone, PartialEq)]
pub struct ShopRow {
    /// Whole, even when the game shortens it.
    pub name: String,
    /// None when several items have the name.
    pub id: Option<i64>,
    pub category: Option<String>,
    /// Bundles in stock; 0 when sold.
    pub count: i64,
    pub per_bundle: i64,
    /// For a bundle.
    pub price: i64,
    pub sold: bool,
    pub place: Option<(i64, i64, i64, i64)>,
}

/// What the helpers ask of an open player's shop.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct PlayerShop {
    pub title: Option<String>,
    pub seller: Option<String>,
    pub rows: Vec<Option<ShopRow>>,
    pub first_row_visible: Option<bool>,
    pub last_row_visible: Option<bool>,
    pub scroll_position: Option<i64>,
    pub covered: Vec<Option<bool>>,
    pub text_in_view: Vec<bool>,
}

fn text(from: &Json, name: &str) -> Option<String> {
    Some(from.get(name)?.as_str()?.to_owned())
}

fn list<T>(from: &Json, name: &str, read: impl Fn(&Json) -> T) -> Vec<T> {
    from.get(name).and_then(Json::as_array).map(|all| all.iter().map(read).collect()).unwrap_or_default()
}

fn row(from: &Json) -> Option<ShopRow> {
    from.as_object()?;
    let whole = |name| from.get(name).and_then(Json::as_i64);
    let place = || if let [x, y, width, height] = list(from, "place", Json::as_i64)[..] { Some((x?, y?, width?, height?)) } else { None };
    Some(ShopRow {
        name: text(from, "name").unwrap_or_default(),
        id: whole("id"),
        category: text(from, "category"),
        count: whole("count").unwrap_or_default(),
        per_bundle: whole("per_bundle").unwrap_or_default(),
        price: whole("price").unwrap_or_default(),
        sold: from.get("sold").and_then(Json::as_bool).unwrap_or_default(),
        place: place(),
    })
}

impl PlayerShop {
    /// From the value as a plugin gets it. What is missing, as from an older host, is not known.
    pub fn from_json(value: &Json) -> Option<Self> {
        value.as_object()?;
        Some(Self {
            title: text(value, "title"),
            seller: text(value, "seller"),
            rows: list(value, "rows", row),
            first_row_visible: value.get("first_row_visible").and_then(Json::as_bool),
            last_row_visible: value.get("last_row_visible").and_then(Json::as_bool),
            scroll_position: value.get("scroll_position").and_then(Json::as_i64),
            covered: list(value, "covered", Json::as_bool),
            text_in_view: list(value, "text_in_view", |plain| plain.as_bool().unwrap_or_default()),
        })
    }
}

/// A value of the game as a plugin gets it. Follows `leafpeek.plugin.Value`.
#[derive(Debug, Clone, PartialEq)]
pub struct Current {
    pub value: Json,
    pub read_at: f64,
    pub visible: bool,
}

/// Where a value is read in the game's picture, and why it cannot be read now, if so. Follows `leafpeek.plugin.Area`.
#[derive(Debug, Clone, PartialEq)]
pub struct Area {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    pub reason: String,
    pub scale: f64,
}

/// An event as a plugin gets it. Follows `leafpeek.plugin.Event`.
#[derive(Debug, Clone, PartialEq)]
pub struct Event {
    pub kind: String,
    pub time: f64,
    pub data: Json,
}

/// What a plugin is given to draw. Follows `leafpeek.plugin.State`. The values are in the order in which they came.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct State {
    pub time: f64,
    pub values: Vec<(String, Current)>,
    pub areas: Vec<(String, Area)>,
    pub picture_time: Option<f64>,
    pub new_picture_time: Option<f64>,
}

impl State {
    pub fn value(&self, name: &str) -> Option<&Current> {
        self.values.iter().find(|(its, _)| its == name).map(|(_, value)| value)
    }

    pub fn area(&self, name: &str) -> Option<&Area> {
        self.areas.iter().find(|(its, _)| its == name).map(|(_, area)| area)
    }

    /// When this value was last read in a new look at the game. Follows `State.looked_at`.
    pub fn looked_at(&self, name: &str) -> Option<f64> {
        let read_at = self.value(name)?.read_at;
        Some(self.new_picture_time.map_or(read_at, |new| if new < read_at { new } else { read_at }))
    }

    /// The player's shop that is in sight, if one is.
    pub(crate) fn player_shop(&self) -> Option<PlayerShop> {
        let shop = self.value("player_shop").filter(|shop| shop.visible)?;
        PlayerShop::from_json(&shop.value)
    }
}
