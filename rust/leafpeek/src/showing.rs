//! `leafpeek recording shows` and `find`: what a recording shows, by the words of `tasks/words.txt`, and which recordings show what somebody asks for
//! (docs/recordings.md, "What a recording shows"). `find` changes nothing. `shows` writes only what is said about a recording, in its `about.json`.

use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};

use engine::engine::choose_set;
use files::Files;
use frames::Problem;
use frames::recording::read_entries;
use frames::replay::load_pixels;
use frames::shown::{Numbered, Shown, number_of, pictures, ranges};
use host::collecting::results::{is_task, numbered};
use system::System;
use types::Json;

use crate::arguments::Given;
use crate::around::{Around, Done};
use crate::development::tasks::{Computer, Kind, Line, Task, read_all};
use crate::program::VERSION;
use crate::recordings::wrong;
use crate::sights::{self, FOUND, Word, words};
use crate::task_folders;

/// The most stretches of pictures that are told of one word.
const TOLD: usize = 6;

const TO_SELL: &str = "to-sell";
const EQUIPMENT: &str = "equipment";

const CUT_OUTS: &str = "it is kept as cut-outs of its pictures, and what lies outside them is not known, so that no words can be kept for it";

/// One recording, as far as this needs it.
struct Recording {
    path: PathBuf,
    entries: Vec<Json>,
    pictures: Vec<Numbered>,
    shown: Option<Shown>,
}

fn name_of(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().into_owned()
}

impl Recording {
    fn open(files: &dyn Files, path: &Path) -> Result<Self, Problem> {
        let entries = read_entries(files, path).collect::<Result<Vec<_>, _>>()?;
        let (header, body) = entries.split_first().ok_or_else(|| Problem::Recording(format!("{} is empty", path.display())))?;
        Ok(Self { path: path.to_path_buf(), pictures: pictures(body)?, shown: Shown::of(header)?, entries })
    }

    /// Some of its pictures are kept as cut-outs with their places.
    fn is_cut_outs(&self) -> bool {
        self.entries.iter().any(|entry| entry.get("type").and_then(Json::text) == Some("frame") && entry.get("file").is_none())
    }

    /// `equipment` is read from an item's description, and none stands there while the window To sell is open. So beside that window nobody looked for it, until
    /// somebody says it.
    fn waits_beside_to_sell(&self) -> bool {
        self.shown.as_ref().is_some_and(|shown| !shown.is_said(EQUIPMENT)) && !self.together(&BTreeSet::from([TO_SELL.to_owned()])).is_empty()
    }

    fn said(&self, name: &str) -> &str {
        self.entries.first().and_then(|header| header.get(name)).and_then(Json::text).unwrap_or_default()
    }

    /// The pictures that each show all these words.
    fn together(&self, line: &Line) -> BTreeSet<u64> {
        self.shown.as_ref().map(|shown| shown.together(line.iter().map(String::as_str), &self.pictures)).unwrap_or_default()
    }

    /// Whether what this recording is could do for the task: made on its computer, and more than one picture where it asks for a recording.
    fn fits(&self, task: &Task) -> bool {
        task.platform.is_none_or(|platform| Computer::of(self.said("platform")) == Some(platform)) && (task.kind == Kind::Capture || self.pictures.len() > 1)
    }

    /// Pictures with their seconds, such as `pictures 49-84 (12.2-21.1 s)`.
    fn told(&self, numbers: &BTreeSet<u64>) -> String {
        let time = |number| self.pictures.iter().find(|picture| picture.number == number).map_or(0.0, |picture| picture.time);
        let one = |&(from, to): &(u64, u64)| if from == to { format!("{from} ({:.1} s)", time(from)) } else { format!("{from}-{to} ({:.1}-{:.1} s)", time(from), time(to)) };
        let all = ranges(numbers);
        let more = if all.len() > TOLD { format!(" and {} more", all.len() - TOLD) } else { String::new() };
        let s = if numbers.len() == 1 { "" } else { "s" };
        format!("picture{s} {}{more}", all.iter().take(TOLD).map(one).collect::<Vec<_>>().join(", "))
    }

    /// The sizes of the game in these pictures.
    fn sizes(&self, numbers: &BTreeSet<u64>) -> String {
        let sizes: BTreeSet<_> = self.pictures.iter().filter(|picture| numbers.contains(&picture.number)).map(|picture| picture.size).collect();
        sizes.iter().map(|(width, height)| format!("{width} x {height}")).collect::<Vec<_>>().join(", ")
    }

