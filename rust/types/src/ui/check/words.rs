//! The words and limits that the host's check and the displays' reader share.

/// The largest whole number that JavaScript and a 64-bit fraction both hold exactly.
pub const BIGGEST: i64 = (1 << 53) - 1;
/// Pixels from 0, for shapes' places and sizes only.
pub const FARTHEST: i64 = 20_000;
/// A value's `time`: the first moment of the year 1 and the last second of the year 9999, in seconds since 1970 (UTC).
pub const EARLIEST_TIME: i64 = -62_135_596_800;
pub const LATEST_TIME: i64 = 253_402_300_799;
/// The tones of LeafPeek's look (`leafpeek.look.TONES`).
pub const TONES: [&str; 7] = ["good", "bad", "warning", "unknown", "remembered", "info", "neutral"];
/// Those that have a strength.
pub const WITH_STRENGTH: [&str; 2] = ["good", "bad"];
pub const MARKS: [&str; 4] = ["auto", "down", "up", "none"];
pub const TIME_FORMS: [&str; 2] = ["clock", "age"];
pub const SERIES_STYLES: [&str; 2] = ["line", "dots"];
pub const LABEL_STYLES: [&str; 2] = ["plain", "chip"];
pub const ANCHORS: [&str; 4] = ["top-left", "top-right", "bottom-left", "bottom-right"];
pub const CHART_KINDS: [&str; 2] = ["price", "number"];
pub const MOST_COLUMNS: usize = 12;
/// Levels of parts: a section's parts are the second, their sections' parts the third.
pub const DEEPEST: usize = 3;
pub const MOST_SPARK: usize = 200;
pub const FEWEST_SPARK: usize = 2;
/// Letters as Unicode counts them, as Python's `len` does.
pub const LONGEST_TEXT: usize = 500;
pub const LONGEST_BUTTON: usize = 40;
pub const LONGEST_ID: usize = 500;
/// Today's colours for what names none: of a row, of a box or a line, and of a text.
pub const OLD_ROW: &str = "#ffe060";
pub const OLD_BOX: &str = "#00ff00";
pub const OLD_TEXT: &str = "#ffffff";
/// Today's colours and the tones that they become; any other colour is kept as it is.
pub(super) const COLOUR_TONES: [(&str, &str); 9] = [
    ("#ff5050", "bad"),
    ("#ffe060", "neutral"),
    ("#ffffff", "neutral"),
    ("#00ff00", "good"),
    ("#40ff80", "good"),
    ("#60d060", "good"),
    ("#60c0ff", "info"),
    ("#e080ff", "remembered"),
    ("#c0c0c0", "unknown"),
];

/// The fields of a value of which it can have one only.
pub(super) const VALUE_MAIN: [&str; 6] = ["text", "number", "price", "price_range", "time", "button"];
/// Its other fields.
pub(super) const VALUE_MORE: [&str; 12] = ["decimals", "approx", "time_form", "spark", "unit", "note", "tone", "strength", "mark", "chip", "hint", "item"];

/// Each part with the fields that it can have, beside its `type`, and those that it needs.
pub(super) const PARTS: [(&str, &[&str], &[&str]); 10] = [
    ("row", &["pieces", "mono", "wrap", "mark", "tone"], &["pieces"]),
    ("pairs", &["pairs", "tone"], &["pairs"]),
    ("stat", &["label", "value", "tone"], &["label", "value"]),
    ("progress", &["label", "fraction", "text", "tone"], &["label", "fraction"]),
    ("notice", &["text", "tone"], &["text"]),
    ("table", &["title", "columns", "rows", "sort", "empty", "id", "total", "offset", "tone"], &["columns", "rows"]),
    ("section", &["title", "parts", "folded", "tone"], &["title", "parts"]),
    ("chart", &["title", "kind", "unit", "series", "band", "references", "ranges", "range", "end", "empty", "clip", "tone"], &["series"]),
    ("chips", &["choices", "chosen", "tone"], &["choices"]),
    ("input", &["id", "button", "placeholder", "value", "tone"], &["id", "button"]),
];
