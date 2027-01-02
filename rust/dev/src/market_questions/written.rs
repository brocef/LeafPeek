//! Questions by chance on what is written into the store: the street of shops of `visits.rs`, whose pictures give visits and looks, and each is written. After each step all tables are told that are others than before. In between a
//! channel is learned, and LeafPeek ends, with a goodbye or without one, and begins again on the same database.

use serde_json::{Value, json};

use super::visits::Street;
use super::{Answering, of};
use crate::played::Chance;

/// How often pictures come in one run: the more apart they are, the more is written.
const SECONDS: [f64; 4] = [0.0, 0.0, 2.0, 9.0];

pub(super) fn questions(seed: u64, many: usize) -> Result<String, String> {
    let (mut chance, mut answering) = (Chance(seed), Answering::default());
    chance.below(1); // neighbouring seeds then differ from the first number on
    let mut found = format!("{}\n", json!({"book": "market-questions", "format": 1, "seed": seed}));
    let (mut asked, mut number) = (0, 0);
    while asked < many {
        number += 1;
        answering.write(&json!({"run": format!("written by chance {seed}, {number}"), "of": "written"}), &mut found)?;
        let length = (60 + chance.below(240)).min(many - asked);
        let looks = chance.percent(15);
        let mut street = Street::new(&mut chance, looks);
        street.goes_by = of(&mut chance, &SECONDS);
        if !looks && chance.percent(60) {
            street.is_busy(&mut chance);
        }
        let ends = of(&mut chance, &[0, 1, 3]);
        // The latest time at which something was written, and whether the clock was ever behind it
        let (mut latest, mut was_back) = (f64::MIN, false);
        for step in 0..length {
            let mut question = if step == 0 || chance.percent(ends) {
                let theirs = !was_back && chance.percent(50);
                json!({"do": "begin", "now": street.now(), "goodbye": step > 0 && chance.percent(50), "theirs": theirs})
            } else {
                asked_of(&mut street, &mut chance, &answering)
            };
            let now = question.get("now").and_then(Value::as_f64).unwrap_or(street.now());
            was_back |= now < latest;
            latest = latest.max(now);
            if let Some(question) = question.as_object_mut() {
                question.remove("known"); // the store knows it here
                question.insert("now".to_owned(), json!(now));
            }
            answering.write(&question, &mut found)?;
        }
        asked += length;
    }
    Ok(found)
}

/// The next step that the whole plugin has too.
fn asked_of(street: &mut Street, chance: &mut Chance, answering: &Answering) -> Value {
    loop {
        let step = street.step(chance, answering, false);
        if !matches!(step.get("do").and_then(Value::as_str), Some("told" | "told_late" | "sold since")) {
            return step;
        }
    }
}
