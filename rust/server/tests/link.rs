//! The overlay's connection with a page, over a real port of this computer. Follows `tests/test_page_link.py`: what a single message or request is worth is
//! compared with Python in the book `server`, and here is what happens between two ends.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

use std::io::{ErrorKind, Read, Write};
use std::net::TcpStream;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::mpsc::{Receiver, TryRecvError, channel};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use files::{Disk, Files, Memory};
use host::given::{CoreLog, Line};
use leafpeek_server::page_link::{Code, Given, Keys, LIMITS, Limits, PageLink, Told, proof, read_back, written};
use leafpeek_server::quiet_server::Ports;
use tungstenite::client::IntoClientRequest;
use tungstenite::protocol::CloseFrame;
use tungstenite::protocol::frame::Frame;
use tungstenite::protocol::frame::coding::{Data, OpCode};
use tungstenite::{Message, WebSocket};
use types::{Json, Object};

const PAGE: &str = "https://example.org";
const LONG: Duration = Duration::from_secs(10); // after which a wait fails its test
const HERE: std::net::Ipv4Addr = std::net::Ipv4Addr::LOCALHOST;

#[derive(Default)]
struct Kept(Mutex<Vec<String>>);

impl CoreLog for Kept {
    fn take(&self, line: Line) {
        self.0.lock().unwrap().push(line.text);
    }
}

/// A link with the code, and files in memory.
fn given(port: u16, limits: Limits) -> Given {
    let log = Arc::new(Kept::default());
    let keys = Keys::new(Arc::new(Memory::new(|| 1.8e12)), Path::new("/data"), log.clone());
    Given { address: PAGE.to_string(), keys, port, code: Some(Arc::new(Code::of(SECRET, 0.0))), clock: Arc::new(|| 0.0), limits, log }
}

struct Overlay {
    link: PageLink,
    told: Receiver<Told>,
    log: Arc<Kept>,
    files: Arc<dyn Files>,
    folder: PathBuf,
    now: Arc<Mutex<f64>>,
    code: Option<Arc<Code>>,
}

const SECRET: [u8; 32] = [7; 32];

impl Overlay {
    fn new(files: Arc<dyn Files>, folder: &Path, code: Option<[u8; 32]>, limits: Limits, port: u16) -> std::io::Result<Self> {
        Self::on(&Plain, files, folder, code, limits, port)
    }

    fn on(ports: &dyn Ports, files: Arc<dyn Files>, folder: &Path, code: Option<[u8; 32]>, limits: Limits, port: u16) -> std::io::Result<Self> {
        let (log, now) = (Arc::new(Kept::default()), Arc::new(Mutex::new(0.0)));
        let code = code.map(|secret| Arc::new(Code::of(secret, 0.0)));
        let reads = Arc::clone(&now);
        let given = Given {
            address: PAGE.to_string(),
            keys: Keys::new(Arc::clone(&files), folder, log.clone()),
            port,
            code: code.clone(),
            clock: Arc::new(move || *reads.lock().unwrap()),
            limits,
            log: log.clone(),
        };
        let mut link = PageLink::new(ports, given)?;
        let (tell, told) = channel();
        link.start(Box::new(move |what| drop(tell.send(what))))?;
        Ok(Self { link, told, log, files, folder: folder.to_path_buf(), now, code })
    }

    fn with_code() -> Self {
        Self::within(LIMITS)
    }

    fn within(limits: Limits) -> Self {
        Self::new(Arc::new(Memory::new(|| 1.8e12)), Path::new("/data"), Some(SECRET), limits, 0).unwrap()
    }

    fn told(&self) -> Told {
        self.told.recv_timeout(LONG).expect("nothing was told")
    }

    /// A connection of the page's own, which has said nothing yet.
    fn page(&self) -> Page {
        self.asks(PAGE).expect("the page got no connection")
    }

    fn asks(&self, origin: &str) -> Option<Page> {
        Page::at(self.link.port(), origin)
    }

    fn stream(&self) -> TcpStream {
        stream(self.link.port())
    }

    fn joins(&self, by: &str, secret: &[u8; 32]) -> Page {
        let mut page = self.page();
        page.proves(self.link.port(), by, secret, 1);
        assert_eq!(page.hears(), Some("joined".to_string()));
        assert_eq!(self.told(), Told::Joined);
        page
    }

    /// The key in the file.
    fn key(&self) -> Option<[u8; 32]> {
        Keys::new(Arc::clone(&self.files), &self.folder, self.log.clone()).get(PAGE)
    }

    fn logged(&self) -> Vec<String> {
        self.log.0.lock().unwrap().clone()
    }
}

fn stream(port: u16) -> TcpStream {
    let stream = TcpStream::connect((HERE, port)).unwrap();
    stream.set_read_timeout(Some(LONG)).unwrap();
    stream
}

struct Page(WebSocket<TcpStream>);

const N: [u8; 32] = [1; 32];

