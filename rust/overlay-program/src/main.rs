//! `leafpeek-overlay`, as it is started. Everything else is in the library part, so that tests can start it with a made-up computer.

use overlay_program::{computer, start};

fn main() {
    let around = computer::around();
    let words: Result<Vec<String>, _> = std::env::args_os().skip(1).map(std::ffi::OsString::into_string).collect();
    let code = match words {
        Ok(words) => start::main(&words, &around),
        Err(_) => {
            around.errors.line("leafpeek-overlay: error: one of the words is not valid Unicode");
            2
        }
    };
    if start::waits_for_return(code, around.is_asked(), around.alone) {
        around.wait_for_return();
    }
    std::process::exit(code);
}
