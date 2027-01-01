//! What the page's worker calls (`web/library/src/reader/rust.ts`), and what it gives.
//!
//! WebAssembly and JavaScript share the program's memory, and only numbers go from one to the other. So for each call the worker
//! 1. asks for room (`page_room`) and writes there what it gives: a picture's bytes, or text as UTF-8;
//! 2. makes the call, which says how many bytes the answer has;
//! 3. asks `page_went_well`, and takes the answer from where `page_answer` says. When the call failed, the answer is why, in words.
//!
//! A picture that the browser copies here by itself has a room of its own (`page_picture_room`), since other calls are made while it does.
//!
//! The room and the answer belong to this program all the time. Rust follows no address that JavaScript gave, and nothing has to be freed by it.
//!
//! **When the program breaks in the middle of a call,** WebAssembly ends the call at once and cleans nothing up: `catch_unwind` catches nothing here, and
//! whatever was borrowed stays borrowed. Afterwards the worker asks only for the files (`page_files`, `page_piece`), and then begins anew with another copy
//! of the program. So what those two need is never borrowed while LeafPeek works: the room is taken out for a call, and the files are apart from the page.
//! They can be had when the browser gives no more memory, too: some is held back for that (`page_free_spare`), and a file is not copied here.
//! JavaScript also puts the program's stack back to its beginning, which is why `build.rs` has `__stack_pointer` given out.
//!
//! **Why `unsafe` stands here** is said in `exports.rs`: for the names alone. No address is followed.
#![allow(unsafe_code)]

use std::cell::{Cell, RefCell};
use std::sync::Arc;
use std::thread::LocalKey;

use files::Memory;
use host::in_browser::KEPT_FORMAT;

use crate::page::{Page, Surroundings, changed_since, clear, file_back, look_at_file, walk};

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
    /// Where in the code the program broke, given in the same way: file, line and column. The call that it broke in ends with it.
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
    // A program for the web says nothing of a fault but "unreachable"; this gives JavaScript its place first. Its words stay here: they can hold a piece
    // of what was read from the game, such as a name, and what JavaScript gets reaches the page's log
    types::broke::hear(|place| broke(place.as_ptr(), place.len()));
    let around = Surroundings { steady: Arc::new(|| now() / 1000.0), date: Arc::new(date), ahead: Arc::new(ahead), console: Arc::new(told) };
    let files = FILES.with(Arc::clone);
    #[cfg(feature = "development")]
    return Page::for_development(files, around);
    #[cfg(not(feature = "development"))]
    Page::new(files, around)
}

thread_local! {
    /// What is given and what is answered have to stay where they are between two calls. They are apart from the page, as the
    /// files are.
    static ROOM: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };
    static PICTURE_ROOM: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };
    static ANSWER: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };
    /// Where the last answer begins: in `ANSWER`, or in a file.
    static ANSWER_AT: Cell<*const u8> = const { Cell::new(std::ptr::null()) };
    static WELL: Cell<bool> = const { Cell::new(true) };
    /// After a fault the page itself stays closed, and what LeafPeek had written by then can still be taken from here.
    static FILES: Arc<Memory> = {
        SPARE.with(|_| ()); // it is held back from now on
        Arc::new(Memory::new(date))
    };
    /// Enough to list as many files as a browser keeps (`MOST_KEPT` in keeping.ts), and to find each.
    static SPARE: RefCell<Vec<u8>> = RefCell::new(Vec::with_capacity(4_000_000));
    static PAGE: RefCell<Page> = RefCell::new(page());
}

fn answered(answer: Result<Vec<u8>, String>) -> usize {
    WELL.set(answer.is_ok());
    let bytes = answer.unwrap_or_else(String::into_bytes);
    let length = bytes.len();
    ANSWER_AT.set(bytes.as_ptr());
    ANSWER.set(bytes);
    length
}

type Room = LocalKey<RefCell<Vec<u8>>>;

/// Does something with what stands in the room. Meanwhile the room is empty and free, so that a call that breaks leaves it so.
fn with<T>(room: &'static Room, work: impl FnOnce(&[u8]) -> T) -> T {
    let given = room.take();
    let done = work(&given);
    room.set(given); // the next picture needs as much
    done
}

