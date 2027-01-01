//! `leafpeek-dev plugin <name>`: a Rust plugin as a program of its own, as `host-process` starts it (process.rs).

use std::io;
use std::sync::Arc;
use std::time::{Instant, SystemTime};

use files::Disk;
use market::analyzer::Analyzer;
use plugin::{Around, Runner};

/// The plugins that `run` knows. The others are files for Node (`plugins/`).
pub const NAMES: [&str; 1] = ["market_analyzer"];

/// All that come with LeafPeek, also those that are files.
pub const ALL: [&str; 4] = ["debugger", "market_analyzer", "party_quester", "progression_tracker"];

/// Seconds since 1970.
fn clock() -> f64 {
    SystemTime::UNIX_EPOCH.elapsed().map_or(0.0, |since| since.as_secs_f64())
}

pub fn run(name: &str) -> Result<(), String> {
    let begun = Instant::now();
    let around = Around { steady: Box::new(move || begun.elapsed().as_secs_f64()), clock: Box::new(clock), files: Arc::new(Disk), log: Box::new(|line| eprintln!("{line}")) };
    let (input, output) = (io::stdin().lock(), io::stdout().lock());
    let ended = match name {
        "market_analyzer" => Runner::new(Analyzer::new(std::rc::Rc::new(clock)), around).serve(input, output),
        _ => return Err(format!("there is no plugin {name} in Rust")),
    };
    ended.map_err(|error| error.to_string())
}
