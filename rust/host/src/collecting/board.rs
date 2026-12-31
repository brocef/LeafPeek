//! What the Development plugin shows of the collection tasks, made from the disk as one message, `tasks`: which there are, how many results each has, and what is wrong with a task file. So the plugin
//! reads no disk, and is the same one in a browser.

use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use files::Files;
use types::{Json, Object};

use super::results::{Looked, is_result, look, name_of, number, without_task_file};
use super::tasks::{Computer, Kind, Sort, Task, read_all};
use crate::core::locked;

/// A task with how far it has got.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Listed {
    pub task: Task,
    /// How many results count.
    pub count: i64,
    /// The result with the highest number, counted or not: its name, and in words what it holds.
    pub newest: Option<(String, String)>,
}

impl Listed {
    fn written(&self) -> Object {
        let Task { id, title, kind, amount, seconds, delay, instructions, platform, pictures } = &self.task;
        let kind = if *kind == Kind::Recording { "recording" } else { "capture" };
        let newest = self.newest.as_ref().map(|(name, about)| Object::new().with("name", name.as_str()).with("about", about.as_str()));
        let written =
            Object::new().with("id", id.as_str()).with("title", title.as_str()).with("kind", kind).with("amount", *amount).with("seconds", *seconds).with("delay", *delay);
        written
            .with("instructions", instructions.as_str())
            .with("platform", platform.map(Computer::word))
            .with("pictures", pictures.map_or("any", Sort::word))
            .with("count", self.count)
            .with("newest", newest)
    }

    /// None for what `written` does not write.
    pub fn of(json: &Json) -> Option<Self> {
        let text = |name: &str| json.get(name).and_then(Json::text).map(str::to_owned);
        let whole = |name: &str| json.get(name).and_then(Json::whole);
        let kind = match json.get("kind").and_then(Json::text)? {
            "recording" => Kind::Recording,
            "capture" => Kind::Capture,
            _ => return None,
        };
        let platform = json.get("platform").and_then(Json::text).and_then(Computer::of);
        let task = Task {
            id: text("id")?,
            title: text("title")?,
            kind,
            amount: whole("amount")?,
            seconds: whole("seconds")?,
            delay: whole("delay")?,
            instructions: text("instructions")?,
            platform,
            pictures: text("pictures").as_deref().and_then(Sort::of),
        };
        let newest = json.get("newest").and_then(|newest| Some((newest.get("name")?.text()?.to_owned(), newest.get("about")?.text()?.to_owned())));
        Some(Self { task, count: whole("count")?, newest })
    }
}

/// In words what a result holds, as the message `tasks` has it.
pub fn about(files: &dyn Files, path: &Path, task: &str) -> String {
    look(files, path, task, true).about
}

/// Where results lie, and which of them are being written: each a task and the name of its result.
pub struct Results<'a> {
    pub folder: &'a Path,
    /// Asked for each task after its folder was listed. A result that is listed and not among them then is whole, since one is among them before its folder is made.
    pub written: &'a dyn Fn() -> BTreeSet<(String, String)>,
}

pub struct Board {
    files: Arc<dyn Files>,
    /// The folder of the task files.
    task_files: PathBuf,
    /// Of which sort this LeafPeek's pictures are.
    pictures: Sort,
    /// What each result holds, by its task and its name. A saved one never changes and its name is never used again, so it is read once.
    looked: Mutex<BTreeMap<(String, String), Looked>>,
}

impl Board {
    pub fn new(files: Arc<dyn Files>, task_files: PathBuf, pictures: Sort) -> Self {
        Self { files, task_files, pictures, looked: Mutex::default() }
    }

