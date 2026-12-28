//! Cutting recordings into parts worth keeping, and saying what each is for. Follows `leafpeek/frames/cutting.py`.
//!
//! A part uses the same picture files as the recording it was cut from (a second name for each), so it takes no more room, and stays whole when the
//! other recording is deleted. For the same reason nothing here ever writes into a picture that is there: it can be another recording's under a second name.

use std::collections::{BTreeMap, BTreeSet};
use std::hash::{BuildHasher, RandomState};
use std::io::ErrorKind;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

use files::{Files, Hold, as_text};
use types::{Json, Object};

use crate::recording::{ABOUT_FILE, ENTRIES_FILE, number, read_about, read_entries, text};
use crate::{Problem, gaps, labels};

fn name_of(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().into_owned()
}

fn pictures_of(entry: &Json) -> Result<Vec<&str>, Problem> {
    if entry.get("file").is_some() {
        return Ok(vec![text(entry, "file")?]);
    }
    entry.get("crops").and_then(Json::list).unwrap_or_default().iter().map(|crop| text(crop, "file")).collect()
}

/// Whether a recording's list may call a picture so: `frames/000001.png`, or a PNG file beside the list. Such a name leads neither out of the recording nor to
/// the list, the labels or anything else that LeafPeek writes there, on any system: Windows takes both strokes, leaves out points and spaces at the end of a name,
/// and has a meaning of its own for `:`.
fn is_a_picture_s(name: &str) -> bool {
    let plain = |part: &str| !part.is_empty() && !part.ends_with(['.', ' ']);
    let is_png = name.rsplit_once('.').is_some_and(|(_, ending)| ending.eq_ignore_ascii_case("png"));
    is_png && !name.contains(['\\', ':', '\0']) && name.split('/').all(plain)
}

/// Gives the file a second name, or copies it into a new file where a disk cannot do that. Where there is a file already it is refused: writing into that one
/// would change every recording that shares it. Python copies the time of its last change too, which nobody reads.
fn link(files: &dyn Files, from: &Path, to: &Path) -> Result<(), Problem> {
    if let Some(folder) = to.parent() {
        files.make_folders(folder).map_err(Problem::with(folder))?;
    }
    if files.link(from, to).is_ok() {
        return Ok(());
    }
    files.write_new_private(to, &files.read(from).map_err(Problem::with(from))?).map_err(Problem::with(to))
}

/// Between a part's name and the digits of its own that the folder has in which it is built.
const UNFINISHED: &str = ".unfinished";
const LOCK: &str = ".lock";

fn lock_of(folder: &Path) -> PathBuf {
    folder.with_file_name(name_of(folder) + LOCK)
}

/// The folder in which one cut builds its part, which no other cut uses. While the cut is at work it holds a file beside the folder, so that others can tell
/// this folder from one that a cut left behind; the system lets go of the file however the program ends.
struct Building<'a> {
    files: &'a dyn Files,
    folder: PathBuf,
    /// None on a disk that cannot hold files: there nobody removes what a cut leaves behind.
    _held: Option<Hold>,
}

impl<'a> Building<'a> {
    fn new(files: &'a dyn Files, target: &Path) -> Result<Self, Problem> {
        for _ in 0..100 {
            let digits = RandomState::new().hash_one(target);
            let folder = target.with_file_name(format!(".{}{UNFINISHED}-{digits:016x}", name_of(target)));
            let lock = lock_of(&folder);
            let held = match files.hold(&lock, true) {
                Ok(held) => Some(held),
                Err(why) if files::knows_no_locks(&why) => None,
                // Another cut took it for a leftover before it was held, and removes it
                Err(why) if why.kind() == ErrorKind::WouldBlock || files::meant(&why) == ErrorKind::AlreadyExists => continue,
                Err(why) => {
                    _ = files.remove(&lock); // nobody else has this name
                    return Err(Problem::File(lock, why));
                }
            };
            if !files.exists(&lock) {
                continue; // as above, but it is removed already: what is held now has no name, and would protect nothing
            }
            files.make_folder(&folder).map_err(|why| {
                _ = files.remove(&lock);
                Problem::File(folder.clone(), why)
            })?;
            return Ok(Self { files, folder, _held: held });
        }
        Err(Problem::Fault(format!("no folder could be made to build {} in", name_of(target))))
    }
}