fn with_the_room<T>(work: impl FnOnce(&[u8]) -> T) -> T {
    with(&ROOM, work)
}

fn room_for(its: &'static Room, bytes: usize) -> *mut u8 {
    let mut room = its.take(); // the browser can refuse the memory, and then this call ends right there
    if room.capacity() < bytes {
        room = Vec::new(); // the old room goes before the new one is asked for
        room.reserve_exact(bytes);
    }
    room.resize(bytes, 0);
    let at = room.as_mut_ptr();
    its.set(room);
    at
}

/// Room for so many bytes, and where it is. Any call can move the memory as a whole, so the worker looks at `memory.buffer` anew after each one.
#[unsafe(no_mangle)]
pub extern "C" fn page_room(bytes: usize) -> *mut u8 {
    room_for(&ROOM, bytes)
}

/// Room for a picture that the browser copies. It stays where it is until this or `page_forget_room` is called again.
#[unsafe(no_mangle)]
pub extern "C" fn page_picture_room(bytes: usize) -> *mut u8 {
    room_for(&PICTURE_ROOM, bytes)
}

/// The picture's room goes. Nothing may be written there any more.
#[unsafe(no_mangle)]
pub extern "C" fn page_forget_room() {
    PICTURE_ROOM.take();
}

/// The program broke, perhaps because its memory is full: from now on what was held back is there for `page_files` and `page_piece`.
#[unsafe(no_mangle)]
pub extern "C" fn page_free_spare() {
    SPARE.take();
}

/// Where the last answer is.
#[unsafe(no_mangle)]
pub extern "C" fn page_answer() -> *const u8 {
    ANSWER_AT.get()
}

/// 0 when the last call failed.
#[unsafe(no_mangle)]
pub extern "C" fn page_went_well() -> u32 {
    WELL.get().into()
}

/// The call that stands in the room (`Page::call`).
#[unsafe(no_mangle)]
pub extern "C" fn page_call() -> usize {
    answered(with_the_room(|room| PAGE.with(|page| page.borrow_mut().call(room))).map(String::into_bytes))
}

/// What a plugin that is shut in said: its text stands in the room, as it came (`Page::heard`). In a call of `page_call` it would be written as JSON once more.
#[unsafe(no_mangle)]
pub extern "C" fn page_heard(channel: u32) -> usize {
    answered(with_the_room(|text| PAGE.with(|page| page.borrow().heard(channel.into(), text))).map(String::into_bytes))
}

/// What such a plugin wants of its files (`Page::file_heard`): in the room stands its text, `length` bytes long, and then what is to be written, at most 1 MB.
#[unsafe(no_mangle)]
pub extern "C" fn page_file_heard(channel: u32, length: usize) -> usize {
    answered(with_the_room(|given| PAGE.with(|page| page.borrow().file_heard(channel.into(), given, length))).map(String::into_bytes))
}

/// A plugin's file that the player chose (`Page::plugin_file`): in the room stands a text, `length` bytes long, and then the file, at most 2 MB. Without a text it is only looked at.
#[unsafe(no_mangle)]
pub extern "C" fn page_plugin_file(length: usize) -> usize {
    answered(with_the_room(|given| PAGE.with(|page| page.borrow().plugin_file(given, length))).map(String::into_bytes))
}

/// A step with the picture that stands in the room.
#[unsafe(no_mangle)]
pub extern "C" fn page_picture(width: usize, height: usize) -> usize {
    answered(with_the_room(|room| PAGE.with(|page| page.borrow().picture(room, width, height))).map(String::into_bytes))
}

/// A step with the picture that the browser copied into the picture's room.
#[unsafe(no_mangle)]
pub extern "C" fn page_picture_copied(width: usize, height: usize) -> usize {
    answered(with(&PICTURE_ROOM, |room| PAGE.with(|page| page.borrow().picture_copied(room, width, height))).map(String::into_bytes))
}

