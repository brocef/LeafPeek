//! `rust/types/src/ui/check/words.rs`.

use types::Json;

use super::NOTICE;
use super::described::{entries, fields_of, is, limit, text};

/// A whole number as Rust writes it, with a line between the thousands of a long one.
fn number(value: i64) -> String {
    if value.unsigned_abs() < 10_000 { value.to_string() } else { thousands(value, '_', '-') }
}

/// A whole number with this between its thousands, and this sign below 0.
pub fn thousands(value: i64, between: char, minus: char) -> String {
    let digits = value.unsigned_abs().to_string();
    let mut found = String::new();
    if value < 0 {
        found.push(minus);
    }
    for (at, digit) in digits.chars().enumerate() {
        if at > 0 && (digits.len() - at) % 3 == 0 {
            found.push(between);
        }
        found.push(digit);
    }
    found
}

fn names<'a>(all: impl Iterator<Item = &'a str>) -> String {
    all.map(|name| format!("{name:?}")).collect::<Vec<_>>().join(", ")
}

/// The fields of an element, `kind` first where it has one: the field that says which element it is.
fn fields(element: &Json, kind: Option<&str>) -> String {
    let of = |needed: bool| fields_of(element).filter(move |(_, field)| !needed || is(field, "needed")).map(|(name, _)| name);
    format!("Fields {{ all: &[{}], needed: &[{}] }}", names(kind.into_iter().chain(of(false))), names(of(true)))
}

/// The name of the lines of an object of a view: `VIEW` for the view itself, `VIEW_PLUGIN` for a plugin.
fn lines_name(object: &str) -> String {
    if object == "view" { "VIEW".to_owned() } else { format!("VIEW_{}", object.to_uppercase()) }
}

/// What a field of a view holds, as `check/view.rs` says it. None for a kind that no view has.
pub fn holds(data: &Json, field: &Json) -> Option<String> {
    let of = text(field, "of");
    let whole = |name: &str| limit(data, field, name).and_then(Json::whole).map(number);
    let both = || Some(format!("{}, {}", whole("least")?, whole("most")?));
    let fraction = |name: &str| limit(data, field, name).and_then(Json::number).map(|number| format!("{number:?}"));
    Some(match text(field, "holds") {
        "number" => format!("Number({}, {})", fraction("least")?, fraction("most")?),
        "whole" => format!("Whole({})", both()?),
        "truth" => "Truth".to_owned(),
        "word" => format!("Word(&{})", of.to_uppercase()),
        "text" => format!("Text({})", both()?),
        "name" => "Name(true)".to_owned(),
        "object" => format!("Object({})", lines_name(of)),
        "in order" => format!("InOrder({})", lines_name(of)),
        "list" => format!("List({}, {})", lines_name(of), both()?),
        "lists by name" => format!("ListsByName({}, {})", lines_name(of), both()?),
        "places" => format!("Places({})", whole("most")?),
        "earlier" => "Earlier".to_owned(),
        _ => return None,
    })
}

/// A field of a view, as `check/view.rs` reads it.
fn line(data: &Json, name: &str, field: &Json) -> String {
    let holds = holds(data, field).unwrap_or_default(); // `check` has seen that it is there
    let missing = match field.get("missing") {
        None => "LeftOut".to_owned(),
        Some(Json::Bool(truth)) => format!("Truth({truth})"),
        Some(Json::Text(word)) => format!("Text({word:?})"),
        Some(other) => format!("Whole({})", other.written()),
    };
    let beyond = match text(field, "beyond") {
        "refused" => "Refused",
        "cut" => "Cut",
        "first" => "First",
        _ => "PassedOver",
    };
    format!(
        "    Line {{ name: {name:?}, holds: Holds::{holds}, null: {}, needed: {}, missing: Missing::{missing}, beyond: Beyond::{beyond} }},",
        field.get("or_null").is_some(),
        is(field, "needed")
    )
}

