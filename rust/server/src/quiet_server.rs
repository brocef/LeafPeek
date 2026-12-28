//! The server of LeafPeek's pages: quiet about readers that go away, keeping its port to itself, and letting in only this computer and the
//! home-network computers that the user names. Follows `leafpeek/host/quiet_server.py`.
//!
//! - **Who gets in:** this computer, and those in `peers`. Any other connection is closed before anything of it is read, with no answer.
//! - **Which names it answers to:** `own_host` and `own_post`, which each site asks before anything else.
//! - **Waiting:** a connection that stops sending for `idle` seconds, or whose answer takes longer to write, is closed without a word.

use std::io::{self, BufReader, ErrorKind, Read};
use std::net::{Ipv4Addr, Shutdown, SocketAddr, SocketAddrV4, TcpListener, TcpStream, UdpSocket};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, PoisonError};
use std::thread::{self, JoinHandle};
use std::time::Duration;

use crate::http::{self, Answer, NoRequest, Request};
use crate::sending;

/// This computer's names at which a page may be opened, in any case.
const OWN_NAMES: [&str; 2] = ["127.0.0.1", "localhost"];
/// Where a server listens without `--network`: this computer only.
pub const HERE: Ipv4Addr = Ipv4Addr::LOCALHOST;
/// Where it listens with `--network`: every address of this computer.
pub const EVERYWHERE: Ipv4Addr = Ipv4Addr::UNSPECIFIED;
/// Printed when `network_address` finds none.
pub const NOT_FOUND: &str = "this computer's network address (not found: see docs/displays.md)";
const NOT_AN_ADDRESS: &str = "is not an address on a home network. Give the number address of each computer to let in, such as 192.168.1.30 \
                              (10.x.x.x, 172.16.x.x to 172.31.x.x, 192.168.x.x or 169.254.x.x).";
/// How long `served` waits; only a port that a program took without listening on it needs this long on a Mac.
const ANSWERS_WITHIN: Duration = Duration::from_secs(1);
const IDLE: Duration = Duration::from_secs(10);

/// The address in `text` when it is one on a home network, or of two computers joined by a cable. Not 100.64.x.x, which internet providers use.
pub fn home_address(text: &str) -> Option<Ipv4Addr> {
    text.parse().ok().filter(|address: &Ipv4Addr| address.is_private() || address.is_link_local())
}

/// Whether a connection from `address` comes from this computer.
pub fn this_computer(address: &str) -> bool {
    address.parse().is_ok_and(|address: Ipv4Addr| address.is_loopback())
}

/// The computers that `--network` lets in, in order and each once: the one that `share` names, when it is on a home network, then each of `given`. The
/// error is the line to print, which begins with `what`.
pub fn network_list(given: &[String], what: &str, share: Option<&str>) -> Result<Vec<Ipv4Addr>, String> {
    let named = |text: &str| if text.is_empty() { "''".to_string() } else { text.to_string() };
    let host = share.map(|share| share.rsplit_once(':').map_or(share, |(host, _)| host));
    let mut listed: Vec<Ipv4Addr> = host.and_then(home_address).into_iter().collect();
    for text in given {
        let found = home_address(text).ok_or_else(|| format!("{what}: --network {} {NOT_AN_ADDRESS}", named(text)))?;
        if !listed.contains(&found) {
            listed.push(found);
        }
    }
    match host {
        _ if !listed.is_empty() => Ok(listed),
        None => Err(format!("{what}: --network needs the number address of each computer to let in, such as 192.168.1.30.")),
        Some(host) => {
            let why = if this_computer(host) || host.to_lowercase() == "localhost" { "is this computer" } else { "is not a number address on a home network" };
            Err(format!(
                "{what}: --network lets in the computer that --share names, but {} {why}. Give --share the number address that browser-share printed, or name the \
                 computers to let in: --network 192.168.1.10.",
                named(host)
            ))
        }
    }
}

