//! What the tests of the overlay's program share: a made-up computer with a canvas that only notes, a folder that goes away, and a page of the test's own. No window
//! opens, nothing is drawn, and nothing is handed to the system to be opened.

#![allow(dead_code)]

pub mod page;

use std::net::{Ipv4Addr, SocketAddr, SocketAddrV4, TcpListener};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering};
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender, channel};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

use files::{Disk, Files};
use link::port::Ports;
use look::Face;
use overlay_program::opens::OpenAddress;
use overlay_program::start::{self, Around, Print};
use system::{Action, Button, Canvas, Cover, Event, GameWindow, Rect, Shape, Size, StopRequests, WindowFinder};
use telling::logs::Moment;

/// A safety net: nothing here takes nearly so long.
pub const PATIENCE: Duration = Duration::from_secs(60);

pub struct Folder(pub PathBuf);

impl Folder {
    pub fn new() -> Self {
        static NUMBER: AtomicU32 = AtomicU32::new(0);
        let name = format!("leafpeek-overlay-{}-{}", std::process::id(), NUMBER.fetch_add(1, Ordering::Relaxed));
        let path = std::env::temp_dir().canonicalize().unwrap().join(name);
        std::fs::create_dir_all(&path).unwrap();
        Self(path)
    }

    pub fn text(&self, name: &str) -> String {
        std::fs::read_to_string(self.0.join(name)).unwrap_or_else(|error| panic!("{name}: {error}"))
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.0);
    }
}

/// What the canvas shows, and what is to be done on it next.
#[derive(Default)]
struct Shown {
    shapes: Vec<Shape>,
    /// How much of the game the canvas may cover with them.
    cover: Cover,
    press: Option<String>,
    act: Option<Action>,
}

type Finds = fn(&str) -> bool;

/// The made-up screen of one run.
#[derive(Default)]
pub struct Screen {
    shown: Mutex<Shown>,
    changed: Condvar,
    /// The canvas breaks at a text that this finds.
    pub breaks: Mutex<Option<Finds>>,
}

fn held<T: ?Sized>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

/// The shapes, those within a window of the overlay's own too.
pub fn flat(shapes: &[Shape]) -> Vec<&Shape> {
    shapes.iter().flat_map(|shape| if let Shape::Dialog(dialog) = shape { flat(&dialog.contents) } else { vec![shape] }).collect()
}

pub fn buttons<'a>(shapes: &'a [Shape], text: &str) -> Vec<&'a Button> {
    flat(shapes).into_iter().filter_map(|shape| if let Shape::Button(button) = shape { (button.text == text).then_some(button) } else { None }).collect()
}

/// All texts and buttons.
pub fn words(shapes: &[Shape]) -> String {
    let word = |shape: &Shape| match shape {
        Shape::Text(text) => Some(text.text.clone()),
        Shape::Button(button) => Some(button.text.clone()),
        _ => None,
    };
    flat(shapes).into_iter().filter_map(word).collect::<Vec<_>>().join(" ")
}

impl Screen {
    /// Waits until what is shown fits, and gives it.
    #[track_caller]
    pub fn until(&self, what: &str, fits: impl Fn(&[Shape]) -> bool) -> Vec<Shape> {
        let (shown, late) = self.changed.wait_timeout_while(held(&self.shown), PATIENCE, |shown| !fits(&shown.shapes)).unwrap();
        let shapes = shown.shapes.clone();
        drop(shown);
        assert!(!late.timed_out(), "{what}: {}", words(&shapes));
        shapes
    }

    #[track_caller]
    pub fn sees(&self, part: &str) -> Vec<Shape> {
        self.until(&format!("{part:?} is not drawn"), |shapes| words(shapes).contains(part))
    }

    /// The same, and how much of the game the canvas may cover with what it then shows.
    #[track_caller]
    pub fn sees_covering(&self, part: &str) -> Cover {
        let (shown, late) = self.changed.wait_timeout_while(held(&self.shown), PATIENCE, |shown| !words(&shown.shapes).contains(part)).unwrap();
        let (words, cover) = (words(&shown.shapes), shown.cover);
        drop(shown);
        assert!(!late.timed_out(), "{part:?} is not drawn: {words}");
        cover
    }

    /// Presses the first button with this text, as soon as there is one.
    #[track_caller]
    pub fn press(&self, text: &str) {
        held(&self.shown).press = Some(text.to_owned());
        self.changed.notify_all();
        self.done(&format!("{text:?} cannot be pressed"));
    }

    #[track_caller]
    pub fn act(&self, action: Action) {
        held(&self.shown).act = Some(action);
        self.changed.notify_all();
        self.done("the overlay does not take what is pressed");
    }

    #[track_caller]
    fn done(&self, what: &str) {
        let (shown, late) = self.changed.wait_timeout_while(held(&self.shown), PATIENCE, |shown| shown.press.is_some() || shown.act.is_some()).unwrap();
        let words = words(&shown.shapes);
        drop(shown);
        assert!(!late.timed_out(), "{what}: {words}");
    }

