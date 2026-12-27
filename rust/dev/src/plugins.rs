//! Compares the host's settings, plugins and their processes with the book that Python wrote (`tools/answers_host_plugins.py`, which says what its lines
//! hold).

mod running;
mod settings;

use std::collections::{BTreeMap, HashMap};
use std::path::Path;

use types::{Json, Object};
use yaml::{Data, Id, Item, Kind};

/// Prints for each function how many cases are equal, and the numbers of those that differ. With `first` it stops at the first that does.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = std::fs::read_to_string(file).map_err(|error| format!("{}: {error}", file.display()))?;
    let mut lines = text.split_terminator('\n');
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some("host-plugins"), Some(1)) {
        return Err("this is no book \"host-plugins\" of format 1".to_string());
    }
    let mut functions: BTreeMap<String, (usize, Vec<usize>)> = BTreeMap::new();
    for (number, line) in (1..).zip(lines) {
        let line = Json::parse(line).map_err(|why| format!("case {number}: {why}"))?;
        let (Some(function), Some(arguments), Some(python)) = (line.get("function").and_then(Json::text), line.get("arguments"), line.get("answer")) else {
            return Err(format!("case {number} lacks function, arguments or answer"));
        };
        let rust = answer(function, arguments);
        let cases = functions.entry(function.to_string()).or_default();
        if rust.as_ref() == Ok(python) {
            cases.0 += 1;
            continue;
        }
        cases.1.push(number);
        if show {
            let rust = rust.map_or_else(|why| format!("could not be asked: {why}"), |rust| rust.written());
            let about = line.get("case").map(Json::written).unwrap_or_default();
            println!("case {number}, {function}, {about}\n  given  {}\n  Python {}\n  Rust   {rust}", arguments.written(), python.written());
        }
        if first {
            break;
        }
    }
    for (function, (equal, different)) in &functions {
        println!("{function}: {equal} equal");
        if !different.is_empty() {
            println!("  DIFFERENT: {} of them, {}", different.len(), crate::book::first_ten(different.iter()));
        }
    }
    Ok(!functions.is_empty() && functions.values().all(|(_, different)| different.is_empty()))
}

fn answer(function: &str, given: &Json) -> Result<Json, String> {
    match function {
        "yaml" => yaml_round(given),
        "declarations" => settings::declarations(given),
        "groups" => settings::groups(given),
        "excerpt" => settings::excerpt(given),
        "parse" => settings::parse(given),
        "file" => settings::file(given),
        "manifests" => running::manifests(given),
        "drawing" => running::drawing(given),
        "plugins" => running::plugins(given),
        _ => Err("Rust does not know this function".to_string()),
    }
}

fn text<'a>(given: &'a Json, name: &str) -> Result<&'a str, String> {
    given.get(name).and_then(Json::text).ok_or_else(|| format!("no text {name}"))
}

fn yaml_round(given: &Json) -> Result<Json, String> {
    let text = text(given, "text")?;
    let width = given.get("width").and_then(Json::whole).and_then(|width| usize::try_from(width).ok()).ok_or("no width")?;
    Ok(match yaml::load(text) {
        Ok(data) => {
            let answer = Object::new().with("holds", held(&data, data.root, &mut HashMap::new()));
            let half_letters = text.contains("\\u") || text.contains("\\U");
            // Python cannot write a whole number of too many digits
            let too_long = data.items.iter().any(|item| matches!(item, Item::Whole(whole) if whole.too_long()));
            let written = || if too_long { Object::new().with("error", "ValueError").into() } else { Json::from(yaml::dump(&data, data.root, width)) };
            if half_letters { answer } else { answer.with("written", written()) }.into()
        }
        Err(error) if matches!(error.kind, Kind::NotRead | Kind::Deep) => Object::new().with("error", error.name).into(),
        Err(error) => Object::new()
            .with("error", error.name)
            .with("text", error.text)
            .with("problem", error.problem.map_or(Json::Null, Json::from))
            .with("line", error.line.and_then(|line| i64::try_from(line).ok()).map_or(Json::Null, Json::from))
            .into(),
    })
}

/// A value from YAML as the book holds it.
fn held(data: &Data, id: Id, seen: &mut HashMap<Id, i64>) -> Json {
    let one = |name: &str, value: String| Object::new().with(name, value).into();
    match data.get(id) {
        Item::Null => Json::Null,
        Item::Bool(value) => Json::Bool(*value),
        Item::Text(value) => value.as_str().into(),
        Item::Whole(value) => one("whole", if value.too_long() { "too long".to_string() } else { value.to_string() }),
        Item::Float(value) => one("f64", if value.is_nan() { "nan".to_string() } else { format!("{:016x}", value.to_bits()) }),
        Item::Date(value) => one("date", value.to_string()),
        Item::DateTime(value) => one("time", value.to_string()),
        holds => {
            if let Some(&number) = seen.get(&id) {
                return Object::new().with("again", number).into();
            }
            let number = i64::try_from(seen.len()).unwrap_or(i64::MAX);
            seen.insert(id, number);
            if let Item::List(items) = holds {
                let items: Vec<Json> = items.iter().map(|&item| held(data, item, seen)).collect();
                return Object::new().with("list", number).with("of", items).into();
            }
            let pairs: Vec<Json> = data.pairs(id).iter().map(|&(name, value)| Json::List(vec![held(data, name, seen), held(data, value, seen)])).collect();
            Object::new().with("map", number).with("of", pairs).into()
        }
    }
}
