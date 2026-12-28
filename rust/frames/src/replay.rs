//! A recording played back (docs/design.md, section 14.2). Follows `leafpeek/frames/replay.py`, and `Replay` in `leafpeek/engine/inputs.py`.
//!
//! `Replay` hands back the recording's pictures and failures in their order as the finder of the game's window and the source of its pictures, so
//! that anything that reads pictures can run without the game. `input` is the same recording as the input of an engine. Of pictures stored as
//! cut-outs with their places a whole one is made, black beside them.

use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::time::Duration;

use engine::inputs::Recorded;
use engine::observation::reason_named;
use engine::{Look, Observation, Picture};
use files::Files;
use picture::Pixels;
use system::{CaptureFailure, CaptureReason, Clock, Frame, FrameSource, GameWindow, Rect, Size, System, WindowFinder};
use types::Json;

use crate::recording::{field, number, read_entries, text};
use crate::{Problem, pictures};

/// Of a picture that is put together from cut-outs: 16,384 x 16,384, far more than a screen has. Without a limit a wrong number in the file would end the
/// program for lack of memory.
const MOST_PIXELS: u64 = 1 << 28;

/// A side or a place in a picture.
fn pixels(entry: &Json, name: &str) -> Result<usize, Problem> {
    let found = field(entry, name)?;
    let whole = found.whole().ok_or_else(|| Problem::Fault(format!("'{name}' is {}, and no whole number", found.repr())))?;
    usize::try_from(whole).map_err(|_| Problem::Value(format!("'{name}' is {whole}, which is less than 0")))
}

fn drawing_of(entry: &Json) -> Result<Size, Problem> {
    let drawing = field(entry, "drawing")?;
    let side = |name| Ok(u32::try_from(pixels(drawing, name)?).unwrap_or(u32::MAX));
    Ok(Size { width: side("width")?, height: side("height")? })
}

/// The window that an entry tells of.
pub fn window_of(entry: &Json, owner: &str, title: &str) -> Result<GameWindow, Problem> {
    let at = field(entry, "geometry")?;
    let screen = Rect { x: number(at, "x")?, y: number(at, "y")?, width: number(at, "width")?, height: number(at, "height")? };
    let id = pixels(entry, "window")? as u64;
    Ok(GameWindow { id, owner: owner.to_owned(), title: title.to_owned(), screen, drawing: drawing_of(entry)?, frame: None })
}

/// The pixels of a picture's entry in the recording at `path`.
pub fn load_pixels(files: &dyn Files, path: &Path, entry: &Json) -> Result<Pixels, Problem> {
    let read = |entry: &Json| {
        let file = path.join(text(entry, "file")?);
        pictures::read(files, &file).ok_or_else(|| Problem::Recording(format!("{} could not be read", file.display())))
    };
    if entry.get("file").is_some() {
        return read(entry);
    }
    let Size { width, height } = drawing_of(entry)?;
    if u64::from(width) * u64::from(height) > MOST_PIXELS {
        return Err(Problem::Value(format!("a picture of {width} x {height} pixels is too large")));
    }
    let mut whole = Pixels::by_rows(height as usize, width as usize, |_, _| ());
    for crop in entry.get("crops").and_then(Json::list).unwrap_or_default() {
        let part = read(crop)?;
        let (left, top) = (pixels(crop, "x")?, pixels(crop, "y")?);
        for (row, from) in part.view().rows().enumerate() {
            let to = whole.row_mut(top + row).get_mut(left..left + part.width());
            let Some(to) = to else { return Err(Problem::Value("a cut-out reaches over the picture's edge".to_owned())) };
            to.copy_from_slice(from);
        }
    }
    Ok(whole)
}

/// The reason in the entry of a capture that failed.
fn reason_of(entry: &Json) -> Result<CaptureReason, Problem> {
    let word = text(entry, "reason")?;
    reason_named(word).ok_or_else(|| Problem::Value(format!("{} is not a valid CaptureReason", python::json::repr_text(word))))
}

/// The observations of a recording, for `engine::inputs::Replay`.
pub fn observations(files: Arc<dyn Files>, path: &Path) -> Recorded {
    let (path, entries) = (path.to_path_buf(), read_entries(&*files, path));
    Box::new(entries.filter_map(move |entry| entry.and_then(|entry| observation(&*files, &path, &entry)).map_err(|why| why.to_string()).transpose()))
}

fn observation(files: &dyn Files, path: &Path, entry: &Json) -> Result<Option<Observation>, Problem> {
    let nothing = |reason| Ok(Look::Nothing { reason, window: None });
    let look = match text(entry, "type")? {
        "frame" => {
            let (window, pixels) = (window_of(entry, "", "")?, Arc::new(load_pixels(files, path, entry)?));
            Ok(Look::Picture(Picture { window, pixels, again: false, parts: None, surface: None }))
        }
        "capture_failure" => nothing(reason_of(entry)?),
        "window_lost" => nothing(CaptureReason::WindowGone),
        _ => return Ok(None),
    };
    Ok(Some(Observation { time: number(entry, "t")?, look: look? }))
}

