//! Compares the overlay with the book that Python wrote (`tools/answers_overlay.py`).

use std::cell::RefCell;
use std::path::Path;

use types::Json;
use web::proof::overlay::{Made, answer};

use crate::json_book;
use crate::recorded::differences::{Difference, Rust};

/// The command that writes the look's files, now and in the book (the epic's `spec/wanted-differences.md`). The files name it.
const COMMANDS: (&str, &str) = ("by cargo dev look; do not edit", "by python -m leafpeek.look.build; do not edit");

const NO_SPACE: &str = "The settings window's list is cut by the measured width since 30 December 2026, as the dock and the cards are, and so without a space before \"…\"";
const CUT: Rust = Rust::With(" …", "…");

/// Where Rust answers otherwise than Python on purpose.
const WANTED: &[Difference] = &[
    ("settings_window: random 8", "0|dialog|contents|3|detail", CUT, NO_SPACE),
    ("settings_window: random 28", "0|dialog|contents|4|detail", CUT, NO_SPACE),
    ("settings_window: random 28", "1|dialog|contents|4|detail", CUT, NO_SPACE),
    ("settings_window: random 28", "2|dialog|contents|3|detail", CUT, NO_SPACE),
    ("settings_window: random 28", "3|dialog|contents|3|detail", CUT, NO_SPACE),
    ("settings_window: random 28", "4|dialog|contents|3|detail", CUT, NO_SPACE),
];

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
    json_book::compare_but(file, "overlay", WANTED, answer, show, first)
}
