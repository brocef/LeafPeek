//! The page's server over a real port of this computer. Follows the parts of `tests/test_web_page.py`, `test_quiet_server.py` and `test_port_in_use.py` that
//! need one; what a request is answered with is compared with Python in the book `server`.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

use std::io::{self, ErrorKind, Read, Write};
use std::net::{Ipv4Addr, SocketAddrV4, TcpListener, TcpStream};
use std::path::PathBuf;
use std::sync::Arc;
use std::sync::mpsc::{Sender, channel};
use std::time::{Duration, Instant};

use leafpeek_server::http::{Answer, Request, TEXT};
use leafpeek_server::quiet_server::{EVERYWHERE, HERE, Place, Ports, QuietServer, Serving, Site, answered, listen};
use leafpeek_server::web_page::{self, App, Host, Refused, WebPage};

const LONG: Duration = Duration::from_secs(10); // after which a wait fails its test

/// Takes the port at this computer's own address also where every address is asked for, since a Mac may ask its user about a program that does so.
struct Here;

impl Ports for Here {
    fn listen(&self, address: SocketAddrV4) -> io::Result<TcpListener> {
        TcpListener::bind((HERE, address.port()))
    }

    fn can_be_shared(&self) -> bool {
        !cfg!(windows)
    }
}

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
    let mut server = QuietServer::bound(&Here, 0, peers).unwrap();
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
    assert_eq!(QuietServer::bound(&Here, port, Vec::new()).err().unwrap().kind(), ErrorKind::AddrInUse);
    server.stop();
    server.stop(); // once more does nothing
    QuietServer::bound(&Here, port, Vec::new()).unwrap(); // at once, though earlier connections are only closing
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

/// Another LeafPeek that looks whether the port is served connects and sends nothing. That must not hold a thread for as long as a silent browser may.
#[test]
fn a_connection_that_ends_without_a_question_is_over_at_once() {
    let (server, _asked) = started(Vec::new(), 60 * LONG);
    let mut stream = TcpStream::connect((HERE, server.port())).unwrap();
    stream.set_read_timeout(Some(LONG)).unwrap();
    stream.shutdown(std::net::Shutdown::Write).unwrap();
    assert_eq!(stream.read(&mut [0]).unwrap(), 0); // else the wait for it fails
    server.stop();
}

/// Refuses everything, and reads no body.
struct Refuses;