    /// Reads each picture. None when it was asked to stop: what was read until then is not kept, since it would say of the rest that nothing is there.
    fn read(&self, around: &Around) -> Result<Option<BTreeMap<String, BTreeSet<u64>>>, Problem> {
        let mut found: BTreeMap<String, BTreeSet<u64>> = FOUND.iter().map(|word| ((*word).to_owned(), BTreeSet::new())).collect();
        let letters = choose_set("auto", Computer::of(self.said("platform")).map(|computer| if computer == Computer::Windows { System::Windows } else { System::Mac }));
        for entry in self.entries.iter().skip(1).filter(|entry| entry.get("type").and_then(Json::text) == Some("frame")) {
            if around.is_asked() {
                return Ok(None);
            }
            let Some(number) = entry.get("file").and_then(Json::text).and_then(number_of) else { continue };
            for word in sights::read(&load_pixels(&*around.shelf.files, &self.path, entry)?, letters) {
                found.entry(word.to_owned()).or_default().insert(number);
            }
        }
        Ok(Some(found))
    }
}

/// What is asked wrongly, and the code with which the command ends.
fn asked_wrongly(around: &Around, why: impl std::fmt::Display) -> Done {
    around.errors.line(format!("error: {why}"));
    Ok(2)
}

/// The words of a text, each of which must be in the list.
fn line_of(text: &str, known: &[Word]) -> Result<Line, String> {
    let line: Line = text.split_whitespace().map(str::to_owned).collect();
    if line.is_empty() {
        return Err("no word is given".to_owned());
    }
    match line.iter().find(|word| !known.iter().any(|one| one.name == **word)) {
        Some(word) => Err(format!("{word} is not a word of words.txt; the words are {}", known.iter().map(|word| word.name.as_str()).collect::<Vec<_>>().join(", "))),
        None => Ok(line),
    }
}

/// The words, and the open tasks.
struct Asked {
    words: Vec<Word>,
    tasks: Vec<Task>,
}

fn asked(given: &Given, around: &Around) -> Result<Asked, String> {
    let folder = given.text("task_files").map(PathBuf::from).or_else(task_folders::beside).unwrap_or_else(|| PathBuf::from("tasks"));
    let files = &*around.shelf.files;
    let words = words(files, &folder).map_err(|why| format!("{why} (in {}: run it in a copy of the repository, or name the folder with --task-files)", folder.display()))?;
    Ok(Asked { words, tasks: read_all(files, &folder).0 })
}

/// Whether what is said about it may be kept: it is one of the recordings, and somebody gave it a category. A further file in the folder of a capture without
/// one would take it out of the limit on captures for ever (`frames/src/keeping.rs`), and the folders of the tasks are the collector's.
fn is_kept(one: &Recording, around: &Around) -> Result<bool, crate::around::Ended> {
    let (files, recordings) = (&*around.shelf.files, around.data_folder(true)?.join("recordings"));
    Ok(one.path.parent().is_some_and(|folder| files.resolved(folder) == files.resolved(&recordings)) && !one.said("category").is_empty())
}

const NOT_KEPT: &str = "the words are not kept: only a recording in recordings/ with a category keeps them (leafpeek recording cut, or describe)";

/// `49-84`, or `49` alone, among the pictures that there are.
fn chosen(text: &str, one: &Recording) -> Result<BTreeSet<u64>, String> {
    let (from, to) = text.split_once('-').unwrap_or((text, text));
    let ends = from.trim().parse::<u64>().ok().zip(to.trim().parse::<u64>().ok()).filter(|(from, to)| from <= to);
    let (from, to) = ends.ok_or_else(|| format!("--pictures must be numbers of pictures such as 49-84, not {text}"))?;
    let has = |number| one.pictures.iter().any(|picture| picture.number == number);
    if !has(from) || !has(to) {
        return Err(format!("{} has no picture {}", name_of(&one.path), if has(from) { to } else { from }));
    }
    Ok(one.pictures.iter().map(|picture| picture.number).filter(|number| (from..=to).contains(number)).collect())
}

