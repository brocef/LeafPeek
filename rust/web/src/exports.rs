//! What a worker calls, and the one thing that it gives: its clock.
//!
//! WebAssembly and JavaScript share the program's memory, and only numbers go from one to the other. So the worker
//! 1. asks for room (`leafpeek_room`) and writes the picture's bytes there,
//! 2. calls `leafpeek_read`, which says how many bytes the answer has,
//! 3. and takes them from where `leafpeek_answer` says, as UTF-8.
//!
//! The room and the answer belong to this program all the time. Rust follows no address that JavaScript gave, and nothing has to be freed by it.
//!
//! **Why `unsafe` stands here:** for Rust, a function under a fixed name is unsafe, since two of the same name would be mixed up, and so is a
//! function from outside, since nobody checks its arguments. There is no other unsafe thing in this module: no address is followed.
#![allow(unsafe_code)]

use std::cell::RefCell;

use picture::LetterSet;

use crate::reading::{Form, How, Reader};

#[cfg(target_arch = "wasm32")]
#[link(wasm_import_module = "worker")]
unsafe extern "C" {
    /// The worker's `performance.now()`, in milliseconds. WebAssembly has no clock of its own.
    safe fn now() -> f64;
}

/// Off the web, where this module is only built and tested.
#[cfg(not(target_arch = "wasm32"))]
fn now() -> f64 {
    0.0
}

#[derive(Default)]
struct Held {
    room: Vec<u8>,
    answer: String,
    reader: Reader,
}

thread_local! {
    /// The picture and the answer have to stay where they are between two calls, so they cannot be arguments.
    static HELD: RefCell<Held> = RefCell::default();
}

/// Room for this many bytes, and where it is. It is the same place as before as long as the number is the same. Any call can move the memory as a
/// whole, so the worker looks at `memory.buffer` anew after each one.
#[unsafe(no_mangle)]
pub extern "C" fn leafpeek_room(bytes: usize) -> *mut u8 {
    HELD.with_borrow_mut(|held| {
        if held.room.len() != bytes {
            held.room = vec![0; bytes];
        }
        held.room.as_mut_ptr()
    })
}

/// Reads the picture in the room and gives the length of the answer in bytes.
///
/// `form`: 3 for blue, green, red; 4 for red, green, blue and opacity, as a canvas has them. `browser`: not 0 when a browser's screen sharing sent
/// the picture. `windows`: not 0 for the letters of Windows, 0 for those of CrossOver on a Mac. `remember`: 0 works everything out anew, 1
/// remembers answers from one picture to the next, 2 forgets the earlier ones first.
#[unsafe(no_mangle)]
pub extern "C" fn leafpeek_read(height: usize, width: usize, form: u32, browser: u32, windows: u32, remember: u32) -> usize {
    HELD.with_borrow_mut(|held| {
        let form = match form {
            3 => Some(Form::Bgr),
            4 => Some(Form::Rgba),
            _ => None,
        };
        let letters = if windows == 0 { LetterSet::Crossover } else { LetterSet::Windows };
        let how = How { browser: browser != 0, letters, remember: remember != 0 };
        if remember == 2 {
            held.reader.forget();
        }
        held.answer = held.reader.read(&held.room, (height, width), form, how, &now);
        held.answer.len()
    })
}

/// Where the last answer is.
#[unsafe(no_mangle)]
pub extern "C" fn leafpeek_answer() -> *const u8 {
    HELD.with_borrow(|held| held.answer.as_ptr())
}

/// From now on looks for the panels whose names stand in the room, as a JSON list in UTF-8, and gives the length of the answer: `{}`, or
/// `{"failed": why}`. For developers only.
#[cfg(feature = "proof")]
#[unsafe(no_mangle)]
pub extern "C" fn leafpeek_panels() -> usize {
    HELD.with_borrow_mut(|held| {
        let names = serde_json::from_slice::<Vec<String>>(&held.room).map_err(|error| error.to_string());
        held.answer = match names.and_then(|names| crate::reading::panels_named(Some(&names))) {
            Ok(panels) => {
                held.reader.panels = panels;
                "{}".to_string()
            }
            Err(why) => serde_json::json!({ "failed": why }).to_string(),
        };
        held.answer.len()
    })
}

/// Compares the line of a book of single functions that stands in the room, as UTF-8, and gives the length of the answer. For developers only.
#[cfg(feature = "proof")]
#[unsafe(no_mangle)]
pub extern "C" fn leafpeek_compare() -> usize {
    HELD.with_borrow_mut(|held| {
        let found = std::str::from_utf8(&held.room).map_err(|error| error.to_string()).and_then(crate::proof::compare);
        held.answer = found.map_or_else(|why| serde_json::json!({ "failed": why }).to_string(), |found| found.written());
        held.answer.len()
    })
}