impl Site for Refuses {
    fn answer(&self, _: &Request, _: Place, _: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Option<Answer>> {
        Ok(Some(Answer::empty(403)))
    }
}

/// A server that refuses, and a connection to it that has its answer and has not sent its body yet.
fn refused(lingers: Duration) -> (Serving, TcpStream) {
    let mut server = QuietServer::bound(&Here, 0, Vec::new()).unwrap();
    server.lingers = lingers;
    let server = server.start(Arc::new(Refuses)).unwrap();
    let mut stream = TcpStream::connect((HERE, server.port())).unwrap();
    stream.set_read_timeout(Some(LONG)).unwrap();
    stream.set_write_timeout(Some(LONG)).unwrap();
    stream.write_all(b"POST /other HTTP/1.1\r\nContent-Length: 4194304\r\n\r\n").unwrap();
    let (mut answer, mut byte) = (Vec::new(), [0]);
    while !answer.ends_with(b"\r\n\r\n") {
        stream.read_exact(&mut byte).unwrap();
        answer.push(byte[0]);
    }
    assert!(answer.starts_with(b"HTTP/1.0 403 "));
    (server, stream)
}

/// The body is more than the system keeps for a reader, so somebody has to read it.
#[test]
fn who_sends_a_body_that_is_refused_unread_gets_the_answer_and_no_broken_connection() {
    let (server, mut stream) = refused(LONG);
    stream.write_all(&vec![b'x'; 4 << 20]).unwrap();
    assert_eq!(stream.read(&mut [0]).unwrap(), 0);
    server.stop();
}

#[test]
fn who_goes_on_sending_after_the_answer_is_given_up_after_a_time_and_after_an_amount() {
    for (lingers, part, most) in [(Duration::from_millis(50), 1, usize::MAX), (Duration::from_secs(3600), 1 << 16, 128 << 20)] {
        let (server, mut stream) = refused(lingers);
        let (part, began, mut sent) = (vec![b'x'; part], Instant::now(), 0);
        while let Ok(count) = stream.write(&part) {
            sent += count;
            assert!(sent < most && began.elapsed() < LONG, "after {sent} bytes the connection is still read");
        }
        server.stop();
    }
}

#[test]
fn a_connection_that_is_still_read_after_its_answer_does_not_keep_the_port() {
    let (server, _stream) = refused(Duration::from_secs(3600));
    server.stop();
    let began = Instant::now();
    while let Err(error) = QuietServer::bound(&Here, server.port(), Vec::new()) {
        assert!(began.elapsed() < LONG, "the server has ended, and its port is still taken: {error}");
        std::thread::yield_now();
    }
}

/// Answers with more than the system keeps for a reader, and says when nobody answers for it any more.
struct Large(Sender<()>);

impl Site for Large {
    fn answer(&self, _: &Request, _: Place, _: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Option<Answer>> {
        Ok(Some(Answer::new(200, vec![b'x'; 64 << 20], TEXT)))
    }
}

impl Drop for Large {
    fn drop(&mut self) {
        let _ = self.0.send(());
    }
}

#[test]
fn who_does_not_read_the_answer_is_given_up() {
    let (tell, ended) = channel();
    let mut server = QuietServer::bound(&Here, 0, Vec::new()).unwrap();
    server.idle = Duration::from_millis(500);
    let server = server.start(Arc::new(Large(tell))).unwrap();
    let mut stream = TcpStream::connect((HERE, server.port())).unwrap();
    stream.write_all(b"GET / HTTP/1.1\r\n\r\n").unwrap();
    stream.set_read_timeout(Some(LONG)).unwrap();
    assert_eq!(stream.read(&mut [0]).unwrap(), 1); // the answer has begun
    server.stop(); // from now on only the answer's own thread has the site
    ended.recv_timeout(LONG).expect("the answer still waits for its reader");
}

#[test]
fn a_port_that_another_program_serves_is_refused_for_every_address_too() {
    let other = TcpListener::bind((HERE, 0)).unwrap();
    let port = other.local_addr().unwrap().port();
    for (address, own) in [(HERE, None), (EVERYWHERE, None), (EVERYWHERE, Some(HERE))] {
        assert_eq!(listen(&Here, address, port, own).err().unwrap().kind(), ErrorKind::AddrInUse);
    }
    listen(&Here, HERE, 0, None).unwrap();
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

struct Nobody;

impl Host for Nobody {
    fn view(&self) -> types::Json {
        types::Json::Null
    }

    fn icon(&self, _: i64, _: &str) -> Option<Arc<[u8]>> {
        None
    }

    fn page(&self, _: &str) -> Option<PathBuf> {
        None
    }

    fn send(&self, _: types::Json) -> Result<(), Refused> {
        Ok(())
    }
}

/// What the book has of an app in a folder, for one inside the program.
#[test]
fn an_app_inside_the_program_is_served_by_its_list() {
    const LIST: &[u8] = br#"{"outputs": {"index.html": "x", "assets/a.js": "x", "gone.js": "x"}}"#;
    const FILES: &[(&str, &[u8])] = &[("built-from.json", LIST), ("index.html", b"page"), ("assets/a.js", b"code"), ("unlisted.js", b"no")];
    let first = |app: App, path: &str| {
        let site = WebPage { host: Arc::new(Nobody), controls: None, app };
        let asked = format!("GET {path} HTTP/1.1\r\nHost: localhost:1\r\n\r\n");
        let answer = answered(&mut asked.as_bytes(), Place { port: 1, here: true, also: None }, &site).unwrap().unwrap();
        let answer = String::from_utf8(answer).unwrap();
        let (head, body) = answer.split_once("\r\n\r\n").unwrap();
        (head.get(9..12).unwrap().to_string(), body.to_string(), head.contains("Content-Security-Policy: default-src 'self'"))
    };
    let given = |status: &str, body: &str| (status.to_string(), body.to_string(), status == "200");
    assert_eq!(first(App::Inside(FILES), "/"), given("200", "page"));
    assert_eq!(first(App::Inside(FILES), "/assets/a.js"), given("200", "code"));
    for path in ["/unlisted.js", "/built-from.json", "/assets/../index.html", "/x"] {
        assert_eq!(first(App::Inside(FILES), path), given("404", ""), "{path}");
    }
    assert_eq!(first(App::Inside(FILES), "/gone.js").0, "500");
    assert_eq!(first(App::Inside(&[]), "/").0, "500");
}