impl Page {
    fn at(port: u16, origin: &str) -> Option<Self> {
        let mut request = format!("ws://127.0.0.1:{port}/").into_client_request().unwrap();
        request.headers_mut().insert("Origin", origin.parse().unwrap());
        Some(Self(tungstenite::client(request, stream(port)).ok()?.0))
    }

    /// The code with which the overlay ends the connection.
    fn ends(&mut self) -> Option<u16> {
        loop {
            match self.0.read() {
                Ok(Message::Close(frame)) => return frame.map(|frame| u16::from(frame.code)),
                Ok(_) => {}
                Err(error) => panic!("{error}"),
            }
        }
    }

    fn says(&mut self, what: Object) {
        let _ = self.0.send(Message::text(Json::from(what).written())); // the overlay may have hung up
    }

    /// The next message; None once the connection has ended.
    fn next(&mut self) -> Option<Json> {
        loop {
            match self.0.read() {
                Ok(Message::Text(text)) => return Some(Json::parse(&text).unwrap()),
                Ok(_) => {}
                Err(tungstenite::Error::Io(error)) if matches!(error.kind(), ErrorKind::WouldBlock | ErrorKind::TimedOut) => panic!("the connection did not end"),
                Err(_) => return None,
            }
        }
    }

    fn hears(&mut self) -> Option<String> {
        self.next()?.get("type")?.text().map(str::to_string)
    }

    fn greets(&mut self, by: &str, link: i64) -> Option<Json> {
        self.says(Object::new().with("type", "hello").with("link", link).with("by", by).with("n", written(&N)));
        self.next()
    }

    fn proves(&mut self, port: u16, by: &str, secret: &[u8; 32], link: i64) {
        let hello = self.greets(by, link).expect("no greeting");
        let m = hello.get("m").and_then(Json::text).unwrap();
        assert_eq!(hello.get("link"), Some(&Json::Whole(1)));
        assert_eq!(hello.get("proof").and_then(Json::text) == Some(&proof(secret, "overlay", PAGE, port, &written(&N), m)), *secret != [9; 32]);
        self.says(Object::new().with("type", "proof").with("proof", proof(secret, "page", PAGE, port, &written(&N), m)));
    }

    fn views(&mut self, name: &str) {
        self.says(Object::new().with("type", "view").with("view", view(name)));
    }
}

fn view(name: &str) -> Json {
    Object::new().with("scale", 1).with("plugins", vec![name]).into()
}

#[test]
fn a_page_joins_by_the_code_and_comes_back_by_the_key() {
    let overlay = Overlay::with_code();
    let mut page = overlay.joins("code", &SECRET);
    let key = overlay.key().unwrap();
    assert_ne!(key, SECRET);
    page.0.close(None).unwrap();
    assert_eq!(overlay.told(), Told::Gone);
    let mut page = overlay.joins("key", &key);
    page.views("a");
    assert_eq!(overlay.told(), Told::View(view("a")));
    assert_eq!(overlay.logged(), ["the page has joined", "the page's connection has ended", "the page has joined"]);
}

#[test]
fn a_code_works_once_and_not_after_10_minutes() {
    let overlay = Overlay::with_code();
    let _page = overlay.joins("code", &SECRET);
    assert!(overlay.code.as_ref().unwrap().over(0.0));
    let refused = |overlay: &Overlay| {
        let mut page = overlay.page();
        let m = page.greets("code", 1).unwrap().get("m").and_then(Json::text).unwrap().to_string();
        page.says(Object::new().with("type", "proof").with("proof", proof(&SECRET, "page", PAGE, overlay.link.port(), &written(&N), &m)));
        page.hears()
    };
    assert_eq!(refused(&overlay), None);
    let overlay = Overlay::with_code();
    *overlay.now.lock().unwrap() = 599.9;
    assert!(!overlay.code.as_ref().unwrap().over(599.9));
    *overlay.now.lock().unwrap() = 600.0;
    assert_eq!(refused(&overlay), None);
    assert!(overlay.told.try_recv().is_err() && overlay.key().is_none());
}

#[test]
fn a_code_that_became_too_old_or_was_used_after_the_greeting_joins_nobody() {
    for late in [true, false] {
        let overlay = Overlay::with_code();
        let mut page = overlay.page();
        let m = page.greets("code", 1).unwrap().get("m").and_then(Json::text).unwrap().to_string();
        let _other = if late { None } else { Some(overlay.joins("code", &SECRET)) };
        if late {
            *overlay.now.lock().unwrap() = 600.0;
        }
        page.says(Object::new().with("type", "proof").with("proof", proof(&SECRET, "page", PAGE, overlay.link.port(), &written(&N), &m)));
        assert_eq!(page.hears(), None);
        assert!(overlay.told.try_recv().is_err());
    }
}

