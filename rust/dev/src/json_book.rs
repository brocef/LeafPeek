//! Compares with a book whose cases are JSON as LeafPeek sends and stores it, and not numbers by their bits: each line is
//! `{"function": …, "case": …, "arguments": {…}, "answer": …}`. An answer is equal when it is the same text, so the order of the fields counts too, and
//! 1 is not 1.0.

use std::collections::BTreeMap;
use std::path::Path;

use types::Json;

/// An answer as it is compared. The books were made on a Mac. On Windows both sides are compared with `/` for each `\` of a path, however often JSON within
/// a text has doubled it, and without the system's own words for an error, `FileExistsError: [Errno 17] File exists`, of which only the bracket stays.
/// Files of text end their lines with `\r\n` there, from Python and Rust alike, and are compared without the `\r`.
pub fn told_here(answer: String) -> String {
    if !cfg!(windows) {
        return answer;
    }
    let answer = [r"\\\\\\\\", r"\\\\", r"\\"].iter().fold(answer.replace(r"\r\n", r"\n"), |text, doubled| text.replace(doubled, "/"));
    let mut pieces = answer.split("Error: [");
    let mut told = pieces.next().unwrap_or_default().to_owned();
    for piece in pieces {
        told.truncate(told.trim_end_matches(|letter: char| letter.is_ascii_alphabetic()).len());
        told += "[an error]";
        told += piece.split_once(": ").map_or(piece, |(_, rest)| rest);
    }
    told
}

/// Whether two texts are the same as they are compared.
pub fn same_here(python: &str, rust: &str) -> bool {
    let told = |text: &str| told_here(Json::from(text).written());
    python == rust || told(python) == told(rust)
}

/// Prints for each function how many cases are equal, and the numbers of those that differ. With `first` it stops at the first that does.
pub fn compare(file: &Path, book: &str, answer: impl Fn(&str, &Json) -> Result<Json, String>, show: bool, first: bool) -> Result<bool, String> {
    let text = crate::gzip::text(file)?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some(book), Some(1)) {
        return Err(format!("this is no book \"{book}\" of format 1"));
    }
    let mut functions: BTreeMap<String, (usize, Vec<usize>)> = BTreeMap::new();
    for (number, line) in (1..).zip(lines) {
        let line = Json::parse(line).map_err(|why| format!("case {number}: {why}"))?;
        let (Some(function), Some(arguments), Some(python)) = (line.get("function").and_then(Json::text), line.get("arguments"), line.get("answer")) else {
            return Err(format!("case {number} lacks function, arguments or answer"));
        };
        let (python, rust) = (python.written(), answer(function, arguments).map_or_else(|why| format!("could not be asked: {why}"), |rust| rust.written()));
        let cases = functions.entry(function.to_owned()).or_default();
        if rust == python || told_here(rust.clone()) == told_here(python.clone()) {
            cases.0 += 1;
            continue;
        }
        cases.1.push(number);
        if show {
            let name = line.get("case").map(Json::written).unwrap_or_default();
            println!("case {number}, {function}, {name}\n  given  {}\n  Python {python}\n  Rust   {rust}", arguments.written());
        }
        if first {
            break;
        }
    }
    for (function, (equal, different)) in &functions {
        println!("{function}: {equal} equal");
        if !different.is_empty() {
            println!("  DIFFERENT ({}): {}", different.len(), crate::book::first_ten(different.iter()));
        }
    }
    Ok(!functions.is_empty() && functions.values().all(|(_, different)| different.is_empty()))
}
