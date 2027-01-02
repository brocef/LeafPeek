//! The files of a plugin that a page shuts in (docs/browser-reader.md, "A plugin's files"). The plugin asks for one thing at a time by a text, and what it writes comes beside that text, whole or not at all.
//!
//! **Everything is looked at here once more,** as if nobody had done so before: the kit, which has the same rules (`web/plugin-kit/src/files.ts`), runs in the plugin's own worker, and the plugin can go around it.
//! `tests/plugin-files.json` holds both to the same cases. How much a plugin hands over in a while is limited before anything reaches this program (`allowed.ts`).
//!
//! A name is one word without a folder, so whatever a plugin asks for lies in its own folder.
//!
//! **A name that ends in `.sqlite3` is a database's** (`own_files/database.rs`). It is not written like a small file, and no other file gets such a name, since the name says which room a file counts in. The same holds for the names
//! of what SQLite lays beside one, such as `scans.sqlite3-journal`.

mod database;

use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use files::{Files, Found, Memory};
use host::plugins::loaded::is_file_name;
use host::plugins::room::{self, Room};
use host::plugins::{GaveUp, is_of_windows};
use types::{Json, Object};

use database::{Databases, is_database, is_kept_for_databases};

/// Bytes of one file. `rust.ts` hands over no more either.
const LARGEST: usize = room::LARGEST as usize;
/// Bytes that a plugin's files may have together, and how many files there may be.
pub const ROOM: usize = room::EACH.bytes as usize;
const MOST: usize = room::EACH.files as usize;

/// The same for one of LeafPeek's own that keeps a database, which has a room of its own beside the small files. The guard goes by one of the two: three times as much may come within 10 seconds.
pub const ROOM_WITH_A_DATABASE: usize = ROOM + room::Row::Databases.most().bytes as usize;

/// Why nothing came of it, in the words by which the kit knows it.
type Refused = &'static str;
const FAILED: Refused = "failed";

/// What came of it, for the plugin. `read`: the path and the size of the file whose bytes go with it.
pub struct Came {
    pub told: Json,
    pub read: Option<(PathBuf, usize)>,
    /// The file for which there is no room.
    pub lacks: Option<Lacks>,
    /// The file that is now as the plugin wants it, or gone.
    pub settled: Option<String>,
    /// The changes of a database that the plugin gives up.
    pub gave_up: Option<GaveUp>,
    /// Whether the plugin wants to be started anew now: by its own word, until it hands over a change. None for all else.
    pub wants_anew: Option<bool>,
}

impl Came {
    fn told(told: Object) -> Self {
        Self { told: told.into(), read: None, lacks: None, settled: None, gave_up: None, wants_anew: None }
    }
}

/// A file that a plugin wanted to keep, and how large it would have been.
pub struct Lacks {
    pub name: String,
    size: usize,
    /// It is a database, and a hand-over was refused over it: unlike a change that the plugin itself took back, this one was made, and is lost if the plugin ends now.
    pub is_made: bool,
}

impl Lacks {
    pub fn is_of_a_database(&self) -> bool {
        is_database(&self.name)
    }
}

/// One plugin's folder.
pub struct Folder {
    pub files: Arc<Memory>,
    pub path: PathBuf,
    /// What all of LeafPeek has.
    pub room: Arc<Room>,
    /// Whether the plugin was started anew already, which is done once.
    pub was_anew: bool,
    databases: Mutex<Databases>,
}

/// Every file below a folder. While a database is changed this looks at the folder that the change holds.
type Walk<'a> = &'a dyn Fn(&Path) -> Vec<Found>;

fn looked_at(name: Option<&Json>) -> Result<&str, Refused> {
    let name = name.and_then(Json::text).filter(|name| is_file_name(name)).ok_or("no name")?;
    if is_of_windows(name.split('.').next().unwrap_or_default()) { Err("name of Windows") } else { Ok(name) }
}

impl Folder {
    pub fn new(files: Arc<Memory>, path: PathBuf, room: Arc<Room>) -> Self {
        Self { files, path, room, was_anew: false, databases: Mutex::default() }
    }

