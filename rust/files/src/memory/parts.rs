//! Changed parts of one file, as they come from somebody who has a copy of it. They gather here, beside the file, and are put in together (`Memory::change_parts`).

use std::io::{self, ErrorKind};
use std::path::Path;

use super::pieces::{PART, PIECE, Pieces, with_room, with_room_for};
use super::{Entries, Found, found};

/// Parts of 4,096 bytes, each with its number in the file, in the order of their numbers. Only the last one of the file can be shorter.
#[derive(Debug)]
pub struct Parts {
    /// Bytes of the file afterwards.
    size: usize,
    /// How many parts there will be.
    count: usize,
    numbers: Vec<usize>,
    /// Their bytes one behind the other. No large piece of memory is asked for, as in `Pieces`.
    pieces: Vec<Vec<u8>>,
}

impl Parts {
    /// For a file that has this size afterwards. All memory is asked for here, so that a refusal shows early, and no later part needs any.
    pub fn new(size: usize, count: usize) -> io::Result<Self> {
        if count == 0 || count > size.div_ceil(PART) {
            return Err(ErrorKind::InvalidInput.into());
        }
        let (mut numbers, mut pieces) = (Vec::new(), Vec::new());
        with_room(&mut numbers, count)?;
        let bytes = count.checked_mul(PART).ok_or(ErrorKind::InvalidInput)?;
        with_room(&mut pieces, bytes.div_ceil(PIECE))?;
        for from in (0..bytes).step_by(PIECE) {
            let mut piece = Vec::new();
            with_room_for(&mut piece, PIECE.min(bytes - from))?;
            pieces.push(piece);
        }
        Ok(Self { size, count, numbers, pieces })
    }

    /// Takes one more. It has to lie in the file, behind the one before it, and be as long as a part is there. After an error nothing has changed.
    pub fn add(&mut self, number: usize, data: &[u8]) -> io::Result<()> {
        let came = self.numbers.len();
        let follows = came < self.count && number < self.size.div_ceil(PART) && self.numbers.last().is_none_or(|last| number > *last);
        let its = || PART.min(self.size - number * PART);
        let piece = self.pieces.get_mut(came * PART / PIECE).filter(|_| follows && data.len() == its()).ok_or(ErrorKind::InvalidInput)?;
        piece.extend_from_slice(data);
        self.numbers.push(number);
        Ok(())
    }

    /// Whether all have come, and among them every one that a file of `old` bytes gets newly or longer.
    pub(super) fn make_whole(&self, old: usize) -> bool {
        // They are in order and none is beyond the end. So when so many stand from that place on, it is all of them
        let new = if self.size > old { self.size.div_ceil(PART) - old / PART } else { 0 };
        let has_new = || new == 0 || self.numbers.len().checked_sub(new).and_then(|at| self.numbers.get(at)) == Some(&(old / PART));
        self.numbers.len() == self.count && has_new()
    }

    pub fn size(&self) -> usize {
        self.size
    }

    /// How many there will be.
    pub fn count(&self) -> usize {
        self.count
    }

    /// How many have come.
    pub fn came(&self) -> usize {
        self.numbers.len()
    }

    /// Each with its number.
    pub fn all(&self) -> impl Iterator<Item = (usize, &[u8])> {
        self.numbers.iter().copied().zip(self.pieces.iter().flat_map(|piece| piece.chunks(PART)))
    }
}

/// What a change finds while it holds the folder's lock. Whoever looks at it must ask the folder itself for nothing, since that would wait for the lock.
pub struct Now<'a> {
    pub(super) entries: &'a Entries,
    pub(super) file: Option<&'a Pieces>,
    pub(super) parts: &'a Parts,
}

impl Now<'_> {
    /// Every file below a folder, as `Memory::walk`.
    pub fn walk(&self, folder: &Path) -> Vec<Found> {
        found(self.entries, folder)
    }

    /// The first bytes of the file as they will be after the change, at most 4,096.
    pub fn begins(&self) -> &[u8] {
        let given = self.parts.all().next().filter(|(number, _)| *number == 0).map(|(_, bytes)| bytes);
        let old = || self.file.and_then(|file| file.from(0)).unwrap_or_default();
        let begins = given.unwrap_or_else(old);
        begins.get(..PART.min(self.parts.size())).unwrap_or(begins)
    }
}

/// Why parts were not put in. The file is as it was.
#[derive(Debug)]
pub enum NotPut<E> {
    /// The file is another one than that on which the change rests, or there is one where none should be, or none where one should be.
    OtherVersion,
    /// By the one who was asked last.
    Refused(E),
    Failed(io::Error),
}

impl<E> From<io::Error> for NotPut<E> {
    fn from(error: io::Error) -> Self {
        Self::Failed(error)
    }
}
