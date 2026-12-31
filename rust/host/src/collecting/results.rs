//! The results of collection tasks as they lie in the data folder's `tasks/`: how many count, their numbers, and which folders have no task file.
//! Follows the functions at the top of `leafpeek/host/collecting.py`.

use std::collections::{BTreeMap, BTreeSet};
use std::io;
use std::path::{Path, PathBuf};

use files::Files;
use types::Json;

use super::DISCARDED;

const ENTRIES_FILE: &str = "recording.jsonl";
const ABOUT_FILE: &str = "about.json";
/// The form of a recording that this version reads: `FORMAT` in `leafpeek/frames/recording.py`.
const FORMAT: f64 = 1.0;

/// A task's id: no `/`, `.` or `..`, so it cannot lead out of the tasks folder. Follows `TASK`.
pub fn is_task(name: &str) -> bool {
    let small = |letter: u8| letter.is_ascii_lowercase() || letter.is_ascii_digit();
    name.len() <= 60 && name.bytes().next().is_some_and(small) && name.bytes().all(|letter| small(letter) || letter == b'-')
}

pub(super) fn name_of(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().into_owned()
}

/// The digits of a result's name, `<task>-<number>`.
fn digits<'a>(name: &'a str, task: &str) -> Option<&'a str> {
    let digits = name.strip_prefix(task)?.strip_prefix('-')?;
    (!digits.is_empty() && digits.bytes().all(|digit| digit.is_ascii_digit())).then_some(digits)
}

/// The number in a result's name.
pub(super) fn number(name: &str, task: &str) -> Option<u128> {
    digits(name, task)?.parse().ok()
}

/// Whether this is the name of a result of the task.
pub fn is_result(name: &str, task: &str) -> bool {
    digits(name, task).is_some()
}

/// Whether one result folder counts for the task: a recording with the notes `task <task>` and at least one picture. One that is no recording, or a
/// damaged one, does not. Follows `_counts`, and as much of `leafpeek.frames.recording.read_entries` as it needs.
fn counts(files: &dyn Files, folder: &Path, task: &str) -> bool {
    let read = |name: &str| files.read(&folder.join(name)).ok().and_then(|data| files::read_text(&data).ok());
    let Some(text) = read(ENTRIES_FILE) else { return false };
    let mut lines: Vec<&str> = text.split('\n').collect();
    lines.pop(); // what stands behind the last end of a line is a line that is not finished
    let mut entries = lines.into_iter().filter(|line| !line.is_empty()).map(|line| Json::parse(line).ok().filter(|entry| entry.object().is_some()));
    let is = |entry: &Json, kind: &str| entry.get("type").and_then(Json::text) == Some(kind);
    let Some(header) = entries.next().flatten().filter(|header| is(header, "header")) else { return false };
    let mut notes = header.get("notes").cloned();
    // Python looks at these two only in the file's first line, so a header behind an empty line goes without them
    if !text.starts_with('\n') {
        if header.get("format").and_then(Json::number) != Some(FORMAT) {
            return false;
        }
        if files.exists(&folder.join(ABOUT_FILE)) {
            let about = read(ABOUT_FILE).and_then(|text| Json::parse(&text).ok());
            let Some(Json::Object(about)) = about else { return false };
            notes = about.get("notes").cloned().or(notes);
        }
    }
    if notes.as_ref().and_then(Json::text) != Some(format!("task {task}").as_str()) {
        return false;
    }
    for entry in entries {
        match entry {
            None => return false,
            Some(entry) if is(&entry, "frame") => return true,
            Some(_) => {}
        }
    }
    false
}

/// How many results of the task are in `results / task`. A folder that cannot be read is not counted, and neither is anything in `discarded/`.
pub fn count(files: &dyn Files, results: &Path, task: &str) -> usize {
    count_in(files, &results.join(task), task)
}

/// How many are directly in `folder`; 0 when it cannot be listed.
fn count_in(files: &dyn Files, folder: &Path, task: &str) -> usize {
    let found = files.list(folder).unwrap_or_default();
    found.iter().filter(|path| is_result(&name_of(path), task) && counts(files, path, task)).count()
}

/// What is directly in `folder` named `<task>-<n>`, by `n`; none when it cannot be listed.
pub fn numbered(files: &dyn Files, folder: &Path, task: &str, folders_only: bool) -> BTreeMap<u128, PathBuf> {
    let found = files.list(folder).unwrap_or_default();
    let numbered = |path: PathBuf| {
        let number = number(&name_of(&path), task)?;
        (!folders_only || files.is_folder(&path)).then_some((number, path))
    };
    found.into_iter().filter_map(numbered).collect()
}

/// The name of the task's result with the highest number, counted or not: the one that Discard Last offers.
pub fn newest(files: &dyn Files, results: &Path, task: &str) -> Option<String> {
    numbered(files, &results.join(task), task, true).last_key_value().map(|(_, path)| name_of(path))
}

/// A folder in the data folder's `tasks/`. Follows `TaskFolder`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TaskFolder {
    pub name: String,
    pub path: PathBuf,
    /// Results that count, as the panel counts them.
    pub counted: usize,
    /// Results that were moved into its `discarded/`.
    pub discarded: usize,
    /// A task file of its name is in the folder of task files, compared without regard to case.
    pub has_task_file: bool,
    /// Its name is a task's id, as the collector makes them.
    pub made_by_leafpeek: bool,
}

/// The names of the files directly in the folder, for a comparison without regard to case.
fn task_file_names(files: &dyn Files, task_files: &Path) -> io::Result<BTreeSet<String>> {
    Ok(files.list(task_files)?.into_iter().filter(|path| files.is_file(path)).map(|path| python::case_folded(&name_of(&path))).collect())
}

/// The folders directly in `results`, by name; none when it does not exist.
fn folders(files: &dyn Files, results: &Path) -> io::Result<Vec<PathBuf>> {
    let mut found = match files.list(results) {
        Err(error) if files::meant(&error) == io::ErrorKind::NotFound => return Ok(Vec::new()),
        found => found?,
    };
    found.retain(|path| files.is_folder(path));
    found.sort_by_key(|path| name_of(path));
    Ok(found)
}

fn task_file_of(name: &str) -> String {
    python::case_folded(&format!("{name}.yaml"))
}

/// Every folder directly in `results`, by name. A folder's results are counted under its name in small letters, the only task whose results can lie
/// there, since the disks of the Mac and of Windows do not tell `A/` from `a/`. Python also gives the size, which only the command that lists them
/// asks for.
pub fn task_folders(files: &dyn Files, results: &Path, task_files: &Path) -> io::Result<Vec<TaskFolder>> {
    let known = task_file_names(files, task_files)?;
    let folder = |path: PathBuf| {
        let name = name_of(&path);
        let discarded = files.list(&path.join(DISCARDED)).unwrap_or_default().iter().filter(|path| files.is_folder(path)).count();
        let counted = count_in(files, &path, &name.to_lowercase());
        TaskFolder { counted, discarded, has_task_file: known.contains(&task_file_of(&name)), made_by_leafpeek: is_task(&name), name, path }
    };
    Ok(folders(files, results)?.into_iter().map(folder).collect())
}

/// The names of the folders in `results` that have no task file. It opens no file, so the panel starts quickly however many results there are.
pub fn without_task_file(files: &dyn Files, results: &Path, task_files: &Path) -> io::Result<Vec<String>> {
    let known = task_file_names(files, task_files)?;
    Ok(folders(files, results)?.iter().map(|path| name_of(path)).filter(|name| !known.contains(&task_file_of(name))).collect())
}