/// Once the part has its own name there is no such folder any more, and only the file goes.
impl Drop for Building<'_> {
    fn drop(&mut self) {
        _ = self.files.remove_all(&self.folder);
        _ = self.files.remove(&lock_of(&self.folder));
    }
}

/// Removes what cuts left behind that broke off, and nothing of one that is still at work.
fn remove_leftovers(files: &dyn Files, target: &Path) {
    let Some(folder) = target.parent() else { return };
    let ours = |name: &str| {
        let name = name.strip_suffix(LOCK).unwrap_or(name);
        let digits = name.strip_prefix('.')?.rsplit_once(UNFINISHED)?.1.strip_prefix('-')?;
        (digits.len() == 16 && digits.bytes().all(|byte| byte.is_ascii_hexdigit())).then(|| folder.join(name))
    };
    let found: BTreeSet<PathBuf> = files.list(folder).unwrap_or_default().iter().filter_map(|path| ours(&name_of(path))).collect();
    for left in found {
        let lock = lock_of(&left);
        match files.hold(&lock, false) {
            Ok(_held) => {
                _ = files.remove_all(&left);
                if !files.exists(&left) {
                    _ = files.remove(&lock);
                }
            }
            // A cut makes the file before the folder, and removes it after
            Err(why) if files::meant(&why) == ErrorKind::NotFound => _ = files.remove_all(&left),
            Err(_) => {}
        }
    }
    // Python's cuts all built a part in one folder, and the next of them removed it
    _ = files.remove_all(&target.with_file_name(format!(".{}{UNFINISHED}", name_of(target))));
}

fn taken(target: &Path) -> Problem {
    Problem::Exists(format!("a recording already exists at {}; choose another name", target.display()))
}

/// What a part is for.
#[derive(Debug, Clone, Copy)]
pub struct Purpose<'a> {
    pub category: &'a str,
    pub notes: &'a str,
}

