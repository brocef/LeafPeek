//! Puts a host together from LeafPeek's packages, for the commands that run one.

use std::path::{Path, PathBuf};
use std::sync::{Arc, OnceLock, Weak};

use engine::Engine;
use engine::inputs::FrameInput;
use host::core::{Host, Icons, Options, Refused, Reporting, Wanted};
use host::given::Log;
use host::held::{Problem, TRIES};
use host::joining::{CoreLogs, Hiding, Places, Prints, Reader, Sentences, for_engine};
use host::plugins::{Manifest, Programs, find};
use server::item_icons::{self, ItemIcons, Time};
use telling::logs::{Level, Record, shown};
use types::broke::caught;

use crate::around::{Around, Ended, Held};
use crate::collecting::Development;
use crate::controls::Controls;
use crate::desktop::Desktop;
use crate::ending::Ending;
use crate::own_plugins::{self, Itself};
use crate::program::VERSION;
use crate::served::Served;
use crate::with_node::WithNode;

/// What the commands do not share.
pub struct Wants<I> {
    /// Everything collected goes here.
    pub folder: PathBuf,
    /// `folder / "settings"` when None.
    pub settings: Option<PathBuf>,
    /// The folders with other people's plugins.
    pub plugins: Vec<PathBuf>,
    pub input: Arc<I>,
    /// The pictures come through a browser's screen sharing.
    pub browser: bool,
    /// The program runs where the player sits.
    pub local: bool,
    /// Pictures between the looks are read too, for what is shown.
    pub showing: bool,
    /// Pictures a second until the player chooses, in place of the input's own usual number.
    pub usual_rate: Option<i64>,
    pub font_set: Option<String>,
    /// Items that another command learned, which are only read.
    pub learned: Option<PathBuf>,
    pub icons: Option<Arc<ItemIcons>>,
    pub development: Option<Development>,
    pub served: Option<Served>,
}

/// The core's log: it exists before the host, since making a host already has things to say.
pub fn logs(around: &Around) -> Arc<CoreLogs> {
    logs_hiding(around, None)
}

/// The same, cleaned of what a player may not see of this computer.
pub fn logs_hiding(around: &Around, hiding: Option<Hiding>) -> Arc<CoreLogs> {
    let places = Places {
        files: around.shelf.files.clone(),
        now: around.now.clone(),
        clock: around.clock.clone(),
        home: Some(around.home.clone()),
        version: VERSION.to_owned(),
        system: around.details.clone(),
        hiding,
    };
    let errors = around.errors.clone();
    let logs = CoreLogs::new(places, Prints::OnError(Arc::new(move |line| errors.line(line))));
    let (breaks, errors) = (Arc::downgrade(&logs), around.errors.clone());
    around.say_breaks(move |place| match breaks.upgrade() {
        Some(logs) => logs.broke(place),
        None => errors.line(Record::broke(place, None).text),
    });
    logs
}

/// Runs a command's own loop. When LeafPeek itself breaks off in it, the log says so, and what the command does after the loop is still done.
pub fn to_its_end(logs: &CoreLogs, work: impl FnOnce() -> Result<(), Ended>) -> Result<(), Ended> {
    caught(work).unwrap_or_else(|why| {
        let text = format!("LeafPeek's own loop ended, since {why}; LeafPeek shuts down");
        logs.write(&Record { printed: true, ..Record::new(Level::Critical, "tools.run", text) });
        Err(Ended("LeafPeek had a fault, so it has shut down. Start it again. Its log says where the fault is.".to_owned()))
    })
}

/// The player's own Python, by its usual name, for a plugin whose command begins with `python`.
pub fn python(around: &Around) -> PathBuf {
    let name = if around.system == system::System::Windows { "python.exe" } else { "python3" };
    let path = around.variable("PATH");
    let found = std::env::split_paths(&path).map(|folder| folder.join(name)).find(|path| path.is_file());
    found.unwrap_or_else(|| PathBuf::from(name))
}

