//! What a call gives back: bytes that grow only as far as an answer may, and as there is memory for. An ordinary `Vec` would end the whole program when it gets none.

use std::io;

use rusqlite::types::ValueRef;
use serde::Serialize;

use crate::trouble::{Answered, Kind, Trouble};
use crate::values::LARGEST_WHOLE;

/// Bytes of one answer.
const MOST: usize = 16_000_000;
/// Bytes that are kept from one answer to the next.
const KEPT: usize = 2_097_152;

#[derive(Debug, Default)]
pub struct Answer(Vec<u8>);

impl Answer {
    pub fn bytes(&self) -> &[u8] {
        &self.0
    }

    /// Empty again. A large one gives its memory back, for SQLite.
    pub fn clear(&mut self) {
        if self.0.capacity() > KEPT {
            self.0 = Vec::new();
        }
        self.0.clear();
    }

    pub fn add(&mut self, bytes: &[u8]) -> Answered<()> {
        let size = self.0.len() + bytes.len();
        if size > MOST {
            return Err(Trouble::new(Kind::TooMuch, "The answer is larger than 16 MB. Ask for less at once."));
        }
        if size > self.0.capacity() {
            let wanted = size.max(self.0.capacity() * 2).min(MOST);
            self.0.try_reserve_exact(wanted - self.0.len()).map_err(|_| Trouble::no_memory())?;
        }
        self.0.extend_from_slice(bytes);
        Ok(())
    }

    pub fn add_number(&mut self, number: usize) -> Answered<()> {
        self.add(&u32::try_from(number).map_err(|_| Trouble::refused("A number is too large."))?.to_le_bytes())
    }

    pub fn add_json(&mut self, what: &(impl Serialize + ?Sized)) -> Answered<()> {
        let mut writer = Writer { to: self, why: None };
        let done = serde_json::to_writer(&mut writer, what);
        match (done, writer.why) {
            (Ok(()), _) => Ok(()),
            (Err(_), why) => Err(why.unwrap_or(Trouble::refused("A value cannot be written."))),
        }
    }

    /// One value of a row, as JSON. What JavaScript could only have wrongly is refused.
    pub fn add_value(&mut self, value: ValueRef<'_>) -> Answered<()> {
        match value {
            ValueRef::Null => self.add(b"null"),
            ValueRef::Integer(number) if number.unsigned_abs() > LARGEST_WHOLE.unsigned_abs() => {
                Err(Trouble::refused("A whole number in the answer is beyond Number.MAX_SAFE_INTEGER. `cast(... as text)` gives it as a text."))
            }
            ValueRef::Integer(number) => self.add_json(&number),
            ValueRef::Real(number) if number.is_finite() => self.add_json(&number),
            ValueRef::Real(_) => Err(Trouble::refused("A number in the answer is infinite.")),
            ValueRef::Text(text) => self.add_json(std::str::from_utf8(text).map_err(|_| Trouble::refused("A text in the answer is no valid UTF-8. `hex(...)` gives its bytes."))?),
            ValueRef::Blob(_) => Err(Trouble::refused("There are bytes (a blob) in the answer. `hex(...)` gives them as a text.")),
        }
    }
}

/// Lets serde_json write, and keeps why it could not go on.
struct Writer<'a> {
    to: &'a mut Answer,
    why: Option<Trouble>,
}

impl io::Write for Writer<'_> {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        match self.to.add(bytes) {
            Ok(()) => Ok(bytes.len()),
            Err(why) => {
                self.why = Some(why);
                Err(io::ErrorKind::OutOfMemory.into())
            }
        }
    }

    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}
