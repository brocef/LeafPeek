//! Reads the pictures of an answer book and compares what is read with what Python read from them.

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

use reader::panels::Panel;
use serde::Deserialize;
use serde_json::{Map, Value};
use web::panels_named;

use python::sha256;

use crate::{pictures, reading};

/// How a picture is to be read, and where it lies. A list for the timing has no more than this; an answer book has the answers beside it.
#[derive(Deserialize)]
pub struct Asked {
    /// Below the root of the pictures.
    pub picture: String,
    pub sha256: Option<String>,
    pub browser: bool,
    pub letters: String,
    /// Whether another recording begins here, so that what was remembered is to be forgotten. Only a list for the timing says so.
    #[serde(default)]
    pub new: bool,
}

/// One picture of an answer book.
#[derive(Deserialize)]
struct Line {
    #[serde(flatten)]
    asked: Asked,
    #[serde(flatten)]
    answer: Map<String, Value>,
}

/// The panels that a book's first line names (`"panels"`), or else the status bar and the NPC shop.
pub fn panels(first: &Value) -> Result<Vec<&'static dyn Panel>, String> {
    let names = first.get("panels").map(|names| serde_json::from_value::<Vec<String>>(names.clone())).transpose().map_err(|_| "the book's panels are no list of names")?;
    panels_named(names.as_deref())
}

/// The lines of a book of this kind after its first, which must say what it is.
pub fn lines(file: &Path, kind: &str) -> Result<Vec<String>, String> {
    Ok(opened(file, kind)?.1)
}

/// A book's first line, which must say that it is of this kind, and the others.
fn opened(file: &Path, kind: &str) -> Result<(Value, Vec<String>), String> {
    let text = std::fs::read_to_string(file).map_err(|error| format!("{}: {error}", file.display()))?;
    let mut lines = text.lines().filter(|line| !line.trim().is_empty());
    let first: Value = serde_json::from_str(lines.next().unwrap_or_default()).map_err(|error| format!("the first line of the book: {error}"))?;
    if first.get("book").and_then(Value::as_str) != Some(kind) || first.get("format").and_then(Value::as_u64) != Some(1) {
        return Err(format!("this is no book \"{kind}\" of format 1"));
    }
    let lines = lines.map(str::to_string).collect();
    Ok((first, lines))
}

/// What differs, by what it is ("value level", "area hp_text", "unread"), with the numbers of the pictures.
#[derive(Default)]
struct Differences(BTreeMap<String, BTreeSet<usize>>);

/// Compares, prints what differs, and says whether nothing does. With `first` it stops after the first picture that differs. A
/// book in which nothing was read counts as different: it shows nothing.
pub fn compare(file: &Path, root: &Path, show: bool, first: bool) -> Result<bool, String> {
    let (head, lines) = opened(file, "analyse")?;
    let panels = panels(&head)?;
    let (mut differences, mut compared, mut values) = (Differences::default(), 0, 0);
    for (number, line) in (1..).zip(&lines) {
        if first && !differences.0.is_empty() {
            break;
        }
        let line: Line = serde_json::from_str(line).map_err(|error| format!("picture {number}: its line in the book has another form: {}", kind_of(&error)))?;
        let ours = match read(&line.asked, root, &panels) {
            Ok(ours) => ours,
            Err(why) => {
                println!("picture {number} was not read: {why}");
                differences.0.entry("not read".to_string()).or_default().insert(number);
                continue;
            }
        };
        compared += 1;
        values += line.answer.get("readings").and_then(Value::as_object).map_or(0, |all| all.values().filter(|one| one.get("value").is_some_and(|value| !value.is_null())).count());
        for (what, python, rust) in different(&line.answer, &ours) {
            if show {
                println!("picture {number}, {what}:\n  Python {}\n  Rust   {}", written(python), written(rust));
            }
            differences.0.entry(what).or_default().insert(number);
        }
    }
    println!("{compared} of {} pictures compared, {values} values that Python read", lines.len());
    for (what, numbers) in &differences.0 {
        println!("different, {what}: {}", first_ten(numbers.iter()));
    }
    if values == 0 {
        println!("Python read nothing from these pictures, so nothing was compared.");
    } else if differences.0.is_empty() {
        println!("no difference");
    }
    Ok(differences.0.is_empty() && values > 0)
}

/// The names of the pictures of a book, each once.
pub fn names(file: &Path) -> Result<BTreeSet<String>, String> {
    lines(file, "analyse")?.iter().map(|line| serde_json::from_str::<Asked>(line).map(|asked| asked.picture).map_err(|error| kind_of(&error))).collect()
}

/// How many there are, and the first ten of them.
pub fn first_ten<'a>(numbers: impl ExactSizeIterator<Item = &'a usize>) -> String {
    let (count, first) = (numbers.len(), numbers.take(10).map(ToString::to_string).collect::<Vec<_>>());
    format!("{count} ({}{})", first.join(", "), if count > 10 { ", …" } else { "" })
}

/// What went wrong and where, without the words of the line, which may be a player's.
fn kind_of(error: &serde_json::Error) -> String {
    format!("{:?} error at column {}", error.classify(), error.column())
}

