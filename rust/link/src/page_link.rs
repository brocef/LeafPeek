//! The overlay's end of a connection with a page in a browser on this computer (`leafpeek overlay --page`; docs/displays.md, "The overlay for a page in
//! your browser"). Follows `leafpeek/host/page_link.py`.
//!
//! **A person reviews each change to this file and to those in `page_link/`** (design section 2). It is the one place where something outside LeafPeek
//! can reach the overlay.
//!
//! Who may try to get in, and what stops them:
//!
//! - **Another computer:** the port is open at 127.0.0.1 alone.
//! - **Another site in the same browser:** a browser names the page in `Origin`, which no page can change, and the name it was asked for in `Host`. Any
//!   other than the page's own address and `127.0.0.1:<port>` gets 403 (`asked`).
//! - **Another program on this computer** can write any `Origin`. So both ends prove that they know a secret, and neither says it (`Link::proved`).
//!   Before the page's proof is right, the overlay sends its greeting alone, and nothing that arrived is drawn or kept. Nor can such a program keep the
//!   page out by staying: its connection is cut 5 seconds after its beginning, whatever it does (`Wire::left`).
//! - **A program that took the port first,** or passes messages on from another port: the overlay's proof holds the port, and the page checks it before it
//!   sends anything but its greeting. That is the page's end (`@leafpeek/web/overlay`).
//!
//! The secret is a one-time code at first, and from then on a key that both ends work out from it. Neither is ever logged, nor put into an error's text.
//! **Whoever has both the code and a recording of the joining in which it was used can work out the key,** since the random bytes in it are sent openly.
//! Either alone gives nothing.
//!
//! The package `tungstenite` writes what it receives to the logger of the package `log`. LeafPeek never sets one up, so that goes nowhere.

mod handshake;
mod secrets;
#[cfg(test)]
mod tests;
mod wire;

use std::collections::{HashMap, HashSet};
use std::io::{self, ErrorKind};
use std::net::{TcpListener, TcpStream};
use std::sync::mpsc::{Receiver, SyncSender, TrySendError, channel, sync_channel};
use std::sync::{Arc, Condvar, Mutex, PoisonError};
use std::thread::{self, JoinHandle};
use std::time::Duration;

use around::given::{Clock, Level, Log, say};
use files::reason;
use types::ui::check::ELEMENTS;
use types::{Json, Object};

use crate::port::{self as quiet_server, HERE, Ports};
use crate::sha256;

use handshake::LONGEST_LINE;
pub use handshake::{Asked, NOT_A_PAGE, asked, page_address};
use secrets::Once;
pub use secrets::{CODE_LASTS, Code, Keys, Secret, is_written, proof, random, read_back, write_private, written};
use wire::{AWAY, Heard, REFUSED, Reading, Wire, held};
pub use wire::{LIMITS, Limits};

/// Where the page looks for the overlay.
pub const PORT: u16 = 8773;
/// The connection's number: it rises when an older overlay would draw something wrong (docs/displays.md says when).
const LINK: i64 = 1;
/// Bytes in one message.
const LARGEST: usize = 1 << 20;
/// Connections at once that have proved nothing; one more is closed unanswered.
const UNPROVED: usize = 4;
/// The least and the largest `scale` of a view from a page. LeafPeek's own are 1 and 2.
const SCALES: (f64, f64) = (0.25, 16.0);
/// The same for each side of its `picture`, in pixels.
const SIDES: (f64, f64) = (1.0, 16_384.0);
/// The most plugins in one.
const PLUGINS: usize = 200;
/// Messages that wait to be sent to a page; one more ends its connection.
const WAITING: usize = 100;
/// Connections one after the other that may end before they are taken; after one more the port counts as failed, so that an error that stays ends.
const LOST: usize = 100;
/// The name of this part in the log.
const PART: &str = "host.page_link";

fn between(given: Option<&Json>, (least, most): (f64, f64)) -> bool {
    given.and_then(Json::number).is_some_and(|given| least <= given && given <= most)
}

