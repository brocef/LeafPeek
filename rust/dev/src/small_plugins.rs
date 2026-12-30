//! Compares the small plugins with the books that Python wrote (`tools/answers_small_plugins.py`): each run's messages are sent to a new plugin, and what
//! it draws after each is compared with what Python drew.

use std::path::Path;

use plugin::{Around, Plugin, Runner};
use types::{Json, Object};

use python::sha256;

use crate::through_overlay::{Way, some_went};

/// Sends a message, and gives the answers.
type Send = Box<dyn FnMut(&Json) -> Result<Vec<Json>, String>>;

fn running(plugin: impl Plugin + 'static) -> Send {
    let mut runner = Runner::new(plugin, Around::for_tests());
    Box::new(move |message| runner.receive(message))
}

/// A new plugin of this book. `web`: as it is inside a web page.
fn begun(book: &str, web: bool) -> Result<Send, String> {
    let mut send = match book {
        "plugin debugger" => running(debugger::Debugger::default()),
        "plugin quester" => running(quester::PartyQuester::new(web)),
        _ => return Err(format!("Rust does not know the book \"{book}\"")),
    };
    send(&Object::new().with("type", "hello").with("data_folder", ".").into())?;
    Ok(send)
}

/// Whether a state holds a value or an unread part that is of no panel of LeafPeek's.
fn has_a_strange_name(state: &Json) -> bool {
    let readers = || reader::analysis::ALL.iter().flat_map(|panel| panel.readers());
    let values = state.get("values").and_then(Json::object);
    let unread = state.get("unread").and_then(Json::list).unwrap_or_default();
    values.is_some_and(|values| values.names().any(|name| !host::plugins::OF_THE_ENGINE.contains(&name) && !readers().any(|one| one.produces().contains(&name))))
        || unread.iter().filter_map(|part| part.get("reader")?.text()).any(|name| !readers().any(|one| one.name() == name))
}

/// The value that a change makes of the one before.
pub fn changed(before: &Json, change: &Json) -> Result<Json, String> {
    let Some(changes) = change.get("~").and_then(Json::object) else { return Ok(change.clone()) };
    let gone = change.get("-").and_then(Json::list).unwrap_or_default();
    match before {
        Json::Object(fields) => {
            let mut found: Object = fields.iter().filter(|(name, _)| !gone.iter().any(|gone| gone.text() == Some(name))).map(|(name, value)| (name, value.clone())).collect();
            for (name, change) in changes.iter() {
                found.set(name, changed(fields.get(name).unwrap_or(&Json::Null), change)?);
            }
            Ok(found.into())
        }
        Json::List(values) => {
            let mut found = values.clone();
            for (place, change) in changes.iter() {
                let one = place.parse::<usize>().ok().and_then(|place| found.get_mut(place)).ok_or(format!("a change of place {place}, which is not there"))?;
                *one = changed(one, change)?;
            }
            Ok(found.into())
        }
        _ => Err("a change of what is neither an object nor a list".to_owned()),
    }
}

/// With numbers as the book has them: a fraction that is whole is a whole number, and one with more than 15 digits stands by its bits. `bits`: every
/// fraction stands by its bits, as in what a checksum is made of.
pub fn plain(value: &Json, bits: bool) -> Json {
    match value {
        Json::Fraction(number) if number.fract() == 0.0 && number.abs() < 1e15 => Json::Whole(*number as i64),
        Json::Fraction(number) if bits => Object::new().with("f64", format!("{:016x}", number.to_bits())).into(),
        Json::List(values) => values.iter().map(|value| plain(value, bits)).collect(),
        Json::Object(fields) => {
            let mut fields: Vec<(&str, Json)> = fields.iter().map(|(name, value)| (name, plain(value, bits))).collect();
            if bits {
                fields.sort_by_key(|(name, _)| *name);
            }
            Json::Object(fields.into_iter().collect())
        }
        other => other.clone(),
    }
}

/// An answer as it is compared: its numbers plain, but its data as the exact text that is sent, with 5.0 told from 5 and the fields in their order, since
/// pages pass Party Quester's on to players who can have another LeafPeek.
fn compared(answer: &Json) -> Json {
    let Some(fields) = answer.object() else { return answer.clone() };
    Json::Object(fields.iter().map(|(name, value)| (name, if name == "data" { value.written().into() } else { plain(value, false) })).collect())
}

/// The book's numbers by their bits as numbers again.
fn unpacked(value: &Json) -> Json {
    let bits = value.object().filter(|fields| fields.len() == 1).and_then(|fields| fields.get("f64")?.text()).and_then(|bits| u64::from_str_radix(bits, 16).ok());
    match value {
        _ if bits.is_some() => Json::Fraction(bits.map(f64::from_bits).unwrap_or_default()),
        Json::List(values) => values.iter().map(unpacked).collect(),
        Json::Object(fields) => Json::Object(fields.iter().map(|(name, value)| (name, unpacked(value))).collect()),
        other => other.clone(),
    }
}

