//! A host that has read pictures of the game, with LeafPeek's own plugins, and its web page.

use std::path::Path;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::time::SystemTime;

use commands::ports;
use commands::program::VERSION;
use engine::engine::{Engine, Options as Reading};
use engine::inputs::{Given, PushInput};
use engine::seen::Around as Seen;
use files::{Disk, Files};
use host::core::{Options, Refused, Wanted, locked};
use host::driven::{Driven, InProgram, Steps};
use host::given::Log;
use host::held::Shelf;
use host::joining::{CoreLogs, Places, Prints, Reader, Sentences, for_engine};
use host::plugins::{Manifest, find};
use overlay::own_controls::{Around as Now, OwnControls};
use picture::Pixels;
use plugin::Runner;
use server::quiet_server::{QuietServer, Serving};
use server::web_page::{App, Controls, Host, Refused as NotTaken, WebPage, address};
use system::System;
use telling::logs::Moment;
use tracker::{Outside, Progression};
use types::{Json, Object};
use web::plugins::{Clocks, made, manifests};

use super::scenes::{MARKET, TRACKER};
use crate::making::repository::Repository;

/// Seconds since 1970, in UTC: the times on the pages.
pub fn now() -> Moment {
    Moment { seconds: SystemTime::UNIX_EPOCH.elapsed().map_or(0.0, |since| since.as_secs_f64()), offset: 0 }
}

/// The host's clock, which only the pictures move on, so that minutes take seconds.
#[derive(Clone, Default)]
struct Clock(Arc<AtomicU64>);

impl Clock {
    fn at(&self) -> f64 {
        f64::from_bits(self.0.load(Ordering::SeqCst))
    }

    fn later(&self, seconds: f64) {
        self.0.store((self.at() + seconds).to_bits(), Ordering::SeqCst);
    }
}

fn tracker_in_rust(log: &Log) -> Vec<Manifest> {
    let folder = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek/plugins");
    find(&Disk, &[folder], Path::new("python"), log).into_iter().filter(|one| one.name == TRACKER).map(|one| Manifest { own: true, ..one }).collect()
}

pub struct Shown {
    clock: Clock,
    frames: Arc<PushInput>,
    host: Driven,
    serving: Option<Serving>,
}

