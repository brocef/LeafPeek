//! One run of a plugin, whether it is a program or a direct call. Follows the outside of `_Process`.

use std::path::Path;
use std::sync::Arc;
use std::thread::JoinHandle;

use types::protocol::{Hello, send};
use types::{Json, Object};

use super::{End, Intake, Manifest, VERSION};
use crate::core::as_json;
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
    /// Whether LeafPeek runs in development mode.
    pub development: bool,
    pub hide: Option<Hide>,
    /// Whether it was started anew already to give back memory (`Run::wants_anew`). That is done once.
    pub was_anew: bool,
    /// The core's log.
    pub core_log: Log,
    pub clock: Clock,
}

impl Start<'_> {
    /// The first message that a plugin gets. It is told where the pictures come from only when it may collect, and only of a system that it can know.
    pub fn hello(&self) -> Json {
        let settings: Object = self.settings.iter().map(|(name, value)| (name.as_str(), as_json(value))).collect();
        let tasks_folder = self.tasks_folder.as_ref().map(|folder| folder.to_string_lossy().into_owned());
        let pictures_from = self.pictures_from.clone().filter(|from| tasks_folder.is_some() && (from == "mac" || from == "windows"));
        let data_folder = self.data_folder.to_string_lossy().into_owned();
        send::hello(&Hello { leafpeek: Some(VERSION.to_string()), data_folder, settings, tasks_folder, pictures_from, development: self.development })
    }
}

/// Is handed each `collect` that a plugin sends, on the thread that reads it, with no lock of the run held.
pub type OnCollect = Arc<dyn Fn(&Json) + Send + Sync>;

/// The kind of run that plugins are started as: a program of its own, or a direct call where no program can be started.
pub trait Starts: Send + Sync {
    /// Whether a page shuts this plugin in. Then it shares a process with others of its kind, and is started again by another rule (`blame.rs`).
    fn shuts_in(&self, _: &Manifest) -> bool {
        false
    }
    /// The run, or why it could not be started.
    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String>;
    /// Whether it is known by now how this plugin is started, and so whether it may run here. Until then it is on and waits, with its events; it is asked at each step, and
    /// never waited for.
    fn ready(&self, _: &Manifest) -> bool {
        true
    }
    /// Ends every run of the plugin from a file with this name that is still there, also one that was told goodbye and saves. Nothing that it wrote comes into its folder from here on.
    fn end_at_once(&self, _name: &str) {}
    /// What the plugin whose files lie in this folder gave up of its database, until the player has seen it. It outlasts the plugin's runs. The first time stays, since that reaches back the furthest.
    fn gave_up(&self, _folder: &Path) -> Option<GaveUp> {
        None
    }
    /// The player has seen it.
    fn has_seen(&self, _folder: &Path) {}
    /// Why this plugin may not run here at all, however often it is turned on. The words follow "… is off: ". None too while that is not known.
    fn barred(&self, _: &Manifest) -> Option<String> {
        None
    }
}

/// Seconds that a plugin with a database has until it is ready. It opens its records first, and has them checked.
pub const OPENS_WITHIN: u32 = 60;

/// Changes of a plugin's database that were never kept: there was no room for them, and the plugin went back to what was kept last.
#[derive(Debug, Clone, PartialEq)]
pub struct GaveUp {
    /// The name of the database.
    pub file: String,
    /// When it was last kept, in milliseconds since 1970: what came in after that is missing. None where nothing of it ever was.
    pub since: Option<f64>,
}

/// One run of a plugin. Every function returns at once but `end`.
pub trait Run: Send + Sync {
    /// Its newest drawing, and why the last one was refused.
    fn intake(&self) -> &Intake;
    fn running(&self) -> bool;
    /// Why it never began, where that is no fault of the plugin's: LeafPeek's own files for it could not be loaded, say. It is tried again and not counted as a crash.
    fn never_began(&self) -> Option<String> {
        None
    }
    /// Whether it has said that it runs, where a run says so.
    fn has_begun(&self) -> bool {
        true
    }
    /// Whether the browser does not seem to start what it runs in. That ends nothing, and may be a wrong guess.
    fn seems_unstarted(&self) -> bool {
        false
    }
    /// Whether it has read nothing for too long.
    fn stuck(&self) -> bool;
    /// Whether what it was too long for is its start, for which it had `OPENS_WITHIN`. Asked only of one that is `stuck`.
    fn not_in_time(&self) -> bool {
        false
    }
    /// How it ended, once it does not run any more.
    fn end_of_it(&self) -> End {
        End::Itself
    }
    /// When it gave its last answer, on the host's clock, where that is known.
    fn last_answer(&self) -> Option<f64> {
        None
    }
    /// The plugin's own words for why it did not start, on one line.
    fn why_not_started(&self) -> Option<String> {
        None
    }
    /// Whether it wanted to keep a file and was refused, since there is no room, and there still is none.
    fn no_room(&self) -> bool {
        false
    }
    /// Whether that file is its database, so that new records are not being kept.
    fn no_room_for_records(&self) -> bool {
        false
    }
    /// Whether it wants to be started anew, to give back the memory that a large change or question took. Only once it is ready, and not while a change of its database is handed over.
    fn wants_anew(&self) -> bool {
        false
    }
    /// Milliseconds from a state to its drawing, over the last ones, where that is measured and once there were enough.
    fn takes(&self) -> Option<u32> {
        None
    }
    /// Messages on their way to it.
    fn waiting(&self) -> usize;
    fn send(&self, message: &Json);
    /// The message `state`. It replaces one that is still waiting. The line has its end.
    fn send_state(&self, line: &Arc<Vec<u8>>);
    /// For a plugin that asked for every picture: the message `now` made of a look alone, and right after it the one of what is shown, where that is another. The
    /// look replaces one that is still waiting, with what was to follow that one, and only a later look replaces it. Both are drawn: the Debugger draws a look
    /// as what is shown right after it, so nothing jumps back.
    fn send_look(&self, look: &Arc<Vec<u8>>, showing: Option<&Arc<Vec<u8>>>) {
        self.send_state(look);
        if let Some(showing) = showing {
            self.send_state(showing);
        }
    }
    /// The same for a picture between two looks. It replaces one of its own kind that is still waiting, and never a look.
    fn send_showing(&self, line: &Arc<Vec<u8>>) {
        self.send_state(line);
    }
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
    /// Does work that has to wait for this run, so that the host's step does not. The thread that does it; None when it is done already. It is always done, since
    /// it can be what ends the program: where no thread can be started, at once.
    fn aside(&self, work: Box<dyn FnOnce() + Send>, name: String) -> Option<JoinHandle<()>>;
}
