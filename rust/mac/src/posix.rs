//! Being asked to stop, and a few small questions about files and the system, on macOS and Linux. Follows `leafpeek/platform/posix.py`, and `handle_once` in
//! `base.py`. Programs are started in the package `mac-dev`, but for the one of open.rs.

use std::fs::File;
use std::io;
use std::os::fd::AsRawFd;
use std::path::Path;
use std::ptr;
use std::sync::atomic::{AtomicBool, AtomicPtr, Ordering};

use system::StopRequests;

/// Ctrl+C in the terminal, and the signal that asks a program to end.
const REQUESTS: [libc::c_int; 2] = [libc::SIGINT, libc::SIGTERM];

/// The terminal was closed. It can be said twice, by the system and by the shell, so a second one must not end a LeafPeek that is saving: after `handle` it is never
/// answered in the system's own way again. The system can send `SIGTERM` after it, as when the player logs off, so that changes nothing either from then on, until
/// `leave`. Ctrl+C still ends LeafPeek. For a program started with `nohup` it is no request at all.
const CLOSED: libc::c_int = libc::SIGHUP;

/// Where a request is noted. Null when nobody waits for one.
static ASKED: AtomicPtr<AtomicBool> = AtomicPtr::new(ptr::null_mut());

pub struct PosixStopRequests;

/// Sets what is done when the terminal was closed, unless LeafPeek was started so that it outlives its terminal.
fn answer_closed_with(what: libc::sighandler_t) -> io::Result<()> {
    // SAFETY: as in `answer_with`.
    match unsafe { libc::signal(CLOSED, what) } {
        libc::SIG_ERR => Err(io::Error::last_os_error()),
        before => {
            if before == libc::SIG_IGN {
                // SAFETY: as above.
                unsafe { libc::signal(CLOSED, libc::SIG_IGN) };
            }
            Ok(())
        }
    }
}

/// Runs in the middle of whatever the program was doing, so it only makes calls that are allowed there, and takes no lock.
extern "C" fn asked(which: libc::c_int) {
    for number in REQUESTS {
        // The system does what it always does from now on, so that a second request ends LeafPeek
        let next = if which == CLOSED && number == libc::SIGTERM { libc::SIG_IGN } else { libc::SIG_DFL };
        // SAFETY: `signal` may be called in a signal handler, and `next` is one of the system's own answers.
        unsafe { libc::signal(number, next) };
    }
    // SAFETY: as above.
    unsafe { libc::signal(CLOSED, libc::SIG_IGN) };
    // SAFETY: the address is null or that of an `AtomicBool` that lives as long as the program (`handle` takes no other).
    if let Some(asked) = unsafe { ASKED.load(Ordering::SeqCst).as_ref() } {
        asked.store(true, Ordering::SeqCst);
    }
}

fn answer_with(what: libc::sighandler_t) -> io::Result<()> {
    for number in REQUESTS {
        // SAFETY: `what` is one of the system's own answers or `asked` above, which has the form that the system calls.
        if unsafe { libc::signal(number, what) } == libc::SIG_ERR {
            return Err(io::Error::last_os_error());
        }
    }
    Ok(())
}

impl StopRequests for PosixStopRequests {
    fn handle(&self, flag: &'static AtomicBool) -> io::Result<()> {
        ASKED.store(ptr::from_ref(flag).cast_mut(), Ordering::SeqCst);
        let asked = asked as extern "C" fn(libc::c_int) as libc::sighandler_t;
        answer_with(asked)?;
        answer_closed_with(asked)
    }

    fn ignore(&self) -> io::Result<()> {
        answer_with(libc::SIG_IGN)?;
        answer_closed_with(libc::SIG_IGN)
    }

    fn leave(&self) -> io::Result<()> {
        answer_with(libc::SIG_DFL)
    }
}

/// `os.fsync` as Python calls it: what was written into the file goes to the disk. Rust's `sync_all` asks a Mac's disk for more, which some disks of a
/// network refuse.
pub fn plain_flush(file: &File) -> io::Result<()> {
    loop {
        // SAFETY: the call takes a number alone, that of a file which stays open until the call is over.
        if unsafe { libc::fsync(file.as_raw_fd()) } == 0 {
            return Ok(());
        }
        let why = io::Error::last_os_error();
        if why.kind() != io::ErrorKind::Interrupted {
            return Err(why);
        }
    }
}

/// Whether the player may not read this file, asked after reading it was refused. A file that is gone just now is not forbidden, since another program may
/// be replacing it. Follows `may_not_read` in `leafpeek/platform/__init__.py`.
pub fn may_not_read(path: &Path) -> bool {
    if readable(path) {
        return false;
    }
    match std::fs::metadata(path) {
        Err(error) if error.kind() == io::ErrorKind::NotFound => false,
        Err(_) => true,           // its folder may not be entered
        Ok(_) => !readable(path), // asked again, since it may just have come back
    }
}

fn readable(path: &Path) -> bool {
    use std::os::unix::ffi::OsStrExt;
    let Ok(path) = std::ffi::CString::new(path.as_os_str().as_bytes()) else { return false };
    // SAFETY: `path` is a text that ends in 0 and lives until the call is over, which only reads it.
    unsafe { libc::access(path.as_ptr(), libc::R_OK) == 0 }
}

/// The system's name, version and processor as a person reads them: "macOS 26.1 (arm64)". Follows `system_details`. On a system that is not a Mac it is the
/// system's name with its version, without the C library that Python adds on Linux.
pub fn system_details() -> String {
    // SAFETY: a `utsname` is texts, for which 0 is a value.
    let mut told: libc::utsname = unsafe { std::mem::zeroed() };
    // SAFETY: `told` is a place of the right type that lives until the call is over. When it fails, the texts stay empty.
    unsafe { libc::uname(&mut told) };
    let machine = text(&told.machine);
    if cfg!(target_os = "macos") { format!("macOS {} ({machine})", version()) } else { format!("{}-{} ({machine})", text(&told.sysname), text(&told.release)) }
}

/// A text of the system's, up to the 0 that ends it.
fn text(letters: &[libc::c_char]) -> String {
    let bytes: Vec<u8> = letters.iter().take_while(|&&letter| letter != 0).map(|&letter| letter as u8).collect();
    String::from_utf8_lossy(&bytes).into_owned()
}

/// The version of macOS, such as "26.1".
#[cfg(target_os = "macos")]
fn version() -> String {
    let mut letters = [0 as libc::c_char; 64];
    let mut size = size_of_val(&letters);
    // SAFETY: the name ends in 0; `letters` has `size` bytes, and the call writes no more than that and the size into places that live until it is over.
    let result = unsafe { libc::sysctlbyname(c"kern.osproductversion".as_ptr(), letters.as_mut_ptr().cast(), &mut size, ptr::null_mut(), 0) };
    if result == 0 { text(&letters) } else { String::new() }
}

#[cfg(not(target_os = "macos"))]
fn version() -> String {
    String::new()
}