/// What `host` gives.
pub type Made<I> = (Arc<Host>, Arc<Reader<I>>, Held);

/// The host, and the engine that it reads with. The third holds the host's folder, and is kept until nothing is written there any more.
pub fn host<I: FrameInput + 'static>(around: &Around, logs: &Arc<CoreLogs>, wants: Wants<I>) -> Result<Made<I>, Ended> {
    let held = around.hold(&wants.folder)?; // before anything is written there

    let log: Log = logs.clone();
    let others = find(&*around.shelf.files, &wants.plugins, &python(around), &log);
    let (development, collector) = wants.development.map(|development| (development.plugins, development.collector)).unzip();
    let manifests = own_plugins::with(others, &around.program, development.as_deref(), &log)?;
    let alone = !matches!(held, Held::Unknown);
    if !alone {
        let folder = shown(&wants.folder, Some(&around.home));
        let text = format!(
            "the folder {folder} could not be locked, so LeafPeek cannot see whether another LeafPeek uses it too: plugins that keep records there stay off. A new start tries again"
        );
        logs.write(&Record::new(Level::Warning, "tools.run", text));
    }
    let with_node = Arc::new(WithNode::new(around));
    let (looks, asks) = (with_node.clone(), with_node.clone());
    let barred = move |manifest: &Manifest| {
        let alone = alone || !own_plugins::keeps_data(manifest);
        if alone { looks.barred(manifest) } else { Some(own_plugins::NOT_ALONE.to_owned()) }
    };
    let icons = wants.icons;
    let (checking, asking, log_file_kb, log_files_kept, hide) = match wants.served {
        Some(served) => (served.checking, served.asking, served.log_file_kb, served.log_files_kept, Some(served.hide)),
        None => (false, None, None, None, None),
    };
    let itself = Itself::new(around);
    // One of LeafPeek's own can be a file too
    let own = move |manifest: &Manifest| if manifest.own && manifest.package.is_none() { itself.as_plugin(&manifest.name).map(Some) } else { with_node.command(manifest) };
    let starts = Programs {
        processes: around.processes.clone(),
        files: around.shelf.files.clone(),
        environment: around.environment.clone(),
        own: Arc::new(own),
        barred: Arc::new(barred),
        ready: Arc::new(move |manifest| asks.ready(manifest)),
    };
    let (plugin_logs, logs_folder) = (logs.clone(), wants.folder.join("logs"));
    let showing = wants.showing;
    let rate = wants.usual_rate.or_else(|| wants.input.usual_rate().map(|rate| rate as i64));
    let (input, learned, browser) = (wants.input, wants.learned, wants.browser);
    let seen = seen_around(around, logs);
    let made = Arc::new(OnceLock::new());
    let keeps = made.clone();
    let make = move |wanted: &Wanted| {
        let options = engine::Options {
            helpers: (helpers::BUILT_IN, &helpers::BUILT_IN.iter().map(|helper| helper.name).collect::<Vec<_>>()),
            learn: Some(wanted.learn.clone()),
            browser,
            font_set: wanted.font_set.clone(),
            keep_last_picture: wanted.samples.is_some(),
            keep_samples: wanted.samples.clone(),
            learned,
            asking,
            showing,
            ..engine::Options::new(seen)
        };
        let reader = Arc::new(Reader { engine: Engine::new(input.clone(), options)?, input });
        _ = keeps.set(reader.clone());
        Ok(reader as Arc<_>)
    };
    let options = Options {
        loaded: None,
        folder: wants.folder,
        settings_folder: wants.settings,
        home: around.home.clone(),
        manifests,
        development,
        browser,
        local: wants.local,
        checking,
        usual_rate: rate,
        log_file_kb,
        log_files_kept,
        font_set: wants.font_set,
        reads: Some(Vec::new()), // the displays of these commands need nothing beyond what the plugins need
        hide,
        collector: collector.map(|collector| collector as Arc<dyn Reporting>),
        icons: icons.map(|icons| icons as Arc<dyn Icons>),
        starts: Arc::new(starts),
        plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(&logs_folder, name, sizes))),
        saying: Arc::new(Sentences::new(reader::analysis::ALL)),
        engine: Box::new(make),
        shelf: around.shelf.clone(),
        log,
        logs: logs.clone(),
        clock: around.clock.clone(),
        pause: around.sleep.clone(),
        opening_pause: around.sleep.clone(),
    };
    let host = Host::new(options).map_err(|refused| match refused {
        Refused::Wrong(why) | Refused::StillHeld(_, why) => Ended(why),
    })?;
    let reader = made.get().cloned().ok_or_else(|| Ended("the host made no engine".to_owned()))?;
    Ok((host, reader, held))
}

