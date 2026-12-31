//! Reports: the engine's newest picture as a recording of one picture in `reports/<name>`, with `readings.json` beside it (docs/recordings.md,
//! "Reports"). Follows `TaskCollector._save_miss` and what it calls.

use std::io;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use types::broke::caught;
use types::{Json, Object};

use super::{Answer, FRESH, Inner, Kept, MOST_READERS, MOST_REPORTS, TaskCollector, WAITS, alive, answered, cut, in_background};
use crate::core::locked;
use crate::given::Level;

/// In a report's folder, beside the recording.
const READINGS: &str = "readings.json";

/// What a report is saved from.
struct Report {
    path: PathBuf,
    name: String,
    about: String,
    readers: Vec<String>,
    kept: Box<dyn Kept>,
    plugins: Vec<(String, Json)>,
}

/// A report's kind: no `/` or `.`, so that its folder's name stays in `reports/`. Follows `ABOUT`.
fn is_about(text: &str) -> bool {
    let small = |letter: char| letter.is_ascii_lowercase();
    text.len() <= 20 && text.starts_with(small) && text.chars().all(|letter| small(letter) || letter == '-')
}

/// A reader's name. Follows `READER`.
fn is_reader(text: &str) -> bool {
    let small = |letter: char| letter.is_ascii_lowercase();
    text.len() <= 40 && text.starts_with(small) && text.chars().all(|letter| small(letter) || letter.is_ascii_digit() || letter == '_')
}

/// Why a report did not start.
enum Not {
    Refused(String),
    /// Nothing of it was made.
    Failed(String),
    /// Its folder was made, and its thread could not start.
    Started(PathBuf, String, io::Error),
}

impl TaskCollector {
    pub(super) fn save_miss(&self, message: &Json, answer: Answer) {
        let inner = &self.0;
        let Some(about) = message.get("about").and_then(Json::text).filter(|about| is_about(about)) else {
            return answer(answered("", "report", "refused", "", "a report's kind must be lowercase letters and -, at most 20"));
        };
        let tell = |status: &str, text: &str, name: &str, path: Option<&Path>| {
            inner.report_line(about, status, name, path, text);
            answer(answered("", "report", status, name, text));
        };
        let named = |reader: &Json| reader.text().filter(|reader| is_reader(reader)).map(str::to_owned);
        let readers = message.get("readers").and_then(Json::list).filter(|readers| readers.len() <= MOST_READERS);
        let Some(readers) = readers.and_then(|readers| readers.iter().map(named).collect()) else {
            return tell("refused", &format!("readers must be a list of at most {MOST_READERS} reader names"), "", None);
        };
        match inner.start_report(about, readers, &answer) {
            Ok(()) => {}
            Err(Not::Refused(why)) => tell("refused", &why, "", None),
            Err(Not::Failed(why)) => {
                inner.say(Level::Error, format!("the report ({about}) could not be started"));
                tell("failed", &format!("the report could not be saved: {why}"), "", None);
            }
            Err(Not::Started(path, name, error)) => {
                inner.say(Level::Error, format!("the report {name} ({about}) could not be started: {error}"));
                inner.remove_report(&path); // outside the lock, since it may wait
                tell("failed", &format!("{name} could not be saved: {error}"), &name, Some(&path));
            }
        }
    }
}

