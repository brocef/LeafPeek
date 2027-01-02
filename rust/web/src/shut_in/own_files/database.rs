//! The database of a plugin that a page shuts in. The plugin has it in its own memory, and hands over the parts of 4,096 bytes that have changed, in pieces of at most 1 MB (`web/plugin-kit/`).
//!
//! **A file is the old one or the new one.** The pieces gather beside it, for each run apart. With the last one they go in together, in one step (`Memory::change_parts`), and under the same lock it is decided whether the
//! file is still the one on which they rest, and whether there is room. All else that a first piece could be refused for is looked at before any memory is taken for the others.
//!
//! **Only what belongs to the hand-over that was begun is taken.** Anything else ends it, and what had gathered is gone. So a plugin keeps no more here than one hand-over, and that no larger than its database may be.

use std::collections::BTreeMap;
use std::path::Path;

use files::{Files, Found, NotPut, PART, Parts};
use host::plugins::GaveUp;
use types::{Json, Object};

use super::super::locked;
use super::{Came, FAILED, Folder, LARGEST, Lacks, MOST, ROOM, Refused, Walk, looked_at};

/// How the name of a database ends. By it the room of its file is found too (`Row::of` in the host).
const ENDING: &str = ".sqlite3";
/// The first bytes of every database of SQLite.
const FIRST_LINE: &[u8] = b"SQLite format 3\0";

pub fn is_database(name: &str) -> bool {
    name.ends_with(ENDING)
}

/// Whether no small file may have this name: a database's, or that of what SQLite lays beside one. All of them go by the row of databases (`Row::of` in the host), so a small file with such a name would get around
/// the limits of small files.
pub fn is_kept_for_databases(name: &str) -> bool {
    ["", "-journal", "-wal", "-shm"].iter().any(|beside| name.strip_suffix(beside).is_some_and(is_database))
}

/// What the text before each piece says of the whole hand-over.
#[derive(Debug, Clone, PartialEq, Eq)]
struct HandOver {
    name: String,
    /// The plugin counts them through its whole run.
    number: u64,
    /// The version of the file on which it rests. None: there is no file yet.
    version: Option<u64>,
    /// Bytes of the file afterwards.
    size: usize,
    /// How many parts come in all.
    parts: usize,
}

impl HandOver {
    fn read(name: &str, wanted: &Json) -> Option<Self> {
        let version = match wanted.get("version") {
            None | Some(Json::Null) => None,
            Some(version) => Some(u64::try_from(version.whole()?).ok()?),
        };
        let number = u64::try_from(wanted.get("number")?.whole()?).ok()?;
        Some(Self { name: name.to_owned(), number, version, size: count_in(wanted, "size")?, parts: count_in(wanted, "parts")? })
    }
}

fn count_in(wanted: &Json, name: &str) -> Option<usize> {
    usize::try_from(wanted.get(name)?.whole()?).ok()
}

/// Bytes that the plugin would like its database to have, since a change of it failed for want of room.
fn wanted_size(wanted: &Json) -> Result<Option<usize>, Refused> {
    if wanted.get("wants").is_some() { count_in(wanted, "wants").map(Some).ok_or(FAILED) } else { Ok(None) }
}

/// The last hand-over of a database that was taken, and the version that the file had after it.
#[derive(Debug, Clone, Copy)]
struct Taken {
    number: u64,
    version: u64,
}

/// What is known of a plugin's databases for as long as it runs.
#[derive(Default)]
pub struct Databases {
    gathers: Option<(HandOver, Parts)>,
    taken: BTreeMap<String, Taken>,
}

/// The parts in one piece: how many, their numbers, and then their bytes. Each number has four bytes, the lowest first. None where the piece has another form.
fn parts_in(piece: &[u8]) -> Option<impl Iterator<Item = (usize, &[u8])>> {
    let (count, rest) = piece.split_first_chunk()?;
    let count = u32::from_le_bytes(*count) as usize;
    let (numbers, bytes) = rest.split_at_checked(count.checked_mul(4)?)?;
    let numbers = numbers.as_chunks().0.iter().map(|number| u32::from_le_bytes(*number) as usize);
    (count > 0 && bytes.len().div_ceil(PART) == count).then(|| numbers.zip(bytes.chunks(PART)))
}

