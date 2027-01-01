//! What each call of JavaScript's does.
//!
//! | `what` | | It answers |
//! |---|---|---|
//! | 0 | makes room for so many bytes | where the room is; 0 when there is no memory for it |
//! | 1 | | where the last answer is |
//! | 2 | | how many bytes the last answer has |
//! | any other | does that, with what stands in the room | 0, or the number of the [`Kind`] of its error. The answer is then a sentence on it |
//!
//! | Call | In the room | The answer |
//! |---|---|---|
//! | 3 begin | the file's size, and how large it may become | |
//! | 4 pages | the next bytes of the file, whole pages | |
//! | 5 open | | |
//! | 6 check | | |
//! | 7 ask | a statement and its values (`values.rs`) | `{"columns": [...], "values": [...]}`, row by row |
//! | 8 change | the same | `{"changed": 1, "last": 7}` |
//! | 9 run | the statements | |
//! | 10, 11, 12 | | (a whole begins, is kept, is taken back) |
//! | 13 may become | how large the file may become | |
//! | 14 look | | the size, how many parts, and their numbers |
//! | 15 bytes | from which of them on, and how many | their bytes |
//! | 16, 17 | | (they were taken, were not taken) |
//! | 18 size | | the size, and 1 within a transaction |
//!
//! Each number has four bytes, the lowest first; texts are in UTF-8. **A call that fails says so by a number alone,** so it can also say that there is no memory. Any call can move the program's memory as a whole, so JavaScript looks at
//! `memory.buffer` anew after each one.
//!
//! **A call within a call is refused.** SQLite asks JavaScript for the time in the middle of one. What JavaScript calls then gets no room, no answer, and 1 from everything else.
//!
//! **After a trap the program is never used again,** whatever the trap was: its memory may be half written. It does not say so itself, since the call that broke counts as one that still goes on, and so each later one is refused as above.

use std::sync::Arc;

use crate::answers::Answer;
use crate::store::Store;
use crate::trouble::{Answered, Kind, Trouble};
use crate::values::Question;

/// Bytes of a room that is kept for the next call: a piece of a file as it comes in.
const KEPT: usize = 1_048_576;

pub struct Program {
    room: Vec<u8>,
    answer: Answer,
    store: Store,
}

impl Default for Program {
    fn default() -> Self {
        Self::new(Store::new(Arc::new(now)))
    }
}

/// The clock that SQLite asks too, so that JavaScript gives one for both.
#[cfg(target_arch = "wasm32")]
fn now() -> i64 {
    use sqlite_wasm_rs::vfs::OsCallback;
    sqlite_wasm_rs::WasmOsCallback.epoch_timestamp_in_ms().unwrap_or(0)
}

/// Off the web, where this function is only built.
#[cfg(not(target_arch = "wasm32"))]
fn now() -> i64 {
    0
}

/// Two numbers, or as many as are wanted.
fn numbers<const MANY: usize>(room: &[u8]) -> Answered<[usize; MANY]> {
    let (numbers, rest) = room.as_chunks::<4>();
    let numbers: [[u8; 4]; MANY] = numbers.try_into().ok().filter(|_| rest.is_empty()).ok_or(Trouble::refused("Other numbers belong here."))?;
    Ok(numbers.map(|number| u32::from_le_bytes(number) as usize))
}

impl Program {
    pub fn new(store: Store) -> Self {
        Self { room: Vec::new(), answer: Answer::default(), store }
    }

    /// What it does while a call is going on already: nothing.
    pub fn is_busy(what: u32) -> usize {
        if what <= 2 { 0 } else { Kind::Refused as usize }
    }

    /// What the function `store` does (`exports.rs`).
    pub fn does(&mut self, what: u32, bytes: usize) -> usize {
        match what {
            0 => self.make_room(bytes),
            1 => self.answer.bytes().as_ptr().addr(),
            2 => self.answer.bytes().len(),
            _ => {
                self.answer.clear();
                let done = self.call(what);
                if self.room.capacity() > KEPT {
                    self.room = Vec::new();
                }
                let Err(Trouble { kind, text }) = done else { return 0 };
                self.answer.clear();
                let _ = self.answer.add(text.as_bytes()); // without memory there is no sentence, and the number says enough
                kind as usize
            }
        }
    }

    fn make_room(&mut self, bytes: usize) -> usize {
        self.room.clear();
        if self.room.try_reserve_exact(bytes).is_err() {
            return 0;
        }
        self.room.resize(bytes, 0);
        self.room.as_mut_ptr().expose_provenance()
    }

    fn call(&mut self, what: u32) -> Answered<()> {
        let Self { room, answer, store } = self;
        // These four only clear up, and have to work also when memory is short
        match what {
            12 => return store.roll_back_whole(),
            16 => return store.taken(),
            17 => return store.not_taken(),
            18 => return store.size(answer),
            _ => {}
        }
        enough_memory()?;
        match what {
            3 => numbers(room).and_then(|[size, most]| store.begin(size, most)),
            4 => store.add_pages(room),
            5 => store.open(),
            6 => store.check(),
            7 => store.ask(&Question::read(room)?, answer),
            8 => store.change(&Question::read(room)?, answer),
            9 => store.run(std::str::from_utf8(room)?),
            10 => store.begin_whole(),
            11 => store.commit_whole(),
            13 => numbers(room).and_then(|[most]| store.may_become(most)),
            14 => store.look(answer),
            15 => numbers(room).and_then(|[from, many]| store.bytes(from, many, answer)),
            _ => Err(Trouble::refused("There is no such call.")),
        }
    }

    /// For the tests, which write where JavaScript does.
    #[cfg(not(target_arch = "wasm32"))]
    pub fn called(&mut self, what: u32, given: &[u8]) -> Result<&[u8], (u32, &str)> {
        self.make_room(given.len());
        self.room.copy_from_slice(given);
        match self.does(what, 0) {
            0 => Ok(self.answer.bytes()),
            kind => Err((kind as u32, std::str::from_utf8(self.answer.bytes()).unwrap_or_default())),
        }
    }

    #[cfg(not(target_arch = "wasm32"))]
    pub fn whole_file(&mut self) -> Option<Vec<u8>> {
        self.store.whole_file()
    }
}

/// rusqlite asks for small pieces of memory in a way that ends the program when there are none, such as for a copy of the statement's text. So 1 MB has to be there before a call begins. It is given back at once.
fn enough_memory() -> Answered<()> {
    Vec::<u8>::new().try_reserve_exact(1_048_576).map_err(|_| Trouble::no_memory())
}