/// Whether a page's view has a size and a number of plugins that can be drawn. `picture` is null before the first one.
pub fn fits(view: &Json) -> bool {
    let picture = match view.get("picture") {
        None | Some(Json::Null) => true,
        Some(Json::List(sides)) => sides.len() == 2 && sides.iter().all(|side| between(Some(side), SIDES)),
        Some(_) => false,
    };
    picture && between(view.get("scale"), SCALES) && view.get("plugins").and_then(Json::list).is_some_and(|plugins| plugins.len() <= PLUGINS)
}

/// A message, or None for anything that is not one: every message is an object, and holds no number that is none.
pub fn message(text: &str) -> Option<Object> {
    if let Ok(Json::Object(found)) = Json::parse_text_strictly(text) { Some(found) } else { None }
}

/// With which secret a page says that it can prove itself.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum By {
    Code,
    Key,
}

/// A page's greeting: how it will prove itself, its random bytes, and its number of the connection.
#[derive(Debug, PartialEq, Eq)]
pub struct Hello {
    pub by: By,
    pub n: String,
    pub link: i64,
}

impl Hello {
    /// None for a message that is no greeting.
    pub fn of(message: &Object) -> Option<Self> {
        let text = |name: &str| message.get(name).and_then(Json::text);
        let by = match text("by")? {
            "code" => By::Code,
            "key" => By::Key,
            _ => return None,
        };
        let n = text("n").filter(|n| is_written(n) && text("type") == Some("hello"))?.to_string();
        let link = match message.get("link")? {
            Json::Whole(link) => *link,
            Json::Huge(digits) if digits.starts_with('-') => i64::MIN,
            Json::Huge(_) => i64::MAX,
            _ => return None,
        };
        Some(Self { by, n, link })
    }
}

/// The proof in a page's answer to the greeting; None for a message that is no such answer.
pub fn proof_in(message: &Object) -> Option<&str> {
    let text = |name: &str| message.get(name).and_then(Json::text);
    text("proof").filter(|proof| is_written(proof) && text("type") == Some("proof"))
}

/// What the overlay is told. But for `Deaf`, all of it is about a page that has proved itself.
#[derive(Debug, Clone, PartialEq)]
pub enum Told {
    /// It is the overlay's page from now on, and has shown nothing yet.
    Joined,
    /// Its connection has ended, and no other came.
    Gone,
    View(Json),
    /// The last view still holds.
    Same,
    /// No game is shared there.
    Nothing,
    /// The page's connection has another number, so it did not join.
    OverlayTooOld,
    PageTooOld,
    /// It did not join, since its key could not be written.
    NotSaved,
    /// No connection can come any more.
    Deaf,
}

/// Called from other threads, one call at a time.
pub type Tell = Box<dyn FnMut(Told) + Send>;

/// A page that has proved itself. What is sent to it waits for a thread of its own, so that sending never holds up a drawing.
struct Page {
    wire: Arc<Wire>,
    /// None says that the connection is to end. Without a page any more it is left as it is.
    messages: SyncSender<Option<String>>,
    /// Ends with the thread.
    done: Mutex<Receiver<()>>,
}

impl Page {
    fn new(wire: Arc<Wire>) -> io::Result<Self> {
        let (messages, waiting) = sync_channel::<Option<String>>(WAITING);
        let (running, done) = channel();
        let sending = Arc::clone(&wire);
        thread::Builder::new().name("leafpeek page".to_string()).spawn(move || {
            let _running = running;
            for message in waiting {
                let Some(text) = message else { return sending.close(Some(AWAY)) };
                if sending.text(text).is_err() {
                    return; // it has been cut
                }
            }
        })?;
        Ok(Self { wire, messages, done: Mutex::new(done) })
    }

    /// Sends a message, or with None ends the connection after those that wait. False when too many wait already: the connection is then cut.
    fn put(&self, message: Option<&Json>) -> bool {
        let full = matches!(self.messages.try_send(message.map(Json::written)), Err(TrySendError::Full(_)));
        if full {
            self.wire.cut();
        }
        !full
    }

    /// Waits until all is sent, at most this long.
    fn sent(&self, longest: Duration) {
        let _ = held(&self.done).recv_timeout(longest); // nothing is ever sent there: the thread ends, or the time does
    }
}

