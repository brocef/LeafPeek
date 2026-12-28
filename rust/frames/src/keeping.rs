//! Keeping at most a set number of the pictures that the Capture button saves and of debug pictures, by deleting the oldest (docs/design.md, sections
//! 8.4 and 14.2). Follows `leafpeek/frames/keeping.py`.
//!
//! Every change made here on the disk goes through `change`, which checks what it is given, so that nothing but a capture, its dot name (the name it has
//! while it is deleted) or a debug picture can ever be renamed or deleted here. Recordings of moments that failed are the matter of `failed`.

use std::collections::BTreeMap;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, PoisonError};

use engine::Log;
use files::{Files, Kind};
use python::json::repr_text;
use types::Json;

use crate::recording::{ENTRIES_FILE, FRAMES_FOLDER, read_entries};
use crate::{Problem, failed};

/// At most so many captures, or debug pictures, are deleted each time a limit is applied.
const BOUND: usize = 10;
/// The notes of the captures that a player asks for: with the overlay's Capture button, and with Capture on the web page. Only captures with exactly one
/// of these notes are counted, so changing a text would keep the captures saved before it for ever.
pub const CAPTURE_NOTE: &str = "saved with the overlay's Capture button";
pub const PAGE_CAPTURE_NOTE: &str = "saved with Capture on LeafPeek's web page";
const CAPTURE_NOTES: [&str; 2] = [CAPTURE_NOTE, PAGE_CAPTURE_NOTE];
/// The one picture of a capture, in its folder of pictures.
const FIRST: &str = "000001.png";
const ENDINGS: [&str; 2] = [".png", ".json"];

/// Whether these are so many digits from 0 to 9, and not those of another script.
fn digits(text: &str, count: usize) -> bool {
    text.len() == count && text.bytes().all(|digit| digit.is_ascii_digit())
}

/// The day and the time of a name, such as 20261208 and 140312, as one number to sort by; None when there is no such day or time.
fn when(day: &str, time: &str) -> Option<u64> {
    let part = |text: &str, from: usize, to: usize| text.get(from..to)?.parse::<u64>().ok();
    let (year, month, date) = (part(day, 0, 4)?, part(day, 4, 6)?, part(day, 6, 8)?);
    let (hour, minute, second) = (part(time, 0, 2)?, part(time, 2, 4)?, part(time, 4, 6)?);
    let leap = year.is_multiple_of(4) && (!year.is_multiple_of(100) || year.is_multiple_of(400));
    let days = match month {
        2 => 28 + u64::from(leap),
        4 | 6 | 9 | 11 => 30,
        1..=12 => 31,
        _ => 0,
    };
    let right = year > 0 && (1..=days).contains(&date) && hour < 24 && minute < 60 && second < 60;
    right.then(|| part(day, 0, 8).zip(part(time, 0, 6)).map(|(day, time)| day * 1_000_000 + time)).flatten()
}

/// What stands before the first hyphen when it is so many digits, and what stands after it.
fn cut_digits(text: &str, count: usize) -> Option<(&str, &str)> {
    text.split_once('-').filter(|(first, _)| digits(first, count))
}

/// Debug pictures by the time in their name: the second, the millionths, and the rest of the name.
pub type PictureKey = (u64, u32, String);

/// The order of a debug picture by the time in its name (without .png or .json), or None when the name is not one. Older ones have no millionths.
pub fn picture_key(stem: &str) -> Option<PictureKey> {
    let (day, rest) = cut_digits(stem, 8)?;
    let (time, rest) = cut_digits(rest, 6)?;
    let (micro, rest) = match cut_digits(rest, 6) {
        Some((micro, rest)) => (micro.parse().ok()?, rest),
        None => (0, rest),
    };
    if rest.is_empty() || rest.contains('\n') {
        return None;
    }
    Some((when(day, time)?, micro, rest.to_owned()))
}

fn is_picture_file(name: &str) -> bool {
    ENDINGS.iter().any(|ending| name.strip_suffix(ending).is_some_and(|stem| picture_key(stem).is_some()))
}

