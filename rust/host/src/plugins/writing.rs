//! Writing into a pipe that now and then takes nothing.

use std::io::{ErrorKind, Result, Write};
use std::thread;

/// How often in a row a write may take nothing. Seen was once. It is no time to wait for a reader, and needs to be none: a pipe that is full makes the write itself wait, on Windows unless it is in the mode `PIPE_NOWAIT`, which
/// neither Node's pipes nor LeafPeek's are in, and on other systems one that does not wait gives an error and not 0. It only keeps an output that never takes anything from being asked for ever.
const NOTHING_TAKEN: u32 = 1000;

/// As `write_all`, but a write that takes nothing is tried again, where `write_all` gives up.
///
/// On Windows a write into a pipe to Node took 0 bytes and called that a success, four times from 1 to 2 January 2027, each time in the kit's tests. The one that was looked at more closely (`leafpeek-dev kit-reader`): the pipe was
/// connected, empty and not in `PIPE_NOWAIT`, and the next try took everything, 0.08 milliseconds after the first had begun. Why is not known. A guess that nobody has tested: Node waits for a pipe by reading 0 bytes, and a write
/// that meets such a read at the wrong moment is told of 0 bytes too.
pub fn write_whole(output: &mut impl Write, mut bytes: &[u8]) -> Result<()> {
    let mut nothing = 0;
    while !bytes.is_empty() {
        match output.write(bytes) {
            Ok(0) if nothing < NOTHING_TAKEN => {
                nothing += 1;
                thread::yield_now();
            }
            Ok(0) => return Err(ErrorKind::WriteZero.into()),
            Ok(many) => (bytes, nothing) = (bytes.get(many..).unwrap_or_default(), 0),
            Err(error) if error.kind() == ErrorKind::Interrupted => {}
            Err(error) => return Err(error),
        }
    }
    Ok(())
}

/// An output for the tests of this package that now and then takes nothing.
#[cfg(test)]
pub mod taking {
    use std::io::{Result, Write};

    /// Before each write that it takes, `nothing` others take nothing. And it takes 3 bytes at most.
    #[derive(Default)]
    pub struct Takes {
        pub nothing: u32,
        pub asked: u32,
        pub came: Vec<u8>,
    }

    impl Write for Takes {
        fn write(&mut self, bytes: &[u8]) -> Result<usize> {
            self.asked += 1;
            if !self.asked.is_multiple_of(self.nothing.saturating_add(1)) {
                return Ok(0);
            }
            let taken = bytes.iter().take(3);
            let many = taken.len();
            self.came.extend(taken);
            Ok(many)
        }

        fn flush(&mut self) -> Result<()> {
            Ok(())
        }
    }
}

#[cfg(test)]
mod tests {
    use super::taking::Takes;
    use super::*;

    #[test]
    fn a_write_that_takes_nothing_is_tried_again_and_no_byte_goes_twice() {
        let mut output = Takes { nothing: NOTHING_TAKEN, ..Takes::default() };
        assert!(write_whole(&mut output, b"eight by").is_ok());
        assert_eq!(output.came, b"eight by");
    }

    #[test]
    fn an_output_that_never_takes_anything_is_an_error() {
        let mut output = Takes { nothing: u32::MAX, ..Takes::default() };
        assert_eq!(write_whole(&mut output, b"eight by").map_err(|error| error.kind()), Err(ErrorKind::WriteZero));
        assert_eq!(output.asked, NOTHING_TAKEN + 1);
    }
}