/// As Python's `json.dumps(value, separators=(",", ":"))`.
fn closely(value: &Json) -> String {
    match value {
        Json::List(values) => format!("[{}]", values.iter().map(closely).collect::<Vec<_>>().join(",")),
        Json::Object(fields) => format!("{{{}}}", fields.iter().map(|(name, value)| format!("{}:{}", Json::from(name).written(), closely(value))).collect::<Vec<_>>().join(",")),
        other => other.written(),
    }
}

/// The checksum by which a book has a long answer: of its JSON, with the fields of each object in the order of their names.
fn checksum(answer: &Json) -> String {
    sha256::of(closely(&plain(answer, true)).as_bytes()).chars().take(16).collect()
}

/// The first place where two answers differ, in words. `who`: whose the two are.
pub fn difference(who: (&str, &str), one: &Json, other: &Json, at: &str) -> Option<String> {
    match (one, other) {
        (Json::Object(ours), Json::Object(theirs)) => {
            let missing = theirs.names().find(|name| !ours.has(name)).map(|name| format!("{at}/{name}: only {} has it", who.1));
            let inside = |(name, value): (&str, &Json)| match theirs.get(name) {
                Some(there) => difference(who, value, there, &format!("{at}/{name}")),
                None => Some(format!("{at}/{name}: only {} has it", who.0)),
            };
            ours.iter().find_map(inside).or(missing)
        }
        (Json::List(ours), Json::List(theirs)) => {
            let inside = ours.iter().zip(theirs).enumerate().find_map(|(place, (one, other))| difference(who, one, other, &format!("{at}/{place}")));
            inside.or_else(|| (ours.len() != theirs.len()).then(|| format!("{at}: {} has {}, {} {}", who.0, ours.len(), who.1, theirs.len())))
        }
        _ if one == other => None,
        _ => Some(format!("{at}:\n    {:6} {}\n    {:6} {}", who.0, one.written(), who.1, other.written())),
    }
}

/// Prints how many steps are equal, and the runs that differ. With `first` it stops at the first that does.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = std::fs::read_to_string(file).map_err(|error| format!("{}: {error}", file.display()))?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    let book = head.get("book").and_then(Json::text).unwrap_or_default().to_owned();
    if head.get("format").and_then(Json::whole) != Some(1) {
        return Err("this is no book of format 1".to_owned());
    }
    let (mut run, mut send) = (String::new(), begun(&book, false)?);
    let (way, plugin) = (Way::new()?, if book == "plugin debugger" { "debugger" } else { "party_quester" });
    let (mut state, mut answer) = (Json::Null, Json::Null);
    let (mut equal, mut step, mut different) = (0, 0, Vec::<String>::new());
    for (number, line) in (2..).zip(lines) {
        let line = Json::parse(line).map_err(|why| format!("line {number}: {why}"))?;
        let (Some(name), Some(given), Some(python)) = (line.get("run").and_then(Json::text), line.get("given"), line.get("answer")) else {
            return Err(format!("line {number} lacks run, given or answer"));
        };
        if name != run {
            (run, step) = (name.to_owned(), 0);
            send = begun(&book, line.get("web").and_then(Json::truth) == Some(true))?;
        }
        step += 1;
        let mut given = changed(&state, given)?;
        if given.get("type").and_then(Json::text) == Some("state") {
            state = given.clone();
        }
        given = unpacked(&given);
        // Some runs show the Debugger readers of somebody else's extension. The core hands no such thing to a plugin that says what it reads, but the Debugger's own
        // code for it is compared all the same
        if !has_a_strange_name(&given) {
            given = web::plugins::as_it_gets(plugin, &given);
        }
        let sent = send(&given).and_then(|sent| sent.iter().try_for_each(|message| way.take(plugin, message)).map(|()| sent));
        let rust = sent.map(|sent| sent.last().map_or(Json::Null, compared));
        let why = if let Some(python) = python.get("sha256").and_then(Json::text) {
            rust.map(|rust| (checksum(&rust) != python).then(|| format!("the checksums differ; Rust {}", rust.written())))
        } else {
            if !python.is_null() {
                answer = changed(&answer, python)?;
            }
            let python = if python.is_null() { Json::Null } else { compared(&unpacked(&answer)) };
            rust.map(|rust| difference(("Python", "Rust"), &python, &rust, ""))
        };
        let why = why.unwrap_or_else(|why| Some(format!("could not be asked: {why}")));
        let Some(why) = why else {
            equal += 1;
            continue;
        };
        if show {
            println!("line {number}, {run}, step {step}: {why}");
        }
        if different.last() != Some(&run) {
            different.push(run.clone());
        }
        if first {
            break;
        }
    }
    println!("{book}: {equal} steps equal, {} runs differ", different.len());
    different.iter().take(20).for_each(|run| println!("  DIFFERENT: {run}"));
    Ok(some_went() && equal > 0 && different.is_empty())
}
