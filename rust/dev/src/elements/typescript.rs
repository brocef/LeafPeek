//! What is written in TypeScript: the plugin kit's types, and since which version each thing exists, for the page's end of the overlay's connection.

use types::Json;

use super::NOTICE;
use super::described::{entries, is, text};
use super::tables::range;

/// The name of the type of an object, a part or a shape.
fn type_of(data: &Json, object: &str) -> String {
    data.get("objects").and_then(|all| all.get(object)).map(|object| text(object, "type")).unwrap_or_default().to_owned()
}

/// What stands in a field, as TypeScript says it.
fn holds(data: &Json, field: &Json, holds: &str) -> String {
    let of = text(field, "of");
    match holds {
        "truth" => "boolean".to_owned(),
        "number" | "whole" | "place" => "number".to_owned(),
        "word" => data.get("words").and_then(|all| all.get(of)).map(|list| text(list, "type")).unwrap_or_default().to_owned(),
        "exactly" => format!("{of:?}"),
        "list" => {
            let one = if data.get("objects").and_then(|all| all.get(of)).is_some() { type_of(data, of) } else { self::holds(data, &Json::Null, of) };
            if one.contains(' ') { format!("({one})[]") } else { format!("{one}[]") }
        }
        "numbers" => format!("[{}]", vec!["number"; field.get("count").and_then(Json::whole).and_then(|count| usize::try_from(count).ok()).unwrap_or_default()].join(", ")),
        "object" => type_of(data, of),
        "value" => "string | Omit<Value, \"item\">".to_owned(),
        "cell" => "string | Value".to_owned(),
        "item" => "number | string".to_owned(),
        "part" => "Part".to_owned(),
        "groups" => "Record<string, boolean>".to_owned(),
        _ => "string".to_owned(), // text, a button's text, an id, a colour
    }
}

/// A field's comment: its limits, what it means, and what counts without it.
fn comment(data: &Json, field: &Json) -> String {
    let most = match text(field, "holds") {
        "text" => Some("longest_text"),
        "button text" => Some("longest_button"),
        "id" => Some("longest_id"),
        _ => None,
    };
    let letters = most.and_then(|name| data.get("limits")?.get(name)?.get("is")?.whole()).map(|most| format!("at most {most} letters"));
    let least_and_most = Some(range(data, field)).filter(|range| !range.is_empty()).map(|range| if text(field, "holds") == "list" { format!("{range} of them") } else { range });
    let null = field.get("or_null").and_then(Json::text).map(|null| format!("null {null}"));
    let without = field.get("default").map(|default| format!("without it {}", default.written()));
    let says = Some(text(field, "says").to_owned()).filter(|says| !says.is_empty());
    let all: Vec<String> = [says, least_and_most, letters, null, without].into_iter().flatten().collect();
    if all.is_empty() { String::new() } else { format!("  /** {} */\n", all.join("; ")) }
}

fn fields(data: &Json, element: &Json) -> String {
    let line = |(name, field): (&str, &Json)| {
        let null = if field.get("or_null").is_some() { " | null" } else { "" };
        let may = if is(field, "needed") { "" } else { "?" };
        format!("{}  {name}{may}: {}{null};\n", comment(data, field), holds(data, field, text(field, "holds")))
    };
    entries(element, &["fields"]).map(line).collect()
}

/// `web/plugin-kit/src/elements.d.ts`: only the new forms.
pub fn types(data: &Json) -> String {
    let mut found = format!("// {NOTICE}\n\n// What a plugin can draw. The limits of a whole drawing, and the rules between fields, are in docs/plugins.md, \"UI parts\".\n");
    for (_, list) in entries(data, &["words"]).filter(|(_, list)| list.get("type").is_some()) {
        let words: Vec<String> = entries(list, &["words"]).map(|(word, _)| format!("{word:?}")).collect();
        found += &format!("\n/** {} */\nexport type {} = {};\n", text(list, "says"), text(list, "type"), words.join(" | "));
    }
    for (_, object) in entries(data, &["objects"]) {
        let name = text(object, "type");
        found += &format!("\n/** {}{} */\n", text(object, "says").get(..1).unwrap_or_default().to_uppercase(), text(object, "says").get(1..).unwrap_or_default());
        if let Some(either) = object.get("either").and_then(Json::list) {
            found += &format!("export type {name} = {};\n", either.iter().filter_map(Json::text).map(|one| type_of(data, one)).collect::<Vec<_>>().join(" | "));
        } else if let Some(numbers) = object.get("numbers").and_then(Json::list) {
            found += &format!("export type {name} = [{}];\n", numbers.iter().filter_map(Json::text).map(|one| format!("{one}: number")).collect::<Vec<_>>().join(", "));
        } else {
            found += &format!("export interface {name} {{\n{}}}\n", fields(data, object));
        }
    }
    for (group, kind, ending) in [("parts", "type", "Part"), ("shapes", "shape", "Shape")] {
        let mut all = Vec::new();
        for (name, element) in entries(data, &[group]) {
            let own = format!("{}{ending}", text(element, "kit"));
            found += &format!("\nexport interface {own} {{\n  {kind}: {name:?};\n{}}}\n", fields(data, element));
            all.push(own);
        }
        found += &format!("\nexport type {ending} = {};\n", all.join(" | "));
    }
    let top = data.get("at_the_top").unwrap_or(&Json::Null);
    found + &format!("\n/** {} */\nexport interface AtTheTop {{\n{}}}\n", text(top, "says"), fields(data, top))
}

