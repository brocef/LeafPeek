//! Starting programs, and being asked to stop, on macOS and Linux. Follows `leafpeek/platform/posix.py`, and `handle_once` in `base.py`.
//!
//! A program is started as the leader of a new process group: a set of processes that one signal ends together. The terminal's Ctrl+C then reaches LeafPeek
//! alone, which says goodbye to its plugins itself.
//!
//! **Nothing here may copy LeafPeek's own process** (`fork`), as Rust does for a program with `pre_exec`, or whose file it has to look for in another `PATH`
//! (`first_started` looks for it instead).
//! Such a copy has only the one thread that asked for it. On a Mac, if another thread was just setting up a part of the system's library, the copy
//! finds that half done and macOS ends it, before the program has begun: 3 of 49 starts lost a plugin so (2026-12-28). Otherwise Rust asks the
//! system for the new program directly (`posix_spawn`), and no copy is made.

use std::ffi::{OsStr, OsString};
use std::fs::File;
use std::io;
use std::os::fd::{AsFd, AsRawFd, OwnedFd};
use std::os::unix::ffi::OsStrExt;
use std::os::unix::process::{CommandExt, ExitStatusExt};
use std::path::Path;
use std::process::Command;
use std::ptr;
use std::sync::atomic::{AtomicBool, AtomicPtr, Ordering};
use std::sync::{Mutex, MutexGuard, PoisonError};
use std::thread;
use std::time::{Duration, Instant};

use system::{Child, CommandLine, DETACHED, Input, Output, Processes, Program, StopRequests};

/// How long `wait` sleeps between two looks: the first time, and at most. It doubles each time, as in Python's `subprocess`.
const LOOKS: (Duration, Duration) = (Duration::from_millis(1), Duration::from_millis(50));

/// On a Mac, how long `end_all` signals a group again and again, and the pause between two signals.
const AGAIN: (Duration, Duration) = (Duration::from_secs(1), Duration::from_millis(1));

pub struct PosixProcesses;

impl Processes for PosixProcesses {
    fn start(&self, program: Program) -> io::Result<Box<dyn Child>> {
        let Program { command, folder, environment, input, output, errors, stoppable, detached } = program;
        if detached && stoppable {
            return Err(wrong("a detached program cannot be stoppable"));
        }
        let CommandLine::Words(words) = command else {
            return Err(wrong("a command as one string is only for Windows; give its words as a list"));
        };
        let (name, arguments) = words.split_first().ok_or_else(|| wrong("a command needs at least the program's name"))?;
        let mut pipes = Pipes::default();
        let input = match input {
            Input::Shared => None,
            Input::Nothing => Some(File::open("/dev/null")?),
            Input::File(file) => Some(file),
            Input::Pipe => {
                let (reader, writer) = io::pipe()?;
                pipes.input = Some(OwnedFd::from(writer).into());
                Some(OwnedFd::from(reader).into())
            }
        };
        let output = match output {
            Output::Shared => io::stdout().as_fd().try_clone_to_owned()?.into(),
            other => file_for(other, &mut pipes.output)?,
        };
        let errors = match errors {
            Output::Shared => None,
            Output::WithOutput => Some(output.try_clone()?),
            other => Some(file_for(other, &mut pipes.errors)?),
        };
        let started = first_started(name, folder.as_deref(), environment.as_deref(), |file| {
            let mut command = Command::new(file);
            command.arg0(name).args(arguments).process_group(0).stdout(output.try_clone()?);
            if let Some(folder) = &folder {
                command.current_dir(folder);
            }
            if let Some(environment) = &environment {
                command.env_clear().envs(environment.iter().map(|(variable, value)| (variable, value)));
            }
            if let Some(input) = &input {
                command.stdin(input.try_clone()?);
            }
            if let Some(errors) = &errors {
                command.stderr(errors.try_clone()?);
            }
            command.spawn()
        })?;
        Ok(Box::new(PosixChild { id: started.id(), stoppable, detached, state: Mutex::new(State { program: started, code: None }), pipes: Mutex::new(pipes) }))
    }
}

