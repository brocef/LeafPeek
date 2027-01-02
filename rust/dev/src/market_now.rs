//! What the Market Analyzer answers today to the questions of two closed books. Those hold what version 0.3 answered, and since then some answers are others on purpose
//! (`otherwise.jsonl`). A plugin that takes its place, in whatever language, is held to these two instead:
//!
//! - `market-visits-now.jsonl.gz` has each line of `market-visits.jsonl.gz` in its place, with today's answer, and with the two clocks apart (`played::clocks`).
//!   **Form of a step:** as there. `then` has what the step gave, and in `visits`, by its number, of each visit the fields that are others than they were
//!   after the last step that told of it. A step without `then` only sets something, and the visit that it names is then known as it is.
//! - `market-store-now.jsonl.gz` has only the lines of `market-store.jsonl.gz` that are answered otherwise today: `{"line": its number there, "answer": …}`, and
//!   for a file that was opened `read_only` beside it. Whoever plays that book lays these over it. All its dates are the computer's, so nothing is moved there.
//!
//! **Which clock a time is of** was held against the analyzer, which hands these numbers over (`analyzer.rs`, `analyzer/`). It is told by the name of the step and the
//! field, never by the size of the number. A field that is not known here is refused, since its time would stay on the wrong clock.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use market::proof::{Run, answer};
use types::{Json, Object};

use crate::played::clocks::{Apart, Clock, Each, Earliest};
use crate::{book, gzip, market_store, played, visits};

pub const HELP: &str = "leafpeek-dev write-market visits|store [--into <folder>]
    Writes what the Market Analyzer answers today to the questions of market-visits.jsonl.gz or market-store.jsonl.gz, in rust/books or in this folder.
    Only for when it is to answer otherwise.
leafpeek-dev market-now <book.jsonl.gz> [--show]
    Works such a book out again, and compares the whole of it.";

const VISITS: &str = "market-visits-now";
const STORE: &str = "market-store-now";

fn closed(name: &str) -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../books").join(name)
}

// --- Which number is a time ---

type Found = Result<(), String>;

/// What a field holds.
#[derive(Clone, Copy)]
enum Holds {
    /// Nothing that is a time.
    None,
    Time(Clock),
    /// One of them, as `proof::check` reads it.
    Check,
    /// What a slot showed: what, whether it is certain, and its check.
    Shown,
    /// Slots, each with what it showed.
    Slots,
    /// Names, each with when its piece was read.
    Names,
    /// One earlier visit.
    Earlier,
    /// Earlier visits.
    AllEarlier,
    /// Visits with their dates, as `dates` has them.
    Dated,
}

const COMPUTER: Holds = Holds::Time(Clock::Computer);
const LEAFPEEK: Holds = Holds::Time(Clock::LeafPeek);

/// The fields of each step, all of them.
fn of_step(what: &str) -> Option<&'static [(&'static str, Holds)]> {
    use Holds::{AllEarlier, Check, None as No};
    Some(match what {
        "see" => &[("value", No), ("context", No), ("known", No), ("parted", No), ("now", COMPUTER), ("picture", LEAFPEEK)],
        "still" => &[("now", COMPUTER), ("picture", LEAFPEEK)],
        "told" => &[("stocked", No), ("now", COMPUTER)],
        "told_late" => &[("stocked", No), ("waiting", No), ("now", COMPUTER)],
        "place" => &[("server", No), ("channel", No), ("since", LEAFPEEK)],
        "set" => &[("visit", No), ("started", COMPUTER), ("seen", COMPUTER)],
        "seen before" => &[("visit", No), ("any", No)],
        "look" => &[("visit", No), ("rows", No), ("whole", No), ("spots", No), ("now", COMPUTER), ("page", No), ("pages", No), ("number", No), ("followed", No), ("taken", No)],
        "follow" => &[("visit", No), ("now", COMPUTER)],
        "add" => &[("visit", No), ("check", Check)],
        "tried" => &[("visit", No), ("row", No), ("spot", No)],
        "seen_then" => &[("visit", No), ("spot", No), ("fits", No)],
        "ask again" => &[("visit", No)],
        "earlier" => &[("visit", No), ("asked", No), ("earlier", AllEarlier)],
        "take" => &[("rows", No), ("page", No), ("stocking", No)],
        "look over" => &[("slots", No), ("rows", No), ("open", No), ("in_view", No), ("plain", No), ("now", LEAFPEEK)],
        "forget hovers" => &[("slots", No)],
        "see under" => &[("until", No), ("seen", No), ("holds", No), ("now", LEAFPEEK)],
        "follow under" => &[("until", No), ("numbers", No), ("rows", No), ("spot", No), ("now", LEAFPEEK)],
        "speaks against" => &[("until", No), ("numbers", No), ("spot", No), ("check", Check)],
        "see box" => &[("until", No), ("why", No)],
        "miss" => &[("until", No), ("made", No), ("waits", No), ("holds", No), ("already", No), ("now", LEAFPEEK)],
        "pause" => &[("until", No), ("now", LEAFPEEK)],
        "forget under" => &[("until", No)],
        _ => return None,
    })
}

