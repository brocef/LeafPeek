//! The folder of a case, on the computer's disk, with the clock and the date that the case gives.

use std::collections::BTreeMap;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use engine::log::{Level, Log};
use engine::png_files::decoded;
use files::{About, Disk, Files, Kind};
use frames::{Local, Problem, Program, Tools};
use system::{GameWindow, Rect, Size};
use types::{Json, Object};

use super::{bytes, hexadecimal, list, number, text, told_pixels, whole};

pub fn locked<T>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

/// What the time is in a case.
struct Times {
    clock: f64,
    /// With its zone, as Python writes it.
    now: String,
}

pub struct World {
    pub folder: PathBuf,
    pub tools: Tools,
    pub disk: Arc<Shaky>,
    times: Arc<Mutex<Times>>,
    log: Arc<Mutex<Vec<Json>>>,
    seen: BTreeMap<String, Option<Vec<u8>>>,
}

impl Drop for World {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.folder);
    }
}

/// The disk, on which no picture can be written while it is full.
#[derive(Debug, Default)]
pub struct Shaky {
    disk: Disk,
    pub full: AtomicBool,
}

impl Files for Shaky {
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        self.disk.read(path)
    }
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        if self.full.load(Ordering::SeqCst) && data.starts_with(b"\x89PNG") {
            return Err(io::Error::new(io::ErrorKind::StorageFull, "the disk is full"));
        }
        self.disk.write(path, data)
    }
    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.disk.write_new_private(path, data)
    }
    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.disk.append(path, data)
    }
    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn files::Open>> {
        self.disk.open(path, anew)
    }
    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()> {
        self.disk.append_line(path, line)
    }
    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.disk.replace(from, to)
    }
    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.disk.move_new(from, to)
    }
    fn remove(&self, path: &Path) -> io::Result<()> {
        self.disk.remove(path)
    }
    fn make_folders(&self, path: &Path) -> io::Result<()> {
        self.disk.make_folders(path)
    }
    fn make_folder(&self, path: &Path) -> io::Result<()> {
        self.disk.make_folder(path)
    }
    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        self.disk.remove_folder(path)
    }
    fn remove_all(&self, path: &Path) -> io::Result<()> {
        self.disk.remove_all(path)
    }
    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        self.disk.list(path)
    }
    fn about(&self, path: &Path) -> io::Result<About> {
        self.disk.about(path)
    }
    fn sync(&self, path: &Path) -> io::Result<()> {
        self.disk.sync(path)
    }
    fn sync_folder(&self, folder: &Path) -> io::Result<()> {
        self.disk.sync_folder(folder)
    }
    fn hold(&self, path: &Path, new: bool) -> io::Result<files::Hold> {
        self.disk.hold(path, new)
    }
    fn link(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.disk.link(from, to)
    }
    fn itself(&self, path: &Path) -> io::Result<Kind> {
        self.disk.itself(path)
    }
    fn names(&self, path: &Path) -> io::Result<u64> {
        self.disk.names(path)
    }
    fn resolved(&self, path: &Path) -> PathBuf {
        self.disk.resolved(path)
    }
}

/// `2026-12-01T20:15:30.000250+09:00` as LeafPeek is handed it.
fn local(now: &str) -> Local {
    let (second, rest) = now.split_at_checked(19).unwrap_or((now, ""));
    let (fraction, zone) = rest.split_at(rest.find(['+', '-']).unwrap_or(rest.len()));
    let stamp = second.replace(['-', ':'], "").replace('T', "-");
    let microsecond = format!("{:0<6}", fraction.trim_start_matches('.')).parse().unwrap_or(0);
    Local { written: format!("{second}{zone}"), stamp, microsecond }
}

