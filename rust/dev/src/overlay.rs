//! Compares the overlay's layout with the book that Python wrote (`tools/answers_overlay.py`).

use std::collections::{BTreeMap, HashMap};
use std::path::Path;

use crate::json_book::told_here;
use types::{Json, Object};

mod choices;
mod drawing;
mod hide;
mod looks;
pub mod made;
mod pieces;
mod places;
mod program;

/// What is made once and asked for many cases.
#[derive(Default)]
struct Made {
    hides: HashMap<String, overlay::hide::Hide>,
    patterns: HashMap<(String, bool), python::pattern::Pattern>,
}

/// Prints for each function how many cases are equal, and the numbers of those that differ. With `first` it stops at the first that does.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = crate::gzip::text(file)?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some("overlay"), Some(1)) {
        return Err("this is no book \"overlay\" of format 1".to_string());
    }
    let mut made = Made::default();
    let mut functions: BTreeMap<String, (usize, Vec<usize>)> = BTreeMap::new();
    for (number, line) in (1..).zip(lines) {
        let line = Json::parse(line).map_err(|why| format!("case {number}: {why}"))?;
        let (Some(function), Some(arguments), Some(python)) = (line.get("function").and_then(Json::text), line.get("arguments"), line.get("answer")) else {
            return Err(format!("case {number} lacks function, arguments or answer"));
        };
        let rust = answer(function, arguments, &mut made);
        let cases = functions.entry(function.to_string()).or_default();
        if rust.as_ref().is_ok_and(|rust| rust == python || told_here(rust.written()) == told_here(python.written())) {
            cases.0 += 1;
            continue;
        }
        cases.1.push(number);
        if show {
            let rust = rust.map_or_else(|why| format!("could not be asked: {why}"), |rust| rust.written());
            let case = line.get("case").map(Json::written).unwrap_or_default();
            println!("case {number}, {function}, {case}\n  given  {}\n  Python {}\n  Rust   {rust}", arguments.written(), python.written());
        }
        if first {
            break;
        }
    }
    for (function, (equal, different)) in &functions {
        println!("{function}: {equal} equal");
        if !different.is_empty() {
            println!("  DIFFERENT: {}", crate::book::first_ten(different.iter()));
        }
    }
    Ok(!functions.is_empty() && functions.values().all(|(_, different)| different.is_empty()))
}

fn answer(function: &str, given: &Json, made: &mut Made) -> Result<Json, String> {
    match function {
        "hide" => hide::hide(given, made),
        "hide_patterns" => hide::patterns(given, made),
        "hide_for_host" => hide::for_host(given),
        "card" => drawing::card(given),
        "game_shapes" => drawing::game_shapes(given),
        "dock" => drawing::dock(given),
        "notices" => drawing::notices(given),
        "now_line" => drawing::now_line(given),
        "texts" => drawing::texts(given),
        "mark" => drawing::mark(given),
        "settings_window" => drawing::settings_window(given),
        "layout" => places::layout(given),
        "shared_place" => places::shared_place(given),
        "overlay_settings" => choices::overlay_settings(given),
        "look_file" => looks::file(given),
        "look_tables" => looks::tables(given),
        "look_values" => Ok(looks::values()),
        "letters" => looks::letters(given),
        "fractions" => looks::fractions(given),
        "text" => looks::of_a_text(given),
        "pieces" => pieces::pieces(given),
        "own_controls" => program::own_controls(given),
        "over_the_game" => program::over_the_game(given),
        "pattern" => hide::pattern(given, made),
        _ => Err("Rust does not know this function".to_string()),
    }
}

fn text<'a>(given: &'a Json, name: &str) -> Result<&'a str, String> {
    given.get(name).and_then(Json::text).ok_or_else(|| format!("no text {name}"))
}

fn truth(given: &Json, name: &str) -> Result<bool, String> {
    given.get(name).and_then(Json::truth).ok_or_else(|| format!("no truth {name}"))
}

fn number(given: &Json, name: &str) -> Result<f64, String> {
    given.get(name).and_then(Json::number).ok_or_else(|| format!("no number {name}"))
}

/// A list; an empty one when there is none.
fn list<'a>(given: &'a Json, name: &str) -> &'a [Json] {
    given.get(name).and_then(Json::list).unwrap_or_default()
}

/// These numbers in their order; None when it is no list of so many.
fn numbers<const N: usize>(given: Option<&Json>) -> Option<[f64; N]> {
    given?.list()?.iter().filter_map(Json::number).collect::<Vec<_>>().try_into().ok()
}

fn count(given: &Json, name: &str) -> Result<usize, String> {
    given.get(name).and_then(Json::whole).and_then(|number| usize::try_from(number).ok()).ok_or_else(|| format!("no count {name}"))
}

fn whole(number: usize) -> Json {
    Json::from(i64::try_from(number).unwrap_or(i64::MAX))
}
