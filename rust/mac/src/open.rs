//! Opens an address in the player's browser, by the system's own program `/usr/bin/open`. It is the only program that this package starts, and nothing else here
//! may start one.
//!
//! The program is a constant, the address is its only word, and no shell stands between. Which addresses may be opened is for the caller to decide.

use std::io;
use std::process::{Command, Output, Stdio};
use std::sync::mpsc::{self, Receiver, RecvTimeoutError};
use std::thread;
use std::time::Duration;

const OPEN: &str = "/usr/bin/open";
/// How long its answer is waited for. A program that takes longer is left running, and counts as one that worked.
const WAIT: Duration = Duration::from_secs(10);

/// Opens the address, and says why that failed. It takes up to 10 seconds, so whoever draws calls it on another thread.
pub fn open_address(address: &str) -> io::Result<()> {
    if is_option(address) {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "this is no address"));
    }
    let (done, answer) = mpsc::channel();
    let mut open = Command::new(OPEN);
    open.arg(address).stdin(Stdio::null());
    thread::Builder::new().name("leafpeek opening".to_owned()).spawn(move || {
        let _ = done.send(open.output()); // nobody listens any more when the time was over
    })?;
    told(&answer, WAIT)
}

/// Whether `open` would take this word for one of its options, some of which start any program, or for nothing at all.
fn is_option(word: &str) -> bool {
    word.is_empty() || word.starts_with('-')
}

/// What the program's answer means.
fn told(answer: &Receiver<io::Result<Output>>, wait: Duration) -> io::Result<()> {
    let output = match answer.recv_timeout(wait) {
        Ok(output) => output?,
        Err(RecvTimeoutError::Timeout) => return Ok(()),
        Err(RecvTimeoutError::Disconnected) => return Err(io::Error::other("the answer of open was lost")),
    };
    if output.status.success() {
        return Ok(());
    }
    let printed = String::from_utf8_lossy(&output.stderr);
    let first = printed.lines().map(str::trim).find(|line| !line.is_empty());
    Err(io::Error::other(first.map_or_else(|| format!("open stopped: {}", output.status), str::to_owned)))
}

#[cfg(test)]
mod tests {
    use std::os::unix::process::ExitStatusExt;
    use std::process::ExitStatus;

    use super::*;

    /// What is said when the program ends with this code and has printed this.
    fn said(code: i32, printed: &str) -> Result<(), String> {
        let (done, answer) = mpsc::channel();
        let output = Output { status: ExitStatus::from_raw(code << 8), stdout: Vec::new(), stderr: printed.as_bytes().to_vec() };
        done.send(Ok(output)).map_err(|error| error.to_string())?;
        told(&answer, Duration::from_secs(10)).map_err(|error| error.to_string())
    }

    /// The real program is asked, which opens nothing for a file that is not there.
    #[test]
    fn a_file_that_is_not_there_is_an_error_with_the_system_s_words() {
        // A shell would make something else of these signs, and more than one word.
        let file = std::env::temp_dir().join(format!("leafpeek no such file $HOME 'x' {}.html", std::process::id()));
        let file = file.to_string_lossy();
        let why = open_address(&file).map_err(|error| error.to_string());
        assert!(why.as_ref().is_err_and(|why| why.contains(&*file)), "{why:?}");
    }

    #[test]
    fn a_word_that_open_would_take_for_an_option_is_not_handed_to_it() {
        assert!(["", "-", "-R", "-aCalculator", "--args"].into_iter().all(is_option));
        assert!(!["https://leafpeek.app", "/a folder/overlay-join.html"].into_iter().any(is_option));
        // No option of `open`: it would only complain, should this word reach it one day.
        assert_eq!(open_address("--leafpeek-no-such-option").map_err(|error| error.kind()), Err(io::ErrorKind::InvalidInput));
    }

    #[test]
    fn a_failure_is_told_by_the_first_line_that_was_printed_or_by_the_code() {
        assert_eq!(said(0, "a warning"), Ok(()));
        assert_eq!(said(1, "\n  It does not exist.  \nmore\n"), Err("It does not exist.".to_owned()));
        assert_eq!(said(3, " \n"), Err("open stopped: exit status: 3".to_owned()));
    }

    #[test]
    fn a_program_that_never_answers_holds_nobody_up_and_a_lost_answer_is_an_error() {
        let (done, answer) = mpsc::channel();
        assert!(told(&answer, Duration::from_millis(1)).is_ok());
        drop(done);
        assert!(told(&answer, Duration::from_secs(10)).is_err());
    }
}
