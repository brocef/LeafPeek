//! One run of a plugin, whether it is a program or a direct call. Follows the outside of `_Process`.

use std::path::Path;
use std::sync::Arc;
use std::thread::JoinHandle;

use types::Json;

use super::{Intake, Manifest};
use crate::given::{Clock, Hide, Log, PluginLog};
use crate::settings::Value;

/// What a run is started with.
pub struct Start<'a> {
    pub manifest: &'a Manifest,
    pub data_folder: &'a Path,
    pub settings: Vec<(String, Value)>,
    pub log: Option<Arc<dyn PluginLog>>,
    /// Called once the plugin runs, before anything it wrote is read.
    pub started: &'a dyn Fn(),
    /// Only for a plugin that may collect.
    pub tasks_folder: Option<&'a Path>,
    pub on_collect: OnCollect,
    pub pictures_from: Option<String>,
    pub hide: Option<Hide>,
    /// The core's log.
    pub core_log: Log,
    pub clock: Clock,
}

/// Is handed each `collect` that a plugin sends, on the thread that reads it, with no lock of the run held.
pub type OnCollect = Arc<dyn Fn(&Json) + Send + Sync>;

/// The kind of run that plugins are started as: a program of its own, or a direct call where no program can be started.
pub trait Starts: Send + Sync {
    /// The run, or why it could not be started.
    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String>;
}

/// One run of a plugin. Every function returns at once but `end`.
pub trait Run: Send + Sync {
    /// Its newest drawing, and why the last one was refused.
    fn intake(&self) -> &Intake;
    fn running(&self) -> bool;
    /// Whether it has read nothing for too long.
    fn stuck(&self) -> bool;
    /// Messages on their way to it.
    fn waiting(&self) -> usize;
    fn send(&self, message: &Json);
    /// Replaces a state that is still waiting. The line has its end.
    fn send_state(&self, line: &Arc<Vec<u8>>);
    /// The host has stepped, at `now`: renews the limits on reading and checking.
    fn stepped(&self, now: f64);
    /// Nothing more that it writes reaches its log.
    fn silence(&self);
    /// Waits until its output has ended, at most so many seconds.
    fn output_ended(&self, longest: f64) -> bool;
    /// For its log, once `end` was called.
    fn how_it_ended(&self) -> String;
    /// Its goodbye.
    fn ask_to_end(&self);
    /// Waits for it to end, and ends it at this time of the clock. Whether it had to be ended.
    fn end(&self, until: f64) -> bool;
    /// Does work that has to wait for this run, so that the host's step does not. The thread that does it; None when it is done already.
    fn aside(&self, work: Box<dyn FnOnce() + Send>, name: String) -> Option<JoinHandle<()>>;
}