/// Whether a file of this size can begin like this: with SQLite's first line, and a number of pages that fits the size. What is in the pages is the plugin's own.
fn begins_right(begins: &[u8], size: usize) -> bool {
    let two = begins.get(16..18).and_then(|bytes| bytes.first_chunk()).map(|bytes| u16::from_be_bytes(*bytes));
    let pages = begins.get(28..32).and_then(|bytes| bytes.first_chunk()).map(|bytes| u32::from_be_bytes(*bytes));
    let (Some(page), Some(pages)) = (two.map(|two| if two == 1 { 65_536 } else { u64::from(two) }), pages) else { return false };
    begins.starts_with(FIRST_LINE) && page >= 512 && page.is_power_of_two() && page * u64::from(pages) == size as u64
}

impl Folder {
    /// Bytes for which memory is taken by a hand-over that is not finished.
    #[cfg(test)]
    pub fn gathered(&self) -> usize {
        locked(&self.databases).gathers.as_ref().map_or(0, |(_, parts)| parts.count() * PART)
    }

    /// The plugin has ended: what it had begun to hand over is gone.
    pub fn let_go(&self) {
        locked(&self.databases).gathers = None;
    }

    fn file(&self, name: &str) -> Option<Found> {
        self.there().into_iter().find(|file| file.path == name)
    }

    /// How large this database may become now. Never less than it is.
    pub(super) fn may_become(&self, name: &str) -> u64 {
        let path = self.path.join(name);
        let most = self.room.most_of(&path, &self.files.walk(self.room.folder()));
        if self.room.goes_by_its_row(&path) {
            return most;
        }
        let there = self.there();
        let old = there.iter().find(|file| file.path == name).map(|file| file.size);
        if old.is_none() && there.len() >= MOST {
            return 0;
        }
        let others = there.iter().map(|file| file.size).sum::<u64>() - old.unwrap_or_default();
        most.min((ROOM as u64).saturating_sub(others)).max(old.unwrap_or_default())
    }

    fn told(&self, name: &str) -> Object {
        Object::new().with("may_become", self.may_become(name) as i64)
    }

    /// One piece of a hand-over. Without bytes the guard holds them back and asks first. Whatever it is refused for, also its name, ends the hand-over.
    pub(super) fn change(&self, wanted: &Json, bytes: Option<&[u8]>) -> Result<Came, Refused> {
        let taken = Self::of_database(wanted.get("name")).and_then(|name| {
            let wants = wanted_size(wanted)?;
            Ok((name, wants, self.takes_piece(name, wanted, bytes)?))
        });
        if taken.is_err() {
            self.let_go();
        }
        let (name, wants, Some(version)) = taken? else { return Ok(Came::told(Object::new())) };
        Ok(Came { settled: Some(name.to_owned()), lacks: self.still_lacks(name, wants), ..Came::told(self.told(name).with("version", version as i64)) })
    }

    /// The version of the file after the last piece, and None after any other.
    fn takes_piece(&self, name: &str, wanted: &Json, bytes: Option<&[u8]>) -> Result<Option<u64>, Refused> {
        let of = HandOver::read(name, wanted).ok_or(FAILED)?;
        let (before, announced) = (count_in(wanted, "before").ok_or(FAILED)?, count_in(wanted, "bytes").ok_or(FAILED)?);
        if announced > LARGEST || bytes.is_some_and(|bytes| bytes.len() != announced) {
            return Err(FAILED);
        }
        let (of, mut parts) = if before == 0 {
            self.let_go(); // its memory is there for this one
            self.may_begin(&of)?;
            if bytes.is_none() {
                return Ok(None);
            }
            let parts = Parts::new(of.size, of.parts).map_err(|_| FAILED)?;
            (of, parts)
        } else {
            let gathers = &mut locked(&self.databases).gathers;
            let follows = gathers.as_ref().is_some_and(|(begun, parts)| *begun == of && parts.came() == before);
            if follows && bytes.is_none() {
                return Ok(None);
            }
            gathers.take().filter(|_| follows).ok_or(FAILED)?
        };
        for (number, bytes) in parts_in(bytes.unwrap_or_default()).ok_or(FAILED)? {
            parts.add(number, bytes).map_err(|_| FAILED)?;
        }
        if parts.came() < of.parts {
            locked(&self.databases).gathers = Some((of, parts));
            return Ok(None);
        }
        self.put(of, &parts).map(Some)
    }