/// Starts the first file of this name that the system can start, looked for as the system's own search (`execvp`) does: from the new program's folder, and in
/// the `PATH` that it is given. `start` gets the file's whole path and tries it, so the system itself says what this player may run. What is no program, or lacks
/// the program that its first line names, is passed over. If nothing was started, the error is the one that the system's search gives.
fn first_started<T>(name: &OsStr, folder: Option<&Path>, environment: Option<&[(OsString, OsString)]>, start: impl Fn(&Path) -> io::Result<T>) -> io::Result<T> {
    let from = |place: &Path| std::path::absolute(folder.map_or_else(|| place.to_owned(), |folder| folder.join(place)));
    if name.is_empty() {
        return Err(io::Error::from_raw_os_error(libc::ENOENT));
    }
    // A name with a 0 in it is refused by `start`
    if name.as_bytes().iter().any(|letter| matches!(letter, b'/' | 0)) {
        return start(&from(Path::new(name))?);
    }
    let path = match environment {
        Some(environment) => environment.iter().rev().find(|(variable, _)| variable == "PATH").map(|(_, path)| path.clone()),
        None => std::env::var_os("PATH"),
    };
    let path = path.unwrap_or_else(|| "/usr/bin:/bin".into());
    let mut why = libc::ENOENT;
    for file in std::env::split_paths(&path).filter_map(|place| from(&place.join(name)).ok()).filter(|file| file.metadata().is_ok()) {
        match start(&file) {
            Err(error) if error.raw_os_error() == Some(libc::ENOENT) => {}
            Err(error) if error.raw_os_error() == Some(libc::EACCES) => why = libc::EACCES,
            other => return other,
        }
    }
    Err(io::Error::from_raw_os_error(why))
}

fn wrong(why: &str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidInput, why)
}

/// The file that a program's output goes to. LeafPeek's end of a pipe is put into `end`.
fn file_for(output: Output, end: &mut Option<File>) -> io::Result<File> {
    match output {
        Output::File(file) => Ok(file),
        Output::Nothing => File::options().write(true).open("/dev/null"),
        Output::Pipe => {
            let (reader, writer) = io::pipe()?;
            *end = Some(OwnedFd::from(reader).into());
            Ok(OwnedFd::from(writer).into())
        }
        Output::Shared | Output::WithOutput => Err(wrong("only a program's errors can go where its output goes")),
    }
}

#[derive(Default)]
struct Pipes {
    input: Option<File>,
    output: Option<File>,
    errors: Option<File>,
}

struct State {
    program: std::process::Child,
    /// The exit code, once collected.
    code: Option<i32>,
}

impl State {
    /// Collects the exit code if the program has ended. When something else collected it, nobody knows the code; Python then says 0.
    fn look(&mut self) -> io::Result<Option<i32>> {
        if self.code.is_none() {
            self.code = match self.program.try_wait() {
                Ok(ended) => ended.map(|status| status.code().unwrap_or_else(|| -status.signal().unwrap_or(0))),
                Err(error) if error.raw_os_error() == Some(libc::ECHILD) => Some(0),
                Err(error) => return Err(error),
            };
        }
        Ok(self.code)
    }

    /// Whether the program has ended, without collecting its exit code. Until that is collected its number, and so that of its group, stays its own. An
    /// error when something else collected it.
    fn ended(&self) -> io::Result<bool> {
        loop {
            // SAFETY: a `siginfo_t` is numbers and addresses, for all of which 0 is a value.
            let mut told: libc::siginfo_t = unsafe { std::mem::zeroed() };
            // SAFETY: `told` is a place of the right type that lives until the call is over, and the call writes nowhere else.
            let result = unsafe { libc::waitid(libc::P_PID, self.program.id(), &mut told, libc::WEXITED | libc::WNOHANG | libc::WNOWAIT) };
            if result == 0 {
                // SAFETY: the call succeeded, so it wrote the number of the program that ended, or left the 0 that stood there.
                return Ok(unsafe { told.si_pid() } != 0);
            }
            let error = io::Error::last_os_error();
            if error.kind() != io::ErrorKind::Interrupted {
                return Err(error);
            }
        }
    }

