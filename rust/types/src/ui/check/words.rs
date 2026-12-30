//! Written by `cargo dev elements` from rust/types/src/ui/elements.json. Never edit this by hand: change that file and run the command.
//!
//! The words, fields and limits of what a plugin can draw. The check and the displays' reader share them.

use super::fields::Fields;

/// The version of the description.
pub const ELEMENTS: i64 = 1;

/// The largest whole number that JavaScript and a 64-bit fraction both hold exactly.
pub const BIGGEST: i64 = 9_007_199_254_740_991;
/// Pixels from 0, for shapes' places and sizes only.
pub const FARTHEST: i64 = 20_000;
/// A value's `time`: the first moment of the year 1, in seconds since 1970 (UTC).
pub const EARLIEST_TIME: i64 = -62_135_596_800;
/// The same: the last second of the year 9999.
pub const LATEST_TIME: i64 = 253_402_300_799;
/// Decimals of a number.
pub const MOST_DECIMALS: i64 = 3;
/// The strongest `strength` of a tone.
pub const STRONGEST: i64 = 3;
/// The thinner `thickness` of an outline or a line.
pub const THINNEST: i64 = 1;
/// The thicker one. There is none between them.
pub const THICKEST: i64 = 2;
/// Columns of a table.
pub const MOST_COLUMNS: usize = 12;
/// Levels of parts: a section's parts are the second, their sections' parts the third.
pub const DEEPEST: usize = 3;
/// Numbers in a `spark`.
pub const MOST_SPARK: usize = 200;
/// The fewest numbers in a `spark`.
pub const FEWEST_SPARK: usize = 2;
/// Shapes; and shapes and the pieces of rows without a `type` together, where a row with no pieces counts as one.
pub const MOST_DRAWN: usize = 2000;
/// Parts at every depth, pieces, table rows, cells, pairs, choices, series, bands, references and ranges; not rows without a `type`.
pub const MOST_PANEL: usize = 1500;
/// Each series point, each band's point and each spark number.
pub const MOST_POINTS: usize = 4000;
/// Every text and id in the drawing: shapes, panel, web panel and overview together. A button's text and its id both count, so a `Button` with no `id` of its own, which sends its text again as its id, counts its text twice.
pub const MOST_LETTERS: usize = 20_000;
/// Everything that can be clicked, typed in or paged.
pub const MOST_IDS: usize = 200;
/// The buttons in `row` parts: each is a window of its own on the overlay.
pub const MOST_BUTTONS: usize = 30;
/// Every text but a button's. The kit cuts the text of an error that it shows in place of a list, and your plugin's log has all of it.
pub const LONGEST_TEXT: usize = 500;
/// A row's button, a value's `button`, an `input`'s `button`, a choice, and a chart's range.
pub const LONGEST_BUTTON: usize = 40;
/// Its letters count among the letters of the drawing too.
pub const LONGEST_ID: usize = 500;
/// The drawing's `data`, written as JSON. The overlay never gets it.
pub const MOST_DATA: usize = 200_000;
/// On the overlay: the shapes of all plugins together. Plugins are drawn in the order of the view as long as they fit.
pub const MOST_SHAPES_TOGETHER: usize = 3000;
/// On the overlay: the panel entries of all plugins together.
pub const MOST_ENTRIES_TOGETHER: usize = 3000;
/// On the overlay: the letters in panels and shapes of all plugins together.
pub const MOST_LETTERS_TOGETHER: usize = 40_000;
/// Letters of the name of a plugin, a group or an area.
pub const LONGEST_NAME: usize = 40;
/// Letters of a plugin's title.
pub const LONGEST_TITLE: usize = 40;
/// Letters of a plugin's `short_title`, its name on the dock.
pub const SHORT_TITLE: usize = 16;
/// Groups of a plugin, which is what the overlay's settings window has room for.
pub const MOST_GROUPS: usize = 8;
/// Letters of a group's description.
pub const LONGEST_GROUP: usize = 120;
/// Choices for plugins and their groups that a view's `earlier` can give, all together.
pub const MOST_CHOICES: usize = 1000;

/// The tones of LeafPeek's look.
pub const TONES: [&str; 7] = ["good", "bad", "warning", "unknown", "remembered", "info", "neutral"];
/// The tones that have a strength.
pub const WITH_STRENGTH: [&str; 2] = ["good", "bad"];
/// `auto` is the tone's own symbol.
pub const MARKS: [&str; 4] = ["auto", "down", "up", "none"];
/// How a moment is written.
pub const TIME_FORMS: [&str; 2] = ["clock", "age"];
/// How a chart's series is drawn.
pub const SERIES_STYLES: [&str; 2] = ["line", "dots"];
/// Text alone, or on a filled ground.
pub const LABEL_STYLES: [&str; 2] = ["plain", "chip"];
/// Which corner of a label is at its place.
pub const ANCHORS: [&str; 4] = ["top-left", "top-right", "bottom-left", "bottom-right"];
/// What a chart's numbers are.
pub const CHART_KINDS: [&str; 2] = ["price", "number"];
/// What a browser shares.
pub const SURFACES: [&str; 4] = ["window", "monitor", "browser", "unknown"];
/// Whether pictures are read.
pub const READING_STATES: [&str; 3] = ["waiting", "reading", "no_picture"];
/// Where a plugin comes from.
pub const SOURCES: [&str; 2] = ["leafpeek", "file"];

