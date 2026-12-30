//! What is written in TypeScript: the plugin kit's types, and since which version each thing exists, for the page's end of the overlay's connection.

use types::Json;

use super::NOTICE;
use super::described::{entries, fields_of, is, limit, text};
use super::older::{is_harmless, since};
use super::room;
use super::tables::range;

/// The name of the type of an object, a part or a shape.
fn type_of(data: &Json, object: &str) -> String {
    data.get("objects").and_then(|all| all.get(object)).map(|object| text(object, "type")).unwrap_or_default().to_owned()
}

/// What stands in a field, as TypeScript says it. None for a kind that it has no word for, and where a list of words or an object has no `type`.
pub fn holds(data: &Json, field: &Json, holds: &str) -> Option<String> {
    let of = text(field, "of");
    let found = match holds {
        "truth" => "boolean".to_owned(),
        // One of two numbers
        "whole" if ends(data, field).is_some_and(|(least, most)| most == least + 1) => ends(data, field).map(|(least, most)| format!("{least} | {most}"))?,
        "number" | "whole" | "place" => "number".to_owned(),
        "word" => data.get("words").and_then(|all| all.get(of)).map(|list| text(list, "type")).unwrap_or_default().to_owned(),
        "exactly" => format!("{of:?}"),
        "list" => {
            let one = if data.get("objects").and_then(|all| all.get(of)).is_some() { type_of(data, of) } else { self::holds(data, &Json::Null, of)? };
            if one.is_empty() {
                return None;
            }
            if one.contains(' ') { format!("({one})[]") } else { format!("{one}[]") }
        }
        "numbers" => format!("[{}]", vec!["number"; field.get("count").and_then(Json::whole).and_then(|count| usize::try_from(count).ok())?].join(", ")),
        "object" => type_of(data, of),
        "value" => "string | PlainValue".to_owned(),
        "cell" => "string | Value".to_owned(),
        "item" => "number | string".to_owned(),
        "part" => "Part".to_owned(),
        "groups" => "Record<string, boolean>".to_owned(),
        "text" | "button text" | "id" | "colour" => "string".to_owned(),
        _ => return None,
    };
    Some(found).filter(|found| !found.is_empty())
}

/// The least and the most of a whole number.
fn ends(data: &Json, field: &Json) -> Option<(i64, i64)> {
    Some((limit(data, field, "least")?.whole()?, limit(data, field, "most")?.whole()?))
}

/// What stands before a type: what it is, and the rules between its fields that the type cannot say.
fn about(data: &Json, name: &str, says: &str) -> String {
    let rules: Vec<&str> = entries(data, &["rules"]).filter(|(_, rule)| text(rule, "of") == name).map(|(_, rule)| text(rule, "says")).collect();
    let says = says.get(..1).unwrap_or_default().to_uppercase() + says.get(1..).unwrap_or_default();
    match (says.is_empty(), rules.is_empty()) {
        (true, true) => String::new(),
        (false, true) => format!("/** {says} */\n"),
        (empty, false) => {
            let says = if empty { String::new() } else { format!(" * {says}. The check also holds it to this:\n") };
            format!("/**\n{says}{} */\n", rules.iter().map(|rule| format!(" * - {rule}\n")).collect::<String>())
        }
    }
}

/// The fields that another form of the same thing has and this one has not. So nobody mixes the two.
fn never(data: &Json, name: &str) -> String {
    let forms = entries(data, &["objects"]).filter_map(|(_, object)| object.get("either")?.list());
    let others = forms.filter(|forms| forms.iter().any(|form| form.text() == Some(name))).flatten().filter_map(Json::text).filter(|other| *other != name);
    let has = |field: &str| entries(data, &["objects", name, "fields"]).any(|(own, _)| own == field);
    others.flat_map(|other| entries(data, &["objects", other, "fields"])).filter(|(field, _)| !has(field)).map(|(field, _)| format!("  {field}?: never;\n")).collect()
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
        format!("{}  {name}{may}: {}{null};\n", comment(data, field), holds(data, field, text(field, "holds")).unwrap_or_default()) // `check` has seen that it is there
    };
    fields_of(element).map(line).collect()
}