/// What a function is asked with.
fn of_function(name: &str) -> Option<&'static [(&'static str, Holds)]> {
    use Holds::{AllEarlier, Check, Dated, Earlier, Names, None as No, Shown, Slots};
    Some(match name {
        "average" => &[("name", No), ("kind", No)],
        "change" => &[("before", No), ("now", No)],
        "changed" => &[("then", Shown), ("now", Shown)],
        "compare" => &[("previous", No), ("now", No), ("unsure", No)],
        "confirmed" => &[("top", No), ("held", No), ("now", No)],
        "dates" => &[("visits", Dated), ("now", COMPUTER)],
        "deal_colours" => &[("limits", No), ("percents", No)],
        "every_code" | "name_covered" | "not_read" | "unread_box" => &[("unread", No)],
        "full" | "named" | "short" => &[("group", No)],
        "group_of" => &[("name", No), ("check", Check)],
        "misfit" => &[("record", No), ("stats", No), ("left", No)],
        "most_sold" => &[("then", No), ("beside", No)],
        "moves" => &[("before", No), ("length", No), ("rows", No), ("maybe", No)],
        "needing_a_hover" => &[("names", No)],
        "news" => &[("top", No), ("now", No)],
        "origins" => &[("earlier", Earlier), ("now", Slots), ("total", No), ("pages", No)],
        "pair" => &[("points", No), ("places", No), ("name", No)],
        // The fifth entry of a piece says when it was read, but only which was read before which
        "pieces_sold" => &[("visits", No)],
        "rows_moved_up" => &[("before", No), ("now", No), ("several", No)],
        "same_page" | "sold_between" => &[("then", No), ("now", No)],
        "stats_text" => &[("stats", No), ("slots", No)],
        "taken_over" => &[("earlier", AllEarlier), ("now", Slots), ("own", Names), ("total", No), ("pages", No)],
        "ways" => &[("before", Slots), ("now", Slots), ("total", No), ("most", No)],
        "widths" => &[("texts", No)],
        _ => return None,
    })
}

/// A list of exactly so many entries.
fn entries<'a>(of: &'a mut Json, many: usize, what: &str) -> Result<&'a mut [Json], String> {
    match of {
        Json::List(entries) if entries.len() == many => Ok(entries),
        _ => Err(format!("{what} without its {many} entries")),
    }
}

fn each_of(of: &mut Json, what: &str, one: impl FnMut(&mut Json) -> Found) -> Found {
    match of {
        Json::List(all) => all.iter_mut().try_for_each(one),
        _ => Err(format!("{what} are no list")),
    }
}

/// The time at this place of an entry.
fn date_at(entries: &mut [Json], place: usize, each: Each) {
    entries.get_mut(place).into_iter().for_each(|time| each(Clock::Computer, time));
}

