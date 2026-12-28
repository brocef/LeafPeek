//! One connection of the overlay with somebody who says to be a page: its bytes, its time limits and its end.
//! Part of `page_link`: a person reviews each change to this file.
//!
//! A thread reads and another writes. The package `tungstenite` takes apart what comes, and answers pings; what goes out is one frame after the other,
//! each written whole (`Wire::send`).

use std::io::{self, ErrorKind, Read, Write};
use std::net::{Shutdown, TcpStream};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::time::{Duration, Instant};

use tungstenite::protocol::frame::Frame;
use tungstenite::protocol::frame::coding::{Data, OpCode};
use tungstenite::protocol::{Role, WebSocketConfig};
use tungstenite::{Error, Message, WebSocket};

use crate::sending;

/// How often a thread that waits for something to read looks whether its connection was cut. A Mac wakes it at once; Windows does not.
const LOOK: Duration = Duration::from_millis(500);

/// The codes for a connection's end (RFC 6455, 7.4.1): this end goes; what came was no WebSocket, no text, not allowed, or too large.
pub const AWAY: u16 = 1001;
const NO_PROTOCOL: u16 = 1002;
const NO_TEXT: u16 = 1007;
pub const REFUSED: u16 = 1008;
const TOO_LARGE: u16 = 1009;

/// How long things may take.
#[derive(Debug, Clone, Copy)]
pub struct Limits {
    /// For a connection to prove itself, from its beginning.
    pub within: Duration,
    /// For a page to take one message; else its connection ends.
    pub taking: Duration,
    /// For the other end to agree to a connection's end.
    pub closing: Duration,
}

pub const LIMITS: Limits = Limits { within: Duration::from_secs(5), taking: Duration::from_secs(2), closing: Duration::from_secs(1) };

pub(super) fn held<T>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

pub(super) struct Wire {
    stream: TcpStream,
    limits: Limits,
    /// When it is cut, whatever happens; None for one that has proved itself.
    until: Mutex<Option<Instant>>,
    cut: AtomicBool,
    /// Held while a frame is written. True once the last one, which says that the connection ends, is out: nothing may follow it.
    ended: Mutex<bool>,
}

impl Wire {
    pub(super) fn new(stream: TcpStream, limits: Limits) -> Self {
        Self { stream, limits, until: Mutex::new(Some(Instant::now() + limits.within)), cut: AtomicBool::new(false), ended: Mutex::new(false) }
    }

    /// The time that is left, or None without a limit. The error says that there is none left, or that it was cut.
    fn left(&self) -> io::Result<Option<Duration>> {
        let left = held(&self.until).map(|until| until.saturating_duration_since(Instant::now()));
        if self.cut.load(Ordering::Acquire) || left.is_some_and(|left| left.is_zero()) { Err(ErrorKind::TimedOut.into()) } else { Ok(left) }
    }

    /// Whether its time to prove itself is not over.
    pub(super) fn in_time(&self) -> bool {
        self.left().is_ok()
    }

    /// It has proved itself, so it may stay.
    pub(super) fn stays(&self) {
        *held(&self.until) = None;
    }

    /// Ends it at once, from any thread.
    pub(super) fn cut(&self) {
        self.cut.store(true, Ordering::Release);
        let _ = self.stream.shutdown(Shutdown::Both); // an error says that it had ended
    }

    pub(super) fn read(&self, into: &mut [u8]) -> io::Result<usize> {
        loop {
            self.stream.set_read_timeout(Some(self.left()?.map_or(LOOK, |left| left.min(LOOK))))?;
            match (&self.stream).read(into) {
                Err(error) if matches!(error.kind(), ErrorKind::WouldBlock | ErrorKind::TimedOut | ErrorKind::Interrupted) => {}
                found => return found,
            }
        }
    }

    /// Writes one frame whole, or cuts the connection when it takes too long.
    fn send(&self, frame: &[u8], last: bool) -> io::Result<()> {
        let mut ended = held(&self.ended);
        if *ended {
            return Ok(());
        }
        *ended = last;
        let sent = self.left().and_then(|left| sending::write_all(&self.stream, frame, left.map_or(self.limits.taking, |left| left.min(self.limits.taking))));
        if sent.is_err() {
            self.cut();
        }
        sent
    }

