//! Development mode: which tasks there are, and what the host's collector is handed, so that the Development plugin can record and capture for them. Follows
//! `_development` in `leafpeek/tools/run.py`.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use frames::clips;
use host::collecting::tasks::Sort;
use host::collecting::{self, Local, TaskCollector};
use host::joining::CoreLogs;
use telling::logs::{Level, Record, shown};

use crate::around::Around;
use crate::recordings::stamp;
use crate::task_folders;

const PART: &str = "tools.run";

/// What development mode adds to a host.
pub struct Development {
    /// The folder that holds the Development plugin's.
    pub plugins: PathBuf,
    pub collector: Arc<TaskCollector>,
}

/// Whether `LEAFPEEK_DEVELOPMENT=1` asks for development mode, in a copy of the repository. Another value than 1 is told in the log.
pub fn asked(around: &Around, logs: &CoreLogs) -> Option<PathBuf> {
    let says = |level, line: String| logs.write(&Record::new(level, PART, line));
    let value = around.variable("LEAFPEEK_DEVELOPMENT");
    if value.is_empty() {
        return None;
    }
    if value != "1" {
        says(Level::Warning, format!("LEAFPEEK_DEVELOPMENT is {}; only 1 turns development mode on", python::json::repr_text(&value)));
        return None;
    }
    let off = "so development mode is off: it is only for a copy of LeafPeek's repository";
    let Some(tasks) = task_folders::of_the_copy_with(&around.program) else {
        says(Level::Warning, format!("LEAFPEEK_DEVELOPMENT is 1, but this program lies in no copy of LeafPeek's repository, {off}"));
        return None;
    };
    let place = shown(&tasks, Some(&around.home));
    if !around.shelf.files.is_folder(&tasks) {
        says(Level::Warning, format!("LEAFPEEK_DEVELOPMENT is 1, but there is no tasks folder at {place}, {off}"));
        return None;
    }
    says(Level::Info, format!("development mode is on: the Development plugin can record and capture for the tasks in {place}"));
    Some(tasks)
}

impl Development {
    /// `folder` is the data folder; `task_files` the repository's `tasks`.
    pub fn new(task_files: &Path, folder: &Path, clips: &Arc<clips::Clips>, around: &Around, logs: &Arc<CoreLogs>) -> Self {
        let now = around.now.clone();
        let local = move || {
            let written = now().iso();
            Local { stamp: stamp(&written), written }
        };
        let tools = collecting::Tools {
            clips: clips.clone(),
            files: around.shelf.files.clone(),
            log: logs.clone(),
            clock: around.clock.clone(),
            local: Arc::new(local),
            pictures: Sort::Exact,
            alone: collecting::Alone::MadeSure,
            pause: around.sleep.clone(),
        };
        let collector = TaskCollector::new(&folder.join("tasks"), tools);
        collector.tell_of(task_files.to_path_buf());
        Self { plugins: task_files.with_file_name("leafpeek").join("devtools"), collector: Arc::new(collector) }
    }
}
