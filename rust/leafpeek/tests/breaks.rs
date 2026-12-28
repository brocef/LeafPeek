//! What is told when LeafPeek itself breaks off. In a program of its own, since what hears of it is one for the whole program.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};

use common::{Folder, Given, PATIENCE, run_on, when};

#[test]
fn a_break_is_in_the_log_with_its_place_and_without_its_words_and_one_of_the_main_loop_ends_leafpeek_in_order() {
    let (folder, breaks) = (Folder::new(), Arc::new(AtomicBool::new(false)));
    let asked = breaks.clone();
    // Only the main loop pauses so
    let pause = move |seconds| {
        assert!(!asked.load(Ordering::SeqCst), "SomePlayer sells a sword");
        std::thread::sleep(std::time::Duration::from_secs_f64(seconds));
    };
    let given = Given { hear_breaks: |say| types::broke::hear(say), pause: Some(Arc::new(pause)), ..Given::default() };
    let run = run_on(&folder.0, &["run", "--port", "0"], given);
    run.lines.recv_timeout(PATIENCE).unwrap();
    run.lines.recv_timeout(PATIENCE).unwrap();
    let log = || std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap_or_default();
    // Some thread breaks, twice at one place
    for _ in 0..2 {
        std::thread::Builder::new().name("some thread".to_owned()).spawn(|| panic!("SomePlayer sells a shield")).unwrap().join().unwrap_err();
    }
    when("the break is not in the log", || log().contains("(Thread: some thread)").then_some(()));
    breaks.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 1);
    let (log, errors) = (log(), run.errors.lock().unwrap().clone());
    assert_eq!(log.matches("(Thread: some thread)").count(), 1, "{log}");
    assert_eq!(log.matches(" CRITICAL host.logs: LeafPeek broke at leafpeek/tests/breaks.rs:").count(), 2, "{log}");
    let place = |part: &str| log.find(part).unwrap_or_else(|| panic!("{part:?} is not in the log: {log}"));
    assert!(place("LeafPeek's own loop ended, since it broke at leafpeek/tests/breaks.rs:") < place("host.host: LeafPeek shut down"), "{log}");
    assert!(errors.ends_with("LeafPeek had a fault, so it has shut down. Start it again. Its log says where the fault is.\n"), "{errors}");
    assert!(!log.contains("SomePlayer") && !errors.contains("SomePlayer"), "{errors}{log}");
}
