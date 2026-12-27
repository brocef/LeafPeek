//! The host and the collector on threads of their own, as `leafpeek run` uses them. The book `host-loop.jsonl` asks for everything that has one
//! answer whatever the order; here is what only threads can do wrong.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::mpsc::{Receiver, Sender, channel};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use engine::subscriptions::Subscriptions;
use engine::view::Shown;
use files::{Files, Memory};
use leafpeek_host::collecting::{Clips, Hears, Kept, Local, Pictures, Readings, TaskCollector, Tools};
use leafpeek_host::core::{Host, Options, Reads, Reporting, Subscribed, locked};
use leafpeek_host::driven::{InProgram, Speaks};
use leafpeek_host::given::{Clock, CoreLog, Line};
use leafpeek_host::held::Shelf;
use leafpeek_host::joining::{CoreLogs, Places, Prints, Sentences};
use leafpeek_host::plugins::{Collector, find};
use telling::logs::Moment;
use types::{Json, Object};

type Tried = Result<(), Box<dyn std::error::Error>>;

/// A test fails when what it waits for has not come by then.
const LONGEST: Duration = Duration::from_secs(30);

/// An engine that sees nothing.
struct Nothing(Subscriptions);

impl Reads for Nothing {
    fn now(&self) -> Shown {
        Shown::default()
    }
    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        self.0.subscribe(kinds.iter().cloned())
    }
    fn need(&self, _: Option<BTreeSet<String>>) {}
    fn set_rate(&self, _: i64) {}
    fn start(&self) -> Result<(), String> {
        Ok(())
    }
    fn stop(&self) {}
}

/// A plugin that passes on what it is sent. A click on "wait" keeps it busy until somebody lets it go.
struct Tells {
    heard: Sender<Json>,
    go: Arc<Mutex<Receiver<()>>>,
}

impl Speaks for Tells {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        let waits = message.get("id").and_then(Json::text) == Some("wait");
        _ = self.heard.send(message.clone());
        if waits {
            _ = locked(&self.go).recv_timeout(LONGEST);
        }
        Ok(Vec::new())
    }
}

struct Running {
    host: Arc<Host>,
    files: Arc<Memory>,
    heard: Receiver<Json>,
    go: Sender<()>,
}

impl Running {
    /// The next message of this kind.
    fn next(&self, kind: &str) -> Result<Json, Box<dyn std::error::Error>> {
        let until = Instant::now() + LONGEST;
        loop {
            // The host sends its state all the time, so each message alone comes soon
            let message = self.heard.recv_timeout(until.saturating_duration_since(Instant::now())).map_err(|_| format!("no {kind} came"))?;
            if message.get("type").and_then(Json::text) == Some(kind) {
                return Ok(message);
            }
        }
    }

    fn log(&self) -> Result<String, Box<dyn std::error::Error>> {
        Ok(String::from_utf8(self.files.read(Path::new("/data/host/logs/core.log"))?)?)
    }
}

fn clock() -> Clock {
    let begun = Instant::now();
    Arc::new(move || 1000.0 + begun.elapsed().as_secs_f64())
}

