//! LeafPeek's real plugins in a host, with a stand-in for what the engine shows, and beside them one that shows everything from every picture (`shows_everything`).

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use engine::now::Showing;
use engine::subscriptions::Subscriptions;
use engine::view::{Shown, Wakes};
use files::{Disk, Files, Memory};
use host::core::{Host, Options, Reads, Subscribed, locked};
use host::driven::{InProgram, Speaks};
use host::given::{Clock, CoreLog};
use host::held::Shelf;
use host::joining::{CoreLogs, Places, Prints, Sentences};
use host::plugins::{Manifest, find};
use plugin::Runner;
use telling::logs::Moment;
use tracker::{Outside, Progression};
use types::Json;
use web::plugins::{Clocks, made, manifests};

#[path = "../../src/shows_everything.rs"]
pub mod shows_everything;
use shows_everything::ShowsEverything;

/// What an engine shows.
pub struct Shows(Mutex<(Shown, Showing)>, Subscriptions);

struct Shared(Arc<Shows>);

impl Reads for Shared {
    fn now(&self) -> Shown {
        locked(&self.0.0).0.clone()
    }
    fn both(&self) -> (Shown, Showing) {
        locked(&self.0.0).clone()
    }
    fn wake(&self, _: Wakes) {}
    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        self.0.1.subscribe(kinds.iter().cloned())
    }
    fn need(&self, _: Option<BTreeSet<String>>) {}
    fn set_rate(&self, _: i64) {}
    fn start(&self) -> Result<(), String> {
        Ok(())
    }
    fn stop(&self) {}
}

/// A plugin whose drawings are kept, each with whether it was drawn from a look.
struct Kept(Box<dyn Speaks>, Arc<Mutex<Vec<(bool, Json)>>>);

impl Speaks for Kept {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        let sent = self.0.receive(message)?;
        if let Some(look) = message.get("look").and_then(Json::truth) {
            locked(&self.1).extend(sent.iter().map(|drawing| (look, drawing.clone())));
        }
        Ok(sent)
    }
    fn broke(&self) -> Vec<String> {
        self.0.broke()
    }
}

pub struct Played {
    /// What the plugin that shows everything drew, in its order.
    pub drawn: Arc<Mutex<Vec<(bool, Json)>>>,
    pub host: Arc<Host>,
    pub shows: Arc<Shows>,
    pub now: Arc<Mutex<f64>>,
    pub files: Arc<Memory>,
}

/// The Progression Tracker in Rust. No page and no program of LeafPeek's has it any more; until it is deleted these tests still hold it to what it did.
fn tracker_in_rust(log: &Arc<dyn CoreLog>) -> Vec<Manifest> {
    let folder = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek/plugins");
    find(&Disk, &[folder], Path::new("python"), log).into_iter().filter(|one| one.name == "progression_tracker").map(|one| Manifest { own: true, ..one }).collect()
}

/// A plugin that sends all that a plugin can send.
struct Full;

impl Speaks for Full {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        if message.get("type").and_then(Json::text) != Some("state") {
            return Ok(Vec::new());
        }
        let drawing = r#"{"type": "draw",
            "shapes": [{"shape": "label", "x": 300, "y": 300, "text": "beside an item"}],
            "panel": [{"type": "notice", "text": "on the card"}],
            "web_panel": [{"type": "notice", "text": "on the page"}],
            "overview": [{"type": "notice", "text": "on the Overview"}],
            "data": {"some": "data"},
            "explains": [{"at": 0, "of": [["player_shop", "rows", "covered"]]}]}"#;
        Ok(vec![Json::parse(drawing)?])
    }
    fn broke(&self) -> Vec<String> {
        Vec::new()
    }
}