/// Closes the core's log, however the command ends. Made before `Running`, so that it goes after it, and after recordings that are still being written then:
/// one that fails is told in the log.
pub struct LogOpen(pub Arc<Host>);

impl Drop for LogOpen {
    fn drop(&mut self) {
        self.0.close_log();
    }
}

/// Stops what was begun, but for the log (`LogOpen`), however the command ends: the page is told, then the host stops, and only then does the server give its
/// port back, so that until then the page can say that LeafPeek is shutting down.
pub struct Running<'a> {
    pub around: &'a Around,
    pub host: Arc<Host>,
    pub controls: Arc<Controls>,
    pub ending: &'a Ending,
}

impl Drop for Running<'_> {
    fn drop(&mut self) {
        self.ending.begin(); // first, since each of the others can wait for the log or the disk
        self.controls.stop();
        self.host.stop_all_but_the_log(&|| self.around.stops.soon());
        self.ending.all_but_recordings();
    }
}

/// What opens a file, a folder or an address for the player.
pub fn desktop(around: &Around, logs: &Arc<CoreLogs>) -> Desktop {
    let warns = logs.clone();
    Desktop {
        opener: around.opener.clone(),
        processes: around.processes.clone(),
        home: Some(around.home.clone()),
        wait: crate::desktop::WAIT,
        warn: Arc::new(move |line| warns.write(&Record::new(Level::Warning, "desktop", line))),
    }
}

/// The core's log for the packages that say things as the engine does, with the part of LeafPeek that says it.
pub fn log_of(logs: &Arc<CoreLogs>, part: &'static str) -> engine::Log {
    let logs: Weak<CoreLogs> = Arc::downgrade(logs);
    engine::Log::to(move |level, line| {
        let level = match level {
            engine::Level::Debug => Level::Debug,
            engine::Level::Info => Level::Info,
            engine::Level::Warning => Level::Warning,
            engine::Level::Error => Level::Error,
        };
        if let Some(logs) = logs.upgrade() {
            logs.write(&Record::new(level, part, line));
        }
    })
}

/// What an engine is handed.
pub fn seen_around(around: &Around, logs: &Arc<CoreLogs>) -> engine::seen::Around {
    let (shelf, pause, now) = (around.shelf.clone(), around.sleep.clone(), around.now.clone());
    let read = move |path: &Path| {
        shelf.read(path, TRIES, &*pause).map_err(|problem| match problem {
            Problem::Other(error) => error,
            Problem::StillHeld(_, why) => std::io::Error::other(why),
        })
    };
    engine::seen::Around { files: around.shelf.files.clone(), read: Arc::new(read), now: Arc::new(move || now().iso()), log: for_engine(logs) }
}

/// The items' icons, which are kept in this folder.
pub fn icons(around: &Around, logs: &Arc<CoreLogs>, folder: PathBuf) -> Arc<ItemIcons> {
    let now = around.now.clone();
    Arc::new(ItemIcons::new(item_icons::Given {
        folder,
        files: around.shelf.files.clone(),
        known: Arc::new(|id| u32::try_from(id).is_ok_and(|id| reader::tables::items::by_id(id).is_some())),
        web: around.web.clone(),
        time: Time { now: around.clock.clone(), today: Arc::new(move || now().seconds), by_hand: false },
        log: logs.clone(),
    }))
}