/// What changes. Its lock is also held around each `tell`, so that nothing of a page is told after another one's joining.
struct State {
    tell: Tell,
    /// Every connection, by its number.
    open: HashMap<u64, Arc<Wire>>,
    /// Those that have proved nothing.
    unproved: HashSet<u64>,
    /// The number of the last connection.
    last: u64,
    closing: bool,
}

struct Link {
    address: String,
    port: u16,
    keys: Keys,
    code: Option<Arc<Code>>,
    clock: Clock,
    limits: Limits,
    log: Log,
    once: Once,
    state: Mutex<State>,
    /// Told when a connection has ended.
    ended: Condvar,
    /// The overlay's page. It changes only while `state` is held. Its own lock is held only to look at it or to change it, so that `send` never waits.
    current: Mutex<Option<Arc<Page>>>,
}

/// One connection, counted from its beginning to its end, however its thread ends.
struct Connection {
    link: Arc<Link>,
    number: u64,
    wire: Arc<Wire>,
}

impl Drop for Connection {
    fn drop(&mut self) {
        self.wire.cut();
        let mut state = held(&self.link.state);
        state.open.remove(&self.number);
        state.unproved.remove(&self.number);
        self.link.ended.notify_all();
    }
}

/// What a link is made of.
pub struct Given {
    /// As `page_address` gives it.
    pub address: String,
    pub keys: Keys,
    /// 0 for any that is free.
    pub port: u16,
    pub code: Option<Arc<Code>>,
    /// The one that `code` was made with.
    pub clock: Clock,
    pub limits: Limits,
    pub log: Log,
}

/// Listens for the page at one address, from `start` until `close`. One page at a time is the overlay's: the one that proved itself last.
pub struct PageLink {
    link: Arc<Link>,
    /// Until `start`.
    listener: Option<TcpListener>,
    thread: Option<JoinHandle<()>>,
}

impl PageLink {
    /// Takes the port, at 127.0.0.1 alone. The error says that it cannot be had.
    pub fn new(ports: &dyn Ports, given: Given) -> io::Result<Self> {
        let listener = quiet_server::listen(ports, HERE, given.port, None)?;
        let port = listener.local_addr()?.port();
        let Given { address, keys, code, clock, limits, log, .. } = given;
        let state = State { tell: Box::new(|_| ()), open: HashMap::new(), unproved: HashSet::new(), last: 0, closing: false };
        let once = Once::new(Arc::clone(&log));
        let (state, ended, current) = (Mutex::new(state), Condvar::new(), Mutex::default());
        Ok(Self { link: Arc::new(Link { address, port, keys, code, clock, limits, log, once, state, ended, current }), listener: Some(listener), thread: None })
    }

    /// The port taken, also when 0 was given.
    pub fn port(&self) -> u16 {
        self.link.port
    }

    pub fn address(&self) -> &str {
        &self.link.address
    }

    /// Lets connections in. Called once.
    pub fn start(&mut self, tell: Tell) -> io::Result<()> {
        let Some(listener) = self.listener.take() else { return Ok(()) };
        held(&self.link.state).tell = tell;
        self.link.keys.tidy();
        let link = Arc::clone(&self.link);
        self.thread = Some(thread::Builder::new().name("leafpeek page link".to_string()).spawn(move || link.serve(listener))?);
        Ok(())
    }

    /// Hands a display's message to the page, if there is one. Never waits.
    pub fn send(&self, message: &Json) {
        let page = self.link.page();
        if page.is_some_and(|page| !page.put(Some(&saying("send").with("message", message.clone()).into()))) {
            self.link.once.say("the page takes no messages any more, so its connection ends");
        }
    }

    /// Sends what still waits, then ends every connection and gives the port back. Nothing is told after it. Not to be called from `tell`.
    pub fn close(&mut self) {
        held(&self.link.state).closing = true; // from here on no page joins
        self.listener = None;
        if let Some(page) = self.link.page().filter(|page| page.put(None)) {
            page.sent(2 * self.link.limits.closing);
        }
        let state = held(&self.link.state);
        state.open.values().for_each(|wire| wire.cut());
        // Each thread stops at once, but on Windows one that sends may need this long
        let ended = self.link.ended.wait_timeout_while(state, 2 * self.link.limits.taking, |state| !state.open.is_empty());
        ended.unwrap_or_else(PoisonError::into_inner).0.tell = Box::new(|_| ());
        if let Some(thread) = self.thread.take() {
            // The thread waits for a connection, so it gets one
            if quiet_server::served(HERE, self.link.port) || thread.is_finished() {
                let _ = thread.join(); // it returns nothing
            }
        }
    }
}

