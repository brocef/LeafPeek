//! A host that its owner drives step by step, where no thread and no program can be started, as in a browser (design section 12.5).
//! Its plugins run in the same program: `Driven` is the host, `Direct` one run of a plugin. Follows `leafpeek/host/driven.py`. `Outside` is for those that a web page
//! shuts in.

mod direct;
mod outside;

use std::sync::{Arc, Mutex};

use types::Json;

pub(crate) use outside::Either;

pub use direct::{Direct, InProgram, Makes, Speaks};
pub use outside::Outside;

use crate::core::{Host, Options, Reads, Refused, Wanted, locked};

/// The pictures a second without a choice, and the same for a browser: `RATE` and `BROWSER_RATE` in `leafpeek/engine/inputs.py`.
pub const RATE: i64 = 4;
pub const BROWSER_RATE: i64 = 2;
/// Bytes of what a page hands a plugin, as JSON text.
pub const MOST_HANDED: usize = 4000;

/// An engine that reads one picture when it is told to.
pub trait Steps: Reads {
    /// Opens the input, as `PushInput.open`.
    fn open(&self);
    /// Reads the next picture that waits, if there is one; and says that pictures stopped when none came for some seconds. An error in it is logged.
    fn take(&self);
}

pub type MakesSteps = Box<dyn FnOnce(&Wanted) -> Result<Arc<dyn Steps>, String>>;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Stage {
    Made,
    Started,
    Stopped,
}

/// A host whose owner does the stepping: `start`, `step` as often as wanted, `stop`. Between two calls nothing of it runs. While no picture comes, it
/// steps at least once a second, or notices, ages and the restart of a crashed plugin come late. The owner also takes the pictures, so the pace is its
/// own to keep: at most `Host::rate`, looked at again before each picture.
pub struct Driven {
    host: Arc<Host>,
    engine: Arc<dyn Steps>,
    stage: Mutex<Stage>,
}

impl Driven {
    /// As `Host::new`, without icons, collector and development, which start threads. `options.engine`, `usual_rate` and `pause` are replaced:
    /// `engine` makes the engine, and nothing waits between two tries but at the start and the stop (`opening_pause`).
    pub fn new(options: Options, engine: MakesSteps) -> Result<Self, Refused> {
        for (given, name) in [(options.icons.is_some(), "icons"), (options.collector.is_some(), "collector"), (options.development.is_some(), "development")] {
            if given {
                return Err(Refused::Wrong(format!("a host without threads takes no {name}, which would start one")));
            }
        }
        Self::with_everything(options, engine)
    }

    /// The same also with icons, collector and development, for a caller whose own start no threads, as the book's stand-ins.
    pub fn with_everything(mut options: Options, engine: MakesSteps) -> Result<Self, Refused> {
        let made: Arc<Mutex<Option<Arc<dyn Steps>>>> = Arc::default();
        let kept = made.clone();
        options.usual_rate = Some(if options.browser { BROWSER_RATE } else { RATE });
        options.pause = Arc::new(|_| ());
        options.engine = Box::new(move |wanted| {
            let engine = engine(wanted)?;
            *locked(&kept) = Some(engine.clone());
            Ok(engine)
        });
        let host = Host::new(options)?;
        let engine = locked(&made).take().ok_or_else(|| Refused::Wrong("the host made no engine".to_owned()))?;
        Ok(Self { host, engine, stage: Mutex::new(Stage::Made) })
    }

    /// For `view`, `send`, `begin` and the rest, which stay as they are and may come from any thread.
    pub fn host(&self) -> &Arc<Host> {
        &self.host
    }

    /// Opens the core's log and the input. No picture is read and no plugin started before the first step.
    pub fn start(&self) -> Result<(), String> {
        let mut stage = locked(&self.stage);
        if *stage != Stage::Made {
            return Err("a host runs only once; make a new one".to_owned());
        }
        *stage = Stage::Started;
        self.host.open();
        self.engine.open();
        Ok(())
    }

    /// Reads the next waiting picture, if there is one (without `look` it does not look for one, nor for whether they stopped), then handles what
    /// displays sent, looks at the settings files, passes on the engine's news, and gives each plugin its events and the state.
    pub fn step(&self, look: bool) -> Result<(), String> {
        match *locked(&self.stage) {
            Stage::Started => {}
            Stage::Made => return Err("the host is not running: call start() first, once".to_owned()),
            Stage::Stopped => return Err("the host has stopped".to_owned()),
        }
        if look {
            self.engine.take();
        }
        self.host.one_step();
        Ok(())
    }

    /// Hands a plugin something to show that the owner has from elsewhere, as JSON text. The plugin gets it at once, and it lies in memory alone.
    /// False, and the plugin gets nothing, when it is too large or no JSON, or when no plugin of this name runs.
    pub fn hand(&self, plugin: &str, data: &str) -> bool {
        let Some(found) = self.host.plugin(plugin).filter(|_| *locked(&self.stage) == Stage::Started && data.len() <= MOST_HANDED) else { return false };
        Json::parse(data).is_ok_and(|value| found.hand(value))
    }

    /// Whether a page may hand a plugin of this name anything at all (`NamesOfOthers::may_be_handed`).
    pub fn may_be_handed(&self, plugin: &str) -> bool {
        self.host.plugin(plugin).is_none_or(|found| found.may_be_handed())
    }

    /// Handles what displays sent before it, lets each plugin save, and closes the logs. A second call does nothing.
    pub fn stop(&self) {
        if std::mem::replace(&mut *locked(&self.stage), Stage::Stopped) != Stage::Stopped {
            self.host.stop();
        }
    }
}
