//! Compares the overlay with the book that Python wrote (`tools/answers_overlay.py`).

use std::cell::RefCell;
use std::path::Path;

use types::Json;
use web::proof::overlay::{Made, answer};

use crate::json_book;

/// The command that writes the look's files, now and in the book (the epic's `spec/wanted-differences.md`). The files name it.
const COMMANDS: (&str, &str) = ("by cargo dev look; do not edit", "by python -m leafpeek.look.build; do not edit");

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let made = RefCell::new(Made::default());
    let named = |text: &Json, from: &str, to: &str| Json::parse(&text.written().replace(from, to));
    let answer = |function: &str, given: &Json| {
        if !function.starts_with("look_") {
            return answer(function, given, &mut made.borrow_mut());
        }
        let given = named(given, COMMANDS.1, COMMANDS.0)?;
        named(&answer(function, &given, &mut made.borrow_mut())?, COMMANDS.0, COMMANDS.1)
    };
    json_book::compare(file, "overlay", answer, show, first)
}
