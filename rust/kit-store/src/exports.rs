//! The one function that JavaScript calls. WebAssembly and JavaScript share the program's memory, and only numbers go from one to the other. What each call does stands in `program.rs`.

use std::cell::RefCell;

use crate::Program;

thread_local! {
    /// What a call leaves for the next one has to stay where it is, so it cannot be an argument.
    static HELD: RefCell<Program> = RefCell::default();
}

/// **Why `unsafe` stands here:** for Rust a function under a fixed name is unsafe, since two of the same name would be mixed up. This program has one, and no package in it has another `store`. There is nothing else unsafe in this package: the
/// function takes two numbers and gives one, room and answer belong to the program all the time, and Rust follows no address that JavaScript gave.
///
/// The allowance stands at this function and not at the top of the file, so that the compiler refuses a second one.
#[allow(unsafe_code)]
#[unsafe(no_mangle)]
pub extern "C" fn store(what: u32, bytes: usize) -> usize {
    HELD.with(|held| held.try_borrow_mut().map_or_else(|_| Program::is_busy(what), |mut held| held.does(what, bytes)))
}
