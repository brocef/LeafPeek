//! Compares the host with the book that Python wrote (`tools/answers_host_loop.py`): the JSON that comes in and goes out, and what the host, the overlay's
//! screen and the collector answer.

mod collecting;

use std::collections::BTreeMap;
use std::path::Path;

use types::{Json, Object};

/// Prints for each function how many cases are equal, and the numbers of those that differ. With `first` it stops at the first that does.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = std::fs::read_to_string(file).map_err(|error| format!("{}: {error}", file.display()))?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some("host-loop"), Some(1)) {
        return Err("this is no book \"host-loop\" of format 1".to_string());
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
            println!(
                "case {number}, {function}, {}\n  given  {}\n  Python {}\n  Rust   {rust}",
                line.get("case").map(Json::written).unwrap_or_default(),
                arguments.written(),
                python.written()
            );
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

fn answer(function: &str, given: &Json) -> Result<Json, String> {
    match function {
        "read_json" => read_json(given),
        "collecting" => collecting::run(given),
        _ => Err("Rust does not know this function".to_string()),
    }
}

/// The bytes that a text in hexadecimal digits stands for.
fn bytes(digits: &str) -> Option<Vec<u8>> {
    (0..digits.len()).step_by(2).map(|at| u8::from_str_radix(digits.get(at..at + 2)?, 16).ok()).collect()
}

fn read_json(given: &Json) -> Result<Json, String> {
    let content = given.get("content").and_then(Json::text).and_then(bytes).ok_or("no content")?;
    let found = if given.get("strict") == Some(&Json::Bool(true)) { Json::parse_strictly(&content) } else { Json::parse_bytes(&content) };
    Ok(match found {
        Err(why) => Object::new().with("error", why).into(),
        Ok(found) => {
            // Python's text can hold half a letter as it is, where Rust's has its number after a backslash. So the text is written once more, in ASCII
            let letters = Json::from(found.written_in_letters()).written();
            Object::new().with("written", found.written()).with("in_letters", letters).with("repr", found.repr()).into()
        }
    })
}
