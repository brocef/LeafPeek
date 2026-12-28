//! From the words behind `leafpeek` to the command that they name. Follows `main` in `leafpeek/cli.py`.

use crate::around::{Around, Ended};
use crate::{doctor, elsewhere, events, items, own_plugins, pages, price, read, recording, recordings, rules, served, words};

/// The version that is printed and written into recordings.
pub const VERSION: &str = env!("CARGO_PKG_VERSION");

/// Does what the words ask for, and gives the exit code. `width`: how many letters fit into a line of the terminal, for help.
pub fn main(given: &[String], width: usize, around: &Around) -> i32 {
    // How LeafPeek starts the plugins that come with it. Nobody else needs these words, so no help names them
    if let [first, plugin] = given
        && first == own_plugins::WORD
    {
        return own_plugins::serve(plugin, around);
    }
    let program = words::program(VERSION);
    let given = match program.parse(given, width) {
        Ok(given) => given,
        Err(exit) => {
            (around.out.0)(&exit.output);
            (around.errors.0)(&exit.errors);
            return exit.code;
        }
    };
    let done = match given.text("command") {
        None => {
            (around.out.0)(&crate::arguments::help(&program, width));
            Ok(0)
        }
        Some("run") => pages::run(&given, around),
        Some("overlay") => elsewhere::run(&given, around),
        Some("browser-share") => pages::browser_share(&given, around),
        Some("browser-app") => pages::browser_app(&given, around),
        Some("browser-check") => pages::browser_check(&given, around),
        Some("doctor") => doctor::run(&given, around),
        Some("items") => items::run(&given, around),
        Some("check-rules") => rules::run(&given, around),
        Some("price") => price::run(&given, around),
        Some("record") => recordings::record(&given, around),
        Some("recording") => recording::run(&given, around),
        Some("read") => read::run(&given, around),
        Some("events") => events::run(&given, around),
        Some("host-process") => served::run(&given, around),
        Some(other) => Err(Ended(format!("leafpeek {other}: this version of LeafPeek cannot do this yet"))),
    };
    done.unwrap_or_else(|Ended(why)| {
        around.errors.line(why);
        1
    })
}
