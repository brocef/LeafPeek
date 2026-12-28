//! Development mode: which tasks there are, and what the host's collector is handed, so that the Development plugin can record and capture for them. Follows
//! `_development` in `leafpeek/tools/run.py`.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Weak};

use engine::view::KeptPicture;
use frames::clips;
use frames::recording::{Folder, Writer};
use host::collecting::{self, Hears, Local, Pictures, Readings, TaskCollector};
use host::joining::{CoreLogs, Reader};
use picture::LetterSet;
use telling::logs::{Level, Record, shown};
use telling::readings_file::{Accepted, Kept, counted, readings_file};
use types::{Json, ToJson};

use crate::around::Around;
use crate::program::VERSION;
use crate::recordings::stamp;
use crate::task_folders;

const PART: &str = "tools.run";

/// What development mode adds to a host.
pub struct Development {
    /// The folder that holds the Development plugin's.
    pub plugins: PathBuf,
    pub collector: Arc<TaskCollector>,
}

/// Whether `LEAFPEEK_DEVELOPMENT=1` asks for development mode, in a copy of the repository. Another value than 1 is told in the log.
pub fn asked(around: &Around, logs: &CoreLogs) -> Option<PathBuf> {
    let says = |level, line: String| logs.write(&Record::new(level, PART, line));
    let value = around.variable("LEAFPEEK_DEVELOPMENT");
    if value.is_empty() {
        return None;
    }
    if value != "1" {
        says(Level::Warning, format!("LEAFPEEK_DEVELOPMENT is {}; only 1 turns development mode on", python::json::repr_text(&value)));
        return None;
    }
    let off = "so development mode is off: it is only for a copy of LeafPeek's repository";
    let Some(tasks) = task_folders::beside() else {
        says(Level::Warning, format!("LEAFPEEK_DEVELOPMENT is 1, but this program lies in no copy of LeafPeek's repository, {off}"));
        return None;
    };
    let place = shown(&tasks, Some(&around.home));
    if !around.shelf.files.is_folder(&tasks) {
        says(Level::Warning, format!("LEAFPEEK_DEVELOPMENT is 1, but there is no tasks folder at {place}, {off}"));
        return None;
    }
    says(Level::Info, format!("development mode is on: the Development plugin can record and capture for the tasks in {place}"));
    Some(tasks)
}

struct Recordings(Arc<clips::Clips>);

impl collecting::Clips for Recordings {
    fn capture_to(&self, path: &Path, notes: &str, told: Hears) -> Result<String, String> {
        Ok(self.0.capture_to(path, notes, told))
    }

    fn record_to(&self, path: &Path, notes: &str, longest: f64, told: Hears) -> Result<String, String> {
        Ok(self.0.record_to(path, notes, longest, told))
    }

    fn stop_recording(&self) -> Result<bool, String> {
        Ok(self.0.stop_recording())
    }

    fn pictures_from(&self) -> Option<String> {
        engine::inputs::FrameInput::pictures_from(&*self.0).map(|system| system.name().to_owned())
    }
}

/// The newest picture of the engine, for reports.
struct Newest {
    /// Weak: the engine's host holds the collector.
    reader: Weak<Reader<clips::Clips>>,
    tools: frames::Tools,
}

struct Newly {
    picture: Arc<KeptPicture>,
    tools: frames::Tools,
}

impl Pictures for Newest {
    fn kept(&self) -> Option<Box<dyn collecting::Kept>> {
        let picture = self.reader.upgrade()?.engine.kept_picture()?;
        Some(Box::new(Newly { picture, tools: self.tools.clone() }))
    }

    fn newest_age(&self) -> Option<f64> {
        self.reader.upgrade()?.engine.newest_picture_age()
    }
}

impl collecting::Kept for Newly {
    fn write(&self, folder: &Path, notes: &str) -> Result<(), String> {
        let picture = &self.picture;
        let write = || {
            let mut writer = Writer::new(&self.tools, folder, notes, Some(picture.time), Folder::Made)?;
            writer.frame(&picture.pixels, picture.time, &picture.window, None)?;
            writer.close()
        };
        write().map_err(|why: frames::Problem| why.to_string())
    }

    fn readings(&self, about: &str, readers: &[String], plugins: &[(String, Json)]) -> Readings {
        let picture = &self.picture;
        let accepted = |(name, one): &(&'static str, types::Accepted)| Accepted { name, value: one.value.to_json(), read_at: one.read_at, visible: one.visible };
        let kept = Kept {
            time: picture.time,
            width: picture.pixels.width() as i64,
            height: picture.pixels.height() as i64,
            font_set: if picture.letters == LetterSet::Windows { "windows" } else { "crossover" },
            pictures_from: picture.pictures_from.map(system::System::name),
            readings: picture.readings.iter().map(|(name, one)| (*name, one.value.to_json(), one.reason)).collect(),
            completed: picture.completed.iter().map(|(name, one)| (*name, one.value.to_json())).collect(),
            areas: picture.areas.iter().map(|(name, area)| (*name, area.clone())).collect(),
            accepted: picture.values.0.iter().map(accepted).collect(),
        };
        let readers: Vec<&str> = readers.iter().map(String::as_str).collect();
        let plugins: Vec<(&str, Json)> = plugins.iter().map(|(name, said)| (name.as_str(), said.clone())).collect();
        let file = readings_file(&kept, about, &readers, &(self.tools.local)().written, VERSION, &plugins);
        let mut text = String::new();
        engine::seen::indented(&file, Json::written_in_letters, 0, &mut text);
        Readings { text: text + "\n", counted: counted(&file) }
    }
}

impl Development {
    /// `folder` is the data folder; `task_files` the repository's `tasks`.
    pub fn new(task_files: &Path, folder: &Path, clips: &Arc<clips::Clips>, around: &Around, logs: &Arc<CoreLogs>) -> Self {
        let now = around.now.clone();
        let local = move || {
            let written = now().iso();
            Local { stamp: stamp(&written), written }
        };
        let tools = collecting::Tools {
            clips: Arc::new(Recordings(clips.clone())),
            files: around.shelf.files.clone(),
            log: logs.clone(),
            clock: around.clock.clone(),
            local: Arc::new(local),
            pause: around.pause.clone(),
        };
        Self { plugins: task_files.with_file_name("leafpeek").join("devtools"), collector: Arc::new(TaskCollector::new(&folder.join("tasks"), tools)) }
    }

    /// The engine whose newest picture reports save.
    pub fn read_from(collector: &TaskCollector, reader: &Arc<Reader<clips::Clips>>, tools: &frames::Tools) {
        collector.read_from(Arc::new(Newest { reader: Arc::downgrade(reader), tools: tools.clone() }));
    }
}
