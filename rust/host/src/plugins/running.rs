//! Plugins that can be turned on and off, and are started again after a crash. Follows `Running` and `Plugins`.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use types::Json;

use super::{Drawing, Manifest, Starts};
use crate::given::{Clock, Hide, Log, PluginLog};
use crate::settings::Value;

/// One event for a plugin, as its message holds it: `kind`, `stint`, `time`, `sequence` and `data`.
pub struct News {
    pub kind: String,
    pub message: Json,
}

/// A plugin's subscription to the engine's events.
pub trait Events: Send + Sync {
    fn poll(&self) -> Vec<News>;
    /// No more events; those waiting can still be polled.
    fn end(&self);
}

/// What does what the Development plugin asks (`collecting.rs`).
pub trait Collector: Send + Sync {
    fn ask(&self, message: &Json, answer: Arc<dyn Fn(Json) + Send + Sync>);
    fn folder(&self) -> PathBuf;
    fn pictures_from(&self) -> Option<String>;
    /// Ends a recording that goes on.
    fn end(&self);
}

/// What all plugins of a host are handed.
#[derive(Clone)]
pub struct Given {
    pub subscribe: Arc<dyn Fn(&[String]) -> Arc<dyn Events> + Send + Sync>,
    /// A plugin's current settings, by its name, with `started`.
    pub settings: Arc<dyn Fn(&str) -> Vec<(String, Value)> + Send + Sync>,
    /// The log of the plugin of this name; None: what it writes is read and dropped.
    pub plugin_log: Arc<dyn Fn(&str) -> Option<Arc<dyn PluginLog>> + Send + Sync>,
    pub collector: Option<Arc<dyn Collector>>,
    pub hide: Option<Hide>,
    pub starts: Arc<dyn Starts>,
    pub files: Arc<dyn files::Files>,
    pub log: Log,
    pub clock: Clock,
    /// The home folder is written as ~ in the core's log: `leafpeek.host.logs.shown`.
    pub shown: Arc<dyn Fn(&Path) -> String + Send + Sync>,
}

/// Every function takes `&self`, since displays and the host's step call from different threads.
pub struct Running {}

impl Running {
    pub fn manifest(&self) -> &Manifest {
        todo!()
    }
    pub fn on(&self) -> bool {
        todo!()
    }
    pub fn drawing(&self) -> Arc<Drawing> {
        todo!()
    }
    pub fn shown_problem(&self) -> String {
        todo!()
    }
    pub fn turn(&self, on: bool) {
        todo!()
    }
    pub fn configure(&self) {
        todo!()
    }
    pub fn click(&self, button: &str) {
        todo!()
    }
    pub fn input(&self, id: &str, text: &str) {
        todo!()
    }
    pub fn page(&self, id: &str, offset: i64) {
        todo!()
    }
    /// What a page hands the plugin to show. Whether it runs.
    pub fn hand(&self, data: Json) -> bool {
        todo!()
    }
}

pub struct Plugins {
    pub all: Vec<Arc<Running>>,
}

impl Plugins {
    /// While `held`, no plugin runs, until `release`. `data_folder` holds a folder for each plugin.
    pub fn new(manifests: Vec<Manifest>, data_folder: &Path, given: Given, held: bool) -> Self {
        todo!()
    }
    pub fn release(&self) {
        todo!()
    }
    /// The panels that the plugins that are on use, or None for all.
    pub fn needed(&self) -> Option<BTreeSet<String>> {
        todo!()
    }
    /// What each of LeafPeek's own plugins that is on says for a report of development mode.
    pub fn reports(&self) -> Vec<(String, Json)> {
        todo!()
    }
    pub fn silent(&self) -> Vec<String> {
        todo!()
    }
    /// Passes on what is new. `state` is the message without its `type`.
    pub fn step(&self, now: f64, state: types::Object) {
        todo!()
    }
    pub fn close(&self) {
        todo!()
    }
}