fn times(of: &mut Json, holds: Holds, each: Each) -> Found {
    match holds {
        Holds::None => {}
        Holds::Time(clock) => {
            if !of.is_null() && of.number().is_none() {
                return Err("a time that is no number".to_owned());
            }
            each(clock, of);
        }
        Holds::Check if of.is_null() => {}
        Holds::Check => {
            let check = entries(of, 14, "a check")?;
            [9, 11].into_iter().for_each(|place| date_at(check, place, each)); // read, and ended
        }
        Holds::Shown if of.is_null() => {}
        Holds::Shown => entries(of, 3, "what a slot showed")?.iter_mut().skip(2).try_for_each(|check| times(check, Holds::Check, each))?,
        Holds::Slots => each_of(of, "slots", |slot| entries(slot, 4, "a slot")?.iter_mut().skip(3).try_for_each(|check| times(check, Holds::Check, each)))?,
        Holds::Names => each_of(of, "names", |name| {
            date_at(entries(name, 6, "a name")?, 3, each);
            Ok(())
        })?,
        Holds::Dated => each_of(of, "visits", |visit| {
            let visit = entries(visit, 5, "a visit")?;
            [3, 4].into_iter().for_each(|place| date_at(visit, place, each));
            Ok(())
        })?,
        Holds::AllEarlier => each_of(of, "earlier visits", |one| times(one, Holds::Earlier, each))?,
        Holds::Earlier => {
            let Json::Object(fields) = of else { return Err("an earlier visit that is none".to_owned()) };
            let names: Vec<String> = fields.names().map(str::to_owned).collect();
            for name in names {
                let Some(field) = fields.get_mut(&name) else { continue };
                match name.as_str() {
                    "slots" => times(field, Holds::Slots, each)?,
                    "loose" => each_of(field, "loose checks", |check| times(check, Holds::Check, each))?,
                    "ended" | "sold" => times(field, Holds::Names, each)?,
                    "listings" | "pages" | "gives" => {}
                    _ => return Err(format!("nobody knows whether {name} of an earlier visit has a time")),
                }
            }
        }
    }
    Ok(())
}

/// Every time of a step or a question, with the name of its step or function and its field.
fn times_of(line: &mut Json, each: &mut dyn FnMut(&str, Clock, &mut Json)) -> Found {
    let is_function = line.get("function").is_some();
    let what = line.get(if is_function { "function" } else { "do" }).and_then(Json::text).unwrap_or_default().to_owned();
    let known = if is_function { of_function(&what) } else { of_step(&what) }.ok_or_else(|| format!("nobody knows which times \"{what}\" has"))?;
    let fields = if is_function { line_field(line, "arguments") } else { Some(line) };
    let Some(Json::Object(fields)) = fields else { return Err(format!("{what} without its fields")) };
    let names: Vec<String> = fields.names().filter(|name| is_function || !["do", "then"].contains(name)).map(str::to_owned).collect();
    for name in names {
        let holds = known.iter().find(|(known, _)| *known == name).map(|(_, holds)| *holds).ok_or_else(|| format!("nobody knows whether {name} of \"{what}\" has a time"))?;
        let Some(field) = fields.get_mut(&name) else { continue };
        let at = format!("{what}, {name}");
        times(field, holds, &mut |clock, time| each(&at, clock, time)).map_err(|why| format!("{at}: {why}"))?;
    }
    Ok(())
}

fn line_field<'a>(line: &'a mut Json, name: &str) -> Option<&'a mut Json> {
    if let Json::Object(line) = line { line.get_mut(name) } else { None }
}

// --- The visits ---

/// How many times there are, by step and field and by clock, and how many runs of each kind have which clocks.
#[derive(Debug, Default, PartialEq)]
pub struct Counted {
    pub times: BTreeMap<String, usize>,
    /// By what the run is of, or "function": how many have both clocks, only the computer's, only LeafPeek's, and none.
    pub runs: BTreeMap<String, [usize; 4]>,
}

/// The moment 0 is given where nothing is known of the time.
fn is_no_moment(at: &str, time: f64) -> bool {
    at == "told, now" && time == 0.0
}

/// A run, or a function's question, which counts as a run of its own.
struct Asked {
    /// The run's first line; None for a question.
    head: Option<Json>,
    lines: Vec<Json>,
}

impl Asked {
    /// Every time, with its step or function and its field.
    fn each_time(&mut self, one: &mut dyn FnMut(&str, Clock, f64)) -> Found {
        self.lines.iter_mut().try_for_each(|line| times_of(line, &mut |at, clock, time| time.number().into_iter().for_each(|time| one(at, clock, time))))
    }

    fn earliest(&mut self, counted: &mut Counted) -> Result<Earliest, String> {
        let mut earliest = Earliest::default();
        self.each_time(&mut |at, clock, time| {
            *counted.times.entry(at.to_owned()).or_default() += 1;
            if !is_no_moment(at, time) {
                earliest.take(clock, time);
            }
        })?;
        let of = self.head.as_ref().map_or("function", |head| head.get("of").and_then(Json::text).unwrap_or_default());
        let which = match (earliest.computer, earliest.leafpeek) {
            (Some(_), Some(_)) => 0,
            (Some(_), None) => 1,
            (None, Some(_)) => 2,
            (None, None) => 3,
        };
        counted.runs.entry(of.to_owned()).or_default().iter_mut().skip(which).take(1).for_each(|many| *many += 1);
        Ok(earliest)
    }
}

