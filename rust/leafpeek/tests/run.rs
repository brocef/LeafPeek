//! `leafpeek run` from its start to its end, with a made game, a folder of its own, and the plugins as programs. No window opens and nothing of the screen is
//! read.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::io::{self, Read, Write};
use std::net::{Ipv4Addr, TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Condvar, Mutex, OnceLock};
use std::time::Instant;

use common::{Folder, Given, HeldSettings, PATIENCE, TAKEN, as_the_disk, asked, complaints, run, run_on, when};
use files::{About, Disk, Files};
use system::StopRequests;
use types::Json;

fn port_of(line: &str) -> u16 {
    line.trim().strip_prefix("The plugins are at http://127.0.0.1:").unwrap().parse().unwrap()
}

/// Whether the first line tells of these plugins and no others. No test here has Node, so the two that need it turn themselves off right after the start: before the line is made or after it.
fn tells_of(line: &str, on: &[&str], off: &[&str]) -> bool {
    let titles = |part: Option<&str>| part.map_or(Vec::new(), |part| part.split(", ").map(str::to_owned).collect::<Vec<_>>());
    let running = line.strip_prefix("Running with ").and_then(|rest| rest.split_once('.')).unwrap().0;
    let (running, turned_off) =
        (titles(Some(running).filter(|one| *one != "no plugin")), titles(line.split_once("Turned off: ").and_then(|(_, rest)| rest.split_once('.')).map(|(off, _)| off)));
    let is_in = |titles: &[String], title: &str| titles.iter().any(|one| one == title);
    let needs_node = |title: &str| ["Party Quester", "Progression Tracker"].contains(&title);
    on.iter().all(|title| is_in(&running, title) || (needs_node(title) && is_in(&turned_off, title)))
        && off.iter().all(|title| is_in(&turned_off, title))
        && running.len() + turned_off.len() == on.len() + off.len()
}

fn view(port: u16) -> Json {
    Json::parse(&asked(port, "GET /view", "").1).unwrap()
}

