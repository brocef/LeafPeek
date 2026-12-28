//! `leafpeek-dev description-font`: learns the bold letters of descriptions from pictures that name their own item. Follows
//! `leafpeek/tools/description_font.py`; what the lines teach is in `bold_learning`.
//!
//! A description's first line is the item's name, in bold. In most pictures of a description LeafPeek already knows the item from something that it reads with
//! the letters it has: the row of a shop, or the inventory's slot, under the mouse. That row's text gives the names that the line can show, so the line labels
//! itself and nobody has to name it. The stat values' letters label themselves from their own lines and from the tables.
//!
//! The description follows the pointer one frame late, so in a recording a line counts only when the frame before showed the same line over the same row's
//! text; a single picture was checked by eye and counts alone. A run never drops letters that the file has unless `--allow-fewer` is given, since each run
//! learns from nothing again.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};

use commands::arguments::Given;
use commands::around::Around;
use host::data_folder::from_home;
use picture::{LetterSet, Mask, Pixels};
use reader::analysis::{Asked, analyse_in_steps};
use reader::descriptions::{DescriptionPanel, candidates, value_boxes, why_no_line};
use reader::inventory::InventoryWindow;
use reader::panels::{Fault, Panel};
use reader::player_shop::PlayerShopWindow;
use reader::shop::ShopWindow;
use types::Json;

use super::Done;
use super::bold_learning::{Line, Size, Stop, dumped, entry_of, improvement, learn, shown};
use super::groups::{Known, is_pair};
use super::letter_files::{self, LetterFile, set_of, word};
use super::repository::Repository;
use super::sources::{files_in, frames, picture, ranged, stem};

/// The panels whose rows and slots give the names' lines their texts.
static WITH_ROWS: &[&dyn Panel] = &[&DescriptionPanel, &PlayerShopWindow, &ShopWindow, &InventoryWindow];
static ALONE: &[&dyn Panel] = &[&DescriptionPanel];

/// What became of each picture or line that gave nothing: which it was, and why.
type Said = Vec<(String, String)>;

/// One run: what is asked, and where everything lies.
struct Run<'a> {
    around: &'a Around,
    set: LetterSet,
    size: Size,
}

/// A line kept as a black and white picture: its white. None when the picture is missing or cannot be read.
fn ink_of(path: &Path) -> Option<Mask> {
    let pixels = picture(path)?;
    Some(Mask::by_rows(pixels.height(), pixels.width(), |row, into| {
        into.iter_mut().zip(pixels.view().row(row)).for_each(|(into, pixel)| *into = [if *pixel == [255; 3] { 255 } else { 0 }]);
    }))
}

fn fault(at: &str, fault: &Fault) -> String {
    format!("description-font: {at}: {}; nothing was written", fault.0)
}

/// The IDs, or None for something else than a list of whole numbers.
fn ids(value: &Json) -> Option<Vec<i64>> {
    value.list()?.iter().map(|id| id.whole().or_else(|| id.truth().map(i64::from))).collect()
}

fn texts(value: &Json) -> Option<Vec<String>> {
    value.list()?.iter().map(|text| text.text().map(str::to_owned)).collect::<Option<Vec<_>>>().filter(|texts| !texts.is_empty())
}

/// The lines in the repository, whose texts were typed. Follows `committed`.
fn committed(folder: &Path, size: Size) -> Result<Vec<Line>, String> {
    let about = folder.join(if size == Size::Bold14 { "names.json" } else { "lines.json" });
    if !about.exists() {
        return Ok(Vec::new());
    }
    let mut entries: Vec<(String, Json)> = letter_files::read(&about)?.iter().map(|(file, entry)| (file.to_owned(), entry.clone())).collect();
    entries.sort_by(|(one, _), (other, _)| one.cmp(other));
    let line = |(file, entry): (String, Json)| {
        let path = folder.join(&file);
        let ink = ink_of(&path).ok_or_else(|| format!("description-font: the committed line {} cannot be read; nothing was written", path.display()))?;
        let wrong = || format!("description-font: {} says too little of {file}; nothing was written", about.display());
        let label = format!("committed {file}");
        Ok(match size {
            Size::Bold14 => {
                let name = entry.text().ok_or_else(wrong)?;
                Line { ink, candidates: vec![name.to_owned()], label, table: false, item: Vec::new(), improved: improvement(name).is_some() }
            }
            Size::Bold12 => {
                let (text, table) = (entry.get("text").and_then(Json::text).ok_or_else(wrong)?, entry.get("table").and_then(Json::truth).ok_or_else(wrong)?);
                Line { ink, candidates: vec![text.to_owned()], label, table, item: entry.get("item").and_then(ids).ok_or_else(wrong)?, improved: false }
            }
        })
    };
    entries.into_iter().map(line).collect()
}