/// The runs and questions of the closed book, in their order.
fn asked(lines: &[String]) -> Result<Vec<Asked>, String> {
    let mut found: Vec<Asked> = Vec::new();
    for (number, text) in (2..).zip(lines) {
        let line = Json::parse(text).map_err(|why| format!("line {number}: {why}"))?;
        if line.get("run").is_some() {
            found.push(Asked { head: Some(line), lines: Vec::new() });
        } else if line.get("function").is_some() {
            found.push(Asked { head: None, lines: vec![line] });
        } else {
            found.last_mut().filter(|run| run.head.is_some()).ok_or(format!("line {number}: a step without a run"))?.lines.push(line);
        }
    }
    Ok(found)
}

/// The lines of a run or a question with today's answers, each with its end.
fn answered(asked: &Asked) -> Result<String, String> {
    let mut lines = String::new();
    let mut put = |line: &Json| lines += &(line.written() + "\n");
    let Some(head) = &asked.head else {
        for line in &asked.lines {
            let (function, arguments) = (line.get("function").and_then(Json::text).unwrap_or_default(), line.get("arguments").cloned().unwrap_or_default());
            let now = answer(function, &arguments).map_err(|why| format!("{function}: {why}"))?;
            put(&Object::new().with("function", function).with("arguments", arguments).with("answer", now).into());
        }
        return Ok(lines);
    };
    put(head);
    let (name, of) = (head.get("run").and_then(Json::text).unwrap_or_default(), head.get("of").and_then(Json::text).unwrap_or_default());
    let mut run = Run::new(of)?;
    let mut known: Vec<Object> = Vec::new();
    // A run of another kind is of one object, which stands in the place of the first visit
    let most = if of == "visits" { usize::MAX } else { 1 };
    for line in &asked.lines {
        let mut gave = run.play(line).map_err(|why| format!("{name}: {why}"))?;
        let Json::Object(mut line) = line.clone() else { return Err(format!("{name}: a step that is none")) };
        if line.remove("then").is_none() {
            let visit = line.get("visit").and_then(Json::whole).and_then(|visit| usize::try_from(visit).ok());
            if let Some((known, now)) = visit.and_then(|visit| known.get_mut(visit).zip(run.told(visit))) {
                *known = now;
            }
            put(&line.into());
            continue;
        }
        let mut told = Object::new();
        for visit in 0..most {
            let Some(now) = run.told(visit) else { break };
            if known.len() == visit {
                known.push(Object::new());
            }
            let Some(before) = known.get_mut(visit) else { break };
            let changed: Object = now.iter().filter(|(name, value)| before.get(name) != Some(*value)).map(|(name, value)| (name, value.clone())).collect();
            if !changed.is_empty() {
                told.set(visit.to_string(), changed);
            }
            *before = now;
        }
        if !told.is_empty() {
            gave.set("visits", told);
        }
        line.set("then", gave);
        put(&line.into());
    }
    Ok(lines)
}

/// The book as a text, and how many times it has.
fn visits_now(leafpeek: &str) -> Result<(String, Counted), String> {
    let mut counted = Counted::default();
    let text = visits_apart(leafpeek, |asked| Ok(asked.earliest(&mut counted)?.apart()))?;
    Ok((text, counted))
}

/// The book as a text. `apart`: how far the clocks of a run or a question are put apart.
fn visits_apart(leafpeek: &str, mut apart: impl FnMut(&mut Asked) -> Result<Apart, String>) -> Result<String, String> {
    let mut all = asked(&book::lines(&closed("market-visits.jsonl.gz"), "market-visits")?)?;
    for one in &mut all {
        let apart = apart(one)?;
        one.lines.iter_mut().try_for_each(|line| times_of(line, &mut |_, clock, time| apart.moves(clock, time)))?;
    }
    let lines = crate::side_by_side::answers(&all, played::at_once(), answered).into_iter().collect::<Result<String, _>>()?;
    let runs = all.iter().filter(|one| one.head.is_some()).count();
    let head = Object::new().with("book", VISITS).with("format", 1).with("leafpeek", leafpeek).with("runs", runs as i64).with("lines", lines.lines().count() as i64);
    Ok(Json::from(head).written() + "\n" + &lines)
}

