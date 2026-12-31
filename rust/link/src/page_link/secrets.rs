//! What the overlay and a page know that nobody else does: the one-time code, the lasting keys and their file, and the proofs.
//! Part of `page_link`: a person reviews each change to this file.

use std::collections::HashSet;
use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, PoisonError};

use around::given::{Level, Log, say};
use files::{Files, reason};
use types::{Json, Object};

use crate::sha256;

/// The first line under every proof. The greetings and the proofs stay the same for every number of the connection.
const MARK: &str = "leafpeek-overlay-1";
/// Seconds for which a code is good.
pub const CODE_LASTS: f64 = 600.0;
/// What a file of keys is called.
const FILE: &str = "overlay-page.json";
const LETTERS: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
/// Letters in which 32 bytes are written.
const WRITTEN: usize = 43;

/// 32 bytes: a code, a key, or the random bytes of either side.
pub type Secret = [u8; 32];

/// 32 bytes that nobody can guess, from the operating system.
pub fn random() -> io::Result<Secret> {
    let mut made = [0; 32];
    getrandom::fill(&mut made)?;
    Ok(made)
}

/// The bytes in base64url without its "=".
pub fn written(raw: &Secret) -> String {
    let mut made = String::with_capacity(WRITTEN);
    for three in raw.chunks(3) {
        let number = three.iter().fold(0, |number, &byte| number << 8 | usize::from(byte)) << (8 * (3 - three.len()));
        made.extend((0..=three.len()).filter_map(|n| LETTERS.get(number >> (18 - 6 * n) & 63)).map(|&letter| char::from(letter)));
    }
    made
}

/// Whether `written` could have made this text of 32 bytes. So nothing sent can put a line of its own under a proof.
pub fn is_written(given: &str) -> bool {
    given.len() == WRITTEN && given.bytes().all(|letter| LETTERS.contains(&letter))
}

/// The 32 bytes that `written` made this text of.
pub fn read_back(given: &str) -> Option<Secret> {
    let (mut made, mut waiting, mut bits) = (Vec::with_capacity(32), 0_usize, 0);
    for letter in Some(given).filter(|given| is_written(given))?.bytes() {
        waiting = waiting << 6 | LETTERS.iter().position(|&known| known == letter)?;
        bits += 6;
        if bits >= 8 {
            bits -= 8;
            made.push(u8::try_from(waiting >> bits & 0xff).ok()?);
        }
    }
    made.try_into().ok()
}

/// What shows that its maker knows the secret: an HMAC-SHA-256 over who made it (`word`, "overlay" or "page"), the page's address, the port, and both
/// sides' random bytes. With the word "key" it is the lasting key, which is never sent.
pub fn proof(secret: &Secret, word: &str, address: &str, port: u16, n: &str, m: &str) -> String {
    written(&sha256::hmac(secret, format!("{MARK}\n{word}\n{address}\n{port}\n{n}\n{m}").as_bytes()))
}

/// A one-time code: for one joining, and for 10 minutes. It cannot be printed by mistake: it has no `Debug`.
pub struct Code {
    pub(super) secret: Secret,
    used: AtomicBool,
    ends: f64,
}

impl Code {
    pub fn new(now: f64) -> io::Result<Self> {
        random().map(|secret| Self::of(secret, now))
    }

    /// With bytes that are known already, for the comparison with Python.
    pub fn of(secret: Secret, now: f64) -> Self {
        Self { secret, used: AtomicBool::new(false), ends: now + CODE_LASTS }
    }

    pub fn over(&self, now: f64) -> bool {
        self.used.load(Ordering::Acquire) || now >= self.ends
    }

    pub(super) fn is_used_now(&self) {
        self.used.store(true, Ordering::Release);
    }

    /// The address that brings the code to the page. It stands behind "#", so no browser sends it to the page's server.
    pub fn address(&self, page: &str) -> String {
        format!("{page}/#/overlay/{}", written(&self.secret))
    }
}

/// Logs each line once in a run: whoever knocks at the port again and again does not fill the log.
pub(super) struct Once {
    log: Log,
    said: Mutex<HashSet<String>>,
}

impl Once {
    pub(super) fn new(log: Log) -> Self {
        Self { log, said: Mutex::default() }
    }

    pub(super) fn say(&self, text: impl Into<String>) {
        let text = text.into();
        if self.said.lock().unwrap_or_else(PoisonError::into_inner).insert(text.clone()) {
            say(&self.log, Level::Warning, super::PART, text);
        }
    }
}

