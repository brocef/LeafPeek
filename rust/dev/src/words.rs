//! Compares what the program makes of the words behind `leafpeek` with the book that Python wrote (`tools/answers_words.py`).

use std::path::Path;

use commands::arguments::Value;
use commands::words;
use types::{Json, Object};

use crate::json_book::told_here;

/// Words that Rust is to answer otherwise since Python's last version: `leafpeek recording` has gained `shows`, `find` `describe --needed-by` and `--not-needed`, without which
/// `--category` is no longer required while the words are taken apart. `leafpeek/tests/showing.rs` tests what they do.
const GROWN: [&[&str]; 8] = [
    &["-h"],
    &["--help"],
    &["-hrun"],
    &["recording", "-h"],
    &["recording", "nothing"],
    &["recording", "describe", "a"],
    &["recording", "describe", "a", "--category", "x"],
    &["recording", "describe", "-h"],
];

/// Prints how many rows of words are equal, and the numbers of those that differ. With `first` it stops at the first that does.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = std::fs::read_to_string(file).map_err(|error| format!("{}: {error}", file.display()))?;
    let mut lines = text.split_terminator('\n');
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some("words"), Some(1)) {
        return Err("this is no book \"words\" of format 1".to_string());
    }
    let program = words::program(head.get("leafpeek").and_then(Json::text).unwrap_or_default());
    let (mut equal, mut grown, mut different) = (0, 0, Vec::new());
    for (number, line) in (1..).zip(lines) {
        let line = Json::parse(line).map_err(|why| format!("case {number}: {why}"))?;
        let words = line.get("words").and_then(Json::list).ok_or("a case has no words")?;
        let words: Vec<String> = words.iter().filter_map(Json::text).map(str::to_owned).collect();
        let width = line.get("width").and_then(Json::whole).and_then(|width| usize::try_from(width).ok()).ok_or("a case has no width")?;
        let rust: Json = match program.parse(&words, width) {
            Ok(given) => Object::new().with("given", given.0.iter().fold(Object::new(), |all, (name, value)| all.with(*name, held(value)))).into(),
            Err(exit) => Object::new().with("code", i64::from(exit.code)).with("output", exit.output).with("errors", exit.errors).into(),
        };
        if line.get("answer").is_some_and(|python| *python == rust || told_here(python.written()) == told_here(rust.written())) {
            equal += 1;
            continue;
        }
        if GROWN.iter().any(|known| words == *known) {
            grown += 1;
            continue;
        }
        different.push(number);
        if show {
            let python = line.get("answer").map(Json::written).unwrap_or_default();
            println!("case {number}, {words:?}, width {width}\n  Python {python}\n  Rust   {}", rust.written());
        }
        if first {
            break;
        }
    }
    println!("words: {equal} equal, {grown} that are to differ from Python and do");
    if !different.is_empty() {
        println!("  DIFFERENT: {} of them, {}", different.len(), crate::book::first_ten(different.iter()));
    }
    Ok(equal > 0 && different.is_empty())
}

/// A value as the book holds it.
fn held(value: &Value) -> Json {
    match value {
        Value::Missing => Json::Null,
        Value::Yes(yes) => (*yes).into(),
        Value::Text(text) => text.as_str().into(),
        Value::Whole(number) => Object::new().with("whole", number.to_string()).into(),
        Value::Number(number) => Object::new().with("f64", format!("{:016x}", number.to_bits())).into(),
        Value::Many(many) => many.iter().map(held).collect(),
    }
}