fn read(asked: &Asked, root: &Path, panels: &[&dyn Panel]) -> Result<Map<String, Value>, String> {
    let data = pictures::bytes(&root.join(&asked.picture))?;
    if asked.sha256.as_ref().is_some_and(|expected| *expected != sha256::of(&data)) {
        return Err("it is another file than the one that Python read".to_string());
    }
    let analysis = reading::read(&pictures::decoded(&data)?, panels, asked.browser, &asked.letters, None, &mut |_| ())?;
    match serde_json::to_value(analysis).map_err(|error| error.to_string())? {
        Value::Object(answer) => Ok(answer),
        _ => Err("the answer is no object".to_string()),
    }
}

fn written(value: Option<&Value>) -> String {
    value.map_or("(not there)".to_string(), ToString::to_string)
}

/// Everything in which the two answers differ, each with its name and what stands in either. Each value and each reason of a reading counts by
/// itself, and each area as a whole. Whatever else a book tells of a picture is compared too, so that nothing in it is overlooked.
fn different<'a>(python: &'a Map<String, Value>, rust: &'a Map<String, Value>) -> Vec<(String, Option<&'a Value>, Option<&'a Value>)> {
    let mut found = Vec::new();
    for part in python.keys().chain(rust.keys()).collect::<BTreeSet<_>>() {
        let sides = (python.get(part), rust.get(part));
        let (Some(Value::Object(one)), Some(Value::Object(other))) = sides else {
            if sides.0 != sides.1 {
                found.push((part.clone(), sides.0, sides.1));
            }
            continue;
        };
        for name in one.keys().chain(other.keys()).collect::<BTreeSet<_>>() {
            let (one, other) = (one.get(name), other.get(name));
            if one == other {
                continue;
            }
            if part != "readings" {
                found.push((format!("{part} {name}"), one, other));
                continue;
            }
            for field in ["value", "reason"] {
                let (one, other) = (one.and_then(|reading| reading.get(field)), other.and_then(|reading| reading.get(field)));
                if one != other {
                    found.push((format!("{field} {name}"), one, other));
                }
            }
        }
    }
    found
}

#[cfg(test)]
mod tests {
    use serde_json::{Value, json};

    use super::{Line, compare, different};

    fn object(value: Value) -> serde_json::Map<String, Value> {
        value.as_object().cloned().unwrap_or_default()
    }

    fn names(python: Value, rust: Value) -> Vec<String> {
        different(&object(python), &object(rust)).into_iter().map(|(name, ..)| name).collect()
    }

    #[test]
    fn each_thing_that_differs_is_named() {
        let python = json!({"scale": 1, "readings": {"hp": {"value": 5, "reason": ""}, "mp": {"value": {"f64": "3ff0000000000000"}, "reason": ""}}, "areas": {"hp_text": {"x": 3}}, "unread": []});
        assert_eq!(names(python.clone(), python.clone()), Vec::<String>::new());
        let rust =
            json!({"scale": 2, "readings": {"hp": {"value": null, "reason": "covered"}, "mp": {"value": {"f64": "3ff0000000000001"}, "reason": ""}}, "areas": {}, "unread": [{}]});
        assert_eq!(names(python, rust), ["areas hp_text", "value hp", "reason hp", "value mp", "scale", "unread"]);
    }

    #[test]
    fn a_reading_that_only_one_has_differs() {
        let some = json!({"readings": {"job": {"value": null, "reason": "unreadable"}}});
        assert_eq!(names(some, json!({"readings": {}})), ["value job", "reason job"]);
    }

    #[test]
    fn with_first_nothing_is_read_after_a_picture_that_differs() -> Result<(), std::io::Error> {
        let folder = std::env::temp_dir().join(format!("leafpeek-dev-first-{}", std::process::id()));
        std::fs::create_dir_all(&folder)?;
        let book = folder.join("book.jsonl");
        // The picture is not there, and the line after it is none of a book, which only a program that goes on can find out.
        std::fs::write(&book, "{\"book\": \"analyse\", \"format\": 1}\n{\"picture\": \"a.png\", \"browser\": false, \"letters\": \"windows\"}\n{}\n")?;
        let (first, all) = (compare(&book, &folder, false, true), compare(&book, &folder, false, false));
        std::fs::remove_dir_all(&folder)?;
        assert_eq!(first, Ok(false));
        assert!(all.is_err());
        Ok(())
    }

    #[test]
    fn a_line_is_taken_apart_into_what_is_asked_and_what_is_answered() -> Result<(), serde_json::Error> {
        let line: Line = serde_json::from_str(r#"{"picture": "a.png", "sha256": "00", "browser": true, "letters": "windows", "scale": 1, "readings": {}, "more": 3}"#)?;
        assert_eq!((line.asked.picture.as_str(), line.asked.browser, line.asked.letters.as_str()), ("a.png", true, "windows"));
        assert_eq!(line.answer.keys().collect::<Vec<_>>(), ["more", "readings", "scale"]);
        Ok(())
    }
}