/// The frames that the recording says came after a picture that could not be taken: they do not follow the frame before. Follows `after_failure`.
fn after_failure(events: &Path) -> BTreeSet<String> {
    let (mut found, mut failed) = (BTreeSet::new(), false);
    let text = std::fs::read(events).ok().and_then(|data| String::from_utf8(data).ok()).unwrap_or_default();
    for entry in text.lines().filter_map(|line| Json::parse(line).ok()) {
        match (entry.get("type").and_then(Json::text), entry.get("file").and_then(Json::text)) {
            (Some("capture_failure"), _) => failed = true,
            (Some("frame"), Some(file)) => {
                if failed {
                    found.insert(Path::new(file).file_name().unwrap_or_default().to_string_lossy().into_owned());
                }
                failed = false;
            }
            _ => {}
        }
    }
    found
}

fn name_of(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().into_owned()
}

/// Whether a folder holds kept samples of stat values: a `.json` there says what a sample shows. The folder of debug pictures also keeps a `.json` beside each,
/// saying why it was kept; that one is a folder of pictures. Follows `is_value_samples`.
fn holds_value_samples(folder: &Path) -> bool {
    let about = |path: PathBuf| std::fs::read(path).ok().and_then(|data| Json::parse_bytes(&data).ok());
    files_in(folder, ".json").into_iter().filter_map(about).any(|about| about.get("texts").is_some() && about.get("key").is_some())
}

