//! The bytes of one file in memory. They lie in pieces of 64 KB, so a file that grows gets one more piece and nothing is moved. The file also knows which change last
//! gave each part of it other bytes, so that a page need not save the others (`web/library/src/reader/keeping.ts`).
//!
//! All this runs while the folder's lock is held. So nothing here asks for memory but through `with_room`, which gives an error and does not end the program.

use std::io::{self, ErrorKind};

use super::parts::Parts;

/// Only the first piece of a file can have room for less: most files are small.
pub const PIECE: usize = 65_536;
/// Bytes of a part, which is what is saved by itself. SQLite's pages are as long, so nothing beside the changed pages is saved.
pub const PART: usize = 4096;
/// More than a new name in the folder needs, which is written behind the bytes and must not end the program.
const LEFT: usize = 65_536;

/// Which parts of a file have changed since a number of the folder's counter.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Changed {
    /// The file came to its path after that number. Then `parts` names all that it has.
    pub all: bool,
    /// Counted from 0. Each has 4,096 bytes but the last.
    pub parts: Vec<usize>,
}

#[derive(Debug, Default)]
pub struct Pieces {
    /// Each is full but the last one. Behind it there can be empty ones, for bytes that are still to come.
    pieces: Vec<Vec<u8>>,
    size: usize,
    /// For each part the change that last gave it other bytes, or another length.
    parts: Vec<u64>,
    /// The last change of any kind: of a part, or of the size alone.
    version: u64,
    /// The change that brought the file to its path.
    made: u64,
    /// When it was last written, in milliseconds since 1970.
    pub time: f64,
}

/// Makes room for so many in all. An error when the computer has none left.
pub fn with_room<T>(list: &mut Vec<T>, count: usize) -> io::Result<()> {
    #[cfg(test)]
    super::tests::asks((list.capacity() < count).then(|| count.max(2 * list.capacity()) * size_of::<T>()))?;
    list.try_reserve(count.saturating_sub(list.len())).map_err(|_| ErrorKind::OutOfMemory.into())
}

/// The same for a piece, which never gets more room than it is to have.
pub fn with_room_for(piece: &mut Vec<u8>, bytes: usize) -> io::Result<()> {
    #[cfg(test)]
    super::tests::asks((piece.capacity() < bytes).then_some(bytes))?;
    piece.try_reserve_exact(bytes.saturating_sub(piece.len())).map_err(|_| ErrorKind::OutOfMemory.into())
}

/// Whether two parts are the same. It looks at 64 bytes at once, since one by one takes several times as long in a browser.
fn same(one: &[u8], other: &[u8]) -> bool {
    #[cfg(test)]
    super::tests::compares(one.len());
    let ((ones, one_end), (others, other_end)) = (one.as_chunks::<64>(), other.as_chunks::<64>());
    let alike = |(one, other): (&[u8; 64], &[u8; 64])| one.iter().zip(other).fold(0, |all, (one, other)| all | (one ^ other)) == 0;
    one.len() == other.len() && one_end == other_end && ones.iter().zip(others).all(alike)
}

impl Pieces {
    pub fn size(&self) -> usize {
        self.size
    }

    pub fn version(&self) -> u64 {
        self.version
    }

    pub fn last(&self) -> Option<u8> {
        self.from(self.size.checked_sub(1)?)?.first().copied()
    }

    /// What lies from here to the end of its piece: nothing at the very end of the file, and None behind that.
    pub fn from(&self, at: usize) -> Option<&[u8]> {
        let piece = || self.pieces.get(at / PIECE).and_then(|piece| piece.get(at % PIECE..));
        (at <= self.size).then(|| piece().unwrap_or_default())
    }

    pub fn copy(&self) -> io::Result<Vec<u8>> {
        let mut copy = Vec::new();
        with_room_for(&mut copy, self.size)?;
        self.pieces.iter().for_each(|piece| copy.extend_from_slice(piece));
        Ok(copy)
    }

    pub fn changed_since(&self, version: u64) -> io::Result<Changed> {
        let all = self.made > version;
        let mut parts = Vec::new();
        with_room(&mut parts, self.parts.len())?;
        parts.extend(self.parts.iter().enumerate().filter(|(_, number)| all || **number > version).map(|(part, _)| part));
        Ok(Changed { all, parts })
    }

    /// The file is new at its path since this change.
    pub fn made(&mut self, number: u64) {
        (self.made, self.version) = (number, number);
    }

    /// Asks for the memory that the file needs with this size, and sees that a little is left behind that: the bytes can take what `needs_memory` found free. After an error the file is as it was.
    pub fn ask(&mut self, size: usize) -> io::Result<()> {
        let had = self.pieces.len();
        let asked = self.asked(size).and_then(|()| with_room_for(&mut Vec::new(), LEFT));
        if asked.is_err() {
            self.pieces.truncate(had);
        }
        asked
    }