impl World {
    pub fn new(given: &Json) -> Result<Self, String> {
        static MADE: AtomicUsize = AtomicUsize::new(0);
        let folder = std::env::temp_dir().join(format!("leafpeek-dev-{}-{}", std::process::id(), MADE.fetch_add(1, Ordering::SeqCst)));
        std::fs::create_dir_all(&folder).map_err(|error| error.to_string())?;
        let folder = std::fs::canonicalize(&folder).map_err(|error| error.to_string())?;
        // Windows then writes a sign before it, and takes neither / nor .. behind that
        let folder = folder.to_str().and_then(|name| name.strip_prefix(r"\\?\")).map_or(folder.clone(), PathBuf::from);
        let times = Arc::new(Mutex::new(Times { clock: 0.0, now: "2026-12-01T20:15:30+09:00".to_owned() }));
        let (log, disk) = (Arc::new(Mutex::new(Vec::new())), Arc::new(Shaky::default()));
        let (lines, for_clock, for_local) = (log.clone(), times.clone(), times.clone());
        let write = move |level: Level, line: &str| {
            let level = match level {
                Level::Debug => return,
                Level::Info => "info",
                Level::Warning => "warning",
                Level::Error => "error",
            };
            locked(&lines).push(Json::List(vec![level.into(), line.into()]));
        };
        let program = Program { version: "0.3.0".to_owned(), platform: "windows".to_owned(), os: "Windows-11 (AMD64)".to_owned() };
        let tools = Tools {
            files: disk.clone(),
            log: Log::to(write),
            clock: Arc::new(move || locked(&for_clock).clock),
            local: Arc::new(move || local(&locked(&for_local).now)),
            program: Arc::new(program),
        };
        let mut world = Self { folder, tools, disk, times, log, seen: BTreeMap::new() };
        world.place(given.get("files").unwrap_or(&Json::Null))?;
        world.seen = world.files()?;
        Ok(world)
    }

    /// Takes over the time that a step gives.
    pub fn tick(&self, step: &Json) {
        let mut times = locked(&self.times);
        if let Some(clock) = step.get("clock").and_then(Json::number) {
            times.clock = clock;
        }
        if let Some(now) = step.get("now").and_then(Json::text) {
            times.now = now.to_owned();
        }
    }

    pub fn at(&self, name: &str) -> PathBuf {
        if name.is_empty() { self.folder.clone() } else { self.folder.join(name) }
    }

    /// Puts files there that others wrote.
    pub fn place(&self, files: &Json) -> Result<(), String> {
        for (name, file) in files.object().into_iter().flat_map(Object::iter) {
            let path = self.at(name);
            let data = match (file.get("text"), file.get("hex")) {
                (Some(text), _) => Some(text.text().ok_or("a file's text is none")?.as_bytes().to_vec()),
                (_, Some(hex)) => Some(bytes(hex.text().ok_or("a file's digits are none")?)?),
                _ => None,
            };
            let made = match data {
                None => std::fs::create_dir_all(&path),
                Some(data) => path.parent().map_or(Ok(()), std::fs::create_dir_all).and_then(|()| std::fs::write(&path, data)),
            };
            made.map_err(|error| format!("{name}: {error}"))?;
        }
        Ok(())
    }

    /// Every file, and every empty folder as None.
    fn files(&self) -> Result<BTreeMap<String, Option<Vec<u8>>>, String> {
        let (mut found, mut waiting) = (BTreeMap::new(), vec![self.folder.clone()]);
        let said = |error: io::Error| error.to_string();
        while let Some(folder) = waiting.pop() {
            for path in Disk.list(&folder).map_err(said)? {
                let parts = path.strip_prefix(&self.folder).map_err(|error| error.to_string())?;
                let name = parts.iter().map(|part| part.to_string_lossy()).collect::<Vec<_>>().join("/");
                if name.ends_with(".about.lock") {
                    continue; // held while an about.json is changed; Python had no such file
                }
                if !path.is_dir() {
                    found.insert(name, Some(std::fs::read(&path).map_err(said)?));
                } else if Disk.list(&path).map_err(said)?.is_empty() {
                    found.insert(name, None);
                } else {
                    waiting.push(path);
                }
            }
        }
        Ok(found)
    }

    /// Adds to an answer which files are new or others since the last time, where any are.
    pub fn with_files(&mut self, answer: Object) -> Result<Object, String> {
        let after = self.files()?;
        let before = std::mem::replace(&mut self.seen, after);
        let gone = before.keys().filter(|name| !self.seen.contains_key(*name)).map(|name| (name.as_str(), Json::Null));
        let new = self.seen.iter().filter(|(name, data)| before.get(*name) != Some(data)).map(|(name, data)| (name.as_str(), told(data.as_deref())));
        let changed: BTreeMap<_, _> = gone.chain(new).collect();
        Ok(if changed.is_empty() { answer } else { answer.with("files", changed.into_iter().collect::<Object>()) })
    }

    pub fn lines(&self) -> Vec<Json> {
        std::mem::take(&mut *locked(&self.log))
    }

    /// The value with {folder} for the case's folder.
    pub fn placed(&self, value: Json) -> Json {
        match value {
            Json::Text(text) => {
                let folder = self.folder.to_string_lossy();
                let text = text.replace(&*folder, "{folder}").replace(&folder.replace('\\', r"\\"), "{folder}"); // within an error Python doubles each stroke
                // The book has / between names, whichever system wrote it
                if cfg!(windows) && text.contains("{folder}") { text.replace("\\\\", "/").replace('\\', "/").into() } else { text.into() }
            }
            Json::List(values) => values.into_iter().map(|value| self.placed(value)).collect(),
            Json::Object(fields) => fields.into_iter().map(|(name, value)| (name, self.placed(value))).collect::<Object>().into(),
            other => other,
        }
    }
}

/// A file as the book has it.
fn told(data: Option<&[u8]>) -> Json {
    let Some(data) = data else { return Object::new().with("folder", true).into() };
    if let Some(pixels) = Some(data).filter(|data| data.starts_with(b"\x89PNG")).and_then(decoded) {
        return Object::new().with("picture", told_pixels(&pixels)).into();
    }
    match std::str::from_utf8(data) {
        Ok(text) => Object::new().with("text", text.replace("\r\n", "\n")).into(),
        Err(_) => Object::new().with("hex", hexadecimal(data)).into(),
    }
}

/// An error as the book has it.
pub fn raised(why: &Problem) -> Object {
    let kind = match why {
        Problem::Recording(_) => "RecordingError",
        Problem::Value(_) => "ValueError",
        Problem::Exists(_) => "FileExistsError",
        Problem::File(..) => "OSError",
        Problem::Fault(_) | Problem::Broke(_) => "Fault",
    };
    Object::new().with("raises", kind).with("words", why.to_string())
}

pub fn window(given: &Json) -> Result<GameWindow, String> {
    let ([x, y, width, height], [wide, high]) = (list(given, "screen")?, list(given, "drawing")?) else { return Err("the window has another form".to_owned()) };
    let side = |side: &Json| side.number().ok_or("a side is no number");
    let screen = Rect { x: side(x)?, y: side(y)?, width: side(width)?, height: side(height)? };
    let pixels = |side: &Json| side.whole().and_then(|side| u32::try_from(side).ok()).ok_or("a side is no number of pixels");
    let drawing = Size { width: pixels(wide)?, height: pixels(high)? };
    Ok(GameWindow { id: whole(given, "id")?, owner: "MapleStory".to_owned(), title: "Made-up window".to_owned(), screen, drawing, frame: None })
}

pub fn told_window(window: Option<&GameWindow>) -> Json {
    let Some(GameWindow { id, screen, drawing, .. }) = window else { return Json::Null };
    // The book has these numbers as the file had them, where Rust knows only their value
    let side = |side: f64| if side.fract() == 0.0 { Json::from(side as i64) } else { side.into() };
    let screen: Json = [screen.x, screen.y, screen.width, screen.height].into_iter().map(side).collect();
    Object::new().with("id", *id as i64).with("screen", screen).with("drawing", vec![i64::from(drawing.width), i64::from(drawing.height)]).into()
}

/// The time that a step gives; None for now.
pub fn time_of(step: &Json) -> Result<Option<f64>, String> {
    step.get("time").filter(|time| !time.is_null()).map(|_| number(step, "time")).transpose()
}

/// An optional text of a step.
pub fn or_nothing<'a>(step: &'a Json, name: &str) -> Result<&'a str, String> {
    step.get(name).map_or(Ok(""), |_| text(step, name))
}