    /// Waits a moment until it shows other words than these. None when it does not.
    pub fn other_than(&self, last: &str) -> Option<String> {
        let (now, _) = self.changed.wait_timeout_while(held(&self.shown), Duration::from_millis(200), |shown| words(&shown.shapes) == last).unwrap();
        Some(words(&now.shapes)).filter(|now| now != last)
    }
}

/// Notes what would be drawn.
struct Noted(Arc<Screen>, Cover);

impl Canvas for Noted {
    fn cover(&mut self, cover: Cover) {
        self.1 = cover;
    }

    fn show(&mut self, _: &GameWindow, shapes: &[Shape]) {
        let mut shown = held(&self.0.shown);
        (shown.shapes, shown.cover) = (shapes.to_vec(), self.1);
        drop(shown);
        self.0.changed.notify_all();
    }

    fn hide(&mut self) {}

    fn wait(&mut self, _: Duration, act: &mut dyn FnMut(Event)) {
        let mut now = held(&self.0.shown);
        let pressed = now.press.as_ref().and_then(|text| Some(buttons(&now.shapes, text).first()?.action.clone()));
        let Some(action) = now.act.take().or(pressed) else {
            _ = self.0.changed.wait_timeout(now, Duration::from_millis(5)).unwrap();
            return;
        };
        now.press = None;
        drop(now);
        act(Event::Pressed(action));
        self.0.changed.notify_all();
    }

    fn close(&mut self) {}

    fn measure(&mut self, text: &str, size: f64, _: Face, _: u16, _: f64) -> f64 {
        let breaks = *held(&self.0.breaks);
        assert!(!breaks.is_some_and(|breaks| breaks(text)), "{text} cannot be measured");
        text.chars().count() as f64 * size * 0.6
    }

    fn pointer(&self) -> Option<(f64, f64)> {
        None
    }
}

/// The game's window in full screen, of 1366 x 768.
pub struct Game;

impl WindowFinder for Game {
    fn find_game_window(&self) -> std::io::Result<Option<GameWindow>> {
        let screen = Rect { x: 0.0, y: 0.0, width: 1366.0, height: 768.0 };
        Ok(Some(GameWindow { id: 7, owner: "wine".to_owned(), title: String::new(), screen, drawing: Size { width: 1366, height: 768 }, frame: None }))
    }

    fn refresh(&self, window: &GameWindow) -> std::io::Result<Option<GameWindow>> {
        Ok(Some(window.clone()))
    }
}

/// Tells at which address a port is asked for, and takes it at this computer's own in any case: a Mac may ask its user about a program that listens on all.
struct Tells(Mutex<Sender<SocketAddrV4>>);

impl Ports for Tells {
    fn listen(&self, address: SocketAddrV4) -> std::io::Result<TcpListener> {
        let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, address.port()))?;
        let port = listener.local_addr()?.port();
        _ = held(&self.0).send(SocketAddrV4::new(*address.ip(), port));
        Ok(listener)
    }

    fn can_be_shared(&self) -> bool {
        !cfg!(windows)
    }
}

/// The ports as the program itself takes them on this computer. Tells at which address the system says that it then listens.
struct Real(Arc<dyn Ports>, Mutex<Sender<SocketAddrV4>>);

impl Ports for Real {
    fn listen(&self, address: SocketAddrV4) -> std::io::Result<TcpListener> {
        let listener = self.0.listen(address)?;
        let SocketAddr::V4(at) = listener.local_addr()? else { panic!("it listens at {:?}", listener.local_addr()) };
        _ = held(&self.1).send(at);
        Ok(listener)
    }

    fn can_be_shared(&self) -> bool {
        self.0.can_be_shared()
    }

    fn served(&self, port: u16) -> bool {
        self.0.served(port)
    }
}

/// Hears nobody who wants to stop the overlay, or somebody at once.
struct Stops(bool);

impl StopRequests for Stops {
    fn handle(&self, asked: &'static AtomicBool) -> std::io::Result<()> {
        asked.fetch_or(self.0, Ordering::SeqCst);
        Ok(())
    }

    fn ignore(&self) -> std::io::Result<()> {
        Ok(())
    }
}

/// What a test makes otherwise than most.
pub struct Given {
    pub site: Option<&'static str>,
    pub files: Arc<dyn Files>,
    pub windows: Arc<dyn WindowFinder>,
    /// The error of a system on which nothing can be drawn.
    pub nothing_drawn: Option<&'static str>,
    pub nameless: Arc<dyn Fn() -> bool + Send + Sync>,
    /// The seconds between two looks at the clock, in place of a clock that goes.
    pub each_look: Option<f64>,
    /// Whether what is handed to the system opens.
    pub opens: bool,
    /// Ctrl+C is pressed at the very moment from which the overlay listens for it.
    pub stopped_at_once: bool,
    /// Whether the port is taken as the program does it, and not by the test.
    pub real_ports: bool,
    pub hear_breaks: fn(types::broke::Say),
}

impl Default for Given {
    fn default() -> Self {
        Self {
            site: None,
            files: Arc::new(Disk),
            windows: Arc::new(Game),
            nothing_drawn: None,
            nameless: Arc::new(|| false),
            each_look: None,
            opens: true,
            stopped_at_once: false,
            real_ports: false,
            hear_breaks: |_| (),
        }
    }
}

