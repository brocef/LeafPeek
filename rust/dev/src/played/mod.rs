//! The books of evenings that the Market Analyzer played: `market-played.jsonl.gz`, and `market-refused.jsonl.gz` with a database that refuses the visits of one shop. A plugin that takes its
//! place, in whatever language, has to answer the same. The Progression Tracker's,
//! `tracker-played.jsonl.gz`, has the same form: its Rust version wrote it, nothing writes it anew, and `npm test` plays it (`plugins/test/books.test.ts`).
//!
//! **Form:** gzip, UTF-8, a JSON object in each line. The first has `book`, `format`, `leafpeek`, the version that gave the answers, and how many `runs` and
//! `messages` follow, so that a book that was cut off is no book. Each other line is one message of a run, in their order:
//!
//! - `run`: the run's name. Each run begins with a plugin that knows nothing and an empty folder, so it can be read without the runs before it.
//! - `web`, in a run's first line: whether the plugin runs in a web page.
//! - `ahead`, in a run's first line: how many whole seconds the computer's clock is ahead of LeafPeek's own, which every time in a message is of (`clocks`).
//!   Where it is missing, both say the same.
//! - `date`: the date and time with its zone from here on, for who asks for it.
//! - `clock`: the seconds since 1970 from here on. Where it is missing, a state sets the clock to its own `time` and `ahead`, and another message leaves it as it is. Before both it is `ahead`.
//!   A clock that only measures how long something takes stands still.
//! - `laid`: what somebody else puts into the plugin's folder before the message, by the names of the files: a text, null for a file that is taken away,
//!   `{"folder": true}` for a folder in its place, `{"bytes": hexadecimal digits}` for what is no text, or for an SQLite database `{"database": {"schema": [the
//!   statements that make it], "rows": {table: [each row, with its number first]}}}`.
//! - `given`: the message as the host sends it to this plugin: a state has only the values that its `reads` names. A `hello` starts the plugin anew on the
//!   folder as it is. The plugin's folder that it names is made up.
//! - `answer`: the drawing that came back, null when none did. No message here ever brought back more than one.
//! - `files`: the files that changed through the plugin, in the form of `laid`. What was only laid is not told again.
//! - `database`: of the database `scans.sqlite3`, for each table that changed, the rows that are `gone` and `new`, each with its number first.
//! - `log`: the lines that the plugin wrote into its log.
//!
//! A state, and an answer, can say only what differs from the last one of the run (`form`), as in the books of the small plugins.
//!
//! **What counts as the same:** the values, so 1.0 is 1, and the order of an object's fields is free. In a file whose name ends in `.json` the value counts, in
//! `.jsonl` the value of each line, in the database its rows, and in any other file the bytes. Where a file cannot be written or opened, the notice ends with the
//! system's own words ("Is a directory"). Another system says it otherwise, and a plugin in another language need not have them.
//!
//! **What is given** is what a host sends: `seen` makes each state and event by the engine's own rules. The runs of the older book of the Tracker, with
//! which its book begins, are the exception: they are those of Python's tests, some of which no host would send.
//!
//! `leafpeek-dev write-played` writes the Market Analyzer's. What is played is in `market`.

pub mod clocks;
pub mod form;
mod market;
mod messages;
mod playing;
mod seen;

use std::path::{Path, PathBuf};

use types::{Json, Object};

use crate::changes::{changed, difference, plain};
use crate::making::repository::Repository;
use crate::{gzip, side_by_side};
pub use messages::Chance;
use playing::{Became, Beside, Of, Playing};

const FORMAT: i64 = 1;
pub const HELP: &str = "leafpeek-dev write-played [--into <folder>]
    Plays the made-up evenings of the Market Analyzer, and writes their two books in rust/books anew, or in this folder. Only for when it is to answer otherwise.
leafpeek-dev write-played --tries|--tries-refused <first> <last> <file.jsonl.gz>
    Writes a book of the runs that these numbers make by chance, to find one that notices a planted fault. Its number then goes into `KEPT` (dev/src/played/).";

