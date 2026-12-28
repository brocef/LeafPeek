//! Discarding a task's newest result: its folder is moved into `discarded/`, on a thread of its own. Follows `TaskCollector._start_discard` and
//! what it calls.

use std::io;
use std::path::Path;

use types::{Json, Object};

use super::{Answer, DISCARDED, Inner, Moving, TaskCollector, WAITS, alive, answered, cut, if_text, in_background, results, shown, unless_it_breaks};
use crate::core::locked;
use crate::given::Level;

/// Why a discard's move failed, worded for its case, with no path: a Windows error's text holds both whole paths. Follows `_why`.
fn why(name: &str, task: &str, error: &io::Error) -> String {
    let why = match files::kind(error) {
        "PermissionError" => "something has a file in it open (a viewer, or a recording tool); close it and try again".to_owned(),
        "FileNotFoundError" => "it is no longer there".to_owned(),
        "FileExistsError" | "NotADirectoryError" => format!("tasks/{task}/{DISCARDED} is not a folder; move it aside by hand"),
        _ => match files::windows_number(error) {
            Some(number) => format!("{} (Windows error {number})", files::reason(error)),
            None => files::reason(error),
        },
    };
    cut(&format!("{name} could not be moved: {why}"))
}

impl TaskCollector {
    /// Starts the thread of a discard, one at a time: the tries at moving a held folder would keep the plugin's reading thread waiting.
    pub(super) fn start_discard(&self, task: &str, asked: Option<&Json>, amount: i64, answer: &Answer) {
        let inner = &self.0;
        let started = {
            let mut moving = locked(&inner.moving);
            if moving.closing {
                Err(("refused", "LeafPeek is shutting down, so nothing can be discarded".to_owned()))
            } else if alive(&moving.discarding) {
                Err(("refused", "a discard is still being done".to_owned()))
            } else {
                let (own, task, wanted, answer) = (inner.clone(), task.to_owned(), asked.cloned(), answer.clone());
                let work = in_background("leafpeek discard", move || own.discard_whatever_happens(&task, wanted.as_ref(), amount, &answer));
                moving.discarding = work.as_ref().ok().cloned();
                work.map(|_| ()).map_err(|error| {
                    inner.say(Level::Error, format!("the discard of {} could not be started: {error}", shown(asked)));
                    ("failed", format!("the discard could not be started: {}", files::kind(&error)))
                })
            }
        };
        if let Err((status, text)) = started {
            inner.discard_line(task, status, &if_text(asked), &text, Some(amount));
            answer(answered(task, "discard", status, if_text(asked), &text));
        }
    }
}

impl Inner {
    /// The name of the result that is discarded, or why it may not be.
    fn may_be_discarded(&self, moving: &Moving, task: &str, asked: Option<&str>) -> Result<String, String> {
        let folder = self.folder.join(task);
        let Some(asked) = asked.filter(|asked| results::is_result(asked, task)) else {
            return Err(format!("name must be a result of {task}, {task}-<number>"));
        };
        if !self.files().is_folder(&folder.join(asked)) {
            return Err(format!("{asked} is not there"));
        }
        // Before "only the newest": a result being written has its folder already, and would be named as the newest
        if moving.writing.contains(&(task.to_owned(), asked.to_owned())) {
            return Err(format!("{asked} is still being written; discard it once it is saved"));
        }
        if moving.writing.iter().any(|(own, _)| own == task) {
            return Err(format!("a result of {task} is still being written; discard once it is saved"));
        }
        let last = results::newest(self.files(), &self.folder, task).unwrap_or_else(|| "None".to_owned());
        if last != asked {
            return Err(format!("only the newest result, {last}, can be discarded"));
        }
        if self.files().exists(&folder.join(DISCARDED).join(asked)) {
            return Err(format!("{DISCARDED}/{asked} is already there; move one of them by hand"));
        }
        Ok(asked.to_owned())
    }

