//! Compares the Market Analyzer with its book of evenings (`tools/answers_market.py`), or that of hard ones (`tools/answers_market_held.py`): what it draws and what it writes after every message.
//!
//! They are played without what an NPC shop pays, which version 0.3 did not know. Each evening of the first book that shows the player's own shop is played with it
//! too, beside the first (`npc_prices`).

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;
use std::rc::Rc;

use market::proof::evening::Evening;
use types::{Json, Object};

use crate::book;
use crate::npc_prices::{self, Rows, Seen};
use crate::shops_left::ShopsLeft;
use crate::through_overlay::{Way, some_went};
use crate::visits::differences;

pub const DRAWN: [&str; 6] = ["shapes", "panel", "explains", "web_panel", "overview", "data"];

/// Evenings that Rust answers otherwise, and why that is right.
const OTHERWISE: [(&str, &str); 5] = [
    (
        "test_market_failed_write.py::test_a_visit_that_can_never_be_stored_holds_up_no_other",
        "a price of 2 to the power of 70, which no reader gives and no whole number of Rust holds: the row counts as one that does not read, so the visit is stored without it",
    ),
    ("hovered by chance 10007", SPOT),
    ("hovered by chance 10062", SPOT),
    ("hovered by chance 21022", SPOT),
    ("hovered by chance 25043", SPOT),
];

/// These four are in `market-played.jsonl.gz` too, with what Rust answers.
const SPOT: &str = "an ore's or a jewel's price of 1,000 times what an NPC shop pays: it is for the shop's spot, so its row says \"spot?\" and it counts for no figure";

/// An evening of which only the notes "seen listed" and "seen sold" on the web page may be otherwise, and only higher: a shop with 8 and 5 rows for sale of two
/// items on its three pages. Python counted no more alike rows than one picture showed.
const ALL_PAGES: &str = "test_market_sales_by_place.py::test_no_evening_counts_more_of_an_item_than_was_sold[another player's] (115)";

/// Whether a difference is one of those that `ALL_PAGES` may have.
fn counts_all_pages(at: &str, why: &str) -> bool {
    let times = |said: &str, what: &str| match said.trim_matches('"').strip_prefix("seen ")?.strip_prefix(what)?.trim() {
        "once" => Some(1),
        many => many.strip_suffix(" times")?.parse::<i64>().ok(),
    };
    let higher = |python: &str, rust: &str| ["listed", "sold"].iter().any(|what| times(python, what).zip(times(rust, what)).is_some_and(|(python, rust)| rust > python));
    at.starts_with("web_panel") && at.ends_with(".note") && why.strip_prefix("Python ").and_then(|why| why.split_once(", Rust ")).is_some_and(|(python, rust)| higher(python, rust))
}

/// An evening while it is played.
struct Playing {
    name: String,
    evening: Evening,
    /// The same with what an NPC shop pays, where the own shop is shown.
    priced: Option<Evening>,
    /// The shop's rows, for the check of these prices.
    shop: Rows,
    /// The parts of the last drawing, as Python has them.
    drawn: Object,
    way: Rc<Way>,
}

impl Playing {
    /// What differs after a step.
    fn step(&mut self, line: &Json, seen: &mut Seen) -> Result<Vec<(String, String)>, String> {
        let at = line.get("at").and_then(Json::number).ok_or("no time")?;
        self.evening.hold(line.get("held").and_then(Json::text))?;
        let message = web::plugins::as_it_gets("market_analyzer", line.get("message").ok_or("no message")?);
        let gave = self.evening.answer(at, &message)?;
        gave.iter().try_for_each(|drawing| self.way.take("market_analyzer", drawing))?;
        let gave = gave.map(crate::plugins::without_follows);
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
        if let Some(priced) = &mut self.priced
            && let Err(why) = npc_prices::step((priced, &self.way), (at, &message), (gave.as_ref(), &log, &database), &mut self.shop, seen)
        {
            found.push(("with NPC prices".to_owned(), why));
        }
        Ok(found)
    }
}

/// The numbers of the lines that begin an evening in which the player's own shop is shown.
fn with_own_shop(lines: &[String]) -> BTreeSet<usize> {
    let (mut found, mut begun) = (BTreeSet::new(), 0);
    for (number, text) in (2..).zip(lines) {
        if text.starts_with("{\"evening\"") {
            begun = number;
        } else if text.contains("\"Your shop") {
            found.insert(begun);
        }
    }
    found
}

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let (mut evenings, mut equal, mut steps, mut otherwise) = (0, 0, 0, 0);
    // By the part that differs first: how many evenings, and the first of them
    let mut parts: BTreeMap<String, (usize, usize)> = BTreeMap::new();
    let (way, mut playing): (_, Option<Playing>) = (Rc::new(Way::new()?), None);
    let (held, shops_left) = (book::lines(file, "market").is_err(), ShopsLeft::in_the_evenings());
    let lines = if held { book::lines(file, "market-held")? } else { book::lines(file, "market")? };
    let (mut seen, mut with_own) = (Seen::default(), if held { BTreeSet::new() } else { with_own_shop(&lines) });
    println!("played without what an NPC shop pays, which version 0.3 did not tell");
    for (number, text) in (2..).zip(&lines) {
        let line = Json::parse(text).map_err(|why| format!("line {number}: {why}"))?;
        if let Some(name) = line.get("evening").and_then(Json::text) {
            equal += usize::from(playing.take().is_some());
            if let Some((_, why)) = OTHERWISE.iter().find(|(one, _)| *one == name) {
                println!("left out, {name}: {why}");
                continue;
            }
            evenings += 1;
            let evening = Evening::new(&line).map_err(|why| format!("line {number}, {name}: {why}"))?;
            let priced = if with_own.remove(&number) { Some(Evening::with_npc_prices(&line)?) } else { None };
            seen.evenings += usize::from(priced.is_some());
            playing = Some(Playing { name: name.to_owned(), evening, priced, shop: Rows::default(), drawn: Object::new(), way: way.clone() });
            continue;
        }
        let Some(one) = &mut playing else { continue }; // the evening differs already: what follows says nothing more
        let mut found = one.step(&line, &mut seen).unwrap_or_else(|why| vec![("the step".to_owned(), why)]);
        crate::newer::but_for_nothing_yet(&mut found);
        shops_left.taken_out(&one.name, &mut found);
        if one.name == ALL_PAGES {
            let all = found.len();
            found.retain(|(at, why)| !counts_all_pages(at, why));
            otherwise += all - found.len();
        }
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
    if !held {
        println!("{otherwise} times a figure was otherwise as it should be, in {ALL_PAGES}: \"seen listed\" and \"seen sold\" count the rows on all pages");
        if !first && otherwise == 0 {
            return Err("the figures that count the rows on all pages were never seen, so that nothing was compared".to_owned());
        }
        println!(
            "{} evenings with an own shop played again with what an NPC shop pays: {} drawings with it beside a row, {} with the hovered item's line, {} lines that made room",
            seen.evenings, seen.priced, seen.hovered, seen.moved
        );
        if !first && (seen.priced == 0 || seen.hovered == 0 || seen.moved == 0) {
            return Err("something of what an NPC shop pays was never seen, so that nothing was compared".to_owned());
        }
    }
    if !held && parts.is_empty() {
        shops_left.told()?;
    }
    for (part, (many, line)) in &parts {
        println!("  DIFFERENT: {part} first in {many}, from line {line}");
    }
    Ok(some_went() && parts.is_empty() && evenings > 0)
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
