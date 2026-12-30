//! The tables in docs/plugins.md.

use types::Json;

use super::constants::thousands;
use super::described::{entries, fields_of, is, limit, text, words};

const NAMES: [&str; 5] = ["values", "parts", "objects", "shapes", "limits"];

fn begin(name: &str) -> String {
    format!("<!-- The {name} below are written by `cargo dev elements` from rust/types/src/ui/elements.json. -->")
}

fn end(name: &str) -> String {
    format!("<!-- End of the {name}. -->")
}

/// The document with each of its tables written anew between the two lines that mark it.
pub fn with_tables(document: &str, data: &Json) -> Result<String, String> {
    let mut found = document.to_owned();
    for name in NAMES {
        let (begin, end) = (begin(name), end(name));
        let once = found.matches(&begin).count() == 1 && found.matches(&end).count() == 1;
        found = match found.split_once(&begin).and_then(|(head, rest)| Some((head, rest.split_once(&end)?.1))) {
            Some((head, tail)) if once => format!("{head}{begin}\n\n{}\n{end}{tail}", table(name, data)),
            _ => return Err(format!("docs/plugins.md needs one line {begin} and, after it, one line {end}")),
        };
    }
    Ok(found)
}

fn number(value: &Json) -> String {
    value.whole().map_or_else(|| value.written(), |whole| thousands(whole, ',', '−'))
}

/// The limits of a number, or of how many there are: "0 to 3", "from 1", "above 0"; empty without any. The largest number of all is no limit worth a word.
pub fn range(data: &Json, field: &Json) -> String {
    let named = |name: &str| field.get(name).and_then(Json::text) == Some("biggest");
    let (least, most) = (limit(data, field, "least"), limit(data, field, "most").filter(|_| !named("most")));
    match (least, most, field.get("above")) {
        (Some(least), Some(most), _) => format!("{} to {}", number(least), number(most)),
        (Some(least), None, _) => format!("from {}", number(least)),
        (None, Some(most), _) => format!("at most {}", number(most)),
        (None, None, Some(above)) => format!("above {}", number(above)),
        _ => String::new(),
    }
}

/// What stands in a field, in words.
fn what(data: &Json, field: &Json) -> String {
    let (of, range) = (text(field, "of"), range(data, field));
    let numbered = |one: &str| match range.split_once(" to ") {
        Some((least, most)) => format!("{one} from {least} to {most}"),
        None => format!("{one} {range}").trim_end().to_owned(),
    };
    let inner = |name: &str| format!("`{}`", name);
    match text(field, "holds") {
        "text" | "button text" => "text".to_owned(),
        "id" => "an id".to_owned(),
        "truth" => "`true` or `false`".to_owned(),
        "number" => numbered("a number"),
        "whole" => numbered("a whole number"),
        "place" => numbered("pixels"),
        "word" => {
            if let Some(called) = data.get("words").and_then(|all| all.get(of)).map(|list| text(list, "called")).filter(|called| !called.is_empty()) {
                return called.to_owned();
            }
            let all: Vec<String> = words(data, of).map(|word| format!("`{word}`")).collect();
            match all.split_last() {
                Some((last, first)) if !first.is_empty() => format!("{} or {last}", first.join(", ")),
                _ => all.concat(),
            }
        }
        "exactly" => format!("`\"{of}\"`"),
        "colour" => "a colour such as `#00ff00`".to_owned(),
        "list" => {
            let each = match of {
                "text" => "texts".to_owned(),
                "number" => "numbers".to_owned(),
                "cell" => "values".to_owned(),
                "part" => "parts".to_owned(),
                name => format!("of {}", inner(name)),
            };
            let list = if each.starts_with("of ") { format!("a list {each}") } else { each };
            if range.is_empty() { list } else { format!("{range} {list}") }
        }
        "numbers" => "`[low, high]`, two numbers".to_owned(),
        "object" => format!("a {}", inner(of)),
        "value" | "cell" => "a value".to_owned(),
        "item" => "a whole number from 1, or text".to_owned(),
        "groups" => "`{\"group\": true}`".to_owned(),
        other => other.to_owned(),
    }
}

