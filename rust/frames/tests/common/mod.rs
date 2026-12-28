//! What the tests of this package share: files in memory that can refuse, tools with a clock and a log that a test sees, and pictures.
#![allow(dead_code)] // each test program uses its part of it

use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use engine::inputs::{FrameInput, Stopped};
use engine::log::{Level, Log};
use engine::{Look, Observation, Picture};
use files::{About, Files, Kind, Memory};
use leafpeek_frames::{Local, Problem, Program, Tools};
use picture::Pixels;
use system::{GameWindow, Rect, Size};

pub fn locked<T>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

type Hook = Box<dyn Fn(&Memory, &str, &Path) -> io::Result<()> + Send + Sync>;

/// Files in memory. Before each change a test's own function is asked, which can refuse it, or change something meanwhile as another program would.
pub struct Watched {
    pub files: Memory,
    hook: Mutex<Option<Arc<Hook>>>,
    pub done: Mutex<Vec<String>>,
}

impl std::fmt::Debug for Watched {
    fn fmt(&self, to: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        to.write_str("Watched")
    }
}

impl Watched {
    fn new() -> Self {
        Self { files: Memory::new(|| 0.0), hook: Mutex::default(), done: Mutex::default() }
    }

    pub fn when(&self, hook: impl Fn(&Memory, &str, &Path) -> io::Result<()> + Send + Sync + 'static) {
        *locked(&self.hook) = Some(Arc::new(Box::new(hook)));
    }

    fn ask(&self, what: &str, path: &Path) -> io::Result<()> {
        locked(&self.done).push(format!("{what} {}", path.file_name().unwrap_or_default().to_string_lossy()));
        let hook = locked(&self.hook).clone();
        hook.map_or(Ok(()), |hook| hook(&self.files, what, path))
    }
}

impl Files for Watched {
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        self.files.read(path)
    }
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.ask("write", path)?;
        self.files.write(path, data)
    }
    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.ask("write", path)?;
        self.files.write_new_private(path, data)
    }
    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.ask("append", path)?;
        self.files.append(path, data)
    }
    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn files::Open>> {
        self.ask("append", path)?;
        self.files.open(path, anew)
    }
    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()> {
        self.ask("append", path)?;
        self.files.append_line(path, line)
    }
    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.ask("rename", from)?;
        self.files.replace(from, to)
    }
    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.ask("rename", from)?;
        self.files.move_new(from, to)
    }
    fn remove(&self, path: &Path) -> io::Result<()> {
        self.ask("remove", path)?;
        self.files.remove(path)
    }
    fn make_folders(&self, path: &Path) -> io::Result<()> {
        self.ask("make", path)?;
        self.files.make_folders(path)
    }
    fn make_folder(&self, path: &Path) -> io::Result<()> {
        self.ask("make", path)?;
        self.files.make_folder(path)
    }
    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        self.ask("remove", path)?;
        self.files.remove_folder(path)
    }
    fn remove_all(&self, path: &Path) -> io::Result<()> {
        self.ask("remove", path)?;
        self.files.remove_all(path)
    }
    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        self.files.list(path)
    }
    fn sync(&self, path: &Path) -> io::Result<()> {
        self.ask("sync", path)?;
        self.files.sync(path)
    }
    fn about(&self, path: &Path) -> io::Result<About> {
        self.files.about(path)
    }
    fn itself(&self, path: &Path) -> io::Result<Kind> {
        self.files.itself(path)
    }
}

pub struct World {
    pub files: Arc<Watched>,
    pub tools: Tools,
    pub lines: Arc<Mutex<Vec<String>>>,
}

impl World {
    pub fn new() -> Self {
        let (files, lines) = (Arc::new(Watched::new()), Arc::new(Mutex::new(Vec::new())));
        let log = lines.clone();
        let write = move |level: Level, line: &str| locked(&log).push(format!("{level:?}: {line}"));
        let local = || Local { written: "2026-12-01T20:15:30+09:00".to_owned(), stamp: "20261201-201530".to_owned(), microsecond: 250 };
        let program = Program { version: "0.4.0".to_owned(), platform: "mac".to_owned(), os: "a test".to_owned() };
        let tools = Tools { files: files.clone(), log: Log::to(write), clock: Arc::new(|| 5.0), local: Arc::new(local), program: Arc::new(program) };
        Self { files, tools, lines }
    }

    /// The names in a folder.
    pub fn names(&self, folder: &str) -> Vec<String> {
        let found = self.files.list(Path::new(folder)).unwrap_or_default();
        found.iter().map(|path| path.file_name().unwrap_or_default().to_string_lossy().into_owned()).collect()
    }

    pub fn put(&self, path: &str, text: &str) -> io::Result<()> {
        let path = Path::new(path);
        self.files.files.make_folders(path.parent().unwrap_or(path))?;
        self.files.files.write(path, text.as_bytes())
    }

    pub fn said(&self) -> Vec<String> {
        std::mem::take(&mut *locked(&self.lines))
    }
}

pub fn window() -> GameWindow {
    let screen = Rect { x: 10.0, y: 20.0, width: 4.0, height: 3.0 };
    GameWindow { id: 7, owner: String::new(), title: String::new(), screen, drawing: Size { width: 4, height: 3 }, frame: None }
}

pub fn pixels(value: u8) -> Pixels {
    Pixels::new(3, 4, vec![[value, 1, 2]; 12]).unwrap_or_default()
}

pub fn seen(time: f64) -> Observation {
    let look = Look::Picture(Picture { window: window(), pixels: Arc::new(pixels(time as u8)), again: false, parts: None, surface: None });
    Observation { time, look }
}

/// An input with a picture each second.
#[derive(Default)]
pub struct Seconds(Mutex<f64>);

impl FrameInput for Seconds {
    fn now(&self) -> f64 {
        *locked(&self.0)
    }

    fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
        let mut time = locked(&self.0);
        *time += 1.0;
        Ok(Some(seen(*time)))
    }
}

pub fn words(why: Problem) -> String {
    why.to_string()
}
