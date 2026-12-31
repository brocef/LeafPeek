//! Compares what the program makes of the words behind `leafpeek` with the book that Python wrote (`tools/answers_words.py`).

use std::path::Path;

use commands::arguments::{Argument, Parser, Value};
use commands::words;
use types::{Json, Object};

use crate::json_book::told_here;

/// What a minute of recording takes, in the help of `leafpeek run`: Python kept 4 looks a second, Rust keeps 5 (the epic's `spec/wanted-differences.md`).
const A_MINUTE: (&str, &str) = ("300 MB", "375 MB");

/// A command of Python's LeafPeek that is gone: the overlay for a page is a program of its own (`rust/overlay-program`), and nobody used the one on standard input.
pub const GONE: &str = "overlay";
const GONE_HELP: &str = "Show on top of the game what a host somewhere else sends on standard input, or with --page what a page in your browser reads";

/// The program with the gone command in its place behind `run`, for the texts that list all commands. So nothing else in them can differ unseen, line breaks included.
fn with_the_gone_command(mut program: Parser) -> Parser {
    for place in program.arguments.iter_mut().filter(|argument| !argument.commands.is_empty()) {
        let mut commands = std::mem::take(&mut place.commands);
        commands.insert(1, Parser::new(&format!("leafpeek {GONE}"), GONE, GONE_HELP, Vec::new()));
        *place = Argument::commands("command", "<command>", false, commands);
    }
    program
}

/// Prints how many rows of words are equal, and the numbers of those that differ. With `first` it stops at the first that does.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = std::fs::read_to_string(file).map_err(|error| format!("{}: {error}", file.display()))?;
    let mut lines = text.split_terminator('\n');
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some("words"), Some(1)) {
        return Err("this is no book \"words\" of format 1".to_string());
    }
    let program = words::program(head.get("leafpeek").and_then(Json::text).unwrap_or_default());
    let as_python = with_the_gone_command(program.clone());
    let (mut equal, mut gone, mut different) = (0, 0, Vec::new());
    for (number, line) in (1..).zip(lines) {
        let line = Json::parse(line).map_err(|why| format!("case {number}: {why}"))?;
        let words = line.get("words").and_then(Json::list).ok_or("a case has no words")?;
        let words: Vec<String> = words.iter().filter_map(Json::text).map(str::to_owned).collect();
        let width = line.get("width").and_then(Json::whole).and_then(|width| usize::try_from(width).ok()).ok_or("a case has no width")?;
        if words.first().is_some_and(|word| word == GONE) && matches!(program.parse(&words, width), Err(exit) if exit.code == 2 && exit.output.is_empty()) {
            gone += 1;
            continue;
        }
        let rust: Json = match as_python.parse(&words, width) {
            Ok(given) => Object::new().with("given", given.0.iter().fold(Object::new(), |all, (name, value)| all.with(*name, held(value)))).into(),
            Err(exit) => Object::new().with("code", i64::from(exit.code)).with("output", exit.output).with("errors", exit.errors).into(),
        };
        let python = line.get("answer").map(|python| python.written().replace(A_MINUTE.0, A_MINUTE.1));
        if python.is_some_and(|python| python == rust.written() || told_here(python) == told_here(rust.written())) {
            equal += 1;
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
    println!("words: {equal} equal; {gone} of `leafpeek {GONE}`, which is refused now: it is a program of its own");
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
