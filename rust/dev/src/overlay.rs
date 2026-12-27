//! Compares the overlay's layout with the book that Python wrote (`tools/answers_overlay.py`).

use std::collections::{BTreeMap, HashMap};
use std::path::Path;

use types::{Json, Object};

mod hide;

/// What is made once and asked for many cases.
#[derive(Default)]
struct Made {
    hides: HashMap<String, overlay::hide::Hide>,
    patterns: HashMap<(String, bool), python::pattern::Pattern>,
}

/// Prints for each function how many cases are equal, and the numbers of those that differ. With `first` it stops at the first that does.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = std::fs::read_to_string(file).map_err(|error| format!("{}: {error}", file.display()))?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some("overlay"), Some(1)) {
        return Err("this is no book \"overlay\" of format 1".to_string());
    }
    let mut made = Made::default();
    let mut functions: BTreeMap<String, (usize, Vec<usize>)> = BTreeMap::new();
    for (number, line) in (1..).zip(lines) {
        let line = Json::parse(line).map_err(|why| format!("case {number}: {why}"))?;
        let (Some(function), Some(arguments), Some(python)) = (line.get("function").and_then(Json::text), line.get("arguments"), line.get("answer")) else {
            return Err(format!("case {number} lacks function, arguments or answer"));
        };
        let rust = answer(function, arguments, &mut made);
        let cases = functions.entry(function.to_string()).or_default();
        if rust.as_ref() == Ok(python) {
            cases.0 += 1;
            continue;
        }
        cases.1.push(number);
        if show {
            let rust = rust.map_or_else(|why| format!("could not be asked: {why}"), |rust| rust.written());
            let case = line.get("case").map(Json::written).unwrap_or_default();
            println!("case {number}, {function}, {case}\n  given  {}\n  Python {}\n  Rust   {rust}", arguments.written(), python.written());
        }
        if first {
            break;
        }
    }
    for (function, (equal, different)) in &functions {
        println!("{function}: {equal} equal");
        if !different.is_empty() {
            println!("  DIFFERENT: {}", crate::book::first_ten(different.iter()));
        }
    }
    Ok(!functions.is_empty() && functions.values().all(|(_, different)| different.is_empty()))
}

fn answer(function: &str, given: &Json, made: &mut Made) -> Result<Json, String> {
    match function {
        "hide" => hide::hide(given, made),
        "hide_patterns" => hide::patterns(given, made),
        "hide_for_host" => hide::for_host(given),
        "pattern" => hide::pattern(given, made),
        _ => Err("Rust does not know this function".to_string()),
    }
}

fn text<'a>(given: &'a Json, name: &str) -> Result<&'a str, String> {
    given.get(name).and_then(Json::text).ok_or_else(|| format!("no text {name}"))
}

fn truth(given: &Json, name: &str) -> Result<bool, String> {
    given.get(name).and_then(Json::truth).ok_or_else(|| format!("no truth {name}"))
}

fn count(given: &Json, name: &str) -> Result<usize, String> {
    given.get(name).and_then(Json::whole).and_then(|number| usize::try_from(number).ok()).ok_or_else(|| format!("no count {name}"))
}

fn whole(number: usize) -> Json {
    Json::from(i64::try_from(number).unwrap_or(i64::MAX))
}