    /// The message, as the disk is now. `results`: None when nothing can be counted. `why`: why nothing can be saved, or empty when it can.
    pub fn message(&self, results: Option<&Results>, why: &str) -> Json {
        let files = &*self.files;
        let missing = !files.is_folder(&self.task_files);
        let (tasks, problems) = if missing { Default::default() } else { read_all(files, &self.task_files) };
        let tasks: Vec<Json> = tasks.into_iter().map(|task| self.listed(task, results).written().into()).collect();
        let leftovers = results.filter(|_| !missing).and_then(|results| without_task_file(files, results.folder, &self.task_files).ok()).map_or(0, |found| found.len());
        let message = Object::new().with("type", "tasks").with("folder", self.task_files.display().to_string()).with("missing", missing);
        let message = message.with("pictures", self.pictures.word()).with("collects", why.is_empty()).with("why", why).with("tasks", tasks);
        message.with("problems", problems).with("leftovers", leftovers as i64).into()
    }

    fn listed(&self, task: Task, results: Option<&Results>) -> Listed {
        let Some(results) = results else { return Listed { task, count: 0, newest: None } };
        let folder = results.folder.join(&task.id);
        let mut found = self.files.list(&folder).unwrap_or_default();
        let written = (results.written)();
        found.retain(|path| is_result(&name_of(path), &task.id));
        let looked: Vec<Looked> = found.iter().map(|path| self.look(path, &task.id, &written)).collect();
        let count = looked.iter().filter(|looked| looked.counts(task.pictures)).count() as i64;
        let newest = found.iter().zip(&looked).filter(|(path, _)| self.files.is_folder(path)).max_by_key(|(path, _)| number(&name_of(path), &task.id));
        let newest = newest.map(|(path, looked)| (name_of(path), looked.about.clone()));
        Listed { task, count, newest }
    }

