//! Reads and writes YAML as Python's PyYAML 6.0.4 does with `safe_load` and `safe_dump`, which LeafPeek 0.1 to 0.3 used for settings files and for the
//! `plugin.yaml` of each plugin.
//!
//! A package from outside would read a player's file in another way. PyYAML follows YAML 1.1, where `on` and `yes` mean true, `1:30` is 90 and `010`
//! is 8; it has rules of its own for quotes and long lines when it writes; and LeafPeek shows its error texts to the player. So this follows PyYAML
//! step by step: `scan` cuts the text into tokens, `load` finds what they hold, `plain` says what a text without quotes means, and `dump` writes.
//!
//! What PyYAML reads and this does not, since no file of LeafPeek has it. Each gives an error that names it (`Kind::NotRead`):
//! - **Tags,** words that begin with `!`, such as `!!str 5`, `!!set` or `!!binary`.
//! - **Directives,** lines that begin with `%`, such as `%YAML 1.1`.
//! - **Merging,** the name `<<` without quotes.
//!
//! Two things come out in another way: half of a pair of codes (`"\ud83d"`), which no text in Rust can hold, becomes U+FFFD; and Python stops with an
//! error of its own where lists are nested about 490 deep, this at 480 (`load::DEEPEST`).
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
