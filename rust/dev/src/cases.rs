//! Compares a book whose arguments and answers are plain JSON with what Rust answers: one line for each function, and the numbers of the cases that differ.

use std::collections::BTreeMap;
use std::path::Path;

use types::{Json, Object};

use crate::json_book::told_here;

/// A case that this system answers otherwise, as it should: its function, its name in the book, and that answer. Any other answer differs, Python's too.
pub type Otherwise = (&'static str, &'static str, &'static str);

/// `book`: the name that the book's first line must have. `otherwise`: every one of them has to be in the book. `answer`: what Rust answers, by the function's name and its arguments. With `first` it stops
/// at the first case that differs.
pub fn compare(file: &Path, book: &str, answer: impl Fn(&str, &Json) -> Result<Json, String>, otherwise: &[Otherwise], show: bool, first: bool) -> Result<bool, String> {
    let text = std::fs::read_to_string(file).map_err(|error| format!("{}: {error}", file.display()))?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some(book), Some(1)) {
        return Err(format!("this is no book \"{book}\" of format 1"));
    }
    let mut functions: BTreeMap<String, (usize, Vec<usize>)> = BTreeMap::new();
    let mut left: Vec<&Otherwise> = otherwise.iter().collect();
    for (number, line) in (1..).zip(lines) {
        let line = Json::parse(line).map_err(|why| format!("case {number}: {why}"))?;
        let (Some(function), Some(arguments), Some(python)) = (line.get("function").and_then(Json::text), line.get("arguments"), line.get("answer")) else {
            return Err(format!("case {number} lacks function, arguments or answer"));
        };
        let its = left.iter().position(|(its, case, _)| *its == function && line.get("case").and_then(Json::text) == Some(case));
        let here = its.map(|place| Json::parse(left.remove(place).2)).transpose()?;
        let python = here.as_ref().unwrap_or(python);
        let rust = answer(function, &whole(arguments));
        let cases = functions.entry(function.to_string()).or_default();
        if rust.as_ref().is_ok_and(|rust| rust == python || told_here(rust.written()) == told_here(python.written())) {
            // the second, since NaN is not even equal to itself
            cases.0 += 1;
            continue;
        }
        cases.1.push(number);
        if show {
            let rust = rust.map_or_else(|why| format!("could not be asked: {why}"), |rust| rust.written());
            let name = line.get("case").map(Json::written).unwrap_or_default();
            println!("case {number}, {function}, {name}\n  given  {}\n  Python {}\n  Rust   {rust}", arguments.written(), python.written());
        }
        if first {
            break;
        }
    }
    for (function, (equal, different)) in &functions {
        println!("{function}: {equal} equal");
        if !different.is_empty() {
            println!("  DIFFERENT, {}: {}", different.len(), crate::book::first_ten(different.iter()));
        }
    }
    for (function, case, _) in left.iter().filter(|_| !first) {
        println!("{function}, {case}: this system answers it otherwise, and it is not in the book");
    }
    Ok((first || left.is_empty()) && !functions.is_empty() && functions.values().all(|(_, different)| different.is_empty()))
}

/// The same with each `{"runs": [["GET /", 1], ["a", 65000]]}` as the text that it stands for.
fn whole(what: &Json) -> Json {
    match what {
        Json::List(list) => list.iter().map(whole).collect(),
        Json::Object(object) => match object.get("runs").and_then(Json::list) {
            Some(runs) => runs.iter().map(run).collect::<String>().into(),
            None => Json::Object(object.iter().map(|(name, value)| (name, whole(value))).collect::<Object>()),
        },
        _ => what.clone(),
    }
}

fn run(one: &Json) -> String {
    match one.list() {
        Some([text, count]) => text.text().unwrap_or_default().repeat(count.whole().and_then(|count| count.try_into().ok()).unwrap_or(0)),
        _ => String::new(),
    }
}