/// The day, the time and the number of a name that a capture can have: `capture-20261208-140312`, or with `-2` after it.
fn capture_parts(name: &str) -> Option<(&str, &str, Option<&str>)> {
    let (day, rest) = cut_digits(name.strip_prefix("capture-")?, 8)?;
    let (time, number) = rest.split_once('-').map_or((rest, None), |(time, number)| (time, Some(number)));
    (digits(time, 6) && number.is_none_or(|number| !number.is_empty() && digits(number, number.len()))).then_some((day, time, number))
}

fn dot_name(name: &str) -> String {
    format!(".{name}.deleting")
}

/// The name of the capture whose dot name this is.
fn dotted(name: &str) -> Option<&str> {
    name.strip_prefix('.')?.strip_suffix(".deleting").filter(|name| capture_parts(name).is_some())
}

/// Captures by the time in their name, and of one second by their number: by how many digits it has first, since it can be longer than any number of Rust.
pub type CaptureKey = (u64, usize, String);

/// None for a name that LeafPeek gives no capture: the numbers begin with 2, and have no zero in front.
pub fn capture_key(name: &str) -> Option<CaptureKey> {
    let (day, time, number) = capture_parts(name)?;
    let number = match number {
        None => "1",
        Some("1") => return None,
        Some(number) if number.starts_with('0') => return None,
        Some(number) => number,
    };
    Some((when(day, time)?, number.len(), number.to_owned()))
}

/// The value of the setting `screenshots_kept` or `debug_pictures_kept`, or its default where there is none that is a whole number of at least 1.
pub fn current(value: Option<&Json>, default: usize) -> usize {
    match value {
        Some(Json::Whole(number @ 1..)) => usize::try_from(*number).unwrap_or(usize::MAX),
        Some(Json::Huge(digits)) if !digits.starts_with('-') => usize::MAX,
        _ => default,
    }
}

