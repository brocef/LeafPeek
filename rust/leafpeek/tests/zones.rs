//! `leafpeek host-process` in the time zone that it is given (`TZ`), as a program of its own: the times that its player sees in the logs and in a session are of that
//! zone. Follows `tests/test_host_process_server.py`. Windows does not read zones by such names. The session is written by Node, which these tests need as the web work does.

#![cfg(unix)]
#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::io::Write;
use std::path::Path;
use std::process::{Child, Command, Stdio};
use std::sync::mpsc::{Receiver, channel};
use std::time::Instant;

use common::{Folder, PATIENCE, node};
use host::process::{message, read_message};
use types::Json;

/// Ended with the test, also when that fails.
struct Running(Child, Receiver<Json>);

impl Drop for Running {
    fn drop(&mut self) {
        _ = self.0.kill();
        _ = self.0.wait();
    }
}

fn command(folder: &Folder, zone: &str) -> Command {
    let mut command = Command::new(env!("CARGO_BIN_EXE_leafpeek")); // with the PATH of the test, in which Node is
    command.arg("host-process").arg(folder.0.join("player")).envs(system::keep_out::for_a_program()).env("TZ", zone);
    command.env("LEAFPEEK_DATA", folder.0.join("not used")).stdin(Stdio::piped()).stdout(Stdio::piped());
    command
}

impl Running {
    fn new(folder: &Folder, zone: &str) -> Self {
        let mut program = command(folder, zone).stderr(Stdio::null()).spawn().unwrap();
        let (mut stdout, (send, views)) = (program.stdout.take().unwrap(), channel());
        std::thread::spawn(move || {
            while let Ok(Some((kind, content))) = read_message(&mut stdout) {
                if kind == b'V' && send.send(Json::parse_bytes(&content).unwrap()).is_err() {
                    break;
                }
            }
        });
        Self(program, views)
    }

    fn send(&mut self, kind: u8, content: &[u8]) {
        self.0.stdin.as_mut().unwrap().write_all(&message(kind, content)).unwrap();
    }

    /// Sends the picture until the tracker's first button has this name.
    fn until_button(&mut self, name: &str, picture: &[u8]) {
        let end = Instant::now() + PATIENCE;
        loop {
            self.send(b'P', picture);
            let view = self.1.recv_timeout(end.saturating_duration_since(Instant::now())).unwrap_or_else(|_| panic!("no button {name}"));
            let plugins = view.get("plugins").and_then(Json::list).unwrap();
            let tracker = plugins.iter().find(|one| one.get("name").and_then(Json::text) == Some("progression_tracker")).unwrap();
            if tracker.get("panel").unwrap().written().contains(&format!("\"{name}\"")) {
                return;
            }
        }
    }
}

#[test]
fn a_player_s_times_are_in_the_time_zone_that_the_process_was_given() {
    if node().is_none() {
        return;
    }
    let picture = std::fs::read(Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/pictures/bar-level-000-own-windows.png")).unwrap();
    // One that nobody knows is UTC. The last is asked of the log alone: Node takes a zone that is written so for another one
    for (zone, offset) in [("Asia/Tokyo", "+0900"), ("Nowhere/Bad", "+0000"), ("AAA-14:00", "+1400")] {
        let folder = Folder::new();
        let mut running = Running::new(&folder, zone);
        running.until_button("Start session", &picture);
        running.send(b'M', br#"{"type": "click", "plugin": "progression_tracker", "id": "Start session"}"#);
        running.until_button("Pause", &picture);
        drop(running.0.stdin.take());
        assert_eq!(running.0.wait().unwrap().code(), Some(0));
        let read = |name: &str| std::fs::read_to_string(folder.0.join("player").join(name)).unwrap();
        let log = read("logs/core.log");
        assert!(!log.is_empty() && log.lines().all(|line| line.split(' ').nth(2) == Some(offset)), "{zone}: {log}");
        let session = Json::parse(&read("plugin-data/progression_tracker/current.json")).unwrap();
        let started = session.get("started").and_then(Json::text).unwrap();
        assert!(zone.starts_with("AAA") || started.ends_with(&format!("{}:{}", &offset[..3], &offset[3..])), "{zone}: {started}");
    }
}

/// Such a process would run and write no log at all. The last is wrong in summer alone.
#[test]
fn a_time_zone_a_day_from_utc_stops_the_start_before_anything_is_made() {
    for zone in ["XXX-24", "XXX+24:30", "AAA0BBB-24,M1.1.0,M12.5.0"] {
        let folder = Folder::new();
        let done = command(&folder, zone).stdin(Stdio::null()).output().unwrap();
        let said = String::from_utf8(done.stderr).unwrap();
        assert_eq!((done.status.code(), done.stdout.len(), said.lines().count()), (Some(2), 0, 1), "{zone}: {said}");
        assert!(said.contains("TZ") && !folder.0.join("player").exists(), "{zone}: {said}");
    }
}
