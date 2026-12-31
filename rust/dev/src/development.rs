//! Compares the Development plugin with its book (`tools/answers_development.py`): each session's messages are sent to a new plugin, whose task files and
//! results lie in a folder of its own.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use ::development::{Development, NO_FOLDER};
use files::Disk;
use host::collecting::board::{Board, Results, about};
use plugin::{Around, Runner};
use types::{Json, Object};

use crate::visits::differences;
use crate::{book, newer};

fn message(error: impl ToString) -> String {
    error.to_string()
}

struct Session {
    folder: PathBuf,
    plugin: Runner<Development>,
    /// The message `tasks` that the plugin was sent last.
    told: Json,
    /// The folder of the results, when the host's `hello` gave the plugin one.
    results: Option<PathBuf>,
}

impl Session {
    fn new(folder: &Path) -> Result<Self, String> {
        _ = std::fs::remove_dir_all(folder);
        std::fs::create_dir(folder).map_err(message)?;
        let around = Around { files: Arc::new(Disk), ..Around::for_tests() };
        let plugin = Runner::new(Development::default(), around);
        Ok(Self { folder: folder.to_path_buf(), plugin, told: Json::Null, results: None })
    }

    fn write(&self, files: &Object, gone: &[Json]) -> Result<(), String> {
        for name in gone.iter().filter_map(Json::text) {
            _ = std::fs::remove_dir_all(self.folder.join(name));
        }
        for (name, text) in files.iter() {
            let path = self.folder.join(name);
            let folder = if text.text().is_some() { path.parent().unwrap_or(&path) } else { &path };
            std::fs::create_dir_all(folder).map_err(message)?;
            if let Some(text) = text.text() {
                std::fs::write(&path, text).map_err(message)?;
            }
        }
        Ok(())
    }

    /// The message `tasks` as the disk is now. Its board is a new one each time, since the book writes results of a name that it had before.
    fn now(&self) -> Json {
        let results = self.results.as_deref().map(|folder| Results { folder, written: Default::default() });
        Board::new(Arc::new(Disk), self.folder.join("tasks")).message(results.as_ref(), if results.is_some() { "" } else { NO_FOLDER })
    }

    fn send(&mut self, given: &Json) -> Result<Json, String> {
        // As it stands within a JSON text: on Windows with each `\` twice.
        let folder = Json::from(self.folder.to_string_lossy().into_owned()).written();
        let folder = folder.trim_matches('"');
        let given = Json::parse(&given.written().replace("{folder}", folder)).map_err(message)?;
        let kind = given.get("type").and_then(Json::text);
        if kind == Some("click") && given.get("id").and_then(Json::text) == Some("Discard Last") && !self.told.is_null() {
            let results = self.results.clone().unwrap_or_default();
            self.told = newer::as_python_looked(&self.told, |task, name| about(&Disk, &results.join(task).join(name), task));
            self.plugin.receive(&self.told)?;
        }
        let mut answers = self.plugin.receive(&given)?;
        if matches!(kind, Some("hello" | "collected")) {
            if kind == Some("hello") {
                self.results = given.get("tasks_folder").and_then(Json::text).map(PathBuf::from);
                answers.retain(|answer| !newer::asks_for_tasks(answer));
            }
            self.told = if kind == Some("hello") { self.now() } else { newer::as_python_read(&self.told, &self.now(), &given) };
            answers = newer::last_drawing(answers, self.plugin.receive(&self.told)?);
        }
        let answers = Json::from(answers).written().replace(folder, "{folder}");
        // Windows' own mark between folders, and its own error for a folder that is read as a file; Python there gives the same as Rust.
        #[cfg(windows)]
        let answers =
            answers.replace(r"{folder}\\tasks", "{folder}/tasks").replace("folder.yaml: it cannot be read: PermissionError", "folder.yaml: it cannot be read: IsADirectoryError");
        Json::parse(&answers).map_err(message)
    }
}

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let folder = std::env::temp_dir().join(format!("leafpeek-development-{}", std::process::id()));
    let (mut session, mut number, mut equal, mut wrong) = (None, 0, 0, 0);
    for text in &book::lines(file, "development")? {
        let line = Json::parse(text).map_err(message)?;
        if let Some(next) = line.get("session").and_then(Json::whole) {
            (session, number) = (Some(Session::new(&folder)?), next);
        } else if let (Some(session), Some(files)) = (&session, line.get("files").and_then(Json::object)) {
            session.write(files, line.get("gone").and_then(Json::list).unwrap_or_default())?;
        } else if let (Some(session), Some(given), Some(answer)) = (&mut session, line.get("given"), line.get("answer")) {
            let mut found = Vec::new();
            differences(answer, &newer::taken_out(session.send(given)?), "answer", &mut found);
            if found.is_empty() {
                equal += 1;
                continue;
            }
            wrong += 1;
            if show {
                println!("session {number}, {}", given.written());
                found.iter().take(6).for_each(|(at, why)| println!("    {at}: {why}"));
            }
            if first {
                break;
            }
        }
    }
    _ = std::fs::remove_dir_all(&folder);
    println!("development: {equal} answers equal, {wrong} different");
    Ok(wrong == 0 && equal > 0)
}
