//! What is said of a port that a command cannot use. Follows `leafpeek/tools/ports.py`.

use std::io;

/// How the servers take their ports on this system.
#[cfg(not(windows))]
pub use server::quiet_server::Shared as Own;

/// How the servers take their ports on Windows: each alone, so that no other program can take the same port as well.
#[cfg(windows)]
pub struct Own;

#[cfg(windows)]
impl server::quiet_server::Ports for Own {
    fn listen(&self, address: std::net::SocketAddrV4) -> io::Result<std::net::TcpListener> {
        leafpeek_windows::ports::listen_alone(address)
    }

    fn can_be_shared(&self) -> bool {
        false
    }
}

/// The port, or the line to print for a number that no port has.
pub fn checked(port: i128, what: &str, default: u16) -> Result<u16, String> {
    u16::try_from(port)
        .map_err(|_| format!("{what} on port {port}: a port is a number from 0 to {}; start with --port and another number, for example --port {default}.", u16::MAX))
}

/// The line for a port that could not be taken. It suggests the next one, or for the highest the one below.
pub fn in_use(port: u16, what: &str, error: &io::Error) -> String {
    let other = if port < u16::MAX { port + 1 } else { port - 1 };
    // Where LeafPeek itself found the port served, the error has no number of the system's, and Rust words of its own
    let found_served = error.kind() == io::ErrorKind::AddrInUse && error.raw_os_error().is_none();
    let why = if found_served { "Address already in use".to_owned() } else { files::reason(error) };
    format!(
        "{what} on port {port}: {why}. Another program is using it. If it is another LeafPeek, shut that one down first. If it is another program, start with --port and another number, for example --port {other}."
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Follows `tests/test_ports.py`.
    #[test]
    fn a_port_in_use_suggests_one_that_exists() {
        let taken = || io::Error::from(io::ErrorKind::AddrInUse); // as the servers say it that found the port served
        for (port, other) in [(8770, 8771), (65534, 65535), (65535, 65534), (0, 1)] {
            let line = in_use(port, "LeafPeek cannot show its page", &taken());
            assert!(line.starts_with(&format!("LeafPeek cannot show its page on port {port}: Address already in use. ")), "{line}");
            assert!(line.ends_with(&format!(" --port and another number, for example --port {other}.")) && !line.contains('\n'), "{line}");
        }
    }

    #[test]
    fn a_port_that_the_system_refuses_has_the_system_s_reason() {
        let number = if cfg!(windows) { 10013 } else { 13 }; // the player may not take it
        let line = in_use(80, "LeafPeek cannot show its page", &io::Error::from_raw_os_error(number));
        assert!(!line.contains("already in use") && !line.contains("os error"), "{line}");
    }

    #[test]
    fn a_number_that_no_port_has_is_refused() {
        assert_eq!([0, 65535].map(|port| checked(port, "x", 8770)), [Ok(0), Ok(65535)]);
        for port in [-1, 65536] {
            assert!(checked(port, "x", 8770).is_err_and(|line| line.contains("from 0 to 65535") && line.ends_with("--port 8770.")));
        }
    }
}