pub fn text_of(data: &Json) -> String {
    let mut lines =
        vec![format!("//! {NOTICE}"), "//!".to_owned(), "//! The words, fields and limits of what a plugin can draw. The check and the displays' reader share them.".to_owned()];
    let mut say = |line: String| lines.push(line);
    say("\nuse super::fields::Fields;\nuse super::view::{Beyond, Holds, Line, Missing};\n".to_owned());
    say("/// The version of the description.".to_owned());
    say(format!("pub const ELEMENTS: i64 = {};\n", number(data.get("version").and_then(Json::whole).unwrap_or_default())));
    for (name, limit) in entries(data, &["limits"]) {
        let kind = if text(limit, "a") == "number" { "i64" } else { "usize" };
        say(format!("/// {}", text(limit, "says")));
        say(format!("pub const {}: {kind} = {};", name.to_uppercase(), number(limit.get("is").and_then(Json::whole).unwrap_or_default())));
    }
    say(String::new());
    for (name, list) in entries(data, &["words"]) {
        let words: Vec<&str> = entries(list, &["words"]).map(|(word, _)| word).collect();
        say(format!("/// {}", text(list, "says")));
        say(format!("pub const {}: [&str; {}] = [{}];", name.to_uppercase(), words.len(), names(words.iter().copied())));
    }
    say(String::new());
    for (name, colour) in entries(data, &["old_colours"]) {
        say(format!("/// {}", text(colour, "says")));
        say(format!("pub const {}: &str = {:?};", name.to_uppercase(), text(colour, "is")));
    }
    let tones: Vec<String> = entries(data, &["colour_tones", "tones"]).map(|(colour, tone)| format!("({colour:?}, {:?})", tone.text().unwrap_or_default())).collect();
    say(format!("/// {}", data.get("colour_tones").map(|tones| text(tones, "says")).unwrap_or_default()));
    say(format!("pub(super) const COLOUR_TONES: [(&str, &str); {}] = [{}];\n", tones.len(), tones.join(", ")));

    let figures: Vec<&str> = entries(data, &["objects", "value", "fields"]).filter(|(_, field)| is(field, "figure")).map(|(name, _)| name).collect();
    say("/// The fields of a value of which it can have one only.".to_owned());
    say(format!("pub(super) const VALUE_MAIN: [&str; {}] = [{}];", figures.len(), names(figures.iter().copied())));
    for (name, object) in entries(data, &["objects"]).filter(|(_, object)| object.get("fields").is_some()) {
        say(format!("pub(super) const {}: Fields = {};", name.to_uppercase(), fields(object, None)));
    }
    for (name, old) in entries(data, &["old", "parts"]) {
        say(format!("/// From before parts. It becomes a `{}`.", text(old, "becomes")));
        say(format!("pub(super) const {}: Fields = {};", name.to_uppercase(), fields(old, None)));
    }
    let table = |name: &str, says: &str, kind: &str, all: Vec<(&str, &Json)>| {
        let rows: Vec<String> = all.iter().map(|(name, element)| format!("    ({name:?}, {}),", fields(element, Some(kind)))).collect();
        format!("\n/// {says}\npub(super) const {name}: [(&str, Fields); {}] = [\n{}\n];", all.len(), rows.join("\n"))
    };
    say(table("PARTS", "Each part.", "type", entries(data, &["parts"]).collect()));
    let of_the_core = |(name, part)| entries(part, &["fields"]).filter(|(_, field)| is(field, "from_the_core")).map(move |(field, _)| format!("({name:?}, {field:?})"));
    let of_the_core: Vec<String> = entries(data, &["parts"]).flat_map(of_the_core).collect();
    say("/// A part and a field of it that only the core puts there: a plugin may not.".to_owned());
    say(format!("pub(super) const FROM_THE_CORE: [(&str, &str); {}] = [{}];", of_the_core.len(), of_the_core.join(", ")));
    let shapes = entries(data, &["shapes"]).chain(entries(data, &["old", "shapes"])).collect::<Vec<_>>();
    say(table("SHAPES", "Each shape, those from before labels and outlines too.", "shape", shapes.clone()));
    let mut places: Vec<&str> = Vec::new();
    for (name, _) in shapes.iter().flat_map(|(_, shape)| entries(shape, &["fields"])).filter(|(_, field)| text(field, "holds") == "place" && is(field, "needed")) {
        if !places.contains(&name) {
            places.push(name);
        }
    }
    say("/// Where a shape stands, and how large it is.".to_owned());
    say(format!("pub(super) const PLACES: [&str; {}] = [{}];", places.len(), names(places.iter().copied())));
    for (name, object) in entries(data, &["view"]) {
        let all: Vec<String> = entries(object, &["fields"]).map(|(name, field)| line(data, name, field)).collect();
        say(format!("\n/// In a view: {}.\npub(super) const {}: &[Line] = &[\n{}\n];", text(object, "says"), lines_name(name), all.join("\n")));
    }
    lines.join("\n") + "\n"
}
