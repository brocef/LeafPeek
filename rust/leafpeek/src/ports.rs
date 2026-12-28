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
    let other = port.checked_add(1).unwrap_or(port - 1);
    // Where LeafPeek itself found the port served, the error has no number of the system's, and Rust words of its own
    let found_served = error.kind() == io::ErrorKind::AddrInUse && error.raw_os_error().is_none();
    let why = if found_served { "Address already in use".to_owned() } else { files::reason(error) };
    format!(
        "{what} on port {port}: {why}. Another program is using it. If it is another LeafPeek, shut that one down first. If it is another program, start with --port and another number, for example --port {other}."
    )
}
