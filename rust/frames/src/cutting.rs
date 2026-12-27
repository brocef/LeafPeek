//! Cutting recordings into parts worth keeping, and saying what each is for. Follows `leafpeek/frames/cutting.py`.
//!
//! A part uses the same picture files as the recording it was cut from (a second name for each), so it takes no more room, and stays whole when the
//! other recording is deleted.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};

use files::{Files, as_text};
use types::{Json, Object};

use crate::recording::{ABOUT_FILE, ENTRIES_FILE, number, read_about, read_entries, text};
use crate::{Problem, labels};

fn name_of(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().into_owned()
}

fn pictures_of(entry: &Json) -> Result<Vec<&str>, Problem> {
    if entry.get("file").is_some() {
        return Ok(vec![text(entry, "file")?]);
    }
    entry.get("crops").and_then(Json::list).unwrap_or_default().iter().map(|crop| text(crop, "file")).collect()
}

/// Gives the file a second name, or copies it where a disk cannot do that. Python copies the time of its last change too, which nobody reads.
fn link(files: &dyn Files, from: &Path, to: &Path) -> Result<(), Problem> {
    if let Some(folder) = to.parent() {
        files.make_folders(folder).map_err(Problem::with(folder))?;
    }
    if files.link(from, to).is_ok() {
        return Ok(());
    }
    files.write(to, &files.read(from).map_err(Problem::with(from))?).map_err(Problem::with(to))
}

/// What a part is for.
#[derive(Debug, Clone, Copy)]
pub struct Purpose<'a> {
    pub category: &'a str,
    pub notes: &'a str,
}

/// Makes a recording of the seconds from `start` to `end` of another one. Gives its number of pictures.
pub fn cut(files: &dyn Files, source: &Path, target: &Path, (start, end): (f64, f64), purpose: Purpose) -> Result<usize, Problem> {
    let mut entries = read_entries(files, source).collect::<Result<Vec<_>, _>>()?.into_iter();
    let Some(Json::Object(mut header)) = entries.next() else { return Err(Problem::Value("not enough values to unpack (expected at least 1, got 0)".to_owned())) };
    let mut kept = Vec::new();
    for entry in entries {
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
    if files.exists(target) {
        return Err(Problem::Exists(format!("a recording already exists at {}; choose another name", target.display())));
    }
    if files.resolved(target).ancestors().skip(1).any(|folder| folder == files.resolved(source)) {
        return Err(Problem::Recording("a part cannot be inside the recording it is cut from: it would be deleted with it".to_owned()));
    }
    let missing: Vec<_> = wanted.iter().filter(|name| !files.exists(&source.join(name))).collect();
    if let Some(first) = missing.first() {
        return Err(Problem::Recording(format!("{from} has lost {} pictures of this part, such as {first}", missing.len())));
    }
    let cut_from = Object::new().with("recording", from).with("start", start).with("end", end);
    header.update(Object::new().with("category", purpose.category).with("notes", purpose.notes).with("cut_from", cut_from));
    let building = target.with_file_name(format!(".{}.unfinished", name_of(target))); // so that a part under its own name is always whole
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
        files.write(&entries, &as_text(&lines)).map_err(Problem::with(&entries))?;
        for (frame, label) in labels::read(files, source)?.iter().filter(|(frame, _)| wanted.contains(frame)) {
            labels::save(files, &building, label.object().unwrap_or(&Object::new()))?;
            if let Some(who) = label.get("checked_by").and_then(Json::text).filter(|who| !who.is_empty()) {
                labels::mark_checked(files, &building, frame, who)?;
            }
        }
        files.replace(&building, target).map_err(Problem::with(&building))
    };
    _ = files.remove_all(&building);
    if let Some(above) = building.parent() {
        files.make_folders(above).map_err(Problem::with(above))?;
    }
    // Never into a folder that could not be removed: its files can be second names of another recording's pictures
    files.make_folder(&building).map_err(Problem::with(&building))?;
    if let Err(why) = build() {
        _ = files.remove_all(&building);
        return Err(why);
    }
    Ok(frames)
}

/// Changes what a recording is for. The recording itself is not touched, since it may still be being written.
pub fn describe(files: &dyn Files, path: &Path, category: &str, notes: Option<&str>) -> Result<(), Problem> {
    read_entries(files, path).next().transpose()?.ok_or_else(|| Problem::Fault("the recording is empty".to_owned()))?;
    let mut about = read_about(files, path)?.with("category", category);
    if let Some(notes) = notes {
        about.set("notes", notes);
    }
    let (new, old) = (path.join(format!("{ABOUT_FILE}.new")), path.join(ABOUT_FILE));
    files.write(&new, Json::from(about).written_in_letters().as_bytes()).map_err(Problem::with(&new))?;
    files.replace(&new, &old).map_err(Problem::with(&new))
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
    Ok(Some(Listed { category: said("category")?, name: name.to_owned(), seconds, frames, bytes: alone(files, path), notes: said("notes")? }))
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
