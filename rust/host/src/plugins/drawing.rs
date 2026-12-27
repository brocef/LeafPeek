//! A plugin's drawing as the view holds it. Follows `Drawing`.

use std::collections::BTreeSet;

use types::Json;

use crate::settings::Group;

/// What a plugin tells: a reader, a part and a code, for all parts with it; or these with the facts of one part.
pub type Told = (String, String, String, Option<Vec<(String, Json)>>);

/// Checked JSON; nothing in it that was not checked. Shared with every view.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Drawing {
    pub shapes: Vec<Json>,
    pub panel: Vec<Json>,
    pub web_panel: Option<Vec<Json>>,
    pub data: Json,
    /// By the number of a part of the panel, what does not read and is told there: what `types::ui::check::check_explains` gives.
    pub explains: std::collections::BTreeMap<usize, Vec<Told>>,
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
