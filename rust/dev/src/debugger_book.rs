//! `leafpeek-dev debugger-book`: the book `rust/books/debugger-pictures.jsonl.gz`, which holds what the Debugger in Rust draws from pictures between two looks. Its
//! older book, `debugger.jsonl`, has none. The Debugger in TypeScript is held to both (`plugins/test/debugger-book.test.ts`), and this file goes with the one in Rust.
//!
//! **Four parts.** The runs of the older book, each state first as a picture between and then as a look. Runs in which a look lacks what the picture before it had.
//! The runs of `rust/debugger/tests/pictures_between.rs`, and of the two tests in `rust/dev/tests/pace.rs` that look at the Debugger. And the scene of `hidden.jsonl.gz`.
//!
//! **Its form** is that of the older book, but each answer is whole, and in the forms that a plugin sends today: as the core hands it on. Only `explains` is the
//! plugin's own, since the core keeps less of it.

use std::path::Path;

use host::plugins::Drawing;
use types::{Json, Object};

use crate::gzip;
use crate::making::repository::Repository;
use crate::played::form::change;
use crate::small_plugins::{Send, as_told, begun, changed, difference, plain, unpacked};

pub const HELP: &str = "leafpeek-dev debugger-book <book.jsonl.gz> [--show] [--first]
    The same for the book of what the Debugger draws from pictures between two looks.
leafpeek-dev debugger-book write
    Writes that book, `rust/books/debugger-pictures.jsonl.gz`, with what the Debugger in Rust draws. It is the same each time.
leafpeek-dev debugger-book show <line>
    What the Debugger in Rust answers to this line of `rust/books/debugger.jsonl`, in the forms that a plugin sends today. That book has only a checksum of many answers.";

const BOOK: &str = "debugger pictures";

// Only its makers of pictures, so that the tests and the book tell the Debugger the same
#[path = "../../debugger/tests/made/mod.rs"]
mod made;
mod runs;

/// A plugin's messages from its start on. A number that no text can hold stands by its bits, as in the older book.
struct Run {
    name: String,
    messages: Vec<Json>,
}

/// The Debugger's answer as the core hands it on, or null where it says nothing.
fn answer(send: &mut Send, message: &Json) -> Result<Json, String> {
    let Some(drawn) = send(&as_told(&unpacked(message)))?.pop() else { return Ok(Json::Null) };
    let Json::Object(mut drawing) = Drawing::of(&drawn, &groups()?)?.to_json() else { return Err("the drawing is no object".to_owned()) };
    // The core names these also where the plugin says nothing of them, and the plugin kit does not
    for name in ["web_panel", "overview"] {
        if drawing.get(name).is_some_and(Json::is_null) {
            drawing.remove(name);
        }
    }
    // Of what a row explains the core hands on the row alone
    drawing.remove("explains");
    if let Some(explains) = drawn.get("explains") {
        drawing.set("explains", explains.clone());
    }
    let mut told = Object::new().with("type", "draw");
    told.update(drawing);
    told.set("data", Json::Null);
    Ok(plain(&told.into(), false))
}

fn groups() -> Result<Vec<host::settings::Group>, String> {
    thread_local! {
        static FOUND: Result<Vec<host::settings::Group>, String> = crate::through_overlay::groups_of("debugger");
    }
    FOUND.with(Clone::clone)
}

fn is_state(message: &Json) -> bool {
    matches!(message.get("type").and_then(Json::text), Some("state" | "now"))
}

/// The older book's lines: each run's name and its message, whole. The first line of the file is its head, so these begin with line 2.
fn older(top: &Path) -> Result<Vec<(String, Json)>, String> {
    let file = top.join("rust/books/debugger.jsonl");
    let text = std::fs::read_to_string(&file).map_err(|error| files::said(&error, &file))?;
    let mut state = Json::Null;
    let one = |line: &str| {
        let line = Json::parse(line)?;
        let (Some(run), Some(given)) = (line.get("run").and_then(Json::text), line.get("given")) else { return Err("a line lacks run or given".to_owned()) };
        let given = changed(&state, given)?;
        if is_state(&given) {
            state = given.clone();
        }
        Ok((run.to_owned(), given))
    };
    text.lines().skip(1).map(one).collect()
}