/// One element of `versions`.
fn element(data: &Json, name: &str, element: &Json) -> String {
    let mut found = format!("    {name}: {{ since: {}", element.get("since").and_then(Json::whole).unwrap_or_default());
    if let Some(either) = element.get("either") {
        found += &format!(", either: {}", either.written());
    }
    let field = |(name, field): (&str, &Json)| {
        let of = text(field, "of");
        let more = match text(field, "holds") {
            "word" => format!(", word: {of:?}"),
            "value" | "cell" => ", of: \"value\"".to_owned(),
            "list" | "object" if of == "cell" => ", of: \"value\"".to_owned(),
            "list" | "object" if of == "part" || data.get("objects").and_then(|all| all.get(of)).is_some_and(|object| object.get("numbers").is_none()) => format!(", of: {of:?}"),
            _ => String::new(),
        };
        format!("      {name}: {{ since: {}{more} }},\n", field.get("since").and_then(Json::whole).unwrap_or_default())
    };
    let fields: String = entries(element, &["fields"]).map(field).collect();
    if fields.is_empty() { found + " },\n" } else { format!("{found}, fields: {{\n{fields}    }} }},\n") }
}

/// `web/library/src/overlay/elements.ts`: since which version of the description each element, field and word exists.
pub fn versions(data: &Json) -> String {
    let mut found = format!(
        "// {NOTICE}\n\n// Since which version of the description each element, field and word exists, for a page that is newer than the overlay.\n\n\
         export interface Field {{\n  since: number;\n  /** The list in `words` that its word is of. */\n  word?: string;\n  /** What stands in it, or in each entry of its list: one of `objects`, or \"part\". */\n  of?: string;\n}}\n\n\
         export interface Element {{\n  since: number;\n  fields?: Record<string, Field>;\n  /** It is one of these `objects`. */\n  either?: string[];\n}}\n\n\
         export interface Elements {{\n  version: number;\n  words: Record<string, Record<string, number>>;\n  /** What each shape and each part at the top of a panel may have besides. */\n  top: Record<string, Field>;\n  \
         parts: Record<string, Element>;\n  shapes: Record<string, Element>;\n  objects: Record<string, Element>;\n  /** What stands in the place of a part that the overlay does not know yet. */\n  instead: {{ type: string; text: string; tone: string }};\n}}\n\n\
         export const ELEMENTS: Elements = {{\n  version: {},\n  words: {{\n",
        data.get("version").and_then(Json::whole).unwrap_or_default()
    );
    for (name, list) in entries(data, &["words"]).filter(|(_, list)| list.get("type").is_some()) {
        let words: Vec<String> = entries(list, &["words"]).map(|(word, since)| format!("{word:?}: {}", since.written())).collect();
        found += &format!("    {name}: {{ {} }},\n", words.join(", "));
    }
    found += "  },\n  top: {\n";
    for (name, field) in entries(data, &["at_the_top", "fields"]) {
        found += &format!("    {name}: {{ since: {} }},\n", field.get("since").and_then(Json::whole).unwrap_or_default());
    }
    for group in ["parts", "shapes", "objects"] {
        found += &format!("  }},\n  {group}: {{\n");
        found.extend(entries(data, &[group]).map(|(name, one)| element(data, name, one)));
    }
    found + &format!("  }},\n  instead: {},\n}};\n", data.get("instead").map(Json::written).unwrap_or_default())
}
