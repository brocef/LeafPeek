//! `leafpeek`, as it is started. It stays a program of the console on Windows too: what it prints, and Ctrl+C, belong to it.

use commands::{computer, program};

fn main() {
    let around = computer::around();
    // A changed name would lead to another folder, and one that is no text could not be hidden where LeafPeek hides folders from the player
    let words: Result<Vec<String>, _> = std::env::args_os().skip(1).map(std::ffi::OsString::into_string).collect();
    let Ok(words) = words else {
        around.errors.line("leafpeek: error: one of the words is not valid Unicode");
        std::process::exit(2);
    };
    let code = program::main(&words, computer::width(), &around);
    // After a double click, nobody could read why it ends, or what a command printed
    if code != 0 && !around.is_asked() && around.alone {
        around.wait_for_return();
    }
    std::process::exit(code);
}
