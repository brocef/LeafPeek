//! `leafpeek run` from its start to its end, with a made game, a folder of its own, and the plugins as programs. No window opens and nothing of the screen is
//! read.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::io;
use std::net::{Ipv4Addr, TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Condvar, Mutex, OnceLock};
use std::time::Instant;

use common::{Folder, PATIENCE, TAKEN, asked, run, run_on};
use files::{About, Disk, Files};
use system::StopRequests;
use types::Json;

fn port_of(line: &str) -> u16 {
    line.trim().strip_prefix("The plugins are at http://127.0.0.1:").unwrap().parse().unwrap()
}

fn view(port: u16) -> Json {
    Json::parse(&asked(port, "GET /view", "").1).unwrap()
}

#[test]
fn it_runs_its_plugins_shows_them_on_the_page_and_shuts_down_when_the_page_asks() {
    let folder = Folder::new();
    let run = run(&folder.0, &["run", "--port", "0"]);
    let running = run.lines.recv_timeout(PATIENCE).unwrap();
    assert_eq!(running, "Running with Market Analyzer, Party Quester, Progression Tracker. Turned off: Debugger. Ctrl+C, or Shut down on the page's Controls, stops it.\n");
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    let begun = Instant::now();
    // Each plugin is a program of its own, whose first drawing comes when it has started
    loop {
        let view = view(port);
        let on: Vec<&Json> = view.get("plugins").and_then(Json::list).unwrap().iter().filter(|plugin| plugin.get("on").and_then(Json::truth) == Some(true)).collect();
        assert_eq!(on.len(), 3);
        if on.iter().all(|plugin| plugin.get("panel").is_some_and(|panel| *panel != Json::Null)) {
            break;
        }
        assert!(begun.elapsed() < PATIENCE, "a plugin draws nothing: {}\n{}", view.written(), run.errors.lock().unwrap());
        std::thread::yield_now();
    }
    assert!(asked(port, "GET /", "").1.contains("<html"));
    assert_eq!(asked(port, "POST /send", r#"{"type": "control", "do": "shut_down"}"#).0, "HTTP/1.0 204 No Content");
    assert_eq!(run.ended.join().unwrap(), 0);
    assert_eq!(*run.errors.lock().unwrap(), "");
    assert!(TcpStream::connect((Ipv4Addr::LOCALHOST, port)).is_err());
    let log = std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap();
    assert!(log.contains(" INFO host.own_controls: asked on the web page: shut down\n"), "{log}");
    assert!(folder.0.join("settings/core.yaml").is_file());
}

/// What the condition gives, as soon as it gives something.
fn when<T>(what: &str, mut found: impl FnMut() -> Option<T>) -> T {
    let begun = Instant::now();
    loop {
        if let Some(found) = found() {
            return found;
        }
        assert!(begun.elapsed() < PATIENCE, "{what}");
        std::thread::yield_now();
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

/// A disk that writes no picture before everything else of LeafPeek has stopped, its page last, so that they all wait to be written then. LeafPeek's engine waits
/// ten seconds for them before that, as Python's does, and so does the test.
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

    /// LeafPeek asks for this once it is stopping.
    fn ignore(&self) -> io::Result<()> {
        *self.stopping.lock().unwrap() = true;
        self.told.notify_all();
        Ok(())
    }
}

/// Hands each of these on to the real disk.
macro_rules! as_the_disk {
    ($(fn $name:ident($($argument:ident: $kind:ty),*) -> $gives:ty;)*) => {
        $(fn $name(&self, $($argument: $kind),*) -> $gives {
            Disk.$name($($argument),*)
        })*
    };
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
        fn about(path: &Path) -> io::Result<About>;
    }
}

/// The program's end would cut off a recording that is still being written.
#[test]
fn it_ends_only_when_every_recording_is_written() {
    let (folder, disk) = (Folder::new(), Arc::new(Held::default()));
    let nothing = || Err("no window opens in a test".to_owned());
    let run = run_on(&folder.0, &["run", "--port", "0", "--record"], Box::new(io::empty()), nothing, disk.clone(), disk.clone());
    run.lines.recv_timeout(PATIENCE).unwrap();
    disk.port.set(port_of(&run.lines.recv_timeout(PATIENCE).unwrap())).unwrap();
    when("no picture is recorded", || (disk.begun.load(Ordering::SeqCst) > 0).then_some(()));
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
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

/// The Development plugin runs as a program of its own, and what it asks of the host is done. The tasks are the repository's.
#[test]
fn in_development_mode_a_report_is_saved() {
    if !std::env::current_exe().unwrap().ancestors().any(|folder| folder.join("rust/Cargo.toml").is_file()) {
        return eprintln!("left out: it was built outside the repository, where there is no development mode");
    }
    let folder = Folder::new();
    let run = run(&folder.0, &["LEAFPEEK_DEVELOPMENT=1", "run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    // Empty until the plugin's program has started and sent its first panel
    let panel = |port| {
        let view = view(port);
        let plugins = view.get("plugins").and_then(Json::list).unwrap_or_default();
        let own = plugins.iter().find(|plugin| plugin.get("name").and_then(Json::text) == Some("development"));
        own.and_then(|plugin| plugin.get("panel")).map(Json::written).unwrap_or_default()
    };
    for button in ["Report", "Hover not counted"] {
        when(button, || panel(port).contains(&format!("\"{button}\"")).then_some(()));
        let click = format!(r#"{{"type": "click", "plugin": "development", "id": "{button}"}}"#);
        assert_eq!(asked(port, "POST /send", &click).0, "HTTP/1.0 204 No Content");
    }
    when("the report is not told", || panel(port).contains("values read").then_some(()));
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
    assert!(errors.starts_with(&format!("LeafPeek cannot show its page on port {port}: {TAKEN}. Another program, perhaps another LeafPeek, is using it;")), "{errors}");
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
    let log = std::fs::read_to_string(elsewhere.0.join("logs/core.log")).unwrap();
    assert!(log.contains("LEAFPEEK_DEVELOPMENT is 'yes'; only 1 turns development mode on"), "{log}");
}

#[test]
fn a_port_that_is_taken_ends_the_overlay_in_one_line_and_leaves_the_first_ones_file() {
    let folder = Folder::new();
    let taken = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let port = taken.local_addr().unwrap().port();
    std::fs::write(folder.0.join("overlay-join.html"), "the first overlay's").unwrap();
    let words = ["overlay", "--page", "https://example.org", "--port", &port.to_string()];
    let run = run(&folder.0, &words);
    assert_eq!(run.ended.join().unwrap(), 1);
    let says = format!("Port {port} is taken: LeafPeek's overlay already runs, or another program uses it.\n");
    assert!(run.errors.lock().unwrap().ends_with(&says), "{}", run.errors.lock().unwrap());
    assert!(folder.0.join("overlay-join.html").exists());
}