impl Shown {
    /// The host has read nothing yet. `records` writes the invented market.
    pub fn new(folder: &Path, records: impl Fn(&Path, f64) -> Result<(), String>) -> Result<Self, String> {
        records(&folder.join("plugin-data/market_analyzer/scans.sqlite3"), now().seconds)?;
        let clock = Clock::default();
        clock.later(1000.0);
        let ticks = || -> host::given::Clock {
            let clock = clock.clone();
            Arc::new(move || clock.at())
        };
        let files: Arc<dyn Files> = Arc::new(Disk);
        let places =
            Places { files: files.clone(), now: Arc::new(now), clock: ticks(), home: None, version: VERSION.to_owned(), system: "the README's pictures".to_owned(), hiding: None };
        let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|line| eprintln!("{line}"))));
        let log: Log = logs.clone();
        let input_clock = clock.clone();
        let frames = Arc::new(PushInput::new(Arc::new(move || input_clock.at()), 1, Some(System::Mac)));
        let (input, engine_files, engine_log) = (frames.clone(), files.clone(), for_engine(&logs));
        let engine = Box::new(move |wanted: &Wanted| -> Result<Arc<dyn Steps>, String> {
            let read = engine_files.clone();
            let around = Seen { files: engine_files, read: Arc::new(move |path| read.read(path)), now: Arc::new(|| now().iso()), log: engine_log };
            let options = Reading {
                helpers: (helpers::BUILT_IN, &helpers::BUILT_IN.iter().map(|helper| helper.name).collect::<Vec<_>>()),
                learn: Some(wanted.learn.clone()),
                font_set: wanted.font_set.clone(),
                ..Reading::new(around)
            };
            Ok(Arc::new(Reader { engine: Engine::new(input.clone(), options)?, input }))
        });
        let clocks = Clocks { seconds: Arc::new(|| now().seconds) };
        let (plugin_logs, logs_folder) = (logs.clone(), folder.join("logs"));
        let options = Options {
            loaded: None,
            folder: folder.to_owned(),
            settings_folder: None,
            home: folder.to_owned(),
            // Those that are files for a page or for Node are missing on the pictures. The Tracker is the one in Rust, which draws the same and is in no program of LeafPeek's any more
            manifests: [manifests(&log)?, tracker_in_rust(&log)].concat(),
            development: None,
            browser: false,
            local: false,
            checking: false,
            usual_rate: None,
            log_file_kb: None,
            log_files_kept: None,
            font_set: None,
            reads: Some(Vec::new()),
            hide: None,
            collector: None,
            icons: None,
            starts: Arc::new(InProgram {
                makes: Box::new(move |manifest, around| {
                    if manifest.name == TRACKER {
                        return Some(Box::new(Runner::new(Progression::new(Outside { date: Arc::new(|| now().iso()), web_page: false }), around)));
                    }
                    made(&manifest.name, around, &clocks)
                }),
                version: VERSION.to_owned(),
                files: files.clone(),
                time: Arc::new(|| now().seconds),
            }),
            plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(&logs_folder, name, sizes))),
            saying: Arc::new(Sentences::new(reader::analysis::ALL)),
            engine: Box::new(|_| Err("the driven host puts its own here".to_owned())),
            shelf: Shelf::plain(files, Arc::new(|| now().in_a_name())),
            log,
            logs,
            clock: ticks(),
            pause: Arc::new(|_| ()),
            opening_pause: Arc::new(|_| ()),
        };
        let host = Driven::new(options, engine).map_err(|refused| match refused {
            Refused::Wrong(why) | Refused::StillHeld(_, why) => why,
        })?;
        host.start()?;
        Ok(Self { clock, frames, host, serving: None })
    }

    /// The host reads this picture, so many times, each so many seconds after the one before.
    pub fn read(&self, pixels: &Arc<Pixels>, times: usize, seconds: f64) -> Result<(), String> {
        for _ in 0..times {
            self.clock.later(seconds);
            self.frames.submit(Given::Pixels(pixels.clone()), false, None)?;
            self.host.step(true)?;
        }
        Ok(())
    }

    fn send(&self, kind: &str, plugin: &str, id: &str, text: Option<&str>) -> Result<(), String> {
        let message = Object::new().with("type", kind).with("plugin", plugin).with("id", id);
        self.host.host().send(&if let Some(text) = text { message.with("text", text) } else { message }.into())
    }

    pub fn begin_session(&self, pixels: &Arc<Pixels>) -> Result<(), String> {
        self.send("click", TRACKER, "Start session", None)?;
        self.read(pixels, 1, 2.0)?;
        self.send("click", TRACKER, "Not now", None)
    }

    /// Types an item into the Market Analyzer's search; "" ends the search.
    pub fn search(&self, item: &str) -> Result<(), String> {
        self.send("input", MARKET, "search", Some(item))?;
        self.host.step(true)
    }

    pub fn view(&self) -> Object {
        self.host.host().view()
    }

    /// Where its web page is, which is there from the first time that somebody asks.
    pub fn address(&mut self, repository: &Repository) -> Result<String, String> {
        if self.serving.is_none() {
            let failed = |error: std::io::Error| format!("the web page cannot be shown: {error}");
            let controls = Arc::new(SideBar(Mutex::new(OwnControls::new("leafpeek run", VERSION))));
            let app = App::Folder(repository.top().join("leafpeek/host/web/app"));
            let site = WebPage { host: self.host.host().clone(), controls: Some(controls), app };
            self.serving = Some(QuietServer::bound(&ports::Own, 0, Vec::new()).and_then(|server| server.start(Arc::new(site))).map_err(failed)?);
        }
        self.serving.as_ref().map(|serving| address(serving.port())).ok_or_else(|| "the web page cannot be shown".to_owned())
    }
}

impl Drop for Shown {
    fn drop(&mut self) {
        self.serving.iter().for_each(Serving::stop);
        self.host.stop();
    }
}

/// So that the page's side bar is that of `leafpeek run`. No program's loop carries anything out.
struct SideBar(Mutex<OwnControls>);

impl Controls for SideBar {
    fn view(&self, here: bool) -> Json {
        locked(&self.0).view(here, "", &Now { now: 0.0, captured: None, has_settings: &|_| false }).into()
    }

    fn ask(&self, _: Json, _: bool) -> Result<(), NotTaken> {
        Err(NotTaken::NotUnderstood)
    }

    fn pass_on(&self, _: &dyn Host, _: Json) -> Result<(), NotTaken> {
        Err(NotTaken::NotUnderstood)
    }
}
