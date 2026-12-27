//! Settings of the core and of each plugin: what each declares, checking values, and one file per owner that the player can change while LeafPeek
//! runs. Follows `leafpeek/host/settings.py`.

mod file;

pub use file::{File, Wait, parse, read_values};
use yaml::{Data, Id, Whole};

/// The core gives every plugin this one.
pub const ADDED: &str = "started";
/// What a file holds for an `automatic` setting that the player did not choose.
pub const AUTO: &str = "auto";
/// The plugins that came turned on until 2026-12-24 and are turned off once for whoever has a file from before.
pub const TURNED_OFF_ONCE: [&str; 1] = ["debugger"];
/// Seconds between the two looks at the end, when there is no time for more.
pub const SETTLED: f64 = 0.1;

/// The value of a setting.
#[derive(Debug, Clone, PartialEq)]
pub enum Value {
    Bool(bool),
    Whole(Whole),
    Float(f64),
    Text(String),
}

/// The settings whose values changed, with the new ones.
pub type Changed = Vec<(String, Value)>;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Type {
    Boolean,
    Integer,
    Number,
    Text,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Setting {
    pub name: String,
    pub kind: Type,
    pub default: Value,
    pub description: String,
    pub minimum: Option<Value>,
    pub maximum: Option<Value>,
    /// It applies when LeafPeek next starts; the core's settings only.
    pub restart: bool,
    /// It means something only on the player's own computer, so a server leaves it out.
    pub local: bool,
    /// The default is this host's own, so the file says `auto` until the player chooses. The host sets it.
    pub automatic: bool,
}

impl Setting {
    /// The value to use, or None when this one may not be used. A whole `number` such as 2 becomes 2.0.
    pub fn fit(&self, value: &Value) -> Option<Value> {
        todo!()
    }
    /// What it takes, in words: "a whole number from 1 to 30".
    pub fn allowed(&self) -> String {
        todo!()
    }
    /// The line above it in its file.
    pub fn comment(&self) -> String {
        todo!()
    }
}

/// Drawings of a plugin that a display can hide together. `shown`: whether a display that was not told otherwise shows them.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Group {
    pub name: String,
    pub description: String,
    pub shown: bool,
}

/// The settings an owner declares, in the order declared, and why any were left out. `block` is None where there is none.
pub fn declarations(data: &Data, block: Option<Id>, owner: &str, core: bool) -> (Vec<Setting>, Vec<String>) {
    todo!()
}
/// The groups that a plugin's `groups:` declares, and why any were left out.
pub fn groups(data: &Data, block: Option<Id>, owner: &str) -> (Vec<Group>, Vec<String>) {
    todo!()
}
pub fn core_declarations() -> (Vec<Setting>, Vec<String>) {
    todo!()
}
/// One of the core's declared settings.
pub fn core_setting(name: &str) -> Option<Setting> {
    core_declarations().0.into_iter().find(|one| one.name == name)
}
/// A plugin's settings, after the one every plugin has. `on` is its manifest's.
pub fn for_plugin(on: bool, declared: Vec<Setting>) -> Vec<Setting> {
    todo!()
}
/// The start of a value as JSON, at most 100 letters, for a message that quotes it.
pub fn excerpt(data: &Data, item: Id) -> String {
    todo!()
}