    /// `bytes`: what came beside the text.
    pub fn does(&self, text: &[u8], bytes: &[u8]) -> Came {
        let wanted = Json::parse_bytes(text).map_err(|_| FAILED);
        let changes = wanted.as_ref().is_ok_and(|wanted| wanted.get("does").and_then(Json::text) == Some("change"));
        let came = wanted.and_then(|wanted| self.done(&wanted, bytes)).unwrap_or_else(|why| self.refused(text, why));
        if changes { Came { wants_anew: Some(false), ..came } } else { came }
    }

    /// The guard has bytes for which there may be no room, and asks before it hands them over. None: they may come.
    pub fn asked(&self, text: &[u8]) -> Option<Came> {
        let looked = Json::parse_bytes(text).map_err(|_| FAILED).and_then(|wanted| {
            let does = wanted.get("does").and_then(Json::text);
            if does == Some("change") {
                return self.change(&wanted, None).map(drop);
            }
            let name = looked_at(wanted.get("name"))?;
            if is_kept_for_databases(name) {
                return Err("a database");
            }
            self.has_room(name, does == Some("append"), wanted.get("bytes").and_then(Json::whole), None)
        });
        looked.err().map(|why| self.refused(text, why))
    }

    fn refused(&self, text: &[u8], why: Refused) -> Came {
        let lacks = if matches!(why, "no room" | "too many") { Json::parse_bytes(text).ok().and_then(|wanted| self.lacks(&wanted)) } else { None };
        Came { lacks, ..Came::told(Object::new().with("refused", why)) }
    }

    fn lacks(&self, wanted: &Json) -> Option<Lacks> {
        let does = wanted.get("does")?.text()?;
        let bytes = wanted.get(if does == "change" { "size" } else { "bytes" })?.whole()?;
        let (name, bytes) = (wanted.get("name")?.text()?, usize::try_from(bytes).ok()?);
        let before = if does == "append" { self.there().iter().find(|file| file.path == name).map_or(0, |file| file.size as usize) } else { 0 };
        Some(Lacks { name: name.to_owned(), size: before + bytes, is_made: does == "change" })
    }

    /// Whether that file has room by now.
    pub fn has_room_now(&self, lacked: &Lacks) -> bool {
        self.fits(&|folder| self.files.walk(folder), &lacked.name, lacked.size).is_ok()
    }

    /// The most bytes with which one more write or append can have room. The guard asks first before it hands over more, since only here is it known which file they would take the place of.
    pub fn most(&self) -> usize {
        let there = self.among_the_small(self.there());
        let sum: usize = there.iter().map(|file| file.size as usize).sum();
        let largest = there.iter().filter(|file| !is_kept_for_databases(&file.path)).map(|file| file.size as usize).max().unwrap_or_default();
        let left = ROOM.saturating_sub(sum).min(usize::try_from(self.room.left(&self.path)).unwrap_or(usize::MAX));
        left.saturating_add(largest).min(LARGEST)
    }

    fn there(&self) -> Vec<Found> {
        self.files.walk(&self.path)
    }

    /// Without those that go by their row alone: they take nothing from what a plugin has for its small files.
    fn among_the_small(&self, mut there: Vec<Found>) -> Vec<Found> {
        there.retain(|file| !self.room.goes_by_its_row(&self.path.join(&file.path)));
        there
    }