#[test]
fn a_wrong_proof_ends_the_connection_and_is_logged_once_without_it() {
    let overlay = Overlay::with_code();
    let port = overlay.link.port();
    // What the proof is made of, each wrong once: the secret, who made it, the page, the port, and either side's random bytes. And the overlay's own, sent back
    let right = |m: &str| proof(&SECRET, "page", PAGE, port, &written(&N), m);
    let but = |m: &str, place: usize| {
        let mut letters = right(m).into_bytes();
        letters[place] = if letters[place] == b'A' { b'B' } else { b'A' };
        String::from_utf8(letters).unwrap()
    };
    let wrongs: [&dyn Fn(&str) -> String; 11] = [
        // One letter alone
        &|m| but(m, 0),
        &|m| but(m, 8),
        &|m| but(m, 21),
        &|m| but(m, 42),
        &|m| proof(&[8; 32], "page", PAGE, port, &written(&N), m),
        &|m| proof(&SECRET, "overlay", PAGE, port, &written(&N), m),
        &|m| proof(&SECRET, "key", PAGE, port, &written(&N), m),
        &|m| proof(&SECRET, "page", "https://evil.example", port, &written(&N), m),
        &|m| proof(&SECRET, "page", PAGE, port.wrapping_add(1), &written(&N), m),
        &|m| proof(&SECRET, "page", PAGE, port, &written(&[2; 32]), m),
        &|_| proof(&SECRET, "page", PAGE, port, &written(&N), &written(&[3; 32])),
    ];
    for wrong in wrongs {
        let mut page = overlay.page();
        let m = page.greets("code", 1).unwrap().get("m").and_then(Json::text).unwrap().to_string();
        page.says(Object::new().with("type", "proof").with("proof", wrong(&m)));
        page.views("a");
        assert_eq!(page.hears(), None);
    }
    for instead in [Object::new().with("type", "view").with("view", view("a")), Object::new().with("type", "proof"), Object::new()] {
        let mut page = overlay.page();
        page.greets("code", 1).unwrap();
        page.says(instead);
        assert_eq!(page.hears(), None);
    }
    assert!(overlay.told.try_recv().is_err() && overlay.key().is_none() && !overlay.code.as_ref().unwrap().over(0.0));
    assert_eq!(overlay.logged(), ["a connection was refused: its proof was wrong"]);
}

#[test]
fn a_wrong_greeting_gets_no_answer_and_who_has_no_secret_learns_nothing() {
    let overlay = Overlay::with_code();
    for what in [Object::new().with("type", "hello"), view("a").object().unwrap().clone()] {
        let mut page = overlay.page();
        page.says(what);
        assert_eq!(page.hears(), None);
    }
    let greeting = |overlay: &Overlay, by: &str| overlay.page().greets(by, 1).unwrap();
    let names = |hello: &Json| hello.object().unwrap().names().map(str::to_string).collect::<Vec<_>>();
    let (with, without) = (greeting(&overlay, "code"), greeting(&overlay, "key"));
    assert_eq!(names(&with), names(&without));
    let said = |hello: &Json, name: &str| hello.get(name).and_then(Json::text).unwrap().to_string();
    for hello in [&with, &without] {
        assert!(["m", "proof"].iter().all(|name| read_back(&said(hello, name)).is_some()));
    }
    // In place of the secret that is missing stands none that anybody could guess
    for guess in [[0; 32], [0xff; 32], SECRET] {
        assert_ne!(said(&without, "proof"), proof(&guess, "overlay", PAGE, overlay.link.port(), &written(&N), &said(&without, "m")));
    }
}

/// Else a proof that somebody recorded could be sent once more.
#[test]
fn the_overlay_s_random_bytes_are_new_each_time() {
    let overlay = Overlay::with_code();
    let mut first = overlay.page();
    let m = |page: &mut Page| page.greets("code", 1).unwrap().get("m").and_then(Json::text).unwrap().to_string();
    let recorded = Object::new().with("type", "proof").with("proof", proof(&SECRET, "page", PAGE, overlay.link.port(), &written(&N), &m(&mut first)));
    let mut second = overlay.page();
    m(&mut second);
    second.says(recorded);
    assert_eq!(second.hears(), None);
    let mut all: Vec<_> = (0..20).map(|_| m(&mut overlay.page())).collect();
    all.sort_unstable();
    all.dedup();
    assert_eq!(all.len(), 20);
    let codes = [(); 2].map(|()| Code::new(0.0).unwrap().address(PAGE));
    assert_ne!(codes[0], codes[1]);
}

#[test]
fn a_request_may_come_letter_by_letter_but_not_in_a_line_without_end() {
    let overlay = Overlay::within(Limits { within: 6 * LONG, ..LIMITS });
    let request = format!(
        "GET / HTTP/1.1\r\nHost: 127.0.0.1:{}\r\nOrigin: {PAGE}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: {}==\r\n\r\n",
        overlay.link.port(),
        "A".repeat(22)
    );
    let mut slow = overlay.stream();
    slow.set_nodelay(true).unwrap();
    for letter in request.as_bytes() {
        slow.write_all(&[*letter]).unwrap();
    }
    let mut answer = [0; 12];
    slow.read_exact(&mut answer).unwrap();
    assert_eq!(&answer, b"HTTP/1.1 101");
    let mut endless = overlay.stream();
    endless.write_all(&[b'x'; 8193]).unwrap();
    let ended = endless.read(&mut [0; 9]); // the time would be over much later
    assert!(ended.as_ref().map_or_else(|error| error.kind() == ErrorKind::ConnectionReset, |count| *count == 0), "{ended:?}");
}

