//! Compares the whole engine with Python's, over runs of pictures: `tools/answers_engine_runs.py`.

use std::collections::{BTreeMap, HashMap};
use std::path::Path;
use std::sync::Arc;

use serde_json::Value;

use crate::{book, pictures};

/// Compares each run, prints what differs, by its name and with the numbers of the runs and steps, and says whether nothing does. With `show` it prints the
/// first difference of each run too: a book of recorded pictures holds the names of players.
pub fn compare(file: &Path, root: &Path, show: bool, first: bool) -> Result<bool, String> {
    let (mut steps, mut different, mut said): (usize, BTreeMap<String, Vec<String>>, BTreeMap<String, usize>) = Default::default();
    let lines = book::lines(file, "engine_runs")?;
    for (run, line) in (1..).zip(&lines) {
        let line: Value = serde_json::from_str(line).map_err(|error| format!("run {run}: its line has another form, at column {}", error.column()))?;
        let mut loaded = HashMap::new();
        let mut load = |name: &str| {
            if let Some(pixels) = loaded.get(name) {
                return Ok(Arc::clone(pixels));
            }
            if loaded.len() > 40 {
                loaded.clear();
            }
            let pixels = Arc::new(pictures::decoded(&pictures::bytes(&root.join(name))?)?);
            loaded.insert(name.to_owned(), pixels.clone());
            Ok(pixels)
        };
        let rust = web::proof::engine_runs::answers(&line, &mut load).map_err(|why| format!("run {run}: {why}"))?;
        let python = line.get("answer").and_then(Value::as_array).ok_or("a run has no answer")?;
        steps += python.len();
        let mut shown = python.len() != rust.len();
        if shown {
            different.entry("the number of steps".to_owned()).or_default().push(run.to_string());
        }
        for (step, (python, rust)) in python.iter().zip(&rust).enumerate() {
            for event in python.get("events").and_then(Value::as_array).into_iter().flatten() {
                *said.entry(event.get(0).and_then(Value::as_str).unwrap_or_default().to_owned()).or_default() += 1;
            }
            for part in ["events", "values", "looked", "reading", "times", "asks", "in_play", "hurry", "log", "strip"] {
                let (one, other) = (python.get(part), rust.get(part));
                if one == other {
                    continue;
                }
                different.entry(part.to_owned()).or_default().push(format!("{run}.{step}"));
                if show && !std::mem::replace(&mut shown, true) {
                    println!("run {run}, step {step}, {part}:\n  Python {}\n  Rust   {}", one.unwrap_or(&Value::Null), other.unwrap_or(&Value::Null));
                }
            }
        }
        if first && !different.is_empty() {
            break;
        }
    }
    let told: Vec<_> = said.iter().map(|(kind, count)| format!("{kind} {count}")).collect();
    println!("{} runs, {steps} steps; Python's events: {}", lines.len(), told.join(", "));
    for (part, places) in &different {
        println!("different, {part}: {} ({}{})", places.len(), places.iter().take(10).cloned().collect::<Vec<_>>().join(", "), if places.len() > 10 { ", …" } else { "" });
    }
    if different.is_empty() && steps > 0 {
        println!("no difference");
    }
    Ok(different.is_empty() && steps > 0)
}