/// Makes a recording of the seconds from `start` to `end` of another one. Gives its number of pictures. When it does, every file of the part is there and on
/// the disk itself, so that the other recording can be deleted.
pub fn cut(files: &dyn Files, source: &Path, target: &Path, (start, end): (f64, f64), purpose: Purpose) -> Result<usize, Problem> {
    let mut entries = read_entries(files, source).collect::<Result<Vec<_>, _>>()?.into_iter();
    let Some(Json::Object(mut header)) = entries.next() else { return Err(Problem::Value("not enough values to unpack (expected at least 1, got 0)".to_owned())) };
    let marks = labels::read(files, source); // before the first picture: the other recording can be deleted at any moment
    let mut kept = Vec::new();
    for entry in entries {
        let entry = gaps::in_part(&entry, start)?.unwrap_or(entry);
        if (start..=end).contains(&number(&entry, "t")?) {
            kept.push(entry);
        }
    }
    let (mut frames, mut wanted) = (0, BTreeSet::new());
    for entry in &kept {
        if text(entry, "type")? == "frame" {
            frames += 1;
            wanted.extend(pictures_of(entry)?);
        }
    }
    let (from, said) = (name_of(source), |time: f64| python::json::repr_number(time));
    if frames == 0 {
        return Err(Problem::Recording(format!("{from} has no frames between {} and {} seconds", said(start), said(end))));
    }
    // A second name for the list itself, or for a file elsewhere, would let what is written into the part change that file
    if let Some(name) = wanted.iter().find(|name| !is_a_picture_s(name)) {
        let name = python::json::repr_text(name);
        return Err(Problem::Recording(format!("{from} is damaged: it calls a picture {name}, which is no name of a picture in it; nothing was cut")));
    }
    if files.exists(target) {
        return Err(taken(target));
    }
    if files.resolved(target).ancestors().skip(1).any(|folder| folder == files.resolved(source)) {
        return Err(Problem::Recording("a part cannot be inside the recording it is cut from: it would be deleted with it".to_owned()));
    }
    let size = |folder: &Path, name: &str| files.about(&folder.join(name)).ok().filter(|about| !about.folder).map(|about| about.size);
    let sizes: BTreeMap<&str, Option<u64>> = wanted.iter().map(|&name| (name, size(source, name))).collect();
    let missing: Vec<_> = sizes.iter().filter(|(_, size)| size.is_none()).map(|(name, _)| name).collect();
    if let Some(first) = missing.first() {
        return Err(Problem::Recording(format!("{from} has lost {} pictures of this part, such as {first}", missing.len())));
    }
    let cut_from = Object::new().with("recording", from).with("start", start).with("end", end);
    header.remove(NEEDED_BY); // what rests on the whole recording may not rest on this part
    header.update(Object::new().with("category", purpose.category).with("notes", purpose.notes).with("cut_from", cut_from));
    if let Some(above) = target.parent() {
        files.make_folders(above).map_err(Problem::with(above))?;
    }
    remove_leftovers(files, target);
    let marks = marks?;
    // In a folder of another name, so that a part under its own name is always whole
    let built = Building::new(files, target)?;
    let building = &built.folder;
    let build = || {
        let mut lines = Json::from(header.clone()).written_in_letters() + "\n";
        for entry in &kept {
            let time = python::rounded(number(entry, "t")? - start, 4);
            let entry = entry.object().cloned().unwrap_or_default().with("t", time);
            lines += &(Json::from(entry).written_in_letters() + "\n");
        }
        for name in &wanted {
            link(files, &source.join(name), &building.join(name))?;
        }
        let entries = building.join(ENTRIES_FILE);
        files.write(&entries, &as_text(&lines)).and_then(|()| files.sync(&entries)).map_err(Problem::with(&entries))?;
        for (frame, label) in marks.iter().filter(|(frame, _)| wanted.contains(frame)) {
            labels::save(files, building, label.object().unwrap_or(&Object::new()))?;
            if let Some(who) = label.get("checked_by").and_then(Json::text).filter(|who| !who.is_empty()) {
                labels::mark_checked(files, building, frame, who)?;
            }
        }
        let pictures: Vec<PathBuf> = wanted.iter().map(|name| building.join(name)).collect();
        for picture in &pictures {
            files.sync(picture).map_err(Problem::with(picture))?;
        }
        let folders: BTreeSet<&Path> = pictures.iter().filter_map(|picture| picture.parent()).chain([building.as_path()]).collect();
        for folder in folders {
            files.sync_folder(folder).map_err(Problem::with(folder))?;
        }
        // The last look before the part gets its name, whatever happened meanwhile
        let lost: Vec<_> = sizes.iter().filter(|(name, before)| size(building, name) != **before).map(|(name, _)| name).collect();
        if let Some(first) = lost.first() {
            return Err(Problem::Recording(format!("{} pictures of this part were lost while it was made, such as {first}; nothing was cut", lost.len())));
        }
        // It may have been going away since before its labels were looked for, and then nobody knows whether it had any
        if marks.is_empty() && (!files.is_file(&source.join(ENTRIES_FILE)) || sizes.iter().any(|(name, before)| size(source, name) != *before)) {
            return Err(Problem::Recording(format!("{} was deleted or moved while a part was cut from it, and its labels may be missing; nothing was cut", name_of(source))));
        }
        files.replace(building, target).map_err(|why| if files.exists(target) { taken(target) } else { Problem::File(building.clone(), why) })
    };
    build()?;
    if let Some(above) = target.parent().filter(|above| !above.as_os_str().is_empty()) {
        files.sync_folder(above).map_err(|why| {
            let why = Problem::File(above.to_path_buf(), why);
            Problem::Recording(format!("the part is at {}, but the disk may not have it yet; do not delete {} ({why})", target.display(), name_of(source)))
        })?;
    }
    Ok(frames)
}

/// What rests on a recording, in its `about.json`: references of work items, and paths of tests.
const NEEDED_BY: &str = "needed_by";