    /// On its own thread. When something breaks down in it, the task can be collected for again, and the plugin is answered.
    fn discard_whatever_happens(&self, task: &str, asked: Option<&Json>, amount: i64, answer: &Answer) {
        let Err(why) = unless_it_breaks(|| self.discard(task, asked, amount, answer)) else { return };
        locked(&self.moving).discarding_task = None; // this one's: there is one discard at a time
        let name = shown(asked);
        self.say(Level::Error, format!("the discard of {name} could not be done: {why}"));
        let text = cut(&format!("{name} could not be moved: an error in LeafPeek")); // the log alone says which, since it could name a folder
        self.discard_line(task, "failed", &if_text(asked), &text, Some(amount));
        answer(answered(task, "discard", "failed", if_text(asked), &text));
    }

    /// Moves the task's newest result into `discarded/`, writes its line, then answers.
    fn discard(&self, task: &str, asked: Option<&Json>, amount: i64, answer: &Answer) {
        let say = |status: &str, text: &str| {
            self.discard_line(task, status, &if_text(asked), text, Some(amount));
            answer(answered(task, "discard", status, if_text(asked), text));
        };
        self.count_before(task);
        let checked = {
            let mut moving = locked(&self.moving);
            let checked = self.may_be_discarded(&moving, task, asked.and_then(Json::text));
            if checked.is_ok() {
                // Until this discard answers, no result of the task is started, so none can be saved during the move
                moving.discarding_task = Some(task.to_owned());
            }
            checked
        };
        let name = match checked {
            Ok(name) => name,
            Err(why) => return say("refused", &why),
        };
        let discarded = self.folder.join(task).join(DISCARDED);
        let target = discarded.join(&name);
        if let Err(error) = self.move_there(&self.folder.join(task).join(&name), &discarded, &target) {
            self.say(Level::Warning, format!("the result {name} of the collection task {task} could not be discarded"));
            locked(&self.moving).discarding_task = None; // before the answer, so that a picture asked for once it comes is not refused
            return say("failed", &why(&name, task, &error));
        }
        self.say(Level::Info, format!("the result {name} of the collection task {task} was discarded into {}", target.display()));
        let text = {
            let mut moving = locked(&self.moving);
            moving.discarding_task = None;
            let after = results::count(self.files(), &self.folder, task);
            moving.counted.insert(task.to_owned(), after);
            let text = cut(&format!("discarded {name}: {after} of {amount} now"));
            let fields = Object::new().with("event", "discard").with("task", task).with("status", "discarded").with("name", name.as_str());
            let fields = fields.with("folder", self.if_there(&target)).with("text", text.as_str());
            self.line(&mut moving, fields.with("count", after as i64).with("amount", amount));
            text
        };
        answer(answered(task, "discard", "discarded", name, &text));
    }

    /// Moves a result's folder in one step, tried again while something has a file in it open.
    fn move_there(&self, source: &Path, folder: &Path, target: &Path) -> io::Result<()> {
        match self.files().make_folder(folder) {
            Err(error) if !(files::meant(&error) == io::ErrorKind::AlreadyExists && self.files().is_folder(folder)) => return Err(error),
            _ => {}
        }
        for wait in WAITS {
            match self.files().replace(source, target) {
                Err(error) if files::kind(&error) == "PermissionError" => (self.tools.pause)(wait),
                done => return done,
            }
        }
        self.files().replace(source, target)
    }

    /// Writes a refused or failed discard's line, whose folder is always "".
    pub(super) fn discard_line(&self, task: &str, status: &str, name: &Json, text: &str, amount: Option<i64>) {
        let mut moving = locked(&self.moving);
        let count = results::count(self.files(), &self.folder, task) as i64;
        let fields = Object::new().with("event", "discard").with("task", task).with("status", status).with("name", name.clone()).with("folder", "");
        self.line(&mut moving, fields.with("text", cut(text)).with("count", count).with("amount", amount));
    }
}
