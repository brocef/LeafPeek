//! What the tests of whole commands share: a made game, a folder that goes away, a command under way, the disk with something in its way, and questions to its page.

#![allow(dead_code)]

use std::io::{BufRead, Read, Write};
use std::net::{Ipv4Addr, SocketAddrV4, TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering};
use std::sync::mpsc::{Receiver, channel};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

use commands::around::{Around, Print};
use commands::ports::Own;
use commands::program;
use files::{Disk, Files};
use host::given::Pause;
use host::held::Shelf;
use picture::Pixels;
use server::quiet_server::Ports;
use system::web::{Answer, Web};
use system::{CaptureFailure, Frame, FrameSource, GameWindow, Opener, Permissions, Platform, Rect, Size, StopRequests, System, WindowFinder};
use telling::logs::Moment;

#[cfg(unix)]
use mac_dev::posix::PosixProcesses as OwnProcesses;
#[cfg(windows)]
use windows_dev::processes::WinProcesses as OwnProcesses;

/// A test's own prints never end it.
static ENDS_UNHEARD: AtomicBool = AtomicBool::new(false);

/// A safety net: nothing here takes nearly so long.
pub const PATIENCE: Duration = Duration::from_secs(60);

/// How the system names a port that is taken.
pub const TAKEN: &str = if cfg!(windows) { "Only one usage of each socket address (protocol/network address/port) is normally permitted" } else { "Address already in use" };

/// Its pictures carry the time of the command's own clock.
struct Game(Instant, Size);

impl WindowFinder for Game {
    fn find_game_window(&self) -> std::io::Result<Option<GameWindow>> {
        let drawing = self.1;
        let screen = Rect { x: 0.0, y: 0.0, width: f64::from(drawing.width), height: f64::from(drawing.height) };
        Ok(Some(GameWindow { id: 7, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing, frame: None }))
    }

    fn refresh(&self, window: &GameWindow) -> std::io::Result<Option<GameWindow>> {
        Ok(Some(window.clone()))
    }
}

impl FrameSource for Game {
    fn grab(&self, window: &GameWindow, _: Duration) -> Result<Frame, CaptureFailure> {
        Ok(Frame::new(Pixels::by_rows(self.1.height as usize, self.1.width as usize, |_, row| row.fill([128; 3])), self.0.elapsed().as_secs_f64(), window.clone()).unwrap())
    }
}

pub struct Allowed;

impl Permissions for Allowed {
    fn missing(&self) -> Option<String> {
        None
    }
}

/// Gives a free port, whichever is asked for: the usual one may be the player's own LeafPeek's.
struct Free;

impl Ports for Free {
    fn listen(&self, address: SocketAddrV4) -> std::io::Result<TcpListener> {
        TcpListener::bind((*address.ip(), 0))
    }

