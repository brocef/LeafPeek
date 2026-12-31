//! Compares the whole engine with Python's, over runs of pictures: `tools/answers_engine_runs.py`.

use std::collections::{BTreeMap, HashMap};
use std::path::Path;
use std::sync::Arc;

use serde_json::Value;

use crate::{book, pictures};

/// Compares each run, prints what differs, by its name and with the numbers of the runs and steps, and says whether nothing does. With `show` it prints the
/// first difference of each run too: a book of recorded pictures holds the names of players.
pub fn compare(file: &Path, root: &Path, show: bool, first: bool) -> Result<bool, String> {
    let (mut steps, mut newer, mut different, mut said): (usize, usize, BTreeMap<String, Vec<String>>, BTreeMap<String, usize>) = Default::default();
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
        let mut rust = web::proof::engine_runs::answers(&line, &mut load).map_err(|why| format!("run {run}: {why}"))?;
        let python = line.get("answer").and_then(Value::as_array).ok_or("a run has no answer")?;
        steps += python.len();
        if line.get("browser").and_then(Value::as_bool) == Some(true) {
            newer += without_the_dragged_item(python, &mut rust);
        }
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
    if newer > 0 {
        println!("in {newer} steps the dragged item is read from a browser's picture, and taken out of Rust's answers first: Python never had it");
    }
    for (part, places) in &different {
        println!("different, {part}: {} ({}{})", places.len(), places.iter().take(10).cloned().collect::<Vec<_>>().join(", "), if places.len() > 10 { ", …" } else { "" });
    }
    if different.is_empty() && steps > 0 {
        println!("no difference");
    }
    Ok(different.is_empty() && steps > 0)
}

/// Takes out what a browser's picture of the inventory beside a player's shop now says of a dragged item, which Python never read: the value, its area, and the place in which
/// a page looks for changes. In how many steps something was there. It goes only where Python has nothing of the kind, so that a difference in anything else stays.
fn without_the_dragged_item(python: &[Value], rust: &mut [Value]) -> usize {
    const NAME: &str = "dragged_item";
    let (mut found, mut read, mut last) = (0, false, None);
    for (python, rust) in python.iter().zip(rust) {
        let before = rust.clone();
        // What is otherwise than in the step before, and all names in their order where that changed
        if let Some(values) = rust.pointer_mut("/values/0").and_then(Value::as_object_mut) {
            read |= values.remove(NAME).is_some();
        }
        if let Some(order) = rust.pointer_mut("/values/1").and_then(Value::as_array_mut) {
            order.retain(|name| name.as_str() != Some(NAME));
        }
        if let Some(looked) = rust.get_mut("looked").and_then(Value::as_object_mut)
            && let Some(areas) = looked.get_mut("areas").and_then(Value::as_array_mut)
        {
            areas.retain(|area| area.get(0).and_then(Value::as_str) != Some(NAME));
            // A step has them only where they are otherwise than in the one before. Before the dragged item was read once, one that repeats them is a fault
            if last.replace(areas.clone()).as_ref() == Some(areas) && read {
                looked.remove("areas");
            }
        }
        // Its panel is the last of those that are read there, so its place is one more at the end
        let asked = python.pointer("/asks/places").and_then(Value::as_array);
        if let Some((asked, places)) = asked.zip(rust.pointer_mut("/asks/places").and_then(Value::as_array_mut))
            && read
            && places.len() == asked.len() + 1
            && places.starts_with(asked)
        {
            places.pop();
        }
        found += usize::from(before != *rust);
    }
    found
}

#[cfg(test)]
#[allow(clippy::indexing_slicing)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn only_the_dragged_item_is_taken_out() {
        let step = |areas: Value, places: Value, values: Value| json!({"values": values, "looked": {"time": 1, "areas": areas}, "asks": {"places": places}});
        let python = [step(json!([["shop", 1]]), json!([[1, 2]]), json!([{"shop": 5}, ["shop"]])), json!({"values": [{}], "looked": {"time": 1}, "asks": {"places": [[1, 2]]}})];
        let read = || {
            let first = step(json!([["shop", 1], ["dragged_item", 2]]), json!([[1, 2], [3, 4]]), json!([{"shop": 5, "dragged_item": 6}, ["shop", "dragged_item"]]));
            [first, step(json!([["dragged_item", 2], ["shop", 1]]), json!([[1, 2], [3, 4]]), json!([{}]))]
        };
        let mut rust = read();
        assert_eq!((without_the_dragged_item(&python, &mut rust), &rust), (2, &python));
        // Anything else that differs stays
        let mut other = read();
        other[0]["values"][0]["shop"] = json!(7);
        other[1]["looked"]["areas"][1][1] = json!(8);
        without_the_dragged_item(&python, &mut other);
        assert!(other[0] != python[0] && other[1] != python[1]);
        // Areas told again before one was read are a fault of Rust's
        let once = || step(json!([["shop", 1]]), json!([[1, 2]]), json!([{"shop": 5}, ["shop"]]));
        let mut again = [once(), once()];
        assert_eq!((without_the_dragged_item(&[once(), once()], &mut again), &again), (0, &[once(), once()]));
        // One place more says nothing where no such item was read
        let mut place = [step(json!([["shop", 1]]), json!([[1, 2], [3, 4]]), json!([{"shop": 5}, ["shop"]]))];
        assert_eq!(without_the_dragged_item(&python, &mut place), 0);
        assert!(place[0] != python[0]);
    }
}