/// `web/plugin-kit/src/elements.d.ts`: only the new forms.
pub fn types(data: &Json) -> String {
    let mut found = format!("// {NOTICE}\n\n// What a plugin can draw. The limits of a whole drawing, and the rules between fields, are in docs/plugins.md, \"UI parts\".\n");
    for (_, list) in entries(data, &["words"]).filter(|(_, list)| list.get("type").is_some()) {
        let words: Vec<String> = entries(list, &["words"]).map(|(word, _)| format!("{word:?}")).collect();
        found += &format!("\n/** {} */\nexport type {} = {};\n", text(list, "says"), text(list, "type"), words.join(" | "));
    }
    for (object_name, object) in entries(data, &["objects"]) {
        let name = text(object, "type");
        found += &format!("\n{}", about(data, object_name, text(object, "says")));
        if let Some(either) = object.get("either").and_then(Json::list) {
            found += &format!("export type {name} = {};\n", either.iter().filter_map(Json::text).map(|one| type_of(data, one)).collect::<Vec<_>>().join(" | "));
        } else if let Some(numbers) = object.get("numbers").and_then(Json::list) {
            found += &format!("export type {name} = [{}];\n", numbers.iter().filter_map(Json::text).map(|one| format!("{one}: number")).collect::<Vec<_>>().join(", "));
        } else {
            found += &format!("export interface {name} {{\n{}{}}}\n", fields(data, object), never(data, object_name));
        }
        if object_name == "value" {
            found += &format!("\n/** A value anywhere but in a table's cell. */\nexport type PlainValue = Omit<{name}, \"item\"> & {{ item?: never }};\n");
        }
    }
    for (group, kind, ending) in [("parts", "type", "Part"), ("shapes", "shape", "Shape")] {
        let mut all = Vec::new();
        for (name, element) in entries(data, &[group]) {
            let own = format!("{}{ending}", text(element, "kit"));
            found += &format!("\n{}export interface {own} {{\n  {kind}: {name:?};\n{}}}\n", about(data, name, ""), fields(data, element));
            all.push(own);
        }
        found += &format!("\nexport type {ending} = {};\n", all.join(" | "));
    }
    let top = data.get("at_the_top").unwrap_or(&Json::Null);
    found += &format!("\n/** {} Join it to one: `Shape & AtTheTop`, `Part & AtTheTop`. */\nexport interface AtTheTop {{\n{}}}\n", text(top, "says"), fields(data, top));
    found + &room::limits_type(data)
}

/// One field of `versions`.
fn version_of(data: &Json, name: &str, field: &Json) -> String {
    let of = text(field, "of");
    let more = match text(field, "holds") {
        "word" => format!(", word: {of:?}"),
        "value" | "cell" => ", of: \"value\"".to_owned(),
        "list" | "object" if of == "cell" => ", of: \"value\"".to_owned(),
        "list" | "object" if of == "part" || data.get("objects").and_then(|all| all.get(of)).is_some_and(|object| object.get("numbers").is_none()) => format!(", of: {of:?}"),
        _ => String::new(),
    };
    let beside = field.get("beside").map(|beside| format!(", beside: {}", beside.written())).unwrap_or_default();
    format!("      {name}: {{ since: {}{more}{beside}{} }},\n", since(field), harmless(field))
}

fn harmless(entry: &Json) -> &'static str {
    if is_harmless(entry) { ", harmless: true" } else { "" }
}

/// One element of `versions`.
fn element(data: &Json, name: &str, element: &Json) -> String {
    let mut found = format!("    {name}: {{ since: {}", since(element));
    if let Some(either) = element.get("either") {
        found += &format!(", either: {}", either.written());
    }
    let fields: String = entries(element, &["fields"]).map(|(name, field)| version_of(data, name, field)).collect();
    if fields.is_empty() { found + " },\n" } else { format!("{found}, fields: {{\n{fields}    }} }},\n") }
}

/// `web/library/src/overlay/elements.ts`: since which version of the description each element, field and word exists.
pub fn versions(data: &Json) -> String {
    let mut found = format!(
        "// {NOTICE}\n\n// Since which version of the description each element, field and word exists, for a page that is newer than the overlay.\n\n\
         export interface Field {{\n  since: number;\n  /** The list in `words` that its word is of. */\n  word?: string;\n  /** What stands in it, or in each entry of its list: one of `objects`, or \"part\". */\n  of?: string;\n  /** It stands only beside this field, and goes with it. */\n  beside?: string;\n  /** It may be left out alone. Without any other newer field its part would say something wrong. */\n  harmless?: true;\n}}\n\n\
         export interface Word {{\n  since: number;\n  /** It may be left out alone, with the field that it stands in. */\n  harmless?: true;\n}}\n\n\
         export interface Element {{\n  since: number;\n  fields?: Record<string, Field>;\n  /** It is one of these `objects`. */\n  either?: string[];\n}}\n\n\
         export interface Elements {{\n  version: number;\n  words: Record<string, Record<string, Word>>;\n  /** What each shape and each part at the top of a panel may have besides. */\n  top: Record<string, Field>;\n  \
         parts: Record<string, Element>;\n  shapes: Record<string, Element>;\n  objects: Record<string, Element>;\n  /** What stands in the place of a part that the overlay does not know yet. */\n  instead: {{ type: string; text: string; tone: string }};\n}}\n\n\
         export const ELEMENTS: Elements = {{\n  version: {},\n  words: {{\n",
        data.get("version").and_then(Json::whole).unwrap_or_default()
    );
    for (name, list) in entries(data, &["words"]).filter(|(_, list)| list.get("type").is_some()) {
        let words: Vec<String> = entries(list, &["words"]).map(|(word, came)| format!("{word:?}: {{ since: {}{} }}", since(came), harmless(came))).collect();
        found += &format!("    {name}: {{ {} }},\n", words.join(", "));
    }
    found += "  },\n  top: {\n";
    for (name, field) in entries(data, &["at_the_top", "fields"]) {
        found += version_of(data, name, field).strip_prefix("  ").unwrap_or_default();
    }
    for group in ["parts", "shapes", "objects"] {
        found += &format!("  }},\n  {group}: {{\n");
        found.extend(entries(data, &[group]).map(|(name, one)| element(data, name, one)));
    }
    found + &format!("  }},\n  instead: {},\n}};\n", data.get("instead").map(Json::written).unwrap_or_default())
}