impl Drop for PageLink {
    fn drop(&mut self) {
        self.close();
    }
}

impl Link {
    /// Takes connections until `close`. It stops for good at the first error of the port (`taken`), so that is told.
    fn serve(self: Arc<Self>, listener: TcpListener) {
        while let Ok((stream, _)) = taken(|| listener.accept()) {
            if held(&self.state).closing {
                return;
            }
            let Some(connection) = self.counted(stream) else { continue }; // it is closed unanswered
            // Without a thread the connection ends, as at the thread's end
            let _ = thread::Builder::new().name("leafpeek page link, one connection".to_string()).spawn(move || connection.link.handle(connection.number, &connection.wire));
        }
        drop(listener); // so that a page is refused at once, and an overlay started anew gets the port
        let mut state = held(&self.state);
        if !state.closing {
            self.once.say("the overlay takes no connections any more, since its port failed: it has to be started again");
            (state.tell)(Told::Deaf);
        }
    }

    fn page(&self) -> Option<Arc<Page>> {
        held(&self.current).clone()
    }

    fn is_current(&self, page: &Arc<Page>) -> bool {
        self.page().is_some_and(|current| Arc::ptr_eq(&current, page))
    }

    /// None when too many wait to prove themselves.
    fn counted(self: &Arc<Self>, stream: TcpStream) -> Option<Connection> {
        let mut state = held(&self.state);
        if state.closing || state.unproved.len() >= UNPROVED {
            return None;
        }
        let wire = Arc::new(Wire::new(stream, self.limits));
        state.last += 1;
        let number = state.last;
        state.open.insert(number, Arc::clone(&wire));
        state.unproved.insert(number);
        Some(Connection { link: Arc::clone(self), number, wire })
    }

    /// One connection, on a thread of its own.
    fn handle(&self, number: u64, wire: &Arc<Wire>) {
        let Some(begun) = self.opened(wire) else { return };
        let mut reading = Reading::new(Arc::clone(wire), begun, LARGEST);
        if let Some(page) = self.proved(number, &mut reading) {
            self.listen(&mut reading, &page);
        }
        reading.close(REFUSED); // says nothing when the end was said already
    }

    /// Reads the browser's request and answers it. What came behind it, or None when no connection came of it.
    fn opened(&self, wire: &Wire) -> Option<Vec<u8>> {
        let (mut sent, mut part, mut line) = (Vec::new(), [0; 4096], 0); // `line`: bytes of the last line, which has not ended
        loop {
            let count = wire.read(&mut part).ok().filter(|&count| count > 0)?;
            let part = part.get(..count)?;
            sent.extend_from_slice(part);
            let end = part.iter().rposition(|&byte| byte == b'\n');
            line = end.map_or(line + count, |end| count - end - 1);
            if end.is_none() && line <= LONGEST_LINE {
                continue; // `asked` could say nothing new, and who sends letter by letter would keep it busy
            }
            let found = asked(&sent, &self.address, self.port);
            if found == Asked::NotAllowed {
                self.once.say("a connection was refused: it did not come from the page that this overlay serves");
            }
            if let Some(answer) = found.answer() {
                wire.answer(answer.as_bytes()).ok()?;
            }
            match found {
                Asked::More => {}
                Asked::Taken(_, length) => return Some(sent.split_off(length)),
                Asked::Silent | Asked::NotAllowed | Asked::Wrong => return None,
            }
        }
    }

    fn secret(&self, by: By) -> Option<Secret> {
        match by {
            By::Key => self.keys.get(&self.address),
            By::Code => self.code.as_ref().filter(|code| !code.over((self.clock)())).map(|code| code.secret),
        }
    }