// --- The store ---

fn store_now(leafpeek: &str) -> Result<String, String> {
    let (mut lines, mut many) = (String::new(), 0);
    let null = Json::Null;
    market_store::each(&closed("market-store.jsonl.gz"), &mut |asked| {
        let is = |name: &str, now: &Json| visits::alike(asked.line.get(name).unwrap_or(&null), now);
        if is("answer", &asked.now) && asked.only_read.as_ref().is_none_or(|now| is("read_only", now)) {
            return Ok(true);
        }
        let mut line = Object::new().with("line", asked.number as i64);
        asked.only_read.iter().for_each(|now| line.set("read_only", now.clone()));
        line.set("answer", asked.now.clone());
        lines += &(Json::from(line).written() + "\n");
        many += 1;
        Ok(true)
    })?;
    let head = Object::new().with("book", STORE).with("format", 1).with("leafpeek", leafpeek).with("lines", many);
    Ok(Json::from(head).written() + "\n" + &lines)
}

// --- The commands ---

/// `leafpeek-dev write-market`.
pub fn write(words: &[String]) -> Result<bool, String> {
    let (what, rest) = words.split_first().ok_or(HELP)?;
    let folder = played::into(rest, "write-market")?.ok_or(HELP)?;
    let leafpeek = env!("CARGO_PKG_VERSION");
    let (name, text) = match what.as_str() {
        "visits" => {
            let (text, counted) = visits_now(leafpeek)?;
            counted
                .runs
                .iter()
                .for_each(|(of, [both, computer, own, none])| println!("{of}: {both} with both clocks, {computer} with the computer's, {own} with LeafPeek's, {none} without"));
            counted.times.iter().for_each(|(at, many)| println!("  {at}: {many} times"));
            (VISITS, text)
        }
        "store" => (STORE, store_now(leafpeek)?),
        _ => return Err(HELP.to_owned()),
    };
    let (packed, file) = (gzip::packed_text(&text), folder.join(format!("{name}.jsonl.gz")));
    std::fs::write(&file, &packed).map_err(|error| files::said(&error, &file))?;
    println!("{name}.jsonl.gz: {} lines after the first, {} bytes, {} unpacked", text.lines().count().saturating_sub(1), packed.len(), text.len());
    Ok(true)
}

/// `leafpeek-dev market-now`: whether the book is what would be written today, to the letter. The version stays that of the book, so that a release changes nothing.
pub fn compare(file: &Path, show: bool) -> Result<bool, String> {
    let recorded = gzip::text(file)?;
    let head = Json::parse(recorded.lines().next().unwrap_or_default())?;
    let word = |name: &str| head.get(name).and_then(Json::text).unwrap_or_default();
    let now = match word("book") {
        VISITS => visits_now(word("leafpeek"))?.0,
        STORE => store_now(word("leafpeek"))?,
        other => return Err(format!("\"{other}\" is no book that this command knows")),
    };
    let different: Vec<usize> = (1..).zip(recorded.lines().zip(now.lines())).filter(|(_, (recorded, now))| recorded != now).map(|(number, _)| number).collect();
    let (there, wanted) = (recorded.lines().count(), now.lines().count());
    println!("{}: {} of {wanted} lines equal", word("book"), there.min(wanted) - different.len());
    if there != wanted {
        println!("  DIFFERENT: the book has {there} lines, and would have {wanted}");
    }
    if !different.is_empty() {
        println!("  DIFFERENT: {} lines, {}", different.len(), book::first_ten(different.iter()));
    }
    for number in different.iter().take(if show { 10 } else { 0 }) {
        let at = |text: &str| text.lines().nth(number - 1).map(Json::parse).transpose();
        let mut found = Vec::new();
        visits::differences(&at(&recorded)?.unwrap_or_default(), &at(&now)?.unwrap_or_default(), "line", &mut found);
        println!("line {number}:");
        // The words are made for a book of Python's
        found.iter().take(6).for_each(|(at, why)| println!("    {at}: {}", why.replacen("Python ", "book ", 1).replacen(", Rust ", ", now ", 1)));
    }
    Ok(recorded == now && there > 1)
}

#[cfg(test)]
mod tests;