/// The same with the bytes as the browser holds them. How they lie stands in the other room (`described` in page.rs).
#[unsafe(no_mangle)]
pub extern "C" fn page_picture_as_it_is() -> usize {
    answered(with(&PICTURE_ROOM, |bytes| with_the_room(|how| PAGE.with(|page| page.borrow().picture_as_it_is(how, bytes)))).map(String::into_bytes))
}

/// How far that would be off the picture that was read last (`Page::off_the_last`). Nothing is read.
#[unsafe(no_mangle)]
pub extern "C" fn page_off_the_last() -> usize {
    answered(with(&PICTURE_ROOM, |bytes| with_the_room(|how| PAGE.with(|page| page.borrow().off_the_last(how, bytes)))).map(String::into_bytes))
}

/// The pixels of the picture that was read last: red, green, blue and opacity.
#[unsafe(no_mangle)]
pub extern "C" fn page_last_picture() -> usize {
    answered(PAGE.with(|page| page.borrow().last_picture()))
}

/// The next request of the Development plugin (`Page::handed_out`), and nothing when none waits.
#[cfg(feature = "development")]
#[unsafe(no_mangle)]
pub extern "C" fn page_handed_out() -> usize {
    answered(PAGE.with(|page| Ok(page.borrow().handed_out())))
}

/// The number of what LeafPeek keeps in a browser (`KEPT_FORMAT`).
#[unsafe(no_mangle)]
pub extern "C" fn page_format() -> i32 {
    i32::try_from(KEPT_FORMAT).unwrap_or(i32::MAX)
}

/// The list of LeafPeek's files, and the number of the folder's last change (`walk` in page.rs).
#[unsafe(no_mangle)]
pub extern "C" fn page_files() -> usize {
    answered(Ok(FILES.with(|files| walk(files)).into_bytes()))
}

/// Which parts have changed since the folder had this number, of the file whose path stands in the room (`changed_since` in page.rs). JavaScript's numbers are exact far beyond any that the
/// folder comes to.
#[unsafe(no_mangle)]
pub extern "C" fn page_changed(version: f64) -> usize {
    answered(with_the_room(|path| FILES.with(|files| changed_since(files, &String::from_utf8_lossy(path), version as u64))).map(String::into_bytes))
}

/// What the file whose path stands in the room holds from `at` to the end of its piece of 64 KB: nothing at the file's end. The answer is the piece itself, where it lies: until the next call
/// nothing changes it.
#[unsafe(no_mangle)]
pub extern "C" fn page_piece(at: usize) -> usize {
    let held = |bytes: &[u8]| (bytes.as_ptr(), bytes.len());
    match with_the_room(|path| FILES.with(|files| look_at_file(files, &String::from_utf8_lossy(path), at, held))) {
        Ok((at, length)) => {
            WELL.set(true);
            ANSWER_AT.set(at);
            length
        }
        Err(why) => answered(Err(why)),
    }
}

/// Takes in a piece of a file of `size` bytes, from `at` on: in the room stands the file's path, `length` bytes long, and then the piece. The room keeps its size, so no piece has more than
/// 1 MB. The file takes its place with its last piece, and an old one stays until then (`Memory::take`).
#[unsafe(no_mangle)]
pub extern "C" fn page_take(length: usize, size: usize, at: usize) -> usize {
    answered(with_the_room(|room| FILES.with(|files| file_back(files, room, length, size, at))).map(|()| Vec::new()))
}

/// For a test alone: changes a file as LeafPeek does while it runs (`tried` in page.rs). In the room stands the file's path, `length` bytes long, and then the new bytes or the new name.
#[cfg(feature = "tried")]
#[unsafe(no_mangle)]
pub extern "C" fn page_tried(how: u32, length: usize) -> usize {
    answered(with_the_room(|room| FILES.with(|files| crate::page::tried(files, how, room, length))).map(|()| Vec::new()))
}

/// Gives back what came of a file that is not finished. Whoever sends one calls this when it ends before the last piece.
#[unsafe(no_mangle)]
pub extern "C" fn page_let_go() {
    FILES.with(|files| files.let_go());
}

/// Empties the folder.
#[unsafe(no_mangle)]
pub extern "C" fn page_clear() -> usize {
    answered(FILES.with(|files| clear(files)).map(|()| Vec::new()))
}