/// `leafpeek recording shows`
pub fn shows(given: &Given, around: &Around) -> Done {
    let asked = match asked(given, around) {
        Ok(asked) => asked,
        Err(why) => return asked_wrongly(around, why),
    };
    let (added, not_seen, among) = (given.text("add"), given.text("not_seen"), given.text("pictures"));
    let Some(name) = given.text("name") else {
        if added.or(not_seen).or(among).is_some() {
            return asked_wrongly(around, "--add, --not-seen and --pictures need the name of a recording");
        }
        return every(around);
    };
    let mut one = match Recording::open(&*around.shelf.files, &around.recording_path(name)?) {
        Ok(one) => one,
        Err(problem) => return wrong(problem, around),
    };
    if one.is_cut_outs() {
        around.out.line(format!("error: {name}: {CUT_OUTS}"));
        return Ok(1);
    }
    let kept = is_kept(&one, around)?;
    if added.or(not_seen).is_none() {
        if among.is_some() {
            return asked_wrongly(around, "--pictures goes with --add");
        }
        around.hear_stops();
        match read_into(&mut one, kept, around) {
            Ok(true) => {}
            Ok(false) => return Ok(0),
            Err(problem) => return wrong(problem, around),
        }
    } else {
        if !kept {
            return asked_wrongly(around, NOT_KEPT);
        }
        let given = || -> Result<_, String> {
            let add = |words| -> Result<_, String> {
                let among = among.ok_or("--add needs --pictures, such as --pictures 49-84")?;
                Ok((line_of(words, &asked.words)?, chosen(among, &one)?))
            };
            Ok((added.map(add).transpose()?, not_seen.map(|words| line_of(words, &asked.words)).transpose()?))
        };
        let (add, not_seen) = match given() {
            Ok(given) => given,
            Err(why) => return asked_wrongly(around, why),
        };
        let changed = Shown::change(&*around.shelf.files, &one.path, |shown| {
            add.iter().for_each(|(words, pictures)| shown.add(words, pictures));
            not_seen.iter().for_each(|words| shown.not_seen(words));
        });
        match changed {
            Ok(shown) => one.shown = Some(shown),
            Err(problem) => return wrong(problem, around),
        }
    }
    tell(&one, &asked, around);
    if !kept {
        around.out.line(NOT_KEPT);
    }
    Ok(0)
}

/// Reads the recording and keeps its words when it may. Whether it was read to its end.
fn read_into(one: &mut Recording, keep: bool, around: &Around) -> Result<bool, Problem> {
    let Some(found) = one.read(around)? else {
        around.out.line("\nstopped.");
        return Ok(false);
    };
    if keep {
        one.shown = Some(Shown::change(&*around.shelf.files, &one.path, |shown| shown.read_again(VERSION, &found))?);
    } else {
        one.shown.get_or_insert_default().read_again(VERSION, &found);
    }
    Ok(true)
}

fn tell(one: &Recording, asked: &Asked, around: &Around) {
    let say = |text: String| around.out.line(text);
    let all: BTreeSet<u64> = one.pictures.iter().map(|picture| picture.number).collect();
    say(format!("{}: {} picture{}, {}, {}", name_of(&one.path), all.len(), if all.len() == 1 { "" } else { "s" }, one.sizes(&all), one.said("platform")));
    let (mut absent, mut unknown) = (Vec::new(), Vec::new());
    for word in &asked.words {
        let name = word.name.as_str();
        let with = one.together(&BTreeSet::from([name.to_owned()]));
        let waits = name == EQUIPMENT && one.waits_beside_to_sell();
        if waits {
            unknown.push("equipment beside to-sell");
        }
        if !with.is_empty() {
            say(format!("  {name:12} {}", one.told(&with)));
        } else if waits {
        } else if one.shown.as_ref().is_some_and(|shown| shown.looked_for(name)) {
            absent.push(name);
        } else {
            unknown.push(name);
        }
    }
    for (what, names) in [("not seen", absent), ("not looked for", unknown)] {
        if !names.is_empty() {
            say(format!("  {what}: {}", names.join(", ")));
        }
    }
    let (with, without): (Vec<_>, Vec<_>) = asked.tasks.iter().filter(|task| one.fits(task)).partition(|task| !task.shows.is_empty());
    let besides = |task: &Task| task.besides.as_ref().map(|besides| format!("; look for: {besides}")).unwrap_or_default();
    let answers = |task: &&Task| {
        let each: Vec<_> = task.shows.iter().map(|line| one.together(line)).collect();
        let first: Option<Vec<_>> = each.iter().map(|found| found.first().map(|number| one.told(&BTreeSet::from([*number])))).collect();
        first.map(|first| format!("  {}, {}: from {}{}", task.id, task.title, first.join(" and "), besides(task)))
    };
    let told: Vec<_> = with.iter().filter_map(answers).collect();
    say(if told.is_empty() { "No open task is answered by these words.".to_owned() } else { "Open tasks that it may answer; look at the pictures first:".to_owned() });
    told.into_iter().for_each(say);
    if !without.is_empty() {
        say("Open tasks that no word can tell; compare them yourself:".to_owned());
        without.iter().for_each(|task| say(format!("  {}, {}{}", task.id, task.title, besides(task))));
    }
}

