//! How the overlay takes its port on Windows: alone, so that no other program can take the same port as well. The connection itself is the package `link`'s.

use std::io;
use std::net::{SocketAddrV4, TcpListener};

pub struct Own;

impl link::port::Ports for Own {
    fn listen(&self, address: SocketAddrV4) -> io::Result<TcpListener> {
        leafpeek_windows::ports::listen_alone(address)
    }

    fn can_be_shared(&self) -> bool {
        false
    }
}