impl Inner {
    /// Makes the report's folder and starts its thread. Only quick steps: the slow writing is on that thread.
    fn start_report(self: &Arc<Self>, about: &str, readers: Vec<String>, answer: &Answer) -> Result<(), Not> {
        let refused = |why: &str| Err(Not::Refused(why.to_owned()));
        let Some(pictures) = locked(&self.pictures).clone() else { return refused("this LeafPeek keeps no picture for reports") };
        let (files, folder) = (self.files(), &self.reports);
        let failed = |error: io::Error, path: &Path| Not::Failed(files::said(&error, path));
        let mut moving = locked(&self.moving);
        if moving.closing {
            return refused("LeafPeek is shutting down, so no report can be saved");
        }
        if alive(&moving.saving) {
            return refused("a report is still being saved");
        }
        if files.is_folder(folder) {
            let waiting = files.list(folder).map_err(|error| failed(error, folder))?.iter().filter(|path| files.is_folder(path)).count();
            if waiting >= MOST_REPORTS {
                return refused(&format!("{MOST_REPORTS} reports are waiting in {}; process or delete some first", folder.display()));
            }
        }
        let Some(kept) = pictures.kept() else {
            // On the same clock as the kept picture's, so it is more than FRESH
            return refused(&match pictures.newest_age() {
                Some(age) if age > FRESH => format!("the newest picture of the game is {age:.1} seconds old; a report needs one from the last {FRESH} seconds"),
                _ => format!("there is no picture of the game from the last {FRESH} seconds"),
            });
        };
        files.make_folders(folder).map_err(|error| failed(error, folder))?; // shared, and never removed
        let first = format!("report-{about}-{}", (self.tools.local)().stamp);
        let (mut name, mut number) = (first.clone(), 1);
        while files.exists(&folder.join(&name)) {
            number += 1;
            name = format!("{first}-{number}");
        }
        let path = folder.join(&name);
        // Its success proves that the folder is this report's, so only then may it be removed
        match files.make_folder(&path) {
            Err(error) if files::meant(&error) == io::ErrorKind::AlreadyExists => {
                return refused(&format!("the report's folder is already there: {}", files::said(&error, &path)));
            }
            made => made.map_err(|error| failed(error, &path))?,
        }
        let plugins = locked(&self.plugins_say).clone().map(|say| say()).unwrap_or_default();
        let report = Report { path: path.clone(), name: name.clone(), about: about.to_owned(), readers, kept, plugins };
        let (own, answer) = (self.clone(), answer.clone());
        // Started under the lock, so that a second request sees it alive
        match in_background("leafpeek report", move || own.write_report(&report, &answer)) {
            Ok(work) => moving.saving = Some(work),
            Err(error) => {
                moving.saving = None;
                return Err(Not::Started(path, name, error));
            }
        }
        Ok(())
    }

    /// On the report's own thread. Any failure removes the folder, which this report made.
    fn write_report(&self, report: &Report, answer: &Answer) {
        let Report { path, name, about, readers, kept, plugins } = report;
        let tell = |status: &str, text: &str| {
            self.report_line(about, status, name, Some(path), text);
            answer(answered("", "report", status, name.as_str(), text));
        };
        let written = caught(|| {
            kept.write(path, &self.tools.pictures.noted(&format!("report {about}")))?;
            let readings = kept.readings(about, self.tools.pictures, readers, plugins);
            self.write_readings(path, &readings.text).map(|()| readings.counted)
        });
        match written.flatten() {
            Err(why) => {
                self.say(Level::Error, format!("the report {name} ({about}) could not be saved"));
                self.remove_report(path);
                tell("failed", &format!("{name} could not be saved: {why}"));
            }
            Ok((read, unread)) => {
                self.say(Level::Info, format!("the report {name} ({about}) was saved"));
                tell("saved", &format!("saved {name}: {read} values read, {unread} not read"));
            }
        }
    }

    fn write_readings(&self, folder: &Path, text: &str) -> Result<(), String> {
        let (new, target) = (folder.join(format!("{READINGS}.new")), folder.join(READINGS));
        self.files().write(&new, &files::as_text(text)).map_err(|error| files::said(&error, &new))?;
        for wait in WAITS {
            if self.files().replace(&new, &target).is_ok() {
                return Ok(());
            }
            (self.tools.pause)(wait); // Windows can refuse while another program has the file open for a moment
        }
        let quoted = python::json::repr_text(&target.display().to_string());
        self.files().replace(&new, &target).map_err(|error| format!("{} -> {quoted}", files::said(&error, &new)))
    }

    /// Removes a failed report's folder, tried again after each of `WAITS`; what is left is named in the log.
    fn remove_report(&self, path: &Path) {
        for wait in WAITS.into_iter().map(Some).chain([None]) {
            match (self.files().remove_all(path), wait) {
                (Ok(()), _) => return,
                (Err(error), _) if files::meant(&error) == io::ErrorKind::NotFound => return,
                (Err(_), Some(wait)) => (self.tools.pause)(wait),
                (Err(_), None) => {}
            }
        }
        if self.files().exists(path) {
            self.say(Level::Warning, format!("the failed report's folder {} could not be removed; delete it by hand", path.display()));
        }
    }

    /// Writes a report's line in the events file.
    fn report_line(&self, about: &str, status: &str, name: &str, path: Option<&Path>, text: &str) {
        let mut moving = locked(&self.moving);
        let folder = path.map(|path| self.if_there(path)).unwrap_or_default();
        let fields = Object::new().with("event", "report").with("about", about).with("status", status).with("name", name);
        self.line(&mut moving, fields.with("folder", folder).with("text", cut(text)).with("pictures", self.tools.pictures.word()));
    }
}
