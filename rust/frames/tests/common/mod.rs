//! What the tests of this package share: files in memory that can refuse, tools with a clock and a log that a test sees, and pictures.
#![allow(dead_code)] // each test program uses its part of it

use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::time::Duration;

use engine::inputs::{FrameInput, Stopped};
use engine::log::{Level, Log};
use engine::{Look, Observation, Picture};
use files::{About, Files, Hold, Kind, Memory, Open};
use leafpeek_frames::{Local, Problem, Program, Tools};
use picture::Pixels;
use system::{GameWindow, Rect, Size};

pub fn locked<T>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

type Hook<F> = Box<dyn Fn(&F, &str, &Path) -> io::Result<()> + Send + Sync>;

/// Files, in memory unless a test names others. Before each change a test's own function is asked, which can refuse it, or change something meanwhile as
/// another program would. A copy is of the same files.
#[derive(Clone)]
pub struct Watched<F = Memory> {
    pub files: F,
    hook: Arc<Mutex<Option<Arc<Hook<F>>>>>,
    pub done: Arc<Mutex<Vec<String>>>,
}

impl<F> std::fmt::Debug for Watched<F> {
    fn fmt(&self, to: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        to.write_str("Watched")
    }
}

impl<F: Files> Watched<F> {
    pub fn of(files: F) -> Self {
        Self { files, hook: Arc::default(), done: Arc::default() }
    }

    pub fn when(&self, hook: impl Fn(&F, &str, &Path) -> io::Result<()> + Send + Sync + 'static) {
        *locked(&self.hook) = Some(Arc::new(Box::new(hook)));
    }

    fn ask(&self, what: &str, path: &Path) -> io::Result<()> {
        locked(&self.done).push(format!("{what} {}", path.file_name().unwrap_or_default().to_string_lossy()));
        let hook = locked(&self.hook).clone();
        hook.map_or(Ok(()), |hook| hook(&self.files, what, path))
    }
}

/// An open file, about which the test's function is asked too: "add" and "sync".
#[derive(Debug)]
struct Opened<F> {
    file: Box<dyn Open>,
    path: PathBuf,
    files: Watched<F>,
}

impl<F: Files> Open for Opened<F> {
    fn size(&self) -> u64 {
        self.file.size()
    }
    fn add(&mut self, data: &[u8]) -> io::Result<()> {
        self.files.ask("add", &self.path)?;
        self.file.add(data)
    }
    fn sync(&mut self) -> io::Result<()> {
        self.files.ask("sync", &self.path)?;
        self.file.sync()
    }
}

impl<F: Files + Clone + 'static> Files for Watched<F> {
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
    fn sync_folder(&self, path: &Path) -> io::Result<()> {
        self.ask("sync", path)?;
        self.files.sync_folder(path)
    }
    fn hold(&self, path: &Path, new: bool) -> io::Result<Hold> {
        let held = self.files.hold(path, new)?;
        self.ask("held", path)?; // afterwards, since another program can only then be in the way
        Ok(held)
    }
    /// Asks the test's function too ("about"), without a line in `done`: a look changes nothing, but a disk that stands still holds it up.
    fn about(&self, path: &Path) -> io::Result<About> {
        let hook = locked(&self.hook).clone();
        hook.map_or(Ok(()), |hook| hook(&self.files, "about", path))?;
        self.files.about(path)
    }
    fn itself(&self, path: &Path) -> io::Result<Kind> {
        self.files.itself(path)
    }
    fn names(&self, path: &Path) -> io::Result<u64> {
        self.files.names(path)
    }
    fn resolved(&self, path: &Path) -> PathBuf {
        self.files.resolved(path)
    }
    fn link(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.ask("link", to)?;
        self.files.link(from, to)
    }
    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn Open>> {
        self.ask("open", path)?;
        Ok(Box::new(Opened { file: self.files.open(path, anew)?, path: path.to_path_buf(), files: self.clone() }))
    }
}

/// Holds a thread until the test lets it go on.
#[derive(Default)]
pub struct Gate(Mutex<(bool, bool)>, Condvar);

impl Gate {
    pub fn come(&self) {
        let mut state = locked(&self.0);
        state.0 = true;
        self.1.notify_all();
        self.wait(state, "nobody opened the gate", |state| state.1);
    }

    pub fn wait_for_it(&self) {
        self.wait(locked(&self.0), "nobody came to the gate", |state| state.0);
    }

    pub fn open(&self) {
        locked(&self.0).1 = true;
        self.1.notify_all();
    }

    /// The minute is no pause: without it a test with a fault would never end.
    fn wait(&self, state: MutexGuard<'_, (bool, bool)>, why: &str, done: fn(&(bool, bool)) -> bool) {
        let waited = self.1.wait_timeout_while(state, Duration::from_secs(60), |state| !done(state));
        let (state, late) = waited.unwrap_or_else(PoisonError::into_inner);
        drop(state);
        assert!(!late.timed_out(), "{why}");
    }
}

pub struct World {
    pub files: Arc<Watched>,
    pub tools: Tools,
    pub lines: Arc<Mutex<Vec<String>>>,
}

impl World {
    pub fn new() -> Self {
        let (files, lines) = (Arc::new(Watched::of(Memory::new(|| 0.0))), Arc::new(Mutex::new(Vec::new())));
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
