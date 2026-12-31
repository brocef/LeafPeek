//! The task files (docs/recordings.md, "Collection tasks"). Follows the first part of `leafpeek/devtools/development/tasks.py`.

use std::path::Path;

use files::Files;
use yaml::{Data, Item};

use super::results::is_task;
use super::{LONGEST, MOST_AMOUNT};

const FIELDS: [&str; 9] = ["amount", "delay", "instructions", "kind", "pictures", "platform", "seconds", "title", "work"];
const WORK: &str = "leafpeek.work/";

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Recording,
    Capture,
}

/// How a picture came: as the game drew it, pixel for pixel, or as a browser's screen sharing gave it. A browser's cannot stand for an exact one: letters and templates are cut from exact ones alone.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Sort {
    Exact,
    Browser,
}

impl Sort {
    pub fn of(word: &str) -> Option<Self> {
        match word {
            "exact" => Some(Self::Exact),
            "browser" => Some(Self::Browser),
            _ => None,
        }
    }

    /// As task files, `readings.json` and the lines of the events have it.
    pub fn word(self) -> &'static str {
        match self {
            Self::Exact => "exact",
            Self::Browser => "browser",
        }
    }

    /// The notes of a recording for this task or report. An exact one has them alone, as every result had before there was another sort.
    pub fn noted(self, what: &str) -> String {
        match self {
            Self::Exact => what.to_owned(),
            Self::Browser => format!("{what}, pictures browser"),
        }
    }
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

    /// As a task file has it.
    pub fn word(self) -> &'static str {
        match self {
            Self::Mac => "mac",
            Self::Windows => "windows",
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
    /// None: for either sort.
    pub pictures: Option<Sort>,
}

impl Task {
    pub fn heading(&self) -> String {
        let kind = if self.kind == Kind::Recording { "Recording" } else { "Capture" };
        let only = self.platform.map(|platform| format!(", {} only", platform.name())).unwrap_or_default();
        format!("({kind} x{}{only}) {}", self.amount, self.title)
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
}

/// One task file, or what is wrong with it and in which field.
fn read(files: &dyn Files, path: &Path) -> Result<Task, String> {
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
    let pictures = match (fields.get("pictures"), fields.text("pictures")) {
        (None, _) => Some(Sort::Exact),
        (_, Some("any")) => None,
        (_, word) => Some(word.and_then(Sort::of).ok_or("pictures must be exact, browser or any")?),
    };
    if kind == Kind::Recording && pictures == Some(Sort::Browser) {
        return Err("pictures: browser is only for a capture, since recordings are made by leafpeek run, whose pictures are exact".to_owned());
    }
    let amount = fields.whole("amount", 1, 1, MOST_AMOUNT)?;
    let seconds = if kind == Kind::Recording { fields.whole("seconds", 120, 1, LONGEST as i64)? } else { 0 };
    let delay = if kind == Kind::Capture { fields.whole("delay", 0, 0, 30)? } else { 0 };
    Ok(Task { id: id.into_owned(), title, kind, amount, seconds, delay, instructions: fields.words("instructions", 1000)?, platform, pictures })
}

/// Every task file in the folder, in the order of the names, and what is wrong with the others.
pub fn read_all(files: &dyn Files, folder: &Path) -> (Vec<Task>, Vec<String>) {
    let name = |path: &Path| path.file_name().unwrap_or_default().to_string_lossy().into_owned();
    let mut found = files.list(folder).unwrap_or_default();
    found.retain(|path| name(path).ends_with(".yaml"));
    found.sort_by_key(|path| name(path));
    let (mut tasks, mut problems) = (Vec::new(), Vec::new());
    for path in found {
        match read(files, &path) {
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

    #[test]
    fn each_task_of_the_repository_loads_and_names_a_work_item_that_exists() {
        let top = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let files = files::Disk;
        let (tasks, problems) = read_all(&files, &top.join("tasks"));
        assert_eq!(problems, Vec::<String>::new());
        for task in tasks {
            let text = String::from_utf8(files.read(&top.join("tasks").join(task.id + ".yaml")).unwrap()).unwrap();
            let work = text.lines().find_map(|line| line.strip_prefix("work: leafpeek.work/")).unwrap();
            assert!(top.join("docs/work").join(work.trim()).join("tcw-work-item.yaml").is_file(), "there is no work item {work}");
        }
    }

    #[test]
    fn a_task_says_which_sort_of_pictures_it_needs() {
        let read = |kind: &str, line: &str| {
            let files = files::Memory::new(|| 0.0);
            files.make_folders(Path::new("/tasks")).unwrap();
            let text = format!("title: A\nwork: leafpeek.work/a\nkind: {kind}\ninstructions: Do.\n{line}\n");
            files.write(Path::new("/tasks/a.yaml"), text.as_bytes()).unwrap();
            let (tasks, problems) = read_all(&files, Path::new("/tasks"));
            tasks.first().map(|task| task.pictures).ok_or_else(|| problems.concat())
        };
        for (line, pictures) in [("", Some(Sort::Exact)), ("pictures: exact", Some(Sort::Exact)), ("pictures: browser", Some(Sort::Browser)), ("pictures: any", None)] {
            assert_eq!(read("capture", line), Ok(pictures), "{line}");
        }
        for line in ["pictures: chrome", "pictures: 5", "pictures:"] {
            assert_eq!(read("capture", line), Err("tasks/a.yaml: pictures must be exact, browser or any".to_owned()), "{line}");
        }
        assert_eq!(read("recording", "pictures: any"), Ok(None));
        assert!(read("recording", "pictures: browser").is_err_and(|why| why.starts_with("tasks/a.yaml: pictures: browser is only for a capture")));
    }

    #[test]
    fn a_step_begins_with_a_number_or_a_dash_at_the_start_of_a_line() {
        assert_eq!(steps("Open it.\n1. One\n   more\n\n  2. Two\n- Three 4. four\n-five"), ["Open it.", "1. One more", "2. Two", "- Three 4. four -five"]);
    }
}