/// The listed computers for a printed line: their addresses, and "that computer" or "those computers".
pub fn who(peers: &[Ipv4Addr]) -> (String, &'static str) {
    let listed = peers.iter().map(ToString::to_string).collect::<Vec<_>>().join(", ");
    (listed, if peers.len() == 1 { "that computer" } else { "those computers" })
}

/// This computer's address on the home network, for printing only. A UDP socket "connected" to an address that no computer has (192.0.2.1, kept for
/// documents) says from where the system would send. That sends nothing.
pub fn network_address() -> Option<Ipv4Addr> {
    let probe = UdpSocket::bind((EVERYWHERE, 0)).ok()?;
    probe.connect((Ipv4Addr::new(192, 0, 2, 1), 9)).ok()?;
    home_address(&probe.local_addr().ok()?.ip().to_string())
}

/// Whether a request's `Host` is one of this computer's own names with the server's own port: that keeps other web sites from reaching the server
/// through a name of theirs that points at this computer. `also`: the address the connection arrived at, for a server with `peers`.
pub fn own_host(host: Option<&str>, port: u16, also: Option<Ipv4Addr>) -> bool {
    let Some((name, sent_port)) = host.and_then(|host| host.rsplit_once(':')) else { return false };
    let name = name.to_lowercase();
    (OWN_NAMES.contains(&name.as_str()) || also.is_some_and(|also| name == also.to_string())) && sent_port == port.to_string()
}

/// Whether a POST comes from one of the server's own pages: its `Host` is the server's own, and its `Origin` is the page that the same `Host` names.
/// Both are looked at together: an `Origin` that only fits its `Host` would let `evil.example:8770` with `http://evil.example:8770` through.
pub fn own_post(host: Option<&str>, origin: Option<&str>, port: u16, also: Option<Ipv4Addr>) -> bool {
    own_host(host, port, also) && origin.and_then(|origin| origin.strip_prefix("http://")).map(str::to_lowercase) == host.map(str::to_lowercase)
}

/// Whether a program already serves `port` at `address`, found by trying to connect. Taken are: a connection accepted; one reset, as a Mac does when a
/// program's queue is full; and one not answered in time, as when a program took the port and does not listen. Any other error says nothing.
pub fn served(address: Ipv4Addr, port: u16) -> bool {
    counts_as_served(TcpStream::connect_timeout(&SocketAddr::from((address, port)), ANSWERS_WITHIN).map(|_| ()))
}

fn counts_as_served(outcome: io::Result<()>) -> bool {
    outcome.map_or_else(|error| matches!(error.kind(), ErrorKind::ConnectionReset | ErrorKind::TimedOut | ErrorKind::WouldBlock), |()| true)
}

/// How a port is taken. The standard library's way is right on a Mac and on Linux, where it lets a port be used again that is only closing. On Windows
/// another program could then take the same port as well, so `leafpeek/platform` there has a way of its own (`bind_alone`), which stands in here.
pub trait Ports: Send + Sync {
    fn listen(&self, address: SocketAddrV4) -> io::Result<TcpListener>;

    /// Whether two programs can hold the same port, one at 127.0.0.1 and one at all addresses, so that a served one has to be looked for first.
    fn can_be_shared(&self) -> bool;
}

/// For a Mac and Linux. On Windows there is none, so that no server can take its port this way there by mistake.
#[cfg(not(windows))]
pub struct Shared;

#[cfg(not(windows))]
impl Ports for Shared {
    fn listen(&self, address: SocketAddrV4) -> io::Result<TcpListener> {
        TcpListener::bind(address)
    }

    fn can_be_shared(&self) -> bool {
        true
    }
}

/// Takes `port` at `address`, unless another program serves it: at 127.0.0.1, or for a server on every address also at `own`, this computer's address
/// on the home network. Two that start at the same moment can still both find it free.
pub fn listen(ports: &dyn Ports, address: Ipv4Addr, port: u16, own: Option<Ipv4Addr>) -> io::Result<TcpListener> {
    if port != 0 && ports.can_be_shared() && (served(HERE, port) || own.is_some_and(|own| served(own, port))) {
        return Err(ErrorKind::AddrInUse.into());
    }
    ports.listen(SocketAddrV4::new(address, port))
}