/// The folders of all recordings, by name.
fn recordings(around: &Around) -> Result<Vec<PathBuf>, crate::around::Ended> {
    let mut found = around.shelf.files.list(&around.data_folder(true)?.join("recordings")).unwrap_or_default();
    found.retain(|path| !name_of(path).starts_with('.') && around.shelf.files.is_folder(path)); // those with a point are parts that are not finished
    found.sort();
    Ok(found)
}

/// Reads every recording that keeps words.
fn every(around: &Around) -> Done {
    around.hear_stops();
    let (mut left, mut failed) = (0, 0);
    for path in recordings(around)? {
        let read = Recording::open(&*around.shelf.files, &path).map(Some).and_then(|one| {
            let Some(mut one) = one.filter(|one| !one.said("category").is_empty()) else { return Ok(None) };
            if one.is_cut_outs() {
                around.out.line(format!("{:38} not read: {CUT_OUTS}", name_of(&path)));
                return Ok(Some((true, None)));
            }
            Ok(Some((read_into(&mut one, true, around)?, Some(one))))
        });
        match read {
            Ok(None) => left += 1,
            Ok(Some((false, _))) => return Ok(0),
            Ok(Some((true, None))) => {}
            Ok(Some((true, Some(one)))) => {
                let seen: Vec<_> = FOUND.into_iter().filter(|word| !one.together(&BTreeSet::from([(*word).to_owned()])).is_empty()).collect();
                around.out.line(format!("{:38} {}", name_of(&path), if seen.is_empty() { "none of the words".to_owned() } else { seen.join(", ") }));
            }
            Err(why) => {
                failed += 1;
                around.errors.line(format!("{} could not be read: {why}", name_of(&path)));
            }
        }
    }
    if left > 0 {
        around.out.line(format!("{left} without a category {} left alone.", if left == 1 { "was" } else { "were" }));
    }
    Ok(i32::from(failed > 0))
}

/// How far one recording answers what is asked for.
enum Match {
    /// The pictures for each line.
    Shows(Vec<BTreeSet<u64>>),
    /// These words were not looked for.
    NotLooked(BTreeSet<String>),
    NotRead,
    /// Another LeafPeek read it, and saw something else.
    ReadBefore(String),
    No,
}

fn compared(one: &Recording, lines: &[Line]) -> Match {
    let each: Vec<_> = lines.iter().map(|line| one.together(line)).collect();
    if each.iter().all(|found| !found.is_empty()) {
        return Match::Shows(each);
    }
    let Some((shown, version)) = one.shown.as_ref().and_then(|shown| Some((shown, shown.read_with.as_deref()?))) else { return Match::NotRead };
    let mut not_looked = BTreeSet::new();
    let perhaps = lines.iter().zip(&each).filter(|(_, found)| found.is_empty()).all(|(line, _)| {
        let (mut unknown, mut known): (Line, Line) = line.iter().cloned().partition(|word| !shown.looked_for(word));
        let beside = one.waits_beside_to_sell();
        if known.contains(EQUIPMENT) && !shown.is_said(EQUIPMENT) && (beside || unknown.contains(TO_SELL)) {
            known.remove(EQUIPMENT);
            unknown.insert(EQUIPMENT.to_owned());
            known.extend(beside.then(|| TO_SELL.to_owned())); // it can only be there
        }
        let is = !unknown.is_empty() && (known.is_empty() || !one.together(&known).is_empty());
        not_looked.extend(unknown);
        is
    });
    match version {
        _ if perhaps => Match::NotLooked(not_looked),
        VERSION => Match::No,
        other => Match::ReadBefore(other.to_owned()),
    }
}