#[test]
fn it_runs_its_plugins_shows_them_on_the_page_and_shuts_down_when_the_page_asks() {
    let folder = Folder::new();
    let run = run(&folder.0, &["run", "--port", "0"]);
    let running = run.lines.recv_timeout(PATIENCE).unwrap();
    assert!(tells_of(&running, &["Market Analyzer", "Party Quester", "Progression Tracker"], &["Debugger"]), "{running}");
    assert!(running.ends_with(". Ctrl+C, or Shut down on the page's Controls, stops it.\n"), "{running}");
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    let begun = Instant::now();
    // Each plugin is a program of its own, whose first drawing comes when it has started. Party Quester and the Progression Tracker need Node, and are tried in with_node.rs and old_folder.rs
    loop {
        let view = view(port);
        let on: Vec<&Json> = view.get("plugins").and_then(Json::list).unwrap().iter().filter(|plugin| plugin.get("on").and_then(Json::truth) == Some(true)).collect();
        assert!((1..=3).contains(&on.len()), "{}", view.written());
        if on.len() == 1 && on.iter().all(|plugin| plugin.get("panel").is_some_and(|panel| *panel != Json::Null)) {
            break;
        }
        assert!(begun.elapsed() < PATIENCE, "a plugin draws nothing: {}\n{}", view.written(), run.errors.lock().unwrap());
        std::thread::yield_now();
    }
    assert!(asked(port, "GET /", "").1.contains("<html"));
    assert_eq!(asked(port, "POST /send", r#"{"type": "control", "do": "shut_down"}"#).0, "HTTP/1.0 204 No Content");
    assert_eq!(run.ended.join().unwrap(), 0);
    assert_eq!(complaints(&run.errors), "");
    // Not at once: a plugin that another test starts in the moment when the port opens can hold it too on a Mac, until that plugin ends
    when("the port stays open", || TcpStream::connect((Ipv4Addr::LOCALHOST, port)).is_err().then_some(()));
    let log = std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap();
    assert!(log.contains(" INFO host.own_controls: asked on the web page: shut down\n"), "{log}");
    assert!(folder.0.join("settings/core.yaml").is_file());
}

/// The pace that holds, with this in the settings file, and what the file says of it after another setting was changed.
fn pace(file: Option<&str>) -> (Json, String) {
    let folder = Folder::new();
    let settings = folder.0.join("settings/core.yaml");
    if let Some(file) = file {
        std::fs::create_dir_all(settings.parent().unwrap()).unwrap();
        std::fs::write(&settings, file).unwrap();
    }
    let run = run(&folder.0, &["run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    let pace = view(port).get("settings").and_then(|core| core.get("pictures_per_second")).cloned().unwrap();
    assert_eq!(asked(port, "POST /send", r#"{"type": "setting", "owner": "core", "name": "screenshots_kept", "value": 777}"#).0, "HTTP/1.0 204 No Content");
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let text = std::fs::read_to_string(&settings).unwrap();
    assert!(text.contains("screenshots_kept: 777"), "{text}");
    (pace, text.lines().find(|line| line.starts_with("pictures_per_second")).unwrap().to_owned())
}

/// 0.3 wrote `auto` until the player chose, so nobody stays at its 4 without having chosen it.
#[test]
fn it_reads_10_pictures_a_second_until_the_player_chooses() {
    let old = include_str!("../../books/old-settings/0.3.0/core.yaml");
    assert_eq!(pace(None), (10.into(), "pictures_per_second: auto".to_owned()));
    assert_eq!(pace(Some(old)), (10.into(), "pictures_per_second: auto".to_owned()));
    for chosen in [4, -1, 20] {
        let line = format!("pictures_per_second: {chosen}");
        assert_eq!(pace(Some(&old.replace("pictures_per_second: auto", &line))), (chosen.into(), line));
    }
}

/// Everything recorded and counted goes by looks. With `--record` each look is written with the time at which it was asked for.
#[test]
fn looks_come_5_times_a_second_however_many_pictures_are_read() {
    for chosen in ["auto", "10", "20", "-1"] {
        let folder = Folder::new();
        std::fs::create_dir_all(folder.0.join("settings")).unwrap();
        std::fs::write(folder.0.join("settings/core.yaml"), format!("pictures_per_second: {chosen}\n")).unwrap();
        let run = run(&folder.0, &["run", "--port", "0", "--record"]);
        let recordings = folder.0.join("recordings");
        let recording = when("nothing is recorded", || names(&recordings).into_iter().find(|name| name.starts_with("auto-run-")));
        let recording = recordings.join(recording);
        when("too few looks", || (names(&recording.join("frames")).len() >= 6).then_some(()));
        run.asked.store(true, Ordering::SeqCst);
        assert_eq!(run.ended.join().unwrap(), 0);
        let entries = std::fs::read_to_string(recording.join("recording.jsonl")).unwrap();
        let entries = entries.lines().map(|line| Json::parse(line).unwrap());
        let times: Vec<f64> = entries.filter(|entry| entry.get("type").and_then(Json::text) == Some("frame")).map(|entry| entry.get("t").and_then(Json::number).unwrap()).collect();
        let gaps: Vec<f64> = times.windows(2).map(|two| two[1] - two[0]).collect();
        assert!(gaps.len() >= 5 && gaps.iter().all(|gap| *gap > 0.199), "{chosen}: {gaps:?}");
        assert!(gaps.iter().any(|gap| *gap < 0.24), "{chosen}: not as slow as at 4 a second: {gaps:?}");
    }
}

/// The names of what is in the folder; none without it.
fn names(folder: &Path) -> Vec<String> {
    let mut names: Vec<_> = std::fs::read_dir(folder).into_iter().flatten().map(|one| one.unwrap().file_name().into_string().unwrap()).collect();
    names.sort();
    names
}

#[test]
fn it_records_everything_and_captures_what_the_page_asks_for() {
    let folder = Folder::new();
    let run = run(&folder.0, &["run", "--port", "0", "--record"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    let recordings = folder.0.join("recordings");
    let recording = when("nothing is recorded", || names(&recordings).into_iter().find(|name| name.starts_with("auto-run-")));
    when("no picture is written", || recordings.join(&recording).join("frames/000001.png").is_file().then_some(()));
    assert_eq!(asked(port, "POST /send", r#"{"type": "control", "do": "capture", "delay": 0}"#).0, "HTTP/1.0 204 No Content");
    let told = when("no capture is told", || {
        let view = view(port);
        let capture = view.get("controls").and_then(|controls| controls.get("capture")).filter(|capture| capture.get("state").and_then(Json::text) == Some("saved"));
        capture.and_then(|capture| capture.get("text")).and_then(Json::text).map(str::to_owned)
    });
    let capture = names(&recordings).into_iter().find(|name| name.starts_with("capture-")).unwrap();
    assert_eq!(told, format!("saved {capture}"));
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let entries = std::fs::read_to_string(recordings.join(&capture).join("recording.jsonl")).unwrap();
    assert!(entries.contains(r#""notes": "saved with Capture on LeafPeek's web page""#), "{entries}");
    assert_eq!(entries.matches(r#""type": "frame""#).count(), 1);
    let entries = std::fs::read_to_string(recordings.join(&recording).join("recording.jsonl")).unwrap();
    assert_eq!(entries.matches(r#""type": "frame""#).count(), names(&recordings.join(&recording).join("frames")).len());
}

/// A disk that writes no picture before the console has said that Ctrl+C ends LeafPeek at once, and everything else of LeafPeek has stopped, its page last. LeafPeek's engine waits
/// ten seconds for the pictures before that, as Python's does, and so does the test.
#[derive(Debug, Default)]
struct Held {
    /// The page's port.
    port: OnceLock<u16>,
    stopping: Mutex<bool>,
    told: Condvar,
    begun: AtomicUsize,
    written: AtomicUsize,
}

impl StopRequests for Held {
    fn handle(&self, _: &'static AtomicBool) -> io::Result<()> {
        Ok(())
    }

    fn ignore(&self) -> io::Result<()> {
        Ok(())
    }

    /// LeafPeek asks for this once its end has taken a moment.
    fn leave(&self) -> io::Result<()> {
        *self.stopping.lock().unwrap() = true;
        self.told.notify_all();
        Ok(())
    }
}

impl Files for Held {
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        if path.extension().is_none_or(|ending| ending != "png") {
            return Disk.write(path, data);
        }
        self.begun.fetch_add(1, Ordering::SeqCst);
        let (stopping, late) = self.told.wait_timeout_while(self.stopping.lock().unwrap(), PATIENCE, |stopping| !*stopping).unwrap();
        drop(stopping);
        assert!(!late.timed_out(), "LeafPeek does not stop");
        // Asked for at first, since a computer refuses connections too when somebody asks for them again and again for ten seconds
        let log = path.ancestors().nth(4).unwrap().join("logs/core.log");
        when("the host does not stop", || std::fs::read_to_string(&log).unwrap().ends_with(" INFO host.host: LeafPeek shut down\n").then_some(()));
        let page = (Ipv4Addr::LOCALHOST, *self.port.get().unwrap());
        when("the page does not stop", || TcpStream::connect(page).is_err().then_some(()));
        Disk.write(path, data)?;
        self.written.fetch_add(1, Ordering::SeqCst);
        Ok(())
    }

    as_the_disk! {
        fn read(path: &Path) -> io::Result<Vec<u8>>;
        fn write_new_private(path: &Path, data: &[u8]) -> io::Result<()>;
        fn append(path: &Path, data: &[u8]) -> io::Result<()>;
        fn open(path: &Path, anew: bool) -> io::Result<Box<dyn files::Open>>;
        fn append_line(path: &Path, line: &[u8]) -> io::Result<()>;
        fn replace(from: &Path, to: &Path) -> io::Result<()>;
        fn move_new(from: &Path, to: &Path) -> io::Result<()>;
        fn remove(path: &Path) -> io::Result<()>;
        fn make_folders(path: &Path) -> io::Result<()>;
        fn make_folder(path: &Path) -> io::Result<()>;
        fn remove_folder(path: &Path) -> io::Result<()>;
        fn remove_all(path: &Path) -> io::Result<()>;
        fn list(path: &Path) -> io::Result<Vec<PathBuf>>;
        fn sync(path: &Path) -> io::Result<()>;
        fn hold(path: &Path, new: bool) -> io::Result<files::Hold>;
        fn about(path: &Path) -> io::Result<About>;
    }
}

/// The program's end would cut off a recording that is still being written.
#[test]
fn it_ends_only_when_every_recording_is_written() {
    let (folder, disk) = (Folder::new(), Arc::new(Held::default()));
    let run = run_on(&folder.0, &["run", "--port", "0", "--record"], Given { files: disk.clone(), stops: disk.clone(), ..Given::default() });
    run.lines.recv_timeout(PATIENCE).unwrap();
    disk.port.set(port_of(&run.lines.recv_timeout(PATIENCE).unwrap())).unwrap();
    when("no picture is recorded", || (disk.begun.load(Ordering::SeqCst) > 0).then_some(()));
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    assert_eq!(complaints(&run.errors), "LeafPeek is still writing recordings to the disk, and ends when that is done. Ctrl+C ends it now and cuts them off.\n");
    let written = disk.written.load(Ordering::SeqCst);
    assert!(written > 0 && disk.begun.load(Ordering::SeqCst) == written);
    let recordings = folder.0.join("recordings");
    let recording = names(&recordings).into_iter().find(|name| name.starts_with("auto-run-")).unwrap();
    let entries = std::fs::read_to_string(recordings.join(&recording).join("recording.jsonl")).unwrap();
    assert_eq!((entries.matches(r#""type": "frame""#).count(), names(&recordings.join(&recording).join("frames")).len()), (written, written));
    // What became of it was known only after everything else had stopped, and is in the log all the same
    let log = std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap();
    assert!(log.ends_with(&format!(" INFO frames.clips: the recording {recording} was saved\n")), "{log}");
}

/// A disk that stands still, for the pictures and for the core's log, once `hangs` is set. It notes what LeafPeek asks of Ctrl+C.
#[derive(Debug, Default)]
struct Hangs {
    hangs: Mutex<bool>,
    freed: Condvar,
    begun: AtomicUsize,
    stops: Mutex<Vec<&'static str>>,
}

#[derive(Debug)]
struct Hanging(Arc<Hangs>);

impl Hangs {
    fn set(&self, hangs: bool) {
        *self.hangs.lock().unwrap() = hangs;
        self.freed.notify_all();
    }

    fn wait(&self) {
        let (hangs, late) = self.freed.wait_timeout_while(self.hangs.lock().unwrap(), 2 * PATIENCE, |hangs| *hangs).unwrap();
        drop(hangs);
        assert!(!late.timed_out(), "the test never lets the disk go on");
    }
}

impl StopRequests for Hanging {
    fn handle(&self, _: &'static AtomicBool) -> io::Result<()> {
        Ok(())
    }

    fn ignore(&self) -> io::Result<()> {
        self.0.stops.lock().unwrap().push("ignore");
        Ok(())
    }

    fn leave(&self) -> io::Result<()> {
        self.0.stops.lock().unwrap().push("leave");
        Ok(())
    }
}

#[derive(Debug)]
struct HangingLog(Box<dyn files::Open>, Arc<Hangs>);

impl files::Open for HangingLog {
    fn size(&self) -> u64 {
        self.0.size()
    }

    fn add(&mut self, data: &[u8]) -> io::Result<()> {
        self.1.wait();
        self.0.add(data)
    }

    fn sync(&mut self) -> io::Result<()> {
        self.0.sync()
    }
}

impl Files for Hanging {
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        if path.extension().is_some_and(|ending| ending == "png") {
            self.0.begun.fetch_add(1, Ordering::SeqCst);
            self.0.wait();
        }
        Disk.write(path, data)
    }

    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn files::Open>> {
        let file = Disk.open(path, anew)?;
        Ok(if path.ends_with("core.log") { Box::new(HangingLog(file, self.0.clone())) } else { file })
    }

    as_the_disk! {
        fn read(path: &Path) -> io::Result<Vec<u8>>;
        fn write_new_private(path: &Path, data: &[u8]) -> io::Result<()>;
        fn append(path: &Path, data: &[u8]) -> io::Result<()>;
        fn append_line(path: &Path, line: &[u8]) -> io::Result<()>;
        fn replace(from: &Path, to: &Path) -> io::Result<()>;
        fn move_new(from: &Path, to: &Path) -> io::Result<()>;
        fn remove(path: &Path) -> io::Result<()>;
        fn make_folders(path: &Path) -> io::Result<()>;
        fn make_folder(path: &Path) -> io::Result<()>;
        fn remove_folder(path: &Path) -> io::Result<()>;
        fn remove_all(path: &Path) -> io::Result<()>;
        fn list(path: &Path) -> io::Result<Vec<PathBuf>>;
        fn sync(path: &Path) -> io::Result<()>;
        fn hold(path: &Path, new: bool) -> io::Result<files::Hold>;
        fn about(path: &Path) -> io::Result<About>;
    }
}

/// The log lies on the same disk as the recordings, so that both hang, and LeafPeek's own end with them. The player hears of it before they lose patience.
#[test]
fn a_disk_that_hangs_at_the_end_is_told_in_a_moment_also_when_the_log_hangs() {
    for records in [true, false] {
        let (folder, disk) = (Folder::new(), Arc::new(Hangs::default()));
        let given = Given { files: Arc::new(Hanging(disk.clone())), stops: Arc::new(Hanging(disk.clone())), ..Given::default() };
        let run = run_on(&folder.0, if records { &["run", "--port", "0", "--record"] } else { &["run", "--port", "0"] }, given);
        run.lines.recv_timeout(PATIENCE).unwrap();
        run.lines.recv_timeout(PATIENCE).unwrap();
        disk.set(true);
        if records {
            let had = disk.begun.load(Ordering::SeqCst);
            when("no picture is recorded", || (disk.begun.load(Ordering::SeqCst) > had).then_some(()));
        }
        let begun = Instant::now();
        run.asked.store(true, Ordering::SeqCst);
        when("the console says nothing", || complaints(&run.errors).ends_with('\n').then_some(())); // not what it says of Node, which can come only now
        let took = begun.elapsed().as_secs_f64();
        let ended_by_then = run.lines.try_recv() == Err(std::sync::mpsc::TryRecvError::Disconnected);
        disk.set(false);
        assert_eq!(run.ended.join().unwrap(), 0);
        assert!(!ended_by_then && took < 5.0, "after {took} seconds"); // two, and what a busy computer adds
        let says = if records {
            "LeafPeek is still writing recordings to the disk, and ends when that is done. Ctrl+C ends it now and cuts them off.\n"
        } else {
            "LeafPeek is still shutting down, and ends when everything is saved. Ctrl+C ends it now, and what is not saved yet is lost.\n"
        };
        assert_eq!(complaints(&run.errors), says);
        assert_eq!(*disk.stops.lock().unwrap(), ["leave"], "what the console says of Ctrl+C holds until the end");
    }
}

/// What the Development plugin's panel shows; empty until its program has started and sent its first one.
fn panel(port: u16) -> String {
    let view = view(port);
    let plugins = view.get("plugins").and_then(Json::list).unwrap_or_default();
    let own = plugins.iter().find(|plugin| plugin.get("name").and_then(Json::text) == Some("development"));
    own.and_then(|plugin| plugin.get("panel")).map(Json::written).unwrap_or_default()
}

/// Asks for a report as the owner does, until it is saved.
fn report(port: u16) {
    for button in ["Report", "Hover not counted"] {
        when(button, || panel(port).contains(&format!("\"{button}\"")).then_some(()));
        let click = format!(r#"{{"type": "click", "plugin": "development", "id": "{button}"}}"#);
        assert_eq!(asked(port, "POST /send", &click).0, "HTTP/1.0 204 No Content");
    }
    when("the report is not told", || panel(port).contains("values read").then_some(()));
}

/// The other program of the test below: it holds the tasks folder until it is killed.
#[test]
#[ignore = "a part of while_another_program_collects_this_one_does_not_and_once_it_was_killed_it_does"]
fn holds_the_tasks_folder() {
    let Some(folder) = std::env::var_os("HELD_TASKS") else { return };
    let _held = files::Disk.hold(&Path::new(&folder).join("collecting.lock"), true).unwrap();
    println!("\nheld");
    _ = std::io::stdin().read_line(&mut String::new());
}

/// Two `leafpeek run` never have the same data folder, so another program stands for the site's.
#[test]
fn while_another_program_collects_this_one_does_not_and_once_it_was_killed_it_does() {
    use std::io::BufRead;
    use std::process::{Command, Stdio};
    let folder = Folder::new();
    let tasks = folder.0.join("tasks");
    std::fs::create_dir(&tasks).unwrap();
    let mut other = Command::new(std::env::current_exe().unwrap());
    other.args(["--exact", "holds_the_tasks_folder", "--ignored", "--nocapture"]).env("HELD_TASKS", &tasks);
    let mut other = other.stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();
    let mut said = std::io::BufReader::new(other.stdout.take().unwrap()).lines();
    assert!(said.any(|line| line.unwrap() == "held"), "it holds nothing");
    let run = run(&folder.0, &["LEAFPEEK_DEVELOPMENT=1", "run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    when("the panel does not say why", || panel(port).contains("Another LeafPeek collects into this folder.").then_some(()));
    assert!(!panel(port).contains(r#""button": "Report""#));
    other.kill().unwrap();
    other.wait().unwrap();
    assert_eq!(names(&tasks), ["collecting.lock"], "it stays after a program that was killed");
    for on in ["false", "true"] {
        assert!(asked(port, "POST /send", &format!(r#"{{"type": "turn", "plugin": "development", "on": {on}}}"#)).0.contains("204"));
    }
    report(port);
    assert_eq!(names(&folder.0.join("reports")).len(), 1);
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
}

/// The Development plugin runs as a program of its own, and what it asks of the host is done. The tasks are the repository's.
#[test]
fn in_development_mode_a_report_is_saved() {
    let inside = std::env::current_exe().unwrap().ancestors().any(|folder| folder.join("rust/Cargo.toml").is_file());
    assert!(inside, "build the tests within the repository (rust/target): elsewhere there is no development mode, and this test could look at nothing");
    let folder = Folder::new();
    let run = run(&folder.0, &["LEAFPEEK_DEVELOPMENT=1", "run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    report(port);
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let reports = names(&folder.0.join("reports"));
    assert_eq!(reports.len(), 1);
    assert_eq!(names(&folder.0.join("reports").join(&reports[0])), ["frames", "readings.json", "recording.jsonl"]);
    let readings = Json::parse(&std::fs::read_to_string(folder.0.join("reports").join(&reports[0]).join("readings.json")).unwrap()).unwrap();
    assert_eq!(readings.get("about").and_then(Json::text), Some("hover"));
    assert_eq!(readings.get("readers").and_then(Json::list).map(<[Json]>::len), Some(2));
    let log = std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap();
    assert!(log.contains(" INFO tools.run: development mode is on: "), "{log}");
}

#[test]
fn it_ends_when_the_player_asks_in_the_console() {
    let folder = Folder::new();
    let run = run(&folder.0, &["run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
}

#[test]
fn a_port_in_use_stops_it_before_anything_is_written() {
    let folder = Folder::new();
    let taken = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let port = taken.local_addr().unwrap().port();
    let run = run(&folder.0, &["run", "--port", &port.to_string()]);
    assert_eq!(run.ended.join().unwrap(), 1);
    let errors = run.errors.lock().unwrap();
    assert!(errors.starts_with(&format!("LeafPeek cannot show its page on port {port}: {TAKEN}. Another program is using it. If it is another LeafPeek, shut that one down first. If it is another program, start with --port and another number, for example --port")), "{errors}");
    assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 0);
}

#[test]
fn collected_data_goes_to_the_data_folder_of_the_settings_and_a_setting_sent_before_shut_down_is_saved() {
    let (folder, elsewhere) = (Folder::new(), Folder::new());
    std::fs::create_dir(folder.0.join("settings")).unwrap();
    std::fs::create_dir_all(folder.0.join("recordings/old")).unwrap();
    std::fs::write(folder.0.join("settings/core.yaml"), format!("data_folder: '{}'\n", elsewhere.0.display())).unwrap();
    let run = run(&folder.0, &["LEAFPEEK_DEVELOPMENT=yes", "run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    for message in [r#"{"type": "setting", "owner": "core", "name": "screenshots_kept", "value": 900}"#, r#"{"type": "control", "do": "shut_down"}"#] {
        assert_eq!(asked(port, "POST /send", message).0, "HTTP/1.0 204 No Content");
    }
    assert_eq!(run.ended.join().unwrap(), 0);
    let settings = std::fs::read_to_string(folder.0.join("settings/core.yaml")).unwrap();
    assert!(settings.contains("screenshots_kept: 900"), "{settings}");
    assert!(elsewhere.0.join("plugin-data/market_analyzer").is_dir() && !elsewhere.0.join("settings").exists());
    assert!(folder.0.join("recordings/old").is_dir() && !folder.0.join("plugin-data").exists(), "nothing that is there moves, and nothing is added");
    assert_eq!(names(&elsewhere.0.join("logs/plugins")), ["market_analyzer.log"]);
    assert!(!folder.0.join("logs").exists());
    let log = std::fs::read_to_string(elsewhere.0.join("logs/core.log")).unwrap();
    assert!(log.contains("LEAFPEEK_DEVELOPMENT is 'yes'; only 1 turns development mode on"), "{log}");
    // It was said before the log's file was open, and stands behind the first lines
    let lines: Vec<&str> = log.lines().collect();
    assert!(lines[0].contains(" started") && lines[1].contains("settings in "), "{log}");
    assert!(lines[2].contains("LEAFPEEK_DEVELOPMENT") && lines.last().unwrap().ends_with("LeafPeek shut down"), "{log}");
}

fn set(port: u16, setting: &str) {
    assert_eq!(asked(port, "POST /send", setting).0, "HTTP/1.0 204 No Content");
}

/// Another program, a virus scanner for example, holds the settings file until half a second after LeafPeek was asked to stop. Meanwhile the page already says
/// that LeafPeek is shutting down, and takes nothing any more.
#[test]
fn a_setting_is_saved_though_its_file_is_held_while_leafpeek_stops_and_the_page_is_told_before() {
    let (folder, files) = (Folder::new(), Arc::new(HeldSettings::default()));
    let port = Arc::new(OnceLock::new());
    let stopping = Arc::new(AtomicBool::new(false));
    let seen: Arc<Mutex<Vec<(bool, String)>>> = Arc::default();
    let (disk, page, stops, sees, slept) = (files.clone(), port.clone(), stopping.clone(), seen.clone(), Mutex::new(0.0));
    let sleep = move |seconds| {
        if !stops.load(Ordering::SeqCst) {
            return std::thread::sleep(std::time::Duration::from_secs_f64(seconds));
        }
        // Between the last tries, which come after the page was told
        let mut slept = slept.lock().unwrap();
        if *slept == 0.0 {
            let told = view(*page.get().unwrap()).get("controls").and_then(|controls| controls.get("stopping")).and_then(Json::truth) == Some(true);
            sees.lock().unwrap().push((told, asked(*page.get().unwrap(), "POST /send", r#"{"type": "click", "plugin": "debugger", "id": "x"}"#).0));
        }
        *slept += seconds;
        if *slept >= 0.45 {
            disk.held.store(false, Ordering::SeqCst);
        }
    };
    let run = run_on(&folder.0, &["run", "--port", "0"], Given { files: files.clone(), held: true, sleep: Some(Arc::new(sleep)), ..Given::default() });
    run.lines.recv_timeout(PATIENCE).unwrap();
    port.set(port_of(&run.lines.recv_timeout(PATIENCE).unwrap())).unwrap();
    files.held.store(true, Ordering::SeqCst);
    set(*port.get().unwrap(), r#"{"type": "setting", "owner": "core", "name": "screenshots_kept", "value": 900}"#);
    when("the held file is not told", || run.errors.lock().unwrap().contains("not saved yet").then_some(()));
    stopping.store(true, Ordering::SeqCst);
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let settings = std::fs::read_to_string(folder.0.join("settings/core.yaml")).unwrap();
    assert!(settings.contains("screenshots_kept: 900"), "{settings}");
    let seen = seen.lock().unwrap();
    assert!(matches!(seen.as_slice(), [(true, refused)] if !refused.contains("204")), "{seen:?}");
}

/// A disk on which another program holds this file for good, and a pause that takes no time.
fn held_for_good(file: &'static str) -> Given {
    let files = Arc::new(HeldSettings { held: AtomicBool::new(true), file });
    Given { files, held: true, sleep: Some(Arc::new(|_| ())), ..Given::default() }
}

/// Where the player keeps the records is not known then, and nothing may be written to the usual place.
#[test]
fn neither_a_command_nor_leafpeek_starts_while_the_settings_stay_held() {
    for words in [["items"].as_slice(), &["run", "--port", "0"]] {
        let folder = Folder::new();
        std::fs::create_dir(folder.0.join("settings")).unwrap();
        std::fs::write(folder.0.join("settings/core.yaml"), "data_folder: elsewhere\n").unwrap();
        let run = run_on(&folder.0, words, held_for_good("settings/core.yaml"));
        assert_eq!(run.ended.join().unwrap(), 1);
        let errors = run.errors.lock().unwrap();
        assert!(errors.matches('\n').count() == 1 && errors.contains("core.yaml is open in another program"), "{words:?}: {errors}");
        assert_eq!(names(&folder.0), ["settings"], "{words:?}");
    }
}

const LEARNED: &str = r#"{"names": {"Odd Thing": {"category": "Etc", "first_seen": "2026-01-02T03:04:05+00:00", "seen_in": "shop"}}, "pictures": {}}"#;

/// LeafPeek reads on without learning, and what was learned before stays.
#[test]
fn a_held_list_of_learned_items_is_told_and_left_alone() {
    let folder = Folder::new();
    std::fs::create_dir(folder.0.join("items")).unwrap();
    std::fs::write(folder.0.join("items/seen.json"), LEARNED).unwrap();
    let items = run_on(&folder.0, &["items"], held_for_good("items/seen.json"));
    assert_eq!(items.ended.join().unwrap(), 1);
    let errors = items.errors.lock().unwrap();
    assert!(errors.matches('\n').count() == 1 && errors.contains("seen.json is open in another program"), "{errors}");
    let run = run_on(&folder.0, &["run", "--port", "0"], held_for_good("items/seen.json"));
    run.lines.recv_timeout(PATIENCE).unwrap();
    port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let log = std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap();
    assert!(log.contains("new items cannot be learned") && log.contains("open in another program"), "{log}");
    assert_eq!((names(&folder.0.join("items")), std::fs::read_to_string(folder.0.join("items/seen.json")).unwrap()), (vec!["seen.json".to_owned()], LEARNED.to_owned()));
}

/// Held for two tries only.
#[test]
fn a_list_of_learned_items_held_for_a_moment_is_read() {
    let folder = Folder::new();
    std::fs::create_dir(folder.0.join("items")).unwrap();
    std::fs::write(folder.0.join("items/seen.json"), LEARNED).unwrap();
    let files = Arc::new(HeldSettings { held: AtomicBool::new(true), file: "items/seen.json" });
    let (disk, tries) = (files.clone(), AtomicUsize::new(0));
    let sleep = move |_| disk.held.store(tries.fetch_add(1, Ordering::SeqCst) < 1, Ordering::SeqCst);
    let run = run_on(&folder.0, &["items"], Given { files, held: true, sleep: Some(Arc::new(sleep)), ..Given::default() });
    assert_eq!(run.ended.join().unwrap(), 0);
    assert!(run.lines.iter().any(|line| line.contains("Odd Thing")));
}

/// What the console names must already hold when it is read.
#[test]
fn ctrl_c_is_heard_before_the_console_names_it() {
    #[derive(Default)]
    struct Hears(AtomicBool);
    impl StopRequests for Hears {
        fn handle(&self, _: &'static AtomicBool) -> io::Result<()> {
            self.0.store(true, Ordering::SeqCst);
            Ok(())
        }
        fn ignore(&self) -> io::Result<()> {
            Ok(())
        }
    }
    let (folder, hears) = (Folder::new(), Arc::new(Hears::default()));
    let run = run_on(&folder.0, &["run", "--port", "0"], Given { stops: hears.clone(), ..Given::default() });
    assert!(run.lines.recv_timeout(PATIENCE).unwrap().contains("Ctrl+C"));
    assert!(hears.0.load(Ordering::SeqCst));
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
}

/// Copies the capture to each of these names, and makes debug pictures.
fn fill(folder: &Path, capture: &Path) {
    for number in 1..=4 {
        let there = folder.join(format!("recordings/capture-20250101-00000{number}"));
        std::fs::create_dir_all(there.join("frames")).unwrap();
        std::fs::copy(capture.join("recording.jsonl"), there.join("recording.jsonl")).unwrap();
        std::fs::copy(capture.join("frames/000001.png"), there.join("frames/000001.png")).unwrap();
        std::fs::create_dir_all(folder.join("debug")).unwrap();
        for ending in ["png", "json"] {
            std::fs::write(folder.join(format!("debug/20250101-00000{number}-00000{number}-item.{ending}")), "{}").unwrap();
        }
    }
}

#[test]
fn the_players_limits_hold_at_the_start_and_for_each_new_capture() {
    let capture = |port| {
        set(port, r#"{"type": "control", "do": "capture", "delay": 0}"#);
        when("no capture is told", || {
            let view = view(port);
            let capture = view.get("controls").and_then(|controls| controls.get("capture"))?;
            (capture.get("state").and_then(Json::text) == Some("saved")).then_some(())
        });
    };
    let begun = |folder: &Folder| {
        let run = run(&folder.0, &["run", "--port", "0"]);
        run.lines.recv_timeout(PATIENCE).unwrap();
        let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
        (run, port)
    };
    let captures = |folder: &Folder| names(&folder.0.join("recordings")).into_iter().filter(|name| name.starts_with("capture-")).collect::<Vec<_>>();
    let made = Folder::new();
    let (first, port) = begun(&made);
    capture(port);
    first.asked.store(true, Ordering::SeqCst);
    assert_eq!(first.ended.join().unwrap(), 0);
    let made = made.0.join("recordings").join(captures(&made).first().unwrap());

    let folder = Folder::new();
    fill(&folder.0, &made);
    std::fs::create_dir(folder.0.join("settings")).unwrap();
    std::fs::write(folder.0.join("settings/core.yaml"), "screenshots_kept: 2\ndebug_pictures_kept: 1\n").unwrap();
    let (run, port) = begun(&folder); // the limits are applied before the page is served
    assert_eq!(captures(&folder), ["capture-20250101-000003", "capture-20250101-000004"]);
    assert_eq!(names(&folder.0.join("debug")), ["20250101-000004-000004-item.json", "20250101-000004-000004-item.png"]);
    capture(port);
    when("the limit does not hold for a new capture", || (captures(&folder).len() == 2).then_some(()));
    assert!(!captures(&folder).contains(&"capture-20250101-000003".to_owned()));
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
}

/// Turned on after the program was replaced, it says what to do.
#[test]
fn a_plugin_turned_on_after_the_program_was_replaced_says_that_leafpeek_has_to_be_started_again() {
    let folder = Folder::new();
    let program = folder.0.join(if cfg!(windows) { "LeafPeek.exe" } else { "LeafPeek" });
    std::fs::copy(env!("CARGO_BIN_EXE_leafpeek"), &program).unwrap();
    common::turned_off(&folder.0.join("data"), "market_analyzer");
    let run = run_on(&folder.0.join("data"), &["run", "--port", "0"], Given { program: program.clone(), ..Given::default() });
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    std::fs::rename(&program, program.with_extension("old")).unwrap(); // as Windows, too, allows while it runs
    std::fs::write(&program, "another program").unwrap();
    set(port, r#"{"type": "turn", "plugin": "market_analyzer", "on": true}"#);
    let problem = when("the plugin has no problem", || {
        let view = view(port);
        let own = view.get("plugins").and_then(Json::list)?.iter().find(|plugin| plugin.get("name").and_then(Json::text) == Some("market_analyzer"))?;
        own.get("problem").and_then(Json::text).filter(|problem| !problem.is_empty()).map(str::to_owned)
    });
    assert!(problem.starts_with("Market Analyzer could not start: LeafPeek was moved or replaced while it runs, so it has to be started again"), "{problem}");
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
}

#[test]
fn a_program_of_another_version_is_no_plugin_of_an_older_leafpeek() {
    let done = std::process::Command::new(env!("CARGO_BIN_EXE_leafpeek")).args(["plugin", "market_analyzer", "0.0.1"]).envs(system::keep_out::for_a_program()).output().unwrap();
    assert_eq!((done.status.code(), done.stdout.len()), (Some(2), 0));
    let said = String::from_utf8(done.stderr).unwrap();
    assert!(said.starts_with("LeafPeek 0.0.1 runs, and its program is now LeafPeek ") && said.ends_with(", so it has to be started again\n"), "{said}");
}

/// A canvas that breaks in the middle of the overlay's loop, with a text that stands for what was read. The recording that is still being written then is written
/// to its end, as after any other end.
#[test]
fn a_canvas_that_breaks_ends_leafpeek_in_order_and_cuts_no_recording_off() {
    static BREAKS_NOW: AtomicBool = AtomicBool::new(false);
    struct Breaks;
    impl system::Canvas for Breaks {
        fn show(&mut self, _: &system::GameWindow, _: &[system::Shape]) {}
        fn hide(&mut self) {}
        fn wait(&mut self, longest: std::time::Duration, _: &mut dyn FnMut(system::Event)) {
            assert!(!BREAKS_NOW.load(Ordering::SeqCst), "SomePlayer sells a sword");
            std::thread::sleep(longest); // the pace of the loop, which nothing here wakes
        }
        fn close(&mut self) {}
        fn measure(&mut self, text: &str, size: f64, _: look::Face, _: u16, _: f64) -> f64 {
            text.chars().count() as f64 * size * 0.6
        }
        fn pointer(&self) -> Option<(f64, f64)> {
            None
        }
    }
    let (folder, disk) = (Folder::new(), Arc::new(Held::default()));
    let given = Given { files: disk.clone(), stops: disk.clone(), overlay: || Ok(Box::new(Breaks)), ..Given::default() };
    let run = run_on(&folder.0, &["run", "--overlay", "--port", "0", "--record"], given);
    run.lines.recv_timeout(PATIENCE).unwrap();
    disk.port.set(port_of(&run.lines.recv_timeout(PATIENCE).unwrap())).unwrap();
    when("no picture is recorded", || (disk.begun.load(Ordering::SeqCst) > 0).then_some(()));
    BREAKS_NOW.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 1);
    assert_eq!(disk.begun.load(Ordering::SeqCst), disk.written.load(Ordering::SeqCst));
    let log = std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap();
    let place = |part: &str| log.find(part).unwrap_or_else(|| panic!("{part:?} is not in the log: {log}"));
    assert!(place("LeafPeek's own loop ended, since it broke at leafpeek/tests/run.rs:") < place(" INFO host.host: LeafPeek shut down\n"), "{log}");
    assert!(place(" INFO host.host: LeafPeek shut down\n") < place(" INFO frames.clips: the recording "), "{log}");
    assert!(!log.contains("SomePlayer") && !run.errors.lock().unwrap().contains("SomePlayer"), "{log}");
}

/// The made Mac has not been allowed to give pictures of its screen. It counts how often macOS would ask.
#[derive(Default)]
struct Forbidden(AtomicUsize);

impl system::Permissions for Forbidden {
    fn missing(&self) -> Option<String> {
        Some("Turn it on for Terminal, then quit and reopen Terminal.".to_owned())
    }

    fn request(&self) {
        self.0.fetch_add(1, Ordering::SeqCst);
    }
}

#[test]
fn what_takes_pictures_lets_macos_ask_once_and_says_what_to_do_and_doctor_only_looks() {
    use system::System;
    let ends = |words: &[&str], system| {
        let (folder, forbidden) = (Folder::new(), Arc::new(Forbidden::default()));
        let run = run_on(&folder.0, words, Given { system, permissions: forbidden.clone(), ..Given::default() });
        assert_eq!(run.ended.join().unwrap(), 1, "{words:?}");
        assert_eq!(names(&folder.0), Vec::<String>::new(), "{words:?} starts nothing");
        let said = run.lines.iter().collect::<String>() + &run.errors.lock().unwrap();
        (said, forbidden.0.load(Ordering::SeqCst))
    };
    for words in [&["run", "--port", "0"][..], &["run", "--overlay", "--port", "0"], &["read"], &["events"], &["record", "x"]] {
        let (said, asked) = ends(words, System::Mac);
        assert_eq!(asked, 1, "{words:?}");
        assert!(said.ends_with("Turn it on for Terminal, then quit and reopen Terminal. LeafPeek has just let macOS ask you for it, so it is in that list now.\n"), "{said}");
        assert_eq!(ends(words, System::Windows).1, 0, "{words:?}");
    }
    let (said, asked) = ends(&["doctor"], System::Mac);
    assert!(asked == 0 && said.ends_with("This command only looks. `leafpeek run` lets macOS ask you for it.\n"), "{said}");
}

#[test]
fn a_second_leafpeek_on_the_same_folder_ends_and_what_only_reads_does_not() {
    let folder = Folder::new();
    let start = || run(&folder.0, &["run", "--port", "0"]);
    let begins = |run: &common::Run| (0..2).all(|_| run.lines.recv_timeout(PATIENCE).is_ok());
    let end = |run: common::Run| {
        run.asked.store(true, Ordering::SeqCst);
        assert_eq!(run.ended.join().unwrap(), 0);
    };
    let first = start();
    assert!(begins(&first), "{}", first.errors.lock().unwrap());
    let second = start();
    assert_eq!(second.ended.join().unwrap(), 1);
    let says = "LeafPeek already runs with the folder ~, and two would spoil each other's records: shut that one down first, then start this one again.\n";
    assert_eq!(*second.errors.lock().unwrap(), says);
    assert_eq!(run(&folder.0, &["items"]).ended.join().unwrap(), 0);
    end(first);
    // The files that are left over hold nothing. But the tests are one program: a plugin that another test is starting holds what is open here, until its own program
    // is loaded. So a start can be refused for a moment, with that sentence alone. A look at the lock before the start would not do: LeafPeek holds two, and the look one more
    let next = when("the folder is still held", || {
        let next = start();
        if begins(&next) {
            return Some(next);
        }
        assert_eq!(*next.errors.lock().unwrap(), says);
        assert_eq!(next.ended.join().unwrap(), 1);
        None
    });
    end(next);
}

/// The first one goes on with the settings that it has read, and the second one finds the new data folder free.
#[test]
fn a_second_leafpeek_with_another_data_folder_ends_since_the_settings_are_the_same() {
    let (folder, other) = (Folder::new(), Folder::new());
    let first = run(&folder.0, &["run", "--port", "0"]);
    first.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&first.lines.recv_timeout(PATIENCE).unwrap());
    let message = types::Object::new().with("type", "setting").with("owner", "core").with("name", "data_folder").with("value", other.0.to_str().unwrap());
    assert!(asked(port, "POST /send", &Json::Object(message).written()).0.contains("204"));
    let settings = folder.0.join("settings/core.yaml");
    let name = other.0.file_name().unwrap().to_str().unwrap();
    when("the new folder is not saved", || std::fs::read_to_string(&settings).is_ok_and(|text| text.contains(name)).then_some(()));
    let second = run(&folder.0, &["run", "--port", "0"]);
    assert_eq!(second.ended.join().unwrap(), 1);
    assert!(second.errors.lock().unwrap().starts_with("LeafPeek already runs with the folder ~, "), "{}", second.errors.lock().unwrap());
    assert!(!other.0.join("logs").exists(), "the second one wrote something");
    first.asked.store(true, Ordering::SeqCst);
    assert_eq!(first.ended.join().unwrap(), 0);
}

/// The disk without one thing.
#[derive(Debug)]
enum Lacks {
    /// As some disks of a network do.
    Locks,
    /// The repository's folder `tasks`.
    Tasks,
}
impl Files for Lacks {
    fn hold(&self, path: &Path, new: bool) -> io::Result<files::Hold> {
        if matches!(self, Self::Locks) { Err(io::ErrorKind::Unsupported.into()) } else { files::Disk.hold(path, new) }
    }

    fn about(&self, path: &Path) -> io::Result<About> {
        if matches!(self, Self::Tasks) && path.ends_with("tasks") { Err(io::ErrorKind::NotFound.into()) } else { files::Disk.about(path) }
    }

    as_the_disk! {
        fn read(path: &Path) -> io::Result<Vec<u8>>;
        fn write(path: &Path, data: &[u8]) -> io::Result<()>;
        fn write_new_private(path: &Path, data: &[u8]) -> io::Result<()>;
        fn append(path: &Path, data: &[u8]) -> io::Result<()>;
        fn open(path: &Path, anew: bool) -> io::Result<Box<dyn files::Open>>;
        fn append_line(path: &Path, line: &[u8]) -> io::Result<()>;
        fn replace(from: &Path, to: &Path) -> io::Result<()>;
        fn move_new(from: &Path, to: &Path) -> io::Result<()>;
        fn remove(path: &Path) -> io::Result<()>;
        fn make_folders(path: &Path) -> io::Result<()>;
        fn make_folder(path: &Path) -> io::Result<()>;
        fn remove_folder(path: &Path) -> io::Result<()>;
        fn remove_all(path: &Path) -> io::Result<()>;
        fn list(path: &Path) -> io::Result<Vec<PathBuf>>;
        fn sync(path: &Path) -> io::Result<()>;
    }
}

/// As some disks of a network are. Two LeafPeeks may then use one folder, and neither writes records there.
#[test]
fn on_a_disk_that_knows_no_locks_no_plugin_that_keeps_data_runs() {
    let folder = Folder::new();
    let begin = || {
        let run = run_on(&folder.0, &["run", "--port", "0"], Given { files: Arc::new(Lacks::Locks), ..Given::default() });
        let running = run.lines.recv_timeout(PATIENCE).unwrap();
        assert!(tells_of(&running, &["Party Quester"], &["Debugger", "Market Analyzer", "Progression Tracker"]), "{running}");
        let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
        (run, port)
    };
    let of = |port, name: &str| {
        let view = view(port);
        let plugin = view.get("plugins").and_then(Json::list).unwrap().iter().find(|one| one.get("name").and_then(Json::text) == Some(name)).unwrap().clone();
        (plugin.get("on").and_then(Json::truth).unwrap(), plugin.get("problem").and_then(Json::text).unwrap().to_owned())
    };
    let turn = |port, name: &str, on: bool| {
        let message = types::Object::new().with("type", "turn").with("plugin", name).with("on", on);
        assert!(asked(port, "POST /send", &Json::Object(message).written()).0.contains("204"));
    };
    let why = "is off: LeafPeek's folder could not be locked, so LeafPeek cannot see whether another LeafPeek uses it too, and two would spoil each other's records. A new start tries again.";
    let keepers = [("market_analyzer", "Market Analyzer"), ("progression_tracker", "Progression Tracker")];
    let runs = [begin(), begin()]; // nobody can refuse the second one
    for (run, port) in &runs {
        for (name, title) in keepers {
            assert_eq!(of(*port, name), (false, format!("{title} {why}")));
            turn(*port, name, true); // the log has it already
            turn(*port, name, false);
            when("a plugin that nobody wants still has a problem", || of(*port, name).1.is_empty().then_some(()));
            turn(*port, name, true);
            when("it does not say again why it is off", || (of(*port, name) == (false, format!("{title} {why}"))).then_some(()));
        }
        when("Party Quester, which keeps nothing, is not kept off for the lack of Node alone", || of(*port, "party_quester").1.contains("it needs Node 24").then_some(()));
        let said =
            "the folder ~ could not be locked, so LeafPeek cannot see whether another LeafPeek uses it too: plugins that keep records there stay off. A new start tries again";
        let errors = run.errors.lock().unwrap();
        assert!(errors.contains(said), "{errors}");
        for (name, _) in keepers {
            assert_eq!(errors.matches(&format!("the plugin {name} is off: ")).count(), 2, "at the start, and after it was turned off and on: {errors}");
        }
    }
    for (run, _) in runs {
        run.asked.store(true, Ordering::SeqCst);
        assert_eq!(run.ended.join().unwrap(), 0);
    }
    assert!(keepers.iter().all(|(name, _)| !folder.0.join("plugin-data").join(name).exists()));
    // Their settings are as before, so they run again once the disk knows locks
    let run = run_on(&folder.0, &["run", "--port", "0"], Given::default());
    let running = run.lines.recv_timeout(PATIENCE).unwrap();
    assert!(tells_of(&running, &["Market Analyzer", "Party Quester", "Progression Tracker"], &["Debugger"]), "{running}");
    when("a plugin that runs has no folder", || folder.0.join("plugin-data/market_analyzer").exists().then_some(())); // made at the first step, which may come after that line; asked to end before it, none starts
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    when("the Tracker, which needs Node, is kept off for another reason", || of(port, "progression_tracker").1.contains("it needs Node 24").then_some(()));
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
}

#[test]
fn development_mode_needs_the_tasks_folder_of_the_repository() {
    let folder = Folder::new();
    let run = run_on(&folder.0, &["LEAFPEEK_DEVELOPMENT=1", "run", "--port", "0"], Given { files: Arc::new(Lacks::Tasks), ..Given::default() });
    let running = run.lines.recv_timeout(PATIENCE).unwrap();
    assert!(running.starts_with("Running with ") && !running.contains("Development"), "{running}");
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let log = std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap();
    assert!(log.contains("LEAFPEEK_DEVELOPMENT is 1, but there is no tasks folder at "), "{log}");
}

/// What is given out holds the Development plugin too, so where the program lies is all that keeps a player from turning it on.
#[test]
fn a_program_that_lies_in_no_copy_of_the_repository_has_no_development_mode() {
    let folder = Folder::new();
    let program = folder.0.join(if cfg!(windows) { "LeafPeek.exe" } else { "LeafPeek" });
    std::fs::copy(env!("CARGO_BIN_EXE_leafpeek"), &program).unwrap();
    let run = run_on(&folder.0.join("data"), &["LEAFPEEK_DEVELOPMENT=1", "run", "--port", "0"], Given { program, ..Given::default() });
    let running = run.lines.recv_timeout(PATIENCE).unwrap();
    assert!(running.starts_with("Running with Market Analyzer") && !running.contains("Development"), "{running}");
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let log = std::fs::read_to_string(folder.0.join("data/logs/core.log")).unwrap();
    assert!(log.contains("LEAFPEEK_DEVELOPMENT is 1, but this program lies in no copy of LeafPeek's repository, so development mode is off"), "{log}");
}

/// Python's `test_run_reaches_the_plugin_s_file` and `test_each_kind_of_setting_the_form_sends_reaches_its_file`.
#[test]
fn what_the_page_s_switch_and_form_send_reaches_each_file() {
    let folder = Folder::new();
    let run = run(&folder.0, &["run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    let sent = [
        (r#"{"type": "turn", "plugin": "party_quester", "on": false}"#, "plugins/party_quester.yaml", "started: false"),
        (r#"{"type": "setting", "owner": "market_analyzer", "name": "lookback_days", "value": 12}"#, "plugins/market_analyzer.yaml", "lookback_days: 12"),
        (r#"{"type": "setting", "owner": "core", "name": "debug_pictures", "value": false}"#, "core.yaml", "debug_pictures: false"),
        (r#"{"type": "setting", "owner": "core", "name": "font_set", "value": "windows"}"#, "core.yaml", "font_set: windows"),
    ];
    for (message, ..) in sent {
        set(port, message);
    }
    for (message, file, line) in sent {
        let there = || std::fs::read_to_string(folder.0.join("settings").join(file)).unwrap_or_default();
        when(message, || there().lines().any(|one| one == line).then_some(()));
    }
    let refused = asked(port, "POST /send", r#"{"type": "setting", "owner": "core", "name": "screenshots_kept", "value": 0}"#);
    assert_eq!((refused.0.contains(" 400 "), refused.1.as_str()), (true, "core's screenshots_kept must be a whole number from 1 to 100000, not 0"));
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
}

/// Python's `test_a_logs_folder_that_cannot_be_written_is_said_once_on_standard_error_in_a_program_of_its_own`.
#[test]
fn a_logs_folder_that_cannot_be_written_is_said_once_and_stops_nothing() {
    let folder = Folder::new();
    std::fs::write(folder.0.join("logs"), "a file where the folder should be").unwrap();
    common::turned_off(&folder.0, "market_analyzer");
    let run = run(&folder.0, &["run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    set(port, r#"{"type": "turn", "plugin": "market_analyzer", "on": true}"#); // one log more in that folder
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let errors = run.errors.lock().unwrap();
    assert_eq!(errors.matches("cannot be written").count(), 1, "{errors}");
}

/// `tests/web_cases/answers.json` says what the page's server answers. The web library's `answers.test.ts` gives the same answers to its side, so that the two
/// ends agree.
#[test]
fn the_page_s_server_answers_each_of_the_cases_shared_with_the_web_library() {
    let folder = Folder::new();
    let run = run(&folder.0, &["run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    let file = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/web_cases/answers.json");
    let shared = Json::parse(&std::fs::read_to_string(file).unwrap()).unwrap();
    let mut statuses = Vec::new();
    for case in shared.get("cases").and_then(Json::list).unwrap() {
        let of = |what: &str, name: &str| case.get(what).and_then(|what| what.get(name)).cloned().unwrap_or(Json::Null);
        let text = |what, name| of(what, name).text().unwrap().to_owned();
        let origin = if of("request", "origin").truth().unwrap() { format!("Origin: http://127.0.0.1:{port}\r\n") } else { String::new() };
        let (request, body) = (format!("{} {}", text("request", "method"), text("request", "path")), text("request", "body"));
        let mut to = TcpStream::connect((Ipv4Addr::LOCALHOST, port)).unwrap();
        to.set_read_timeout(Some(PATIENCE)).unwrap();
        write!(to, "{request} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n{origin}Content-Length: {}\r\n\r\n{body}", body.len()).unwrap();
        let mut answer = String::new();
        to.read_to_string(&mut answer).unwrap();
        let (head, body) = answer.split_once("\r\n\r\n").unwrap();
        let status: i64 = head.split(' ').nth(1).unwrap().parse().unwrap();
        assert_eq!(Some(status), of("answer", "status").whole(), "{}: {answer}", text("request", "body"));
        if of("answer", "json_object").truth() == Some(true) {
            assert!(Json::parse(body).unwrap().object().is_some());
        } else {
            assert_eq!(body, text("answer", "body"));
        }
        statuses.push(status);
    }
    statuses.sort_unstable();
    assert_eq!(statuses, [200, 204, 400, 400, 403]);
    assert_eq!(asked(port, "POST /send", r#"{"type": "control", "do": "shut_down"}"#).0, "HTTP/1.0 204 No Content");
    assert_eq!(run.ended.join().unwrap(), 0);
}

/// The longest wait for a picture that a command asked for while it followed the game for a moment. Nobody waits here: the pictures come at once.
fn longest_wait(folder: &Folder, command: &str) -> f64 {
    let longest = Arc::new(Mutex::new(0.0_f64));
    let tells = longest.clone();
    let pause: engine::inputs::Pause = Arc::new(move |seconds| {
        let mut longest = tells.lock().unwrap();
        *longest = longest.max(seconds);
    });
    let run = run_on(&folder.0, &[command, "--duration", "0.2"], Given { pause: Some(pause), ..Given::default() });
    assert_eq!(run.ended.join().unwrap(), 0);
    *longest.lock().unwrap()
}

#[test]
fn the_commands_that_follow_the_game_take_as_many_pictures_as_the_player_chose() {
    for command in ["read", "events"] {
        let folder = Folder::new();
        let usual = longest_wait(&folder, command);
        assert!(usual > 0.0 && usual <= 0.25, "{command}: {usual}"); // 4 a second
        std::fs::create_dir_all(folder.0.join("settings")).unwrap();
        std::fs::write(folder.0.join("settings/core.yaml"), "pictures_per_second: 1\n").unwrap();
        let chosen = longest_wait(&folder, command);
        assert!(chosen > 0.25 && chosen <= 1.0, "{command}: {chosen}");
        std::fs::write(folder.0.join("settings/core.yaml"), "pictures_per_second: 50\n").unwrap();
        assert!(longest_wait(&folder, command) <= 0.25, "{command} takes a number that does not fit");
    }
}