    /// The program's number as the system's calls take it, which is also that of its group.
    fn number(&self) -> libc::pid_t {
        self.program.id() as libc::pid_t
    }
}

struct PosixChild {
    id: u32,
    stoppable: bool,
    detached: bool,
    state: Mutex<State>,
    pipes: Mutex<Pipes>,
}

/// The value also when a thread crashed while it held it: nothing here is left half done.
fn held<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(PoisonError::into_inner)
}

impl Child for PosixChild {
    fn id(&self) -> u32 {
        self.id
    }

    fn take_input(&self) -> Option<File> {
        held(&self.pipes).input.take()
    }

    fn take_output(&self) -> Option<File> {
        held(&self.pipes).output.take()
    }

    fn take_errors(&self) -> Option<File> {
        held(&self.pipes).errors.take()
    }

    fn returncode(&self) -> Option<i32> {
        held(&self.state).code
    }

    fn running(&self) -> bool {
        let state = held(&self.state);
        state.code.is_none() && matches!(state.ended(), Ok(false))
    }

    fn wait(&self, timeout: Duration) -> io::Result<Option<i32>> {
        let begun = Instant::now();
        let (mut pause, longest) = LOOKS;
        loop {
            if let Some(code) = held(&self.state).look()? {
                return Ok(Some(code));
            }
            let left = timeout.saturating_sub(begun.elapsed());
            if left.is_zero() {
                return Ok(None);
            }
            thread::sleep(pause.min(left));
            pause = (2 * pause).min(longest);
        }
    }

    /// Signals the group only while the program's exit code is not collected, as the system says at this moment, so that its number cannot have been given
    /// to another group. When LeafPeek's own `wait` collected it, there is nothing to do; when something else did, nothing is signalled, and it is false.
    ///
    /// macOS can pass over a program that another one is starting at that moment, so there the group is signalled until nothing in it can be, for `AGAIN` at
    /// most. Python signals once (spec/wanted-differences.md of the Rust version). Linux passes over none, and never says that a group is empty while the
    /// ended program's exit code is not collected.
    fn end_all(&self) -> io::Result<bool> {
        if self.detached {
            return Err(wrong(DETACHED));
        }
        let state = held(&self.state); // kept, so that no other thread collects the code between the question and the signal
        if state.code.is_some() {
            return Ok(true);
        }
        if state.ended().is_err() {
            return Ok(false);
        }
        let begun = Instant::now();
        // SAFETY: the call takes two numbers and touches no memory. The group is that of a program that LeafPeek started and whose exit code is not
        // collected, as the system said just before each signal, so the number belongs to nobody else.
        while unsafe { libc::killpg(state.number(), libc::SIGKILL) } == 0 && cfg!(target_os = "macos") && begun.elapsed() < AGAIN.0 {
            thread::sleep(AGAIN.1);
            if state.ended().is_err() {
                break; // something else collected the code meanwhile
            }
        }
        Ok(true) // an error says that it ended just now; macOS says "not permitted" when only the ended program itself is left
    }

    fn ask_to_stop(&self) -> io::Result<()> {
        if self.detached {
            return Err(wrong(DETACHED));
        }
        if !self.stoppable {
            return Err(wrong("only a program started with stoppable=True can be asked to stop"));
        }
        let mut state = held(&self.state);
        if state.look()?.is_none() {
            // SAFETY: as in `end_all`, for the program alone: its exit code was not collected a moment ago, and the lock keeps it so.
            unsafe { libc::kill(state.number(), libc::SIGTERM) };
        }
        Ok(())
    }
}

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