fn started() -> Result<Running, Box<dyn std::error::Error>> {
    let files = Arc::new(Memory::new(|| 1.8e12));
    files.make_folders(Path::new("/data/plugins/tells"))?;
    files.write(Path::new("/data/plugins/tells/plugin.yaml"), b"title: Tells\ncommand: [python, tells.py]\n")?;
    let shared: Arc<dyn Files> = files.clone();
    let now = Arc::new(|| Moment { seconds: 1.8e9, offset: 0 });
    let places = Places { files: shared.clone(), now, clock: clock(), home: None, version: "0".to_owned(), system: "a test".to_owned(), hiding: None };
    let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|_| ())));
    let (heard, hears) = channel();
    let (go, waits) = channel();
    let waits = Arc::new(Mutex::new(waits));
    let (folder, plugin_logs, core) = (PathBuf::from("/data/host"), logs.clone(), logs.clone() as Arc<dyn CoreLog>);
    let own = folder.join("logs");
    let host = Host::new(Options {
        settings_folder: None,
        home: PathBuf::from("/home"),
        manifests: find(files.as_ref(), &[PathBuf::from("/data/plugins")], Path::new("python"), &core),
        development: None,
        browser: false,
        local: false,
        checking: false,
        usual_rate: None,
        log_file_kb: None,
        log_files_kept: None,
        font_set: None,
        reads: None,
        hide: None,
        collector: None,
        icons: None,
        starts: Arc::new(InProgram {
            makes: Box::new(move |_, _| Some(Box::new(Tells { heard: heard.clone(), go: waits.clone() }))),
            version: "0".to_owned(),
            files: shared.clone(),
            time: Arc::new(|| 1.8e9),
        }),
        plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(&own, name, sizes))),
        saying: Arc::new(Sentences::new(reader::analysis::ALL)),
        engine: Box::new(|_| Ok(Arc::new(Nothing(Subscriptions::new(engine::Log::default()))))),
        shelf: Shelf::plain(shared, Arc::new(|| "20261208-140312".to_owned())),
        log: core,
        logs,
        clock: clock(),
        pause: Arc::new(|_| ()),
        opening_pause: Arc::new(|_| ()),
        folder,
    })
    .map_err(|why| format!("{why:?}"))?;
    host.start()?;
    Ok(Running { host, files, heard: hears, go })
}

fn turn(on: bool) -> Json {
    Object::new().with("type", "turn").with("plugin", "tells").with("on", on).into()
}

fn click(id: &str) -> Json {
    Object::new().with("type", "click").with("plugin", "tells").with("id", id).into()
}

#[test]
fn a_started_host_steps_by_itself_until_it_is_stopped() -> Tried {
    let running = started()?;
    running.next("hello")?;
    running.next("state")?;
    running.next("state")?; // the second one says that it goes on
    running.host.stop();
    running.next("goodbye")?;
    let log = running.log()?;
    assert!(log.trim_end().ends_with("LeafPeek shut down"), "{log}");
    assert!(running.heard.try_recv().is_err(), "nothing comes after the goodbye");
    Ok(())
}

#[test]
fn what_was_sent_just_before_the_stop_is_kept() -> Tried {
    let running = started()?;
    running.next("state")?;
    running.host.send(&turn(false))?;
    running.host.stop();
    let written = String::from_utf8(running.files.read(Path::new("/data/host/settings/plugins/tells.yaml"))?)?;
    assert!(written.contains("started: false"), "{written}");
    Ok(())
}

#[test]
fn a_flood_of_clicks_does_not_keep_a_plugin_from_its_goodbye() -> Tried {
    let running = started()?;
    running.next("hello")?;
    for _ in 0..3000 {
        running.host.send(&click("nothing"))?;
    }
    let begun = Instant::now();
    running.host.stop();
    assert!(begun.elapsed() < Duration::from_secs_f64(leafpeek_host::core::STOP_WAIT), "the stop does not wait until all are handled");
    running.next("goodbye")?;
    Ok(())
}

#[test]
fn clicks_from_several_threads_all_arrive_each_thread_s_in_order() -> Tried {
    const EACH: usize = 200;
    let running = started()?;
    running.next("hello")?;
    std::thread::scope(|scope| {
        for who in 0..4 {
            let host = running.host.clone();
            scope.spawn(move || (0..EACH).map(|number| host.send(&click(&format!("{who}/{number}")))).collect::<Result<Vec<_>, _>>());
        }
    });
    let mut next = [0; 4];
    for _ in 0..4 * EACH {
        let message = running.next("click")?;
        let id = message.get("id").and_then(Json::text).unwrap_or_default();
        let (who, number) = id.split_once('/').ok_or("another click")?;
        let next = next.get_mut(who.parse::<usize>()?).ok_or("another thread")?;
        assert_eq!(number.parse::<usize>()?, *next);
        *next += 1;
    }
    running.host.stop();
    Ok(())
}

