//! Made-up pictures as messages to the Debugger, for its tests. The book `rust/books/debugger-pictures.jsonl.gz` was made with them too.
#![allow(clippy::unwrap_used)]

use types::{Json, Object};

/// Where each window's left end is.
const WINDOWS: [(&str, i64); 4] = [("inventory", 100), ("shop", 500), ("player_shop", 500), ("descriptions", 900)];

/// What one picture shows: each value with its area, and what does not read.
#[derive(Clone, Default)]
pub struct Picture {
    pub values: Object,
    pub areas: Object,
    pub unread: Vec<Json>,
    /// When HP was read, if not as its area says.
    pub hp_read_at: Option<f64>,
}

impl Picture {
    pub fn with(mut self, name: &str, value: &str) -> Self {
        let left = WINDOWS.iter().find(|(window, _)| *window == name).map_or(0, |(_, left)| *left);
        self.values.set(name, Json::parse(value).unwrap());
        self.areas.set(name, area(left, ""));
        self
    }

    pub fn moved(mut self, name: &str, left: i64) -> Self {
        self.areas.set(name, area(left, ""));
        self
    }

    /// HP with its own area. `reason`: why it does not read; the number is then the one read 3 seconds ago.
    pub fn hp(mut self, hp: i64, reason: &str) -> Self {
        self.values.set("hp", hp);
        self.values.set("hp_max", 1000);
        self.areas.set("hp_text", area(0, reason));
        self
    }

    /// A row of the player's shop that something covers, by its number from 1.
    pub fn unread_row(mut self, row: i64) -> Self {
        let top = 256 + 40 * (row - 1);
        let one = format!(r#"{{"reader": "player_shop", "part": "row", "code": "covered", "facts": {{"row": {row}}}, "place": [505, {top}, 199, 36]}}"#);
        self.unread.push(Json::parse(&one).unwrap());
        self
    }

    /// The message of this picture, taken at that time.
    pub fn message(&self, time: f64, look: Option<bool>) -> Json {
        let hp_reads = self.areas.get("hp_text").and_then(|area| area.get("reason")?.text()).is_none_or(str::is_empty);
        let value = |(name, value): (&str, &Json)| {
            let hp = name.starts_with("hp");
            if let Some(read_at) = self.hp_read_at.filter(|_| hp) {
                let read = look != Some(true) && read_at == time;
                return (name.to_owned(), Json::from(Object::new().with("value", value.clone()).with("read_at", read_at).with("visible", read)));
            }
            let read = !hp || hp_reads;
            (name.to_owned(), Json::from(Object::new().with("value", value.clone()).with("read_at", if read { time } else { time - 3.0 }).with("visible", read)))
        };
        let values: Object = self.values.iter().map(value).collect();
        let message = Object::new().with("type", if look.is_some() { "now" } else { "state" }).with("time", time).with("picture_time", time).with("new_picture_time", time);
        let message = message.with("values", values).with("areas", self.areas.clone()).with("scale", 1).with("text_size", 1.0).with("unread", self.unread.clone());
        look.map_or_else(|| message.clone(), |look| message.clone().with("look", look)).into()
    }
}

pub fn area(left: i64, reason: &str) -> Object {
    Object::new().with("x", left).with("y", 100).with("width", 400).with("height", 500).with("reason", reason).with("scale", 1)
}

/// The inventory with these items in its slots; "" is an empty slot, and "?" one that does not read.
pub fn inventory(slots: &[&str]) -> String {
    let slot = |(at, name): (usize, &&str)| {
        let named = if ["", "?"].contains(name) { "null".to_owned() } else { format!("\"{name}\"") };
        format!(r#"{{"name": {named}, "count": 1, "id": null, "empty": {}, "place": [{}, 44, 32, 32], "covered": null, "could_be": []}}"#, name.is_empty(), at * 36)
    };
    let slots: Vec<String> = slots.iter().enumerate().map(slot).collect();
    format!(r#"{{"tab": "use", "slots": [{}], "mesos": 5}}"#, slots.join(", "))
}

/// A player's shop with these rows; "?" is one that something covers. Its scroll bar stands at `position`.
pub fn player_shop(rows: &[&str], position: i64) -> String {
    let row = |(at, name): (usize, &&str)| {
        let top = 156 + 40 * at;
        let read = format!(r#"{{"name": "{name}", "id": null, "category": "Etc", "count": 1, "per_bundle": 1, "price": 100, "sold": false, "place": [5, {top}, 199, 36]}}"#);
        if *name == "?" { "null".to_owned() } else { read }
    };
    let list = |words: Vec<String>| words.join(", ");
    let covered = list(rows.iter().map(|name| if *name == "?" { "true" } else { "null" }.to_owned()).collect());
    let (no, yes) = (list(vec!["false".to_owned(); rows.len()]), list(vec!["true".to_owned(); rows.len()]));
    let (rows, first) = (list(rows.iter().enumerate().map(row).collect()), position == 0);
    format!(
        r#"{{"title": "Wares", "seller": "Somebody", "rows": [{rows}], "first_row_visible": {first}, "last_row_visible": false, "scroll_position": {position},
        "covered": [{covered}], "price_end_covered": [{no}], "text_in_view": [{yes}], "own_open": null, "buy_item": false,
        "seller_unread": null, "seller_letters": [], "seller_info": false}}"#
    )
}

pub fn description(name: &str, left: i64) -> String {
    format!(r#"[{{"name": "{name}", "improved": 0, "gender": null, "id": null, "equipment": null, "place": [{left}, 0, 60, 14], "at_edge": false}}]"#)
}
