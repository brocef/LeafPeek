//! The host and the collector on threads of their own, as `leafpeek run` uses them. The book `host-loop.jsonl` asks for everything that has one
//! answer whatever the order; here is what only threads can do wrong.

use std::collections::BTreeSet;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender, channel};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::{Duration, Instant};

use engine::subscriptions::Subscriptions;
use engine::view::Shown;
use files::{Files, Memory};
use leafpeek_host::collecting::tasks::Sort;
use leafpeek_host::collecting::{Alone, Clips, Hears, Kept, Local, Pictures, Readings, TaskCollector, Tools};
use leafpeek_host::core::{Host, Icons, Logs, Options, Reads, Refused, Reporting, Subscribed, locked};
use leafpeek_host::driven::{Driven, InProgram, Speaks};
use leafpeek_host::given::{Clock, CoreLog, Hide, Line};
use leafpeek_host::held::Shelf;
use leafpeek_host::joining::{CoreLogs, Places, Prints, Sentences};
use leafpeek_host::plugins::{Collector, find};
use telling::logs::Moment;
use types::{Json, Object};

mod hooked;
use hooked::{Hook, Hooked};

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

    fn broke(&self) -> Vec<String> {
        Vec::new()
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

    /// Clicks until the plugin hears of it: a click that comes while a plugin is being started anew is dropped.
    fn clicks(&self, id: &str) -> Tried {
        let until = Instant::now() + LONGEST;
        while Instant::now() < until {
            self.host.send(&click(id))?;
            let again = Instant::now() + Duration::from_secs(1);
            while let Ok(message) = self.heard.recv_timeout(again.saturating_duration_since(Instant::now())) {
                if message.get("type").and_then(Json::text) == Some("click") {
                    return Ok(());
                }
            }
        }
        Err("no click came".into())
    }

    /// Stops the host while its own thread is stuck in the plugin, and lets the plugin go once the stop waits for that thread no longer, which is after `STOP_WAIT`.
    /// Not before, and not after the stop: that waits for the plugin itself too, which is in this program here.
    fn stops_while_stuck(&self) -> Tried {
        let host = self.host.clone();
        let stopping = std::thread::spawn(move || host.stop());
        let until = Instant::now() + LONGEST;
        while !self.log()?.contains("still busy") {
            assert!(Instant::now() < until, "the stop does not go on");
            std::thread::yield_now();
        }
        self.go.send(())?;
        stopping.join().map_err(|_| "the stop broke down".into())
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
    started_with(None)
}

fn started_with(collector: Option<Arc<dyn Reporting>>) -> Result<Running, Box<dyn std::error::Error>> {
    let files = Arc::new(Memory::new(|| 1.8e12));
    files.make_folders(Path::new("/data/plugins/tells"))?;
    files.write(Path::new("/data/plugins/tells/plugin.yaml"), b"title: Tells\ncommand: [python, tells.py]\n")?;
    let (options, heard, go) = options(files.clone());
    let host = Host::new(Options { collector, ..options }).map_err(|why| format!("{why:?}"))?;
    host.start()?;
    Ok(Running { host, files, heard, go })
}

/// What a host is made with whose plugins are those in `/data/plugins`; what they hear; and what lets go of a busy one.
fn options(shared: Arc<dyn Files>) -> (Options, Receiver<Json>, Sender<()>) {
    let now = Arc::new(|| Moment { seconds: 1.8e9, offset: 0 });
    let places = Places { files: shared.clone(), now, clock: clock(), home: None, version: "0".to_owned(), system: "a test".to_owned(), hiding: None };
    let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|_| ())));
    let (heard, hears) = channel();
    let (go, waits) = channel();
    let waits = Arc::new(Mutex::new(waits));
    let (folder, plugin_logs, core) = (PathBuf::from("/data/host"), logs.clone(), logs.clone() as Arc<dyn CoreLog>);
    let own = folder.join("logs");
    let options = Options {
        loaded: None,
        settings_folder: None,
        home: PathBuf::from("/home"),
        manifests: find(shared.as_ref(), &[PathBuf::from("/data/plugins")], Path::new("python"), &core),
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
    };
    (options, hears, go)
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
    running.stops_while_stuck()?;
    assert!(begun.elapsed() >= Duration::from_secs_f64(leafpeek_host::core::STOP_WAIT));
    let log = running.log()?;
    assert!(log.contains("the host's own thread was still busy 5 seconds after it was asked to stop; stopping anyway"), "{log}");
    Ok(())
}

/// Three plugins, whose settings files another program holds from the moment that it is told so, and what each pause and goodbye was, in their order.
struct HeldUpFiles {
    files: Arc<Memory>,
    options: Options,
    held: Arc<AtomicBool>,
    done: Arc<Mutex<Vec<Result<f64, String>>>>,
}

fn three_with_held_files() -> Result<HeldUpFiles, Box<dyn std::error::Error>> {
    let files = Arc::new(Memory::new(|| 1.8e12));
    for name in ["one", "two", "three"] {
        let folder = Path::new("/data/plugins").join(name);
        files.make_folders(&folder)?;
        files.write(&folder.join("plugin.yaml"), format!("title: {name}\ncommand: [python, main.py]\nreads: []\n").as_bytes())?;
    }
    let (held, done) = (Arc::new(AtomicBool::new(false)), Arc::new(Mutex::new(Vec::new())));
    let holds = held.clone();
    let hook: Hook = Box::new(move |_, path| {
        let refused = holds.load(Ordering::SeqCst) && path.parent().is_some_and(|folder| folder.ends_with("settings/plugins"));
        if refused { Err(io::ErrorKind::PermissionDenied.into()) } else { Ok(()) }
    });
    let (mut options, _, _) = options(Arc::new(Hooked { files: files.clone(), hook }));
    options.shelf.may_not_read = Arc::new(|_, _| false); // held by another program, as on Windows, and not forbidden
    let (pauses, goodbyes) = (done.clone(), done.clone());
    options.opening_pause = Arc::new(move |seconds| locked(&pauses).push(Ok(seconds)));
    options.starts =
        Arc::new(InProgram { makes: Box::new(move |_, _| Some(Box::new(SaysGoodbye(goodbyes.clone())))), version: "0".to_owned(), files: files.clone(), time: Arc::new(|| 1.8e9) });
    Ok(HeldUpFiles { files, options, held, done })
}

/// Notes when it is told goodbye, which is when a plugin saves.
struct SaysGoodbye(Arc<Mutex<Vec<Result<f64, String>>>>);

