//! `web/plugin-kit/src/limits.ts`: the limits of a drawing, and what in each element counts towards them, for a plugin that wants to know how much room is left.

use types::Json;

use super::NOTICE;
use super::constants::thousands;
use super::described::{entries, fields_of, text};

/// How a field counts, in the words that `web/plugin-kit/src/room.ts` knows. None for one that does not count.
fn counts(data: &Json, field: &Json) -> Option<String> {
    let of = text(field, "of");
    let is_object = |name: &str| data.get("objects").and_then(|all| all.get(name)).is_some();
    let is_numbers = data.get("objects").and_then(|all| all.get(of)).is_some_and(|object| object.get("numbers").is_some());
    Some(match (text(field, "holds"), of) {
        ("text" | "button text" | "item", _) | ("list", "text") => "text".to_owned(),
        ("id", _) => "id".to_owned(),
        ("value", _) => "value".to_owned(),
        ("list", "cell") => "each value".to_owned(),
        ("list", "part") => "parts".to_owned(),
        ("list", "number") => "points".to_owned(),
        ("list", _) if is_numbers => "points".to_owned(),
        ("list", of) if is_object(of) => format!("each {of}"),
        // The one object that is an entry by itself, though it stands in no list
        ("object", "band") => "each band".to_owned(),
        ("object", of) if data.get("objects").and_then(|all| all.get(of)).is_some_and(|object| !fields(data, object).is_empty()) => format!("one {of}"),
        _ => return None,
    })
}

/// The fields of an element that count. One of two forms has those of both.
fn fields(data: &Json, element: &Json) -> String {
    let forms: Vec<&Json> = match element.get("either").and_then(Json::list) {
        Some(forms) => forms.iter().filter_map(|form| data.get("objects")?.get(form.text()?)).collect(),
        None => vec![element],
    };
    let mut found: Vec<String> = Vec::new();
    for (name, field) in forms.into_iter().flat_map(fields_of) {
        // The id of the chosen one of `chips` is written there once more, and nothing more can be clicked for it
        if let Some(how) = counts(data, field).filter(|_| name != "chosen") {
            let said = format!("{name}: {how:?}");
            if !found.contains(&said) {
                found.push(said);
            }
        }
    }
    found.join(", ")
}

/// The limits of a drawing, by the names that the kit has for them: the plain ones of the guide's table, where a limit stands there.
fn of_a_drawing(data: &Json) -> impl Iterator<Item = (&str, &Json)> {
    // What is of the overlay or of a manifest alone is no matter of a drawing
    let is_elsewhere = |name: &str| {
        name.ends_with("_together") || ["largest_label", "longest_name", "longest_title", "short_title", "most_groups", "longest_group", "most_choices"].contains(&name)
    };
    let named = |(name, limit)| (if text(limit, "name").is_empty() { name } else { text(limit, "name") }, limit);
    entries(data, &["limits"]).filter(move |(name, _)| !is_elsewhere(name)).map(named)
}

/// Their type, for `elements.d.ts`. It says no number, since another LeafPeek may have other ones.
pub fn limits_type(data: &Json) -> String {
    let fields: String = of_a_drawing(data).map(|(name, limit)| format!("  /** {} */\n  {name}: number;\n", text(limit, "says"))).collect();
    format!("\n/** The limits of what a plugin can draw. Those of a whole drawing count its lists together. */\nexport interface Limits {{\n{fields}}}\n")
}

pub fn limits(data: &Json) -> String {
    let mut found = format!("// {NOTICE}\nimport type {{ Limits }} from \"./elements.js\";\n\nexport const LIMITS: Readonly<Limits> = Object.freeze({{\n");
    for (name, limit) in of_a_drawing(data) {
        let is = limit.get("is").and_then(Json::whole).unwrap_or_default();
        let is = if is.unsigned_abs() < 10_000 { is.to_string() } else { thousands(is, '_', '-') };
        found += &format!("  {name}: {is},\n");
    }
    found += "});\n\n/** What of each element counts, and as what (room.ts). @internal */\nexport const COUNTED: Readonly<Record<string, Readonly<Record<string, string>>>> = {\n";
    let forms: Vec<&str> = entries(data, &["objects"]).filter_map(|(_, object)| object.get("either")?.list()).flatten().filter_map(Json::text).collect();
    for group in ["parts", "objects", "shapes"] {
        for (name, element) in entries(data, &[group]).filter(|(name, _)| !forms.contains(name)) {
            let fields = fields(data, element);
            if !fields.is_empty() {
                found += &format!("  {name}: {{ {fields} }},\n");
            }
        }
    }
    found + "};\n"
}
