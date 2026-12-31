//! The files of a plugin that a page shuts in (docs/browser-reader.md, "A plugin's files"). The plugin asks for one thing at a time by a text, and what it writes comes beside that text, whole or not at all.
//!
//! **Everything is looked at here once more,** as if nobody had done so before: the kit, which has the same rules (`web/plugin-kit/src/files.ts`), runs in the plugin's own worker, and the plugin can go around it.
//! `tests/plugin-files.json` holds both to the same cases. How much a plugin hands over in a while is limited before anything reaches this program (`allowed.ts`).
//!
//! A name is one word without a folder, so whatever a plugin asks for lies in its own folder.

use std::io;
use std::path::PathBuf;
use std::sync::Arc;

use files::{Files, Found, Memory};
use host::plugins::is_of_windows;
use types::{Json, Object};

/// Bytes of one file. `rust.ts` hands over no more either.
const LARGEST: usize = 1_000_000;
/// Bytes that a plugin's files may have together, and how many files there may be. The guard goes by the first too.
pub const ROOM: usize = 5_000_000;
const MOST: usize = 200;
const LONGEST_NAME: usize = 100;

/// Why nothing came of it, in the words by which the kit knows it.
type Refused = &'static str;
const FAILED: Refused = "failed";

/// What came of it, for the plugin. `read`: the path and the size of the file whose bytes go with it.
pub struct Came {
    pub told: Json,
    pub read: Option<(PathBuf, usize)>,
}

/// One plugin's folder.
pub struct Folder {
    pub files: Arc<Memory>,
    pub path: PathBuf,
}

fn is_name(name: &str) -> bool {
    let plain = |letter: char| matches!(letter, 'a'..='z' | '0'..='9' | '_' | '-');
    let mut words = name.split('.');
    let first = words.next().unwrap_or_default();
    let mut endings = words.peekable();
    let begins = first.starts_with(|letter: char| letter.is_ascii_lowercase() || letter.is_ascii_digit()) && first.chars().all(plain);
    name.len() <= LONGEST_NAME && begins && endings.peek().is_some() && endings.all(|word| !word.is_empty() && word.chars().all(plain))
}

fn looked_at(name: Option<&Json>) -> Result<&str, Refused> {
    let name = name.and_then(Json::text).filter(|name| is_name(name)).ok_or("no name")?;
    if is_of_windows(name.split('.').next().unwrap_or_default()) { Err("name of Windows") } else { Ok(name) }
}

impl Folder {
    /// `bytes`: what came beside the text.
    pub fn does(&self, text: &[u8], bytes: &[u8]) -> Came {
        match Json::parse_bytes(text).map_err(|_| FAILED).and_then(|wanted| self.done(&wanted, bytes)) {
            Ok(came) => came,
            Err(why) => Came { told: Object::new().with("refused", why).into(), read: None },
        }
    }

    fn there(&self) -> Vec<Found> {
        self.files.walk(&self.path)
    }

    fn done(&self, wanted: &Json, bytes: &[u8]) -> Result<Came, Refused> {
        let does = wanted.get("does").and_then(Json::text).unwrap_or_default();
        let told = |told: Object| Ok(Came { told: told.into(), read: None });
        if does == "list" {
            let one = |file: Found| Json::from(Object::new().with("name", file.path).with("size", file.size as i64));
            return told(Object::new().with("files", self.there().into_iter().filter(|file| is_name(&file.path)).map(one).collect::<Json>()));
        }
        let name = looked_at(wanted.get("name"))?;
        let path = self.path.join(name);
        let failed = |_: io::Error| FAILED;
        match does {
            "read" => {
                let size = self.there().into_iter().find(|file| file.path == name).map(|file| file.size as usize);
                return Ok(Came { told: Object::new().with("there", size.is_some()).into(), read: size.map(|size| (path, size)) });
            }
            "write" | "append" => {
                self.has_room(name, does == "append", wanted.get("bytes").and_then(Json::whole), bytes)?;
                self.files.make_folders(&self.path).map_err(failed)?;
                // Each is one step: whatever breaks, the file is the old one or the new one. What is added changes only the last parts of a file, so no more than those is saved
                if does == "append" { self.files.append(&path, bytes) } else { self.files.write(&path, bytes) }.map_err(failed)?;
            }
            "move" => {
                let to = self.path.join(looked_at(wanted.get("to"))?);
                if !self.files.is_file(&path) {
                    return Err("not there");
                }
                self.files.move_new(&path, &to).map_err(|error| if error.kind() == io::ErrorKind::AlreadyExists { "there already" } else { FAILED })?;
            }
            "remove" if self.files.is_file(&path) => self.files.remove(&path).map_err(failed)?,
            "remove" => {}
            _ => return Err(FAILED),
        }
        told(Object::new())
    }

    /// Before anything is touched. What only becomes smaller always has room.
    fn has_room(&self, name: &str, adds: bool, announced: Option<i64>, bytes: &[u8]) -> Result<(), Refused> {
        let announced = announced.and_then(|bytes| usize::try_from(bytes).ok()).ok_or(FAILED)?;
        let there = self.there();
        let old = there.iter().find(|file| file.path == name).map(|file| file.size as usize);
        let before = old.unwrap_or_default();
        let size = announced.saturating_add(if adds { before } else { 0 });
        if size > LARGEST {
            return Err("too large");
        }
        if announced != bytes.len() {
            return Err(FAILED);
        }
        if size > before && there.iter().map(|file| file.size as usize).sum::<usize>() - before + size > ROOM {
            return Err("no room");
        }
        if old.is_none() && there.len() >= MOST { Err("too many") } else { Ok(()) }
    }
}
