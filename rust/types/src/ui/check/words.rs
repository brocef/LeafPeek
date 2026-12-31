//! Written by `cargo dev elements` from rust/types/src/ui/elements.json. Never edit this by hand: change that file and run the command.
//!
//! The words, fields and limits of what a plugin can draw. The check and the displays' reader share them.

use super::fields::Fields;
use super::view::{Beyond, Holds, Line, Missing};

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
/// The least `size` of a label.
pub const SMALLEST_LABEL: i64 = 4;
/// The largest `size` in which the overlay draws a label, times the `scale` of the view.
pub const LARGEST_LABEL: i64 = 40;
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
/// Parts at every depth, pieces, table rows, cells, pairs, choices, series, bands, references and ranges. A row without a `type` in `panel` counts as the row that it becomes. An entry of `explains` counts as many as its `of` has, and one when that is empty.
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
/// On the overlay: the shapes of all plugins together, and the pieces of rows without a `type`. Plugins are drawn in the order of the view as long as they fit.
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
/// How many settings a plugin that is one file may declare, and how many letters a text among their defaults may have. Each step and each view carries them all: 30,000 settings took 320 ms a step.
pub const MOST_SETTINGS: usize = 200;
pub const LONGEST_DEFAULT: usize = 10_000;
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
/// A part and a field of it that only the core puts there: a plugin may not.
pub(super) const FROM_THE_CORE: [(&str, &str); 1] = [("row", "colour")];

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

/// In a view: the frame of a view.
pub(super) const VIEW: &[Line] = &[
    Line { name: "elements", holds: Holds::Whole(1, 1), null: false, needed: false, missing: Missing::Whole(1), beyond: Beyond::Refused },
    Line { name: "picture", holds: Holds::InOrder(VIEW_PICTURE), null: true, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "scale", holds: Holds::Number(0.25, 16.0), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "status_bar", holds: Holds::Number(-32768.0, 32768.0), null: true, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "minimap_right", holds: Holds::Number(-32768.0, 32768.0), null: true, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "minimap_bottom", holds: Holds::Number(-32768.0, 32768.0), null: true, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "areas", holds: Holds::ListsByName(VIEW_AREA, 0, 100), null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "share", holds: Holds::Object(VIEW_SHARE), null: true, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "before_play", holds: Holds::Truth, null: false, needed: false, missing: Missing::Truth(false), beyond: Beyond::Refused },
    Line { name: "text_size", holds: Holds::Number(0.6, 2.5), null: true, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "reading", holds: Holds::Object(VIEW_READING), null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "notices", holds: Holds::List(VIEW_NOTICE, 0, 50), null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::First },
    Line { name: "now", holds: Holds::List(VIEW_NOW, 0, 50), null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::First },
    Line { name: "earlier", holds: Holds::Earlier, null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::PassedOver },
    Line { name: "plugins", holds: Holds::List(VIEW_PLUGIN, 0, 50), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
];

/// In a view: the size of the picture.
pub(super) const VIEW_PICTURE: &[Line] = &[
    Line { name: "width", holds: Holds::Whole(1, 16_384), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "height", holds: Holds::Whole(1, 16_384), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
];

/// In a view: the place of a panel.
pub(super) const VIEW_AREA: &[Line] = &[
    Line { name: "left", holds: Holds::Number(-32768.0, 32768.0), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "top", holds: Holds::Number(-32768.0, 32768.0), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "width", holds: Holds::Number(0.0, 32768.0), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "height", holds: Holds::Number(0.0, 32768.0), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
];

/// In a view: what the browser shares.
pub(super) const VIEW_SHARE: &[Line] = &[
    Line { name: "surface", holds: Holds::Word(&SURFACES), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
];

/// In a view: whether pictures are read.
pub(super) const VIEW_READING: &[Line] = &[
    Line { name: "state", holds: Holds::Word(&READING_STATES), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "reason", holds: Holds::Text(1, 40), null: true, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "per_second", holds: Holds::Number(0.0, 1000.0), null: true, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "missed", holds: Holds::Truth, null: false, needed: false, missing: Missing::Truth(false), beyond: Beyond::Refused },
];

/// In a view: one of `notices`.
pub(super) const VIEW_NOTICE: &[Line] = &[
    Line { name: "text", holds: Holds::Text(0, 500), null: false, needed: false, missing: Missing::Text(""), beyond: Beyond::Cut },
    Line { name: "tone", holds: Holds::Word(&TONES), null: false, needed: false, missing: Missing::Text("warning"), beyond: Beyond::PassedOver },
];

/// In a view: one panel in sight.
pub(super) const VIEW_NOW: &[Line] = &[
    Line { name: "unread", holds: Holds::List(VIEW_UNREAD, 0, 50), null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::First },
];

/// In a view: one thing that does not read.
pub(super) const VIEW_UNREAD: &[Line] = &[
    Line { name: "short", holds: Holds::Text(0, 500), null: false, needed: false, missing: Missing::Text(""), beyond: Beyond::Cut },
    Line { name: "do", holds: Holds::Text(0, 500), null: false, needed: false, missing: Missing::Text(""), beyond: Beyond::Cut },
    Line { name: "told_by", holds: Holds::List(VIEW_TELLER, 0, 50), null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::First },
];

/// In a view: a plugin that tells it.
pub(super) const VIEW_TELLER: &[Line] = &[
    Line { name: "plugin", holds: Holds::Name(true), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::PassedOver },
    Line { name: "at", holds: Holds::Places(1500), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::PassedOver },
];

/// In a view: a plugin, beside its `panel` and its `shapes`.
pub(super) const VIEW_PLUGIN: &[Line] = &[
    Line { name: "name", holds: Holds::Name(true), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "title", holds: Holds::Text(1, 40), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "short_title", holds: Holds::Text(1, 16), null: true, needed: false, missing: Missing::LeftOut, beyond: Beyond::Cut },
    Line { name: "on", holds: Holds::Truth, null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "from", holds: Holds::Word(&SOURCES), null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "problem", holds: Holds::Text(0, 500), null: false, needed: false, missing: Missing::Text(""), beyond: Beyond::Cut },
    Line { name: "groups", holds: Holds::List(VIEW_GROUP, 0, 8), null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::Refused },
];

/// In a view: a group of a plugin's drawings.
pub(super) const VIEW_GROUP: &[Line] = &[
    Line { name: "name", holds: Holds::Name(true), null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
    Line { name: "description", holds: Holds::Text(0, 120), null: false, needed: false, missing: Missing::Text(""), beyond: Beyond::Refused },
    Line { name: "shown", holds: Holds::Truth, null: false, needed: true, missing: Missing::LeftOut, beyond: Beyond::Refused },
];

/// In a view: the settings of the overlay in `earlier`.
pub(super) const VIEW_EARLIER_CORE: &[Line] = &[
    Line { name: "text_size", holds: Holds::Number(0.6, 2.5), null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::PassedOver },
    Line { name: "capture_delay", holds: Holds::Whole(0, 30), null: false, needed: false, missing: Missing::LeftOut, beyond: Beyond::PassedOver },
];
