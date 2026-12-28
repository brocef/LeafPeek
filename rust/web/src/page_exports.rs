//! What the page's worker calls (`web/library/src/reader/rust.ts`), and what it gives.
//!
//! WebAssembly and JavaScript share the program's memory, and only numbers go from one to the other. So for each call the worker
//! 1. asks for room (`page_room`) and writes there what it gives: a picture's bytes, or text as UTF-8;
//! 2. makes the call, which says how many bytes the answer has;
//! 3. asks `page_went_well`, and takes the answer from where `page_answer` says. When the call failed, the answer is why, in words.
//!
//! The room and the answer belong to this program all the time. Rust follows no address that JavaScript gave, and nothing has to be freed by it.
//!
//! **Why `unsafe` stands here** is said in `exports.rs`: for the names alone. No address is followed.
#![allow(unsafe_code)]

use std::cell::{Cell, RefCell};
use std::sync::Arc;

use files::Memory;
use host::in_browser::KEPT_FORMAT;

use crate::page::{Page, Surroundings, file_back, read_file, walk};

#[cfg(target_arch = "wasm32")]
#[link(wasm_import_module = "worker")]
unsafe extern "C" {
    /// `performance.now()`, in milliseconds.
    safe fn now() -> f64;
    /// `Date.now()`, in milliseconds since 1970.
    safe fn date() -> f64;
    /// Minutes that the wall clock is ahead of UTC at this moment.
    safe fn ahead(moment: f64) -> i32;
    /// Writes a line into the worker's console: 0 for `log`, 1 for `warn`, 2 for `error`. The text is so many bytes of UTF-8 at this address. JavaScript
    /// copies it before it returns.
    safe fn say(how: u32, at: *const u8, bytes: usize);
    /// Why the program broke, given in the same way. The call that it broke in ends with it.
    safe fn broke(at: *const u8, bytes: usize);
}

/// Off the web, where this module is only built.
#[cfg(not(target_arch = "wasm32"))]
mod nowhere {
    pub fn now() -> f64 {
        0.0
    }
    pub fn date() -> f64 {
        0.0
    }
    pub fn ahead(_moment: f64) -> i32 {
        0
    }
    pub fn say(_how: u32, _at: *const u8, _bytes: usize) {}
    pub fn broke(_at: *const u8, _bytes: usize) {}
}
#[cfg(not(target_arch = "wasm32"))]
use nowhere::{ahead, broke, date, now, say};

fn told(how: &str, line: &str) {
    let how = match how {
        "error" => 2,
        "warn" => 1,
        _ => 0,
    };
    say(how, line.as_ptr(), line.len());
}

fn page() -> Page {
    // A program for the web says nothing of a fault but "unreachable"; this gives JavaScript its words and its place first
    std::panic::set_hook(Box::new(|fault| {
        let why = format!("LeafPeek broke: {fault}");
        broke(why.as_ptr(), why.len());
    }));
    let around = Surroundings { steady: Arc::new(|| now() / 1000.0), date: Arc::new(date), ahead: Arc::new(ahead), console: Arc::new(told) };
    Page::new(FILES.with(Arc::clone), around)
}

thread_local! {
    /// What is given and what is answered have to stay where they are between two calls. They are apart from the page, as the
    /// files are.
    static ROOM: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };
    static ANSWER: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };
    static WELL: Cell<bool> = const { Cell::new(true) };
    /// After a fault the page itself stays closed, and what LeafPeek had written by then can still be taken from here.
    static FILES: Arc<Memory> = Arc::new(Memory::new(date));
    static PAGE: RefCell<Page> = RefCell::new(page());
}

fn answered(answer: Result<Vec<u8>, String>) -> usize {
    WELL.set(answer.is_ok());
    let bytes = answer.unwrap_or_else(String::into_bytes);
    let length = bytes.len();
    ANSWER.set(bytes);
    length
}

/// Room for so many bytes, and where it is. Any call can move the memory as a whole, so the worker looks at `memory.buffer` anew after each one.
#[unsafe(no_mangle)]
pub extern "C" fn page_room(bytes: usize) -> *mut u8 {
    ROOM.with_borrow_mut(|room| {
        room.resize(bytes, 0);
        room.as_mut_ptr()
    })
}

/// Where the last answer is.
#[unsafe(no_mangle)]
pub extern "C" fn page_answer() -> *const u8 {
    ANSWER.with_borrow(Vec::as_ptr)
}

/// 0 when the last call failed.
#[unsafe(no_mangle)]
pub extern "C" fn page_went_well() -> u32 {
    WELL.get().into()
}

/// The call that stands in the room (`Page::call`).
#[unsafe(no_mangle)]
pub extern "C" fn page_call() -> usize {
    answered(PAGE.with_borrow_mut(|page| ROOM.with_borrow(|room| page.call(room))).map(String::into_bytes))
}

/// A step with the picture that stands in the room.
#[unsafe(no_mangle)]
pub extern "C" fn page_picture(width: usize, height: usize) -> usize {
    answered(PAGE.with_borrow(|page| ROOM.with_borrow(|room| page.picture(room, width, height))).map(String::into_bytes))
}

/// The number of what LeafPeek keeps in a browser (`KEPT_FORMAT`).
#[unsafe(no_mangle)]
pub extern "C" fn page_format() -> i32 {
    i32::try_from(KEPT_FORMAT).unwrap_or(i32::MAX)
}

/// The list of LeafPeek's files.
#[unsafe(no_mangle)]
pub extern "C" fn page_files() -> usize {
    answered(Ok(FILES.with(|files| walk(files)).into_bytes()))
}

/// What the file holds whose path stands in the room.
#[unsafe(no_mangle)]
pub extern "C" fn page_file() -> usize {
    let path = ROOM.with_borrow(|room| String::from_utf8_lossy(room).into_owned());
    answered(FILES.with(|files| read_file(files, &path)))
}

/// Puts back a file: in the room stands its path, `length` bytes long, and then what it holds.
#[unsafe(no_mangle)]
pub extern "C" fn page_put_back(length: usize) -> usize {
    answered(FILES.with(|files| ROOM.with_borrow(|room| file_back(files, room, length))).map(|()| Vec::new()))
}