/// Whether what is clicked, searched or turned has to be in the last drawing. The plugin passes over what is not, so such a message plays nothing.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
enum Click {
    /// The book is not written if it is not there.
    #[default]
    OnWhatIsDrawn,
    /// The message is left out if it is not there.
    OnlyIfDrawn,
    /// It is not there, or may not be, and is played all the same.
    Meant,
}

/// One message, with what is told beside it.
#[derive(Debug, Clone)]
struct Step {
    beside: Beside,
    message: Json,
    click: Click,
}

impl Step {
    /// A state is cut to what the plugin's `reads` names, as the host does.
    fn new(of: Of, beside: Beside, message: &Json) -> Self {
        Self { beside, message: web::plugins::as_it_gets(of.plugin(), message), click: Click::default() }
    }
}

/// Whether the drawing has a part with this id.
fn has_id(drawing: &Json, id: &str) -> bool {
    match drawing {
        Json::Object(fields) => fields.get("id").and_then(Json::text) == Some(id) || fields.iter().any(|(_, value)| has_id(value, id)),
        Json::List(values) => values.iter().any(|value| has_id(value, id)),
        _ => false,
    }
}

/// What is played, before anything has answered.
#[derive(Debug, Clone)]
struct Run {
    name: String,
    /// How its two clocks were put apart.
    apart: clocks::Apart,
    steps: Vec<Step>,
}

/// The runs as they are put together, with one clock.
fn one_clock(of: Of) -> Result<Vec<Run>, String> {
    match of {
        Of::Market => market::runs(),
        Of::Refused => market::refused(),
    }
}

fn runs(of: Of) -> Result<Vec<Run>, String> {
    one_clock(of)?.into_iter().map(clocks::apart).collect()
}

/// How many are played or compared side by side.
pub fn at_once() -> usize {
    std::thread::available_parallelism().map_or(1, usize::from).clamp(1, 6)
}

fn is_state(message: &Json) -> bool {
    message.get("type").and_then(Json::text) == Some("state")
}

/// The run's lines, each with its end.
fn played(run: &Run) -> Result<String, String> {
    let mut playing = Playing::new(run.apart.ahead())?;
    let (mut state, mut answer, mut lines) = (Json::Null, Json::Null, String::new());
    for (number, step) in run.steps.iter().enumerate() {
        let wrong = |why: String| format!("{}, message {}: {why}", run.name, number + 1);
        if let Some(id) = step.message.get("id").and_then(Json::text).filter(|id| step.click != Click::Meant && !has_id(&answer, id)) {
            if step.click == Click::OnlyIfDrawn {
                continue;
            }
            return Err(wrong(format!("the last drawing has nothing with the id \"{id}\"")));
        }
        let became = playing.tell(&step.beside, &step.message).map_err(wrong)?;
        let mut line = Object::new().with("run", run.name.as_str());
        if number == 0 {
            line.set("web", false); // whether it runs in a web page, which only the Progression Tracker asks
            line.set("ahead", run.apart.ahead());
        }
        let Beside { clock, laid } = &step.beside;
        clock.iter().for_each(|clock| line.set("clock", *clock));
        if !laid.is_empty() {
            line.set("laid", laid.clone());
        }
        if is_state(&step.message) {
            line.set("given", form::change(&state, &step.message));
            state = step.message.clone();
        } else {
            line.set("given", step.message.clone());
        }
        line.set("answer", if became.answer.is_null() { Json::Null } else { form::change(&answer, &became.answer) });
        if !became.answer.is_null() {
            answer = became.answer;
        }
        became.database.into_iter().for_each(|database| line.set("database", database));
        if !became.log.is_empty() {
            line.set("log", became.log.into_iter().map(Json::from).collect::<Json>());
        }
        lines += &(Json::from(line).written() + "\n");
    }
    Ok(lines)
}

/// The whole book as a text. `leafpeek`: the version that its first line names.
fn book(of: Of, leafpeek: &str) -> Result<String, String> {
    book_of(of, leafpeek, &runs(of)?)
}

