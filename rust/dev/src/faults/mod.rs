//! `leafpeek-dev faults`: which small faults, planted in LeafPeek's source in Rust one at a time, neither the answer books nor the tests would notice. Follows
//! `tools/rust_faults.py`, which finds the same places and says the same of the books. Asking the tests is new: once Python has gone, a new case is a test.
//!
//! What is planted, each alone:
//! - number: a number written inside a function, a step down and a step up.
//! - constant: one use, inside a function, of a named number, a step down, a step up and a big change. Another use of the same name keeps its value.
//! - comparison: turned, `<` for `<=`, `>` for `>=`, and the other way round.
//! - None: in place of `Some(<number>)` where a function is called.
//! - condition: one side of `&&` or `||` left out.
//!
//! How it works: the source is copied to a temporary folder and rewritten there, so that every fault stands in it beside the right code, behind a number:
//! `crate::faults::either(17, own, other)` gives `other` only when the environment variable LEAFPEEK_FAULT is 17. So the program is built once and then run once for
//! each fault. A fault that the compiler refuses is taken out again, and the program is built anew until it builds.
//!
//! A fault counts as noticed when a book has a different answer or a test fails, and also when the program breaks, finds no end or takes too much memory. First each
//! picture, book or test program is run once to see which places it asks for, and a fault is then tried with those alone. "Never asked for" is a fault in a place
//! that nothing comes to: it is not noticed either, and needs a case of its own rather than a sharper one.
//!
//! It writes nothing into the repository, and the changed programs run where they cannot touch the player's files (`keeping_out`).

mod asked;
mod built;
mod rewritten;
mod source;
#[cfg(test)]
mod tests;
mod tokens;

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::time::Instant;

use crate::making::repository::Repository;
use crate::side_by_side;
use asked::Questions;
use built::{Built, Copy, Wanted};
use source::{KINDS, Plan, wanted};

pub const HELP: &str = "leafpeek-dev faults [<place>...] [--package <name>...] [--book <book>... | --tests <package>...] [--jobs <number>] [--list]
    Plants small faults in the source, one at a time, and tells which of them neither the answer books nor the tests notice. A place is a file's name without .rs, and a line after a
    colon if wanted: status_bar scale:95. Without a place it is every file of the packages: reader, picture and helpers, or those named with --package.
    --book: a further book of single functions, by its name without .jsonl; or a command of leafpeek-dev and its book in rust/books, such as evenings:market.jsonl.gz. Packages
    named with --package are asked with these books alone.
    --tests: asks the tests of this package in place of the books. --jobs: how many faults are tried side by side (default: 6). --list: only says what would be planted.";

const PACKAGES: [&str; 3] = ["reader", "picture", "helpers"];

struct Given {
    places: Vec<String>,
    packages: Vec<String>,
    books: Vec<String>,
    tests: Vec<String>,
    jobs: usize,
    only_list: bool,
}

fn given(words: &[String]) -> Result<Given, String> {
    let mut found = Given { places: Vec::new(), packages: Vec::new(), books: Vec::new(), tests: Vec::new(), jobs: 6, only_list: false };
    let mut words = words.iter();
    while let Some(word) = words.next() {
        let mut value = || words.next().cloned().ok_or(format!("{word} needs a value\n\n{HELP}"));
        match word.as_str() {
            "--package" => found.packages.push(value()?),
            "--book" => found.books.push(value()?),
            "--tests" => found.tests.push(value()?),
            "--jobs" => found.jobs = value()?.parse().ok().filter(|&jobs| jobs > 0).ok_or("--jobs needs a whole number above 0")?,
            "--list" => found.only_list = true,
            option if option.starts_with('-') => return Err(format!("unknown option {option}\n\n{HELP}")),
            _ => found.places.push(word.clone()),
        }
    }
    if !found.tests.is_empty() && !found.books.is_empty() {
        return Err(format!("either the books are asked or the tests\n\n{HELP}"));
    }
    if !found.packages.is_empty() && found.books.is_empty() && found.tests.is_empty() && !found.only_list {
        return Err(format!("--package needs --book, the book that asks for that package, or --tests\n\n{HELP}"));
    }
    Ok(found)
}

fn sources_below(folder: &Path, found: &mut Vec<PathBuf>) -> Result<(), String> {
    for one in std::fs::read_dir(folder).map_err(|error| files::said(&error, folder))? {
        let path = one.map_err(|error| error.to_string())?.path();
        if path.is_dir() {
            sources_below(&path, found)?;
        } else if path.extension().is_some_and(|end| end == "rs") && path.file_name().is_some_and(|name| name != "tests.rs") {
            found.push(path);
        }
    }
    Ok(())
}

/// The packages' files, each by its name below `rust/`, with its text.
fn sources(rust: &Path, packages: &[String]) -> Result<Vec<(String, String)>, String> {
    let mut found = Vec::new();
    for package in packages {
        let mut files = Vec::new();
        sources_below(&rust.join(package).join("src"), &mut files)?;
        files.sort();
        for path in files {
            let name = path.strip_prefix(rust).unwrap_or(&path).to_string_lossy().replace('\\', "/");
            found.push((name, std::fs::read_to_string(&path).map_err(|error| files::said(&error, &path))?));
        }
    }
    Ok(found)
}

/// Each of these once, in the order in which they come first.
fn once(all: &[String]) -> String {
    let mut found: Vec<&str> = Vec::new();
    for one in all {
        if !found.contains(&one.as_str()) {
            found.push(one);
        }
    }
    found.join(", ")
}