#[test]
fn the_view_can_be_asked_for_and_the_stop_waits_only_so_long_while_a_step_is_stuck() -> Tried {
    let running = started()?;
    running.next("hello")?; // a click for a plugin that does not run yet is lost
    running.host.send(&click("wait"))?;
    running.next("click")?; // from here on the host's own thread is inside the plugin
    let begun = Instant::now();
    assert!(running.host.view().get("plugins").is_some());
    assert!(begun.elapsed() < Duration::from_secs(4), "the view does not wait for the step");
    let host = running.host.clone();
    let stopping = std::thread::spawn(move || host.stop());
    let until = Instant::now() + LONGEST;
    while !running.log()?.contains("still busy") {
        assert!(Instant::now() < until, "the stop does not go on");
        std::thread::yield_now();
    }
    assert!(begun.elapsed() >= Duration::from_secs_f64(leafpeek_host::core::STOP_WAIT));
    running.go.send(())?;
    stopping.join().map_err(|_| "the stop broke down")?;
    let log = running.log()?;
    assert!(log.contains("the host's own thread was still busy 5 seconds after it was asked to stop; stopping anyway"), "{log}");
    Ok(())
}

// ---------------------------------------------------------------------------------------------------------------- the collector

struct Quiet;

impl CoreLog for Quiet {
    fn take(&self, _: Line) {}
}

/// Records at once, and leaves it to the test to say when it was saved.
struct Recorder {
    files: Arc<Memory>,
    told: Mutex<Vec<Hears>>,
}

impl Clips for Recorder {
    fn capture_to(&self, path: &Path, notes: &str, told: Hears) -> Result<String, String> {
        self.files.make_folder(path).map_err(|error| error.to_string())?;
        self.files.write(&path.join("recording.jsonl"), recording(notes).as_bytes()).map_err(|error| error.to_string())?;
        locked(&self.told).push(told);
        Ok(String::new())
    }
    fn record_to(&self, path: &Path, notes: &str, _: f64, told: Hears) -> Result<String, String> {
        self.capture_to(path, notes, told)
    }
    fn stop_recording(&self) -> Result<bool, String> {
        Ok(false)
    }
    fn pictures_from(&self) -> Option<String> {
        None
    }
}

fn recording(notes: &str) -> String {
    let header = Object::new().with("type", "header").with("format", 1).with("notes", notes);
    format!("{}\n{{\"type\": \"frame\"}}\n", Json::from(header).written())
}

/// A picture whose saving takes until the test lets it go.
struct Slow {
    begun: Sender<()>,
    go: Arc<Mutex<Receiver<()>>>,
}

impl Kept for Slow {
    fn write(&self, _: &Path, _: &str) -> Result<(), String> {
        _ = self.begun.send(());
        locked(&self.go).recv_timeout(LONGEST).map_err(|error| error.to_string())
    }
    fn readings(&self, _: &str, _: &[String], _: &[(String, Json)]) -> Readings {
        Readings { text: "{}\n".to_owned(), counted: (1, 0) }
    }
}

struct Keeps {
    begun: Sender<()>,
    go: Arc<Mutex<Receiver<()>>>,
}

impl Pictures for Keeps {
    fn kept(&self) -> Option<Box<dyn Kept>> {
        Some(Box::new(Slow { begun: self.begun.clone(), go: self.go.clone() }))
    }
    fn newest_age(&self) -> Option<f64> {
        Some(0.1)
    }
}

type Collects = (TaskCollector, Arc<Recorder>, Arc<Memory>);

