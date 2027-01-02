//! Compares the Market Analyzer's store, prices and page with a book of `tools/answers_market_store.py`, step by step.

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Arc;

use market::proof::folder::Folder;
use market::proof::store::{Run, answer, opening};
use types::Json;

use crate::book;
use crate::otherwise::Otherwise;
use crate::visits::differences;

/// The bytes of a text in base64.
pub fn bytes(text: &str) -> Option<Vec<u8>> {
    const LETTERS: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut found = Vec::new();
    let (mut held, mut bits) = (0_u32, 0);
    for letter in text.bytes().filter(|letter| *letter != b'=') {
        held = (held << 6) | u32::try_from(LETTERS.iter().position(|one| *one == letter)?).ok()?;
        bits += 6;
        if bits >= 8 {
            bits -= 8;
            found.push(u8::try_from((held >> bits) & 0xFF).ok()?);
            held &= (1 << bits) - 1;
        }
    }
    Some(found)
}

/// A question of the book, with what Rust answers.
pub struct Asked<'a> {
    /// The number of its line in the book.
    pub number: usize,
    pub line: &'a Json,
    /// The run that it belongs to.
    pub run: &'a str,
    pub kind: String,
    /// For a file that was opened: what became of it when it was opened for reading alone.
    pub only_read: Option<Json>,
    pub now: Json,
}

/// Plays the book, and hands over each question that it has an answer to, until `one` gives false.
pub fn each(file: &Path, one: &mut dyn FnMut(Asked) -> Result<bool, String>) -> Result<(), String> {
    let folder = Folder::new("market-store")?;
    let (mut run, mut name, null) = (None, String::new(), Json::Null);
    for (number, text) in (2..).zip(&book::lines(file, "market-store")?) {
        let at = |why: String| format!("line {number}, {name}: {why}");
        let line = Json::parse(text).map_err(at)?;
        let word = |name: &str| line.get(name).and_then(Json::text).unwrap_or_default().to_owned();
        if line.get("run").is_some() {
            name = word("run");
            run = Some(Run::new(&line, folder.path()).map_err(|why| format!("line {number}, {name}: {why}"))?);
            continue;
        }
        let (kind, only_read, now) = if line.get("function").is_some() {
            (word("function"), None, answer(&word("function"), line.get("arguments").unwrap_or(&null)).map_err(at)?)
        } else if line.get("opening").is_some() {
            let data = bytes(&word("file")).ok_or_else(|| at("a file that is none".to_owned()))?;
            let (only_read, ours) = opening(&data, &folder.path().join("opened"), Arc::new(files::Disk)).map_err(at)?;
            (format!("opening {}", word("opening")), Some(only_read), ours)
        } else {
            let ours = run.as_mut().ok_or("a step without a run")?.play(&line).map_err(at)?;
            if line.get("answer").is_none() {
                continue;
            }
            let what = word("do");
            (if what.is_empty() { word("ask") } else { format!("page: {what}") }, None, ours)
        };
        if !one(Asked { number, line: &line, run: &name, kind, only_read, now })? {
            break;
        }
    }
    Ok(())
}

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let mut told: BTreeMap<String, (usize, Vec<usize>)> = BTreeMap::new();
    let (mut good, null, mut on_purpose) = (true, Json::Null, Otherwise::of("market-store")?);
    each(file, &mut |asked| {
        let Asked { number, line, run: name, kind, only_read, now } = asked;
        let mut found = Vec::new();
        if let Some(only_read) = &only_read {
            differences(line.get("read_only").unwrap_or(&null), only_read, "read_only", &mut found);
        }
        differences(line.get("answer").unwrap_or(&null), &now, "answer", &mut found);
        crate::newer::but_for_nothing_yet(&mut found);
        on_purpose.taken_out(number, &mut found);
        let (equal, different) = told.entry(kind.clone()).or_default();
        if found.is_empty() {
            *equal += 1;
            return Ok(true);
        }
        different.push(number);
        good = false;
        if show {
            println!("line {number}, {kind}, {name}");
            for (at, why) in found.iter().take(6) {
                println!("    {at}: {why}");
            }
        }
        Ok(!first)
    })?;
    for (kind, (equal, different)) in &told {
        println!("{kind}: {equal} equal");
        if !different.is_empty() {
            println!("  DIFFERENT: {} lines, {}", different.len(), book::first_ten(different.iter()));
        }
    }
    if good && !first {
        on_purpose.told()?;
    }
    Ok(good && !told.is_empty())
}