/// One change on the disk, always of something directly in a folder.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Change<'a> {
    /// A capture to its dot name, or back.
    Rename(&'a str, &'a str),
    /// A capture's folder under its dot name.
    DeleteFolder(&'a str),
    /// A debug picture's .png or .json.
    DeleteFile(&'a str),
}

/// What the disk holds in a folder, by name, without following links.
fn entries(files: &dyn Files, folder: &Path) -> io::Result<BTreeMap<String, Kind>> {
    let named = |path: PathBuf| Ok((path.file_name().unwrap_or_default().to_string_lossy().into_owned(), files.itself(&path)?));
    files.list(folder)?.into_iter().map(named).collect()
}

/// Refuses every change but the three for which this module is there.
fn check(files: &dyn Files, folder: &Path, change: Change) -> Result<(), Problem> {
    let (action, name, new_name, wanted) = match change {
        Change::Rename(name, new_name) => ("rename", name, Some(new_name), Kind::Folder),
        Change::DeleteFolder(name) => ("delete folder", name, None, Kind::Folder),
        Change::DeleteFile(name) => ("delete file", name, None, Kind::File),
    };
    let refused = |why: String| Err(Problem::Value(format!("{action}: {why}")));
    for given in [Some(name), new_name].into_iter().flatten() {
        if given.contains(['/', '\\']) || ["", ".", ".."].contains(&given) {
            return refused(format!("{} is not a bare name", repr_text(given)));
        }
    }
    if files.itself(folder).is_ok_and(|kind| kind == Kind::Other) {
        return refused(format!("the folder {} is a symbolic link", folder.display()));
    }
    let (within, called, place) = (folder.file_name().unwrap_or_default(), repr_text(name), folder.display());
    match change {
        Change::DeleteFolder(_) if within != "recordings" || dotted(name).is_none() => return refused(format!("{called} in {place} is not a capture being deleted")),
        Change::Rename(_, new_name) => {
            let pair = |plain: &str, dot: &str| capture_parts(plain).is_some() && dot == dot_name(plain);
            if within != "recordings" {
                return refused(format!("{called} in {place} is not a capture"));
            }
            if !pair(name, new_name) && !pair(new_name, name) {
                return refused(format!("{called} to {} is not a capture to its dot name or back", repr_text(new_name)));
            }
        }
        Change::DeleteFile(_) if within != "debug" || !is_picture_file(name) => return refused(format!("{called} in {place} is not a debug picture")),
        _ => {}
    }
    let path = folder.join(name);
    if files.itself(&path).map_err(Problem::with(&path))? != wanted {
        return refused(format!("{called} in {place} is not a {}", if wanted == Kind::File { "regular file" } else { "folder" }));
    }
    Ok(())
}

/// The one function that changes anything on the disk. Follows `_change`.
pub fn change(files: &dyn Files, folder: &Path, change: Change) -> Result<(), Problem> {
    check(files, folder, change)?;
    match change {
        Change::Rename(name, new_name) => {
            let (from, to) = (folder.join(name), folder.join(new_name));
            if files.itself(&to).is_ok() {
                return Err(Problem::Exists(format!("{new_name} is already there"))); // the system would replace an empty folder and say nothing
            }
            files.replace(&from, &to).map_err(Problem::with(&from))
        }
        Change::DeleteFolder(name) => files.remove_all(&folder.join(name)).map_err(Problem::with(&folder.join(name))),
        Change::DeleteFile(name) => files.remove(&folder.join(name)).map_err(Problem::with(&folder.join(name))),
    }
}

/// Whether a capture holds exactly its entries and its one picture, none of them a link.
fn holds_only_its_picture(files: &dyn Files, path: &Path) -> bool {
    let holds = |folder: &Path, wanted: &[(&str, Kind)]| {
        entries(files, folder).is_ok_and(|found| found.len() == wanted.len() && wanted.iter().all(|(name, kind)| found.get(*name) == Some(kind)))
    };
    holds(path, &[(ENTRIES_FILE, Kind::File), (FRAMES_FOLDER, Kind::Folder)]) && holds(&path.join(FRAMES_FOLDER), &[(FIRST, Kind::File)])
}

/// A recording's header, and whether it has a picture's entry; None when it cannot be read.
fn header(files: &dyn Files, path: &Path) -> Result<Option<(Json, bool)>, Problem> {
    let found = match read_entries(files, path).collect::<Result<Vec<_>, _>>() {
        Ok(found) => found,
        Err(why @ Problem::Fault(_)) => return Err(why),
        Err(_) => return Ok(None),
    };
    let mut framed = false;
    for entry in found.iter().skip(1) {
        if entry.object().is_none() {
            return Err(Problem::Fault(format!("an entry of {} is {}, and no object", path.display(), entry.repr())));
        }
        if entry.get("type").and_then(Json::text) == Some("frame") {
            framed = true;
            break; // what stands behind it is not looked at
        }
    }
    Ok(found.into_iter().next().map(|header| (header, framed)))
}

/// Whether nobody has given it a category.
fn is_unsorted(header: &Json) -> bool {
    header.get("category").is_none_or(|category| category.is_null() || category.text() == Some(""))
}

/// Whether this folder is a capture that a player asked for, and nobody has sorted it or put anything into it.
fn passes(files: &dyn Files, path: &Path) -> Result<bool, Problem> {
    if !holds_only_its_picture(files, path) {
        return Ok(false);
    }
    let Some((header, framed)) = header(files, path)? else { return Ok(false) };
    Ok(framed && header.get("notes").and_then(Json::text).is_some_and(|note| CAPTURE_NOTES.contains(&note)) && is_unsorted(&header))
}

/// The captures that the limit counts in this folder of recordings, the oldest first. Names are checked before anything is read.
pub fn counted_captures(files: &dyn Files, folder: &Path) -> Result<Vec<String>, Problem> {
    let Ok(found) = entries(files, folder) else { return Ok(Vec::new()) }; // no recordings yet
    let folders = found.into_iter().filter(|(_, kind)| *kind == Kind::Folder);
    let mut named: Vec<_> = folders.filter_map(|(name, _)| Some((capture_key(&name)?, name))).collect();
    named.sort();
    let mut counted = Vec::new();
    for (_, name) in named {
        if passes(files, &folder.join(&name))? {
            counted.push(name);
        }
    }
    Ok(counted)
}

/// The debug pictures that the limit counts in this folder, by their name without .png or .json, the oldest first: both files are there, under a name
/// with a real time in it.
pub fn counted_pictures(files: &dyn Files, folder: &Path) -> Vec<String> {
    let found = entries(files, folder).unwrap_or_default();
    let is_file = |name: &str| found.get(name) == Some(&Kind::File);
    let stems = found.keys().filter_map(|name| name.strip_suffix(".png")).filter(|stem| is_file(&format!("{stem}.png")) && is_file(&format!("{stem}.json")));
    let mut keyed: Vec<_> = stems.filter_map(|stem| Some((picture_key(stem)?, stem.to_owned()))).collect();
    keyed.sort();
    keyed.into_iter().map(|(_, stem)| stem).collect()
}

/// Whether what a deletion left behind was meant to be kept: it holds more than a capture does, or has a category.
fn is_meant_to_be_kept(files: &dyn Files, path: &Path) -> Result<bool, Problem> {
    let fits = |found: &BTreeMap<String, Kind>, wanted: &[(&str, Kind)]| found.iter().all(|(name, kind)| wanted.contains(&(name, *kind)));
    let Ok(top) = entries(files, path) else { return Ok(true) };
    if !fits(&top, &[(ENTRIES_FILE, Kind::File), (FRAMES_FOLDER, Kind::Folder)]) {
        return Ok(true);
    }
    if top.contains_key(FRAMES_FOLDER) && !entries(files, &path.join(FRAMES_FOLDER)).is_ok_and(|frames| fits(&frames, &[(FIRST, Kind::File)])) {
        return Ok(true);
    }
    Ok(header(files, path)?.is_some_and(|(header, _)| !is_unsorted(&header)))
}

/// Applies the two limits, each in one thread at a time.
pub struct Keeper {
    files: Arc<dyn Files>,
    log: Log,
    captures: Mutex<()>,
    pictures: Mutex<()>,
}

/// What is counted, how many of it are kept, and the one just written, which is never deleted.
struct Limit<'a> {
    kind: &'a str,
    counted: Vec<String>,
    kept: usize,
    just: Option<&'a str>,
}