/// An overlay under way.
pub struct Run {
    /// What it prints.
    pub lines: Receiver<String>,
    pub errors: Arc<Mutex<String>>,
    /// What it hands to the system to be opened.
    pub opened: Receiver<String>,
    /// Where it listens.
    pub listens: Receiver<SocketAddrV4>,
    pub screen: Arc<Screen>,
    pub asked: &'static AtomicBool,
    pub code: Receiver<i32>,
    pub thread: JoinHandle<()>,
}

pub fn run(folder: &Path, words: &[&str]) -> Run {
    run_on(folder, words, Given::default())
}

pub fn run_on(folder: &Path, words: &[&str], given: Given) -> Run {
    let Given { site, files, windows, nothing_drawn, nameless, each_look, opens, stopped_at_once, real_ports, hear_breaks } = given;
    let ((send, lines), (hands, opened), (listening, listens), (ends, code)) = (channel(), channel(), channel(), channel());
    let (errors, screen, asked) = (Arc::new(Mutex::new(String::new())), Arc::new(Screen::default()), &*Box::leak(Box::new(AtomicBool::new(false))));
    let words: Vec<String> = words.iter().map(|word| (*word).to_owned()).collect();
    let (says, noted, folder, begun) = (errors.clone(), screen.clone(), folder.to_owned(), Instant::now());
    let clock = move || begun.elapsed().as_secs_f64();
    let looks = AtomicU32::new(0);
    let open: OpenAddress = Arc::new(move |address: &str| {
        _ = hands.send(address.to_owned());
        if opens { Ok(()) } else { Err(std::io::Error::other("a test opens nothing")) }
    });
    let thread = std::thread::spawn(move || {
        let around = Around {
            out: Print(Arc::new(move |text| _ = send.send(text.to_owned()))),
            errors: Print(Arc::new(move |text| held(&says).push_str(text))),
            hear_breaks,
            site,
            home: folder.clone(),
            folder,
            files,
            clock: match each_look {
                Some(seconds) => Arc::new(move || f64::from(looks.fetch_add(1, Ordering::Relaxed)) * seconds),
                None => Arc::new(clock),
            },
            now: Arc::new(|| Moment { seconds: 1_800_000_000.0, offset: 60 }),
            ahead: Arc::new(|_| Some(3600)),
            input: Box::new(|| Box::new(std::io::empty())),
            on_the_game: Box::new(move || match nothing_drawn {
                Some(why) => Err(why.to_owned()),
                None => Ok((windows.clone(), Box::new(Noted(noted.clone(), Cover::default())))),
            }),
            nameless,
            open_address: open,
            details: "a test".to_owned(),
            ports: if real_ports { Arc::new(Real(overlay_program::computer::around().ports, Mutex::new(listening))) } else { Arc::new(Tells(Mutex::new(listening))) },
            stops: Arc::new(Stops(stopped_at_once)),
            alone: false,
            asked,
        };
        _ = ends.send(start::main(&words, &around));
    });
    Run { lines, errors, opened, listens, screen, asked, code, thread }
}

/// All that still comes, until nobody is left who could send.
#[track_caller]
fn rest<T>(from: &Receiver<T>) -> Vec<T> {
    let mut all = Vec::new();
    loop {
        match from.recv_timeout(PATIENCE) {
            Ok(one) => all.push(one),
            Err(RecvTimeoutError::Disconnected) => return all,
            Err(RecvTimeoutError::Timeout) => panic!("something of the overlay still runs after its end"),
        }
    }
}

impl Run {
    #[track_caller]
    pub fn line(&self) -> String {
        self.lines.recv_timeout(PATIENCE).expect("nothing is printed")
    }

    #[track_caller]
    pub fn port(&self) -> u16 {
        self.listens.recv_timeout(PATIENCE).expect("it does not listen").port()
    }

    /// Waits for its end, and gives the exit code, what it printed since, and its errors.
    #[track_caller]
    pub fn ended(self) -> (i32, String, String) {
        let code = self.code.recv_timeout(PATIENCE).expect("the overlay does not end");
        self.thread.join().unwrap();
        let errors = held(&self.errors).clone();
        (code, self.lines.iter().collect(), errors)
    }

    /// Stops it, and gives what else it handed to the system, and where else it listened, up to its very end: both channels close with the last who could use them.
    #[track_caller]
    pub fn stop_and_tell_the_rest(mut self) -> (Vec<String>, Vec<SocketAddrV4>) {
        let opened = std::mem::replace(&mut self.opened, channel().1);
        let listens = std::mem::replace(&mut self.listens, channel().1);
        self.stop();
        (rest(&opened), rest(&listens))
    }

    /// Asks it to stop, as Ctrl+C does, and waits for its end in order.
    #[track_caller]
    pub fn stop(self) -> String {
        self.asked.store(true, Ordering::SeqCst);
        let (code, said, errors) = self.ended();
        assert_eq!(code, 0, "{errors}");
        said
    }
}
