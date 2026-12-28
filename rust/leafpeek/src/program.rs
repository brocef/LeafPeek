//! From the words behind `leafpeek` to the command that they name. Follows `main` in `leafpeek/cli.py`.

use telling::logs::Record;

use crate::around::{Around, Ended};
use crate::{doctor, elsewhere, events, items, own_plugins, pages, price, read, recording, recordings, rules, served, words};

/// The version that is printed and written into recordings.
pub const VERSION: &str = env!("CARGO_PKG_VERSION");

/// What a double click on `leafpeek.exe` starts.
const CLICKED: [&str; 2] = ["run", "--overlay"];

/// Whether the player clicked the program instead of naming a command: there is no word, and its window on Windows is its own. In a terminal that is open anyway,
/// and on a Mac, no word asks for the help.
pub fn is_clicked(words: &[String], alone: bool) -> bool {
    words.is_empty() && alone
}

/// Whether the window stays open until the player presses Return: after an error in a window that would close with LeafPeek, as after a double click, since nobody
/// could read why it ended. Never for a plugin and for `host-process`, which other programs start: nobody would press Return there.
pub fn waits_for_return(words: &[String], code: i32, asked: bool, alone: bool) -> bool {
    let for_programs = matches!(words.first().map(String::as_str), Some(own_plugins::WORD | "host-process"));
    code != 0 && !asked && alone && !for_programs
}

/// Does what the words ask for, and gives the exit code. `width`: how many letters fit into a line of the terminal, for help.
pub fn main(given: &[String], width: usize, around: &Around) -> i32 {
    let errors = around.errors.clone();
    around.say_breaks(move |place| errors.line(Record::broke(place, None).text)); // until the command has a log
    // How LeafPeek starts the plugins that come with it. Nobody else needs these words, so no help names them
    if let [first, plugin, version] = given
        && first == own_plugins::WORD
    {
        around.goes_on_unheard();
        return own_plugins::serve(plugin, version, around);
    }
    let clicked = is_clicked(given, around.alone);
    let click = CLICKED.map(str::to_owned);
    let given = if clicked { &click } else { given };
    let program = words::program(VERSION);
    let given = match program.parse(given, width) {
        Ok(given) => given,
        Err(exit) => {
            (around.out.0)(&exit.output);
            (around.errors.0)(&exit.errors);
            return exit.code;
        }
    };
    if matches!(given.text("command"), Some("run" | "overlay" | "browser-share" | "browser-app" | "host-process" | "record")) {
        around.goes_on_unheard();
    }
    let done = match given.text("command") {
        None => {
            (around.out.0)(&crate::arguments::help(&program, width));
            Ok(0)
        }
        Some("run") => pages::run(&given, around, clicked),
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