impl Speaks for SaysGoodbye {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        if message.get("type").and_then(Json::text) == Some("goodbye") {
            locked(&self.0).push(Err("goodbye".to_owned()));
        }
        Ok(Vec::new())
    }

    fn broke(&self) -> Vec<String> {
        Vec::new()
    }
}

/// Python's `test_several_held_files_wait_for_one_second_together`. No plugin starts whose file nobody could read: the player may have turned it off.
#[test]
fn at_the_start_several_held_files_wait_for_one_second_together() -> Tried {
    let HeldUpFiles { options, held, done, .. } = three_with_held_files()?;
    held.store(true, Ordering::SeqCst);
    let host = Host::new(options).map_err(|why| format!("{why:?}"))?;
    let waited: f64 = locked(&done).iter().flatten().sum();
    assert!((waited - 1.0).abs() < 1e-9, "{waited}");
    let view = host.view();
    let on: Vec<Option<bool>> = view.get("plugins").and_then(Json::list).unwrap_or_default().iter().map(|plugin| plugin.get("on")?.truth()).collect();
    assert_eq!(on, [Some(false); 3]);
    Ok(())
}

/// Files of which this one is refused so many times, as while another program has it open.
fn refusing(files: &Arc<Memory>, name: &'static str, times: usize) -> Arc<Hooked> {
    let left = Mutex::new(times);
    let hook: Hook = Box::new(move |what, path| {
        let mut left = locked(&left);
        if what == "read" && path.ends_with(name) && *left > 0 {
            *left -= 1;
            return Err(io::ErrorKind::PermissionDenied.into());
        }
        Ok(())
    });
    Arc::new(Hooked { files: files.clone(), hook })
}

/// Python's `test_a_plugin_that_the_player_turned_off_does_not_start_while_its_file_is_held`, and once it is free.
#[test]
fn a_plugin_that_the_player_turned_off_does_not_start_while_its_file_is_held() -> Tried {
    let files = Arc::new(Memory::new(|| 1.8e12));
    files.make_folders(Path::new("/data/plugins/tells"))?;
    files.write(Path::new("/data/plugins/tells/plugin.yaml"), b"title: Tells\ncommand: [python, tells.py]\nreads: []\n")?;
    let own = Path::new("/data/host/settings/plugins/tells.yaml");
    files.make_folders(Path::new("/data/host/settings/plugins"))?;
    files.write(own, b"started: false\n")?;
    let (mut options, heard, _go) = options(refusing(&files, "tells.yaml", leafpeek_host::held::TRIES));
    options.shelf.may_not_read = Arc::new(|_, _| false);
    let host = Host::new(options).map_err(|why| format!("{why:?}"))?;
    let on = |host: &Host| host.view().get("plugins").and_then(Json::list)?.first()?.get("on")?.truth();
    let notice = host.view().get("notice").and_then(Json::text).unwrap_or_default().to_owned();
    assert!(on(&host) == Some(false) && notice.contains("tells.yaml is open in another program"), "{notice}");
    host.one_step();
    host.one_step();
    host.stop();
    assert_eq!(on(&host), Some(false));
    assert!(heard.try_recv().is_err(), "it was never started");
    assert!(String::from_utf8(files.read(own)?)?.contains("started: false"));
    Ok(())
}

/// Python's `test_no_host_is_made_while_the_core_s_file_is_held` and `test_a_driven_host_is_made_though_the_core_s_file_is_held_for_a_moment`. The defaults would
/// delete pictures that the player keeps, against what the file says.
#[test]
fn no_host_is_made_while_the_core_s_file_is_held_and_one_is_after_a_moment() -> Tried {
    for (times, made) in [(leafpeek_host::held::TRIES, false), (2, true)] {
        let files = Arc::new(Memory::new(|| 1.8e12));
        files.make_folders(Path::new("/data/host/settings"))?;
        files.write(Path::new("/data/host/settings/core.yaml"), b"screenshots_kept: 900\n")?;
        let (mut options, _, _) = options(refusing(&files, "settings/core.yaml", times));
        options.shelf.may_not_read = Arc::new(|_, _| false);
        let pauses = Arc::new(Mutex::new(0));
        let counts = pauses.clone();
        options.opening_pause = Arc::new(move |_| *locked(&counts) += 1);
        match Host::new(options) {
            Ok(_) => assert!(made && *locked(&pauses) == 2),
            Err(Refused::StillHeld(_, why)) => assert!(!made && why.contains("your settings"), "{why}"),
            Err(why) => return Err(format!("{why:?}").into()),
        }
        assert!(String::from_utf8(files.read(Path::new("/data/host/settings/core.yaml"))?)?.contains("screenshots_kept: 900"));
    }
    Ok(())
}

