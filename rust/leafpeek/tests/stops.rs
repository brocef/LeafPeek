//! Every command that runs until it is stopped listens for Ctrl+C, and ends in order at it. The player presses it at the very moment from which the command
//! listens: one that never listens does not end, and the test says so.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::io::{self, BufReader};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};

use common::{Folder, Given, run_on};
use look::Face;
use system::{Canvas, Event, GameWindow, Shape, StopRequests};

struct AtOnce;

impl StopRequests for AtOnce {
    fn handle(&self, asked: &'static AtomicBool) -> io::Result<()> {
        asked.store(true, Ordering::SeqCst);
        Ok(())
    }

    fn ignore(&self) -> io::Result<()> {
        Ok(())
    }
}

/// Draws nothing.
struct Blank;

impl Canvas for Blank {
    fn show(&mut self, _: &GameWindow, _: &[Shape]) {}

    fn hide(&mut self) {}

    fn wait(&mut self, _: std::time::Duration, _: &mut dyn FnMut(Event)) {}

    fn close(&mut self) {}

    fn measure(&mut self, text: &str, size: f64, _: Face, _: u16, _: f64) -> f64 {
        text.chars().count() as f64 * size * 0.6
    }

    fn pointer(&self) -> Option<(f64, f64)> {
        None
    }
}

/// Runs the command, whose standard input stays open, and gives its exit code and what it printed.
fn stopped(folder: &Folder, words: &[&str]) -> (i32, String) {
    let (input, open) = io::pipe().unwrap();
    let run = run_on(&folder.0, words, Given { input: Box::new(BufReader::new(input)), overlay: || Ok(Box::new(Blank)), stops: Arc::new(AtOnce), ..Given::default() });
    let code = run.ended.join().unwrap_or_else(|_| panic!("{words:?} does not hear Ctrl+C"));
    drop(open);
    (code, run.lines.iter().collect())
}

#[test]
fn every_command_that_runs_until_it_is_stopped_hears_ctrl_c() {
    for words in [
        &["run", "--port", "0"][..],
        &["run", "--overlay", "--port", "0"],
        &["overlay"],
        &["overlay", "--page", "https://example.org", "--port", "0"],
        &["browser-share", "--port", "0"],
        &["browser-app", "--share", "127.0.0.1:9", "--port", "0"],
        &["browser-check", "--port", "0"],
        &["read"],
        &["events"],
    ] {
        let (code, said) = stopped(&Folder::new(), words);
        // The check has nothing to tell of when no picture came
        assert_eq!(code, i32::from(words[0] == "browser-check"), "{words:?}: {said}");
        assert_eq!(said.ends_with("\nstopped.\n"), ["read", "events"].contains(&words[0]), "{words:?}: {said}");
    }
}

#[test]
fn the_host_process_hears_a_request_to_stop_while_its_input_is_open() {
    let folder = Folder::new();
    let player = folder.0.join("player").display().to_string();
    assert_eq!(stopped(&folder, &["host-process", &player]).0, 130, "as in Python");
}

#[test]
fn ctrl_c_ends_a_recording_properly() {
    let folder = Folder::new();
    let (code, said) = stopped(&folder, &["record", "seen"]);
    let last = said.lines().last().unwrap_or_default();
    assert!(code == 0 && last.starts_with("saved ") && last.ends_with("seen"), "{said}");
    let entries = std::fs::read_to_string(folder.0.join("recordings/seen/recording.jsonl")).unwrap();
    assert!(entries.starts_with(r#"{"type": "header""#) && entries.ends_with('\n'), "{entries}");
}