fn tell_dropped(plan: &Plan, dropped: &BTreeMap<u32, String>) {
    let mut reasons: Vec<(&str, Vec<String>)> = Vec::new();
    for (number, why) in dropped {
        let Some(fault) = plan.fault(*number) else { continue };
        let place = format!("{}:{}:{} {} -> {}", fault.file, fault.line, fault.column, fault.shown, fault.to);
        match reasons.iter_mut().find(|(one, _)| one == why) {
            Some((_, places)) => places.push(place),
            None => reasons.push((why, vec![place])),
        }
    }
    for (why, places) in reasons {
        println!("dropped, the compiler says \"{why}\": {} ({})", places.len(), places.join("; "));
    }
}

/// How many faults of each kind became what.
type Counts = BTreeMap<(&'static str, String), usize>;

fn tell_counts(counts: &Counts, of_tests: bool) {
    let by: &[&str] = if of_tests { &["tests"] } else { &["functions", "books"] };
    let columns = [by, &["broke", "no end", "too much memory", "not noticed", "never asked for", "dropped"]].concat();
    let row = |name: &str, number: &dyn Fn(&str) -> String| println!("{name:12}{}", columns.iter().map(|column| format!("{:>17}", number(column))).collect::<String>());
    let count = |kind: &'static str, column: &str| counts.get(&(kind, column.to_owned())).copied().unwrap_or_default();
    println!("\nHow many of each kind were noticed, by {} or since the program broke, and how many were not:", if of_tests { "a test" } else { "which book" });
    row("kind", &|column| column.to_owned());
    KINDS.iter().for_each(|kind| row(kind, &|column| count(kind, column).to_string()));
    row("all", &|column| KINDS.iter().map(|kind| count(kind, column)).sum::<usize>().to_string());
}

/// A folder of its own that is gone afterwards.
struct Temporary(PathBuf);

impl Drop for Temporary {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.0);
    }
}

/// Ends well however much is not noticed; the error says why the work could not be done.
pub fn run(words: &[String]) -> Result<bool, String> {
    let begun = Instant::now();
    let given = given(words)?;
    let top = Repository::own().map_err(|refusal| format!("faults: {refusal}"))?.top().to_owned();
    let whole = given.packages.is_empty();
    let packages: Vec<String> = if whole { PACKAGES.map(str::to_owned).to_vec() } else { given.packages.clone() };
    let plan = Plan::new(sources(&top.join("rust"), &packages)?, &given.places);
    for place in &given.places {
        if !plan.faults.iter().any(|fault| wanted(&fault.file, fault.line, std::slice::from_ref(place))) {
            return Err(format!("{place}: there is nothing to plant a fault in"));
        }
    }
    println!("{} faults found to plant", plan.faults.len());
    for (why, places) in &plan.left_out {
        println!("left out, {why}: {} ({})", places.len(), once(places));
    }
    if given.only_list {
        plan.faults.iter().for_each(|fault| println!("{} {}, {}, {} -> {} | {}", fault.number, fault.place(), fault.kind, fault.shown, fault.to, fault.text));
        plan.counts().iter().for_each(|(kind, count)| println!("{kind}: {count}"));
        return Ok(true);
    }
    let folder = std::env::temp_dir().join(format!("leafpeek-faults-{}", std::process::id()));
    std::fs::create_dir(&folder).map_err(|error| files::said(&error, &folder))?;
    let temporary = Temporary(folder);
    let folder = temporary.0.canonicalize().map_err(|error| files::said(&error, &temporary.0))?;
    let of_tests = !given.tests.is_empty();
    let copy = Copy::new(&top, &folder, &packages, if of_tests { Wanted::Tests(&given.tests) } else { Wanted::Books })?;
    let Built { programs, telling, dropped } = copy.build(&plan)?;
    tell_dropped(&plan, &dropped);
    let questions = match (programs.as_slice(), telling.as_slice()) {
        _ if of_tests => Questions::of_tests(&folder, &programs, &telling, given.jobs)?,
        ([program, ..], [telling, ..]) => Questions::of_books(&top, &folder, (program, telling), given.jobs, &given.books, whole)?,
        _ => return Err("cargo names no program".to_owned()),
    };
    println!("built and prepared; {:.0} s so far", begun.elapsed().as_secs_f64());
    let left: Vec<_> = plan.faults.iter().filter(|fault| !dropped.contains_key(&fault.number)).collect();
    let mut counts = Counts::new();
    for fault in dropped.keys().filter_map(|number| plan.fault(*number)) {
        *counts.entry((fault.kind, "dropped".to_owned())).or_default() += 1;
    }
    let mut failed = None;
    side_by_side::each(
        &left,
        given.jobs,
        |fault| questions.became(fault.number),
        |fault, became| match became {
            Ok(became) => {
                if !["functions", "books", "tests"].contains(&became.as_str()) {
                    println!("{became}: {}, {}, {} -> {} | {}", fault.place(), fault.kind, fault.shown, fault.to, fault.text);
                }
                *counts.entry((fault.kind, became)).or_default() += 1;
            }
            Err(why) => failed = Some(why),
        },
    );
    if let Some(why) = failed {
        return Err(why);
    }
    tell_counts(&counts, of_tests);
    println!("{} faults planted, {} dropped, {:.0} s", plan.faults.len() - dropped.len(), dropped.len(), begun.elapsed().as_secs_f64());
    Ok(true)
}
