//! What cannot be seen from outside. What happens between two ends is in `rust/server/tests/link.rs`.

#![allow(clippy::unwrap_used)]

use std::io::{Read, Write};
use std::net::{Shutdown, SocketAddrV4};
use std::path::Path;
use std::sync::mpsc::RecvTimeoutError;

use around::given::{CoreLog, Line};
use files::Memory;

use super::*;

const LONG: Duration = Duration::from_secs(10); // after which a wait fails its test

/// Takes a port as the standard library does, on every system.
struct Plain;

impl Ports for Plain {
    fn listen(&self, address: SocketAddrV4) -> io::Result<TcpListener> {
        TcpListener::bind(address)
    }

    fn can_be_shared(&self) -> bool {
        !cfg!(windows)
    }
}

struct Silent;

impl CoreLog for Silent {
    fn take(&self, _: Line) {}
}

/// With files in memory.
fn link(code: Option<Arc<Code>>) -> PageLink {
    let keys = Keys::new(Arc::new(Memory::new(|| 1.8e12)), Path::new("/data"), Arc::new(Silent));
    let given = Given { address: "https://example.org".to_string(), keys, port: 0, code, clock: Arc::new(|| 0.0), limits: LIMITS, log: Arc::new(Silent) };
    PageLink::new(&Plain, given).unwrap()
}

/// Both ends of a connection: the overlay's, and the other one.
fn ends(limits: Limits) -> (Arc<Wire>, TcpStream) {
    let listener = TcpListener::bind((HERE, 0)).unwrap();
    let client = TcpStream::connect(listener.local_addr().unwrap()).unwrap();
    client.set_read_timeout(Some(LONG)).unwrap();
    (Arc::new(Wire::new(listener.accept().unwrap().0, limits)), client)
}

#[test]
fn an_ended_connection_is_forgotten_with_its_socket() {
    let mut link = link(None);
    link.start(Box::new(|_| ())).unwrap();
    let mut stream = TcpStream::connect((HERE, link.port())).unwrap();
    stream.set_read_timeout(Some(LONG)).unwrap();
    stream.write_all(b"no request\r\n\r\n").unwrap();
    assert_eq!(stream.read(&mut [0; 9]).unwrap_or(0), 0);
    let state = held(&link.link.state);
    assert_eq!(state.last, 1);
    let (state, late) = link.link.ended.wait_timeout_while(state, LONG, |state| !state.open.is_empty() || !state.unproved.is_empty()).unwrap();
    assert!(!late.timed_out());
    drop(state);
}

/// Else a page whose key could not be saved would hear by chance one of two codes.
#[test]
fn a_page_that_did_not_join_ends_without_a_word_of_its_own() {
    let (wire, mut client) = ends(LIMITS);
    let Page { messages, done, .. } = Page::new(Arc::clone(&wire)).unwrap();
    drop(messages);
    assert_eq!(held(&done).recv_timeout(LONG), Err(RecvTimeoutError::Disconnected)); // its thread has ended
    wire.close(Some(REFUSED));
    let mut said = [0; 4];
    client.read_exact(&mut said).unwrap();
    assert_eq!(said, [0x88, 2, 0x03, 0xf0]); // 1008
}

/// A page's right proof does not help once its time is over, or once the overlay is closing.
#[test]
fn nobody_joins_too_late_or_while_the_overlay_closes() {
    for (within, closing, joins) in [(LIMITS.within, false, true), (Duration::ZERO, false, false), (LIMITS.within, true, false)] {
        let code = Arc::new(Code::of([7; 32], 0.0));
        let link = link(Some(Arc::clone(&code)));
        let (tell, told) = channel();
        {
            let mut state = held(&link.link.state);
            state.tell = Box::new(move |what| drop(tell.send(what)));
            state.closing = closing;
        }
        let (wire, _client) = ends(Limits { within, ..LIMITS });
        let hello = Hello { by: By::Code, n: written(&[1; 32]), link: LINK };
        let page = link.link.join(1, &wire, &hello, &code.secret, &written(&[2; 32]));
        assert_eq!((page.is_some(), told.try_recv().is_ok()), (joins, joins));
        assert_eq!((code.over(0.0), link.link.keys.get(link.address()).is_some()), (joins, joins));
    }
}

/// The page hears why its connection ends, though it goes on sending. What the package has read when it fails is given to it beforehand, so that its
/// room of 4096 bytes is full to the last one behind the head of the frame that is too large: it must not be asked to read more then.
#[test]
fn a_page_hears_why_its_connection_ends_whatever_it_still_sends() {
    let large = [&b"\x81\xff\0\0\0\0\0\x10\0\x01\0\0\0\0"[..], &[b'x'; 4082]].concat(); // the beginning of a text of 1 MiB and a byte
    let no_text = b"\x81\x81\0\0\0\0\xff".to_vec();
    let no_protocol = b"\xc1\x81\0\0\0\0x".to_vec();
    let first_met_while_closing = [&large, &no_text, &no_protocol].map(|begun| (begun.clone(), None));
    for (begun, heard) in [(large, Some(1009_u16)), (no_text, Some(1007)), (no_protocol, Some(1002))].into_iter().chain(first_met_while_closing) {
        let (wire, mut client) = ends(LIMITS);
        // The page's own end, and then more than the package takes at once
        client.write_all(&[&b"\x88\x80\0\0\0\0"[..], &[b'x'; 16_384]].concat()).unwrap();
        client.shutdown(Shutdown::Write).unwrap();
        let mut reading = Reading::new(wire, begun, LARGEST);
        assert!(heard.is_none() || matches!(reading.next(), Heard::Ended));
        reading.close(REFUSED);
        let mut said = Vec::new();
        client.read_to_end(&mut said).unwrap(); // an error says that something was left unread
        assert_eq!(said, [&[0x88, 2][..], &heard.unwrap_or(REFUSED).to_be_bytes()].concat());
    }
}

#[test]
fn a_connection_that_ended_before_it_was_taken_does_not_end_the_listening() {
    let after = |errors: usize, kind: ErrorKind| {
        let mut left = errors;
        taken(|| {
            if left == 0 {
                Ok(())
            } else {
                left -= 1;
                Err(kind.into())
            }
        })
        .is_ok()
    };
    for kind in [ErrorKind::ConnectionReset, ErrorKind::ConnectionAborted, ErrorKind::Interrupted] {
        assert!(after(1, kind) && after(LOST, kind) && !after(LOST + 1, kind)); // an error that stays is the port's
    }
    assert!(!after(1, ErrorKind::WouldBlock) && !after(1, ErrorKind::Other));
}
