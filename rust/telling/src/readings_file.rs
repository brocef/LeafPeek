//! What a report's `readings.json` holds: everything LeafPeek read from the picture saved beside it (docs/recordings.md, "Reports"). Follows
//! `leafpeek/host/readings_file.py`.
//!
//! Other players' words are left out as text (design section 14.5): the picture beside the file shows them, but a picture is never committed whole,
//! while text is easy to paste by mistake.

use types::{Json, Object, ReadArea};

const FORMAT: i64 = 1;
/// The values' fields that hold other players' words. Any new reader of another player's text adds its fields here; the player's own name, gains and
/// items are kept, since reading them is what a report is about.
const WITHHELD: [(&str, &[&str]); 2] = [("player_shop", &["title", "seller", "seller_letters"]), ("character_info", &["seller"])];
/// The reason of a value that nobody needed, so that it was not read.
const NOT_NEEDED: &str = "not_needed";
/// Why the Market Analyzer made no check of a hover, or that it did.
pub const REASONS: [&str; 24] = [
    "kept",
    "checked",
    "checked_earlier",
    "row_covered",
    "page_unknown",
    "row_unsure",
    "hold_the_end",
    "row_above",
    "window_over",
    "row_unreadable",
    "page_unreadable",
    "list_changed",
    "edge",
    "mouse_moved",
    "stats_unread",
    "stats_unfit",
    "name_covered",
    "no_name",
    "too_small",
    "one_picture",
    "no_row_can_be_it",
    "row_never_seen",
    "needs_no_check",
    "row_has_its_check",
];
/// Rows of a player's shop in sight.
const ROWS: i64 = 6;

/// The newest picture that was read, with everything read from it. Follows `KeptPicture` in `leafpeek/engine/loop.py`. Values are as the view has them,
/// and everything keeps its order.
#[derive(Debug, Clone, Default)]
pub struct Kept<'a> {
    /// When the picture was taken.
    pub time: f64,
    pub width: i64,
    pub height: i64,
    pub font_set: &'a str,
    pub pictures_from: Option<&'a str>,
    /// `exact`, or `browser` for those of a browser's screen sharing.
    pub pictures: &'a str,
    /// What the readers read: name, value and reason.
    pub readings: Vec<(&'a str, Json, &'a str)>,
    /// What learning made of some of them.
    pub completed: Vec<(&'a str, Json)>,
    pub areas: Vec<(&'a str, ReadArea)>,
    pub accepted: Vec<Accepted<'a>>,
}

#[derive(Debug, Clone)]
pub struct Accepted<'a> {
    pub name: &'a str,
    pub value: Json,
    pub read_at: f64,
    pub visible: bool,
}

fn object<const N: usize>(entries: [(&str, Json); N]) -> Json {
    Json::Object(entries.into_iter().map(|(name, value)| (name.to_string(), value)).collect())
}

fn text(text: &str) -> Json {
    Json::Text(text.to_string())
}

/// `round(number, 2)`
fn hundredths(number: f64) -> Json {
    Json::Fraction(format!("{number:.2}").parse().unwrap_or(number))
}