/// What rests on the recording with this header. The error says that nobody can tell: such a recording is kept.
pub fn needed_by(header: &Json) -> Result<Vec<String>, Problem> {
    let Some(all) = header.get(NEEDED_BY) else { return Ok(Vec::new()) };
    let all = all.list().and_then(|all| all.iter().map(|one| one.text().map(str::to_owned)).collect());
    all.ok_or_else(|| Problem::Recording(format!("{NEEDED_BY} in its {ABOUT_FILE} is damaged; mend it by hand, and keep the recording until then")))
}

/// Notes that something rests on a recording, so that it is not deleted.
pub fn needed(files: &dyn Files, path: &Path, by: &str) -> Result<(), Problem> {
    change_about(files, path, |header, about| {
        let mut all = needed_by(header)?;
        if !all.iter().any(|one| one == by) {
            all.push(by.to_owned());
        }
        about.set(NEEDED_BY, Json::List(all.into_iter().map(Json::from).collect()));
        Ok(())
    })
}

/// Notes that nothing rests on a recording any more, and gives what did.
pub fn not_needed(files: &dyn Files, path: &Path) -> Result<Vec<String>, Problem> {
    change_about(files, path, |header, about| {
        let all = needed_by(header)?;
        about.remove(NEEDED_BY);
        Ok(all)
    })
}

/// Changes what a recording is for. The recording itself is not touched, since it may still be being written.
pub fn describe(files: &dyn Files, path: &Path, category: &str, notes: Option<&str>) -> Result<(), Problem> {
    change_about(files, path, |header, about| {
        needed_by(header)?; // else somebody would take the recording for sorted
        about.set("category", category);
        if let Some(notes) = notes {
            about.set("notes", notes);
        }
        Ok(())
    })
}

/// How long a program waits for another one that changes what is said about a recording, which takes a moment, and how often it looks.
const WAITS: (Duration, Duration) = (Duration::from_secs(10), Duration::from_millis(10));

/// Holds the file that whoever changes an `about.json` in this folder holds meanwhile. The file stays for ever: were it deleted, two programs could each hold one
/// of that name. None on a disk that cannot hold files.
fn hold_abouts(files: &dyn Files, folder: &Path) -> Result<Option<Hold>, Problem> {
    let (lock, begun) = (folder.join(".about.lock"), Instant::now());
    loop {
        let mut held = files.hold(&lock, false);
        if held.as_ref().is_err_and(|why| files::meant(why) == ErrorKind::NotFound) {
            held = files.hold(&lock, true);
        }
        match held {
            Ok(held) => return Ok(Some(held)),
            Err(why) if files::knows_no_locks(&why) => return Ok(None),
            // Another program holds it, or made it at this very moment
            Err(why) if why.kind() == ErrorKind::WouldBlock || files::meant(&why) == ErrorKind::AlreadyExists => {
                if begun.elapsed() >= WAITS.0 {
                    return Err(Problem::Recording("another program has been changing what is said about the recordings for too long; nothing was changed".to_owned()));
                }
                std::thread::sleep(WAITS.1);
            }
            Err(why) => return Err(Problem::File(lock, why)),
        }
    }
}

/// Changes what was said about a recording later, and leaves the rest of it as it is. `change` gets the header with all that was said by then, and the
/// contents of `about.json`; nothing is written when it fails. No other LeafPeek changes the file meanwhile.
pub(crate) fn change_about<T>(files: &dyn Files, path: &Path, change: impl FnOnce(&Json, &mut Object) -> Result<T, Problem>) -> Result<T, Problem> {
    let header = || read_entries(files, path).next().transpose()?.ok_or_else(|| Problem::Fault("the recording is empty".to_owned()));
    header()?; // no file is made beside what is no recording
    let held = hold_abouts(files, path.parent().unwrap_or(path))?;
    let (header, mut about) = (header()?, read_about(files, path)?);
    let changed = change(&header, &mut about)?;
    // What a program left half written that broke off: nobody else is at work now
    let is_left = |file: &PathBuf| name_of(file).strip_prefix(ABOUT_FILE).is_some_and(|rest| rest.ends_with(".new"));
    for left in files.list(path).unwrap_or_default().iter().filter(|file| held.is_some() && is_left(file)) {
        _ = files.remove(left);
    }
    let (new, old) = (path.join(format!("{ABOUT_FILE}-{:016x}.new", RandomState::new().hash_one(path))), path.join(ABOUT_FILE));
    let written = files.write(&new, Json::from(about).written_in_letters().as_bytes()).and_then(|()| files.sync(&new)).and_then(|()| files.replace(&new, &old));
    written.map_err(|why| {
        _ = files.remove(&new);
        Problem::File(new.clone(), why)
    })?;
    files.sync_folder(path).map_err(Problem::with(path))?;
    Ok(changed)
}