#[test]
fn only_the_page_itself_gets_a_connection() {
    let overlay = Overlay::with_code();
    assert!(overlay.asks("https://evil.example").is_none());
    let mut stream = overlay.stream();
    write!(stream, "GET / HTTP/1.1\r\nHost: evil.example\r\nOrigin: {PAGE}\r\n\r\n").unwrap();
    let mut answer = String::new();
    stream.read_to_string(&mut answer).unwrap();
    assert!(answer.starts_with("HTTP/1.1 403 ") && answer.ends_with("\r\n\r\nNot allowed.\n"));
    assert_eq!(overlay.logged(), ["a connection was refused: it did not come from the page that this overlay serves"]);
}

#[test]
fn who_proves_nothing_in_time_is_out_whatever_it_did() {
    let limits = Limits { within: Duration::from_millis(300), ..LIMITS };
    let overlay = Overlay::within(limits);
    let began = Instant::now();
    let mut silent = overlay.stream();
    let mut half = overlay.stream();
    half.write_all(b"GET / HTTP/1.1\r\n").unwrap();
    let mut quiet = overlay.page();
    let mut greeted = overlay.page();
    greeted.greets("code", 1).unwrap();
    for stream in [&mut silent, &mut half] {
        assert_eq!(stream.read(&mut [0; 9]).unwrap_or(0), 0);
    }
    assert_eq!((quiet.hears(), greeted.hears()), (None, None));
    assert!(began.elapsed() >= limits.within && began.elapsed() < LONG);
    let _page = overlay.joins("code", &SECRET); // there is room again
}

#[test]
fn who_has_joined_stays_beyond_the_time_for_proving() {
    let overlay = Overlay::within(Limits { within: Duration::from_secs(2), ..LIMITS });
    let mut page = overlay.joins("code", &SECRET);
    assert_eq!(overlay.stream().read(&mut [0; 9]).unwrap_or(0), 0); // somebody who came later is out by now
    page.views("a");
    assert_eq!(overlay.told(), Told::View(view("a")));
}

#[test]
fn only_four_at_once_may_have_proved_nothing() {
    let overlay = Overlay::with_code();
    let mut four: Vec<_> = (0..4).map(|_| overlay.page()).collect();
    let mut fifth = overlay.stream();
    assert_eq!(fifth.read(&mut [0; 9]).unwrap_or(0), 0);
    let mut page = four.pop().unwrap();
    page.proves(overlay.link.port(), "code", &SECRET, 1);
    assert_eq!(page.hears(), Some("joined".to_string()));
    let _another = overlay.page(); // who has joined takes no place
}

#[test]
fn what_a_page_says_is_told_and_what_the_overlay_says_is_sent() {
    let overlay = Overlay::with_code();
    overlay.link.send(&Json::from("nobody is there"));
    let mut page = overlay.joins("code", &SECRET);
    page.views("a");
    for what in ["same", "nothing", "something else"] {
        page.says(Object::new().with("type", what));
    }
    page.says(Object::new().with("type", "view").with("view", Object::new().with("scale", 99).with("plugins", Vec::<String>::new())));
    page.says(Object::new().with("type", "view"));
    page.views("b");
    assert_eq!([(); 4].map(|()| overlay.told()), [Told::View(view("a")), Told::Same, Told::Nothing, Told::View(view("b"))]);
    let click = Json::from(Object::new().with("type", "click").with("x", "\u{e9}"));
    overlay.link.send(&click);
    assert_eq!(page.next(), Some(Object::new().with("type", "send").with("message", click).into()));
    assert_eq!(overlay.logged(), ["the page has joined", "a view was passed over: its size or its number of plugins cannot be right"]);
}

