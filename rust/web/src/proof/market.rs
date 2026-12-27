//! The lines of the Market Analyzer's book (`tools/answers_market_store.py`): its lines follow each other, so what a run has done so far is kept here.

use std::cell::{Cell, RefCell};
use std::path::Path;
use std::sync::Arc;

use files::Memory;
use market::proof::store::{Run, answer, opening};
use types::Json;

use super::Compared;

thread_local! {
    static IS_ITS_BOOK: Cell<bool> = const { Cell::new(false) };
    static RUN: RefCell<Option<Run>> = const { RefCell::new(None) };
}

fn same(one: &Json, other: &Json) -> bool {
    match (one, other) {
        (Json::List(one), Json::List(other)) => one.len() == other.len() && one.iter().zip(other).all(|(one, other)| same(one, other)),
        (Json::Object(one), Json::Object(other)) => {
            let within = |one: &types::Object, other: &types::Object| one.iter().all(|(name, its)| same(its, other.get(name).unwrap_or(&Json::Null)));
            within(one, other) && within(other, one)
        }
        _ => one == other || one.number().is_some_and(|number| other.number() == Some(number)),
    }
}

fn bytes(text: &str) -> Option<Vec<u8>> {
    const LETTERS: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let place = |letter: &u8| LETTERS.iter().position(|one| one == letter).and_then(|place| u32::try_from(place).ok());
    let letters: Vec<u32> = text.trim_end_matches('=').as_bytes().iter().map(place).collect::<Option<_>>()?;
    let whole = |four: &[u32]| {
        let held = four.iter().fold(0, |held, one| (held << 6) | one) << (6 * (4 - four.len()));
        held.to_be_bytes().into_iter().skip(1).take(four.len() - 1).collect::<Vec<_>>()
    };
    Some(letters.chunks(4).flat_map(whole).collect())
}

/// What became of a line, and None for a line of another book. The first line of a book says whose it is.
pub fn compare(line: &str) -> Option<Result<Compared, String>> {
    if line.starts_with("{\"book\"") {
        IS_ITS_BOOK.set(line.contains("\"market-store\""));
    }
    IS_ITS_BOOK.get().then(|| Json::parse(line).and_then(|line| compared(&line)))
}

fn compared(line: &Json) -> Result<Compared, String> {
    let word = |name: &str| line.get(name).and_then(Json::text).unwrap_or_default().to_owned();
    let null = Json::Null;
    let expected = line.get("answer").unwrap_or(&null).clone();
    let mut function = word("function");
    let told = |function: String, verdict| Compared { function, verdict, off: 0.0, answer: Ok(serde_json::Value::Null) };
    let ours = if !function.is_empty() {
        answer(&function, line.get("arguments").unwrap_or(&null))?
    } else if line.get("book").is_some() {
        return Ok(told("head".to_owned(), "equal"));
    } else if line.get("opening").is_some() {
        function = "opening".to_owned();
        let data = bytes(&word("file")).ok_or("a file that is none")?;
        opening(&data, Path::new("/data"), Arc::new(Memory::new(|| 0.0)))?.1 // the commands that only read the file are no part of a page
    } else if line.get("run").is_some() {
        // A store that is only read is opened from a disk
        let only_read = line.get("read_only").and_then(Json::truth) == Some(true);
        RUN.set(if only_read { None } else { Some(Run::new(line, Path::new("/"))?) });
        return Ok(told("run".to_owned(), "equal"));
    } else {
        function = Some(word("ask")).filter(|name| !name.is_empty()).unwrap_or_else(|| format!("page {}", word("do")));
        let Some(ours) = RUN.with_borrow_mut(|run| run.as_mut().map(|run| run.play(line))) else { return Ok(told(function, "not asked")) };
        let ours = ours?;
        if line.get("answer").is_none() {
            return Ok(told("step".to_owned(), "equal"));
        }
        ours
    };
    let verdict = if same(&expected, &ours) { "equal" } else { "different" };
    Ok(Compared { function, verdict, off: 0.0, answer: serde_json::from_str(&ours.written()).map_err(|error| error.to_string()) })
}
