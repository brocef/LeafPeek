//! Reading from and writing to a connection within a time.

use std::io::{self, ErrorKind, Read, Write};
use std::net::TcpStream;
use std::time::{Duration, Instant};

/// Bytes handed to the system at once. Of more, a Mac takes as much as it has room for and waits again for the rest, each time for the whole limit.
const PART: usize = 2048;

/// Writes all of it, or fails when that takes longer than `within`. A socket's own limit begins anew with every part that is taken, so it alone
/// would let a slow reader hold a thread for good.
pub fn write_all(mut stream: &TcpStream, mut bytes: &[u8], within: Duration) -> io::Result<()> {
    let until = Instant::now() + within;
    while !bytes.is_empty() {
        let left = until.saturating_duration_since(Instant::now());
        if left.is_zero() {
            return Err(ErrorKind::TimedOut.into());
        }
        stream.set_write_timeout(Some(left))?;
        match stream.write(bytes.get(..PART).unwrap_or(bytes)) {
            Ok(0) => return Err(ErrorKind::WriteZero.into()),
            Ok(count) => bytes = bytes.get(count..).unwrap_or_default(),
            Err(error) if error.kind() == ErrorKind::Interrupted => {}
            Err(error) => return Err(error),
        }
    }
    Ok(())
}

/// Reads and drops what still comes, until the other side closes its end: at most `most` bytes, and for no longer than `within` in all, however often something comes.
pub fn read_off(mut stream: &TcpStream, mut most: usize, within: Duration) -> io::Result<()> {
    let until = Instant::now() + within;
    let mut dropped = vec![0; 1 << 16];
    while most > 0 {
        let left = until.saturating_duration_since(Instant::now());
        if left.is_zero() {
            break;
        }
        stream.set_read_timeout(Some(left))?;
        match stream.read(&mut dropped) {
            Ok(0) => break,
            Ok(count) => most = most.saturating_sub(count),
            Err(error) if error.kind() == ErrorKind::Interrupted => {}
            Err(error) => return Err(error),
        }
    }
    Ok(())
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use std::io::{self, ErrorKind};
    use std::net::{Ipv4Addr, TcpListener, TcpStream};
    use std::thread;
    use std::time::Duration;

    /// The reader takes all that comes as fast as it can, so each part goes out in time, but not all of them together.
    #[test]
    fn the_time_is_for_all_of_it_and_not_for_each_part() {
        let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
        let mut reader = TcpStream::connect(listener.local_addr().unwrap()).unwrap();
        let (writer, _) = listener.accept().unwrap();
        let reads = thread::spawn(move || io::copy(&mut reader, &mut io::sink()));
        let error = super::write_all(&writer, &vec![0; 256 << 20], Duration::from_millis(5)).unwrap_err();
        assert!(matches!(error.kind(), ErrorKind::TimedOut | ErrorKind::WouldBlock), "{error}");
        drop(writer);
        assert!(reads.join().unwrap().unwrap() < 256 << 20);
    }
}