fn book_of(of: Of, leafpeek: &str, runs: &[Run]) -> Result<String, String> {
    for (number, run) in runs.iter().enumerate() {
        if runs.iter().take(number).any(|before| before.name == run.name) {
            return Err(format!("two runs are called \"{}\"", run.name));
        }
    }
    let lines = side_by_side::answers(runs, at_once(), played).into_iter().collect::<Result<String, _>>()?;
    let messages = lines.lines().count() as i64;
    let head = Object::new().with("book", of.book()).with("format", FORMAT).with("leafpeek", leafpeek).with("runs", runs.len() as i64).with("messages", messages);
    Ok(Json::from(head).written() + "\n" + &lines)
}

/// The folder that these words name for the books: `--into <folder>`, or rust/books. None for other words.
pub fn into(words: &[String], command: &str) -> Result<Option<PathBuf>, String> {
    Ok(match words {
        [] => Some(Repository::own().map_err(|refusal| format!("{command}: {refusal}"))?.top().join("rust/books")),
        [into, folder] if into == "--into" => Some(folder.into()),
        _ => None,
    })
}

/// `leafpeek-dev write-played`.
pub fn write(words: &[String]) -> Result<bool, String> {
    if let [tries, first, last, file] = words
        && let Some(of) = [("--tries", Of::Market), ("--tries-refused", Of::Refused)].into_iter().find(|(word, _)| word == tries).map(|(_, of)| of)
    {
        let number = |word: &String| word.parse::<u64>().map_err(|_| HELP.to_owned());
        let one = |number| clocks::apart(if of == Of::Market { market::by_chance(number) } else { market::refused_by_chance(number)? });
        let runs = (number(first)?..=number(last)?).map(one).collect::<Result<Vec<Run>, _>>()?;
        std::fs::write(file, gzip::packed_text(&book_of(of, env!("CARGO_PKG_VERSION"), &runs)?)).map_err(|error| files::said(&error, Path::new(file)))?;
        return Ok(true);
    }
    let folder = into(words, "write-played")?.ok_or(HELP)?;
    for of in Of::ALL {
        let text = book(of, env!("CARGO_PKG_VERSION"))?;
        let (packed, file) = (gzip::packed_text(&text), folder.join(of.file()));
        std::fs::write(&file, &packed).map_err(|error| files::said(&error, &file))?;
        let counted = Counted::of(&text)?;
        println!("{}: {} runs, {} messages, {} bytes, {} unpacked", of.file(), counted.runs, counted.messages, packed.len(), text.len());
    }
    Ok(true)
}

struct Counted {
    runs: usize,
    messages: usize,
}

impl Counted {
    fn of(text: &str) -> Result<Self, String> {
        let (_, lines) = opened(text)?;
        Ok(Self { runs: by_run(&lines)?.len(), messages: lines.len() })
    }
}

/// Which plugin a book is of, and its lines after the first, each with its number.
fn opened(text: &str) -> Result<(Of, Vec<Line>), String> {
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    let book = head.get("book").and_then(Json::text).unwrap_or_default();
    if book == "plugin tracker" {
        return Err("the Progression Tracker's book is played by `npm test` (plugins/test/books.test.ts), since the Tracker is written in TypeScript".to_owned());
    }
    let of = Of::ALL.into_iter().find(|of| of.book() == book && head.get("format").and_then(Json::whole) == Some(FORMAT));
    let of = of.ok_or(format!("this is no book of played evenings of format {FORMAT}"))?;
    let lines = (2..).zip(lines).map(|(number, line)| Ok((number, Json::parse(line).map_err(|why| format!("line {number}: {why}"))?)));
    let lines = lines.collect::<Result<Vec<Line>, String>>()?;
    let there = [("runs", by_run(&lines)?.len()), ("messages", lines.len())];
    for (name, there) in there {
        let told = head.get(name).and_then(Json::whole).ok_or(format!("the first line does not say how many {name} there are"))?;
        if usize::try_from(told) != Ok(there) {
            return Err(format!("the first line tells of {told} {name}, and there are {there}: a part is missing"));
        }
    }
    Ok((of, lines))
}