/// From where a request came, and where it arrived.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Place {
    /// The server's own.
    pub port: u16,
    /// Whether it comes from this computer: from the connection's own address, never from a header.
    pub here: bool,
    /// The address of this computer that it arrived at, for a server with `peers`; that is then one of its own names.
    pub also: Option<Ipv4Addr>,
}

/// What a server answers with. Each request has a thread of its own.
pub trait Site: Send + Sync {
    /// `body` reads the request's body, which has not been read: at most so many bytes, fewer when the connection ends. An error ends the connection
    /// without an answer. A method nobody answers gives None.
    fn answer(&self, request: &Request, place: Place, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Option<Answer>>;
}

/// A server that has its port, and answers nothing until `start`.
pub struct QuietServer {
    listener: TcpListener,
    port: u16,
    peers: Vec<Ipv4Addr>,
    pub idle: Duration,
}

impl QuietServer {
    /// On this computer only, or with `peers` on every address, for those as well. The error says that the port cannot be used.
    pub fn bound(ports: &dyn Ports, port: u16, peers: Vec<Ipv4Addr>) -> io::Result<Self> {
        let everywhere = !peers.is_empty();
        let own = if everywhere && port != 0 { network_address() } else { None };
        Self::on(listen(ports, if everywhere { EVERYWHERE } else { HERE }, port, own)?, peers)
    }

    /// The same with a port that is taken already.
    pub fn on(listener: TcpListener, peers: Vec<Ipv4Addr>) -> io::Result<Self> {
        let port = listener.local_addr()?.port();
        Ok(Self { listener, port, peers, idle: IDLE })
    }

    pub fn port(&self) -> u16 {
        self.port
    }

    pub fn peers(&self) -> &[Ipv4Addr] {
        &self.peers
    }

    /// Answers for `site` from now on, on threads of its own.
    pub fn start(self, site: Arc<dyn Site>) -> io::Result<Serving> {
        let (stopping, port) = (Arc::new(AtomicBool::new(false)), self.port);
        let end = Arc::clone(&stopping);
        let thread = thread::Builder::new().name("leafpeek pages".to_string()).spawn(move || self.serve(&site, &end))?;
        Ok(Serving { port, stopping, thread: Mutex::new(Some(thread)) })
    }

    fn serve(self, site: &Arc<dyn Site>, stopping: &AtomicBool) {
        let server = Arc::new(self);
        while !stopping.load(Ordering::Acquire) {
            let Ok((connection, from)) = server.listener.accept() else { continue }; // one that ended before it was taken
            if stopping.load(Ordering::Acquire) || !server.lets_in(from) {
                continue; // closed unanswered
            }
            let (server, site) = (Arc::clone(&server), Arc::clone(site));
            // Without a thread there is no answer. Whoever goes away in the middle of one is no error either.
            let _ = thread::Builder::new().name("leafpeek page".to_string()).spawn(move || server.handle(&connection, from, &*site));
        }
    }

    fn lets_in(&self, from: SocketAddr) -> bool {
        matches!(from, SocketAddr::V4(from) if from.ip().is_loopback() || self.peers.contains(from.ip()))
    }

