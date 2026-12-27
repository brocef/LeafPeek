//! One owner's settings file. Follows `leafpeek.host.settings.File`.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};

use yaml::Data;

use super::{Changed, Setting, Value};
use crate::given::Pause;
use crate::held::Shelf;

/// One owner's settings file. `value` always gives a valid value for every setting, and `unsaved` names those that could not be written.
/// Every change is answered with the values that changed and the problems to report.
pub struct File {
    path: PathBuf,
    settings: Vec<Setting>,
}

/// What the pauses of one call are, when not the file's own. Python's `sleep` and `settle` arguments.
pub type Wait<'a> = Option<&'a dyn Fn(f64)>;

impl File {
    /// `label` names the file to the player (`settings/core.yaml`). `turned_off_once` is for a plugin of `TURNED_OFF_ONCE`.
    pub fn new(path: &Path, label: &str, title: &str, settings: Vec<Setting>, shelf: Shelf, pause: Pause, turned_off_once: bool) -> Self {
        todo!()
    }
    pub fn path(&self) -> &Path {
        &self.path
    }
    /// Its settings, in the order declared.
    pub fn settings(&self) -> &[Setting] {
        &self.settings
    }
    /// The setting of this name: Python's `by_name.get(name)`.
    pub fn setting(&self, name: &str) -> Option<&Setting> {
        self.settings.iter().find(|one| one.name == name)
    }
    /// The present values, in the order declared.
    pub fn values(&self) -> &[(String, Value)] {
        todo!()
    }
    pub fn value(&self, name: &str) -> Option<&Value> {
        todo!()
    }
    /// The settings that could not be written.
    pub fn unsaved(&self) -> &BTreeSet<String> {
        todo!()
    }
    /// A plain value that the file holds under a name that is no setting of this version. Python's `undeclared.get(name)`; None also for a list
    /// or mapping, which nobody asks for.
    pub fn undeclared(&self, name: &str) -> Option<Value> {
        todo!()
    }
    /// Whether a change from a display is not written yet.
    pub fn waits(&self) -> bool {
        todo!()
    }
    /// Whether another program has held the file since the start, so that it was never read.
    pub fn held_back(&self) -> bool {
        todo!()
    }
    /// At start: makes a missing file, or reads it and adds what it lacks. The problems to tell.
    pub fn open(&mut self, tries: usize, sleep: Wait) -> Vec<String> {
        todo!()
    }
    /// While running, at most once a second: takes in a change, once the file is the same at two looks in a row.
    pub fn check(&mut self, now: f64) -> (Changed, Vec<String>) {
        todo!()
    }
    /// A change from a display, of a value already checked.
    pub fn set(&mut self, name: &str, value: Value) -> (Changed, Vec<String>) {
        todo!()
    }
    /// At the end: writes the changes that still wait, if the file is free now, and says which are not saved.
    pub fn finish(&mut self, sleep: Wait, settle: Option<&dyn Fn()>) -> Vec<String> {
        todo!()
    }
}

/// A file's names and values, or why it cannot be read.
pub fn parse(data: &[u8]) -> Result<Data, String> {
    todo!()
}

/// A file's names and values without checks or reports, or nothing when it is missing or damaged. An error when another program keeps it open.
pub fn read_values(path: &Path, shelf: &Shelf, pause: &Pause) -> Result<Vec<(String, Value)>, crate::held::Problem> {
    todo!()
}
