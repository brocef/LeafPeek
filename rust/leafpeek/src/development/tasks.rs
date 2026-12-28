//! The task files (docs/recordings.md, "Collection tasks"). Follows the first part of `leafpeek/devtools/development/tasks.py`.

use std::collections::BTreeSet;
use std::path::Path;

use files::Files;
use host::collecting::results::is_task;
use host::collecting::{LONGEST, MOST_AMOUNT};
use yaml::{Data, Item};

use crate::sights::{WORDS, words};

const FIELDS: [&str; 10] = ["amount", "besides", "delay", "instructions", "kind", "platform", "seconds", "shows", "title", "work"];
const WORK: &str = "leafpeek.work/";

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Recording,
    Capture,
}

/// Which computer's pictures a task is for.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Computer {
    Mac,
    Windows,
}

impl Computer {
    pub const BOTH: [Self; 2] = [Self::Mac, Self::Windows];

    /// None for any other word: it is then not known.
    pub fn of(word: &str) -> Option<Self> {
        match word {
            "mac" => Some(Self::Mac),
            "windows" => Some(Self::Windows),
            _ => None,
        }
    }

    pub fn name(self) -> &'static str {
        match self {
            Self::Mac => "Mac",
            Self::Windows => "Windows",
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Task {
    pub id: String,
    pub title: String,
    pub kind: Kind,
    /// How many results finish it.
    pub amount: i64,
    /// How long one recording lasts at most; 0 for a capture.
    pub seconds: i64,
    /// Seconds counted down before each picture; 0 for a recording.
    pub delay: i64,
    pub instructions: String,
    /// None: for either computer's pictures.
    pub platform: Option<Computer>,
    /// What it needs to see: each line is the words that one picture must show together.
    pub shows: Vec<Line>,
    /// What the words cannot say.
    pub besides: Option<String>,
}

pub type Line = BTreeSet<String>;

/// Whether a result of one task is one for another too.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Answers {
    Yes,
    /// When this word is in the same picture too.
    With(String),
    No,
}

impl Task {
    pub fn heading(&self) -> String {
        let kind = if self.kind == Kind::Recording { "Recording" } else { "Capture" };
        let only = self.platform.map(|platform| format!(", {} only", platform.name())).unwrap_or_default();
        format!("({kind} x{}{only}) {}", self.amount, self.title)
    }

    /// Whether what is collected for this task does for the other one too, as far as the words of both say. A task with `besides` needs more than they say.
    pub fn answers(&self, other: &Self) -> Answers {
        let same_place = other.platform.is_none() || other.platform == self.platform;
        let is_enough = self.amount >= other.amount && (self.kind == Kind::Recording || other.kind == Kind::Capture);
        if self.id == other.id || other.besides.is_some() || other.shows.is_empty() || !same_place || !is_enough {
            return Answers::No;
        }
        // It is promised only where it holds whichever of its lines a picture shows: each line of this task has all that each line of the other one asks for, but
        // for one word at most, the same everywhere. A line that shares nothing with this task is another matter
        let mut pairs = self.shows.iter().flat_map(|own| other.shows.iter().map(move |line| (own, line)));
        if self.shows.is_empty() || pairs.clone().any(|(own, line)| own.is_disjoint(line)) {
            return Answers::No;
        }
        let lacks: Line = pairs.by_ref().flat_map(|(own, line)| line.difference(own).cloned()).collect();
        match lacks.len() {
            0 => Answers::Yes,
            1 => lacks.into_iter().next().map_or(Answers::No, Answers::With),
            _ => Answers::No,
        }
    }
}

/// A plain value as Python's `str` writes it; a list or a mapping cannot be a name.
fn written(item: &Item) -> String {
    match item {
        Item::Null => "None".to_owned(),
        Item::Bool(true) => "True".to_owned(),
        Item::Bool(false) => "False".to_owned(),
        Item::Whole(whole) => whole.to_string(),
        Item::Float(number) => types::Json::from(*number).repr(),
        Item::Text(text) => text.clone(),
        Item::Date(date) => date.to_string(),
        Item::DateTime(time) => time.to_string(),
        Item::List(_) | Item::Map(_) => String::new(),
    }
}

/// The fields of one task file.
struct Fields<'a>(&'a Data);

