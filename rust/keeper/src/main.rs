//! `leafpeek-keeper`, as it is started.

use commands::computer;

fn main() {
    let around = computer::around();
    let words: Result<Vec<String>, _> = std::env::args_os().skip(1).map(std::ffi::OsString::into_string).collect();
    let Ok(words) = words else {
        around.errors.line("leafpeek-keeper: one of the words is not valid Unicode");
        std::process::exit(1);
    };
    std::process::exit(keeper::run(&words, &around));
}