    fn look(&self, path: &Path, task: &str, written: &BTreeSet<(String, String)>) -> Looked {
        let its = (task.to_owned(), name_of(path));
        if let Some(looked) = locked(&self.looked).get(&its) {
            return looked.clone();
        }
        let looked = look(&*self.files, path, task, true);
        if !written.contains(&its) {
            locked(&self.looked).insert(its, looked.clone());
        }
        looked
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use files::Memory;

    use super::super::results::count;
    use super::*;

    const HEADER: &str = r#"{"type": "header", "format": 1, "notes": "task shops"}"#;
    const FRAME: &str = r#"{"type": "frame", "t": 65.5}"#;

    fn disk(files: &[(&str, &str)]) -> Arc<Memory> {
        let memory = Arc::new(Memory::new(|| 0.0));
        files.iter().for_each(|(path, text)| write(&memory, path, text));
        memory
    }

    fn write(memory: &Memory, path: &str, text: &str) {
        memory.make_folders(Path::new(path).parent().unwrap()).unwrap();
        memory.write(Path::new(path), text.as_bytes()).unwrap();
    }

    fn message_of(board: &Board, written: &[(&str, &str)]) -> Json {
        let written = || written.iter().map(|(task, name)| ((*task).to_owned(), (*name).to_owned())).collect();
        board.message(Some(&Results { folder: Path::new("/data/tasks"), written: &written }), "")
    }

    fn board(files: &Arc<Memory>) -> Board {
        Board::new(files.clone(), "/repository/tasks".into(), Sort::Exact)
    }

    fn newest(message: &Json) -> (i64, String) {
        let listed = Listed::of(message.get("tasks").unwrap().list().unwrap().first().unwrap()).unwrap();
        (listed.count, listed.newest.map(|(name, about)| format!("{name} {about}")).unwrap_or_default())
    }

    const SHOPS: &str = "title: A shop\nwork: leafpeek.work/a\nkind: capture\namount: 2\ndelay: 5\nplatform: windows\npictures: any\ninstructions: Open one.\n";
    const WALK: &str = "title: A walk\nwork: leafpeek.work/b\nkind: recording\nseconds: 30\ninstructions: Walk.\n";

    #[test]
    fn each_field_says_what_lies_on_the_disk() {
        let files = disk(&[
            ("/repository/tasks/shops.yaml", SHOPS),
            ("/repository/tasks/walk.yaml", WALK),
            ("/repository/tasks/wrong.yaml", "title: Wrong\n"),
            ("/repository/tasks/README.md", "no task"),
            ("/data/tasks/shops/shops-1/recording.jsonl", &format!("{HEADER}\n{FRAME}\n")),
            ("/data/tasks/shops/shops-2/recording.jsonl", &format!("{HEADER}\n{FRAME}\n{FRAME}\n")),
            ("/data/tasks/shops/shops-10/recording.jsonl", "damaged\n"),
            ("/data/tasks/shops/discarded/shops-3/recording.jsonl", &format!("{HEADER}\n{FRAME}\n")),
            ("/data/tasks/gone/gone-1/recording.jsonl", ""),
            ("/data/tasks/events.jsonl", ""),
        ]);
        let folder = Json::from(Path::new("/repository/tasks").display().to_string()).written();
        let expected = r#"{"type": "tasks", "folder": FOLDER, "missing": false, "pictures": "exact", "collects": true, "why": "", "tasks": [
            {"id": "shops", "title": "A shop", "kind": "capture", "amount": 2, "seconds": 0, "delay": 5, "instructions": "Open one.", "platform": "windows", "pictures": "any", "count": 2,
             "newest": {"name": "shops-10", "about": "(cannot be read)"}},
            {"id": "walk", "title": "A walk", "kind": "recording", "amount": 1, "seconds": 30, "delay": 0, "instructions": "Walk.", "platform": null, "pictures": "exact", "count": 0, "newest": null}],
            "problems": ["tasks/wrong.yaml: work must be the full reference of a work item, leafpeek.work/..."], "leftovers": 1}"#;
        assert_eq!(message_of(&board(&files), &[]).written(), Json::parse(&expected.replace("FOLDER", &folder)).unwrap().written());
    }

    #[test]
    fn a_listed_task_is_read_as_it_was_written() {
        for (platform, newest) in [(None, None), (Some(Computer::Mac), Some(("shops-2".to_owned(), "(1 picture)".to_owned())))] {
            for kind in [Kind::Recording, Kind::Capture] {
                let task = Task {
                    id: "shops".into(),
                    title: "A".into(),
                    kind,
                    amount: 3,
                    seconds: 4,
                    delay: 5,
                    instructions: "B".into(),
                    platform,
                    pictures: platform.map(|_| Sort::Browser),
                };
                let listed = Listed { task, count: 6, newest: newest.clone() };
                assert_eq!(Listed::of(&listed.written().into()), Some(listed));
            }
        }
    }

    #[test]
    fn without_a_folder_of_task_files_there_is_nothing_but_that() {
        let files = disk(&[("/data/tasks/gone/gone-1/recording.jsonl", "")]);
        let message = message_of(&board(&files), &[]);
        assert_eq!(message.get("missing"), Some(&Json::Bool(true)));
        assert_eq!((message.get("tasks").unwrap().list().unwrap().len(), message.get("leftovers").unwrap().whole()), (0, Some(0)));
    }

    #[test]
    fn a_reason_says_that_nothing_can_be_saved() {
        let message = board(&disk(&[("/repository/tasks/shops.yaml", SHOPS)])).message(None, "it is Monday");
        assert_eq!((message.get("collects").unwrap(), message.get("why").unwrap()), (&Json::Bool(false), &Json::from("it is Monday")));
        assert_eq!(newest(&message), (0, String::new()));
    }

    #[test]
    fn a_result_is_counted_and_told_by_what_it_holds() {
        let lines = |lines: &[&str]| lines.iter().map(|line| format!("{line}\n")).collect::<String>();
        let other = r#"{"type": "header", "format": 1, "notes": "task other"}"#;
        let cases = [
            (lines(&[HEADER, FRAME]), 1, "(1 picture)"),
            (lines(&[HEADER, FRAME, FRAME]), 1, "(1:05, 2 pictures)"),
            (lines(&[&HEADER.replace("shops", "shops, pictures browser"), FRAME]), 1, "(1 picture, from a browser)"),
            (lines(&[&HEADER.replace("shops", "shops, pictures other"), FRAME]), 0, "(1 picture)"),
            (lines(&[HEADER]), 0, "(0 pictures)"),
            (lines(&[other, FRAME]), 0, "(1 picture)"),
            (lines(&["", HEADER, FRAME]), 1, "(1 picture)"),
            (lines(&[HEADER, FRAME, "damaged"]), 1, "(cannot be read)"),
            (lines(&[HEADER, "damaged", FRAME]), 0, "(cannot be read)"),
            (lines(&[HEADER, "5", FRAME]), 0, "(1 picture)"),
            (lines(&[HEADER, r#"{"type": "frame", "t": "late"}"#]), 1, "(cannot be read)"),
            (lines(&[HEADER, FRAME]) + "{\"type\": \"fr", 1, "(1 picture)"),
            (HEADER.to_owned(), 0, "(0 pictures)"),
            (lines(&[&HEADER.replace("1,", "2,"), FRAME]), 0, "(cannot be read)"),
            (lines(&[&HEADER.replace("1,", "true,"), FRAME]), 0, "(1 picture)"),
            (String::new(), 0, "(0 pictures)"),
        ];
        for (text, counted, about) in cases {
            let files = disk(&[("/repository/tasks/shops.yaml", SHOPS), ("/data/tasks/shops/shops-1/recording.jsonl", &text)]);
            assert_eq!(newest(&message_of(&board(&files), &[])), (counted, format!("shops-1 {about}")), "{text}");
            assert_eq!(count(&*files, Path::new("/data/tasks"), "shops", None) as i64, counted, "the collector counts otherwise: {text}");
        }
    }

    #[test]
    fn a_result_counts_only_when_its_pictures_are_what_the_task_needs() {
        let browser = HEADER.replace("shops", "shops, pictures browser");
        let sorts = [("exact", HEADER, "(1 picture)"), ("browser", &browser, "(1 picture, from a browser)")];
        for (needed, exact, browsers) in [("exact", 1, 0), ("browser", 0, 1), ("any", 1, 1)] {
            for ((sort, header, about), counted) in sorts.into_iter().zip([exact, browsers]) {
                let task = SHOPS.replace("pictures: any", &format!("pictures: {needed}"));
                let files = disk(&[("/repository/tasks/shops.yaml", &task), ("/data/tasks/shops/shops-1/recording.jsonl", &format!("{header}\n{FRAME}\n"))]);
                // It is the newest all the same, so that Discard Last can take it away
                assert_eq!(newest(&message_of(&board(&files), &[])), (counted, format!("shops-1 {about}")), "{needed} is needed, and it is {sort}");
                assert_eq!(count(&*files, Path::new("/data/tasks"), "shops", Sort::of(needed)) as i64, counted, "{needed}, {sort}");
            }
        }
    }

    #[test]
    fn a_result_that_was_looked_at_is_not_read_again() {
        let place = "/data/tasks/shops/shops-1/recording.jsonl";
        let files = disk(&[("/repository/tasks/shops.yaml", SHOPS), (place, &format!("{HEADER}\n"))]);
        let board = board(&files);
        assert_eq!(newest(&message_of(&board, &[("shops", "shops-1")])), (0, "shops-1 (0 pictures)".to_owned()));
        write(&files, place, &format!("{HEADER}\n{FRAME}\n"));
        assert_eq!(newest(&message_of(&board, &[])), (1, "shops-1 (1 picture)".to_owned()), "it was still being written");
        write(&files, place, "");
        assert_eq!(newest(&message_of(&board, &[])), (1, "shops-1 (1 picture)".to_owned()));
        files.remove_all(Path::new("/data/tasks/shops/shops-1")).unwrap();
        assert_eq!(newest(&message_of(&board, &[])), (0, String::new()));
    }
}
