//! `leafpeek host-process` uses no items but those that its own player's host learned: neither those of the computer it runs on, nor another player's. A server starts one such
//! process for each player. Follows a test of `tests/test_host_process.py`.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::io::Write;
use std::path::Path;
use std::process::{Child, Command, Stdio};
use std::sync::mpsc::channel;
use std::time::Instant;

use common::{Folder, PATIENCE};
use host::process::{message, read_message};
use types::Json;

/// Ended with the test, also when that fails.
struct Running(Child);

impl Drop for Running {
    fn drop(&mut self) {
        _ = self.0.kill();
        _ = self.0.wait();
    }
}

/// The lists of learned items lie damaged wherever somebody else's could be, so a host that reads one says so in its log: at the start when it learns into that folder, which also moves the
/// damaged list aside, and at the first inventory from a browser when it only reads there.
#[test]
fn a_player_s_host_never_reads_the_items_learned_on_the_computer_it_runs_on() {
    let folder = Folder::new();
    let others = ["items", "data/items", "data/browser-app/items", "other-player/items"];
    for elsewhere in others {
        std::fs::create_dir_all(folder.0.join(elsewhere)).unwrap();
        std::fs::write(folder.0.join(elsewhere).join("seen.json"), "damaged").unwrap();
    }
    let mut program = Command::new(env!("CARGO_BIN_EXE_leafpeek"));
    program.arg("host-process").arg(folder.0.join("player")).arg("--browser").envs(system::keep_out::for_a_program()).env("LEAFPEEK_DATA", folder.0.join("data"));
    let mut running = Running(program.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().unwrap());
    let (mut stdout, (send, views)) = (running.0.stdout.take().unwrap(), channel());
    std::thread::spawn(move || {
        while let Ok(Some((kind, content))) = read_message(&mut stdout) {
            if kind == b'V' && send.send(Json::parse_bytes(&content).unwrap()).is_err() {
                break;
            }
        }
    });
    let picture = std::fs::read(Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/pictures/story-panels-003-own-mac.png")).unwrap();
    let read = |view: &Json| view.get("areas").and_then(|areas| areas.get("inventory")).is_some();
    let begun = Instant::now();
    loop {
        running.0.stdin.as_mut().unwrap().write_all(&message(b'P', &picture)).unwrap();
        if read(&views.recv_timeout(PATIENCE).unwrap()) {
            break;
        }
        assert!(begun.elapsed() < PATIENCE, "no inventory is read");
    }
    drop(running.0.stdin.take());
    assert_eq!(running.0.wait().unwrap().code(), Some(0));
    let log = std::fs::read_to_string(folder.0.join("player/logs/core.log")).unwrap();
    assert!(log.contains(" started\n") && !log.contains("items learned") && !log.contains("damaged") && !log.contains("cannot be learned"), "{log}");
    for elsewhere in others {
        let left: Vec<_> = std::fs::read_dir(folder.0.join(elsewhere)).unwrap().map(|entry| entry.unwrap().file_name()).collect();
        assert_eq!(left, ["seen.json"], "{elsewhere}");
        assert_eq!(std::fs::read_to_string(folder.0.join(elsewhere).join("seen.json")).unwrap(), "damaged", "{elsewhere}");
    }
}
