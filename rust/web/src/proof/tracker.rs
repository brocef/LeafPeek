//! The Progression Tracker's sequences (`tools/answers_tracker.py`): after each step what it says, as far as that differs from the step before.

use std::collections::BTreeMap;

use serde_json::{Map, Value, json};
use tracker::bag::{Bag, Name, Part, Place, SLOTS, Thing};

use super::arrays::fraction;

/// What the function of this name gives in Rust, in the book's form.
pub fn answer(function: &str, arguments: &Map<String, Value>) -> Result<Value, String> {
    match function {
        "tracker_bag" => bag(arguments).ok_or_else(|| "a step has another form than Rust knows".to_string()),
        _ => Err(format!("Rust has no function {function} for the book")),
    }
}

/// null when it was not read, 0 for an empty place, "?" for a thing without a name, else the name and the count.
fn place(told: &Value) -> Option<Option<Place>> {
    Some(match told {
        Value::Null => None,
        Value::Number(_) => Some(Place::Empty),
        Value::String(_) => Some(Place::Unnamed),
        told => Some(Place::Thing(Thing { name: told.get(0)?.as_str()?.into(), count: told.get(1)?.as_i64()? })),
    })
}

fn part(told: &Value) -> Option<Part> {
    match told {
        Value::String(text) if text == "whole" => Some(Part::Whole),
        told => told.as_f64().map(Part::Row),
    }
}

fn said(bag: &Bag) -> BTreeMap<String, Value> {
    let counts = bag.names().into_iter().map(|name| {
        let (gained, used) = bag.count(&name);
        (format!("={name}"), json!([gained, used, bag.checked(&name), bag.told_of(&name)]))
    });
    let looked = bag.looked().map(|(part, at)| match part {
        Part::Whole => json!(["whole", fraction(at)]),
        Part::Row(row) => json!([row as i64, fraction(at)]),
    });
    let others = [("looked", looked.collect()), ("seen", json!(bag.was_seen())), ("unnamed", json!(bag.unnamed())), ("from_the_start", json!(bag.from_the_start()))];
    counts.chain(others.into_iter().map(|(key, value)| (key.to_owned(), value))).collect()
}

/// The counting rule for one tab alone.
fn bag(arguments: &Map<String, Value>) -> Option<Value> {
    let tab = ["equip", "use", "etc"].into_iter().find(|tab| arguments.get("tab").and_then(Value::as_str) == Some(tab))?;
    let mut bag = Bag::new(tab, arguments.get("start")?.as_f64()?);
    let (mut places, mut before, mut answers) = (vec![None; SLOTS], BTreeMap::new(), Vec::new());
    for step in arguments.get("steps")?.as_array()? {
        let (what, given) = step.as_array()?.split_first()?;
        let name = |at: usize| given.get(at).and_then(Value::as_str).map(Name::from);
        let whole = |at: usize| given.get(at).and_then(Value::as_i64);
        match what.as_str()? {
            "look" => {
                for (i, told) in given.get(2)?.as_object()? {
                    *places.get_mut(i.parse::<usize>().ok()?)? = place(told)?;
                }
                bag.look(given.first()?.as_f64()?, part(given.get(1)?), &places);
            }
            "told" => bag.told(given.first()?.as_f64()?, &name(1)?, whole(2)?),
            "keep" => bag.keep(&name(0)?, whole(1)?, whole(2)?, whole(3)?),
            "closed" => bag.closed(),
            "forget" => bag.forget(given.first().and_then(Value::as_bool).unwrap_or(false)),
            "ending" => bag.ending = true,
            _ => return None,
        }
        let now = said(&bag);
        answers.push(now.iter().filter(|(key, value)| before.get(*key) != Some(*value)).map(|(key, value)| (key.clone(), value.clone())).collect::<Map<_, _>>());
        before = now;
    }
    Some(json!(answers))
}
