//! Compares the overlay with the book that Python wrote (`tools/answers_overlay.py`).

use std::cell::RefCell;
use std::path::Path;

use web::proof::overlay::{Made, answer};

use crate::json_book;

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let made = RefCell::new(Made::default());
    json_book::compare(file, "overlay", |function, given| answer(function, given, &mut made.borrow_mut()), show, first)
}
