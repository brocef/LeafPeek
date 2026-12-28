//! What cannot be seen from outside. What happens between two ends is in `rust/server/tests/link.rs`.

#![allow(clippy::unwrap_used)]

use std::io::{Read, Write};
use std::net::SocketAddrV4;
use std::path::Path;

use files::Memory;
use host::given::{CoreLog, Line};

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

#[test]
fn an_ended_connection_is_forgotten_with_its_socket() {
    let keys = Keys::new(Arc::new(Memory::new(|| 1.8e12)), Path::new("/data"), Arc::new(Silent));
    let given = Given { address: "https://example.org".to_string(), keys, port: 0, code: None, clock: Arc::new(|| 0.0), limits: LIMITS, log: Arc::new(Silent) };
    let mut link = PageLink::new(&Plain, given).unwrap();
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
