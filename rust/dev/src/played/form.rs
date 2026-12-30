//! What a line holds when it says only what changed: `{"~": {name: change}, "-": [names that are gone]}`, where a name is a field's or a place in a list. Any
//! other value stands for itself. `small_plugins::changed` reads it.

use types::{Json, Object};

use crate::small_plugins::changed;

/// The change that makes `now` of `before`, or `now` itself where that says it better.
pub fn change(before: &Json, now: &Json) -> Json {
    let found = match (before, now) {
        (Json::Object(before), Json::Object(now)) => of_objects(before, now),
        (Json::List(before), Json::List(now)) if before.len() == now.len() => {
            let places = before.iter().zip(now).enumerate().filter(|(_, (before, now))| before.written() != now.written());
            Object::new().with("~", places.map(|(place, (before, now))| (place.to_string(), change(before, now))).collect::<Object>())
        }
        _ => return now.clone(),
    };
    let found = Json::from(found);
    // The order of an object's fields is kept too: a new field can only be put at the end
    let is_exact = changed(before, &found).is_ok_and(|made| made.written() == now.written());
    if is_exact { found } else { now.clone() }
}

fn of_objects(before: &Object, now: &Object) -> Object {
    let new = now.iter().filter_map(|(name, now)| match before.get(name) {
        Some(before) if before.written() == now.written() => None,
        Some(before) => Some((name.to_owned(), change(before, now))),
        None => Some((name.to_owned(), now.clone())),
    });
    let found = Object::new().with("~", new.collect::<Object>());
    let gone: Vec<Json> = before.names().filter(|name| !now.has(name)).map(Json::from).collect();
    if gone.is_empty() { found } else { found.with("-", gone) }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_change_makes_the_new_value_to_the_letter() -> Result<(), String> {
        for (before, now, expected) in [
            (r#"{"a": 1, "b": [1, 2]}"#, r#"{"a": 1, "b": [1, 3]}"#, r#"{"~": {"b": {"~": {"1": 3}}}}"#),
            (r#"{"a": 1, "b": 2}"#, r#"{"a": 1}"#, r#"{"~": {}, "-": ["b"]}"#),
            (r#"{"a": 1}"#, r#"{"a": 1}"#, r#"{"~": {}}"#),
            (r#"{"a": 1}"#, r#"{"a": 1.0}"#, r#"{"~": {"a": 1.0}}"#),
            (r#"{"a": 1}"#, r#"{"a": 1, "c": null}"#, r#"{"~": {"c": null}}"#),
            // Another order, another length, another kind
            (r#"{"a": 1, "b": 2}"#, r#"{"b": 2, "a": 1}"#, r#"{"b": 2, "a": 1}"#),
            (r#"[1, 2]"#, r#"[1]"#, r#"[1]"#),
            (r#"null"#, r#"{"a": 1}"#, r#"{"a": 1}"#),
        ] {
            let (before, now) = (Json::parse(before)?, Json::parse(now)?);
            let found = change(&before, &now);
            assert_eq!(found.written(), expected);
            assert_eq!(changed(&before, &found)?.written(), now.written());
        }
        Ok(())
    }
}
