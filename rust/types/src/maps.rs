//! Maps, as the minimap's title tells them.

use serde::Serialize;

use crate::record::record;
use crate::{FromJson, Json, Object, ToJson};

/// One map of the game. Follows `leafpeek.tables.maps.Map`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize)]
pub struct Map {
    pub id: i64,
    pub name: String,
    /// The minimap shows the street above the name.
    pub street: String,
    /// OSMS's grouping: "Victoria Island", "Maple Island", "Other", "Event" or "Dev".
    pub region: String,
    pub town: bool,
}

record!(Map { id, name, street, region, town });

/// A title that several maps share: the minimap cannot tell which one it is. Follows `leafpeek.builtin.minimap.MapTitle`.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize)]
pub struct MapTitle {
    pub street: String,
    pub name: String,
    pub ids: Vec<i64>,
    /// Always null, so that whoever asks a map for its ID may ask a title too.
    pub id: (),
}

impl ToJson for MapTitle {
    fn to_json(&self) -> Json {
        Object::new().with("street", self.street.as_str()).with("name", self.name.as_str()).with("ids", self.ids.clone()).with("id", Json::Null).into()
    }
}

impl FromJson for MapTitle {
    fn from_json(json: &Json) -> Option<Self> {
        let text = |name| json.get(name).and_then(String::from_json);
        Some(Self { street: text("street")?, name: text("name")?, ids: Vec::from_json(json.get("ids")?)?, id: () })
    }
}
