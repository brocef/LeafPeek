//! What a person (or an agent) says a recorded picture shows. Follows `leafpeek/frames/labels.py`.
//!
//! `labels.jsonl` lies in the recording's folder, one line for each labelled picture. Saving one label reads the file anew, replaces only that picture's
//! line and writes through a file beside it, so a draft that another program wrote meanwhile is kept. Only `mark_checked` sets `checked_by`. Labels
//! never guess: a value that is visible but not certain is left out of `values` and named in `uncertain`.

use std::io::ErrorKind;
use std::path::Path;

use files::{Files, as_text, read_text};
use types::{Json, Object};

use crate::Problem;
use crate::recording::text;

pub const FILE: &str = "labels.jsonl";
pub const VALUE_NAMES: [&str; 10] = ["level", "exp", "exp_percent", "exp_format", "hp", "hp_max", "mp", "mp_max", "character_name", "job"];

fn nothing() -> Json {
    Json::List(Vec::new())
}

pub fn new(frame: &str, display: &Object, drafted_by: &str) -> Object {
    let label = Object::new().with("frame", frame).with("display", display.clone()).with("values", Object::new());
    label.with("covered", nothing()).with("uncertain", nothing()).with("blurred", nothing()).with("drafted_by", drafted_by).with("checked_by", Json::Null)
}

/// Every label by its picture's file, in the order of the lines. A later line for the same picture counts. Python also ends a line at signs such as
/// U+2028, which it writes into a label as they are, and then cannot read the file again.
pub fn read(files: &dyn Files, recording: &Path) -> Result<Object, Problem> {
    let path = recording.join(FILE);
    let mut found = Object::new();
    let data = match files.read(&path) {
        // Any other error is told: who takes it for "no labels" loses them
        Err(why) if files::meant(&why) == ErrorKind::NotFound => return Ok(found),
        read => read.map_err(Problem::with(&path))?,
    };
    let text_of_all = read_text(&data).map_err(Problem::Value)?;
    for line in text_of_all.split('\n').filter(|line| !line.chars().all(python::is_space)) {
        let label = Json::parse(line).map_err(Problem::Value)?;
        found.set(text(&label, "frame")?.to_owned(), label);
    }
    Ok(found)
}

fn write(files: &dyn Files, recording: &Path, found: &Object) -> Result<(), Problem> {
    let (path, beside) = (recording.join(FILE), recording.join(format!("{FILE}.tmp")));
    let lines: String = found.iter().map(|(_, label)| label.written_in_letters() + "\n").collect();
    files.write(&beside, &as_text(&lines)).and_then(|()| files.sync(&beside)).map_err(Problem::with(&beside))?;
    files.replace(&beside, &path).map_err(Problem::with(&path))
}

/// Saves one picture's label, and keeps every other line as it is now on the disk. Never changes `checked_by`.
pub fn save(files: &dyn Files, recording: &Path, label: &Object) -> Result<(), Problem> {
    let mut found = read(files, recording)?;
    let mut label = label.clone();
    let frame = label.get("frame").and_then(Json::text).ok_or_else(|| Problem::Fault("'frame'".to_owned()))?.to_owned();
    let checked_by = match found.get(&frame) {
        Some(before) => before.get("checked_by").cloned().ok_or_else(|| Problem::Fault("'checked_by'".to_owned()))?,
        None => Json::Null,
    };
    label.set("checked_by", checked_by);
    found.set(frame, label);
    write(files, recording, &found)
}

pub fn mark_checked(files: &dyn Files, recording: &Path, frame: &str, who: &str) -> Result<(), Problem> {
    let mut found = read(files, recording)?;
    let Some(Json::Object(label)) = found.get_mut(frame) else { return Err(Problem::Fault(python::json::repr_text(frame))) };
    label.set("checked_by", who);
    write(files, recording, &found)
}

/// Adds a label that holds only the display's settings for each picture that has none. Gives how many it added.
pub fn prefill(files: &dyn Files, recording: &Path, frames: &[&str], display: &Object, drafted_by: &str) -> Result<usize, Problem> {
    let mut found = read(files, recording)?;
    let before = found.len();
    for frame in frames {
        if !found.has(frame) {
            found.set(*frame, new(frame, display, drafted_by));
        }
    }
    let added = found.len() - before;
    if added > 0 {
        write(files, recording, &found)?;
    }
    Ok(added)
}
