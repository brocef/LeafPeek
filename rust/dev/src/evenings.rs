//! Compares the Market Analyzer with its book of evenings (`tools/answers_market.py`), or that of hard ones (`tools/answers_market_held.py`): what it draws and what it writes after every message.

use std::collections::BTreeMap;
use std::path::Path;

use market::proof::evening::Evening;
use types::{Json, Object};

use crate::book;
use crate::visits::differences;

pub const DRAWN: [&str; 6] = ["shapes", "panel", "explains", "web_panel", "overview", "data"];

/// Evenings that Rust answers otherwise, and why that is right.
const OTHERWISE: [(&str, &str); 1] = [(
    "test_market_failed_write.py::test_a_visit_that_can_never_be_stored_holds_up_no_other",
    "a price of 2 to the power of 70, which no reader gives and no whole number of Rust holds: the row counts as one that does not read, so the visit is stored without it",
)];

/// An evening while it is played.
struct Playing {
    name: String,
    evening: Evening,
    /// The parts of the last drawing, as Python has them.
    drawn: Object,
}

impl Playing {
    /// What differs after a step.
    fn step(&mut self, line: &Json) -> Result<Vec<(String, String)>, String> {
        let at = line.get("at").and_then(Json::number).ok_or("no time")?;
        self.evening.hold(line.get("held").and_then(Json::text))?;
        let gave = self.evening.answer(at, line.get("message").ok_or("no message")?)?;
        let mut found = Vec::new();
        match (line.get("draw").and_then(Json::object), &gave) {
            (None, None) => {}
            (None, Some(_)) => found.push(("draw".to_owned(), "Python draws nothing".to_owned())),
            (Some(_), None) => found.push(("draw".to_owned(), "Rust draws nothing".to_owned())),
            (Some(draw), Some(gave)) => {
                self.drawn.update(draw.clone());
                for name in DRAWN {
                    let part = |of: Option<&Json>| of.cloned().unwrap_or(Json::Null);
                    differences(&part(self.drawn.get(name)), &part(gave.get(name)), name, &mut found);
                }
            }
        }
        let log: Json = self.evening.log().into();
        if let Some(python) = line.get("log") {
            differences(python, &log, "log", &mut found);
        }
        let database = self.evening.changes()?;
        differences(line.get("database").unwrap_or(&Json::Null), &database, "database", &mut found);
        Ok(found)
    }
}

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let (mut evenings, mut equal, mut steps) = (0, 0, 0);
    // By the part that differs first: how many evenings, and the first of them
    let mut parts: BTreeMap<String, (usize, usize)> = BTreeMap::new();
    let mut playing: Option<Playing> = None;
    for (number, text) in (2..).zip(&book::lines(file, "market").or_else(|_| book::lines(file, "market-held"))?) {
        let line = Json::parse(text).map_err(|why| format!("line {number}: {why}"))?;
        if let Some(name) = line.get("evening").and_then(Json::text) {
            equal += usize::from(playing.take().is_some());
            if let Some((_, why)) = OTHERWISE.iter().find(|(one, _)| *one == name) {
                println!("left out, {name}: {why}");
                continue;
            }
            evenings += 1;
            let evening = Evening::new(&line).map_err(|why| format!("line {number}, {name}: {why}"))?;
            playing = Some(Playing { name: name.to_owned(), evening, drawn: Object::new() });
            continue;
        }
        let Some(one) = &mut playing else { continue }; // the evening differs already: what follows says nothing more
        let found = one.step(&line).unwrap_or_else(|why| vec![("the step".to_owned(), why)]);
        steps += 1;
        let Some((part, _)) = found.first() else { continue };
        let part = part.split(['.', '[']).next().unwrap_or(part).to_owned();
        parts.entry(part).or_insert((0, number)).0 += 1;
        if show {
            println!("line {number} {}", one.name);
            for (at, why) in found.iter().take(8) {
                println!("    {at}: {why}");
            }
        }
        playing = None;
        if first {
            break;
        }
    }
    equal += usize::from(playing.is_some());
    println!("{equal} of {evenings} evenings equal, {steps} steps played");
    for (part, (many, line)) in &parts {
        println!("  DIFFERENT: {part} first in {many}, from line {line}");
    }
    Ok(parts.is_empty() && evenings > 0)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// After `test_no_verdict_is_made_or_kept_from_prices_that_could_not_be_read`: an evening of the book with a verdict beside a description, played on a file that another
    /// program holds at first.
    #[test]
    fn no_verdict_is_made_or_kept_from_prices_that_could_not_be_read() -> Result<(), String> {
        const VERDICT: &str = "Cost to make";
        let file = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/market.jsonl.gz");
        let all = book::lines(&file, "market")?;
        let start =
            all.iter().position(|line| line.starts_with(r#"{"evening":"test_market_scroll_overlay.py::test_the_other_rows_labels_are_unchanged""#)).ok_or("no such evening")?;
        let mut lines = all.iter().skip(start);
        let mut first = Json::parse(lines.next().ok_or("no evening")?)?.object().cloned().ok_or("no object")?;
        first.set("refuses", Json::Null); // on a file of its own, as in the book `market-held`
        let mut evening = Evening::new(&first.into())?;
        let pictures: Vec<&String> = lines.take(2).collect();
        let mut play = |held: Option<&str>, later: u32| -> Result<String, String> {
            evening.hold(held)?;
            let mut drawn = String::new();
            for picture in &pictures {
                let line = Json::parse(&picture.replace("1000000.", &format!("{}.", 1_000_000 + later)))?;
                let at = line.get("at").and_then(Json::number).ok_or("no time")?;
                drawn = evening.answer(at, line.get("message").ok_or("no message")?)?.map(|drawn| drawn.written()).unwrap_or_default();
            }
            Ok(drawn)
        };
        let unread = play(Some("begin exclusive"), 0)?;
        assert!(unread.contains("database is locked") && !unread.contains(VERDICT) && !unread.contains("no price seen"), "{unread}");
        let read = play(None, 11)?;
        assert!(read.contains(VERDICT) && !read.contains("database is locked"), "{read}");
        Ok(())
    }
}
