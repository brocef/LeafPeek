//! The page's server over a real port of this computer. Follows the parts of `tests/test_web_page.py`, `test_quiet_server.py` and `test_port_in_use.py` that
//! need one; what a request is answered with is compared with Python in the book `server`.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

use std::io::{self, ErrorKind, Read, Write};
use std::net::{Ipv4Addr, TcpListener, TcpStream};
use std::sync::Arc;
use std::sync::mpsc::{Sender, channel};
use std::time::{Duration, Instant};

use leafpeek_server::http::{Answer, Request, TEXT};
use leafpeek_server::quiet_server::{EVERYWHERE, HERE, Place, QuietServer, Serving, Shared, Site, listen, served};
use leafpeek_server::web_page;

const LONG: Duration = Duration::from_secs(10); // after which a wait fails its test

/// Tells what it was asked, and answers with the body.
struct Echo(Sender<(String, Place)>);

impl Site for Echo {
    fn answer(&self, request: &Request, place: Place, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Option<Answer>> {
        self.0.send((request.path.clone(), place)).unwrap();
        let length = request.header("Content-Length").map_or(0, |length| length.parse().unwrap());
        Ok(Some(Answer::new(200, body(length)?, TEXT)))
    }
}

fn asks(port: u16, what: &str) -> String {
    let mut stream = TcpStream::connect((HERE, port)).unwrap();
    stream.set_read_timeout(Some(LONG)).unwrap();
    stream.write_all(what.as_bytes()).unwrap();
    let mut answer = String::new();
    stream.read_to_string(&mut answer).unwrap();
    answer
}

fn started(peers: Vec<Ipv4Addr>, idle: Duration) -> (Serving, std::sync::mpsc::Receiver<(String, Place)>) {
    let (tell, asked) = channel();
    let mut server = QuietServer::bound(&Shared, 0, peers).unwrap();
    server.idle = idle;
    (server.start(Arc::new(Echo(tell))).unwrap(), asked)
}

#[test]
fn it_answers_from_start_to_stop_and_gives_the_port_back() {
    let (server, asked) = started(Vec::new(), LONG);
    let port = server.port();
    assert_eq!(
        asks(port, "POST /a HTTP/1.1\r\nContent-Length: 2\r\n\r\nhello"),
        "HTTP/1.0 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: 2\r\nCache-Control: no-store\r\n\r\nhe"
    );
    assert_eq!(asked.recv_timeout(LONG).unwrap(), ("/a".to_string(), Place { port, here: true, also: None }));
    assert_eq!(QuietServer::bound(&Shared, port, Vec::new()).err().unwrap().kind(), ErrorKind::AddrInUse);
    server.stop();
    server.stop(); // once more does nothing
    assert!(!served(HERE, port));
    QuietServer::bound(&Shared, port, Vec::new()).unwrap(); // at once, though earlier connections are only closing
}

#[test]
fn with_a_list_the_address_that_a_connection_arrived_at_is_known() {
    let (server, asked) = started(vec![Ipv4Addr::new(192, 168, 250, 9)], LONG);
    asks(server.port(), "GET / HTTP/1.1\r\n\r\n");
    assert_eq!(asked.recv_timeout(LONG).unwrap().1, Place { port: server.port(), here: true, also: Some(HERE) });
    server.stop();
}

#[test]
fn a_connection_that_stops_sending_is_closed_without_an_answer() {
    let (server, _asked) = started(Vec::new(), Duration::from_millis(200));
    let began = Instant::now();
    for what in ["", "GET / HTT", "GET / HTTP/1.1\r\nX: y\r\n", "POST / HTTP/1.1\r\nContent-Length: 5\r\n\r\nhe"] {
        assert_eq!(asks(server.port(), what), "", "{what:?}");
    }
    assert!(began.elapsed() < LONG);
    server.stop();
}

#[test]
fn a_port_that_another_program_serves_is_refused_for_every_address_too() {
    let other = TcpListener::bind((HERE, 0)).unwrap();
    let port = other.local_addr().unwrap().port();
    for (address, own) in [(HERE, None), (EVERYWHERE, None), (EVERYWHERE, Some(HERE))] {
        assert_eq!(listen(&Shared, address, port, own).err().unwrap().kind(), ErrorKind::AddrInUse);
    }
    let everywhere = TcpListener::bind((EVERYWHERE, 0)).unwrap();
    assert!(listen(&Shared, HERE, everywhere.local_addr().unwrap().port(), None).is_err()); // a Mac would let both have it
    listen(&Shared, HERE, 0, None).unwrap();
}

#[test]
fn start_says_where_the_page_is_and_who_else_it_is_for() {
    let peers = [Ipv4Addr::new(192, 168, 1, 30), Ipv4Addr::new(10, 0, 0, 5)];
    assert_eq!(web_page::started(8770, &[], None), ["The plugins are at http://127.0.0.1:8770"]);
    let rest = "can open the plugins' pages and use them, including turning plugins on or off and changing settings.";
    let one = web_page::started(8770, &peers[..1], Some(Ipv4Addr::new(192, 168, 1, 9)));
    assert_eq!(one[1], format!("Also on the home network, with no password, at http://192.168.1.9:8770 for 192.168.1.30 only: anyone using that computer {rest}"));
    let two = web_page::started(8770, &peers, None);
    let place = "this computer's network address (not found: see docs/displays.md) on port 8770,";
    assert_eq!(two[1], format!("Also on the home network, with no password, at {place} for 192.168.1.30, 10.0.0.5 only: anyone using those computers {rest}"));
}