impl Fields<'_> {
    fn get(&self, name: &str) -> Option<&Item> {
        self.0.value(self.0.root, name).map(|id| self.0.get(id))
    }

    fn text(&self, name: &str) -> Option<&str> {
        match self.get(name) {
            Some(Item::Text(text)) => Some(text),
            _ => None,
        }
    }

    fn whole(&self, name: &str, default: i64, lowest: i64, highest: i64) -> Result<i64, String> {
        let number = match self.get(name) {
            None => Some(default),
            Some(Item::Whole(whole)) => whole.to_i64(),
            Some(_) => None,
        };
        number.filter(|number| (lowest..=highest).contains(number)).ok_or_else(|| format!("{name} must be a whole number from {lowest} to {highest}"))
    }

    fn words(&self, name: &str, longest: usize) -> Result<String, String> {
        let text = self.text(name).unwrap_or_default().trim_matches(python::is_space);
        let fits = !text.is_empty() && text.chars().count() <= longest;
        if fits { Ok(text.to_owned()) } else { Err(format!("{name} must be text of 1 to {longest} letters")) }
    }

    /// The lines of `shows`; none when it is left out.
    fn shows(&self, known: &Result<BTreeSet<String>, String>) -> Result<Vec<Line>, String> {
        let wrong = || "shows must be a list of lines, each of one or more words of words.txt".to_owned();
        let lines = match self.get("shows") {
            None => return Ok(Vec::new()),
            Some(Item::List(lines)) if !lines.is_empty() => lines,
            Some(_) => return Err(wrong()),
        };
        let known = known.as_ref().map_err(Clone::clone)?;
        let line = |id: &yaml::Id| {
            let Item::Text(text) = self.0.get(*id) else { return Err(wrong()) };
            let line: Line = text.split(python::is_space).filter(|word| !word.is_empty()).map(str::to_owned).collect();
            match line.iter().find(|word| !known.contains(*word)) {
                Some(word) => Err(format!("{word} in shows is not a word of {WORDS}")),
                None if line.is_empty() => Err(wrong()),
                None => Ok(line),
            }
        };
        lines.iter().map(line).collect()
    }
}

/// One task file, or what is wrong with it and in which field.
fn read(files: &dyn Files, path: &Path, known: &Result<BTreeSet<String>, String>) -> Result<Task, String> {
    let id = path.file_stem().unwrap_or_default().to_string_lossy();
    if !is_task(&id) {
        return Err("its name must be lowercase letters, digits and -, at most 60, then .yaml".to_owned());
    }
    let unread = |why: &str| format!("it cannot be read: {why}");
    let text = files.read(path).map_err(|error| unread(files::kind(&error)))?;
    let text = files::read_text(&text).map_err(|_| unread("UnicodeDecodeError"))?;
    let data = yaml::load(&text).map_err(|error| unread(error.name))?;
    let Item::Map(pairs) = data.root() else { return Err("it must be a list of names and values".to_owned()) };
    let mut names: Vec<String> = pairs.iter().map(|&(name, _)| written(data.get(name))).collect();
    names.sort_unstable();
    if let Some(name) = names.iter().find(|name| !FIELDS.contains(&name.as_str())) {
        return Err(format!("{name} is not a field of a task (the fields are {})", FIELDS.join(", ")));
    }
    let fields = Fields(&data);
    let title = fields.words("title", 60)?;
    if fields.text("work").and_then(|work| work.strip_prefix(WORK)).is_none_or(str::is_empty) {
        return Err(format!("work must be the full reference of a work item, {WORK}..."));
    }
    let kind = match fields.text("kind") {
        Some("recording") => Kind::Recording,
        Some("capture") => Kind::Capture,
        _ => return Err("kind must be recording or capture".to_owned()),
    };
    if kind == Kind::Capture && fields.get("seconds").is_some() {
        return Err("seconds is only for a recording".to_owned());
    }
    if kind == Kind::Recording && fields.get("delay").is_some() {
        return Err("delay is only for a capture".to_owned());
    }
    let platform = match (fields.get("platform"), fields.text("platform")) {
        (None, _) | (_, Some("any")) => None,
        (_, word) => Some(word.and_then(Computer::of).ok_or("platform must be mac, windows or any")?),
    };
    let amount = fields.whole("amount", 1, 1, MOST_AMOUNT)?;
    let seconds = if kind == Kind::Recording { fields.whole("seconds", 120, 1, LONGEST as i64)? } else { 0 };
    let delay = if kind == Kind::Capture { fields.whole("delay", 0, 0, 30)? } else { 0 };
    let instructions = fields.words("instructions", 1000)?;
    let besides = fields.get("besides").map(|_| fields.words("besides", 200)).transpose()?;
    Ok(Task { id: id.into_owned(), title, kind, amount, seconds, delay, instructions, platform, shows: fields.shows(known)?, besides })
}