/// The colour of a row from before parts that names none.
pub const OLD_ROW: &str = "#ffe060";
/// The same, of a box or a line.
pub const OLD_BOX: &str = "#00ff00";
/// The same, of a text.
pub const OLD_TEXT: &str = "#ffffff";
/// The colours from before tones, and the tones that they become. Any other colour is kept as it is.
pub(super) const COLOUR_TONES: [(&str, &str); 9] = [("#ff5050", "bad"), ("#ffe060", "neutral"), ("#ffffff", "neutral"), ("#00ff00", "good"), ("#40ff80", "good"), ("#60d060", "good"), ("#60c0ff", "info"), ("#e080ff", "remembered"), ("#c0c0c0", "unknown")];

/// The fields of a value of which it can have one only.
pub(super) const VALUE_MAIN: [&str; 6] = ["text", "number", "price", "price_range", "time", "button"];
pub(super) const VALUE: Fields = Fields { all: &["text", "number", "price", "price_range", "time", "button", "decimals", "approx", "time_form", "spark", "unit", "note", "tone", "strength", "mark", "chip", "hint", "item"], needed: &[] };
pub(super) const BUTTON: Fields = Fields { all: &["text", "id"], needed: &["text", "id"] };
pub(super) const TEXT_PIECE: Fields = Fields { all: &["text"], needed: &["text"] };
pub(super) const BUTTON_PIECE: Fields = Fields { all: &["button", "id"], needed: &["button", "id"] };
pub(super) const PAIR: Fields = Fields { all: &["label", "value"], needed: &["label", "value"] };
pub(super) const TABLE_ROW: Fields = Fields { all: &["cells", "id", "detail", "tone"], needed: &["cells"] };
pub(super) const SORT: Fields = Fields { all: &["column", "descending"], needed: &["column"] };
pub(super) const SERIES: Fields = Fields { all: &["name", "points", "style", "tone", "mark"], needed: &["name", "points"] };
pub(super) const BAND: Fields = Fields { all: &["name", "points"], needed: &["name", "points"] };
pub(super) const REFERENCE: Fields = Fields { all: &["name", "value", "tone"], needed: &["name", "value"] };
pub(super) const RANGE: Fields = Fields { all: &["text", "seconds"], needed: &["text", "seconds"] };
pub(super) const CLIP: Fields = Fields { all: &["low", "high"], needed: &[] };
pub(super) const CHOICE: Fields = Fields { all: &["id", "text", "count"], needed: &["id", "text"] };
pub(super) const FOLLOWS_ROW: Fields = Fields { all: &["panel", "row", "read_at"], needed: &["panel", "row", "read_at"] };
pub(super) const FOLLOWS_DESCRIPTION: Fields = Fields { all: &["panel", "read_at"], needed: &["panel", "read_at"] };
/// From before parts. It becomes a `row`.
pub(super) const ROW_WITHOUT_TYPE: Fields = Fields { all: &["parts", "colour"], needed: &["parts", "colour"] };

/// Each part.
pub(super) const PARTS: [(&str, Fields); 10] = [
    ("row", Fields { all: &["type", "pieces", "mono", "wrap", "mark", "tone"], needed: &["pieces"] }),
    ("pairs", Fields { all: &["type", "pairs", "tone"], needed: &["pairs"] }),
    ("stat", Fields { all: &["type", "label", "value", "tone"], needed: &["label", "value"] }),
    ("progress", Fields { all: &["type", "label", "fraction", "text", "tone"], needed: &["label", "fraction"] }),
    ("notice", Fields { all: &["type", "text", "tone"], needed: &["text"] }),
    ("table", Fields { all: &["type", "title", "columns", "rows", "sort", "empty", "id", "total", "offset", "tone"], needed: &["columns", "rows"] }),
    ("section", Fields { all: &["type", "title", "parts", "folded", "tone"], needed: &["title", "parts"] }),
    ("chart", Fields { all: &["type", "title", "kind", "unit", "series", "band", "references", "ranges", "range", "end", "empty", "clip", "tone"], needed: &["series"] }),
    ("chips", Fields { all: &["type", "choices", "chosen", "tone"], needed: &["choices"] }),
    ("input", Fields { all: &["type", "id", "button", "placeholder", "value", "tone"], needed: &["id", "button"] }),
];

/// Each shape, those from before labels and outlines too.
pub(super) const SHAPES: [(&str, Fields); 5] = [
    ("outline", Fields { all: &["shape", "x", "y", "width", "height", "tone", "thickness", "colour", "follows"], needed: &["x", "y", "width", "height"] }),
    ("label", Fields { all: &["shape", "x", "y", "text", "tone", "strength", "mark", "style", "size", "anchor", "colour", "background", "follows"], needed: &["x", "y", "text"] }),
    ("line", Fields { all: &["shape", "x1", "y1", "x2", "y2", "tone", "thickness", "colour", "follows"], needed: &["x1", "y1", "x2", "y2"] }),
    ("box", Fields { all: &["shape", "x", "y", "width", "height", "colour", "follows"], needed: &["x", "y", "width", "height"] }),
    ("text", Fields { all: &["shape", "x", "y", "text", "colour", "size", "right", "background", "follows"], needed: &["x", "y", "text"] }),
];
/// Where a shape stands, and how large it is.
pub(super) const PLACES: [&str; 8] = ["x", "y", "width", "height", "x1", "y1", "x2", "y2"];