    fn handle(&self, connection: &TcpStream, from: SocketAddr, site: &dyn Site) -> io::Result<()> {
        connection.set_read_timeout(Some(self.idle))?;
        let also = if self.peers.is_empty() { None } else { connection.local_addr().ok() };
        let also = also.and_then(|also| if let SocketAddr::V4(also) = also { Some(*also.ip()) } else { None });
        let place = Place { port: self.port, here: from.ip().is_loopback(), also };
        if let Some(answer) = answered(&mut BufReader::new(connection), place, site)? {
            sending::write_all(connection, &answer, self.idle)?;
        }
        connection.shutdown(Shutdown::Write)
    }
}

/// The bytes that answer what comes from `from`; None when the connection is to end without a word.
pub fn answered(from: &mut impl io::BufRead, place: Place, site: &dyn Site) -> io::Result<Option<Vec<u8>>> {
    let request = match http::request(from) {
        Ok(request) => request,
        Err(NoRequest::Silent) => return Ok(None),
        Err(NoRequest::Refused(status)) => return Ok(Some(Answer::refused(status).written(None))),
    };
    let mut body = |length: usize| {
        let mut found = Vec::new();
        from.take(length as u64).read_to_end(&mut found)?;
        Ok(found)
    };
    let answer = site.answer(&request, place, &mut body)?.unwrap_or_else(|| Answer::refused(501));
    Ok(Some(answer.written(Some(&request))))
}

/// A server that answers.
pub struct Serving {
    port: u16,
    stopping: Arc<AtomicBool>,
    thread: Mutex<Option<JoinHandle<()>>>,
}

impl Serving {
    pub fn port(&self) -> u16 {
        self.port
    }

    /// Takes no connection any more, and gives the port back. Answers that are being given go on.
    pub fn stop(&self) {
        self.stopping.store(true, Ordering::Release);
        // The thread waits for a connection, so it gets one
        let knocked = TcpStream::connect_timeout(&SocketAddr::from((HERE, self.port)), ANSWERS_WITHIN).is_ok();
        if let Some(thread) = self.thread.lock().unwrap_or_else(PoisonError::into_inner).take().filter(|_| knocked) {
            let _ = thread.join(); // it returns nothing
        }
    }
}

#[cfg(test)]
mod tests {
    use std::io::{self, Error, ErrorKind};

    use std::net::{Ipv4Addr, SocketAddr, SocketAddrV4, TcpListener};
    use std::sync::Mutex;

    use super::{EVERYWHERE, HERE, Ports, QuietServer, counts_as_served, home_address, network_address};

    /// Notes at which address a port is asked for, and takes it at this computer's own: a Mac may ask its user about a program that listens on all.
    struct Asked(Mutex<Vec<Ipv4Addr>>);

    impl Ports for Asked {
        #[allow(clippy::unwrap_used)]
        fn listen(&self, address: SocketAddrV4) -> io::Result<TcpListener> {
            self.0.lock().unwrap().push(*address.ip());
            TcpListener::bind((HERE, address.port()))
        }

        fn can_be_shared(&self) -> bool {
            true
        }
    }

    #[test]
    fn what_counts_as_served() {
        assert!(counts_as_served(Ok(())));
        for (kind, taken) in [(ErrorKind::ConnectionReset, true), (ErrorKind::TimedOut, true), (ErrorKind::ConnectionRefused, false), (ErrorKind::HostUnreachable, false)] {
            assert_eq!(counts_as_served(Err(Error::from(kind))), taken, "{kind}");
        }
    }

    #[test]
    #[allow(clippy::unwrap_used)]
    fn only_this_computer_and_those_listed_get_in() {
        let listed = Ipv4Addr::new(192, 168, 1, 30);
        let asked = Asked(Mutex::default());
        let (alone, open) = (QuietServer::bound(&asked, 0, Vec::new()).unwrap(), QuietServer::bound(&asked, 0, vec![listed]).unwrap());
        assert_eq!(*asked.0.lock().unwrap(), [HERE, EVERYWHERE]);
        let lets_in = |from: &str| [&alone, &open].map(|server| server.lets_in(SocketAddr::new(from.parse().unwrap(), 50_000)));
        assert_eq!((lets_in("127.0.0.1"), lets_in("127.0.0.2"), lets_in("192.168.1.30")), ([true, true], [true, true], [false, true]));
        for other in ["192.168.1.31", "10.0.0.5", "8.8.8.8", "::1", "::ffff:127.0.0.1", "::ffff:192.168.1.30"] {
            assert_eq!(lets_in(other), [false, false], "{other}");
        }
    }

    #[test]
    fn the_network_address_is_one_that_a_list_could_hold() {
        assert!(network_address().is_none_or(|found| home_address(&found.to_string()) == Some(found)));
    }
}