/// Python's `test_at_the_stop_the_plugins_save_first_and_held_files_wait_for_one_second_together`.
#[test]
fn at_the_stop_the_plugins_save_first_and_held_files_wait_for_one_second_together() -> Tried {
    let HeldUpFiles { files, options, held, done } = three_with_held_files()?;
    let host = Host::new(options).map_err(|why| format!("{why:?}"))?;
    host.one_step();
    held.store(true, Ordering::SeqCst);
    for name in ["one", "two", "three"] {
        host.send(&Json::parse(&format!(r#"{{"type": "setting", "owner": "{name}", "name": "started", "value": false}}"#))?)?;
    }
    // One of them goes on, so that somebody has something to save
    host.send(&Json::parse(r#"{"type": "turn", "plugin": "three", "on": true}"#)?)?;
    host.one_step();
    locked(&done).clear();
    host.stop();
    let done = locked(&done);
    assert_eq!(done.first(), Some(&Err("goodbye".to_owned())), "{done:?}");
    let waited: f64 = done.iter().flatten().sum();
    assert!(waited > 0.5 && waited <= 1.0 + 1e-9, "{done:?}");
    let there = String::from_utf8(files.read(Path::new("/data/host/settings/plugins/one.yaml"))?)?;
    assert!(there.contains("started: true"), "a held file is left as it is: {there}");
    Ok(())
}

/// Python's `test_the_files_of_a_host_whose_thread_is_stuck_are_left_to_it`: two threads would otherwise write one file.
#[test]
fn a_change_that_waits_is_not_written_by_the_stop_while_a_step_is_stuck() -> Tried {
    let files = Arc::new(Memory::new(|| 1.8e12));
    files.make_folders(Path::new("/data/plugins/tells"))?;
    files.write(Path::new("/data/plugins/tells/plugin.yaml"), b"title: Tells\ncommand: [python, tells.py]\nreads: []\n")?;
    let held = Arc::new(AtomicBool::new(false));
    let (holds, writes) = (held.clone(), Arc::new(Mutex::new(Vec::new())));
    let written = writes.clone();
    let hook: Hook = Box::new(move |what, path| {
        let own = path.ends_with("settings/plugins/tells.yaml");
        if own && holds.load(Ordering::SeqCst) {
            return Err(io::ErrorKind::PermissionDenied.into());
        }
        // The host's own thread may go on with the file until its step is stuck. Nobody else may touch it
        let by = std::thread::current().name().unwrap_or("another thread").to_owned();
        if own && what != "about" && by != "leafpeek host" {
            locked(&written).push(format!("{what} on {by}"));
        }
        Ok(())
    });
    let (mut options, heard, go) = options(Arc::new(Hooked { files: files.clone(), hook }));
    options.shelf.may_not_read = Arc::new(|_, _| false);
    let host = Host::new(options).map_err(|why| format!("{why:?}"))?;
    host.start()?;
    let running = Running { host, files, heard, go };
    running.next("state")?;
    held.store(true, Ordering::SeqCst);
    running.host.send(&turn(true))?;
    running.host.send(&Json::parse(r#"{"type": "setting", "owner": "tells", "name": "started", "value": false}"#)?)?;
    running.host.send(&turn(true))?;
    running.next("state")?;
    running.clicks("wait")?; // on a busy computer the plugin was turned off for a moment, and is only now started again
    held.store(false, Ordering::SeqCst);
    locked(&writes).clear();
    running.stops_while_stuck()?;
    assert_eq!(*locked(&writes), Vec::<String>::new());
    Ok(())
}

/// Python's `test_the_sizes_come_from_core_yaml_on_the_player_s_computer_and_from_the_arguments_elsewhere`, for the core's log and the plugins'.
#[test]
fn the_logs_sizes_come_from_the_settings_here_and_from_the_program_elsewhere() -> Tried {
    let set = "log_file_kb: 10\nlog_files_kept: 1\n";
    for (local, set, given, wanted) in [(true, set, None, (10, 1)), (true, "", None, (1024, 3)), (false, set, None, (1024, 3)), (false, set, Some((20, 0)), (20, 0))] {
        let files = Arc::new(Memory::new(|| 1.8e12));
        files.make_folders(Path::new("/data/plugins/tells"))?;
        files.write(Path::new("/data/plugins/tells/plugin.yaml"), b"title: Tells\ncommand: [python, tells.py]\nreads: []\n")?;
        files.make_folders(Path::new("/data/host/settings"))?;
        files.write(Path::new("/data/host/settings/core.yaml"), set.as_bytes())?;
        let (mut options, _heard, _go) = options(files);
        (options.local, options.log_file_kb, options.log_files_kept) = (local, given.map(|(size, _)| size), given.map(|(_, kept)| kept));
        let sizes = Arc::new(Mutex::new(Vec::new()));
        let (plugins, core) = (sizes.clone(), Arc::new(Opened { logs: options.logs.clone(), sizes: sizes.clone() }));
        options.plugin_log = Box::new(move |_, sizes| {
            locked(&plugins).push(sizes);
            None
        });
        options.logs = core;
        let host = Host::new(options).map_err(|why| format!("{why:?}"))?;
        host.start()?;
        host.stop();
        assert_eq!((host.log_sizes(), locked(&sizes).as_slice()), (wanted, [wanted; 2].as_slice()));
    }
    Ok(())
}

/// Notes the sizes with which the core's log is opened.
struct Opened {
    logs: Arc<dyn Logs>,
    sizes: Arc<Mutex<Vec<(i64, i64)>>>,
}

impl Logs for Opened {
    fn started_line(&self, short: bool) -> String {
        self.logs.started_line(short)
    }

    fn shown(&self, path: &Path) -> String {
        self.logs.shown(path)
    }

    fn open(&self, path: &Path, sizes: (i64, i64), hide: Option<Hide>, first: &[String]) {
        locked(&self.sizes).push(sizes);
        self.logs.open(path, sizes, hide, first);
    }

    fn close(&self) {
        self.logs.close();
    }

    fn tell_operator(&self, lines: &[String]) {
        self.logs.tell_operator(lines);
    }
}

/// Python's `test_a_web_folder_that_cannot_be_opened_does_not_stop_the_views`.
#[test]
fn a_web_folder_that_cannot_be_opened_does_not_stop_the_views_and_is_told_once() -> Tried {
    let files = Arc::new(Memory::new(|| 1.8e12));
    for name in ["charts", "maps"] {
        let folder = Path::new("/data/plugins").join(name);
        files.make_folders(&folder.join("web"))?;
        files.write(&folder.join("plugin.yaml"), b"title: Pages\ncommand: [python, main.py]\n")?;
        files.write(&folder.join("web/index.html"), b"hello")?;
    }
    let hook: Hook = Box::new(|_, path| if path.starts_with("/data/plugins/charts/web") { Err(io::ErrorKind::PermissionDenied.into()) } else { Ok(()) });
    let (options, _heard, _go) = options(Arc::new(Hooked { files: files.clone(), hook }));
    let host = Host::new(options).map_err(|why| format!("{why:?}"))?;
    host.start()?;
    for _ in 0..3 {
        let view = host.view();
        let pages = |plugin: &Json| Some((plugin.get("name")?.text()?.to_owned(), plugin.get("own_page")?.truth()?));
        let found: Vec<_> = view.get("plugins").and_then(Json::list).unwrap_or_default().iter().filter_map(pages).collect();
        assert_eq!(found, [("charts".to_owned(), false), ("maps".to_owned(), true)]);
    }
    host.stop();
    let log = String::from_utf8(files.read(Path::new("/data/host/logs/core.log"))?)?;
    let told: Vec<_> = log.lines().filter(|line| line.contains(" WARNING ")).collect();
    let [told] = told.as_slice() else { return Err(format!("{told:?}").into()) };
    assert!(told.contains("the plugin charts") && told.contains("PermissionError: ") && told.contains("index.html"), "{told}");
    Ok(())
}

/// The host is not started, so nothing but the view itself can take the notice away: a step throws old ones out first.
#[test]
fn a_notice_ends_after_exactly_ten_seconds() -> Tried {
    let files = Arc::new(Memory::new(|| 1.8e12));
    files.make_folders(Path::new("/data/plugins/tells"))?;
    let setting = r#"{"title": "Tells", "command": ["python", "tells.py"], "settings": {"kind": {"type": "text", "default": "x", "choices": ["x"], "description": "Which"}}}"#;
    files.write(Path::new("/data/plugins/tells/plugin.yaml"), setting.as_bytes())?;
    let (mut options, _heard, _go) = options(files);
    let time = Arc::new(Mutex::new(1000.0));
    let ticks = time.clone();
    options.clock = Arc::new(move || *locked(&ticks));
    let host = Host::new(options).map_err(|why| format!("{why:?}"))?;
    for (now, shown) in [(1000.0, 1), (1009.875, 1), (1010.0, 0)] {
        *locked(&time) = now;
        let view = host.view();
        let notices = view.get("notices").and_then(Json::list).ok_or("no notices")?;
        assert_eq!(notices.len(), shown, "at {now}: {notices:?}");
    }
    Ok(())
}

struct NoIcons;

impl Icons for NoIcons {
    fn turn(&self, _: bool) {}
    fn want(&self, _: &[i64]) {}
    fn versions(&self, _: &BTreeSet<i64>) -> Option<Vec<(i64, String)>> {
        None
    }
    fn png(&self, _: i64, _: &str) -> Option<Arc<[u8]>> {
        None
    }
    fn close(&self) {}
}

/// Python's `test_what_needs_threads_or_waits_is_refused`.
#[test]
fn a_host_without_threads_refuses_what_would_start_one() -> Tried {
    let files = Arc::new(Memory::new(|| 1.8e12));
    for name in ["icons", "collector", "development"] {
        let (mut options, _heard, _go) = options(files.clone());
        match name {
            "icons" => options.icons = Some(Arc::new(NoIcons)),
            "collector" => options.collector = Some(Arc::new(collector().0)),
            _ => options.development = Some(PathBuf::from("/data/development")),
        }
        let refused = Driven::new(options, Box::new(|_| Err("no engine is asked for".to_owned())));
        assert!(matches!(&refused, Err(Refused::Wrong(why)) if why.contains(name)), "{name}");
    }
    assert!(!files.exists(Path::new("/data/host")), "nothing was made");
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
    fn readings(&self, _: &str, _: Sort, _: &[String], _: &[(String, Json)]) -> Readings {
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
    collector_with(Box::new(|_, _| Ok(())))
}

fn collector_with(hook: Hook) -> Collects {
    collector_as(Alone::Assumed, hook)
}

fn collector_as(alone: Alone, hook: Hook) -> Collects {
    collector_of(Sort::Exact, alone, hook)
}

fn collector_of(pictures: Sort, alone: Alone, hook: Hook) -> Collects {
    let files = Arc::new(Memory::new(|| 0.0));
    let clips = Arc::new(Recorder { files: files.clone(), told: Mutex::default() });
    let local = Arc::new(|| Local { written: "2026-12-08T14:03:12-05:00".to_owned(), stamp: "20261208-140312".to_owned() });
    let tools = Tools {
        clips: clips.clone(),
        files: Arc::new(Hooked { files: files.clone(), hook }),
        log: Arc::new(Quiet),
        clock: clock(),
        local,
        pause: Arc::new(|_| ()),
        pictures,
        alone,
    };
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

/// The plugins hold the collector, and it asks them for its reports. When both held each other, neither ever went.
#[test]
fn the_plugins_go_with_the_host_and_its_collector() -> Tried {
    let (collector, ..) = collector();
    let Running { host, heard, .. } = {
        let running = started_with(Some(Arc::new(collector)))?;
        running.next("state")?;
        running
    };
    host.stop();
    drop(host);
    // The plugins, and what starts them, hold the other end
    loop {
        match heard.recv_timeout(LONGEST) {
            Ok(_) => {}
            Err(RecvTimeoutError::Disconnected) => return Ok(()),
            Err(RecvTimeoutError::Timeout) => return Err("something still holds the plugins".into()),
        }
    }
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

/// A saved picture for each of these tasks, in `/data/tasks`.
fn saved(collector: &TaskCollector, clips: &Recorder, answers: (&Sender<Json>, &Receiver<Json>), amount: i64) -> Tried {
    for _ in 0..amount {
        ask(collector, capture(amount), answers.0);
        let told = std::mem::take(&mut *locked(&clips.told));
        told.iter().for_each(|told| told("saved", "a picture"));
        assert_eq!(status(answers.1)?.0, "saved");
    }
    Ok(())
}

fn discard(name: &str) -> Object {
    Object::new().with("type", "collect").with("kind", "discard").with("task", "shops").with("name", name).with("amount", 2)
}

/// Python's `test_a_second_discard_while_one_runs_is_refused`, `test_a_capture_of_a_task_being_discarded_is_refused` and
/// `test_a_slow_move_does_not_hold_the_lock`: the move is held until the test lets it go.
#[test]
fn while_a_discard_moves_its_result_only_other_tasks_go_on() -> Tried {
    let ((begun, begins), (go, waits)) = (channel(), channel::<()>());
    let waits = Mutex::new(waits);
    let hook: Hook = Box::new(move |what, path| {
        if what == "replace" && path.ends_with("shops-2") {
            _ = begun.send(());
            // Not let go in time, the discard fails, and with it the test
            locked(&waits).recv_timeout(LONGEST).map_err(|_| io::ErrorKind::TimedOut)?;
        }
        Ok(())
    });
    let (collector, clips, files) = collector_with(hook);
    let (tell, answers) = channel();
    saved(&collector, &clips, (&tell, &answers), 2)?;
    ask(&collector, discard("shops-2"), &tell);
    begins.recv_timeout(LONGEST)?; // it is being moved
    let last = |files: &Memory| -> Result<Json, Box<dyn std::error::Error>> {
        Ok(Json::parse(String::from_utf8(files.read(Path::new("/data/tasks/events.jsonl"))?)?.lines().last().ok_or("no line")?)?)
    };
    let is = |line: &Json, event: &str, status: &str| {
        let text = |name: &str| line.get(name).and_then(Json::text).unwrap_or_default().to_owned();
        assert_eq!((text("event"), text("task"), text("status")), (event.to_owned(), "shops".to_owned(), status.to_owned()));
    };
    ask(&collector, discard("shops-2"), &tell);
    assert_eq!(status(&answers)?, ("refused".to_owned(), "a discard is still being done".to_owned()));
    is(&last(&files)?, "discard", "refused");
    ask(&collector, capture(2), &tell);
    assert_eq!(status(&answers)?, ("refused".to_owned(), "a discard of shops is being done; try again when it ends".to_owned()));
    is(&last(&files)?, "result", "refused");
    assert!(!files.exists(Path::new("/data/tasks/shops/shops-3")));
    assert_eq!(files.read(Path::new("/data/tasks/shops/.last"))?, if cfg!(windows) { &b"2\r\n"[..] } else { b"2\n" });
    ask(&collector, Object::new().with("type", "collect").with("kind", "capture").with("task", "other").with("amount", 1), &tell);
    std::mem::take(&mut *locked(&clips.told)).iter().for_each(|told| told("saved", "a picture"));
    assert_eq!(status(&answers)?.0, "saved", "another task is not held up");
    go.send(())?;
    assert_eq!(status(&answers)?, ("discarded".to_owned(), "discarded shops-2: 1 of 2 now".to_owned()));
    ask(&collector, capture(2), &tell);
    std::mem::take(&mut *locked(&clips.told)).iter().for_each(|told| told("saved", "a picture"));
    assert_eq!(status(&answers)?.0, "saved");
    Ok(())
}

/// Python catches every error there. Else each later picture of the task would be refused until LeafPeek is started again.
#[test]
#[allow(clippy::panic, reason = "the test is about a panic")]
fn a_discard_that_breaks_down_is_answered_and_its_task_goes_on() -> Tried {
    let broken = OnceLock::new();
    let hook: Hook = Box::new(move |what, path| {
        if what == "replace" && path.ends_with("shops-1") && broken.set(()).is_ok() {
            panic!("the move broke off");
        }
        Ok(())
    });
    let (collector, clips, files) = collector_with(hook);
    let (tell, answers) = channel();
    saved(&collector, &clips, (&tell, &answers), 1)?;
    ask(&collector, discard("shops-1"), &tell);
    assert_eq!(status(&answers)?, ("failed".to_owned(), "shops-1 could not be moved: an error in LeafPeek".to_owned()));
    let events = String::from_utf8(files.read(Path::new("/data/tasks/events.jsonl"))?)?;
    assert!(events.lines().last().is_some_and(|line| line.contains(r#""event": "discard""#) && line.contains(r#""status": "failed""#)), "{events}");
    collector.join(LONGEST.as_secs_f64());
    ask(&collector, capture(2), &tell);
    std::mem::take(&mut *locked(&clips.told)).iter().for_each(|told| told("saved", "a picture"));
    assert_eq!(status(&answers)?.0, "saved");
    ask(&collector, discard("shops-2"), &tell);
    assert_eq!(status(&answers)?.0, "discarded");
    Ok(())
}

struct Breaks;

impl Kept for Breaks {
    fn write(&self, _: &Path, _: &str) -> Result<(), String> {
        Ok(())
    }
    #[allow(clippy::panic, reason = "the test is about a panic")]
    fn readings(&self, _: &str, _: Sort, _: &[String], _: &[(String, Json)]) -> Readings {
        panic!("the readings broke off")
    }
}

impl Pictures for Breaks {
    fn kept(&self) -> Option<Box<dyn Kept>> {
        Some(Box::new(Breaks))
    }
    fn newest_age(&self) -> Option<f64> {
        Some(0.1)
    }
}

#[test]
fn a_report_that_breaks_down_is_answered_and_leaves_no_folder() -> Tried {
    let (collector, _, files) = collector();
    collector.read_from(Arc::new(Breaks));
    let (tell, answers) = channel();
    ask(&collector, Object::new().with("type", "collect").with("kind", "report").with("about", "unread").with("readers", Vec::<Json>::new()), &tell);
    // Where it broke, and not a word of its own, which could hold what was read
    let (how, why) = status(&answers)?;
    assert!(how == "failed" && why.starts_with("report-unread-20261208-140312 could not be saved: it broke at host/tests/threads.rs:"), "{why}");
    assert!(files.list(Path::new("/data/reports"))?.is_empty());
    Ok(())
}

/// Holds the thread that writes this line until the test lets it go on, as a disk that stands still.
struct HeldUp {
    logs: Arc<dyn CoreLog>,
    line: &'static str,
    met: Sender<()>,
    go: Mutex<Receiver<()>>,
}

impl CoreLog for HeldUp {
    fn take(&self, line: Line) {
        if line.text.contains(self.line) {
            _ = self.met.send(());
            _ = locked(&self.go).recv_timeout(LONGEST);
        }
        self.logs.take(line);
    }
}

/// An engine with a picture of this size.
struct Sees(Nothing);

impl Reads for Sees {
    fn now(&self) -> Shown {
        let looked = engine::view::Looked { picture: Some((1366, 768)), ..Default::default() };
        Shown { looked: Arc::new(looked), ..Shown::default() }
    }
    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        self.0.subscribe(kinds)
    }
    fn need(&self, _: Option<BTreeSet<String>>) {}
    fn set_rate(&self, _: i64) {}
    fn start(&self) -> Result<(), String> {
        Ok(())
    }
    fn stop(&self) {}
}

/// The overlay asks for the view before each drawing, so it would stand still with the log.
#[test]
fn the_view_does_not_wait_while_the_log_is_told_of_a_new_size() -> Tried {
    let files = Arc::new(Memory::new(|| 1.8e12));
    files.make_folders(Path::new("/data/plugins"))?;
    let (mut options, _heard, _go) = options(files);
    let ((met, meets), (goes, go)) = (channel(), channel());
    options.log = Arc::new(HeldUp { logs: options.log.clone(), line: "the game's picture is 1366×768", met, go: Mutex::new(go) });
    options.engine = Box::new(|_| Ok(Arc::new(Sees(Nothing(Subscriptions::new(engine::Log::default()))))));
    let host = Host::new(options).map_err(|why| format!("{why:?}"))?;
    let steps = host.clone();
    let stepping = std::thread::spawn(move || steps.one_step());
    meets.recv_timeout(LONGEST).map_err(|_| "the size is not logged")?;
    let (views, (tell, told)) = (host.clone(), channel());
    std::thread::spawn(move || tell.send(views.view().get("scale").is_some()));
    let seen = told.recv_timeout(LONGEST / 3);
    goes.send(())?;
    stepping.join().map_err(|_| "the step broke")?;
    assert_eq!(seen, Ok(true), "the view waits for the log");
    Ok(())
}

/// A page that sends without a pause. Whatever was taken is handled, and it neither keeps the end waiting nor loses a setting that it was told was taken.
#[test]
fn once_leafpeek_ends_nothing_more_is_taken_and_what_was_taken_is_done() -> Tried {
    let running = started()?;
    running.next("hello")?;
    let (sends, (first, begun)) = (running.host.clone(), channel());
    let page = std::thread::spawn(move || {
        let until = Instant::now() + LONGEST;
        for number in 0_u64.. {
            let on = number % 2 == 0;
            if let Err(why) = sends.send(&turn(on)) {
                return Ok((why, !on)); // what was taken last
            }
            _ = first.send(());
            if Instant::now() > until {
                break;
            }
        }
        Err("it is never refused")
    });
    begun.recv_timeout(LONGEST)?;
    running.host.stop();
    let (why, last) = page.join().map_err(|_| "the page broke")??;
    assert_eq!(why, "LeafPeek is shutting down.");
    let written = String::from_utf8(running.files.read(Path::new("/data/host/settings/plugins/tells.yaml"))?)?;
    assert!(written.contains(&format!("started: {last}")), "{last}: {written}");
    let log = running.log()?;
    assert!(!log.contains("still busy") && log.trim_end().ends_with("LeafPeek shut down"), "{log}");
    assert!(running.host.begin().is_err());
    Ok(())
}

/// The next message: `tasks <count> <newest>`, or `<kind> <status>`.
fn heard(answers: &Receiver<Json>) -> Result<String, Box<dyn std::error::Error>> {
    let message = answers.recv_timeout(LONGEST)?;
    let text = |json: &Json, name: &str| json.get(name).and_then(Json::text).unwrap_or_default().to_owned();
    let Some([listed]) = message.get("tasks").and_then(Json::list) else { return Ok(format!("{} {}", text(&message, "kind"), text(&message, "status"))) };
    let count = listed.get("count").and_then(Json::whole).ok_or("no count")?;
    Ok(format!("tasks {count} {}", listed.get("newest").map(|newest| text(newest, "name")).unwrap_or_default()))
}

const SHOPS: &str = "title: A shop\nwork: leafpeek.work/a\nkind: capture\namount: 2\ninstructions: Open one.\n";

fn telling(hook: Hook) -> Result<Collects, Box<dyn std::error::Error>> {
    let (collector, clips, files) = collector_as(Alone::MadeSure, hook);
    files.make_folders(Path::new("/repository/tasks"))?;
    files.write(Path::new("/repository/tasks/shops.yaml"), SHOPS.as_bytes())?;
    collector.tell_of("/repository/tasks".into());
    Ok((collector, clips, files))
}

fn tasks() -> Object {
    Object::new().with("type", "collect").with("kind", "tasks")
}

#[test]
fn the_tasks_are_told_when_the_plugin_asks_and_after_each_answer() -> Tried {
    let (collector, clips, files) = telling(Box::new(|_, _| Ok(())))?;
    let (tell, answers) = channel();
    let tells = |status: &str| std::mem::take(&mut *locked(&clips.told)).iter().for_each(|told| told(status, "a picture"));
    let next = || -> Result<[String; 2], Box<dyn std::error::Error>> { Ok([heard(&answers)?, heard(&answers)?]) };
    ask(&collector, Object::new().with("type", "collect").with("kind", "stop").with("task", ""), &tell);
    assert_eq!(heard(&answers)?, "stop refused");
    ask(&collector, tasks(), &tell);
    assert_eq!(heard(&answers)?, "tasks 0 ", "one at the plugin's start");
    ask(&collector, capture(2), &tell);
    assert!(answers.try_recv().is_err(), "nothing was answered yet");
    tells("saved");
    assert_eq!(next()?, ["capture saved", "tasks 1 shops-1"]);
    ask(&collector, capture(2), &tell);
    tells("failed"); // what was written stays, and counts when it holds a picture
    assert_eq!(next()?, ["capture failed", "tasks 2 shops-2"]);
    ask(&collector, discard("shops-2"), &tell);
    assert_eq!(next()?, ["discard discarded", "tasks 1 shops-1"]);
    ask(&collector, discard("shops-7"), &tell);
    assert_eq!(next()?, ["discard refused", "tasks 1 shops-1"]);
    files.make_folders(Path::new("/data/tasks/shops/shops-8"))?; // the disk has it already, though no answer told of it
    ask(&collector, capture(2), &tell);
    tells("saved");
    assert_eq!(next()?, ["capture saved", "tasks 2 shops-9"]);
    collector.join(LONGEST.as_secs_f64());
    assert!(answers.try_recv().is_err(), "one message for each answer");
    Ok(())
}

#[test]
fn a_message_that_was_begun_before_a_result_is_never_the_last() -> Tried {
    // The first look at the task files is held until the test lets it go
    let ((begun, begins), (go, waits)) = (channel(), channel::<()>());
    let (waits, first) = (Mutex::new(waits), OnceLock::new());
    let hook: Hook = Box::new(move |what, path| {
        if what == "list" && path.ends_with("repository/tasks") && first.set(()).is_ok() {
            _ = begun.send(());
            locked(&waits).recv_timeout(LONGEST).map_err(|_| io::ErrorKind::TimedOut)?;
        }
        Ok(())
    });
    let (collector, clips, _files) = telling(hook)?;
    let (tell, answers) = channel();
    ask(&collector, tasks(), &tell);
    begins.recv_timeout(LONGEST)?;
    for _ in 0..2 {
        ask(&collector, capture(2), &tell);
        std::mem::take(&mut *locked(&clips.told)).iter().for_each(|told| told("saved", "a picture"));
        assert_eq!(heard(&answers)?, "capture saved", "a slow disk holds no answer up");
    }
    go.send(())?;
    let last = [heard(&answers)?, heard(&answers)?, heard(&answers)?];
    assert_eq!(last[1..], ["tasks 2 shops-2", "tasks 2 shops-2"], "{last:?}");
    Ok(())
}

#[test]
fn every_answer_repeats_the_number_of_its_request() -> Tried {
    let (collector, clips, _files) = telling(Box::new(|_, _| Ok(())))?;
    let ((begun, _begins), (go, waits)) = (channel(), channel());
    collector.read_from(Arc::new(Keeps { begun, go: Arc::new(Mutex::new(waits)) }));
    let (tell, answers) = channel::<Json>();
    let report = Object::new().with("type", "collect").with("kind", "report").with("about", "unread").with("readers", Vec::<Json>::new());
    let record = capture(2).with("kind", "record").with("seconds", 5);
    let next = |number: i64| -> Tried {
        let answer = answers.recv_timeout(LONGEST)?;
        assert_eq!(answer.get("number").and_then(Json::whole), Some(number), "{answer:?}");
        assert_eq!(answers.recv_timeout(LONGEST)?.get("number"), None, "the message `tasks` answers no request alone");
        Ok(())
    };
    go.send(())?;
    ask(&collector, report.with("number", 11), &tell);
    next(11)?;
    // Two are under way at once, and the second is told of first
    ask(&collector, capture(2).with("number", 12), &tell);
    ask(&collector, record.with("number", 13), &tell);
    let told = std::mem::take(&mut *locked(&clips.told));
    let [first, second] = told.as_slice() else { return Err("two were asked for".into()) };
    second("started", "it began");
    next(13)?;
    second("saved", "a recording");
    next(13)?;
    first("failed", "no picture");
    next(12)?;
    ask(&collector, discard("shops-2").with("number", 14), &tell);
    next(14)?;
    ask(&collector, Object::new().with("type", "collect").with("kind", "dance").with("number", 15), &tell);
    next(15)?;
    ask(&collector, Object::new().with("type", "collect").with("kind", "stop").with("number", 16), &tell);
    assert_eq!(answers.recv_timeout(LONGEST)?.get("number").and_then(Json::whole), Some(16));
    Ok(())
}

/// The next message `tasks`: whether anything can be collected, and why not.
fn collects(answers: &Receiver<Json>) -> Result<(bool, String), Box<dyn std::error::Error>> {
    let message = answers.recv_timeout(LONGEST)?;
    let yes = message.get("collects").and_then(Json::truth).ok_or("it is no message `tasks`")?;
    Ok((yes, message.get("why").and_then(Json::text).unwrap_or_default().to_owned()))
}

/// Every file below the folder, with what is in it.
fn contents(files: &Memory, folder: &Path) -> io::Result<Vec<(PathBuf, Vec<u8>)>> {
    let mut found = Vec::new();
    for path in files.list(folder)? {
        if files.is_folder(&path) { found.extend(contents(files, &path)?) } else { found.push((path.clone(), files.read(&path)?)) }
    }
    Ok(found)
}

/// Each request that would write something is refused with this sentence, and a result that is there stays as it is.
fn refuses_all(collector: &TaskCollector, clips: &Recorder, files: &Memory, why: &str) -> Tried {
    let (tell, answers) = channel::<Json>();
    let result = Path::new("/data/tasks/shops/shops-1");
    files.make_folders(result)?;
    files.write(&result.join("recording.jsonl"), recording("task shops").as_bytes())?;
    let before = contents(files, Path::new("/data/tasks"))?;
    let report = Object::new().with("type", "collect").with("kind", "report").with("about", "unread").with("readers", Vec::<Json>::new());
    for asked in [capture(2), capture(2).with("kind", "record").with("seconds", 5), discard("shops-1"), report] {
        ask(collector, asked, &tell);
        assert_eq!(status(&answers)?, ("refused".to_owned(), why.to_owned()));
        assert_eq!(collects(&answers)?, (false, why.to_owned()));
    }
    ask(collector, Object::new().with("type", "collect").with("kind", "stop").with("task", ""), &tell);
    assert_eq!(status(&answers)?.1, "nothing is being recorded");
    assert!(locked(&clips.told).is_empty() && !files.exists(Path::new("/data/reports")));
    assert_eq!(contents(files, Path::new("/data/tasks"))?, before);
    Ok(())
}

#[test]
fn while_another_collects_into_the_folder_nothing_is_written_and_once_it_ended_this_one_can() -> Tried {
    let (collector, clips, files) = telling(Box::new(|_, _| Ok(())))?;
    let (tell, answers) = channel();
    files.make_folders(Path::new("/data/tasks"))?;
    let lock = Path::new("/data/tasks/collecting.lock");
    files.write(lock, b"")?; // in memory a file that is there is held
    ask(&collector, tasks(), &tell);
    let why = "Another LeafPeek collects into this folder. This one can once that one has ended: then turn this plugin off and on again.".to_owned();
    assert_eq!(collects(&answers)?, (false, why.clone()));
    refuses_all(&collector, &clips, &files, &why)?;
    files.remove(lock)?;
    refuses_all(&collector, &clips, &files, &why)?; // the plugin has not started again
    ask(&collector, tasks(), &tell);
    assert_eq!(collects(&answers)?, (true, String::new()));
    ask(&collector, capture(2), &tell);
    std::mem::take(&mut *locked(&clips.told)).iter().for_each(|told| told("saved", "a picture"));
    assert_eq!(heard(&answers)?, "capture saved");
    assert_eq!(heard(&answers)?, "tasks 2 shops-2");
    ask(&collector, tasks(), &tell);
    assert_eq!(collects(&answers)?, (true, String::new()), "it still holds the folder itself");
    Ok(())
}

#[test]
fn on_a_disk_without_locks_nothing_is_collected() -> Tried {
    for (error, why) in [
        (io::ErrorKind::Unsupported, "The disk with the data folder knows no locks, so LeafPeek cannot tell whether another one collects there too, and collects nothing."),
        (io::ErrorKind::PermissionDenied, "LeafPeek could not make sure that it alone collects here: "),
    ] {
        let hook: Hook = Box::new(move |_, path| if path.ends_with("collecting.lock") { Err(error.into()) } else { Ok(()) });
        let (collector, clips, files) = telling(hook)?;
        files.make_folders(Path::new("/data/tasks"))?;
        let (tell, answers) = channel();
        ask(&collector, tasks(), &tell);
        let (yes, said) = collects(&answers)?;
        assert!(!yes && said.starts_with(why), "{said}");
        refuses_all(&collector, &clips, &files, &said)?;
    }
    Ok(())
}

/// The one that holds the folder need not tell of the tasks: the lock is for every collector that a program has.
#[test]
fn a_collector_that_tells_of_no_tasks_looks_for_others_too() -> Tried {
    let (collector, clips, files) = collector_as(Alone::MadeSure, Box::new(|_, _| Ok(())));
    let (tell, answers) = channel();
    files.make_folders(Path::new("/data/tasks"))?;
    files.write(Path::new("/data/tasks/collecting.lock"), b"")?;
    ask(&collector, capture(2), &tell);
    let (how, why) = status(&answers)?;
    assert!(how == "refused" && why.starts_with("Another LeafPeek collects into this folder."), "{why}");
    assert!(locked(&clips.told).is_empty());
    Ok(())
}

#[test]
fn a_result_that_was_begun_while_the_folder_was_listed_is_looked_at_again_once_it_is_saved() -> Tried {
    // The first look into the results' folder is held until the test lets it go
    let ((begun, begins), (go, waits)) = (channel(), channel::<()>());
    let (waits, first) = (Mutex::new(waits), OnceLock::new());
    let hook: Hook = Box::new(move |what, path| {
        if what == "list" && path.ends_with("data/tasks/shops") && first.set(()).is_ok() {
            _ = begun.send(());
            locked(&waits).recv_timeout(LONGEST).map_err(|_| io::ErrorKind::TimedOut)?;
        }
        Ok(())
    });
    let (collector, clips, files) = telling(hook)?;
    let (tell, answers) = channel();
    ask(&collector, tasks(), &tell);
    begins.recv_timeout(LONGEST)?;
    ask(&collector, capture(2), &tell);
    let (entries, whole) = (Path::new("/data/tasks/shops/shops-1/recording.jsonl"), recording("task shops"));
    files.write(entries, whole.lines().next().map(|header| format!("{header}\n")).unwrap_or_default().as_bytes())?; // its picture is not written yet
    go.send(())?;
    assert_eq!(heard(&answers)?, "tasks 0 shops-1");
    files.write(entries, whole.as_bytes())?;
    std::mem::take(&mut *locked(&clips.told)).iter().for_each(|told| told("saved", "a picture"));
    assert_eq!([heard(&answers)?, heard(&answers)?], ["capture saved", "tasks 1 shops-1"]);
    Ok(())
}

#[test]
fn a_task_is_complete_only_with_the_pictures_that_it_needs() -> Tried {
    for (needed, lines) in [("exact", 1), ("browser", 0), ("any", 1)] {
        let (collector, clips, files) = collector();
        let (tell, answers) = channel::<Json>();
        ask(&collector, capture(1).with("pictures", needed), &tell);
        std::mem::take(&mut *locked(&clips.told)).iter().for_each(|told| told("saved", "a picture"));
        assert_eq!(status(&answers)?.0, "saved");
        let events = String::from_utf8(files.read(Path::new("/data/tasks/events.jsonl"))?)?;
        assert_eq!(events.lines().filter(|line| line.contains(r#""event": "complete""#)).count(), lines, "{needed}: {events}");
        assert!(events.contains(&format!(r#""count": {lines}, "amount": 1, "pictures": "exact""#)), "{events}");
    }
    let (collector, _, _) = collector();
    let (tell, answers) = channel::<Json>();
    ask(&collector, capture(1).with("pictures", "chrome"), &tell);
    assert_eq!(status(&answers)?, ("refused".to_owned(), "pictures must be exact, browser or any".to_owned()));
    Ok(())
}

/// A picture that is written at once, and whose readings hold what they are told of it.
struct AtOnce(Arc<Memory>);

impl Kept for AtOnce {
    fn write(&self, folder: &Path, notes: &str) -> Result<(), String> {
        self.0.write(&folder.join("recording.jsonl"), recording(notes).as_bytes()).map_err(|error| error.to_string())
    }
    fn readings(&self, _: &str, pictures: Sort, _: &[String], _: &[(String, Json)]) -> Readings {
        Readings { text: format!("{{\"pictures\": \"{}\"}}\n", pictures.word()), counted: (1, 0) }
    }
}

impl Pictures for AtOnce {
    fn kept(&self) -> Option<Box<dyn Kept>> {
        Some(Box::new(Self(self.0.clone())))
    }
    fn newest_age(&self) -> Option<f64> {
        Some(0.1)
    }
}

#[test]
fn what_a_browsers_collector_saves_says_so_everywhere_and_counts_only_where_such_pictures_are_needed() -> Tried {
    let notes = |files: &Memory, folder: &str| -> Result<String, Box<dyn std::error::Error>> {
        let text = String::from_utf8(files.read(&Path::new("/data").join(folder).join("recording.jsonl"))?)?;
        let header = Json::parse(text.lines().next().unwrap_or_default())?;
        Ok(header.get("notes").and_then(Json::text).unwrap_or_default().to_owned())
    };
    for (needed, count) in [("exact", 0), ("browser", 1), ("any", 1)] {
        let (collector, clips, files) = collector_of(Sort::Browser, Alone::Assumed, Box::new(|_, _| Ok(())));
        collector.read_from(Arc::new(AtOnce(files.clone())));
        let (tell, answers) = channel::<Json>();
        ask(&collector, capture(1).with("pictures", needed), &tell);
        std::mem::take(&mut *locked(&clips.told)).iter().for_each(|told| told("saved", "a picture"));
        assert_eq!(status(&answers)?.0, "saved");
        ask(&collector, Object::new().with("type", "collect").with("kind", "report").with("about", "unread").with("readers", Vec::<Json>::new()), &tell);
        assert_eq!(status(&answers)?.0, "saved");
        assert_eq!(notes(&files, "tasks/shops/shops-1")?, "task shops, pictures browser");
        assert_eq!(notes(&files, "reports/report-unread-20261208-140312")?, "report unread, pictures browser");
        assert_eq!(files.read(Path::new("/data/reports/report-unread-20261208-140312/readings.json"))?, files::as_text("{\"pictures\": \"browser\"}\n"));
        let events = String::from_utf8(files.read(Path::new("/data/tasks/events.jsonl"))?)?;
        let lines = events.lines().map(Json::parse).collect::<Result<Vec<_>, _>>()?;
        let of = |event: &str| lines.iter().filter(|line| line.get("event").and_then(Json::text) == Some(event)).collect::<Vec<_>>();
        for event in ["result", "report"] {
            assert_eq!(of(event).iter().map(|line| line.get("pictures").and_then(Json::text)).collect::<Vec<_>>(), [Some("browser")], "{needed}, {event}");
        }
        assert_eq!(of("result").first().and_then(|line| line.get("count")).and_then(Json::whole), Some(count), "{needed}");
        assert_eq!(of("complete").len() as i64, count, "{needed}");
    }
    Ok(())
}

#[test]
fn a_task_that_needs_other_pictures_than_before_is_counted_anew() -> Tried {
    let (collector, clips, files) = collector();
    let (tell, answers) = channel::<Json>();
    // The first does not count; once the task file says "exact" it does, before the second is taken. So the second completes nothing
    for (needed, count) in [("browser", 0), ("exact", 2)] {
        ask(&collector, capture(1).with("pictures", needed), &tell);
        std::mem::take(&mut *locked(&clips.told)).iter().for_each(|told| told("saved", "a picture"));
        assert_eq!(status(&answers)?.0, "saved");
        let events = String::from_utf8(files.read(Path::new("/data/tasks/events.jsonl"))?)?;
        assert!(events.contains(&format!(r#""count": {count}, "amount": 1"#)), "{needed}: {events}");
        assert!(!events.contains(r#""event": "complete""#), "{needed}: {events}");
    }
    Ok(())
}