/// A field as a cell says it: in brackets where it may be left out, with what counts then in round ones.
fn field(data: &Json, name: &str, field: &Json) -> String {
    let name = if is(field, "needed") { format!("`{name}`") } else { format!("[`{name}`]") };
    let null = field.get("or_null").map(|null| format!(" or `null` {}", null.text().unwrap_or_default()).trim_end().to_owned()).unwrap_or_default();
    let default = field.get("default").map(|default| format!(" (`{}`)", default.text().map_or_else(|| default.written(), str::to_owned))).unwrap_or_default();
    let says = Some(text(field, "says")).filter(|says| !says.is_empty()).map(|says| format!(", {says}")).unwrap_or_default();
    format!("{name}: {}{null}{default}{says}", what(data, field))
}

/// All fields of an element but these.
fn fields(data: &Json, element: &Json, but: &[&str]) -> String {
    fields_of(element).filter(|(name, _)| !but.contains(name)).map(|(name, one)| field(data, name, one)).collect::<Vec<_>>().join("; ")
}

fn kit(element: &Json) -> String {
    Some(text(element, "kit")).filter(|kit| !kit.is_empty()).map(|kit| format!("`{kit}`")).unwrap_or_default()
}

fn table(name: &str, data: &Json) -> String {
    let (head, rows): (&str, Vec<String>) = match name {
        "values" => (
            "| Field | What |\n|---|---|",
            entries(data, &["objects", "value", "fields"])
                .map(|(name, one)| {
                    let whole = field(data, name, one);
                    let (_, what) = whole.split_once(": ").unwrap_or_default();
                    format!("| `{name}` | {what} |")
                })
                .collect(),
        ),
        // Every part may have a tone, which the text above the table says
        "parts" => (
            "| `type` | Kit | Fields |\n|---|---|---|",
            entries(data, &["parts"]).map(|(name, one)| format!("| `{name}` | {} | {} |", kit(one), fields(data, one, &["tone"]))).collect(),
        ),
        "objects" => (
            "| What | Kit | Fields |\n|---|---|---|",
            entries(data, &["objects"])
                .filter(|(name, _)| *name != "value")
                .map(|(name, one)| {
                    let list = |name: &str| one.get(name).and_then(Json::list).map(|all| all.iter().filter_map(Json::text).collect::<Vec<_>>());
                    let what = match (list("either"), list("numbers")) {
                        (Some(either), _) => either.iter().map(|one| format!("a `{one}`")).collect::<Vec<_>>().join(" or "),
                        (_, Some(numbers)) => format!("`[{}]`, numbers", numbers.join(", ")),
                        _ => fields(data, one, &[]),
                    };
                    format!("| `{name}`, {} | {} | {what} |", text(one, "says"), kit(one))
                })
                .collect(),
        ),
        "shapes" => {
            ("| Shape | Kit | Fields |\n|---|---|---|", entries(data, &["shapes"]).map(|(name, one)| format!("| `{name}` | {} | {} |", kit(one), fields(data, one, &[]))).collect())
        }
        _ => (
            "| Limit | Value | What counts |\n|---|---|---|",
            entries(data, &["limits"])
                .filter(|(_, one)| one.get("called").is_some())
                .map(|(_, one)| {
                    let (called, name) = (text(one, "called"), text(one, "name"));
                    let called = if called == name { format!("`{name}`") } else { format!("{called}, `{name}`") };
                    format!("| {called} | {} {} | {} |", one.get("is").map(number).unwrap_or_default(), text(one, "unit"), text(one, "says")).replace("  |", " |")
                })
                .collect(),
        ),
    };
    format!("{head}\n{}\n", rows.join("\n"))
}
