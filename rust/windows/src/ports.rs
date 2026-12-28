//! Taking a port for one program alone. On Windows another program can otherwise take the same port as well, and nobody knows then who gets a
//! connection. Follows `bind_alone` in `leafpeek/platform/__init__.py`.

use std::io;
use std::net::{SocketAddrV4, TcpListener};
use std::os::windows::io::{FromRawSocket, RawSocket};

use windows::Win32::Networking::WinSock::{
    AF_INET, IN_ADDR, IPPROTO_TCP, SO_EXCLUSIVEADDRUSE, SOCK_STREAM, SOCKADDR, SOCKADDR_IN, SOL_SOCKET, WSA_FLAG_NO_HANDLE_INHERIT, WSA_FLAG_OVERLAPPED, WSADATA, WSAGetLastError,
    WSASocketW, WSAStartup, bind, listen, setsockopt,
};

/// How many connections may wait to be taken, as Rust's own library has it.
const WAITING: i32 = 128;

/// Listens at this address. An error (`AddrInUse`) when another program listens at the same address and port, and another one when a program holds the port
/// alone at every address. Beside a program that listens at every address in the ordinary way, Windows still gives 127.0.0.1, as to Python's.
pub fn listen_alone(address: SocketAddrV4) -> io::Result<TcpListener> {
    let mut told = WSADATA::default();
    // SAFETY: `told` is a place of the right type. It may be called again and again; it is never undone, since LeafPeek uses the network until it ends.
    let failed = unsafe { WSAStartup(0x0202, &mut told) };
    if failed != 0 {
        return Err(io::Error::from_raw_os_error(failed));
    }
    // SAFETY: the call takes numbers alone. The socket is given to no program that LeafPeek starts.
    let socket = unsafe { WSASocketW(AF_INET.0.into(), SOCK_STREAM.0, IPPROTO_TCP.0, None, 0, WSA_FLAG_OVERLAPPED | WSA_FLAG_NO_HANDLE_INHERIT) }?;
    // SAFETY: the socket was made just now and belongs to nobody else. From here on it is closed with `listener`, whatever fails.
    let listener = unsafe { TcpListener::from_raw_socket(socket.0 as RawSocket) };
    let alone = 1_i32.to_ne_bytes();
    let place = SOCKADDR_IN {
        sin_family: AF_INET,
        sin_port: address.port().to_be(),
        sin_addr: IN_ADDR { S_un: windows::Win32::Networking::WinSock::IN_ADDR_0 { S_addr: u32::from_ne_bytes(address.ip().octets()) } },
        sin_zero: [0; 8],
    };
    // SAFETY: the socket is open, and `alone` and `place` live until the calls are over, which read as many bytes as they are told.
    unsafe {
        done(setsockopt(socket, SOL_SOCKET, SO_EXCLUSIVEADDRUSE, Some(&alone)))?;
        done(bind(socket, (&raw const place).cast::<SOCKADDR>(), size_of::<SOCKADDR_IN>() as i32))?;
        done(listen(socket, WAITING))?;
    }
    Ok(listener)
}

fn done(result: i32) -> io::Result<()> {
    // SAFETY: the call reads the number of this thread's last error.
    if result == 0 { Ok(()) } else { Err(io::Error::from_raw_os_error(unsafe { WSAGetLastError() }.0)) }
}