/// Every task file in the folder, in the order of the names, and what is wrong with the others.
pub fn read_all(files: &dyn Files, folder: &Path) -> (Vec<Task>, Vec<String>) {
    let name = |path: &Path| path.file_name().unwrap_or_default().to_string_lossy().into_owned();
    let mut found = files.list(folder).unwrap_or_default();
    found.retain(|path| name(path).ends_with(".yaml"));
    found.sort_by_key(|path| name(path));
    let known = words(files, folder).map(|words| words.into_iter().map(|word| word.name).collect());
    let (mut tasks, mut problems) = (Vec::new(), Vec::new());
    for path in found {
        match read(files, &path, &known) {
            Ok(task) => tasks.push(task),
            Err(why) => problems.push(format!("tasks/{}: {why}", name(&path))),
        }
    }
    (tasks, problems)
}

/// The instructions as rows, one for each step: a line that begins a step ("1." or "-") begins a new row, and every other end of a line is a space. Nothing is
/// cut: the overlay wraps each row to the card's width.
pub fn steps(text: &str) -> Vec<String> {
    let text = text.trim_matches(python::is_space);
    let last = text.matches('\n').count();
    let begins = |number: usize, line: &str| {
        let rest = line.trim_start_matches(python::is_digit);
        let mark = if rest.len() < line.len() { rest.strip_prefix('.') } else { line.strip_prefix('-') };
        mark.is_some_and(|rest| rest.starts_with(python::is_space) || (rest.is_empty() && number < last)) // the end of a line is a space too
    };
    let mut rows: Vec<Vec<&str>> = vec![Vec::new()];
    for (number, line) in text.split('\n').enumerate() {
        let line = line.trim_start_matches(python::is_space);
        if begins(number, line) {
            rows.push(Vec::new());
        }
        if let Some(row) = rows.last_mut() {
            row.extend(line.split(python::is_space).filter(|word| !word.is_empty()));
        }
    }
    rows.into_iter().filter(|row| !row.is_empty()).map(|row| row.join(" ")).collect()
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    /// The tasks of a folder, each of which must load and say what it needs to see. A folder without one is told, since a test over it checks nothing.
    fn sound(files: &dyn Files, folder: &Path) -> Result<Vec<Task>, String> {
        words(files, folder)?; // it is the right folder
        let (tasks, mut problems) = read_all(files, folder);
        let says_nothing = tasks.iter().filter(|task| task.shows.is_empty() && task.besides.is_none());
        problems.extend(says_nothing.map(|task| format!("{} needs shows, besides or both (docs/recordings.md)", task.id)));
        if !problems.is_empty() {
            return Err(problems.join("\n"));
        }
        if tasks.is_empty() {
            println!("There is no open task in {}, so none was checked.", folder.display());
        }
        Ok(tasks)
    }

    #[test]
    fn the_check_of_the_repository_s_tasks_fails_for_a_file_that_does_not_load() {
        let (files, folder) = (files::Memory::new(|| 0.0), Path::new("/tasks"));
        files.make_folders(folder).unwrap();
        assert!(sound(&files, folder).unwrap_err().starts_with("words.txt cannot be read"), "a wrong folder");
        files.write(&folder.join("words.txt"), WORDS_FILE).unwrap();
        assert_eq!(sound(&files, folder), Ok(Vec::new()));
        let text = "title: A\nwork: leafpeek.work/x\nkind: capture\ninstructions: Do it.\n";
        files.write(&folder.join("a.yaml"), text.as_bytes()).unwrap();
        assert_eq!(sound(&files, folder).unwrap_err(), "a needs shows, besides or both (docs/recordings.md)");
        files.write(&folder.join("a.yaml"), format!("{text}shows: [moon]\n").as_bytes()).unwrap();
        assert_eq!(sound(&files, folder).unwrap_err(), "tasks/a.yaml: moon in shows is not a word of words.txt");
    }

    #[test]
    fn each_task_of_the_repository_is_sound_and_names_a_work_item_that_exists() {
        let top = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let files = files::Disk;
        for task in sound(&files, &top.join("tasks")).unwrap() {
            let text = String::from_utf8(files.read(&top.join("tasks").join(task.id + ".yaml")).unwrap()).unwrap();
            let work = text.lines().find_map(|line| line.strip_prefix("work: leafpeek.work/")).unwrap();
            assert!(top.join("docs/work").join(work.trim()).join("tcw-work-item.yaml").is_file(), "there is no work item {work}");
        }
    }

    const WORDS_FILE: &[u8] = include_bytes!("../../../../tasks/words.txt");

    /// One task file as it is read, with the repository's words beside it.
    fn one(id: &str, more: &str) -> Result<Task, String> {
        let (files, folder) = (files::Memory::new(|| 0.0), Path::new("/tasks"));
        files.make_folders(folder).unwrap();
        files.write(&folder.join("words.txt"), WORDS_FILE).unwrap();
        let text = format!("title: {id}\nwork: leafpeek.work/x\ninstructions: Do it.\n{more}\n");
        files.write(&folder.join(format!("{id}.yaml")), text.as_bytes()).unwrap();
        let (mut tasks, mut problems) = read_all(&files, folder);
        tasks.pop().ok_or_else(|| problems.pop().unwrap())
    }

    #[test]
    fn a_line_is_a_set_of_known_words_and_a_wrong_one_is_told() {
        let read = one("a", "kind: capture\nshows:\n- own-shop  to-sell\n- inventory\nbesides: no hand over it").unwrap();
        assert_eq!(read.shows, [Line::from(["own-shop".to_owned(), "to-sell".to_owned()]), Line::from(["inventory".to_owned()])]);
        assert_eq!(read.besides.as_deref(), Some("no hand over it"));
        let wrong = |more: &str| one("a", &format!("kind: capture\n{more}")).unwrap_err();
        assert_eq!(wrong("shows: [own-shop moon]"), "tasks/a.yaml: moon in shows is not a word of words.txt");
        for shows in ["shows: own-shop", "shows: []", "shows: [' ']", "shows: [1]"] {
            assert_eq!(wrong(shows), "tasks/a.yaml: shows must be a list of lines, each of one or more words of words.txt", "{shows}");
        }
        assert_eq!(wrong("besides: 3"), "tasks/a.yaml: besides must be text of 1 to 200 letters");
        assert_eq!(one("a", "kind: capture").unwrap().shows, Vec::<Line>::new());
    }

    #[test]
    fn a_task_answers_another_when_its_words_hold_the_other_s() {
        let task = |id: &str, more: &str| one(id, more).unwrap();
        let any = task("any", "kind: recording\nshows: [own-shop to-sell]");
        let with = |word: &str| Answers::With(word.to_owned());
        for (other, answer) in [
            ("kind: capture\nshows: [own-shop]", Answers::Yes),
            ("kind: recording\nshows: [to-sell, own-shop]", Answers::Yes),
            ("kind: capture\nshows: [own-shop to-sell equipment]", with("equipment")),
            ("kind: capture\nshows: [own-shop equipment, to-sell equipment]", with("equipment")),
            ("kind: capture\nshows: [own-shop equipment, to-sell inventory]", Answers::No),
            ("kind: capture\nshows: [own-shop, inventory]", Answers::No),
            ("kind: capture\nshows: [own-shop equipment description]", Answers::No),
            ("kind: capture\nshows: [inventory]", Answers::No),
            ("kind: capture\nshows: [own-shop]\nbesides: a Pass in it", Answers::No),
            ("kind: capture\nshows: [own-shop]\namount: 2", Answers::No),
            ("kind: capture\nshows: [own-shop]\nplatform: mac", Answers::No),
            ("kind: capture", Answers::No),
        ] {
            assert_eq!(any.answers(&task("other", other)), answer, "{other}");
        }
        assert_eq!(any.answers(&any), Answers::No);
        // With several lines it is promised only where each of them has what the other task asks for
        let two = |lines: &str| task("two", &format!("kind: recording\nshows: [{lines}]"));
        for (lines, answer) in
            [("own-shop to-sell, inventory", Answers::No), ("own-shop to-sell, own-shop bundles", Answers::Yes), ("own-shop to-sell, to-sell bundles", with("own-shop"))]
        {
            let other = task("other", "kind: capture\nshows: [own-shop]");
            let other = if answer == with("own-shop") { task("other", "kind: capture\nshows: [own-shop to-sell]") } else { other };
            assert_eq!(two(lines).answers(&other), answer, "{lines}");
        }
        let capture = task("one", "kind: capture\nplatform: mac\nshows: [own-shop to-sell]\nbesides: more");
        assert_eq!(capture.answers(&any), Answers::No, "a capture for a recording");
        assert_eq!(capture.answers(&task("other", "kind: capture\nplatform: mac\nshows: [own-shop]")), Answers::Yes);
    }

    #[test]
    fn a_step_begins_with_a_number_or_a_dash_at_the_start_of_a_line() {
        assert_eq!(steps("Open it.\n1. One\n   more\n\n  2. Two\n- Three 4. four\n-five"), ["Open it.", "1. One more", "2. Two", "- Three 4. four -five"]);
    }
}
