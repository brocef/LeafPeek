//! The results of collection tasks as they lie in the data folder's `tasks/`: how many count, their numbers, and which folders have no task file.
//! Follows the functions at the top of `leafpeek/host/collecting.py`.

use std::collections::{BTreeMap, BTreeSet};
use std::io;
use std::path::{Path, PathBuf};

use files::Files;
use frames::recording::read_entries;
use types::Json;

use super::DISCARDED;
use super::tasks::{Sort, read_all};

/// What the question before a discard says of a result that is damaged, or no recording.
const UNREAD: &str = "(cannot be read)";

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

/// What was found in a result's folder.
#[derive(Debug, Clone)]
pub(super) struct Looked {
    /// Of which sort its pictures are; None when it is no result of the task, or holds no picture.
    sort: Option<Sort>,
    /// In words, what it holds.
    pub about: String,
}

impl Looked {
    /// Whether it counts for a task that needs such pictures; None for either sort.
    pub fn counts(&self, needed: Option<Sort>) -> bool {
        self.sort.is_some_and(|sort| needed.is_none_or(|needed| needed == sort))
    }
}

/// What a result's folder holds. It is a result of the task when it is a recording with its notes and at least one picture; one that is no recording, or damaged before its first picture, is none.
/// `whole`: with all its pictures and its length; else it is read up to its first picture, and `about` says nothing.
pub(super) fn look(files: &dyn Files, path: &Path, task: &str, whole: bool) -> Looked {
    let what = format!("task {task}");
    let (mut pictures, mut last, mut noted, mut result) = (0, 0.0, None, None);
    let found = |result: Option<Option<Sort>>, about: String| Looked { sort: result.flatten(), about };
    for (number, entry) in read_entries(files, path).enumerate() {
        let Ok(entry) = entry else { return found(result, UNREAD.to_owned()) };
        let kind = entry.get("type").and_then(Json::text);
        if number == 0 {
            let notes = entry.get("notes").and_then(Json::text).filter(|_| kind == Some("header") && entry.get("format") != Some(&Json::Bool(true)));
            noted = notes.and_then(|notes| [Sort::Exact, Sort::Browser].into_iter().find(|sort| sort.noted(&what) == notes));
        } else if entry.object().is_none() {
            _ = result.get_or_insert(None);
        }
        if kind == Some("frame") {
            pictures += 1;
            _ = result.get_or_insert(noted);
        }
        if !whole && result.is_some() {
            return found(result, String::new());
        }
        if kind != Some("header")
            && let Some(time) = entry.get("t")
        {
            let Some(time) = time.number() else { return found(result, UNREAD.to_owned()) };
            last = time;
        }
    }
    let many = format!("{pictures} picture{}", if pictures == 1 { "" } else { "s" });
    let long = if pictures > 1 { format!("{}, ", minutes(last)) } else { String::new() };
    let from = if noted == Some(Sort::Browser) { ", from a browser" } else { "" };
    found(result, format!("({long}{many}{from})"))
}

/// `1:05`
pub fn minutes(seconds: f64) -> String {
    let seconds = (seconds as i64).max(0);
    format!("{}:{:02}", seconds / 60, seconds % 60)
}

/// How many results of the task are in `results / task` whose pictures are what it needs; `needed` None: of either sort. A folder that cannot be read is not counted, and neither is anything in `discarded/`.
pub fn count(files: &dyn Files, results: &Path, task: &str, needed: Option<Sort>) -> usize {
    count_in(files, &results.join(task), task, needed)
}

/// How many are directly in `folder`; 0 when it cannot be listed.
fn count_in(files: &dyn Files, folder: &Path, task: &str, needed: Option<Sort>) -> usize {
    let found = files.list(folder).unwrap_or_default();
    found.iter().filter(|path| is_result(&name_of(path), task) && look(files, path, task, false).counts(needed)).count()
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
    let needed: BTreeMap<String, Option<Sort>> = read_all(files, task_files).0.into_iter().map(|task| (task.id, task.pictures)).collect();
    let folder = |path: PathBuf| {
        let name = name_of(&path);
        let discarded = files.list(&path.join(DISCARDED)).unwrap_or_default().iter().filter(|path| files.is_folder(path)).count();
        let counted = count_in(files, &path, &name.to_lowercase(), needed.get(&name.to_lowercase()).copied().flatten());
        TaskFolder { counted, discarded, has_task_file: known.contains(&task_file_of(&name)), made_by_leafpeek: is_task(&name), name, path }
    };
    Ok(folders(files, results)?.into_iter().map(folder).collect())
}

/// The names of the folders in `results` that have no task file. It opens no file, so the panel starts quickly however many results there are.
pub fn without_task_file(files: &dyn Files, results: &Path, task_files: &Path) -> io::Result<Vec<String>> {
    let known = task_file_names(files, task_files)?;
    Ok(folders(files, results)?.iter().map(|path| name_of(path)).filter(|name| !known.contains(&task_file_of(name))).collect())
}