    /// Writes bytes that are no frame: the answer to the browser's request.
    pub(super) fn answer(&self, bytes: &[u8]) -> io::Result<()> {
        self.send(bytes, false)
    }

    pub(super) fn text(&self, text: String) -> io::Result<()> {
        let mut frame = Vec::new();
        Frame::message(text, OpCode::Data(Data::Text), true).format(&mut frame).map_err(io::Error::other)?;
        self.send(&frame, false)
    }

    /// Says that the connection ends, with this code. The other end then has a moment to agree. Does nothing when it was said already.
    pub(super) fn close(&self, code: Option<u16>) {
        let [high, low] = code.unwrap_or_default().to_be_bytes();
        let frame: &[u8] = &[0x88, 2, high, low];
        let sent = self.send(if code.is_some() { frame } else { &[0x88, 0] }, true);
        let until = Instant::now() + self.limits.closing;
        let mut limit = held(&self.until);
        *limit = Some(limit.map_or(until, |earlier| earlier.min(until)));
        drop((limit, sent)); // an error has cut it
    }
}

/// The end of a connection that `tungstenite` reads from. What the package writes by itself, answers to pings, goes out whole with `flush`.
pub(super) struct End {
    wire: Arc<Wire>,
    waiting: Vec<u8>,
}

impl Read for End {
    fn read(&mut self, into: &mut [u8]) -> io::Result<usize> {
        self.wire.read(into)
    }
}

impl Write for End {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        self.waiting.extend_from_slice(bytes);
        Ok(bytes.len())
    }

    fn flush(&mut self) -> io::Result<()> {
        if self.waiting.is_empty() { Ok(()) } else { self.wire.send(&std::mem::take(&mut self.waiting), false) }
    }
}

/// What comes from the other end.
pub(super) struct Reading {
    pub(super) wire: Arc<Wire>,
    socket: WebSocket<End>,
    /// The package gave an error, and may have stopped in the middle of a frame. It must not read again: after a frame that is too large it may ask for
    /// 0 bytes, which ends a debug build's thread and looks like the connection's end in others.
    failed: bool,
}

pub(super) enum Heard {
    Text(String),
    /// Bytes that are no text.
    Bytes,
    /// Nothing more comes.
    Ended,
}

impl Reading {
    /// `begun`: what came behind the browser's request already. A message has at most `largest` bytes.
    pub(super) fn new(wire: Arc<Wire>, begun: Vec<u8>, largest: usize) -> Self {
        let config = WebSocketConfig::default().max_message_size(Some(largest)).max_frame_size(Some(largest)).read_buffer_size(4096);
        let end = End { wire: Arc::clone(&wire), waiting: Vec::new() };
        Self { wire, socket: WebSocket::from_partially_read(end, begun, Role::Server, Some(config)), failed: false }
    }

    pub(super) fn next(&mut self) -> Heard {
        loop {
            let found = self.socket.read();
            self.failed = found.is_err();
            let code = match found {
                Ok(Message::Text(text)) => return Heard::Text(text.as_str().to_string()),
                Ok(Message::Binary(_)) => return Heard::Bytes,
                Ok(Message::Close(why)) => why.map(|why| why.code.into()),
                Ok(_) => continue, // a ping, which the package answers with the next reading, or a pong
                Err(Error::Capacity(_)) => Some(TOO_LARGE),
                Err(Error::Utf8(_)) => Some(NO_TEXT),
                Err(Error::Protocol(_)) => Some(NO_PROTOCOL),
                Err(_) => return Heard::Ended,
            };
            self.wire.close(code);
            return Heard::Ended;
        }
    }

    /// Ends the connection with this code, and waits a moment until the other end has gone, so that it hears the code: a connection that is closed
    /// with something unread throws away what was sent.
    pub(super) fn close(mut self, code: u16) {
        self.wire.close(Some(code));
        let mut rest = [0; 4096];
        while !self.failed {
            match self.socket.read() {
                Ok(Message::Close(_)) | Err(Error::ConnectionClosed | Error::AlreadyClosed | Error::Io(_)) => return,
                Ok(_) => {}
                Err(_) => self.failed = true, // no frames any more: the rest is only read
            }
        }
        while self.wire.read(&mut rest).is_ok_and(|count| count > 0) {}
    }
}
