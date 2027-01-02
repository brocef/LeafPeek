//! Compares the visits of the Market Analyzer with a book of `tools/answers_market_visits.py`, step by step.

use std::collections::BTreeMap;
use std::path::Path;

use market::proof::{Run, answer};
use types::{Json, Object};

use crate::book;
use crate::otherwise::Otherwise;

/// Whether both say the same, where a whole number is equal to one with a fraction, as in Python.
pub fn alike(one: &Json, other: &Json) -> bool {
    match (one, other) {
        (Json::List(one), Json::List(other)) => one.len() == other.len() && one.iter().zip(other).all(|(one, other)| alike(one, other)),
        (Json::Object(one), Json::Object(other)) => one.len() == other.len() && one.iter().all(|(name, value)| other.get(name).is_some_and(|other| alike(value, other))),
        (Json::Whole(one), Json::Whole(other)) => one == other,
        _ => match (one.number(), other.number()) {
            (Some(one), Some(other)) => one == other,
            _ => one == other,
        },
    }
}

/// What is not the same in both, by the names of the fields that lead there.
pub fn differences(python: &Json, rust: &Json, at: &str, found: &mut Vec<(String, String)>) {
    if alike(python, rust) {
        return;
    }
    match (python, rust) {
        (Json::Object(one), Json::Object(other)) => {
            for name in one.names().chain(other.names().filter(|name| !one.has(name))) {
                let (one, other) = (one.get(name).unwrap_or(&Json::Null), other.get(name).unwrap_or(&Json::Null));
                differences(one, other, &format!("{at}.{name}"), found);
            }
        }
        (Json::List(one), Json::List(other)) if one.len() == other.len() => {
            for (k, (one, other)) in one.iter().zip(other).enumerate() {
                differences(one, other, &format!("{at}[{k}]"), found);
            }
        }
        _ => found.push((at.to_string(), format!("Python {}, Rust {}", python.written(), rust.written()))),
    }
}

/// How the lines of one kind went.
#[derive(Default)]
struct Told {
    equal: usize,
    different: Vec<usize>,
}

/// A run while its steps are played.
struct Playing {
    name: String,
    of: String,
    run: Run,
    /// Each visit's fields as Python had them after the last step.
    python: BTreeMap<usize, Object>,
    /// Whether a step was not equal: the ones after it say nothing more.
    broken: bool,
}

impl Playing {
    fn new(line: &Json) -> Result<Self, String> {
        let text = |name: &str| line.get(name).and_then(Json::text).unwrap_or_default().to_string();
        Ok(Self { name: text("run"), of: text("of"), run: Run::new(&text("of"))?, python: BTreeMap::new(), broken: false })
    }

    /// What differs after a step.
    fn step(&mut self, line: &Json) -> Result<Vec<(String, String)>, String> {
        let gave = self.run.play(line)?;
        let mut found = Vec::new();
        let Some(then) = line.get("then").and_then(Json::object) else {
            // The test or the store set something: from here on both have it
            if let Some(visit) = line.get("visit").and_then(Json::whole).and_then(|visit| usize::try_from(visit).ok())
                && let (Some(told), Some(python)) = (self.run.told(visit), self.python.get_mut(&visit))
            {
                *python = told;
            }
            return Ok(found);
        };
        for (name, value) in then.iter().filter(|(name, _)| *name != "visits") {
            differences(value, gave.get(name).unwrap_or(&Json::Null), name, &mut found);
        }
        for (visit, changed) in then.get("visits").and_then(Json::object).into_iter().flat_map(Object::iter) {
            let visit: usize = visit.parse().map_err(|_| "a visit without a number")?;
            let python = self.python.entry(visit).or_default();
            python.update(changed.object().cloned().unwrap_or_default());
        }
        for (visit, python) in &self.python {
            let rust = self.run.told(*visit).unwrap_or_default();
            differences(&Json::Object(python.clone()), &Json::Object(rust), &format!("visit {visit}"), &mut found);
        }
        Ok(found)
    }
}

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    compared(&book::lines(file, "market-visits")?, Otherwise::of("market-visits")?, show, first)
}

/// The lines after a book's first.
pub fn compared(lines: &[String], mut on_purpose: Otherwise, show: bool, first: bool) -> Result<bool, String> {
    let mut told: BTreeMap<String, Told> = BTreeMap::new();
    let (mut playing, mut good): (Option<Playing>, bool) = (None, true);
    for (number, text) in (2..).zip(lines) {
        let line = Json::parse(text).map_err(|why| format!("line {number}: {why}"))?;
        if line.get("run").is_some() {
            playing = Some(Playing::new(&line)?);
            continue;
        }
        let (kind, name, found) = if let Some(function) = line.get("function").and_then(Json::text) {
            let null = Json::Null;
            let mut found = Vec::new();
            match answer(function, line.get("arguments").unwrap_or(&null)) {
                Ok(ours) => differences(line.get("answer").unwrap_or(&null), &ours, "answer", &mut found),
                Err(why) => found.push(("the question".to_owned(), why)),
            }
            on_purpose.taken_out(number, &mut found);
            (function.to_string(), String::new(), found)
        } else {
            let playing = playing.as_mut().ok_or("a step without a run")?;
            if playing.broken {
                continue;
            }
            let found = playing.step(&line).unwrap_or_else(|why| vec![("the step".to_owned(), why)]);
            playing.broken = !found.is_empty();
            (format!("steps of {}", playing.of), playing.name.clone(), found)
        };
        let told = told.entry(kind).or_default();
        if found.is_empty() {
            told.equal += 1;
            continue;
        }
        told.different.push(number);
        good = false;
        if show {
            println!("line {number} {name}, {}", line.get("do").and_then(Json::text).unwrap_or_default());
            for (at, why) in found.iter().take(6) {
                println!("    {at}: {why}");
            }
        }
        if first {
            break;
        }
    }
    for (kind, told) in &told {
        println!("{kind}: {} equal", told.equal);
        if !told.different.is_empty() {
            println!("  DIFFERENT: {} lines, {}", told.different.len(), book::first_ten(told.different.iter()));
        }
    }
    if good && !first {
        on_purpose.told()?;
    }
    Ok(good && !told.is_empty())
}
