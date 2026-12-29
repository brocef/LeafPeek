//! Compares the commands that make tables and letters with their book (`tools/answers_making.py`, which says what its lines hold): each is run as a program, in
//! a folder of its own.

use std::collections::BTreeMap;
use std::fmt::Write;
use std::path::{Path, PathBuf};
use std::process::Command;

use types::{Json, Object};

use crate::making::{collecting, tables, taught};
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

/// A picture's size, and its values as the book writes them.
fn pixels(data: &[u8]) -> Option<Json> {
    let pixels = engine::png_files::decoded(data)?;
    let mut hex = String::with_capacity(pixels.width() * pixels.height() * 6);
    for value in pixels.view().rows().flat_map(<[[u8; 3]]>::as_flattened) {
        _ = write!(hex, "{value:02x}");
    }
    let size: Json = [pixels.height(), pixels.width()].into_iter().map(|side| Json::from(side as i64)).collect();
    Some(Object::new().with("size", size).with("pixels", hex).into())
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

/// Copies a folder of the repository with everything in it.
fn copy(from: &Path, to: &Path) -> Result<(), String> {
    std::fs::create_dir_all(to).map_err(said)?;
    for one in std::fs::read_dir(from).map_err(|error| format!("{}: {error}", from.display()))? {
        let one = one.map_err(said)?;
        let (path, to) = (one.path(), to.join(one.file_name()));
        if path.is_dir() { copy(&path, &to)? } else { _ = std::fs::copy(&path, &to).map_err(said)? }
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
        if let Some(from) = what.get("copies").and_then(Json::text) {
            copy(&repository().join(from), &path)?;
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

/// What a command wrote, with the folder's name left out.
#[cfg(not(windows))]
fn as_elsewhere(text: &str, folder: &str) -> String {
    text.replace(folder, "{folder}")
}

/// On Windows the ends of lines, the marks between folders and the words for a missing file are its own, as with Python there; the book is a Mac's.
#[cfg(windows)]
fn as_elsewhere(text: &str, folder: &str) -> String {
    let text = text.replace("\r\n", "\n").replace(&folder.replace('\\', r"\\"), "{folder}").replace(folder, "{folder}");
    let missing = "[Errno 2] No such file or directory";
    let text = text.replace("[WinError 2] The system cannot find the file specified", missing).replace("[WinError 3] The system cannot find the path specified", missing);
    let mut parts = text.split("{folder}");
    let mut plain = parts.next().unwrap_or_default().to_owned();
    for part in parts {
        // A path goes on to the end of its line, or to a sign that no name of the book has
        let end = part.find(['\n', '\'', '"', ';', ')']).unwrap_or(part.len());
        let (path, rest) = part.split_at(end);
        plain += &format!("{{folder}}{}{rest}", path.replace(r"\\", "/").replace('\\', "/"));
    }
    plain
}

fn answered(case: &Json, folder: &Path) -> Result<Json, String> {
    if case.get("learn").is_some() {
        return taught::answer(case).ok_or_else(|| "the case cannot be read".to_owned());
    }
    _ = std::fs::remove_dir_all(folder);
    std::fs::create_dir_all(folder).map_err(said)?;
    let whole = folder.canonicalize().map_err(said)?;
    // Windows calls it `\\?\C:\...`, and below such a name it takes no `/` for a mark between folders; no player's folder is written so
    let folder = &whole.to_str().and_then(|name| name.strip_prefix(r"\\?\")).map_or(whole.clone(), PathBuf::from);
    lay(case, folder)?;
    let (mut before, mut after) = (BTreeMap::new(), BTreeMap::new());
    held(folder, "", &mut before)?;
    let place = folder.to_string_lossy();
    let mut answer = if case.get("collect").is_some() {
        collecting::play(case, folder).ok_or("the case cannot be read")?
    } else {
        let words = case.get("command").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(|word| word.replace("{folder}", &place));
        let mut words: Vec<String> = words.collect();
        // The book is a Mac's, where the shared letters are meant when none are named; on Windows they must be
        if cfg!(windows) && words.first().is_some_and(|command| command == "minimap-font" || command == "description-font") && !words.iter().any(|word| word == "--font-set") {
            words.extend(["--font-set", "crossover"].map(str::to_owned));
        }
        let mut program = Command::new(std::env::current_exe().map_err(said)?);
        let done = program.args(words).current_dir(folder).env("LEAFPEEK_DATA", folder.join("data")).env("COLUMNS", "80").output().map_err(said)?;
        let text = |data: &[u8]| String::from_utf8_lossy(data).into_owned();
        Object::new().with("exit", i64::from(done.status.code().unwrap_or(-1))).with("out", text(&done.stdout)).with("errors", text(&done.stderr))
    };
    held(folder, "", &mut after)?;
    let plain = |text: &str| as_elsewhere(text, &place);
    let mut files = Object::new();
    for (name, data) in after.iter().filter(|(name, data)| before.get(*name) != Some(data)) {
        // Written again as it was, but with the ends of lines that Windows has
        if cfg!(windows) && before.get(name).is_some_and(|before| before.iter().eq(data.iter().filter(|&&byte| byte != b'\r'))) {
            continue;
        }
        // Python and Rust pack the same picture differently
        if name.ends_with(".png") && before.get(name).is_some_and(|before| pixels(before) == pixels(data)) {
            continue;
        }
        if name.ends_with(".png") {
            files.set(name, pixels(data).unwrap_or(Json::Null));
            continue;
        }
        let mut text = plain(&String::from_utf8_lossy(data));
        if name.ends_with("/recording.jsonl")
            && let Some((header, entries)) = text.split_once('\n')
        {
            let notes = Json::parse(header)?.get("notes").and_then(Json::text).unwrap_or_default().to_owned();
            text = format!("{notes}\n{entries}");
        }
        files.set(name, text);
    }
    before.keys().filter(|name| !after.contains_key(*name)).for_each(|name| files.set(name, Json::Null));
    for name in ["out", "errors"] {
        let text = plain(answer.get(name).and_then(Json::text).unwrap_or_default());
        answer.set(name, text);
    }
    Ok(answer.with("files", files).into())
}

/// The text of a table as version 0.3 would have written it: without the price that an NPC shop pays and the words about it, which came after that version.
fn without_prices(text: &str) -> String {
    const FIELD: &str = ", \"npc_price\": ";
    let text = text.replace(tables::PRICE_WORDS, "");
    let mut parts = text.split(FIELD);
    let first = parts.next().unwrap_or_default().to_owned();
    parts.fold(first, |plain, part| plain + part.trim_start_matches(|letter: char| letter.is_ascii_digit()))
}

/// Takes the prices out of the tables that a case wrote. Whether there were any.
fn take_prices_out(answer: &mut Json) -> bool {
    let Json::Object(answer) = answer else { return false };
    let Some(Json::Object(files)) = answer.get("files") else { return false };
    let plain: Object = files.iter().map(|(name, text)| (name, text.text().map_or_else(|| text.clone(), |text| without_prices(text).into()))).collect();
    let had = plain != *files;
    answer.set("files", plain);
    had
}

/// `book`: "making", or "cutting" (`tools/answers_cutting.py`), whose lines have the same form.
pub fn compare(file: &Path, book: &str, show: bool, first: bool) -> Result<bool, String> {
    let folder = std::env::temp_dir().join(format!("leafpeek-{book}-{}", std::process::id()));
    let (mut equal, mut wrong, mut priced) = (0, 0, 0);
    for text in &crate::book::lines(file, book)? {
        let case = Json::parse(text)?;
        let mut found = Vec::new();
        let mut answer = answered(&case, &folder)?;
        if case.get("case").and_then(Json::text).is_some_and(|name| name.starts_with("tables")) {
            priced += usize::from(take_prices_out(&mut answer));
        }
        differences(case.get("answer").unwrap_or(&Json::Null), &answer, "answer", &mut found);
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
    if priced > 0 {
        println!("{book}: compared without `npc_price` and the words about it in {priced} cases, since version 0.3 did not keep what an NPC shop pays");
    }
    println!("{book}: {equal} equal, {wrong} different");
    Ok(wrong == 0 && equal > 0)
}
