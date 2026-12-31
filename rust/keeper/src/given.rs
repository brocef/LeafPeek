//! The picture of a request, for the collector: it takes the place of the engine's newest picture and of the pictures that `leafpeek run` keeps.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use frames::recording::{Folder, single};
use frames::{Problem, Tools};
use host::collecting::tasks::Sort;
use host::collecting::{Clips, FRESH, Hears, Kept, Pictures, Readings};
use host::core::locked;
use picture::Pixels;
use system::{GameWindow, Rect, Size};
use telling::logs::without_home;
use telling::readings_file::counted;
use types::Json;

const NO_RECORDING: &str = "a page in the browser records nothing; use leafpeek run for that";

/// What came with a request.
pub struct Picture {
    pub pixels: Pixels,
    /// The reading of the page's clock when it was taken.
    pub time: f64,
    /// Seconds since the page last looked at it.
    pub age: f64,
    /// The text of `readings.json`, as the page made it, with the same as JSON. Only a report has it.
    pub readings: Option<(String, Json)>,
}

impl Picture {
    /// As a browser's picture has it: the picture is all that is known of the window.
    fn window(&self) -> GameWindow {
        let (width, height) = (self.pixels.width() as u32, self.pixels.height() as u32);
        let screen = Rect { x: 0.0, y: 0.0, width: f64::from(width), height: f64::from(height) };
        GameWindow { id: 0, owner: String::new(), title: String::new(), screen, drawing: Size { width, height }, frame: None }
    }

    fn write(&self, tools: &Tools, path: &Path, notes: &str, folder: Folder) -> Result<(), Problem> {
        single(tools, path, notes, folder, (&self.pixels, self.time, &self.window()))
    }
}

/// The picture of the request that is being done; none between two requests, and with one that brought none.
pub struct Shown {
    tools: Tools,
    home: PathBuf,
    now: Mutex<Option<Arc<Picture>>>,
}

impl Shown {
    pub fn new(tools: Tools, home: PathBuf) -> Self {
        Self { tools, home, now: Mutex::default() }
    }

    pub fn show(&self, picture: Option<Picture>) {
        *locked(&self.now) = picture.map(Arc::new);
    }

    fn picture(&self) -> Option<Arc<Picture>> {
        locked(&self.now).clone().filter(|picture| picture.age <= FRESH)
    }

    /// Why there is no picture to save.
    fn missing(&self) -> String {
        match self.newest_age() {
            Some(age) => format!("the newest picture of the game is {age:.1} seconds old; a capture needs one from the last {FRESH} seconds"),
            None => "there is no picture of the game to save".to_owned(),
        }
    }
}

impl Clips for Shown {
    fn capture_to(&self, path: &Path, notes: &str, told: Hears) -> Result<String, String> {
        let Some(picture) = self.picture() else { return Ok(self.missing()) };
        let name = path.file_name().unwrap_or_default().to_string_lossy();
        match picture.write(&self.tools, path, notes, Folder::New) {
            Ok(()) => told("saved", &format!("saved {name}")),
            Err(why) => {
                if !why.is_exists() {
                    _ = self.tools.files.remove_all(path); // else half a recording counts as a result
                }
                told("failed", &without_home(&format!("{name} could not be written: {why}"), Some(&self.home)));
            }
        }
        Ok(String::new())
    }

    fn record_to(&self, _: &Path, _: &str, _: f64, _: Hears) -> Result<String, String> {
        Ok(NO_RECORDING.to_owned())
    }

    fn stop_recording(&self) -> Result<bool, String> {
        Ok(false)
    }

    /// Only the plugins of a host ask.
    fn pictures_from(&self) -> Option<String> {
        None
    }
}

impl Pictures for Shown {
    fn kept(&self) -> Option<Box<dyn Kept>> {
        let picture = self.picture().filter(|picture| picture.readings.is_some())?;
        Some(Box::new(OfRequest { picture, tools: self.tools.clone() }))
    }

    fn newest_age(&self) -> Option<f64> {
        locked(&self.now).as_ref().map(|picture| picture.age)
    }
}

struct OfRequest {
    picture: Arc<Picture>,
    tools: Tools,
}

impl Kept for OfRequest {
    fn write(&self, folder: &Path, notes: &str) -> Result<(), String> {
        self.picture.write(&self.tools, folder, notes, Folder::Made).map_err(|problem| problem.to_string())
    }

    /// The page made them, with the kind of the report and the names of the readers in them.
    fn readings(&self, _: &str, _: Sort, _: &[String], _: &[(String, Json)]) -> Readings {
        self.picture.readings.as_ref().map_or_else(|| Readings { text: String::new(), counted: (0, 0) }, |(text, json)| Readings { text: text.clone(), counted: counted(json) })
    }
}
