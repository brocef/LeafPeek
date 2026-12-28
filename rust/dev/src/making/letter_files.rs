//! The files of letters in the repository, which `picture/build.rs` puts into the program. Follows `leafpeek/engine/glyphs.py`.

use std::path::{Path, PathBuf};

use commands::arguments::Given;
use picture::{Area, LetterSet, Mask};
use types::{Json, Object};

use super::same;

/// The set that the command writes: the one given, or on a Mac the shared one. On Windows one must be given, so that letters measured there never take the
/// place of the shared ones by mistake. Follows `tool_font_set`.
pub fn set_of(given: &Given) -> Result<LetterSet, String> {
    match given.text("font_set") {
        Some("windows") => Ok(LetterSet::Windows),
        Some(_) => Ok(LetterSet::Crossover),
        None if cfg!(windows) => {
            Err("on Windows, say which font set the letters are for with --font-set (windows, for letters measured from Windows pictures)".to_owned())
        }
        None => Ok(LetterSet::Crossover),
    }
}

pub fn word(set: LetterSet) -> &'static str {
    match set {
        LetterSet::Crossover => "crossover",
        LetterSet::Windows => "windows",
    }
}

pub fn read(path: &Path) -> Result<Object, String> {
    let content = std::fs::read(path).map_err(|error| files::said(&error, path))?;
    match Json::parse_bytes(&content).map_err(|why| format!("{}: {why}", path.display()))? {
        Json::Object(found) => Ok(found),
        _ => Err(format!("{} holds something other than letters", path.display())),
    }
}

/// As Python's `json.dumps(value, indent=1)`, with a line's end behind it.
pub fn write(path: &Path, content: Object) -> Result<(), String> {
    let mut text = String::new();
    engine::seen::indented(&content.into(), Json::written, 0, &mut text);
    text.push('\n');
    std::fs::write(path, text).map_err(|error| files::said(&error, path))
}

/// One file of letters, in one of the sets.
pub struct LetterFile<'a> {
    pub templates: &'a Path,
    pub name: &'a str,
    pub set: LetterSet,
}

impl LetterFile<'_> {
    fn shared(&self) -> PathBuf {
        self.templates.join(format!("{}.json", self.name))
    }

    /// The file that is written: the shared one, or for another set the one that holds only what differs.
    fn own(&self) -> PathBuf {
        match self.set {
            LetterSet::Crossover => self.shared(),
            set => self.templates.join(word(set)).join(format!("{}.json", self.name)),
        }
    }

    /// Whether letters of this set were ever learned.
    pub fn is_there(&self) -> bool {
        self.set == LetterSet::Crossover || self.own().exists()
    }

    /// The letters of the set: the shared file with what differs laid over it. Follows `overlaid` and `merged`.
    pub fn read(&self) -> Result<Object, String> {
        let shared = read(&self.shared())?;
        if self.set == LetterSet::Crossover || !self.own().exists() {
            return Ok(shared);
        }
        let own = read(&self.own())?;
        let nested = shared.get("letters").and_then(Json::object).cloned();
        let mut letters = nested.clone().unwrap_or_else(|| shared.clone());
        letters.update(own.get("letters").and_then(Json::object).cloned().unwrap_or_default());
        for letter in own.get("left_out").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text) {
            letters.remove(letter);
        }
        if nested.is_none() {
            return Ok(letters);
        }
        let mut whole = shared;
        whole.update(own.iter().filter(|(name, _)| !["letters", "left_out"].contains(name)).map(|(name, value)| (name, value.clone())).collect());
        whole.set("letters", letters);
        Ok(whole)
    }

    /// Writes what was learned. For another set than the shared one, only the letters that differ, and those that were not learned as left out; the shared file is
    /// never changed then. Gives the path written. Follows `write_letters` and `overlay_for`.
    pub fn write(&self, learned: Object) -> Result<PathBuf, String> {
        let path = self.own();
        if self.set == LetterSet::Crossover {
            write(&path, learned)?;
            return Ok(path);
        }
        let shared = read(&self.shared())?;
        let nested = shared.get("letters").and_then(Json::object);
        let old = nested.unwrap_or(&shared);
        let new = if nested.is_some() { learned.get("letters").and_then(Json::object).ok_or("no letters were learned")? } else { &learned };
        let differ = new.iter().filter(|(letter, entry)| !old.get(letter).is_some_and(|old| same(old, entry)));
        let differ: Object = differ.map(|(letter, entry)| (letter, entry.clone())).collect();
        let mut left_out: Vec<&str> = old.names().filter(|letter| !new.has(letter)).collect();
        left_out.sort_unstable();
        let mut content = Object::new().with("letters", differ).with("left_out", left_out.into_iter().collect::<Json>());
        if nested.is_some() {
            content.update(learned.iter().filter(|(name, _)| *name != "letters").map(|(name, value)| (name, value.clone())).collect());
        }
        std::fs::create_dir_all(path.parent().unwrap_or(self.templates)).map_err(|error| files::said(&error, &path))?;
        write(&path, content)?;
        Ok(path)
    }
}

/// The ink as rows of `#` and `.`.
pub fn rows(ink: &Mask) -> Vec<String> {
    ink.view().rows().map(|row| row.iter().map(|[pixel]| if *pixel == 0 { '.' } else { '#' }).collect()).collect()
}

/// The ink that rows of `#` and `.` stand for.
pub fn ink(rows: &Json) -> Option<Mask> {
    let rows: Vec<&str> = rows.list()?.iter().map(Json::text).collect::<Option<_>>()?;
    let width = rows.first().map_or(0, |row| row.len());
    Mask::new(rows.len(), width, rows.iter().flat_map(|row| row.bytes()).map(|pixel| [if pixel == b'#' { 255 } else { 0 }]).collect())
}

/// The ink between two columns.
pub fn between(ink: &Mask, left: usize, right: usize) -> Mask {
    ink.view().cut(Area { top: 0, left, height: ink.height(), width: right - left }).copied()
}
