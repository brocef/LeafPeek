//! `leafpeek run` from its start to its end, with a made game, a folder of its own, and the plugins as programs. No window opens and nothing of the screen is
//! read.

#![cfg(unix)]
#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::net::{Ipv4Addr, TcpListener, TcpStream};
use std::sync::atomic::Ordering;
use std::time::Instant;

use common::{Folder, PATIENCE, asked, run};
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
    assert!(
        errors.starts_with(&format!("LeafPeek cannot show its page on port {port}: Address already in use. Another program, perhaps another LeafPeek, is using it;")),
        "{errors}"
    );
    assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 0);
}
