//! Reads and writes YAML as Python's PyYAML 6.0.4 does with `safe_load` and `safe_dump`, which LeafPeek 0.1 to 0.3 used for settings files and for the
//! `plugin.yaml` of each plugin.
//!
//! A package from outside would read a player's file in another way. PyYAML follows YAML 1.1, where `on` and `yes` mean true, `1:30` is 90 and `010`
//! is 8; it has rules of its own for quotes and long lines when it writes; and LeafPeek shows its error texts to the player. So this follows PyYAML
//! step by step: `scan` cuts the text into tokens, `load` finds what they hold, `plain` says what a text without quotes means, and `dump` writes.
//!
//! What PyYAML reads and this does not, since no file of LeafPeek has it. Each gives an error that names it (`Kind::NotRead`):
//! - **Tags,** words that begin with `!`, but for `!!str`, `!!int`, `!!float`, `!!bool` and `!!null`: such as `!!set`, `!!binary` or a single `!`.
//! - **Lines that begin with `%TAG`.** `%YAML 1.1` is read, and other such lines are passed over.
//! - **Merging,** the name `<<` without quotes.
//!
//! Some things come out in another way:
//! - Half of a pair of codes without the other (`"\ud83d"`), which no text in Rust can hold, becomes U+FFFD. Python keeps the half, and cannot write it
//!   to a file. A whole pair (`"\ud83c\udf41"`) becomes its letter.
//! - Python stops with an error of its own where lists are nested about 490 deep, this at 480 (`load::DEEPEST`); and at a tag whose value does not fit
//!   (`!!bool maybe`, `!!int ""`), which is refused here like any other fault.
//! - `!!int` before a text that is a number only for Python's `int`: digits of other scripts, and sixtieths below zero (`"1:-5"`) or of ten digits, are refused.
//!
//! PyYAML is under the MIT licence: Copyright (c) 2017-2021 Ingy döt Net, Copyright (c) 2006-2016 Kirill Simonov. Its words are in `LICENSE-PyYAML`.

mod data;
mod dump;
mod error;
mod load;
mod plain;
mod scan;

pub use data::{Data, Date, DateTime, Id, Item, MOST_DIGITS, Whole};
pub use dump::dump;
pub use error::{Error, Kind};
pub use load::load;
