//! What a plugin's `plugin.yaml` says. Follows `Manifest` and `find`.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use yaml::{Data, Id};

use crate::given::Log;
use crate::settings::Group;

#[derive(Debug, Clone)]
pub struct Manifest {
    pub name: String,
    pub title: String,
    pub command: Vec<String>,
    pub folder: PathBuf,
    pub events: Vec<String>,
    pub on: bool,
    /// The whole plugin.yaml, and where its `settings:` stand in it, for `settings::declarations`.
    pub settings: (Arc<Data>, Option<Id>),
    /// Whether it may ask the host to record or capture. Only the host sets it, never plugin.yaml.
    pub collects: bool,
    pub short_title: Option<String>,
    pub groups: Vec<Group>,
    pub group_problems: Vec<String>,
    /// The panels whose contents it uses; None when it does not say.
    pub reads: Option<BTreeSet<String>>,
    /// False: plugin.yaml has no `reads` line.
    pub says_reads: bool,
}

/// The plugins in these folders. One that cannot be used is left out, and the log says why. `python` stands for the word `python` in a command:
/// the player's own Python, for plugins of others.
pub fn find(files: &dyn files::Files, folders: &[PathBuf], python: &Path, log: &Log) -> Vec<Manifest> {
    todo!()
}