impl Played {
    pub fn new() -> Self {
        let played = Self::beside(&[], None);
        played.host.send(&Json::parse(r#"{"type": "turn", "plugin": "shows_everything", "on": true}"#).unwrap()).unwrap();
        played
    }

    /// With more plugins, by their names and what stands in their plugin.yaml: each is a `Full`. `reads` is what the host itself needs, None when it does not say.
    pub fn beside(more: &[(&str, &str)], reads: Option<Vec<String>>) -> Self {
        let (files, now) = (Arc::new(Memory::new(|| 1.8e12)), Arc::new(Mutex::new(1000.0)));
        for (name, yaml) in more {
            let folder = Path::new("/more").join(name);
            files.make_folders(&folder.join("web")).unwrap();
            files.write(&folder.join("plugin.yaml"), yaml.as_bytes()).unwrap();
            files.write(&folder.join("web/index.html"), b"a page of its own").unwrap();
        }
        let shared: Arc<dyn Files> = files.clone();
        let (time, moment) = (now.clone(), Arc::new(|| Moment { seconds: 1.8e9, offset: 0 }));
        let clock: Clock = Arc::new(move || *locked(&time));
        let places = Places { files: shared.clone(), now: moment, clock: clock.clone(), home: None, version: "0".to_owned(), system: "a test".to_owned(), hiding: None };
        let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|line| eprintln!("{line}"))));
        let core = logs.clone() as Arc<dyn CoreLog>;
        let mut more_plugins = find(files.as_ref(), &[PathBuf::from("/more")], Path::new("python"), &core);
        more_plugins.iter_mut().for_each(|manifest| manifest.own = true);
        let shows = Arc::new(Shows(Mutex::default(), Subscriptions::new(engine::Log::default())));
        let (engine, plugin_logs) = (shows.clone(), logs.clone());
        let clocks = Clocks { seconds: Arc::new(|| 1.8e9) };
        let drawn = Arc::<Mutex<Vec<(bool, Json)>>>::default();
        let kept = drawn.clone();
        let options = Options {
            loaded: None,
            folder: PathBuf::from("/data/host"),
            settings_folder: None,
            home: PathBuf::from("/home"),
            manifests: [manifests(&core).unwrap(), tracker_in_rust(&core), vec![shows_everything::manifest(&core).unwrap()], more_plugins].concat(),
            development: None,
            browser: false,
            local: false,
            checking: false,
            usual_rate: Some(10),
            log_file_kb: None,
            log_files_kept: None,
            font_set: None,
            reads,
            hide: None,
            collector: None,
            icons: None,
            starts: Arc::new(InProgram {
                makes: Box::new(move |manifest, around| {
                    if manifest.name == shows_everything::NAME {
                        return Some(Box::new(Kept(Box::new(Runner::new(ShowsEverything, around)), kept.clone())));
                    }
                    if manifest.name == "progression_tracker" {
                        let date = Arc::new(|| "2027-01-15T08:00:00+00:00".to_owned());
                        return Some(Box::new(Runner::new(Progression::new(Outside { date, web_page: true }), around)));
                    }
                    Some(made(&manifest.name, around, &clocks).unwrap_or_else(|| Box::new(Full)))
                }),
                version: "0".to_owned(),
                files: shared.clone(),
                time: Arc::new(|| 1.8e9),
            }),
            plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(Path::new("/data/host/logs"), name, sizes))),
            saying: Arc::new(Sentences::new(reader::analysis::ALL)),
            engine: Box::new(move |_| Ok(Arc::new(Shared(engine)))),
            shelf: Shelf::plain(shared, Arc::new(|| "20270115-080000".to_owned())),
            log: core,
            logs,
            clock,
            pause: Arc::new(|_| ()),
            opening_pause: Arc::new(|_| ()),
        };
        let host = Host::new(options).unwrap_or_else(|why| panic!("{why:?}"));
        Self { drawn, host, shows, now, files }
    }

    /// The engine has read this, and the host steps.
    pub fn step(&self, time: f64, look: Shown, showing: Showing) {
        *locked(&self.now) = time;
        *locked(&self.shows.0) = (look, showing);
        self.host.one_step();
    }

    /// The labels of a plugin as a display draws them: the place and the text of each.
    pub fn texts(&self, plugin: &str) -> Vec<(f64, f64, String)> {
        let view = self.host.view();
        let its = view.get("plugins").and_then(Json::list).unwrap().iter().find(|one| one.get("name").and_then(Json::text) == Some(plugin)).unwrap();
        assert_eq!(its.get("problem").and_then(Json::text), Some(""), "{plugin}");
        let shapes = its.get("shapes").and_then(Json::list).unwrap();
        assert!(shapes.iter().all(|shape| shape.get("follows").is_none()), "a display needs to know nothing of it");
        let number = |shape: &Json, name: &str| shape.get(name).and_then(Json::number);
        shapes.iter().filter_map(|shape| Some((number(shape, "x")?, number(shape, "y")?, shape.get("text")?.text()?.to_owned()))).collect()
    }
}
