//! Taking a port of this computer, and whether another program has it. The overlay's connection with a page and the local page's server both take theirs here.

use std::io::{self, ErrorKind};
use std::net::{Ipv4Addr, SocketAddr, SocketAddrV4, TcpListener, TcpStream};
use std::time::Duration;

/// Where a server listens without `--network`: this computer only.
pub const HERE: Ipv4Addr = Ipv4Addr::LOCALHOST;
/// How long `served` waits; only a port that a program took without listening on it needs this long on a Mac.
pub const ANSWERS_WITHIN: Duration = Duration::from_secs(1);

/// Whether a program already serves `port` at 127.0.0.1, found by trying to connect. No other address can be asked for here: the overlay speaks with this computer alone.
pub fn served(port: u16) -> bool {
    counts_as_served(TcpStream::connect_timeout(&SocketAddr::from((HERE, port)), ANSWERS_WITHIN).map(|_| ()))
}

/// Taken are: a connection accepted; one reset, as a Mac does when a program's queue is full; and one not answered in time, as when a program took the port and does
/// not listen. Any other error says nothing.
pub fn counts_as_served(outcome: io::Result<()>) -> bool {
    outcome.map_or_else(|error| matches!(error.kind(), ErrorKind::ConnectionReset | ErrorKind::TimedOut | ErrorKind::WouldBlock), |()| true)
}

/// How a port is taken. The standard library's way is right on a Mac and on Linux, where it lets a port be used again that is only closing. On Windows
/// another program could then take the same port as well, so `leafpeek/platform` there has a way of its own (`bind_alone`), which stands in here.
pub trait Ports: Send + Sync {
    fn listen(&self, address: SocketAddrV4) -> io::Result<TcpListener>;

    /// Whether two programs can hold the same port, one at 127.0.0.1 and one at all addresses, so that a served one has to be looked for first.
    fn can_be_shared(&self) -> bool;

    /// Whether a program serves the port at 127.0.0.1. Only a test answers it otherwise.
    fn served(&self, port: u16) -> bool {
        served(port)
    }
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

/// Takes `port` at `address`, unless another program serves it at 127.0.0.1. Two that start at the same moment can still both find it free.
pub fn listen(ports: &dyn Ports, address: Ipv4Addr, port: u16) -> io::Result<TcpListener> {
    if port != 0 && ports.can_be_shared() && ports.served(port) {
        return Err(ErrorKind::AddrInUse.into());
    }
    ports.listen(SocketAddrV4::new(address, port))
}

#[cfg(test)]
mod tests {
    use std::io::{self, Error, ErrorKind};
    use std::net::{SocketAddrV4, TcpListener};
    use std::sync::Mutex;

    use super::{HERE, Ports, counts_as_served, listen};

    #[test]
    fn what_counts_as_served() {
        assert!(counts_as_served(Ok(())));
        for (kind, taken) in [(ErrorKind::ConnectionReset, true), (ErrorKind::TimedOut, true), (ErrorKind::ConnectionRefused, false), (ErrorKind::HostUnreachable, false)] {
            assert_eq!(counts_as_served(Err(Error::from(kind))), taken, "{kind}");
        }
    }

    /// A system on which every port is served, whoever asks. It notes that it was asked.
    struct AllServed {
        shared: bool,
        asked: Mutex<bool>,
    }

    impl Ports for AllServed {
        fn listen(&self, _: SocketAddrV4) -> io::Result<TcpListener> {
            TcpListener::bind((HERE, 0))
        }

        fn can_be_shared(&self) -> bool {
            self.shared
        }

        #[allow(clippy::unwrap_used)]
        fn served(&self, _: u16) -> bool {
            *self.asked.lock().unwrap() = true;
            true
        }
    }

    /// What a Mac and Linux really do with the address: the port is open at 127.0.0.1 and at no other. On Windows `listen_alone` has a test of its own.
    #[cfg(not(windows))]
    #[test]
    #[allow(clippy::unwrap_used)]
    fn a_port_that_is_taken_here_is_open_at_127_0_0_1() {
        let listener = listen(&super::Shared, HERE, 0).unwrap();
        assert_eq!(listener.local_addr().unwrap().ip().to_string(), "127.0.0.1");
    }

    /// Where no two programs can hold one port, as on Windows, and where the system chooses a free one, which is port 0.
    #[test]
    #[allow(clippy::unwrap_used)]
    fn a_served_port_is_not_looked_for_where_that_says_nothing() {
        for (shared, port, looked) in [(false, 8770, false), (true, 0, false), (true, 8770, true)] {
            let ports = AllServed { shared, asked: Mutex::default() };
            assert_eq!(listen(&ports, HERE, port).is_err(), looked);
            assert_eq!(*ports.asked.lock().unwrap(), looked, "{shared}, {port}");
        }
    }
}