#[test]
fn what_is_no_message_ends_the_connection() {
    let many = format!("[{}]", "1,".repeat(600_000));
    let wrongs = [Message::text("x"), Message::text("[]"), Message::text(r#"{"type":"view","view":NaN}"#), Message::binary(b"{}".as_slice()), Message::text(many)];
    for wrong in wrongs {
        let overlay = Overlay::with_code();
        let mut page = overlay.joins("code", &SECRET);
        let stream = page.0.get_ref().try_clone().unwrap();
        let sends = std::thread::spawn(move || drop(page.0.send(wrong)));
        assert_eq!(overlay.told(), Told::Gone);
        let _ = stream.shutdown(std::net::Shutdown::Both); // whoever still writes the rest of the long one, which nobody reads, stops
        sends.join().unwrap();
    }
}

#[test]
fn a_view_of_nearly_one_megabyte_arrives() {
    let overlay = Overlay::with_code();
    let mut page = overlay.joins("code", &SECRET);
    let name = "x".repeat(1_000_000);
    page.views(&name);
    assert_eq!(overlay.told(), Told::View(view(&name)));
}

#[test]
fn a_message_may_have_one_megabyte_and_not_a_byte_more() {
    let least = Json::from(Object::new().with("type", "view").with("view", view(""))).written().len();
    let name = |length: usize| "x".repeat(length - least);
    let overlay = Overlay::with_code();
    let mut page = overlay.joins("code", &SECRET);
    page.views(&name(1 << 20));
    assert_eq!(overlay.told(), Told::View(view(&name(1 << 20))));
    page.views(&name((1 << 20) + 1));
    assert_eq!((page.ends(), overlay.told()), (Some(1009), Told::Gone));
    // Nor in two parts, of which each would be small enough
    let mut page = overlay.joins("key", &overlay.key().unwrap());
    let text = Json::from(Object::new().with("type", "view").with("view", view(&name((1 << 20) + 1)))).written().into_bytes();
    let (first, second) = text.split_at(text.len() / 2);
    page.0.send(Message::Frame(Frame::message(first.to_vec(), OpCode::Data(Data::Text), false))).unwrap();
    page.0.send(Message::Frame(Frame::message(second.to_vec(), OpCode::Data(Data::Continue), true))).unwrap();
    assert_eq!((page.ends(), overlay.told()), (Some(1009), Told::Gone));
}

#[test]
fn joining_by_the_key_writes_no_new_one_and_leaves_the_code() {
    let overlay = Overlay::with_code();
    Keys::new(Arc::clone(&overlay.files), &overlay.folder, overlay.log.clone()).put(PAGE, &written(&[4; 32])).unwrap();
    let _page = overlay.joins("key", &[4; 32]);
    assert!(overlay.key() == Some([4; 32]) && !overlay.code.as_ref().unwrap().over(0.0));
}

/// `tell` goes on only once `send` is back.
#[test]
fn sending_never_waits_for_what_is_being_told() {
    let mut link = PageLink::new(&Plain, given(0, LIMITS)).unwrap();
    let ((begins, begun), (goes_on, may_go_on), (ends, ended)) = (channel(), channel(), channel());
    link.start(Box::new(move |what| {
        if what == Told::Joined {
            begins.send(()).unwrap();
            ends.send(may_go_on.recv_timeout(LONG).is_ok()).unwrap();
        }
    }))
    .unwrap();
    let mut page = Page::at(link.port(), PAGE).unwrap();
    page.proves(link.port(), "code", &SECRET, 1);
    begun.recv_timeout(LONG).unwrap();
    link.send(&Json::from("a"));
    let _ = goes_on.send(());
    assert!(ended.recv_timeout(2 * LONG).unwrap(), "`send` waited for `tell`");
    assert_eq!([page.hears(), page.hears()], [Some("joined".to_string()), Some("send".to_string())]);
}

/// One message alone, so that not the number of those that wait ends the connection.
#[test]
fn a_page_that_does_not_take_a_message_in_time_is_cut_off() {
    let overlay = Overlay::within(Limits { taking: Duration::from_millis(500), ..LIMITS });
    let _page = overlay.joins("code", &SECRET);
    overlay.link.send(&Json::from("x".repeat(64 << 20)));
    assert_eq!(overlay.told(), Told::Gone);
}

#[test]
fn after_closing_nothing_is_told_any_more() {
    for _ in 0..20 {
        let mut overlay = Overlay::within(Limits { closing: Duration::from_millis(20), ..LIMITS });
        let _page = overlay.joins("code", &SECRET);
        overlay.link.close();
        assert_eq!(overlay.told.try_recv(), Ok(Told::Gone));
        assert_eq!(overlay.told.try_recv(), Err(TryRecvError::Disconnected)); // `tell` is gone
    }
}

#[test]
fn the_page_that_joins_last_takes_over_and_the_first_is_told() {
    let overlay = Overlay::with_code();
    let mut first = overlay.joins("code", &SECRET);
    let mut second = overlay.joins("key", &overlay.key().unwrap());
    first.views("late");
    assert_eq!((first.hears(), first.hears()), (Some("replaced".to_string()), None));
    second.views("a");
    assert_eq!(overlay.told(), Told::View(view("a"))); // neither the first one's view nor its end was told
}

#[test]
fn a_page_that_reads_nothing_is_cut_off_and_holds_nothing_up() {
    let overlay = Overlay::with_code();
    let _page = overlay.joins("code", &SECRET);
    let large = Json::from("x".repeat(1 << 20));
    let began = Instant::now();
    for _ in 0..150 {
        overlay.link.send(&large);
    }
    assert!(began.elapsed() < LIMITS.taking);
    assert_eq!(overlay.told(), Told::Gone);
    assert!(overlay.logged().contains(&"the page takes no messages any more, so its connection ends".to_string()));
}

#[test]
fn another_number_of_the_connection_is_told_after_the_proof_and_joins_nobody() {
    for (link, told) in [(2, Told::OverlayTooOld), (0, Told::PageTooOld)] {
        let overlay = Overlay::with_code();
        let mut page = overlay.page();
        page.proves(overlay.link.port(), "code", &SECRET, link);
        assert_eq!((page.hears(), overlay.told()), (None, told));
        assert!(!overlay.code.as_ref().unwrap().over(0.0) && overlay.key().is_none());
        let _fits = overlay.joins("code", &SECRET);
        let mut page = overlay.page();
        page.proves(overlay.link.port(), "key", &overlay.key().unwrap(), link);
        assert_eq!(page.hears(), None);
        assert!(overlay.told.try_recv().is_err()); // nothing is said while a fitting page is there
    }
}

/// Takes a port as the standard library does.
struct Plain;

impl Ports for Plain {
    fn listen(&self, address: std::net::SocketAddrV4) -> std::io::Result<std::net::TcpListener> {
        std::net::TcpListener::bind(address)
    }

    fn can_be_shared(&self) -> bool {
        !cfg!(windows)
    }
}

/// Whether the port was given back. Asking whether something answers there says nothing on Windows, which takes 2 seconds to refuse a free port.
fn is_free(port: u16) -> bool {
    std::net::TcpListener::bind((HERE, port)).is_ok()
}

#[test]
fn closing_sends_what_waits_and_gives_the_port_back() {
    let mut overlay = Overlay::with_code();
    let mut page = overlay.joins("code", &SECRET);
    let _silent = overlay.stream();
    let reads = std::thread::spawn(move || {
        let heard: Vec<_> = std::iter::from_fn(|| page.next()).collect();
        heard.len()
    });
    for n in 0..50 {
        overlay.link.send(&Json::Whole(n));
    }
    let began = Instant::now();
    overlay.link.close();
    assert!(began.elapsed() < LONG / 2);
    assert_eq!(reads.join().unwrap(), 50);
    assert!(is_free(overlay.link.port()));
    assert!(!overlay.logged().iter().any(|line| line.contains("port failed")));
    let port = overlay.link.port();
    Overlay::new(Arc::new(Memory::new(|| 1.8e12)), Path::new("/data"), None, LIMITS, port).unwrap();
}

#[test]
fn a_page_that_ends_well_gets_its_own_code_back() {
    let overlay = Overlay::with_code();
    let mut page = overlay.joins("code", &SECRET);
    page.0.close(Some(CloseFrame { code: 1000.into(), reason: "".into() })).unwrap();
    assert_eq!((page.ends(), overlay.told()), (Some(1000), Told::Gone));
}

#[test]
fn a_second_overlay_does_not_get_the_port() {
    let overlay = Overlay::with_code();
    let error = Overlay::new(Arc::new(Memory::new(|| 1.8e12)), Path::new("/data"), None, LIMITS, overlay.link.port()).err().unwrap();
    assert_eq!(error.kind(), ErrorKind::AddrInUse);
}

#[test]
fn neither_code_nor_key_is_logged() {
    let overlay = Overlay::with_code();
    drop(overlay.joins("code", &SECRET));
    let key = written(&overlay.key().unwrap());
    let mut page = overlay.page();
    page.proves(overlay.link.port(), "key", &[9; 32], 1);
    assert_eq!(page.hears(), None);
    assert!(!overlay.logged().iter().any(|line| line.contains(&key) || line.contains(&written(&SECRET)) || line.contains(&written(&[9; 32]))));
}

/// The system's folder for what is not kept, with a folder of this test's own in it.
struct Folder(PathBuf);

impl Folder {
    fn new() -> Self {
        static NUMBER: AtomicU64 = AtomicU64::new(0);
        let folder = std::env::temp_dir().join(format!("leafpeek-link-{}-{}", std::process::id(), NUMBER.fetch_add(1, Ordering::Relaxed)));
        std::fs::create_dir_all(&folder).unwrap();
        Self(folder)
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

#[test]
fn only_the_player_can_read_the_keys_and_those_of_other_pages_stay() {
    let folder = Folder::new();
    let file = folder.0.join("overlay-page.json");
    let (other, broken) = (written(&[5; 32]), "too short");
    std::fs::write(&file, format!(r#"{{"https://b.example": "{other}", "https://a.example": "{broken}"}}"#)).unwrap();
    let overlay = Overlay::new(Arc::new(Disk), &folder.0, Some(SECRET), LIMITS, 0).unwrap();
    let _page = overlay.joins("code", &SECRET);
    let key = written(&overlay.key().unwrap());
    // As Python's `json.dumps(…, indent=1)` writes it
    assert_eq!(std::fs::read_to_string(&file).unwrap(), format!("{{\n \"https://b.example\": \"{other}\",\n \"{PAGE}\": \"{key}\"\n}}"));
    #[cfg(unix)]
    assert_eq!(std::os::unix::fs::PermissionsExt::mode(&std::fs::metadata(&file).unwrap().permissions()) & 0o777, 0o600);
    assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 1);
}

#[test]
fn a_damaged_file_of_keys_knows_nobody_is_logged_once_and_is_written_anew() {
    for damaged in ["", "{", "\u{feff}{}", "[1]", "{\"https://example.org\": 5}"] {
        let folder = Folder::new();
        std::fs::write(folder.0.join("overlay-page.json"), damaged).unwrap();
        let overlay = Overlay::new(Arc::new(Disk), &folder.0, Some(SECRET), LIMITS, 0).unwrap();
        for _ in 0..2 {
            overlay.page().greets("key", 1).unwrap();
        }
        let said = overlay.logged();
        let none = matches!(damaged, "" | "{" | "\u{feff}{}");
        assert_eq!(said, vec!["overlay-page.json cannot be read, so the pages in it are not known any more"; usize::from(none)]);
        let _page = overlay.joins("code", &SECRET);
        assert!(overlay.key().is_some());
    }
}

#[test]
fn a_file_of_keys_that_cannot_be_read_is_not_written_over_and_joins_nobody() {
    let folder = Folder::new();
    std::fs::create_dir(folder.0.join("overlay-page.json")).unwrap(); // reading it fails
    let overlay = Overlay::new(Arc::new(Disk), &folder.0, Some(SECRET), LIMITS, 0).unwrap();
    for _ in 0..20 {
        let mut page = overlay.page();
        page.proves(overlay.link.port(), "code", &SECRET, 1);
        assert_eq!((page.ends(), overlay.told()), (Some(1008), Told::NotSaved));
    }
    assert!(!overlay.code.as_ref().unwrap().over(0.0));
    let why = if cfg!(windows) { "Access is denied" } else { "Is a directory" };
    assert_eq!(overlay.logged(), vec![format!("the page has not joined: its key could not be saved ({why})"); 20]);
}

#[test]
fn what_an_overlay_that_was_stopped_while_writing_left_is_deleted() {
    let folder = Folder::new();
    let left = ".overlay-page.json.0123456789abcdef.tmp";
    let others = [".overlay-page.json.0123456789abcdeg.tmp", ".overlay-page.json.0123.tmp", "overlay-page.json.0123456789abcdef.tmp", ".other.json.0123456789abcdef.tmp"];
    for name in others.iter().chain([&left]) {
        std::fs::write(folder.0.join(name), "x").unwrap();
    }
    // The overlay that has the port may be writing it now
    let other = Overlay::with_code();
    assert!(Overlay::new(Arc::new(Disk), &folder.0, None, LIMITS, other.link.port()).is_err());
    assert!(folder.0.join(left).exists());
    let _overlay = Overlay::new(Arc::new(Disk), &folder.0, None, LIMITS, 0).unwrap();
    assert!(!folder.0.join(left).exists() && others.iter().all(|name| folder.0.join(name).exists()));
}

/// Notes at which address the port is asked for, and takes it at this computer's own, whatever was asked.
#[derive(Default)]
struct Asked(Mutex<Vec<std::net::SocketAddrV4>>);

impl Ports for Asked {
    fn listen(&self, address: std::net::SocketAddrV4) -> std::io::Result<std::net::TcpListener> {
        self.0.lock().unwrap().push(address);
        std::net::TcpListener::bind((HERE, 0))
    }

    fn can_be_shared(&self) -> bool {
        false
    }
}

#[test]
fn it_listens_on_this_computer_alone() {
    let asked = Asked::default();
    drop(PageLink::new(&asked, given(8773, LIMITS)).unwrap());
    assert_eq!(*asked.0.lock().unwrap(), ["127.0.0.1:8773".parse().unwrap()]);
}

/// A port that fails at once: `accept` finds that nobody waits, which this listener takes for an error.
struct Fails;

impl Ports for Fails {
    fn listen(&self, address: std::net::SocketAddrV4) -> std::io::Result<std::net::TcpListener> {
        let listener = std::net::TcpListener::bind(address)?;
        listener.set_nonblocking(true)?;
        Ok(listener)
    }

    fn can_be_shared(&self) -> bool {
        false
    }
}

#[test]
fn an_overlay_whose_port_fails_says_so() {
    let log = Arc::new(Kept::default());
    let mut link = PageLink::new(&Fails, Given { log: log.clone(), ..given(0, LIMITS) }).unwrap();
    let (tell, told) = channel();
    link.start(Box::new(move |what| drop(tell.send(what)))).unwrap();
    assert_eq!(told.recv_timeout(LONG), Ok(Told::Deaf));
    assert!(is_free(link.port()));
    assert_eq!(*log.0.lock().unwrap(), ["the overlay takes no connections any more, since its port failed: it has to be started again"]);
}

/// Keeps a second hold on the port that it gives, by which a test lets it fail later.
#[derive(Default)]
struct FailsLater(Mutex<Option<Hold>>);

/// Another hold of the same port, by which its waiting can be switched off.
#[cfg(not(windows))]
type Hold = std::net::TcpListener;
/// On Windows each hold waits or not for itself, so there this is the very same one. It must not close it.
#[cfg(windows)]
type Hold = std::mem::ManuallyDrop<std::net::TcpListener>;

#[cfg(not(windows))]
fn held(listener: &std::net::TcpListener) -> std::io::Result<Hold> {
    listener.try_clone()
}

#[cfg(windows)]
#[allow(unsafe_code)]
fn held(listener: &std::net::TcpListener) -> std::io::Result<Hold> {
    use std::os::windows::io::{AsRawSocket, FromRawSocket};
    // SAFETY: the overlay keeps the listener open until its port fails, which is what this hold is used for, once and before that. It is never closed here.
    Ok(std::mem::ManuallyDrop::new(unsafe { std::net::TcpListener::from_raw_socket(listener.as_raw_socket()) }))
}

impl Ports for FailsLater {
    fn listen(&self, address: std::net::SocketAddrV4) -> std::io::Result<std::net::TcpListener> {
        let listener = std::net::TcpListener::bind(address)?;
        *self.0.lock().unwrap() = Some(held(&listener)?);
        Ok(listener)
    }

    fn can_be_shared(&self) -> bool {
        false
    }
}

#[test]
fn a_page_that_is_there_stays_when_the_port_fails() {
    let ports = FailsLater::default();
    let overlay = Overlay::on(&ports, Arc::new(Memory::new(|| 1.8e12)), Path::new("/data"), Some(SECRET), LIMITS, 0).unwrap();
    let mut page = overlay.joins("code", &SECRET);
    // The hold is of the same port, which from now on finds that nobody waits instead of waiting, and takes that for an error; the one that waits just now takes a last one
    ports.0.lock().unwrap().take().unwrap().set_nonblocking(true).unwrap();
    drop(TcpStream::connect((HERE, overlay.link.port())));
    assert_eq!(overlay.told(), Told::Deaf);
    assert!(is_free(overlay.link.port()));
    page.views("a");
    assert_eq!(overlay.told(), Told::View(view("a")));
}

/// Pings without end, whose answers nobody reads, fill what the system keeps for them, so that a thread of the overlay hangs while it sends.
#[test]
fn who_never_reads_the_answers_is_out_in_time() {
    let limits = Limits { within: Duration::from_secs(1), taking: 6 * LONG, ..LIMITS };
    let overlay = Overlay::within(limits);
    let ping = [&b"\x89\xfd\0\0\0\0"[..], &[b'x'; 125]].concat().repeat(500);
    let pages: Vec<_> = (0..4).map(|_| overlay.page()).collect(); // all of them before the first floods: on a busy computer a flood holds up the others
    let floods: Vec<_> = pages
        .into_iter()
        .map(|page| {
            let ping = ping.clone();
            std::thread::spawn(move || while page.0.get_ref().write_all(&ping).is_ok() {})
        })
        .collect();
    for flood in floods {
        flood.join().unwrap(); // the overlay cut it, or this waits for ever
    }
    // The page hears that it was cut a moment before its place is free again
    let began = Instant::now();
    while overlay.asks(PAGE).is_none() {
        assert!(began.elapsed() < LONG, "no place is free again");
        std::thread::yield_now();
    }
    let _page = overlay.joins("code", &SECRET);
}

#[test]
fn a_key_that_another_joining_replaced_while_its_page_greeted_is_refused() {
    let folder = Folder::new();
    let overlay = Overlay::new(Arc::new(Disk), &folder.0, Some(SECRET), LIMITS, 0).unwrap();
    Keys::new(Arc::clone(&overlay.files), &overlay.folder, overlay.log.clone()).put(PAGE, &written(&[4; 32])).unwrap();
    let mut page = overlay.page();
    let m = page.greets("key", 1).unwrap().get("m").and_then(Json::text).unwrap().to_string();
    let _other = overlay.joins("code", &SECRET);
    page.says(Object::new().with("type", "proof").with("proof", proof(&[4; 32], "page", PAGE, overlay.link.port(), &written(&N), &m)));
    assert_eq!(page.hears(), None);
    assert!(overlay.told.try_recv().is_err());
}

#[test]
fn closing_does_not_wait_long_for_a_page_that_reads_nothing() {
    for waits in [0, 100] {
        let mut overlay = Overlay::with_code();
        let _page = overlay.joins("code", &SECRET);
        for _ in 0..waits {
            overlay.link.send(&Json::from("x".repeat(1 << 20)));
        }
        let began = Instant::now();
        overlay.link.close();
        assert!(began.elapsed() < LONG / 2);
    }
}
