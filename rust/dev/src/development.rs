//! Compares the Development plugin with its book (`tools/answers_development.py`): each session's messages are sent to a new plugin, whose task files and
//! results lie in a folder of its own.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use commands::development::Development;
use files::Disk;
use plugin::{Around, Runner};
use types::{Json, Object};

use crate::book;
use crate::visits::differences;

/// The fields of a task file, as its error lists them: Python's plugin knew eight, and `shows` and `besides` came after it.
const FIELDS: (&str, &str) = (
    "(the fields are amount, delay, instructions, kind, platform, seconds, title, work)",
    "(the fields are amount, besides, delay, instructions, kind, platform, seconds, shows, title, work)",
);

fn message(error: impl ToString) -> String {
    error.to_string()
}

struct Session {
    folder: PathBuf,
    plugin: Runner<Development>,
}

impl Session {
    fn new(folder: &Path) -> Result<Self, String> {
        _ = std::fs::remove_dir_all(folder);
        std::fs::create_dir(folder).map_err(message)?;
        let around = Around { files: Arc::new(Disk), ..Around::for_tests() };
        let plugin = Runner::new(Development::new(folder.join("tasks"), Arc::new(Disk)), around);
        Ok(Self { folder: folder.to_path_buf(), plugin })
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

    fn send(&mut self, given: &Json) -> Result<Json, String> {
        // As it stands within a JSON text: on Windows with each `\` twice.
        let folder = Json::from(self.folder.to_string_lossy().into_owned()).written();
        let folder = folder.trim_matches('"');
        let answers = self.plugin.receive(&Json::parse(&given.written().replace("{folder}", folder)).map_err(message)?)?;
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
            let answer = Json::parse(&answer.written().replace(FIELDS.0, FIELDS.1)).map_err(message)?;
            differences(&answer, &session.send(given)?, "answer", &mut found);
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