/// The computer a recording was made on, from its header; None for one that is not named there. The error says that there is no recording.
pub fn made_on(files: &dyn Files, path: &Path) -> Result<Option<System>, Problem> {
    let header = read_entries(files, path).next().transpose()?;
    let header = header.filter(|header| header.get("type").and_then(Json::text) == Some("header"));
    let named = header.as_ref().and_then(|header| header.get("platform")).and_then(Json::text);
    Ok([System::Mac, System::Windows].into_iter().find(|system| system.word() == named && named.is_some()))
}

/// A recording as the input of an engine: as fast as it can be read, or paced as it was recorded, by this clock. The error says that there is no
/// recording.
pub fn input(files: Arc<dyn Files>, path: &Path, paced_by: Option<Clock>) -> Result<engine::inputs::Replay, Problem> {
    let from = made_on(&*files, path)?;
    Ok(engine::inputs::Replay::new(observations(files, path), from, paced_by))
}

/// To pace a recording by.
pub struct Pace {
    pub clock: Clock,
    /// Waits so many seconds.
    pub wait: Box<dyn Fn(f64) + Send + Sync>,
}

pub struct Replay {
    files: Arc<dyn Files>,
    path: PathBuf,
    pace: Option<Pace>,
    /// Without the header.
    entries: Vec<Json>,
    going: Mutex<Going>,
}

#[derive(Default)]
struct Going {
    next: usize,
    window: Option<GameWindow>,
    lost: bool,
    started: Option<f64>,
    broken: Option<Arc<Problem>>,
}

impl Replay {
    pub fn new(files: Arc<dyn Files>, path: &Path, pace: Option<Pace>) -> Result<Self, Problem> {
        let mut entries = read_entries(&*files, path).collect::<Result<Vec<_>, _>>()?;
        for entry in &entries {
            text(entry, "type")?;
        }
        entries.retain(|entry| kind(entry) != "header");
        Ok(Self { files, path: path.to_path_buf(), pace, entries, going: Mutex::default() })
    }

    /// Why the last picture asked for could not be read, when the recording itself is broken there and it is not a failure that was recorded.
    pub fn broken(&self) -> Option<Arc<Problem>> {
        self.going.lock().unwrap_or_else(PoisonError::into_inner).broken.clone()
    }

    /// Takes in what the recording says of the window before its next picture or failure.
    fn advanced(&self) -> io::Result<MutexGuard<'_, Going>> {
        let mut going = self.going.lock().unwrap_or_else(PoisonError::into_inner);
        while let Some(entry) = self.entries.get(going.next) {
            match kind(entry) {
                "window_found" => (going.window, going.lost) = (Some(window_of(entry, "", "").map_err(io::Error::other)?), false),
                "window_lost" => going.lost = true,
                "frame" | "capture_failure" => break,
                _ => {} // a note, a step, or a kind that a later version wrote, at which Python stops with an error
            }
            going.next += 1;
        }
        Ok(going)
    }

    fn taken(&self, window: &GameWindow) -> Result<Frame, CaptureFailure> {
        let failed = |why: String| CaptureFailure::new(CaptureReason::Failed, why);
        let mut going = self.advanced().map_err(|error| failed(error.to_string()))?;
        going.broken = None;
        let Some(entry) = self.entries.get(going.next).filter(|_| !going.lost) else {
            return Err(CaptureFailure::new(CaptureReason::WindowGone, if going.lost { "" } else { "end of the recording" }));
        };
        going.next += 1;
        self.given(entry, &mut going, window).unwrap_or_else(|why| {
            let told = failed(why.to_string());
            going.broken = Some(Arc::new(why));
            Err(told)
        })
    }

    /// What this entry gives: a picture, or the failure that was recorded. The outer error is a recording that is broken there.
    fn given(&self, entry: &Json, going: &mut Going, window: &GameWindow) -> Result<Result<Frame, CaptureFailure>, Problem> {
        let time = number(entry, "t")?;
        if let Some(pace) = &self.pace {
            let now = (pace.clock)();
            let wait = *going.started.get_or_insert(now - time) + time - now;
            if wait > 0.0 {
                (pace.wait)(wait);
            }
        }
        if kind(entry) == "capture_failure" {
            return Ok(Err(CaptureFailure::new(reason_of(entry)?, entry.get("detail").and_then(Json::text).unwrap_or_default())));
        }
        let window = window_of(entry, &window.owner, &window.title)?;
        Frame::new(load_pixels(&*self.files, &self.path, entry)?, time, window).map(Ok).map_err(|why| Problem::Value(why.to_string()))
    }
}

fn kind(entry: &Json) -> &str {
    entry.get("type").and_then(Json::text).unwrap_or_default()
}

impl WindowFinder for Replay {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        let mut going = self.advanced()?;
        if going.window.is_none()
            && let Some(entry) = self.entries.get(going.next).filter(|entry| kind(entry) == "frame")
        {
            going.window = Some(window_of(entry, "", "").map_err(io::Error::other)?);
        }
        Ok(going.window.clone().filter(|_| !going.lost))
    }

    fn refresh(&self, _window: &GameWindow) -> io::Result<Option<GameWindow>> {
        let going = self.advanced()?;
        Ok(going.window.clone().filter(|_| !going.lost))
    }
}

impl FrameSource for Replay {
    /// A picture that cannot be read is a failed capture here; Python stops with an error.
    fn grab(&self, window: &GameWindow, _timeout: Duration) -> Result<Frame, CaptureFailure> {
        self.taken(window)
    }
}
