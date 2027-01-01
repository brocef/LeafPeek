//! Plugins that do not run in the host's own program though the host starts no programs, and that answer later: those that a web page shuts in
//! (`rust/web/src/shut_in.rs`). Here is what the reader for a page asks of whoever speaks to them.

use std::path::Path;
use std::sync::Arc;

use types::Json;

use super::InProgram;
use crate::plugins::{GaveUp, Manifest, Run, Start, Starts};

/// Starts plugins outside of this program and speaks to them. **The view waits a moment for their drawings,** so that it shows what belongs to the picture that was
/// just read. How long is kept by the page's worker, since nothing here can wait.
pub trait Outside: Starts {
    /// Whether it runs this plugin. Any other is in this program.
    fn runs(&self, manifest: &Manifest) -> bool;
    /// The host has made a step, and has sent each plugin what was for it. The view may have to wait from here on.
    fn stepped(&self);
    /// Whether the view waits.
    fn waits(&self) -> bool;
    /// The view is made right after this, whether or not all have answered.
    fn shown(&self);
    /// What the page has to do for the plugins now, in its order. Each thing is given once. None when there is nothing.
    fn to_do(&self) -> Option<Json>;
}

/// Starts each plugin where it runs.
pub(crate) struct Either {
    pub inside: InProgram,
    pub outside: Arc<dyn Outside>,
}

impl Either {
    fn of(&self, manifest: &Manifest) -> &dyn Starts {
        if self.outside.runs(manifest) { self.outside.as_ref() } else { &self.inside }
    }
}

impl Starts for Either {
    fn shuts_in(&self, manifest: &Manifest) -> bool {
        self.outside.runs(manifest)
    }

    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        self.of(start.manifest).start(start)
    }

    fn ready(&self, manifest: &Manifest) -> bool {
        self.of(manifest).ready(manifest)
    }

    fn end_at_once(&self, name: &str) {
        self.outside.end_at_once(name);
    }

    fn gave_up(&self, folder: &Path) -> Option<GaveUp> {
        self.outside.gave_up(folder)
    }

    fn has_seen(&self, folder: &Path) {
        self.outside.has_seen(folder);
    }

    fn barred(&self, manifest: &Manifest) -> Option<String> {
        self.of(manifest).barred(manifest)
    }
}