    /// The greetings and the proofs. None unless the page's proof is right and it has joined.
    fn proved(&self, number: u64, reading: &mut Reading) -> Option<Arc<Page>> {
        let hello = Hello::of(&next(reading)?)?;
        let m = written(&random().ok()?);
        // Without a secret the greeting looks the same, and no proof can be right: nobody learns whether a page ever joined, or a code waits.
        let secret = self.secret(hello.by).map_or_else(random, Ok).ok()?;
        let proof = |word| proof(&secret, word, &self.address, self.port, &hello.n, &m);
        reading.wire.text(Json::from(saying("hello").with("link", LINK).with("m", m.as_str()).with("proof", proof("overlay"))).written()).ok()?;
        let answer = next(reading)?;
        if !sha256::same(proof_in(&answer)?.as_bytes(), proof("page").as_bytes()) {
            self.once.say("a connection was refused: its proof was wrong");
            return None;
        }
        self.join(number, &reading.wire, &hello, &secret, &proof("key"))
    }

    /// After the page's right proof.
    fn join(&self, number: u64, wire: &Arc<Wire>, hello: &Hello, secret: &Secret, key: &str) -> Option<Arc<Page>> {
        let mut state = held(&self.state);
        if state.closing || !wire.in_time() {
            return None;
        }
        if self.secret(hello.by).as_ref() != Some(secret) {
            return None; // since the greeting the code was used or became too old, or another key was made
        }
        if hello.link != LINK {
            if self.page().is_none() {
                (state.tell)(if hello.link > LINK { Told::OverlayTooOld } else { Told::PageTooOld });
            }
            return None;
        }
        let page = Arc::new(Page::new(Arc::clone(wire)).ok()?);
        if let Some(code) = self.code.as_ref().filter(|_| hello.by == By::Code) {
            if let Err(error) = self.keys.put(&self.address, key) {
                say(&self.log, Level::Warning, PART, format!("the page has not joined: its key could not be saved ({})", reason(&error)));
                (state.tell)(Told::NotSaved);
                return None;
            }
            code.is_used_now();
        }
        state.unproved.remove(&number);
        wire.stays();
        page.put(Some(&saying("joined").with("leafpeek", env!("CARGO_PKG_VERSION")).with("elements", ELEMENTS).into()));
        let before = held(&self.current).replace(Arc::clone(&page));
        if let Some(before) = before.filter(|before| before.put(Some(&saying("replaced").into()))) {
            before.put(None);
        }
        (state.tell)(Told::Joined);
        drop(state);
        say(&self.log, Level::Info, PART, "the page has joined");
        Some(page)
    }

    /// What a page says, until the connection ends, or it sends what is no message.
    fn listen(&self, reading: &mut Reading, page: &Arc<Page>) {
        while let Some(mut message) = next(reading) {
            let mut state = held(&self.state);
            if !self.is_current(page) {
                continue; // another page took over: this one is only being told so
            }
            match message.get("type").and_then(Json::text) {
                Some("view") => match message.remove("view").filter(fits) {
                    Some(view) => (state.tell)(Told::View(view)),
                    None => self.once.say("a view was passed over: its size or its number of plugins cannot be right"),
                },
                Some("same") => (state.tell)(Told::Same),
                Some("nothing") => (state.tell)(Told::Nothing),
                _ => {}
            }
        }
        let mut state = held(&self.state);
        if self.is_current(page) {
            *held(&self.current) = None;
            (state.tell)(Told::Gone);
        }
        drop(state);
        page.put(None);
        say(&self.log, Level::Info, PART, "the page's connection has ended");
    }
}

/// The next connection. An error that concerns one connection alone, which ended before it was taken, is passed over; any other is the port's.
fn taken<T>(mut accept: impl FnMut() -> io::Result<T>) -> io::Result<T> {
    let mut lost = 0;
    loop {
        match accept() {
            Err(error) if lost < LOST && matches!(error.kind(), ErrorKind::ConnectionReset | ErrorKind::ConnectionAborted | ErrorKind::Interrupted) => lost += 1,
            found => return found,
        }
    }
}

/// A message of this type.
fn saying(what: &str) -> Object {
    Object::new().with("type", what)
}

/// The next message, or None for anything that is not one, and for the end.
fn next(reading: &mut Reading) -> Option<Object> {
    match reading.next() {
        Heard::Text(text) => message(&text),
        Heard::Bytes | Heard::Ended => None,
    }
}
