//! `leafpeek recording task-folders`: the collection tasks' results folders, with the space that each uses, and those with no task file in this checkout. It
//! only lists (docs/recordings.md, "Collection tasks", step 3). Follows `_task_folders` in `leafpeek/tools/info.py`.

use std::collections::BTreeMap;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::time::Duration;

use files::{Files, Kind};
use host::collecting::results::task_folders;
use system::{CommandLine, Input, Output, Program};

use crate::around::{Around, Done};

/// How long git may take for one answer.
const PATIENCE: Duration = Duration::from_secs(10);

/// What git prints for these words in the folder, when it ends well; None without git, outside a checkout, or when it takes too long. It only reads.
fn git(around: &Around, folder: &Path, words: &[&str]) -> Option<String> {
    let begin = ["git".into(), "-C".into(), folder.as_os_str().to_owned()];
    let command = CommandLine::words(begin.into_iter().chain(words.iter().map(Into::into)));
    let program = Program { input: Input::Nothing, output: Output::Pipe, errors: Output::Nothing, ..Program::new(command) };
    let child = around.processes.start(program).ok()?;
    let mut output = child.take_output()?;
    // Read on a thread, so that a git that hangs is not waited for longer than that
    let reading = std::thread::spawn(move || {
        let mut found = Vec::new();
        output.read_to_end(&mut found).map(|_| found)
    });
    if child.wait(PATIENCE).ok().flatten() != Some(0) {
        _ = child.end_all();
        return None;
    }
    let found = reading.join().ok()?.ok()?;
    Some(String::from_utf8_lossy(&found).trim_matches(python::is_space).to_owned())
}

/// For each task file on some branch as it is today, without `.yaml` and without regard to case, the branches that have it.
fn branches_with(around: &Around, folder: &Path) -> BTreeMap<String, Vec<String>> {
    let mut found = BTreeMap::<String, Vec<String>>::new();
    let refs = git(around, folder, &["for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes"]).unwrap_or_default();
    for one in refs.lines().filter(|one| !one.is_empty() && !one.ends_with("/HEAD")) {
        let branch = one.strip_prefix("refs/heads/").unwrap_or(one);
        let branch = branch.strip_prefix("refs/remotes/").unwrap_or(branch);
        // The full name: a tag or a local branch with the short name would otherwise be read instead
        for path in git(around, folder, &["ls-tree", "--name-only", one, "--", "./"]).unwrap_or_default().lines() {
            let name = python::case_folded(path.rsplit('/').next().unwrap_or(path));
            if let Some(task) = name.strip_suffix(".yaml") {
                found.entry(task.to_owned()).or_default().push(branch.to_owned());
            }
        }
    }
    found
}

/// Which checkout and branch the task files are from, and whether they are in a checkout at all.
fn checkout(around: &Around, task_files: &Path) -> (String, bool) {
    let Some(top) = git(around, task_files, &["rev-parse", "--show-toplevel"]) else { return ("not a git checkout".to_owned(), false) };
    let top = PathBuf::from(top);
    let at = if let Some(branch) = git(around, task_files, &["symbolic-ref", "--short", "-q", "HEAD"]) {
        format!("branch {branch}")
    } else if let Some(commit) = git(around, task_files, &["rev-parse", "--short", "HEAD"]) {
        format!("detached at {commit}")
    } else {
        "branch unknown".to_owned()
    };
    (format!("checkout {}, {at}", top.display()), true)
}

/// The bytes that deleting the folder would free: every file below it with no other link. None on any error.
fn free(files: &dyn Files, folder: &Path) -> Option<u64> {
    let (mut bytes, mut waiting) = (0, vec![folder.to_path_buf()]);
    while let Some(folder) = waiting.pop() {
        for path in files.list(&folder).ok()? {
            match files.itself(&path).ok()? {
                Kind::Folder => waiting.push(path),
                Kind::File if files.names(&path).ok()? == 1 => bytes += files.about(&path).ok()?.size,
                _ => {}
            }
        }
    }
    Some(bytes)
}

fn size(bytes: Option<u64>) -> String {
    match bytes.map(|bytes| bytes as f64) {
        None => "size unknown".to_owned(),
        Some(bytes) if bytes < 1e9 => format!("{:.0} MB", bytes / 1e6),
        Some(bytes) => format!("{:.1} GB", bytes / 1e9),
    }
}

/// The folder `tasks` of the copy of the repository in which this program lies; None for a player's.
pub fn beside() -> Option<PathBuf> {
    of_the_copy_with(&std::env::current_exe().ok()?)
}

/// The same for the program at this path.
pub fn of_the_copy_with(program: &Path) -> Option<PathBuf> {
    program.ancestors().find(|folder| folder.join("rust/Cargo.toml").is_file()).map(|top| top.join("tasks"))
}

pub fn run(task_files: Option<&Path>, around: &Around) -> Done {
    let (files, out) = (&*around.shelf.files, &around.out);
    let task_files = task_files.map(Path::to_path_buf).or_else(beside).unwrap_or_else(|| PathBuf::from("tasks"));
    let results = around.data_folder(true)?.join("tasks");
    if !files.is_folder(&task_files) {
        around.errors.line(format!("No task files at {}: run it in a copy of the repository, or name the folder with --task-files", task_files.display()));
        return Ok(2);
    }
    let found = match task_folders(files, &results, &task_files) {
        Ok(found) => found,
        Err(error) => {
            let which = if files.list(&task_files).is_err() { &task_files } else { &results };
            around.errors.line(format!("Cannot read {}: {}", which.display(), files::reason(&error)));
            return Ok(1);
        }
    };
    if found.is_empty() {
        out.line(format!("No task results in {}.", results.display()));
        return Ok(0);
    }
    out.line(format!("Task results in {}", results.display()));
    let (where_from, known) = checkout(around, &task_files);
    out.line(format!("Task files from {} ({where_from})", task_files.display()));
    let left = found.iter().filter(|folder| !folder.has_task_file).count();
    let elsewhere = if known && left > 0 { branches_with(around, &task_files) } else { BTreeMap::new() };
    let mut total = Some(0);
    for folder in &found {
        let (mut marks, bytes) = (Vec::new(), free(files, &folder.path));
        if !folder.has_task_file {
            total = total.zip(bytes).map(|(total, bytes)| total + bytes);
            marks.push("no task file in this checkout".to_owned());
            if let Some(branches) = elsewhere.get(&python::case_folded(&folder.name)) {
                marks.push(format!("on branch{} {}", if branches.len() == 1 { "" } else { "es" }, branches.join(", ")));
            }
        }
        if !folder.made_by_leafpeek {
            marks.push("not made by LeafPeek".to_owned());
        }
        let discarded = if folder.discarded == 0 { String::new() } else { format!("{} discarded", folder.discarded) };
        let marks = if marks.is_empty() { String::new() } else { format!("  {}", marks.join("; ")) };
        out.line(format!("  {:<20} {:>3} counted  {discarded:<11} {:>8}{marks}", folder.name, folder.counted, size(bytes)));
    }
    if left == 0 {
        out.line("Every folder has a task file in this checkout.");
        return Ok(0);
    }
    let (s, has) = if left == 1 { ("", "has") } else { ("s", "have") };
    out.line(format!(
        "{left} folder{s} {has} no task file in this checkout ({}). Check the branches named, then delete as docs/recordings.md, \"Collection tasks\", step 3 \
         says, once not needed.",
        size(total)
    ));
    Ok(0)
}