impl Run<'_> {
    fn path(&self, source: &str) -> PathBuf {
        from_home(source, &self.around.home)
    }

    /// Whether the source is a folder that is no recording.
    fn is_plain_folder(path: &Path) -> bool {
        path.is_dir() && !path.join("frames").is_dir()
    }

    /// What a kept sample says of itself, as a line without its ink's own checks.
    fn sample(&self, path: &Path, about: &Json) -> Option<Line> {
        let ink = || ink_of(&path.with_extension("png"));
        Some(match self.size {
            Size::Bold14 => {
                let (names, text) = (texts(about.get("candidates")?)?, about.get("text")?.text()?);
                Line { candidates: names, label: format!("sample {} ({text})", stem(path)), table: false, item: Vec::new(), improved: false, ink: ink()? }
            }
            Size::Bold12 => {
                let (texts, table) = (texts(about.get("texts")?)?, about.get("table")?.truth()?);
                let (item, label) = (ids(about.get("item")?)?, about.get("label")?.text()?);
                // Named by its path, so that a sample that makes a run clash (a pointer over its value, say) can be found and deleted
                Line { candidates: texts, label: format!("sample {} ({label})", path.with_extension("").display()), table, item, improved: false, ink: ink()? }
            }
        })
    }

    /// The samples that LeafPeek kept while the owner played. One that cannot be read is skipped and told. Follows `kept_samples` and `kept_value_samples`.
    fn samples(&self, folder: &Path, said: &mut Said) -> Vec<Line> {
        let mut paths = files_in(folder, ".json");
        paths.sort_by_key(|path| (python::count(&stem(path)), stem(path)));
        let mut found = Vec::new();
        for path in paths {
            let about = std::fs::read(&path).ok().and_then(|data| Json::parse_bytes(&data).ok());
            match about.and_then(|about| self.sample(&path, &about)) {
                Some(line) => found.push(line),
                None => said.push((format!("sample {}", stem(&path)), format!("unreadable (its description or its picture {})", name_of(&path.with_extension("png"))))),
            }
        }
        found
    }

    /// The name lines of a recording's, a task's result's or a report's frames, each with the names that the row under the mouse can be. Follows `from_pictures`
    /// and `lines_of_frames`.
    fn name_lines(&self, source: &str, said: &mut Said) -> Result<Vec<Line>, String> {
        let paths = frames(source, self.around)?;
        let recording = self.around.recording_path(ranged(source).0).map_err(|ended| ended.0)?;
        let broken = after_failure(&recording.join("recording.jsonl"));
        let asked = Asked { browser: false, letters: self.set, kept: None, panels: WITH_ROWS };
        let mut found = Vec::new();
        let mut before: Option<(Mask, String)> = None;
        for path in &paths {
            let label = format!("{}/{}", name_of(Path::new(source)), stem(path));
            if broken.contains(&name_of(path)) {
                before = None;
            }
            let Some(pixels) = picture(path) else {
                said.push((label, "the picture cannot be read".to_owned()));
                before = None;
                continue;
            };
            let read = analyse_in_steps(&pixels, &asked, &mut |_| ());
            let line = why_no_line(&pixels, &read.readings, &read.areas, self.set).map_err(|why| fault(&label, &why))?;
            let previous = std::mem::replace(&mut before, line.as_ref().ok().cloned());
            match line {
                Err(why) => said.push((label, why.to_owned())),
                Ok((ink, text)) => {
                    let label = format!("{label} ({text})");
                    if paths.len() > 1 && previous.as_ref() != before.as_ref() {
                        said.push((label, "not in the frame before too".to_owned()));
                        continue;
                    }
                    let candidates = candidates(&text).into_iter().map(str::to_owned).collect();
                    found.push(Line { ink, candidates, label, table: false, item: Vec::new(), improved: false });
                }
            }
        }
        Ok(found)
    }

    /// The stat value lines of every description of equipment in one picture. Follows `value_lines_of`.
    fn value_lines_of(&self, pixels: &Pixels, label: &str, said: &mut Said) -> Result<Vec<Line>, String> {
        let read = analyse_in_steps(pixels, &Asked { browser: false, letters: self.set, kept: None, panels: ALONE }, &mut |_| ());
        let mut found = Vec::new();
        for one in value_boxes(pixels, &read.areas, self.set).map_err(|why| fault(label, &why))? {
            let place = format!("{label} at {},{} ({})", one.at.0, one.at.1, one.name.as_deref().unwrap_or("name not read"));
            if !one.skipped.is_empty() {
                said.push((place.clone(), one.skipped.to_owned()));
            }
            for line in one.lines {
                let label = format!("{place} {}", if line.line.label.is_empty() { "?" } else { &line.line.label });
                if line.texts.is_empty() {
                    said.push((label, line.why));
                } else {
                    let item = line.item.into_iter().map(i64::from).collect();
                    found.push(Line { ink: line.line.ink, candidates: line.texts, label, table: line.table, item, improved: false });
                }
            }
        }
        Ok(found)
    }

    /// A source's stat value lines. Pictures that show no description of equipment at all are told once for the source, not once each. Follows
    /// `_value_lines_of_source`.
    fn value_lines(&self, source: &str, said: &mut Said) -> Result<Vec<Line>, String> {
        let path = self.path(source);
        let paths = match () {
            () if path.is_file() => vec![path],
            () if Self::is_plain_folder(&path) && holds_value_samples(&path) => return Ok(self.samples(&path, said)),
            () if Self::is_plain_folder(&path) => files_in(&path, ".png"),
            () => frames(source, self.around)?,
        };
        let (mut found, before) = (Vec::new(), said.len());
        for path in &paths {
            let folder = path.parent().unwrap_or(Path::new(""));
            let folder = if name_of(folder) == "frames" { folder.parent().unwrap_or(folder) } else { folder };
            let label = format!("{}/{}", name_of(folder), stem(path));
            match picture(path) {
                Some(pixels) => found.extend(self.value_lines_of(&pixels, &label, said)?),
                None => said.push((label, "the picture cannot be read".to_owned())),
            }
        }
        if !paths.is_empty() && found.is_empty() && said.len() == before {
            let (count, s) = (paths.len(), if paths.len() > 1 { "s" } else { "" });
            said.push((source.to_owned(), format!("no equipment description in its {count} picture{s}")));
        }
        Ok(found)
    }

    /// Every source's lines, those of the repository first, each once; and what gave none, with why. A source that gave nothing at all is told, and the run goes
    /// on with the others; it stops when every one gave nothing, since only the repository's lines would be read then, which is never what was meant. A task's
    /// folder stops it at once: giving it is almost always a mistake for giving one of its results. Follows `lines_of` and `value_lines_from`.
    fn lines(&self, sources: &[&str], fixtures: &Path) -> Result<(Vec<Line>, Said), String> {
        let (mut found, mut said, mut nothing) = (committed(fixtures, self.size)?, Said::new(), Vec::new());
        for source in sources {
            let (before, path) = ((found.len(), said.len()), self.path(source));
            found.extend(match self.size {
                Size::Bold14 if Self::is_plain_folder(&path) => self.samples(&path, &mut said),
                Size::Bold14 => self.name_lines(source, &mut said)?,
                Size::Bold12 => self.value_lines(source, &mut said)?,
            });
            if (found.len(), said.len()) == before {
                let why = self.nothing_in(source).map_err(|why| format!("description-font: {why}; nothing was written"))?;
                said.push(((*source).to_owned(), why.clone()));
                nothing.push(why);
            }
        }
        if !sources.is_empty() && nothing.len() == sources.len() {
            return Err(format!("description-font: no source gave anything to read ({}); nothing was written", nothing.join("; ")));
        }
        let mut distinct: Vec<Line> = Vec::new();
        for line in found {
            let same = |other: &Line| (&other.ink, &other.candidates, other.table, &other.item) == (&line.ink, &line.candidates, line.table, &line.item);
            if !distinct.iter().any(same) {
                distinct.push(line);
            }
        }
        if self.size == Size::Bold12 {
            let mut once = Said::new();
            said.into_iter().for_each(|one| {
                if !once.contains(&one) {
                    once.push(one)
                }
            });
            said = once;
        }
        Ok((distinct, said))
    }

    /// Why a source gave nothing at all, not even a picture without a line. The error: it is a task's folder, which holds its results each in a folder of their
    /// own. Follows `_nothing_in`.
    fn nothing_in(&self, source: &str) -> Result<String, String> {
        let (path, (name, range)) = (self.path(source), ranged(source));
        let place = if path.exists() { path.clone() } else { self.around.recording_path(name).map_err(|ended| ended.0)? };
        if !place.exists() {
            let samples = path.parent().is_some_and(|parent| name_of(parent) == "samples") && ["bold12", "bold14"].contains(&&*name_of(&path));
            return Ok(if samples {
                format!("{source} was not found: LeafPeek has kept no samples of these letters yet (it makes the folder at the first one)")
            } else {
                format!("{source} was not found: there is no such file or folder, and no recording by that name")
            });
        }
        if let Some((first, last)) = range.filter(|_| place.join("frames").is_dir()) {
            return Ok(format!("{source}: the recording has no frame numbered {first} to {last}"));
        }
        let mut held: Vec<String> = files_in(&place, "").iter().filter(|one| one.join("frames").is_dir()).map(|one| name_of(one)).collect();
        held.sort_by_key(|name| (python::count(name), name.clone()));
        if !held.is_empty() {
            let shown = held.iter().take(3).cloned().collect::<Vec<_>>().join(", ");
            let more = if held.len() > 3 { format!(" and {} more", held.len() - 3) } else { String::new() };
            return Err(format!("{source} holds no samples, pictures or frames itself, only recordings in folders of their own ({shown}{more}); give those"));
        }
        let picture = if place.is_file() { name_of(&place).to_lowercase().ends_with(".png") } else { !files_in(&place, ".png").is_empty() };
        if self.size == Size::Bold14 && picture {
            let why = "the bold14 letters are not learned from single pictures or folders of them; give a recording, a task result, a report or a samples folder";
            return Ok(format!("{source}: {why}"));
        }
        Ok(format!("{source} holds nothing that can be read: no kept samples, no pictures and no frames"))
    }
}

