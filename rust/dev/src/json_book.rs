//! Compares with a book whose cases are JSON as LeafPeek sends and stores it, and not numbers by their bits: each line is
//! `{"function": …, "case": …, "arguments": {…}, "answer": …}`. An answer is equal when it is the same text, so the order of the fields counts too, and
//! 1 is not 1.0.

use std::collections::BTreeMap;
use std::path::Path;

use types::Json;

use crate::recorded::differences::{Difference, put_from};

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
    compare_but(file, book, &[], answer, show, first)
}

/// `compare` with the places where Rust is to answer otherwise than Python. A case is named there by its function and its name: `evening: after the stop`. Each
/// place has to be in the book, and to differ.
pub fn compare_but(file: &Path, book: &str, wanted: &[Difference], answer: impl Fn(&str, &Json) -> Result<Json, String>, show: bool, first: bool) -> Result<bool, String> {
    let mut met = 0;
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
        let mut python = python.clone();
        if let Some(name) = line.get("case").and_then(Json::text).filter(|_| !wanted.is_empty()) {
            met += put_from(wanted, &format!("{function}: {name}"), arguments, &mut python)?;
        }
        let (python, rust) =
            (python.written(), answer(function, arguments).map_or_else(|why| format!("could not be asked: {why}"), |rust| crate::newer::taken_out(rust).written()));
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
    if !wanted.is_empty() {
        println!("{met} places are to differ from Python and do");
        if met != wanted.len() && !first {
            return Err(format!("{} places are to differ from Python, and the book has {met} of them", wanted.len()));
        }
    }
    Ok(!functions.is_empty() && functions.values().all(|(_, different)| different.is_empty()))
}

#[cfg(test)]
mod tests {
    use std::path::{Path, PathBuf};

    use types::Json;

    /// The text without the spaces between its values, which Python leaves out in the books, and with every letter beyond the plain ones as `\u` and its number, as some of the
    /// books have them and others do not.
    fn compact(text: &str) -> String {
        let (mut out, mut inside, mut after) = (String::with_capacity(text.len()), false, false);
        for letter in text.chars() {
            if !(' '..='~').contains(&letter) {
                letter.encode_utf16(&mut [0; 2]).iter().for_each(|half| out += &format!("\\u{half:04x}"));
            } else if inside || letter != ' ' {
                out.push(letter);
            }
            inside ^= letter == '"' && !after;
            after = inside && letter == '\\' && !after;
        }
        out
    }

    /// `compare` writes Python's answer again before it compares, so a fault in how Rust writes would stand on both sides. Here each line of each book has to
    /// come out as Python wrote it.
    #[test]
    fn every_line_of_the_books_is_written_as_python_wrote_it() -> Result<(), String> {
        let folder = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books");
        let files = std::fs::read_dir(&folder).map_err(|error| error.to_string())?.filter_map(|file| Some(file.ok()?.path()));
        let books: Vec<PathBuf> = files.filter(|file| file.to_string_lossy().trim_end_matches(".gz").ends_with(".jsonl")).collect();
        let (mut lines, mut different) = (0, Vec::new());
        for book in &books {
            for (number, line) in (1..).zip(crate::gzip::text(book)?.lines()) {
                lines += 1;
                if compact(line) != compact(&Json::parse(line)?.written()) {
                    different.push(format!("{} {number}", book.file_name().unwrap_or_default().display()));
                }
            }
        }
        assert!(books.len() > 30 && lines > 10_000, "{} books, {lines} lines", books.len());
        assert!(different.is_empty(), "{} lines: {:?}", different.len(), different.iter().take(20).collect::<Vec<_>>());
        Ok(())
    }
}