/// The book: a state as what changed since the last one, and an answer likewise.
fn book(runs: &[Run]) -> Result<String, String> {
    let messages: usize = runs.iter().map(|run| run.messages.len()).sum();
    // With the counts, so that a book of which the end is missing is not taken for a whole one
    let head = Object::new().with("book", BOOK).with("format", 1).with("runs", runs.len() as i64).with("messages", messages as i64);
    let mut lines = vec![Json::from(head).written()];
    let (mut state, mut last) = (Json::Null, Json::Null);
    for run in runs {
        let mut send = begun()?;
        for message in &run.messages {
            let now = answer(&mut send, message).map_err(|why| format!("{}: {why}", run.name))?;
            let given = if is_state(message) { change(&state, message) } else { message.clone() };
            let told = if now.is_null() { Json::Null } else { change(&last, &now) };
            lines.push(Json::from(Object::new().with("run", run.name.as_str()).with("given", given).with("answer", told)).written());
            if is_state(message) {
                state = message.clone();
            }
            if !now.is_null() {
                last = now;
            }
        }
    }
    lines.push(String::new());
    Ok(lines.join("\n"))
}

/// Plays the book again and compares every answer.
fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = gzip::text(file)?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some(BOOK), Some(1)) {
        return Err(format!("this is no book \"{BOOK}\" of format 1"));
    }
    let (mut run, mut send) = (String::new(), begun()?);
    let (mut state, mut last) = (Json::Null, Json::Null);
    let mut there = [("runs", 0), ("messages", 0)];
    let (mut equal, mut looks, mut between, mut different) = (0, 0, 0, Vec::<String>::new());
    for (number, line) in (2..).zip(lines) {
        let line = Json::parse(line).map_err(|why| format!("line {number}: {why}"))?;
        let (Some(name), Some(given), Some(expected)) = (line.get("run").and_then(Json::text), line.get("given"), line.get("answer")) else {
            return Err(format!("line {number} lacks run, given or answer"));
        };
        if name != run {
            (run, send) = (name.to_owned(), begun()?);
            there[0].1 += 1;
        }
        there[1].1 += 1;
        let message = changed(&state, given)?;
        if is_state(&message) {
            state = message.clone();
        }
        match message.get("look").and_then(Json::truth) {
            Some(true) => looks += 1,
            Some(false) => between += 1,
            None => {}
        }
        if !expected.is_null() {
            last = changed(&last, expected)?;
        }
        let expected = if expected.is_null() { &Json::Null } else { &last };
        let why = match answer(&mut send, &message) {
            Ok(now) => difference(("book", "Rust"), expected, &now, ""),
            Err(why) => Some(format!("could not be asked: {why}")),
        };
        let Some(why) = why else {
            equal += 1;
            continue;
        };
        if show {
            println!("line {number}, {run}: {why}");
        }
        if different.last() != Some(&run) {
            different.push(run.clone());
        }
        if first {
            println!("{BOOK}: {run} differs");
            return Ok(false);
        }
    }
    for (name, there) in there {
        let told = head.get(name).and_then(Json::whole).ok_or_else(|| format!("the first line does not say how many {name} there are"))?;
        if told != there {
            return Err(format!("the first line tells of {told} {name}, and there are {there}: a part is missing"));
        }
    }
    println!("{BOOK}: {equal} answers equal, {} runs differ; {looks} looks and {between} pictures between", different.len());
    different.iter().take(20).for_each(|run| println!("  DIFFERENT: {run}"));
    Ok(equal > 0 && different.is_empty())
}

pub fn run(words: &[String]) -> Result<bool, String> {
    let top = || Ok::<_, String>(Repository::own().map_err(|refusal| format!("debugger-book: {refusal}"))?.top().to_owned());
    match words.iter().map(String::as_str).collect::<Vec<_>>().as_slice() {
        ["write"] => {
            let top = top()?;
            let text = book(&runs::all(&top)?)?;
            let (packed, file) = (gzip::packed_text(&text), top.join("rust/books/debugger-pictures.jsonl.gz"));
            std::fs::write(&file, &packed).map_err(|error| files::said(&error, &file))?;
            println!("{} messages, {} bytes, {} unpacked", text.lines().count() - 1, packed.len(), text.len());
            Ok(true)
        }
        ["show", line] => {
            let lines = older(&top()?)?;
            let at = line
                .parse::<usize>()
                .ok()
                .and_then(|line| line.checked_sub(2))
                .filter(|at| *at < lines.len())
                .ok_or_else(|| format!("no line {line}: 2 is the first and {} the last", lines.len() + 1))?;
            let Some((run, _)) = lines.get(at) else { return Err("no such line".to_owned()) };
            let (mut send, mut last) = (begun()?, Json::Null);
            for (_, message) in lines.iter().take(at + 1).filter(|(name, _)| name == run) {
                last = answer(&mut send, message)?;
            }
            println!("{}", last.written());
            Ok(true)
        }
        [file, flags @ ..] if flags.iter().all(|flag| ["--show", "--first"].contains(flag)) => compare(Path::new(file), flags.contains(&"--show"), flags.contains(&"--first")),
        _ => Err(HELP.to_owned()),
    }
}