    /// What a first piece says can already be wrong. All of it that can change meanwhile is looked at again when the parts go in.
    fn may_begin(&self, of: &HandOver) -> Result<(), Refused> {
        if of.version != self.file(&of.name).map(|file| file.version) {
            return Err("another version");
        }
        self.fits(&|folder| self.files.walk(folder), &of.name, of.size)?;
        let last = locked(&self.databases).taken.get(&of.name).map_or(0, |taken| taken.number);
        if of.number > last && (1..=of.size.div_ceil(PART)).contains(&of.parts) { Ok(()) } else { Err(FAILED) }
    }

    fn put(&self, of: HandOver, parts: &Parts) -> Result<u64, Refused> {
        self.files.make_folders(&self.path).map_err(|_| FAILED)?;
        let put = self.files.change_parts(&self.path.join(&of.name), of.version, parts, |now| {
            let walk: Walk = &|folder: &Path| now.walk(folder);
            self.fits(walk, &of.name, of.size)?;
            if begins_right(now.begins(), of.size) { Ok(()) } else { Err(FAILED) }
        });
        let version = put.map_err(|why| match why {
            NotPut::OtherVersion => "another version",
            NotPut::Refused(why) => why,
            NotPut::Failed(_) => FAILED,
        })?;
        let there = self.there();
        let taken = &mut locked(&self.databases).taken;
        taken.retain(|name, _| there.iter().any(|file| file.path == *name)); // so that they are never more than its files
        taken.insert(of.name, Taken { number: of.number, version });
        Ok(version)
    }

    /// How the file stands: what it is now, how large it may become, and the last hand-over that was taken. With a size that the plugin wants and cannot have it also counts as having no room.
    pub(super) fn stands(&self, name: &str, wanted: &Json) -> Result<Came, Refused> {
        let wants = wanted_size(wanted)?;
        let file = self.file(name);
        let mut told = Object::new();
        if let Some(file) = &file {
            told.set("version", file.version as i64);
        }
        told.set("size", file.map_or(0, |file| file.size) as i64);
        told.set("may_become", self.may_become(name) as i64);
        if let Some(taken) = locked(&self.databases).taken.get(name) {
            told.set("taken", Object::new().with("number", taken.number as i64).with("version", taken.version as i64));
        }
        Ok(Came { lacks: self.still_lacks(name, wants), ..Came::told(told) })
    }

    /// What the plugin would like its database to have, where there is no room for it.
    fn still_lacks(&self, name: &str, wants: Option<usize>) -> Option<Lacks> {
        wants.map(|size| Lacks { name: name.to_owned(), size, is_made: false }).filter(|lacks| !self.has_room_now(lacks))
    }

    /// The plugin goes back to what was kept last, without what came in since.
    pub(super) fn gave_up(&self, name: &str) -> Came {
        Came { gave_up: Some(self.without_the_last(name)), ..Came::told(Object::new()) }
    }

    /// The database as it was kept last is all that there is.
    pub fn without_the_last(&self, name: &str) -> GaveUp {
        GaveUp { file: name.to_owned(), since: self.file(name).map(|file| file.changed) }
    }

    /// A name as `looked_at` has it, of a database.
    pub(super) fn of_database(name: Option<&Json>) -> Result<&str, Refused> {
        looked_at(name).and_then(|name| if is_database(name) { Ok(name) } else { Err("no database") })
    }
}
