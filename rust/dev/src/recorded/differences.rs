//! Where Rust answers otherwise than Python on purpose, place by place. The reasons quote the epic's `spec/wanted-differences.md`; the few that do not are
//! about values that LeafPeek itself never gives, and which Rust's types do not let anybody give.

use types::{Json, Object};

/// The case, the way to the place in its answer (names and numbers with `|` between), what Rust answers there, and why.
pub type Difference = (&'static str, &'static str, Rust, &'static str);

pub enum Rust {
    /// This, in place of Python's.
    Is(&'static str),
    /// Python's text with this second text for the first.
    With(&'static str, &'static str),
    /// Python's answer and this field too, or in place of its own.
    And(&'static str, &'static str),
}
use Rust::{And, Is, With};

const ODD: &str = "One odd recording among many is listed as one that cannot be read, and the others are listed";
const LISTED: &str = r#"[{"category": "", "name": "good", "seconds": 0.75, "frames": 1, "bytes": 706, "notes": "made up"}, {"cannot be read": "other"}]"#;
const LINES: &str = "A label with U+2028 in it: lines end only at line ends, so it reads";
const LABEL: &str = r#"[["frames/000001.png", {"frame": "frames/000001.png", "display": {"ui_size": "default", "filter": null}, "values": {"level": 31, "exp_percent": 12.5, "character_name": "Hero A"}, "covered": ["job"], "uncertain": ["hp"], "blurred": ["character_name"], "drafted_by": "a\u2028b", "checked_by": null}]]"#;
const KIND: &str = "Replaying a recording with a kind of entry that this version does not know: the entry is passed over";
const ABOUT: &str = "A broken about.json is \"not a recording\", as for other broken ones";
const NAMES: &str = "A recording whose about.json cannot be read is named in the list, since somebody may have said that it is needed";
const NAMED: &str = r#"[{"cannot be read": "r"}]"#;
const SECOND: &str = "Two moments of the same name in one second are both saved, the second under a name of its own";
const WINDOW: &str = r#"{"id": 7, "screen": [10.5, 20, 8, 6], "drawing": [8, 6]}"#;
const FRAME: &str = r#"{"time": 0.2, "window": {"id": 7, "screen": [10.5, 20, 8, 6], "drawing": [8, 6]}, "pixels": {"width": 8, "height": 6, "bgr": "1a650260550065448c87314ffdbf04918e5fcab48912d9eb174acd9a7eca25c51af29a3a1cc9437e06cc6a79e2792ce1459ad2660752f2a2bfe945bf015747e65792916b0097f6b96b3b5fff71af679755d4b53b7d441de6ef1c768b8a8b3979091cde89b7c3f70df2a9097862b72dcdf7e46bc9a43fd1cfddbb5798d1be739767687a2dfaa3bd91d5ef5f7d6debf899"}}"#;
const NO_FILE: &str = r#"{"raises": "RecordingError", "words": "{folder}/r/frames/000001.png could not be read"}"#;
const FULL: &str = "A moment's recording that fails on a full disk is cleaned away, as captures do";
const FLOAT: &str = "A number of seconds is a fraction in Rust; LeafPeek gives none but fractions here, in Python too";
const NO_STATE: &str = "The form offers four states, and Rust has no value for another";
const NO_LIST: &str = "Why a panel was not read is a text; Rust has no value for a list there";
const NO_NUMBER: &str = "The core takes a text alone for the data folder before it asks; Rust has no value for another";
const NO_TEXT: &str = r#""the settings give no such value""#;

const NOT_READ: &str = r#"{"entries": [], "raises": "RecordingError", "words": "{folder}/recordings/r is not a recording: its about.json cannot be read ({Python's words})"}"#;

const NOT_DESCRIBED: &str = r#"{"raises": "RecordingError", "words": "{folder}/recordings/r is not a recording: its about.json cannot be read ({Python's words})"}"#;

const TOOK: Rust = With("\"took\": 0}", "\"took\": 0.0}");

const WANTED: &[Difference] = &[
    ("folder: a recording is written and read", "4|files|recordings/evening/recording.jsonl|text", TOOK, FLOAT),
    ("folder: cut: both ends belong to it", "4|files|recordings/part2/recording.jsonl|text", With("\"start\": 0, \"end\": 99}", "\"start\": 0.0, \"end\": 99.0}"), FLOAT),
    ("folder: cut: nothing in it", "2|said|words", With("50 and 60", "50.0 and 60.0"), FLOAT),
    ("folder: listing: a good recording beside one with an entry without a time", "0|said", Is(LISTED), ODD),
    ("folder: listing: a good recording beside one with a header that is a list", "0|said", Is(LISTED), ODD),
    ("folder: listing: a good recording beside one with a last line that is a number", "0|said", Is(LISTED), ODD),
    ("folder: listing: a good recording beside one with a category that is null", "0|said", Is(LISTED), ODD),
    ("folder: listing: a good recording beside one with a category that is a number", "0|said", Is(LISTED), ODD),
    ("folder: labels: another end of a line inside a text", "0|said", Is(LABEL), LINES),
    ("folder: labels: one that LeafPeek writes and cannot read again", "1|said", Is(LABEL), LINES),
    ("folder: about.json: empty", "0|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: empty", "1|said", Is(NAMED), NAMES),
    ("folder: about.json: empty", "2|said", Is(NOT_DESCRIBED), ABOUT),
    ("folder: about.json: empty", "3|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: broken", "0|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: broken", "1|said", Is(NAMED), NAMES),
    ("folder: about.json: broken", "2|said", Is(NOT_DESCRIBED), ABOUT),
    ("folder: about.json: broken", "3|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: a list", "0|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: a list", "1|said", Is(NAMED), NAMES),
    ("folder: about.json: a list", "2|said", Is(NOT_DESCRIBED), ABOUT),
    ("folder: about.json: a list", "3|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: null", "0|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: null", "1|said", Is(NAMED), NAMES),
    ("folder: about.json: null", "2|said", Is(NOT_DESCRIBED), ABOUT),
    ("folder: about.json: null", "3|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: a number", "0|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: a number", "1|said", Is(NAMED), NAMES),
    ("folder: about.json: a number", "2|said", Is(NOT_DESCRIBED), ABOUT),
    ("folder: about.json: a number", "3|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: with a BOM", "0|said", Is(NOT_READ), ABOUT),
    ("folder: about.json: with a BOM", "1|said", Is(NAMED), NAMES),
    ("folder: about.json: with a BOM", "2|said", Is(NOT_DESCRIBED), ABOUT),
    ("folder: about.json: with a BOM", "3|said", Is(NOT_READ), ABOUT),
    ("folder: read: fields and types that nobody knows", "1|said|0", Is(WINDOW), KIND),
    ("folder: read: fields and types that nobody knows", "1|said|1", Is(NO_FILE), KIND),
    ("folder: replay: steps and notes are passed over", "0|said|2", Is(FRAME), KIND),
    ("folder: the label form", "0|said|acts|5|words", With("; hp: unknown state 'guess'", ""), NO_STATE),
    ("folder: debug pictures that are written", "0|files|debug/20261201-201530-000250-item.json|text", With(",\n  \"hp\": [\n   \"a\",\n   1\n  ]", ""), NO_LIST),
    ("folder: the chosen data folder", "7|said", Is(NO_TEXT), NO_NUMBER),
    ("folder: the chosen data folder", "8|said", Is(NO_TEXT), NO_NUMBER),
    ("folder: the chosen data folder", "9|said", Is(NO_TEXT), NO_NUMBER),
    ("folder: the chosen data folder", "10|said", Is(NO_TEXT), NO_NUMBER),
    (
        "clips: the disk is full",
        "4",
        And(
            "files",
            r#"{"recordings": {"folder": true}, "recordings/auto-item-20261201-201530/frames/000001.png": null, "recordings/auto-item-20261201-201530/frames/000002.png": null, "recordings/auto-item-20261201-201530/recording.jsonl": null}"#,
        ),
        FULL,
    ),
    ("clips: the disk is full from the start", "3", And("files", r#"{"recordings": {"folder": true}}"#), FULL),
    ("clips: a folder with the moment's name", "2", And("saving", r#""auto-item-20261201-201530-2""#), SECOND),
    ("clips: a folder with the moment's name", "2", And("failed", r#""""#), SECOND),
    (
        "clips: a folder with the moment's name",
        "2",
        And(
            "files",
            r#"{"recordings/auto-item-20261201-201530-2/frames/000001.png": {"picture_of": 0}, "recordings/auto-item-20261201-201530-2/frames/000002.png": {"picture_of": 1}, "recordings/auto-item-20261201-201530-2/recording.jsonl": {"text": "{\"type\": \"header\", \"format\": 1, \"created\": \"2026-12-01T20:15:30+09:00\", \"clock\": \"monotonic\", \"leafpeek\": \"0.3.0\", \"platform\": \"windows\", \"os\": \"Windows-11 (AMD64)\", \"notes\": \"saved by itself: item\"}\n{\"type\": \"frame\", \"t\": 0.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000001.png\"}\n{\"type\": \"frame\", \"t\": 1.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000002.png\"}\n"}}"#,
        ),
        SECOND,
    ),
    ("clips: the disk is full", "9", And("failed", r#""auto-item-20261201-201530 could not be written: the disk is full""#), FULL),
    ("clips: the disk is full", "10", And("failed", r#""auto-item-20261201-201530 could not be written: the disk is full""#), FULL),
    ("clips: the disk is full", "11", And("failed", r#""auto-item-20261201-201530 could not be written: the disk is full""#), FULL),
    ("clips: the disk is full", "12", And("failed", r#""auto-item-20261201-201530 could not be written: the disk is full""#), FULL),
    ("clips: the disk is full", "13", And("failed", r#""auto-item-20261201-201530 could not be written: the disk is full""#), FULL),
    ("clips: the disk is full", "9", And("saving", r#""auto-item-20261201-201530""#), FULL),
    (
        "clips: the disk is full",
        "9",
        And(
            "files",
            r#"{"recordings": null, "recordings/auto-item-20261201-201530/frames/000001.png": {"picture_of": 4}, "recordings/auto-item-20261201-201530/frames/000002.png": {"picture_of": 5}, "recordings/auto-item-20261201-201530/frames/000003.png": {"picture_of": 7}, "recordings/auto-item-20261201-201530/frames/000004.png": {"picture_of": 8}, "recordings/auto-item-20261201-201530/recording.jsonl": {"text": "{\"type\": \"header\", \"format\": 1, \"created\": \"2026-12-01T20:15:30+09:00\", \"clock\": \"monotonic\", \"leafpeek\": \"0.3.0\", \"platform\": \"windows\", \"os\": \"Windows-11 (AMD64)\", \"notes\": \"saved by itself: item\"}\n{\"type\": \"frame\", \"t\": 0.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000001.png\"}\n{\"type\": \"frame\", \"t\": 1.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000002.png\"}\n{\"type\": \"frame\", \"t\": 2.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000003.png\"}\n{\"type\": \"frame\", \"t\": 3.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000004.png\"}\n"}}"#,
        ),
        FULL,
    ),
    ("clips: the disk is full", "10", And("saving", r#""auto-item-20261201-201530""#), FULL),
    (
        "clips: the disk is full",
        "10",
        And(
            "files",
            r#"{"recordings/auto-item-20261201-201530/frames/000005.png": {"picture_of": 10}, "recordings/auto-item-20261201-201530/recording.jsonl": {"text": "{\"type\": \"header\", \"format\": 1, \"created\": \"2026-12-01T20:15:30+09:00\", \"clock\": \"monotonic\", \"leafpeek\": \"0.3.0\", \"platform\": \"windows\", \"os\": \"Windows-11 (AMD64)\", \"notes\": \"saved by itself: item\"}\n{\"type\": \"frame\", \"t\": 0.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000001.png\"}\n{\"type\": \"frame\", \"t\": 1.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000002.png\"}\n{\"type\": \"frame\", \"t\": 2.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000003.png\"}\n{\"type\": \"frame\", \"t\": 3.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000004.png\"}\n{\"type\": \"frame\", \"t\": 4.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000005.png\"}\n"}}"#,
        ),
        FULL,
    ),
    (
        "clips: the disk is full",
        "11",
        And(
            "files",
            r#"{"recordings/auto-item-20261201-201530/frames/000006.png": {"picture_of": 11}, "recordings/auto-item-20261201-201530/recording.jsonl": {"text": "{\"type\": \"header\", \"format\": 1, \"created\": \"2026-12-01T20:15:30+09:00\", \"clock\": \"monotonic\", \"leafpeek\": \"0.3.0\", \"platform\": \"windows\", \"os\": \"Windows-11 (AMD64)\", \"notes\": \"saved by itself: item\"}\n{\"type\": \"frame\", \"t\": 0.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000001.png\"}\n{\"type\": \"frame\", \"t\": 1.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000002.png\"}\n{\"type\": \"frame\", \"t\": 2.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000003.png\"}\n{\"type\": \"frame\", \"t\": 3.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000004.png\"}\n{\"type\": \"frame\", \"t\": 4.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000005.png\"}\n{\"type\": \"frame\", \"t\": 5.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000006.png\"}\n"}}"#,
        ),
        FULL,
    ),
    ("clips: the disk is full from the start", "7|files", And("recordings", "null"), FULL),
    ("clips: a folder with the moment's name", "3", And("saving", r#""auto-item-20261201-201530-2""#), SECOND),
    ("clips: a folder with the moment's name", "3", And("failed", r#""""#), SECOND),
    (
        "clips: a folder with the moment's name",
        "3",
        And(
            "files",
            r#"{"recordings/auto-item-20261201-201530-2/frames/000003.png": {"picture_of": 3}, "recordings/auto-item-20261201-201530-2/recording.jsonl": {"text": "{\"type\": \"header\", \"format\": 1, \"created\": \"2026-12-01T20:15:30+09:00\", \"clock\": \"monotonic\", \"leafpeek\": \"0.3.0\", \"platform\": \"windows\", \"os\": \"Windows-11 (AMD64)\", \"notes\": \"saved by itself: item\"}\n{\"type\": \"frame\", \"t\": 0.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000001.png\"}\n{\"type\": \"frame\", \"t\": 1.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000002.png\"}\n{\"type\": \"frame\", \"t\": 2.0, \"window\": 7, \"geometry\": {\"x\": 10.5, \"y\": 20, \"width\": 4, \"height\": 3}, \"drawing\": {\"width\": 4, \"height\": 3}, \"format\": \"png\", \"file\": \"frames/000003.png\"}\n"}}"#,
        ),
        SECOND,
    ),
    ("folder: cut: both ends belong to it", "5|said|entries|0|cut_from", Is(r#"{"recording": "all", "start": 0.0, "end": 99.0}"#), FLOAT),
    ("folder: replay: steps and notes are passed over", "0|said|3", Is(r#"{"reason": "window_gone", "detail": "end of the recording"}"#), KIND),
    ("folder: a recording is written and read", "5|files|recordings/evening/recording.jsonl|text", TOOK, FLOAT),
    ("folder: a recording is written and read", "6|files|recordings/evening/recording.jsonl|text", TOOK, FLOAT),
    ("folder: a recording is written and read", "7|files|recordings/evening/recording.jsonl|text", TOOK, FLOAT),
    ("folder: a recording is written and read", "8|files|recordings/evening/recording.jsonl|text", TOOK, FLOAT),
    ("folder: a recording is written and read", "9|files|recordings/evening/recording.jsonl|text", TOOK, FLOAT),
    ("folder: a recording is written and read", "10|files|recordings/evening/recording.jsonl|text", TOOK, FLOAT),
    (
        "folder: labels: another end of a line inside a text",
        "1",
        Is(
            r#"{"said": null, "files": {"r/labels.jsonl": {"text": "{\"frame\": \"frames/000001.png\", \"display\": {\"ui_size\": \"default\", \"filter\": null}, \"values\": {\"level\": 31, \"exp_percent\": 12.5, \"character_name\": \"Hero A\"}, \"covered\": [\"job\"], \"uncertain\": [\"hp\"], \"blurred\": [\"character_name\"], \"drafted_by\": \"a\u2028b\", \"checked_by\": null}\n{\"frame\": \"frames/000003.png\", \"display\": {\"ui_size\": \"default\", \"filter\": null}, \"values\": {\"level\": 31, \"exp_percent\": 12.5, \"character_name\": \"Hero A\"}, \"covered\": [\"job\"], \"uncertain\": [\"hp\"], \"blurred\": [\"character_name\"], \"drafted_by\": \"draft\", \"checked_by\": null}\n"}}}"#,
        ),
        LINES,
    ),
    (
        "folder: labels: another end of a line inside a text",
        "2",
        Is(
            r#"{"said": null, "files": {"r/labels.jsonl": {"text": "{\"frame\": \"frames/000001.png\", \"display\": {\"ui_size\": \"default\", \"filter\": null}, \"values\": {\"level\": 31, \"exp_percent\": 12.5, \"character_name\": \"Hero A\"}, \"covered\": [\"job\"], \"uncertain\": [\"hp\"], \"blurred\": [\"character_name\"], \"drafted_by\": \"a\u2028b\", \"checked_by\": \"a person\"}\n{\"frame\": \"frames/000003.png\", \"display\": {\"ui_size\": \"default\", \"filter\": null}, \"values\": {\"level\": 31, \"exp_percent\": 12.5, \"character_name\": \"Hero A\"}, \"covered\": [\"job\"], \"uncertain\": [\"hp\"], \"blurred\": [\"character_name\"], \"drafted_by\": \"draft\", \"checked_by\": null}\n"}}}"#,
        ),
        LINES,
    ),
    ("folder: a recording is written and read", "13|said|entries|4|took", Is("0.0"), FLOAT),
    ("folder: cut: both ends belong to it", "6|said|3|bytes", Is("1492"), FLOAT),
];

/// Puts what Rust is to answer in the place of Python's answer. Gives how many places there were; an error for one that is not there any more, or in which
/// Python answers the same.
pub fn put_into(case: &str, given: &Json, answer: &mut Json) -> Result<usize, String> {
    put_from(WANTED, case, given, answer)
}

/// The same with the differences of another book.
pub fn put_from(wanted: &[Difference], case: &str, given: &Json, answer: &mut Json) -> Result<usize, String> {
    let mut count = 0;
    for (_, place, rust, why) in wanted.iter().filter(|(name, ..)| *name == case) {
        let mut at = &mut *answer;
        for part in place.split('|') {
            at = match at {
                Json::List(values) => part.parse::<usize>().ok().and_then(|part| values.get_mut(part)),
                Json::Object(fields) => fields.get_mut(part),
                _ => None,
            }
            .ok_or_else(|| format!("{case} has no {place}, where Rust was to differ: {why}"))?;
        }
        let rust = match rust {
            Is(rust) => with_pictures(&Json::parse(rust)?, given)?,
            With(python, rust) => at.text().unwrap_or_default().replace(python, rust).into(),
            And(name, rust) => at.object().cloned().unwrap_or_default().with(*name, with_pictures(&Json::parse(rust)?, given)?).into(),
        };
        if *at == rust {
            return Err(format!("{case}, {place}: Python answers the same as Rust now, so there is no difference: {why}"));
        }
        *at = rust;
        count += 1;
    }
    Ok(count)
}

/// The value with `{"picture_of": 3}` for the picture that step 3 of the case gives.
fn with_pictures(value: &Json, given: &Json) -> Result<Json, String> {
    let Json::Object(fields) = value else { return Ok(value.clone()) };
    if let Some(step) = fields.get("picture_of").and_then(Json::whole) {
        let step = given.get("steps").and_then(Json::list).and_then(|steps| steps.get(usize::try_from(step).ok()?));
        return Ok(Object::new().with("picture", step.and_then(|step| step.get("pixels")).cloned().ok_or("the step has no picture")?).into());
    }
    Ok(Json::Object(fields.iter().map(|(name, value)| Ok((name, with_pictures(value, given)?))).collect::<Result<_, String>>()?))
}
