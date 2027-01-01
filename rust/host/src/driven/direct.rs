//! A plugin that runs in the host's own program: it is called with each message. Nothing here waits or starts anything. Follows `SamePython`.

use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;

use files::Files;
use plugin::{Around, Plugin, Runner};
use types::protocol::{Hello, send};
use types::{Json, Object};

use crate::core::{as_json, locked};
use crate::given::{Clock, Level, Log, PluginLog, say};
use crate::plugins::{Intake, LONGEST, Manifest, Run, Start, Starts};

/// Bytes of one line of what a plugin prints that are kept; the log cuts it shorter: `LINE_BYTES` in `leafpeek/host/plugins.py`.
const LINE_BYTES: usize = 8000;

/// A plugin of any kind, as the host talks to it.
pub trait Speaks: Send {
    /// What it sends for this message. An error ends the run, as it would end a program.
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String>;
    /// Where in LeafPeek's program the new errors of the last message were made (`Runner::broke`).
    fn broke(&self) -> Vec<String>;
}

impl<P: Plugin> Speaks for Runner<P>
where
    Self: Send,
{
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        Self::receive(self, message)
    }

    fn broke(&self) -> Vec<String> {
        Self::broke(self).to_vec()
    }
}

/// Makes the plugin that a manifest names; None for one that is not built into this program.
pub type Makes = Box<dyn Fn(&Manifest, Around) -> Option<Box<dyn Speaks>> + Send + Sync>;

/// Starts plugins in the host's own program.
pub struct InProgram {
    pub makes: Makes,
    /// LeafPeek's version, for the plugins.
    pub version: String,
    pub files: Arc<dyn Files>,
    /// Seconds since 1970.
    pub time: Clock,
}

impl Starts for InProgram {
    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        self.files.make_folders(start.data_folder).map_err(|error| files::said(&error, start.data_folder))?;
        let output = Arc::new(Output { log: start.log, quiet: Mutex::new(false) });
        let (steady, time, printed) = (start.clock.clone(), self.time.clone(), output.clone());
        let around = Around { steady: Box::new(move || steady()), clock: Box::new(move || time()), files: self.files.clone(), log: Box::new(move |line| printed.line(line)) };
        let Some(plugin) = (self.makes)(start.manifest, around) else {
            return Err("this LeafPeek starts no programs, and the plugin is not built into it".to_owned());
        };
        (start.started)();
        let settings: Object = start.settings.iter().map(|(name, value)| (name.as_str(), as_json(value))).collect();
        let hello = Hello {
            leafpeek: Some(self.version.clone()),
            data_folder: start.data_folder.display().to_string(),
            settings,
            tasks_folder: start.tasks_folder.map(|folder| folder.display().to_string()),
            pictures_from: start.pictures_from.clone(),
            development: start.development,
        };
        let run = Direct {
            name: start.manifest.name.clone(),
            core_log: start.core_log.clone(),
            intake: Intake::new(start.manifest, start.on_collect, start.hide, start.core_log, start.clock),
            plugin: Mutex::new(Some(plugin)),
            how: Mutex::new(None),
            output,
        };
        run.send(&send::hello(&hello));
        Ok(Arc::new(run))
    }
}

/// What a plugin prints, on its way to its log.
struct Output {
    log: Option<Arc<dyn PluginLog>>,
    quiet: Mutex<bool>,
}

impl Output {
    fn line(&self, text: &str) {
        let start = text.floor_char_boundary(LINE_BYTES);
        let quiet = locked(&self.quiet);
        if let Some(log) = self.log.as_ref().filter(|_| !*quiet) {
            let kept = text.get(..start).unwrap_or(text);
            log.line(&format!("| {}", kept.trim_end_matches(['\r', '\n'])), true, start < text.len());
        }
    }
}

/// One run of a plugin in the host's own program.
pub struct Direct {
    name: String,
    core_log: Log,
    intake: Intake,
    /// None once it has ended, so that nothing holds what it had open.
    plugin: Mutex<Option<Box<dyn Speaks>>>,
    /// How it ended, once it has.
    how: Mutex<Option<String>>,
    output: Arc<Output>,
}

impl Direct {
    fn receive(&self, message: &Json) {
        // The lock is let go before the answers are read: handling one can send the plugin another message
        let (sent, places) = {
            let mut plugin = locked(&self.plugin);
            let Some(plugin) = plugin.as_mut() else { return };
            (plugin.receive(message), plugin.broke())
        };
        let sent = match sent {
            Err(why) => {
                self.output.line(&why);
                None
            }
            Ok(sent) => {
                for message in &sent {
                    let mut line = message.written().into_bytes();
                    line.push(b'\n');
                    line.truncate(LONGEST);
                    self.intake.read_line(&line);
                }
                Some(sent)
            }
        };
        if !places.is_empty() {
            // The plugin's own log can stay where only the player sees it. A page that reports a problem takes the places out of this line, so keep its words
            say(&self.core_log, Level::Warning, "host.driven", format!("the plugin {} broke at {}", self.name, places.join(" ")));
        }
        if sent.is_none() {
            self.over("stopped with exit code 1");
        }
    }

    /// Every end of a run comes through here, and only the first counts.
    fn over(&self, how: &str) {
        locked(&self.how).get_or_insert_with(|| how.to_owned());
        *locked(&self.plugin) = None;
    }
}

impl Run for Direct {
    fn intake(&self) -> &Intake {
        &self.intake
    }

    fn running(&self) -> bool {
        locked(&self.how).is_none()
    }

    /// Never: a plugin that does not return holds up the host too, which cannot tell.
    fn stuck(&self) -> bool {
        false
    }

    fn waiting(&self) -> usize {
        0
    }

    fn send(&self, message: &Json) {
        self.receive(message);
    }

    /// The last message of a step. The newest drawing is checked now, whatever is left of the limits, which are for output that comes by itself.
    fn send_state(&self, line: &Arc<Vec<u8>>) {
        if let Ok(message) = Json::parse_bytes(line) {
            self.receive(&message);
        }
        self.intake.check_once(true);
    }

    fn stepped(&self, _now: f64) {}

    fn silence(&self) {
        *locked(&self.output.quiet) = true;
    }

    /// Always: between two calls nothing of it goes on.
    fn output_ended(&self, _longest: f64) -> bool {
        true
    }

    fn how_it_ended(&self) -> String {
        locked(&self.how).clone().unwrap_or_else(|| "still running".to_owned())
    }

    /// Its goodbye: it saves now.
    fn ask_to_end(&self) {
        self.receive(&send::goodbye());
        self.over("stopped with exit code 0");
    }

    fn end(&self, _until: f64) -> bool {
        self.over("was ended");
        false
    }

    /// Done at once: there is nothing to wait for.
    fn aside(&self, work: Box<dyn FnOnce() + Send>, _name: String) -> Option<JoinHandle<()>> {
        work();
        None
    }
}