/// `leafpeek recording find`
pub fn find(given: &Given, around: &Around) -> Done {
    let asked = match asked(given, around) {
        Ok(asked) => asked,
        Err(why) => return asked_wrongly(around, why),
    };
    let words = given.texts("words").unwrap_or_default().join(" ");
    let (lines, task) = match (given.text("task"), words.is_empty()) {
        (Some(_), false) => return asked_wrongly(around, "give either words or --task"),
        (None, _) => match line_of(&words, &asked.words) {
            Ok(line) => (vec![line], None),
            Err(why) => return asked_wrongly(around, why),
        },
        (Some(id), true) => {
            let Some(task) = asked.tasks.iter().find(|task| task.id == id) else { return asked_wrongly(around, format!("there is no open task {id}")) };
            if task.shows.is_empty() {
                let besides = task.besides.as_deref().unwrap_or_default();
                return asked_wrongly(around, format!("{id} has no words to search for, only: {besides}"));
            }
            (task.shows.clone(), Some(task))
        }
    };
    let (files, mut failed) = (&*around.shelf.files, 0);
    let (mut shows, mut not_looked, mut not_read) = (Vec::new(), Vec::new(), Vec::new());
    for path in recordings(around)? {
        let one = match Recording::open(files, &path) {
            Ok(one) => one,
            Err(why) => {
                failed += 1;
                around.errors.line(format!("{} could not be read: {why}", name_of(&path)));
                continue;
            }
        };
        if one.is_cut_outs() {
            not_read.push(format!("{} (kept as cut-outs, which are not read{})", name_of(&path), needed(&one)));
            continue;
        }
        if one.pictures.is_empty() || task.is_some_and(|task| !one.fits(task)) {
            continue;
        }
        let name = name_of(&path);
        match compared(&one, &lines) {
            Match::Shows(each) => {
                let with = |(line, found): (&Line, &BTreeSet<u64>)| {
                    let line = if lines.len() > 1 { format!("{}: ", line.iter().cloned().collect::<Vec<_>>().join(" ")) } else { String::new() };
                    line + &one.told(found)
                };
                let told: Vec<_> = lines.iter().zip(&each).map(with).collect();
                let sizes = one.sizes(&each.iter().flatten().copied().collect());
                shows.push(format!("{name}: {}; {sizes}, {}{}{}", told.join("; "), one.said("platform"), needed(&one), older(&one)));
            }
            Match::NotLooked(words) => not_looked.push(format!("{name}: for {}{}", words.into_iter().collect::<Vec<_>>().join(", "), needed(&one))),
            Match::NotRead => not_read.push(name),
            Match::ReadBefore(version) => not_read.push(format!("{name} (only by LeafPeek {version})")),
            Match::No => {}
        }
    }
    not_read.extend(results(files, &around.data_folder(true)?.join("tasks")));
    if let Some(besides) = task.and_then(|task| task.besides.as_ref()) {
        around.out.line(format!("The words do not say all; look for: {besides}"));
    }
    for (what, found) in [("Shows it", shows), ("Nobody has looked", not_looked), ("Not read yet", not_read)] {
        around.out.line(if found.is_empty() { format!("{what}: none") } else { format!("{what}:") });
        found.iter().for_each(|text| around.out.line(format!("  {text}")));
    }
    Ok(i32::from(failed > 0))
}

fn needed(one: &Recording) -> String {
    match one.entries.first().map(frames::cutting::needed_by) {
        Some(Err(why)) => format!("; {why}"),
        Some(Ok(by)) if !by.is_empty() => format!("; needed by {}", by.join(", ")),
        _ => String::new(),
    }
}

fn older(one: &Recording) -> String {
    let with = one.shown.as_ref().and_then(|shown| shown.read_with.as_deref()).filter(|with| *with != VERSION);
    with.map(|with| format!("; read by LeafPeek {with}, and this is {VERSION}")).unwrap_or_default()
}

/// The results of tasks, which keep no words until they are sorted into the recordings.
fn results(files: &dyn Files, folder: &Path) -> Vec<String> {
    let mut found = Vec::new();
    for path in files.list(folder).unwrap_or_default() {
        let task = name_of(&path);
        if is_task(&task) {
            found.extend(numbered(files, &path, &task, true).into_values().map(|result| format!("{} (a result of a task)", name_of(&result))));
        }
    }
    found.sort();
    found
}