fn collector() -> Collects {
    let files = Arc::new(Memory::new(|| 0.0));
    let clips = Arc::new(Recorder { files: files.clone(), told: Mutex::default() });
    let local = Arc::new(|| Local { written: "2026-12-08T14:03:12-05:00".to_owned(), stamp: "20261208-140312".to_owned() });
    let tools = Tools { clips: clips.clone(), files: files.clone(), log: Arc::new(Quiet), clock: clock(), local, pause: Arc::new(|_| ()) };
    (TaskCollector::new(Path::new("/data/tasks"), tools), clips, files)
}

fn ask(collector: &TaskCollector, message: Object, answers: &Sender<Json>) {
    let answers = answers.clone();
    collector.ask(&message.into(), Arc::new(move |answer| drop(answers.send(answer))));
}

fn capture(amount: i64) -> Object {
    Object::new().with("type", "collect").with("kind", "capture").with("task", "shops").with("amount", amount)
}

fn status(answers: &Receiver<Json>) -> Result<(String, String), Box<dyn std::error::Error>> {
    let answer = answers.recv_timeout(LONGEST)?;
    let text = |name: &str| answer.get(name).and_then(Json::text).unwrap_or_default().to_owned();
    Ok((text("status"), text("text")))
}

#[test]
fn pictures_saved_at_the_same_moment_write_whole_lines_and_complete_once() -> Tried {
    const PICTURES: usize = 8;
    let (collector, clips, files) = collector();
    let (tell, answers) = channel();
    for _ in 0..PICTURES {
        ask(&collector, capture(PICTURES as i64), &tell);
    }
    let told = std::mem::take(&mut *locked(&clips.told));
    assert_eq!(told.len(), PICTURES);
    std::thread::scope(|scope| {
        for told in &told {
            scope.spawn(move || told("saved", "a picture"));
        }
    });
    for _ in 0..PICTURES {
        assert_eq!(status(&answers)?.0, "saved");
    }
    let lines = String::from_utf8(files.read(Path::new("/data/tasks/events.jsonl"))?)?;
    let events = lines.lines().map(Json::parse).collect::<Result<Vec<_>, _>>()?;
    let of = |kind: &str| events.iter().filter(|event| event.get("event").and_then(Json::text) == Some(kind)).count();
    assert_eq!((of("result"), of("complete"), events.len()), (PICTURES, 1, PICTURES + 1));
    Ok(())
}

#[test]
fn a_slow_report_holds_nobody_up_and_the_stop_waits_for_it() -> Tried {
    let (collector, clips, files) = collector();
    let ((begun, begins), (go, waits)) = (channel(), channel());
    collector.read_from(Arc::new(Keeps { begun, go: Arc::new(Mutex::new(waits)) }));
    let (tell, answers) = channel();
    let report = || Object::new().with("type", "collect").with("kind", "report").with("about", "unread").with("readers", Vec::<Json>::new());
    ask(&collector, report(), &tell);
    begins.recv_timeout(LONGEST)?; // it is being saved
    ask(&collector, report(), &tell);
    assert_eq!(status(&answers)?, ("refused".to_owned(), "a report is still being saved".to_owned()));
    ask(&collector, capture(1), &tell);
    let told = std::mem::take(&mut *locked(&clips.told));
    told.iter().for_each(|told| told("saved", "a picture"));
    assert_eq!(status(&answers)?.0, "saved", "a picture is saved meanwhile");
    collector.end(); // the plugin's end does not wait for it either
    collector.close();
    collector.join(0.01);
    assert!(answers.try_recv().is_err(), "it is still being saved");
    go.send(())?;
    collector.join(LONGEST.as_secs_f64());
    assert_eq!(status(&answers)?, ("saved".to_owned(), "saved report-unread-20261208-140312: 1 values read, 0 not read".to_owned()));
    assert!(files.is_file(Path::new("/data/reports/report-unread-20261208-140312/readings.json")));
    ask(&collector, report(), &tell);
    assert_eq!(status(&answers)?, ("refused".to_owned(), "LeafPeek is shutting down, so no report can be saved".to_owned()));
    Ok(())
}
