//! Compares the host with the book that Python wrote (`tools/answers_host_loop.py`): the JSON that comes in and goes out, and what the host, the overlay's
//! screen and the collector answer.

mod collecting;
mod evenings;
mod page;
mod report;
mod screen;

use types::{Json, Object};

use crate::newer::{DEVELOPMENT, TITLES};
use crate::recorded::differences::{Difference, Rust};

const STOPPING: &str = "A display sends something once the host has begun to stop: it is refused";

const TASKS: &str = "A plugin in the program that collects is told of the tasks' folder, as one in a program of its own always was: the page in the browser runs all plugins so";

/// Where Rust answers otherwise than Python on purpose. The reasons quote the epic's `spec/wanted-differences.md`.
pub const WANTED: &[Difference] = &[
    ("evening: after the stop", "2|answers|0", Rust::Is(r#""ValueError: LeafPeek is shutting down.""#), STOPPING),
    ("evening: after the stop", "2|answers|1", Rust::Is(r#""ValueError: LeafPeek is shutting down.""#), STOPPING),
    ("evening: development", "0|heard|0|1", Rust::And("development", "true"), DEVELOPMENT),
    ("evening: development", "0|heard|2|1", Rust::And("tasks_folder", r#""/data/tasks""#), TASKS),
    ("evening: development", "0|heard|2|1", Rust::And("development", "true"), DEVELOPMENT),
    ("evening: development", "3|heard|1|1", Rust::And("tasks_folder", r#""/data/tasks""#), TASKS),
    ("evening: development", "3|heard|1|1", Rust::And("development", "true"), DEVELOPMENT),
    ("evening: development", "0|view|plugins|0|title", Rust::Is(r#""Echo (echo)""#), TITLES),
    ("evening: development", "0|view|plugins|1|title", Rust::Is(r#""Echo (collects)""#), TITLES),
    ("evening: development", "2|view|plugins|0|title", Rust::Is(r#""Echo (echo)""#), TITLES),
    ("evening: development", "2|view|plugins|1|title", Rust::Is(r#""Echo (collects)""#), TITLES),
    ("evening: development", "3|view|plugins|0|title", Rust::Is(r#""Echo (echo)""#), TITLES),
    ("evening: development", "3|view|plugins|1|title", Rust::Is(r#""Echo (collects)""#), TITLES),
    ("evening: development", "4|view|plugins|0|title", Rust::Is(r#""Echo (echo)""#), TITLES),
    ("evening: development", "4|view|plugins|1|title", Rust::Is(r#""Echo (collects)""#), TITLES),
    ("evening: development", "4|view|plugins|1|problem", Rust::Is(r#""Echo (collects) stopped""#), TITLES),
    ("evening: development with a plugin found first", "0|heard|0|1", Rust::And("development", "true"), DEVELOPMENT),
    ("evening: development without a plugin", "0|heard|0|1", Rust::And("development", "true"), DEVELOPMENT),
];

pub fn answer(function: &str, given: &Json) -> Result<Json, String> {
    match function {
        "read_json" => read_json(given),
        "collecting" => collecting::run(given),
        "evening" => evenings::run(given),
        "page" => page::run(given),
        "screen" => screen::run(given),
        "report" => report::run(given),
        _ => Err("Rust does not know this function".to_string()),
    }
}

/// The bytes that a text in hexadecimal digits stands for.
fn bytes(digits: &str) -> Option<Vec<u8>> {
    (0..digits.len()).step_by(2).map(|at| u8::from_str_radix(digits.get(at..at + 2)?, 16).ok()).collect()
}

fn read_json(given: &Json) -> Result<Json, String> {
    let content = given.get("content").and_then(Json::text).and_then(bytes).ok_or("no content")?;
    let found = if given.get("strict") == Some(&Json::Bool(true)) { Json::parse_strictly(&content) } else { Json::parse_bytes(&content) };
    Ok(match found {
        Err(why) => Object::new().with("error", why).into(),
        Ok(found) => {
            // Python's text can hold half a letter as it is, where Rust's has its number after a backslash. So the text is written once more, in ASCII
            let letters = Json::from(found.written_in_letters()).written();
            Object::new().with("written", found.written()).with("in_letters", letters).with("repr", found.repr()).into()
        }
    })
}