    fn done(&self, wanted: &Json, bytes: &[u8]) -> Result<Came, Refused> {
        let does = wanted.get("does").and_then(Json::text).unwrap_or_default();
        let told = |told: Object, settled: Option<&str>| Ok(Came { settled: settled.map(str::to_owned), ..Came::told(told) });
        if does == "list" {
            let one = |file: Found| Json::from(Object::new().with("name", file.path).with("size", file.size as i64));
            return told(Object::new().with("files", self.there().into_iter().filter(|file| is_file_name(&file.path)).map(one).collect::<Json>()), None);
        }
        match does {
            "change" => return self.change(wanted, Some(bytes)),
            "stands" => return self.stands(Self::of_database(wanted.get("name"))?, wanted),
            "start_anew" => {
                Self::of_database(wanted.get("name"))?;
                return Ok(Came { wants_anew: Some(true), ..Came::told(Object::new().with("will", !self.was_anew)) });
            }
            "gave_up" => return Ok(self.gave_up(Self::of_database(wanted.get("name"))?)),
            _ => {}
        }
        let name = looked_at(wanted.get("name"))?;
        let path = self.path.join(name);
        let mut settled = name;
        let failed = |_: io::Error| FAILED;
        // It is no file, and not one that is missing either: a plugin would take what it kept for gone
        let free = |path: &Path| if self.files.is_folder(path) { Err(FAILED) } else { Ok(()) };
        free(&path)?;
        match does {
            "read" => {
                let file = self.there().into_iter().find(|file| file.path == name);
                let mut told = Object::new().with("there", file.is_some());
                if let Some(file) = &file {
                    told.set("version", file.version as i64);
                }
                if is_database(name) {
                    told.set("may_become", self.may_become(name) as i64);
                }
                return Ok(Came { read: file.map(|file| (path, file.size as usize)), ..Came::told(told) });
            }
            "write" | "append" if is_kept_for_databases(name) => return Err("a database"),
            "write" | "append" => {
                self.has_room(name, does == "append", wanted.get("bytes").and_then(Json::whole), Some(bytes.len()))?;
                self.files.make_folders(&self.path).map_err(failed)?;
                // Each is one step: whatever breaks, the file is the old one or the new one. What is added changes only the last parts of a file, so no more than those is saved
                if does == "append" { self.files.append(&path, bytes) } else { self.files.write(&path, bytes) }.map_err(failed)?;
            }
            "move" => {
                settled = looked_at(wanted.get("to"))?;
                // A database may get another one's name. Nothing else gets a name that is kept for them, and a database keeps its ending
                if is_database(name) != is_kept_for_databases(settled) || is_database(name) != is_database(settled) {
                    return Err("a database");
                }
                let to = self.path.join(settled);
                free(&to)?;
                if !self.files.is_file(&path) {
                    return Err("not there");
                }
                self.files.move_new(&path, &to).map_err(|error| if error.kind() == io::ErrorKind::AlreadyExists { "there already" } else { FAILED })?;
            }
            "remove" if self.files.is_file(&path) => self.files.remove(&path).map_err(failed)?,
            "remove" => {}
            _ => return Err(FAILED),
        }
        told(Object::new(), Some(settled))
    }

    /// Before anything is touched. `came`: how many bytes were handed over, once they were.
    fn has_room(&self, name: &str, adds: bool, announced: Option<i64>, came: Option<usize>) -> Result<(), Refused> {
        let announced = announced.and_then(|bytes| usize::try_from(bytes).ok()).ok_or(FAILED)?;
        let before = if adds { self.there().iter().find(|file| file.path == name).map_or(0, |file| file.size as usize) } else { 0 };
        let size = announced.saturating_add(before);
        if size > LARGEST {
            return Err("too large");
        }
        if came.is_some_and(|came| came != announced) {
            return Err(FAILED);
        }
        self.fits(&|folder| self.files.walk(folder), name, size)
    }

    /// Whether a file may be this large. One that only becomes smaller always may. First what the plugin itself has, then what all of LeafPeek has.
    fn fits(&self, walk: Walk, name: &str, size: usize) -> Result<(), Refused> {
        let path = self.path.join(name);
        if !self.room.goes_by_its_row(&path) {
            let there = self.among_the_small(walk(&self.path));
            let old = there.iter().find(|file| file.path == name).map(|file| file.size as usize);
            let before = old.unwrap_or_default();
            if size > before && size.saturating_add(there.iter().map(|file| file.size as usize).sum::<usize>() - before) > ROOM {
                return Err("no room");
            }
            if old.is_none() && there.len() >= MOST {
                return Err("too many");
            }
        }
        if self.room.has_among(&walk(self.room.folder()), &path, size as u64) { Ok(()) } else { Err("no room") }
    }
}
