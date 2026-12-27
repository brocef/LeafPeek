//! Reads and writes YAML exactly as Python's PyYAML 6.0.4 does with `safe_load` and `safe_dump`, which LeafPeek 0.1 to 0.3 used for settings files
//! and for the `plugin.yaml` of each plugin.
//!
//! A package from outside would read a file of the player in another way: PyYAML follows YAML 1.1, where `on`, `yes` and `0o17`-like numbers mean
//! something else than in YAML 1.2, it has quoting and line rules of its own when it writes, and LeafPeek shows its error texts to the player. So this
//! is PyYAML's own way of working, step by step: `scan` cuts the text into tokens, `parse` turns them into events, `load` into values, and `dump`
//! writes values. PyYAML is under the MIT licence, copyright (c) 2017-2021 Ingy döt Net and (c) 2006-2016 Kirill Simonov.

mod data;

pub use data::{Data, Date, DateTime, Id, Item, Whole};