/// A line of the book with its number.
type Line = (usize, Json);

/// The lines of each run, with its name.
fn by_run(lines: &[Line]) -> Result<Vec<(&str, &[Line])>, String> {
    let name = |line: &Json| line.get("run").and_then(Json::text).map(str::to_owned);
    let runs = lines.chunk_by(|(_, one), (_, other)| name(one) == name(other));
    runs.map(|run| {
        let (number, first) = run.first().ok_or("a run without a line")?;
        Ok((first.get("run").and_then(Json::text).ok_or(format!("line {number} names no run"))?, run))
    })
    .collect()
}

/// The first line of a run that is answered otherwise now, and what differs; None when all is as in the book.
fn differs(run: &[Line]) -> Result<Option<String>, String> {
    const WHO: (&str, &str) = ("book", "now");
    let ahead = run.first().and_then(|(_, line)| line.get("ahead")).map_or(Some(0), Json::whole).ok_or("an ahead that is no whole number")?;
    let mut playing = Playing::new(ahead)?;
    let (mut state, mut answer) = (Json::Null, Json::Null);
    for (number, line) in run {
        let (Some(given), Some(expected)) = (line.get("given"), line.get("answer")) else {
            return Err(format!("line {number} lacks given or answer"));
        };
        let given = changed(&state, given).map_err(|why| format!("line {number}: {why}"))?;
        if is_state(&given) {
            state = given.clone();
        }
        let expected = if expected.is_null() {
            Json::Null
        } else {
            answer = changed(&answer, expected).map_err(|why| format!("line {number}: {why}"))?;
            answer.clone()
        };
        let beside = Beside { clock: line.get("clock").and_then(Json::number), laid: line.get("laid").and_then(Json::object).cloned().unwrap_or_default() };
        let Became { answer: now, database, log } = match playing.tell(&beside, &given) {
            Ok(became) => became,
            Err(why) => return Ok(Some(format!("line {number}: could not be asked: {why}"))),
        };
        let none = || Json::Null;
        let log = if log.is_empty() { none() } else { log.into_iter().map(Json::from).collect() };
        let parts = [("answer", expected, now), ("database", none(), database.unwrap_or_default()), ("log", none(), log)];
        for (name, expected, now) in parts {
            let expected = if name == "answer" { expected } else { line.get(name).cloned().unwrap_or_default() };
            if let Some(why) = difference(WHO, &plain(&expected, false), &plain(&now, false), name) {
                return Ok(Some(format!("line {number}: {why}")));
            }
        }
    }
    Ok(None)
}

/// Prints how many runs are answered as in the book, and those that are not. With `first` it stops soon after the first that is not.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = gzip::text(file)?;
    let (of, lines) = opened(&text)?;
    let runs = by_run(&lines)?;
    let is_found = std::sync::atomic::AtomicBool::new(false);
    let one = |(_, run): &(&str, &[Line])| {
        if first && is_found.load(std::sync::atomic::Ordering::Relaxed) {
            return Ok(None);
        }
        let found = differs(run);
        if matches!(found, Ok(Some(_))) {
            is_found.store(true, std::sync::atomic::Ordering::Relaxed);
        }
        found
    };
    let (mut different, mut equal) = (Vec::new(), 0);
    for ((name, _), found) in runs.iter().zip(side_by_side::answers(&runs, at_once(), one)) {
        match found.map_err(|why| format!("{name}: {why}"))? {
            Some(why) => different.push((*name, why)),
            None => equal += 1,
        }
    }
    println!("{}: {equal} of {} runs equal, {} messages", of.book(), runs.len(), lines.len());
    for (name, why) in &different {
        println!("  DIFFERENT: {name}{}", if show { format!(", {why}") } else { String::new() });
    }
    Ok(different.is_empty() && equal > 0)
}

#[cfg(test)]
mod tests;