impl Keeper {
    pub fn new(files: Arc<dyn Files>, log: Log) -> Self {
        Self { files, log, captures: Mutex::new(()), pictures: Mutex::new(()) }
    }

    fn change(&self, folder: &Path, what: Change) -> Result<(), Problem> {
        change(&*self.files, folder, what)
    }

    /// Gives a capture its dot name, checks it again, and deletes it; gives it its name back when it no longer passes, since somebody sorted it meanwhile.
    /// Whether it was deleted.
    fn delete_capture(&self, folder: &Path, name: &str) -> Result<bool, Problem> {
        let dot = dot_name(name);
        self.change(folder, Change::Rename(name, &dot))?;
        if passes(&*self.files, &folder.join(&dot))? {
            return self.change(folder, Change::DeleteFolder(&dot)).map(|()| true);
        }
        match self.change(folder, Change::Rename(&dot, name)) {
            Ok(()) => self.log.info(&format!("the capture {name} changed while it was being deleted, and is kept")),
            Err(why) if why.is_file() => {
                self.log.warning(&format!("the capture {name} changed while it was being deleted; {dot} could not be renamed back ({why}), so it is left as it is and kept"))
            }
            Err(why) => return Err(why),
        }
        Ok(false)
    }

    /// The picture first: when this stops half-way, only the small .json is left.
    fn delete_picture(&self, folder: &Path, stem: &str) -> Result<bool, Problem> {
        for ending in ENDINGS {
            self.change(folder, Change::DeleteFile(&format!("{stem}{ending}")))?;
        }
        Ok(true)
    }

