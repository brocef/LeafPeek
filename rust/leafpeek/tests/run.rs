//! `leafpeek run` from its start to its end, with a made game, a folder of its own, and the plugins as programs. No window opens and nothing of the screen is
//! read.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::net::{Ipv4Addr, TcpListener, TcpStream};
use std::path::Path;
use std::sync::atomic::Ordering;
use std::time::Instant;

use common::{Folder, PATIENCE, TAKEN, asked, run};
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