fn or_none(text: String) -> String {
    if text.is_empty() { "none".to_owned() } else { text }
}

pub fn run(given: &Given, around: &Around) -> Done {
    let refused = |why: String| format!("description-font: {why}; nothing was written");
    let set = set_of(given).map_err(refused)?;
    let dry = given.is("dry_run");
    if set == LetterSet::Crossover && !dry {
        return Err(refused("the shared bold letters are not rewritten from pictures; give --font-set windows, or --dry-run".to_owned()));
    }
    let repository = Repository::new(given).map_err(|refusal| format!("description-font: {refusal}"))?;
    let name = given.text("letters").unwrap_or("bold14");
    let size = if name == "bold12" { Size::Bold12 } else { Size::Bold14 };
    let sources = given.texts("sources").unwrap_or_default();
    let (lines, said) = Run { around, set, size }.lines(&sources, &repository.fixtures().join(word(set)).join(name))?;
    let learned = match learn(&lines, Known::default(), size) {
        Ok(learned) => learned,
        Err(Stop::Empty(why)) => return Err(refused(why)),
        Err(Stop::Clash(why)) => {
            println!("nothing was written: {why}");
            if size == Size::Bold12 && lines.iter().any(|line| line.label.starts_with("sample ")) {
                println!(
                    "a kept sample named above can be left out by deleting its .png and .json; when none is named, run again without the samples folder to see \
                     whether one of them clashes"
                );
            }
            return Ok(1);
        }
    };
    let templates = repository.templates();
    let file = LetterFile { templates: &templates, name, set };
    let letters = |all: &mut dyn Iterator<Item = &str>| all.filter(|entry| *entry != " ").map(str::to_owned).collect::<BTreeSet<String>>();
    let before = if file.is_there() { letters(&mut file.read()?.names()) } else { BTreeSet::new() };
    let now = letters(&mut learned.written.iter().map(|(entry, _)| entry.as_str()));
    let of = |some: &mut dyn Iterator<Item = &String>| shown(some.map(String::as_str));
    let lost = of(&mut before.difference(&now));
    let singles: String = now.iter().filter(|entry| !is_pair(entry)).map(String::as_str).collect();
    let new = or_none(of(&mut now.difference(&before)));
    println!("letters: {} ({singles}); new: {new}; lost: {}", python::count(&singles), or_none(lost.clone()));
    let pairs = of(&mut now.iter().filter(|entry| is_pair(entry)));
    if !pairs.is_empty() {
        println!("two letters that touch, learned as one entry: {pairs}");
    }
    learned.one_text.iter().for_each(|line| println!("{line}"));
    if let Some(space) = entry_of(&learned.written, " ") {
        println!("space: {} columns{}", space.after, learned.note.map(|note| format!(" ({note})")).unwrap_or_default());
    }
    let predicted = shown(learned.written.iter().filter(|(entry, found)| found.predicted && entry != " ").map(|(entry, _)| entry.as_str()));
    if !predicted.is_empty() {
        println!("spacing no gap measured, marked predicted: {predicted}");
    }
    learned.report.iter().chain(&said).for_each(|(label, outcome)| println!("{label}: {outcome}"));
    if !learned.report.iter().any(|(_, outcome)| outcome.starts_with("taken: ")) {
        println!("no line was taken; nothing was written");
        return Ok(1);
    }
    if now.is_empty() {
        println!("lines were taken, but no letter was shown by two {}; nothing was written", if size == Size::Bold14 { "names" } else { "texts" });
        return Ok(1);
    }
    if !lost.is_empty() && !given.is("allow_fewer") && set != LetterSet::Crossover {
        let end = if dry { "nothing would be written" } else { "nothing was written" };
        println!("letters the overlay has would be lost ({lost}); give --allow-fewer to write anyway; {end}");
        return Ok(i32::from(!dry));
    }
    if !dry {
        println!("wrote {}", file.write(dumped(&learned.written))?.display());
    }
    Ok(0)
}