    fn asked(&mut self, size: usize) -> io::Result<()> {
        let count = size.div_ceil(PIECE);
        with_room(&mut self.parts, size.div_ceil(PART))?;
        with_room(&mut self.pieces, count)?;
        // One that has pieces behind it has all its room already
        for index in self.pieces.len().saturating_sub(1)..count {
            if index == self.pieces.len() {
                self.pieces.push(Vec::new());
            }
            let Some(piece) = self.pieces.get_mut(index) else { continue };
            let needed = if count > 1 { PIECE } else { size };
            if piece.capacity() < needed {
                with_room_for(piece, needed.max(PIECE.min(2 * piece.capacity())))?; // so a small file that grows is not moved each time
            }
        }
        Ok(())
    }

    /// Gives each part whose bytes will be others the number of this change, and the file too. The one place where new bytes are compared with the old ones. `ask` comes before it.
    fn number<'a>(&mut self, new: impl Iterator<Item = &'a [u8]>, size: usize, number: u64) {
        self.parts.resize(size.div_ceil(PART), number);
        let old = self.pieces.iter().flat_map(|piece| piece.chunks(PART));
        for ((part, old), new) in self.parts.iter_mut().zip(old).zip(new.flat_map(|piece| piece.chunks(PART))) {
            if !same(old, new) {
                *part = number;
            }
        }
        if size != self.size || self.parts.contains(&number) {
            self.version = number;
        }
    }

    /// Takes these bytes in the place of its own.
    pub fn write(&mut self, data: &[u8], number: u64) -> io::Result<()> {
        self.ask(data.len())?;
        self.number(data.chunks(PIECE), data.len(), number);
        self.size = data.len();
        self.pieces.truncate(self.size.div_ceil(PIECE));
        for (piece, new) in self.pieces.iter_mut().zip(data.chunks(PIECE)) {
            piece.resize(new.len(), 0);
        }
        let parts = self.pieces.iter_mut().flat_map(|piece| piece.chunks_mut(PART)).zip(data.chunks(PART)).zip(&self.parts);
        parts.filter(|(_, part)| **part == number).for_each(|((old, new), _)| old.copy_from_slice(new));
        Ok(())
    }

    /// Takes the bytes and the time of another file, which is empty afterwards. After an error both are as they were.
    pub fn take_from(&mut self, new: &mut Self, number: u64) -> io::Result<()> {
        with_room(&mut self.parts, new.parts.len())?;
        self.number(new.pieces.iter().map(Vec::as_slice), new.size, number);
        (self.pieces, self.size, self.time) = (std::mem::take(&mut new.pieces), new.size, new.time);
        Ok(())
    }

    /// Takes the place of some of its parts, and the size that they are for. Only these are compared. After an error it is as it was.
    pub fn put(&mut self, new: &Parts, number: u64) -> io::Result<()> {
        let (old, size) = (self.size, new.size());
        if !new.make_whole(old) {
            return Err(ErrorKind::InvalidInput.into());
        }
        self.ask(size)?;
        self.parts.resize(size.div_ceil(PART), number);
        if size < old && !size.is_multiple_of(PART) {
            self.parts.iter_mut().skip(size / PART).for_each(|part| *part = number); // the last one is cut
        }
        self.pieces.truncate(size.div_ceil(PIECE));
        for (index, piece) in self.pieces.iter_mut().enumerate().skip(old.min(size) / PIECE) {
            piece.resize(PIECE.min(size - index * PIECE), 0);
        }
        let longer_from = if size > old { old / PART } else { usize::MAX };
        let mut changed = size != old;
        for (part, bytes) in new.all() {
            let from = part * PART % PIECE;
            let its = self.pieces.get_mut(part * PART / PIECE).and_then(|piece| piece.get_mut(from..from + bytes.len()));
            if let (Some(its), Some(numbered)) = (its, self.parts.get_mut(part))
                && (part >= longer_from || !same(its, bytes))
            {
                its.copy_from_slice(bytes);
                (*numbered, changed) = (number, true);
            }
        }
        self.size = size;
        if changed {
            self.version = number;
        }
        Ok(())
    }

    /// Takes more bytes at its end.
    pub fn append(&mut self, data: &[u8], number: u64) -> io::Result<()> {
        if !data.is_empty() {
            self.ask(self.size.checked_add(data.len()).ok_or(ErrorKind::OutOfMemory)?)?;
            self.add(data, number);
        }
        Ok(())
    }

    /// The same, for bytes whose room was asked for (`ask`). It cannot fail.
    pub fn add(&mut self, mut data: &[u8], number: u64) {
        if data.is_empty() {
            return;
        }
        let size = self.size + data.len();
        for piece in self.pieces.iter_mut().skip(self.size / PIECE) {
            let (fits, rest) = data.split_at(data.len().min(PIECE - piece.len()));
            piece.extend_from_slice(fits);
            data = rest;
        }
        self.parts.resize(size.div_ceil(PART), number);
        self.parts.iter_mut().skip(self.size / PART).for_each(|part| *part = number);
        (self.size, self.version) = (size, number);
    }
}
