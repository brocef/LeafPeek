//! What the tests of whole commands share: a made game, a folder that goes away, a command under way, and questions to its page.

#![allow(dead_code)]

use std::io::{BufRead, Read, Write};
use std::net::{Ipv4Addr, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering};
use std::sync::mpsc::{Receiver, channel};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

use commands::around::{Around, Print};
use commands::ports::Own;
use commands::program;
use files::{Disk, Files};
use host::held::Shelf;
use picture::Pixels;
use system::web::{Answer, Web};
use system::{CaptureFailure, Frame, FrameSource, GameWindow, Permissions, Platform, Rect, Size, StopRequests, System, WindowFinder};
use telling::logs::Moment;

#[cfg(windows)]
use leafpeek_windows::processes::WinProcesses as OwnProcesses;
#[cfg(unix)]
use mac::posix::PosixProcesses as OwnProcesses;

/// A safety net: nothing here takes nearly so long.
pub const PATIENCE: Duration = Duration::from_secs(60);

/// How the system names a port that is taken.
pub const TAKEN: &str = if cfg!(windows) { "Only one usage of each socket address (protocol/network address/port) is normally permitted" } else { "Address already in use" };

/// Its pictures carry the time of the command's own clock.
struct Game(Instant);

impl WindowFinder for Game {
    fn find_game_window(&self) -> std::io::Result<Option<GameWindow>> {
        let (screen, drawing) = (Rect { x: 0.0, y: 0.0, width: 64.0, height: 48.0 }, Size { width: 64, height: 48 });
        Ok(Some(GameWindow { id: 7, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing, frame: None }))
    }

    fn refresh(&self, window: &GameWindow) -> std::io::Result<Option<GameWindow>> {
        Ok(Some(window.clone()))
    }
}

impl FrameSource for Game {
    fn grab(&self, window: &GameWindow, _: Duration) -> Result<Frame, CaptureFailure> {
        Ok(Frame::new(Pixels::by_rows(48, 64, |_, row| row.fill([128; 3])), self.0.elapsed().as_secs_f64(), window.clone()).unwrap())
    }
}

impl Permissions for Game {
    fn missing(&self) -> Option<String> {
        None
    }
}

/// Asks no site, and hears nobody who wants to stop the command.
pub struct Nobody;

impl Web for Nobody {
    fn get(&self, _: &str) -> Result<Answer, String> {
        Err("no web site is asked in a test".to_owned())
    }
}

impl StopRequests for Nobody {
    fn handle(&self, _: &'static AtomicBool) -> std::io::Result<()> {
        Ok(())
    }

    fn ignore(&self) -> std::io::Result<()> {
        Ok(())
    }
}

pub struct Folder(pub PathBuf);

impl Folder {
    pub fn new() -> Self {
        static NUMBER: AtomicU32 = AtomicU32::new(0);
        let name = format!("leafpeek-run-{}-{}", std::process::id(), NUMBER.fetch_add(1, Ordering::Relaxed));
        let path = std::env::temp_dir().canonicalize().unwrap().join(name);
        std::fs::create_dir_all(&path).unwrap();
        Self(path)
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.0);
    }
}

pub struct Run {
    pub lines: Receiver<String>,
    pub errors: Arc<Mutex<String>>,
    pub asked: &'static AtomicBool,
    pub ended: JoinHandle<i32>,
}

/// How a test makes a canvas.
pub type MakesCanvas = fn() -> Result<Box<dyn system::Canvas>, String>;

/// Runs the command of these words. Those before it that name a variable, such as `LEAFPEEK_DEVELOPMENT=1`, are its environment.
pub fn run(folder: &Path, words: &[&str]) -> Run {
    run_with(folder, words, Box::new(std::io::empty()), || Err("no window opens in a test".to_owned()))
}

pub fn run_with(folder: &Path, words: &[&str], input: Box<dyn BufRead + Send>, overlay: MakesCanvas) -> Run {
    run_on(folder, words, input, overlay, Arc::new(Disk), Arc::new(Nobody))
}

pub fn run_on(folder: &Path, words: &[&str], input: Box<dyn BufRead + Send>, overlay: MakesCanvas, files: Arc<dyn Files>, stops: Arc<dyn StopRequests>) -> Run {
    let input = Mutex::new(Some(input));
    let (send, lines) = channel();
    let (errors, asked) = (Arc::new(Mutex::new(String::new())), &*Box::leak(Box::new(AtomicBool::new(false))));
    let (says, folder, begun) = (errors.clone(), folder.to_owned(), Instant::now());
    let variables = words.iter().map_while(|word| word.split_once('='));
    let environment: Vec<_> = variables.map(|(name, value)| (name.into(), value.into())).collect();
    let words: Vec<String> = words.iter().skip(environment.len()).map(|word| (*word).to_owned()).collect();
    let ended = std::thread::spawn(move || {
        let now = || Moment { seconds: 1_800_000_000.0, offset: 60 };
        let around = Around {
            out: Print(Arc::new(move |text| _ = send.send(text.to_owned()))),
            errors: Print(Arc::new(move |text| says.lock().unwrap().push_str(text))),
            home: folder.clone(),
            leafpeek: folder,
            shelf: Shelf::plain(files, Arc::new(move || now().stamp())),
            clock: Arc::new(move || begun.elapsed().as_secs_f64()),
            pause: Arc::new(|seconds| std::thread::sleep(Duration::from_secs_f64(seconds))),
            now: Arc::new(now),
            ahead: Arc::new(|_| Some(3600)),
            input: Box::new(move || input.lock().unwrap().take().unwrap()),
            messages: Box::new(|| Box::new(std::io::sink())),
            system: System::HERE,
            platform: Box::new(move || Ok(Platform { windows: Arc::new(Game(begun)), frames: Arc::new(Game(begun)), permissions: Arc::new(Game(begun)), overlay })),
            details: "a test".to_owned(),
            processes: Arc::new(OwnProcesses),
            opener: None,
            ports: Arc::new(Own),
            web: Arc::new(Nobody),
            program: env!("CARGO_BIN_EXE_leafpeek").into(),
            environment,
            stops,
            asked,
        };
        program::main(&words, 80, &around)
    });
    Run { lines, errors, asked, ended }
}

/// The first line and the body of the answer, once the whole of it is there.
pub fn asked(port: u16, request: &str, body: &str) -> (String, String) {
    let (head, body) = sent(port, request, "Content-Type: application/json\r\n", body.as_bytes());
    (head.lines().next().unwrap().to_owned(), String::from_utf8(body).unwrap())
}

/// The head and the body of the answer to a request with these headers besides.
pub fn sent(port: u16, request: &str, headers: &str, body: &[u8]) -> (String, Vec<u8>) {
    let mut to = TcpStream::connect((Ipv4Addr::LOCALHOST, port)).unwrap();
    to.set_read_timeout(Some(PATIENCE)).unwrap();
    let length = body.len();
    write!(to, "{request} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nOrigin: http://127.0.0.1:{port}\r\n{headers}Content-Length: {length}\r\n\r\n").unwrap();
    to.write_all(body).unwrap();
    let mut answer = Vec::new();
    to.read_to_end(&mut answer).unwrap();
    let end = answer.windows(4).position(|four| four == b"\r\n\r\n").unwrap();
    (String::from_utf8(answer[..end].to_vec()).unwrap(), answer[end + 4..].to_vec())
}