/// The contents of `readings.json`, its fields in the order that docs/recordings.md gives. `created`: the local time (`logs::Moment::iso`). `plugins`: what
/// LeafPeek's own plugins say for a report, of which `said` takes little.
pub fn readings_file(kept: &Kept, about: &str, readers: &[&str], created: &str, version: &str, plugins: &[(&str, Json)]) -> Json {
    let named = |entries: Vec<(&str, Json)>| Json::Object(entries.into_iter().map(|(name, value)| (name.to_string(), value)).collect());
    let area = |area: &ReadArea| {
        let numbers = [("x", area.x), ("y", area.y), ("width", area.width), ("height", area.height)].map(|(name, number)| (name.to_string(), Json::Whole(number)));
        let others = [("reason".to_string(), text(area.reason)), ("scale".to_string(), Json::Whole(area.scale))];
        Json::Object(numbers.into_iter().chain(others).collect())
    };
    let accepted = |one: &Accepted| object([("value", withhold(one.name, &one.value)), ("seconds_old", hundredths(kept.time - one.read_at)), ("visible", Json::Bool(one.visible))]);
    object([
        ("format", Json::Whole(FORMAT)),
        ("about", text(about)),
        ("readers", Json::List(readers.iter().map(|reader| text(reader)).collect())),
        ("created", text(created)),
        ("leafpeek", text(version)),
        ("font_set", text(kept.font_set)),
        ("pictures_from", kept.pictures_from.map_or(Json::Null, text)),
        ("pictures", text(kept.pictures)),
        ("picture", object([("width", Json::Whole(kept.width)), ("height", Json::Whole(kept.height))])),
        ("values", named(kept.readings.iter().map(|(name, value, reason)| (*name, object([("value", withhold(name, value)), ("reason", text(reason))]))).collect())),
        ("completed", named(kept.completed.iter().map(|(name, value)| (*name, object([("value", withhold(name, value))]))).collect())),
        ("areas", named(kept.areas.iter().map(|(name, one)| (*name, area(one))).collect())),
        ("accepted", named(kept.accepted.iter().map(|one| (one.name, accepted(one))).collect())),
        ("withheld", Json::List(WITHHELD.iter().flat_map(|(name, fields)| fields.iter().map(move |field| Json::Text(format!("{name}.{field}")))).collect())),
        ("plugins", named(plugins.iter().map(|(name, one)| (*name, said(one, kept.time))).collect())),
    ])
}

/// The value, with "withheld" in each field of another player's words for which something was read.
fn withhold(name: &str, value: &Json) -> Json {
    let fields = WITHHELD.iter().find(|(known, _)| *known == name).map(|(_, fields)| *fields);
    let (Some(fields), Json::Object(object)) = (fields, value) else { return value.clone() };
    let mut object = object.clone();
    for field in fields {
        if object.get(field).is_some_and(|value| *value != Json::Null && value.list().is_none_or(|all| !all.is_empty())) {
            object.set(*field, text("withheld"));
        }
    }
    Json::Object(object)
}

/// Of what a plugin says only the fields below, each only where its value is of the kind given there: no text that a plugin made gets through, so no
/// other player's name can. `at`, when it saw what it speaks of, becomes `seconds_old`: below 0 for a newer picture.
fn said(said: &Json, taken: f64) -> Json {
    let mut found = Object::new();
    if let Some(at) = said.get("at").and_then(Json::number).filter(|at| at.abs() < 1e12) {
        found.set("seconds_old", hundredths(taken - at));
    }
    for (field, fits) in SAID {
        if let Some(value) = said.get(field).filter(|value| fits(value)) {
            found.set(field, value.clone());
        }
    }
    Json::Object(found)
}

type Fits = fn(&Json) -> bool;

/// What a report takes from a plugin, and what each value must be.
const SAID: [(&str, Fits); 7] = [
    ("reason", |value| value.text().is_some_and(|value| REASONS.contains(&value))),
    ("stats_read", |value| matches!(value, Json::Bool(_))),
    ("mouse", |value| matches!(value.text(), Some("hand" | "box" | "edge"))),
    ("page", is_page),
    ("rows_in_question", are_rows),
    ("rows_not_read", are_rows),
    ("rows_with_text_in_view", are_rows),
];

fn is_page(value: &Json) -> bool {
    let number = |text: &str| (1..=3).contains(&text.len()) && text.bytes().all(|digit| digit.is_ascii_digit());
    *value == Json::Null || value.text().is_some_and(|text| matches!(text, "top" | "bottom") || number(text))
}

fn are_rows(value: &Json) -> bool {
    value.list().is_some_and(|rows| rows.len() as i64 <= ROWS && rows.iter().all(|row| matches!(row, Json::Whole(1..=ROWS))))
}

/// How many values of a `readings.json` were read, and how many were not. Those that nobody needed count as neither.
pub fn counted(dump: &Json) -> (usize, usize) {
    let values = dump.get("values").and_then(Json::object);
    let needed = values.iter().flat_map(|values| values.iter()).filter(|(_, entry)| entry.get("reason").and_then(Json::text) != Some(NOT_NEEDED));
    let (read, unread): (Vec<_>, Vec<_>) = needed.partition(|(_, entry)| entry.get("value").is_some_and(|value| *value != Json::Null));
    (read.len(), unread.len())
}
