//! Compares the commands that make tables and letters with their book (`tools/answers_making.py`, which says what its lines hold): each is run as a program, in
//! a folder of its own.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::process::Command;

use types::{Json, Object};

use crate::book;
use crate::visits::differences;

fn said(error: impl ToString) -> String {
    error.to_string()
}

fn repository() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn bytes(hex: &str) -> Option<Vec<u8>> {
    hex.as_bytes().chunks(2).map(|two| u8::from_str_radix(std::str::from_utf8(two).ok()?, 16).ok()).collect()
}

fn hex(data: &[u8]) -> String {
    data.iter().map(|byte| format!("{byte:02x}")).collect()
}

fn git(folder: &Path) -> Result<(), String> {
    for words in [&["init", "--quiet"][..], &["add", "."], &["commit", "--quiet", "-m", "made"]] {
        let mut git = Command::new("git");
        git.arg("-C").arg(folder).args(["-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false"]).args(words);
        for who in ["AUTHOR", "COMMITTER"] {
            git.env(format!("GIT_{who}_NAME"), "Nobody").env(format!("GIT_{who}_EMAIL"), "nobody@example.com").env(format!("GIT_{who}_DATE"), "2027-01-01T12:00:00Z");
        }
        if !git.status().map_err(said)?.success() {
            return Err("git could not make a repository".to_owned());
        }
    }
    Ok(())
}

fn lay(case: &Json, folder: &Path) -> Result<(), String> {
    for (name, what) in case.get("files").and_then(Json::object).into_iter().flat_map(Object::iter) {
        let path = folder.join(name);
        if what.get("folder").is_some() {
            std::fs::create_dir_all(&path).map_err(said)?;
            continue;
        }
        let of = |kind: &str| what.get(kind).and_then(Json::text);
        let data = match (of("text"), of("hex"), of("copy")) {
            (Some(text), ..) => text.as_bytes().to_vec(),
            (_, Some(hex), _) => bytes(hex).ok_or("no hexadecimal digits")?,
            (.., Some(copy)) => std::fs::read(repository().join(copy)).map_err(|error| format!("{copy}: {error}"))?,
            _ => return Err(format!("{name} is of a kind that is not known")),
        };
        std::fs::create_dir_all(path.parent().unwrap_or(folder)).map_err(said)?;
        std::fs::write(&path, data).map_err(said)?;
    }
    for name in case.get("gone").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text) {
        let path = folder.join(name);
        if path.is_dir() { std::fs::remove_dir_all(&path) } else { std::fs::remove_file(&path) }.map_err(said)?;
    }
    case.get("git").and_then(Json::text).map_or(Ok(()), |place| git(&folder.join(place)))
}

/// Every file below the folder, by its path from there.
fn held(folder: &Path, within: &str, found: &mut BTreeMap<String, Vec<u8>>) -> Result<(), String> {
    for one in std::fs::read_dir(folder.join(within)).map_err(said)? {
        let one = one.map_err(said)?;
        let name = one.file_name().to_string_lossy().into_owned();
        let path = if within.is_empty() { name.clone() } else { format!("{within}/{name}") };
        if name == ".git" {
            continue;
        }
        if one.path().is_dir() {
            held(folder, &path, found)?;
        } else {
            found.insert(path, std::fs::read(one.path()).map_err(said)?);
        }
    }
    Ok(())
}

fn answered(case: &Json, folder: &Path) -> Result<Json, String> {
    _ = std::fs::remove_dir_all(folder);
    std::fs::create_dir_all(folder).map_err(said)?;
    let folder = &folder.canonicalize().map_err(said)?;
    lay(case, folder)?;
    let (mut before, mut after) = (BTreeMap::new(), BTreeMap::new());
    held(folder, "", &mut before)?;
    let place = folder.to_string_lossy();
    let words = case.get("command").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(|word| word.replace("{folder}", &place));
    let mut program = Command::new(std::env::current_exe().map_err(said)?);
    let done = program.args(words).current_dir(folder).env("LEAFPEEK_DATA", folder.join("data")).env("COLUMNS", "80").output().map_err(said)?;
    held(folder, "", &mut after)?;
    let plain = |data: &[u8]| String::from_utf8_lossy(data).replace(&*place, "{folder}");
    let mut files = Object::new();
    for (name, data) in after.iter().filter(|(name, data)| before.get(*name) != Some(data)) {
        files.set(name, if name.ends_with(".png") { hex(data) } else { plain(data) });
    }
    before.keys().filter(|name| !after.contains_key(*name)).for_each(|name| files.set(name, Json::Null));
    let answer = Object::new().with("exit", i64::from(done.status.code().unwrap_or(-1))).with("out", plain(&done.stdout));
    Ok(answer.with("errors", plain(&done.stderr)).with("files", files).into())
}

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let folder = std::env::temp_dir().join(format!("leafpeek-making-{}", std::process::id()));
    let (mut equal, mut wrong) = (0, 0);
    for text in &book::lines(file, "making")? {
        let case = Json::parse(text)?;
        let mut found = Vec::new();
        differences(case.get("answer").unwrap_or(&Json::Null), &answered(&case, &folder)?, "answer", &mut found);
        if found.is_empty() {
            equal += 1;
            continue;
        }
        wrong += 1;
        println!("{}", case.get("case").and_then(Json::text).unwrap_or_default());
        if show {
            found.iter().take(6).for_each(|(at, why)| println!("    {at}: {why}"));
        }
        if first {
            break;
        }
    }
    _ = std::fs::remove_dir_all(&folder);
    println!("making: {equal} equal, {wrong} different");
    Ok(wrong == 0 && equal > 0)
}
