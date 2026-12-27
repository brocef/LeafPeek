//! A plugin's drawing as the view holds it. Follows `Drawing`.

use std::collections::BTreeSet;

use serde_json::Value as Json;

use crate::settings::Group;

/// Checked JSON; nothing in it that was not checked. Shared with every view.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Drawing {
    pub shapes: Vec<Json>,
    pub panel: Vec<Json>,
    pub web_panel: Option<Vec<Json>>,
    pub data: Json,
    /// The item numbers that its tables name.
    pub items: BTreeSet<i64>,
    pub overview: Option<Vec<Json>>,
}

impl Drawing {
    /// The drawing in a plugin's `draw` message, or why it could not be drawn.
    pub fn of(message: &Json, groups: &[Group]) -> Result<Self, String> {
        todo!()
    }
    /// As the view holds it.
    pub fn to_json(&self) -> Json {
        todo!()
    }
}