    fn can_be_shared(&self) -> bool {
        false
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

/// Turns this plugin off in the settings of a LeafPeek with this folder, before it starts.
pub fn turned_off(folder: &Path, plugin: &str) {
    let settings = folder.join("settings/plugins");
    std::fs::create_dir_all(&settings).unwrap();
    std::fs::write(settings.join(format!("{plugin}.yaml")), "started: false\n").unwrap();
}

pub struct Folder(pub PathBuf);

impl Folder {
    /// An empty one. Windows gives a program's number to another program later, so one of this name can still lie there from a test that was stopped: then the next name is taken.
    pub fn new() -> Self {
        static NUMBER: AtomicU32 = AtomicU32::new(0);
        let all = std::env::temp_dir().canonicalize().unwrap();
        loop {
            let path = all.join(format!("leafpeek-run-{}-{}", std::process::id(), NUMBER.fetch_add(1, Ordering::Relaxed)));
            match std::fs::create_dir(&path) {
                Ok(()) => return Self(path),
                Err(error) => assert_eq!(error.kind(), std::io::ErrorKind::AlreadyExists, "{}: {error}", path.display()),
            }
        }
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
    pub ended: Ending,
}

/// The folder of the first Node on this computer's PATH that is new enough.
pub fn node() -> Option<PathBuf> {
    let name = if cfg!(windows) { "node.exe" } else { "node" };
    let is_new = |folder: &PathBuf| {
        let said = Command::new(folder.join(name)).arg("--version").output().ok()?;
        String::from_utf8(said.stdout).ok()?.trim().strip_prefix('v')?.split('.').next()?.parse::<u32>().ok().filter(|major| *major >= 24)
    };
    let found = std::env::split_paths(&std::env::var_os("PATH")?).filter(|folder| folder.join(name).is_file()).find(|folder| is_new(folder).is_some());
    if found.is_none() {
        // Written past the test program, which shows what is printed only of a test that fails. `cargo dev test` looks for these words
        let line = format!("LOOKED AT NOTHING: {}, since no folder of PATH has Node 24\n", std::thread::current().name().unwrap_or("a test"));
        std::io::stderr().write_all(line.as_bytes()).unwrap();
    }
    found
}

/// The words of a run in which this is the only folder with programs. Windows' own part of the environment goes along, without which Node does not start.
pub fn with_node(node: &Path) -> Vec<String> {
    let system = std::env::var("SystemRoot").map(|folder| format!("SystemRoot={folder}"));
    let name = if cfg!(windows) { "Path" } else { "PATH" };
    system.into_iter().chain([format!("{name}={}", node.display()), "run".to_owned(), "--port".to_owned(), "0".to_owned()]).collect()
}

/// What the console was told as errors, without the lines that a test always gets whose words name no `PATH`: Party Quester and the Progression Tracker are files for Node, and no Node is found then. The Debugger is one too, and is off at first, so it says nothing.
pub fn complaints(errors: &Mutex<String>) -> String {
    let without = |name: &str| format!("the plugin {name} is off: it needs Node 24, and no folder of PATH has a Node. Install it and start LeafPeek again\n");
    errors.lock().unwrap().replace(&without("party_quester"), "").replace(&without("progression_tracker"), "")
}

/// How a test makes a canvas.
pub type MakesCanvas = fn() -> Result<Box<dyn system::Canvas>, String>;

/// Runs the command of these words. Those before it that name a variable, such as `LEAFPEEK_DEVELOPMENT=1`, are its environment.
pub fn run(folder: &Path, words: &[&str]) -> Run {
    run_on(folder, words, Given::default())
}

/// What a test makes otherwise than most.
pub struct Given {
    pub input: Box<dyn BufRead + Send>,
    pub overlay: MakesCanvas,
    pub files: Arc<dyn Files>,
    /// Files that are refused are held by another program, as on Windows, and not forbidden to the player.
    pub held: bool,
    pub stops: Arc<dyn StopRequests>,
    pub opener: Option<Arc<dyn Opener>>,
    /// Instead of waiting: the pause between two steps, which ends when the command is asked to stop, and that between two tries at a file, which does not.
    pub pause: Option<Pause>,
    pub sleep: Option<Pause>,
    /// The time of day, in seconds since 1970. It stands still.
    pub now: f64,
    pub hear_breaks: fn(types::broke::Say),
    pub program: PathBuf,
    /// The computer that the command takes this one for, and whether it allows pictures of the screen. No test asks the real system.
    pub system: System,
    pub permissions: Arc<dyn Permissions>,
    /// How large the made game draws.
    pub game: Size,
    /// Alone in its console window, as after a double click on Windows. It then takes any free port in place of its usual one.
    pub alone: bool,
}

impl Default for Given {
    fn default() -> Self {
        Self {
            input: Box::new(std::io::empty()),
            overlay: || Err("no window opens in a test".to_owned()),
            files: Arc::new(Disk),
            held: false,
            stops: Arc::new(Nobody),
            opener: None,
            pause: None,
            sleep: None,
            now: 1_800_000_000.0,
            hear_breaks: |_| (),
            program: option_env!("CARGO_BIN_EXE_leafpeek").unwrap_or("leafpeek").into(), // it is only there in this package's own tests
            system: System::HERE,
            permissions: Arc::new(Allowed),
            game: Size { width: 64, height: 48 },
            alone: false,
        }
    }
}

pub fn run_on(folder: &Path, words: &[&str], given: Given) -> Run {
    let Given { input, overlay, files, held, stops, opener, pause, sleep, now: seconds, hear_breaks, program, system, permissions, game, alone } = given;
    let input = Mutex::new(Some(input));
    let (send, lines) = channel();
    let (errors, asked) = (Arc::new(Mutex::new(String::new())), &*Box::leak(Box::new(AtomicBool::new(false))));
    let (says, folder, begun) = (errors.clone(), folder.to_owned(), Instant::now());
    let variables = words.iter().map_while(|word| word.split_once('='));
    let environment: Vec<_> = variables.map(|(name, value)| (name.into(), value.into())).collect();
    let words: Vec<String> = words.iter().skip(environment.len()).map(|word| (*word).to_owned()).collect();
    let waits = |seconds| std::thread::sleep(Duration::from_secs_f64(seconds));
    let pause = pause.unwrap_or_else(|| {
        Arc::new(move |seconds| {
            if !asked.load(Ordering::SeqCst) {
                waits(seconds);
            }
        })
    });
    let sleep = sleep.unwrap_or_else(|| Arc::new(waits));
    let ended = std::thread::spawn(move || {
        let now = move || Moment { seconds, offset: 60 };
        let around = Around {
            out: Print(Arc::new(move |text| _ = send.send(text.to_owned()))),
            errors: Print(Arc::new(move |text| says.lock().unwrap().push_str(text))),
            home: folder.clone(),
            leafpeek: folder,
            shelf: Shelf { may_not_read: Arc::new(move |_, _| !held), ..Shelf::plain(files, Arc::new(move || now().in_a_name())) },
            clock: Arc::new(move || begun.elapsed().as_secs_f64()),
            ends_unheard: &ENDS_UNHEARD,
            hear_breaks,
            pause,
            sleep,
            now: Arc::new(now),
            ahead: Arc::new(|_| Some(3600)),
            input: Box::new(move || input.lock().unwrap().take().unwrap()),
            messages: Box::new(|| Box::new(std::io::sink())),
            system,
            platform: Box::new(move || Ok(Platform { windows: Arc::new(Game(begun, game)), frames: Arc::new(Game(begun, game)), permissions: permissions.clone(), overlay })),
            details: "a test".to_owned(),
            processes: Arc::new(OwnProcesses),
            opener,
            ports: if alone { Arc::new(Free) } else { Arc::new(Own) },
            web: Arc::new(Nobody),
            program,
            environment,
            stops,
            alone,
            asked,
        };
        program::main(&words, 80, &around)
    });
    Run { lines, errors, asked, ended: Ending(ended) }
}

/// A port that nobody has now. Another program can take it meanwhile, so it is only for a program that cannot tell its port, in a test that is run alone.
pub fn free_port() -> u16 {
    TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap().local_addr().unwrap().port()
}

pub fn is_served(port: u16) -> bool {
    TcpStream::connect((Ipv4Addr::LOCALHOST, port)).is_ok()
}

/// The first line and the body of the answer, once the whole of it is there. A failure names the line of the test that asked.
#[track_caller]
pub fn asked(port: u16, request: &str, body: &str) -> (String, String) {
    let (head, body) = sent(port, request, "Content-Type: application/json\r\n", body.as_bytes());
    (head.lines().next().unwrap().to_owned(), String::from_utf8(body).unwrap())
}

/// The head and the body of the answer to a request with these headers besides.
#[track_caller]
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

/// Hands each of these on to the real disk.
macro_rules! as_the_disk {
    ($(fn $name:ident($($argument:ident: $kind:ty),*) -> $gives:ty;)*) => {
        $(fn $name(&self, $($argument: $kind),*) -> $gives {
            files::Disk.$name($($argument),*)
        })*
    };
}
#[allow(unused_imports)] // not every test has a disk of its own
pub(crate) use as_the_disk;

/// A disk on which one file, the core's settings if no other is named, is held by another program while `held` is set.
#[derive(Debug)]
pub struct HeldSettings {
    pub held: AtomicBool,
    pub file: &'static str,
}

impl Default for HeldSettings {
    fn default() -> Self {
        Self { held: AtomicBool::new(false), file: "settings/core.yaml" }
    }
}

impl HeldSettings {
    fn free(&self, path: &Path) -> std::io::Result<()> {
        let refused = self.held.load(Ordering::SeqCst) && path.ends_with(self.file);
        if refused { Err(std::io::ErrorKind::PermissionDenied.into()) } else { Ok(()) }
    }
}

impl Files for HeldSettings {
    fn read(&self, path: &Path) -> std::io::Result<Vec<u8>> {
        self.free(path)?;
        Disk.read(path)
    }

    fn replace(&self, from: &Path, to: &Path) -> std::io::Result<()> {
        self.free(to)?;
        Disk.replace(from, to)
    }

    as_the_disk! {
        fn write(path: &Path, data: &[u8]) -> std::io::Result<()>;
        fn write_new_private(path: &Path, data: &[u8]) -> std::io::Result<()>;
        fn append(path: &Path, data: &[u8]) -> std::io::Result<()>;
        fn open(path: &Path, anew: bool) -> std::io::Result<Box<dyn files::Open>>;
        fn append_line(path: &Path, line: &[u8]) -> std::io::Result<()>;
        fn move_new(from: &Path, to: &Path) -> std::io::Result<()>;
        fn remove(path: &Path) -> std::io::Result<()>;
        fn make_folders(path: &Path) -> std::io::Result<()>;
        fn make_folder(path: &Path) -> std::io::Result<()>;
        fn remove_folder(path: &Path) -> std::io::Result<()>;
        fn remove_all(path: &Path) -> std::io::Result<()>;
        fn list(path: &Path) -> std::io::Result<Vec<PathBuf>>;
        fn sync(path: &Path) -> std::io::Result<()>;
        fn hold(path: &Path, new: bool) -> std::io::Result<files::Hold>;
        fn about(path: &Path) -> std::io::Result<files::About>;
    }
}

/// The thread that a command runs on.
pub struct Ending(JoinHandle<i32>);

impl Ending {
    /// The command's exit code. One that does not end makes the test fail, and not wait for ever.
    pub fn join(self) -> std::thread::Result<i32> {
        when("the command does not end", || self.0.is_finished().then_some(()));
        self.0.join()
    }
}

/// What the condition gives, as soon as it gives something.
pub fn when<T>(what: &str, mut found: impl FnMut() -> Option<T>) -> T {
    let begun = Instant::now();
    loop {
        if let Some(found) = found() {
            return found;
        }
        assert!(begun.elapsed() < PATIENCE, "{what}");
        std::thread::yield_now();
    }
}