/// The lasting keys in `overlay-page.json`, one for each page's address.
pub struct Keys {
    files: Arc<dyn Files>,
    file: PathBuf,
    once: Once,
}

impl Keys {
    pub fn new(files: Arc<dyn Files>, folder: &Path, log: Log) -> Self {
        Self { files, file: folder.join(FILE), once: Once::new(log) }
    }

    /// Deletes what an overlay that was stopped while it wrote the file left beside it, since keys stand in that too. Only for whoever has the port,
    /// so that no other overlay is writing.
    pub fn tidy(&self) {
        let Some(files) = self.file.parent().and_then(|folder| self.files.list(folder).ok()) else { return };
        for file in files.iter().filter(|file| file.file_name().and_then(|name| name.to_str()).is_some_and(is_left)) {
            let _ = self.files.remove(file); // one that cannot be deleted is tried again at the next start
        }
    }

    /// The error is that of a file which is there and cannot be read, so that `put` never writes over the keys of other pages.
    fn read(&self) -> io::Result<Object> {
        let found = match self.files.read(&self.file) {
            Err(error) if files::meant(&error) == ErrorKind::NotFound => return Ok(Object::new()),
            found => String::from_utf8(found?).ok().and_then(|text| Json::parse(&text).ok()),
        };
        if found.is_none() {
            self.once.say(format!("{FILE} cannot be read, so the pages in it are not known any more")); // whoever joined before joins anew
        }
        let Some(Json::Object(found)) = found else { return Ok(Object::new()) };
        Ok(found.into_iter().filter(|(_, key)| key.text().is_some_and(is_written)).collect())
    }

    pub fn get(&self, address: &str) -> Option<Secret> {
        match self.read() {
            Ok(keys) => keys.get(address).and_then(Json::text).and_then(read_back),
            Err(error) => {
                self.once.say(format!("{FILE} cannot be read: {}", reason(&error)));
                None
            }
        }
    }

    /// The error says that it could not be saved; the file is then as it was.
    pub fn put(&self, address: &str, key: &str) -> io::Result<()> {
        let mut keys = self.read()?;
        keys.set(address, key);
        let lines: Vec<_> = keys.into_iter().map(|(address, key)| format!(" {}: {}", Json::from(address).written(), key.written())).collect();
        write_private(&*self.files, &self.file, format!("{{\n{}\n}}", lines.join(",\n")).as_bytes())
    }
}

/// The name of a file while `write_private` writes it.
fn unfinished(name: &str, random: &Secret) -> String {
    format!(".{name}.{}.tmp", sha256::hex(random.first_chunk::<8>().map_or(&[], |some| &some[..])))
}

/// Whether `unfinished` could have given this name to a file of keys.
fn is_left(name: &str) -> bool {
    let middle = name.strip_prefix('.').and_then(|name| name.strip_prefix(FILE)).and_then(|name| name.strip_prefix('.')).and_then(|name| name.strip_suffix(".tmp"));
    middle.is_some_and(|middle| middle.len() == 16 && middle.bytes().all(|digit| matches!(digit, b'0'..=b'9' | b'a'..=b'f')))
}

/// Writes a file that only the player can read (where a system has such modes; on Windows it lies in the player's own folder). It is made under a
/// random name and then renamed, so that nobody finds it half written, or with an older file's mode.
pub fn write_private(files: &dyn Files, file: &Path, content: &[u8]) -> io::Result<()> {
    let (Some(folder), Some(name)) = (file.parent(), file.file_name().and_then(|name| name.to_str())) else { return Err(ErrorKind::InvalidInput.into()) };
    files.make_folders(folder)?;
    let temporary = folder.join(unfinished(name, &random()?));
    let done = files.write_new_private(&temporary, content).and_then(|()| files.replace(&temporary, file));
    if done.is_err() {
        let _ = files.remove(&temporary); // the first error is the one to tell
    }
    done
}

#[cfg(test)]
mod tests {
    use super::{FILE, is_left, random, unfinished};

    #[test]
    fn tidying_looks_for_the_name_that_writing_gives() {
        for random in [[0; 32], [0xff; 32], random().unwrap_or([0x1a; 32])] {
            assert!(is_left(&unfinished(FILE, &random)));
        }
    }
}
