//! `leafpeek-dev plugin <name>`: a Rust plugin as a program of its own, which any host can start, Python's too (`tests/test_answers_host_plugins.py`).

use std::io;
use std::sync::Arc;
use std::time::{Instant, SystemTime};

use files::Disk;
use market::analyzer::Analyzer;
use plugin::{Around, Runner};
use telling::logs::Moment;
use tracker::{Outside, Progression};

/// The plugins that `run` knows.
pub const NAMES: [&str; 4] = ["debugger", "market_analyzer", "party_quester", "progression_tracker"];

/// Seconds since 1970. A test can write them into the file that LEAFPEEK_TEST_CLOCK names, as for the plugins in Python (`tests/clock/sitecustomize.py`).
fn clock() -> f64 {
    let played = std::env::var_os("LEAFPEEK_TEST_CLOCK").and_then(|file| std::fs::read_to_string(file).ok()?.trim().parse().ok());
    played.unwrap_or_else(|| SystemTime::UNIX_EPOCH.elapsed().map_or(0.0, |since| since.as_secs_f64()))
}

pub fn run(name: &str) -> Result<(), String> {
    let begun = Instant::now();
    let around = Around { steady: Box::new(move || begun.elapsed().as_secs_f64()), clock: Box::new(clock), files: Arc::new(Disk), log: Box::new(|line| eprintln!("{line}")) };
    let (input, output) = (io::stdin().lock(), io::stdout().lock());
    // The time zone is the computer's in the program `leafpeek`; here it is UTC
    let date = Arc::new(|| Moment { seconds: clock(), offset: 0 }.iso());
    let ended = match name {
        "debugger" => Runner::new(debugger::Debugger::default(), around).serve(input, output),
        "party_quester" => Runner::new(quester::PartyQuester::new(false), around).serve(input, output),
        "progression_tracker" => Runner::new(Progression::new(Outside { date, web_page: false }), around).serve(input, output),
        "market_analyzer" => Runner::new(Analyzer::new(std::rc::Rc::new(clock)), around).serve(input, output),
        _ => return Err(format!("there is no plugin {name} in Rust")),
    };
    ended.map_err(|error| error.to_string())
}
