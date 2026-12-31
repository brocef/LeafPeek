//! `leafpeek-keeper`: the developer's site starts it, and hands it what a page in the browser collects for tasks and reports (docs/recordings.md). It has the
//! collector of `leafpeek run`, so there is one code that chooses the names and writes the files. A player's LeafPeek has none of it.
//!
//! `leafpeek-keeper TASK_FILES [DATA_FOLDER]`. Without the second it finds the data folder as LeafPeek does. Its first line says both.

mod given;
mod speaks;

use std::path::{Path, PathBuf};
use std::sync::Arc;

use commands::around::{Around, Done, Ended};
use commands::recordings;
use engine::Log;
use host::collecting::tasks::Sort;
use host::collecting::{Alone, Local, TaskCollector, Tools};
use host::given::{CoreLog, Level, Line};
use types::Object;

use given::Shown;
use speaks::Keeper;

/// Every picture that comes here is a browser's.
const PICTURES: Sort = Sort::Browser;

/// What the collector says goes to standard error, which the site shows.
struct Told(commands::around::Print);

impl CoreLog for Told {
    fn take(&self, line: Line) {
        if line.level > Level::Debug {
            self.0.line(format!("{}: {}", line.part, line.text));
        }
    }
}

fn keeps(words: &[String], around: &Around) -> Done {
    let (task_files, data) = match words {
        [task_files] => (task_files, around.data_folder(true)?),
        [task_files, data] => (task_files, PathBuf::from(data)),
        _ => return Err(Ended("usage: leafpeek-keeper TASK_FILES [DATA_FOLDER]".to_owned())),
    };
    let task_files = Path::new(task_files);
    around.goes_on_unheard(); // what is being saved is saved to its end, also when the site is gone
    _ = around.stops.ignore(); // Ctrl+C reaches the site too, and the end of the input follows
    let errors = around.errors.clone();
    let tools = recordings::tools(
        around,
        Log::to(move |level, line| {
            if !matches!(level, engine::Level::Debug) {
                errors.line(line);
            }
        }),
    );
    let (shown, local) = (Arc::new(Shown::new(tools.clone(), around.home.clone())), tools.local);
    let collector = TaskCollector::new(
        &data.join("tasks"),
        Tools {
            clips: shown.clone(),
            files: around.shelf.files.clone(),
            log: Arc::new(Told(around.errors.clone())),
            clock: around.clock.clone(),
            local: Arc::new(move || {
                let now = local();
                Local { written: now.written, stamp: now.stamp }
            }),
            pause: around.sleep.clone(),
            pictures: PICTURES,
            alone: Alone::MadeSure,
        },
    );
    collector.read_from(shown.clone());
    collector.tell_of(task_files.to_path_buf());
    let folders = Object::new().with("task_files", task_files.display().to_string()).with("data", data.display().to_string());
    around.out.line(types::Json::from(folders).written());
    let keeper = Keeper { collector, shown, files: around.shelf.files.clone(), task_files: task_files.to_path_buf(), pictures: PICTURES };
    keeper.to_the_end(&mut *(around.input)(), &|answer| around.out.line(answer.written())).map_err(Ended)?;
    Ok(0)
}

/// The whole program. The exit code.
pub fn run(words: &[String], around: &Around) -> i32 {
    keeps(words, around).unwrap_or_else(|Ended(why)| {
        around.errors.line(format!("leafpeek-keeper: {why}"));
        1
    })
}