    fn apply(&self, limit: Limit, delete: impl Fn(&str) -> Result<bool, Problem>) -> Result<Vec<String>, Problem> {
        let Limit { kind, counted, kept, just } = limit;
        let over = counted.len().saturating_sub(kept);
        let (mut deleted, mut failed, mut kept_back) = (Vec::new(), Vec::new(), 0);
        // The one just written, or one that fails, is not replaced by a newer one
        for name in counted.iter().take(over.min(BOUND)).filter(|name| Some(name.as_str()) != just) {
            match delete(name) {
                Ok(true) => deleted.push(name.clone()),
                Ok(false) => kept_back += 1,
                Err(why) if why.is_file() => failed.push(format!("{name} ({})", why.reason())),
                Err(why) => return Err(why),
            }
        }
        let left = over.saturating_sub(deleted.len() + kept_back);
        if !deleted.is_empty() {
            let later = if left > 0 { format!("; {} deleted, {left} more over the limit are left for later", deleted.len()) } else { String::new() };
            self.log.info(&format!("kept {kept} {kind}; deleted the oldest: {}{later}", deleted.join(", ")));
        }
        if !failed.is_empty() {
            self.log.warning(&format!("could not delete the oldest {kind}: {}", failed.join(", ")));
        }
        Ok(deleted)
    }

    /// Deletes the oldest unsorted captures in this folder of recordings beyond `kept`, at most `BOUND`. Gives their names.
    pub fn captures(&self, folder: &Path, kept: usize, just: Option<&str>) -> Result<Vec<String>, Problem> {
        let _one = self.captures.lock().unwrap_or_else(PoisonError::into_inner);
        let counted = counted_captures(&*self.files, folder)?;
        self.apply(Limit { kind: "captures", counted, kept, just }, |name| self.delete_capture(folder, name))
    }

    /// The same for the folder of debug pictures; `just` is the picture just written, without .png or .json.
    pub fn debug_pictures(&self, folder: &Path, kept: usize, just: Option<&str>) -> Result<Vec<String>, Problem> {
        let _one = self.pictures.lock().unwrap_or_else(PoisonError::into_inner);
        let counted = counted_pictures(&*self.files, folder);
        self.apply(Limit { kind: "debug pictures", counted, kept, just }, |stem| self.delete_picture(folder, stem))
    }

    /// Handles the folders under a dot name that a deletion left when it stopped: they get their name back when they were meant to be kept, and are
    /// deleted otherwise.
    pub fn leftovers(&self, folder: &Path) -> Result<(), Problem> {
        let _one = self.captures.lock().unwrap_or_else(PoisonError::into_inner);
        let Ok(found) = entries(&*self.files, folder) else { return Ok(()) };
        for dot in found.into_iter().filter(|(_, kind)| *kind == Kind::Folder).map(|(name, _)| name) {
            let Some(name) = dotted(&dot) else { continue };
            let kept = is_meant_to_be_kept(&*self.files, &folder.join(&dot))?;
            match self.change(folder, if kept { Change::Rename(&dot, name) } else { Change::DeleteFolder(&dot) }) {
                Ok(()) if kept => self.log.info(&format!("renamed {dot} back to {name}: it holds more than its picture, or has a category")),
                Ok(()) => self.log.info(&format!("deleted the leftover {dot} of a deletion that stopped")),
                Err(why) if why.is_exists() => self.log.warning(&format!("{dot} is left as it is: it was to be renamed back, but {name} is taken")),
                Err(why) if why.is_file() => self.log.warning(&format!("could not handle the leftover {dot} ({})", why.reason())),
                Err(why) => return Err(why),
            }
        }
        Ok(())
    }

    /// What `leafpeek run` does when it starts, in the data folder: the leftovers, also those of moments that failed, then both limits.
    pub fn at_start(&self, data: &Path, captures_kept: usize, pictures_kept: usize) {
        let (recordings, debug) = (data.join("recordings"), data.join("debug"));
        let told = |what: &str, why: Problem| self.log.error(&format!("the {what} limit could not be applied at start: {why}"));
        self.leftovers(&recordings).unwrap_or_else(|why| told("leftover deletions", why));
        failed::remove_leftovers(&*self.files, &self.log, &recordings);
        self.captures(&recordings, captures_kept, None).map_or_else(|why| told("capture", why), |_| ());
        self.debug_pictures(&debug, pictures_kept, None).map_or_else(|why| told("debug picture", why), |_| ());
    }
}