/// One recording in a list of them. Python has a tuple.
#[derive(Debug, Clone, PartialEq, PartialOrd)]
pub struct Listed {
    pub category: String,
    pub name: String,
    pub seconds: f64,
    pub frames: usize,
    /// The bytes that deleting it alone would free.
    pub bytes: u64,
    pub notes: String,
    /// What rests on it, or why nobody can tell.
    pub needed_by: Result<Vec<String>, String>,
}

/// The recordings of a folder.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Listing {
    /// By category and name.
    pub found: Vec<Listed>,
    /// By name: those with something in them that no LeafPeek writes, and what it is. Python stops at the first of them.
    pub odd: Vec<(String, String)>,
}

/// Every recording in this folder. What is no recording, or has a line that cannot be read, is left out.
pub fn listing(files: &dyn Files, recordings: &Path) -> Result<Listing, Problem> {
    let mut all = Listing::default();
    for path in files.list(recordings).map_err(Problem::with(recordings))? {
        let name = name_of(&path);
        if name.starts_with('.') {
            continue; // a part that is not finished
        }
        match listed(files, &path, &name) {
            Ok(one) => all.found.extend(one),
            // It is a recording, and somebody may have said that it is needed
            Err(Problem::Recording(_)) if files.is_file(&path.join(ENTRIES_FILE)) && read_about(files, &path).is_err() => {
                all.odd.push((name, format!("its {ABOUT_FILE} cannot be read; keep it until that is mended")));
            }
            Err(Problem::Recording(_) | Problem::Value(_)) => {}
            Err(Problem::Fault(why)) => all.odd.push((name, why)),
            Err(why) => return Err(why),
        }
    }
    all.found.sort_by(|one, other| (&one.category, &one.name).cmp(&(&other.category, &other.name)));
    Ok(all)
}

/// None for a recording with nothing in it, not even a header.
fn listed(files: &dyn Files, path: &Path, name: &str) -> Result<Option<Listed>, Problem> {
    let entries = read_entries(files, path).collect::<Result<Vec<_>, _>>()?;
    let Some((header, body)) = entries.split_first() else { return Ok(None) };
    let said = |field: &str| header.get(field).map_or(Ok(""), |_| text(header, field)).map(str::to_owned);
    let mut frames = 0;
    for entry in body {
        frames += usize::from(text(entry, "type")? == "frame");
    }
    let seconds = body.last().map_or(Ok(0.0), |last| number(last, "t"))?;
    Ok(Some(Listed {
        category: said("category")?,
        name: name.to_owned(),
        seconds,
        frames,
        bytes: alone(files, path),
        notes: said("notes")?,
        needed_by: needed_by(header).map_err(|why| why.to_string()),
    }))
}

/// The bytes of the files at any depth in the folder that have no other name. What cannot be looked at counts nothing.
fn alone(files: &dyn Files, folder: &Path) -> u64 {
    let (mut bytes, mut waiting): (u64, Vec<PathBuf>) = (0, vec![folder.to_path_buf()]);
    while let Some(folder) = waiting.pop() {
        for path in files.list(&folder).unwrap_or_default() {
            if files.itself(&path).is_ok_and(|kind| kind == files::Kind::Folder) {
                waiting.push(path);
            } else if files.is_file(&path) && files.names(&path).is_ok_and(|names| names == 1) {
                bytes += files.about(&path).map_or(0, |about| about.size);
            }
        }
    }
    bytes
}
