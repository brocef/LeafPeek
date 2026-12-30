//! Starting programs, and being asked to stop. Follows `leafpeek/platform/win/processes.py`, whose first lines tell what was measured.
//!
//! Each program goes into a job of its own. It runs for a moment before it is in there, which is accepted. One that is not stoppable (a plugin) has no
//! console, so no Ctrl+C reaches it. A stoppable one shares LeafPeek's console, in a group of its own, so that it can be sent Ctrl+Break.

use std::ffi::c_void;
use std::fs::File;
use std::io;
use std::os::windows::io::{AsHandle, AsRawHandle, OwnedHandle};
use std::os::windows::process::CommandExt;
use std::process::{Command, Stdio};
use std::sync::Mutex;
use std::sync::atomic::{AtomicPtr, AtomicU8, Ordering};
use std::time::{Duration, Instant};
use std::{ptr, sync::atomic::AtomicBool};

use system::{Child, CommandLine, DETACHED, Input, Output, Processes, Program, StopRequests};
use windows::Win32::Foundation::{ERROR_ACCESS_DENIED, HANDLE, WAIT_OBJECT_0};
use windows::Win32::System::Console::{CTRL_BREAK_EVENT, CTRL_C_EVENT, GenerateConsoleCtrlEvent, SetConsoleCtrlHandler};
use windows::Win32::System::Threading::{CREATE_BREAKAWAY_FROM_JOB, CREATE_NEW_PROCESS_GROUP, CREATE_NO_WINDOW, DETACHED_PROCESS, WaitForSingleObject};
use windows::core::BOOL;

use crate::grab::held;
use crate::jobs::Job;
use crate::own;

pub struct WinProcesses;

impl Processes for WinProcesses {
    /// A detached program leaves the job that LeafPeek itself may be in. When that job does not allow it, it is started within: it then ends with that job.
    fn start(&self, program: Program) -> io::Result<Box<dyn Child>> {
        Ok(Box::new(start_in(Job::new, program)?))
    }
}

/// `job` makes the job that a program goes into which is not detached.
fn start_in(job: impl FnOnce() -> io::Result<Job>, program: Program) -> io::Result<WinChild> {
    let Program { command, folder, environment, input, output, errors, stoppable, detached } = program;
    if detached && stoppable {
        return Err(wrong("a detached program cannot be stoppable"));
    }
    let mut command = line(command)?;
    if let Some(folder) = folder {
        command.current_dir(folder);
    }
    if let Some(environment) = environment {
        command.env_clear().envs(environment);
    }
    let pipes = connect(&mut command, input, output, errors)?;
    let (started, job) = if detached {
        let flags = CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS;
        let started = match command.creation_flags((flags | CREATE_BREAKAWAY_FROM_JOB).0).spawn() {
            Err(error) if error.raw_os_error() == Some(ERROR_ACCESS_DENIED.0 as i32) => command.creation_flags(flags.0).spawn(),
            started => started,
        };
        (started?, None)
    } else {
        let job = job()?; // first, so that the moment before the program is in it is short
        let mut started = command.creation_flags(if stoppable { CREATE_NEW_PROCESS_GROUP } else { CREATE_NO_WINDOW }.0).spawn()?;
        if let Err(error) = job.take_in(&started) {
            let _ = started.kill();
            let _ = started.wait();
            return Err(error);
        }
        (started, Some(job))
    };
    let state = Mutex::new(State { program: started, code: None });
    let (id, handle) = {
        let state = held(&state);
        (state.program.id(), state.program.as_raw_handle() as usize)
    };
    Ok(WinChild { id, handle, stoppable, detached, job: Mutex::new(job), state, pipes: Mutex::new(pipes) })
}

fn wrong(why: &str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidInput, why)
}

fn line(command: CommandLine) -> io::Result<Command> {
    match command {
        CommandLine::Words(words) => {
            let (name, arguments) = words.split_first().ok_or_else(|| wrong("a command needs at least the program's name"))?;
            let mut command = Command::new(name);
            command.args(arguments);
            Ok(command)
        }
        CommandLine::Line(line) => {
            let line = line.trim_start();
            let (name, rest) = match line.strip_prefix('"').and_then(|line| line.split_once('"')) {
                Some(found) => found,
                None => line.split_once(' ').unwrap_or((line, "")),
            };
            if name.is_empty() {
                return Err(wrong("a command needs at least the program's name"));
            }
            let mut command = Command::new(name);
            command.raw_arg(rest.trim_start());
            Ok(command)
        }
    }
}

#[derive(Default)]
struct Pipes {
    input: Option<File>,
    output: Option<File>,
    errors: Option<File>,
}

/// Gives the program its input and outputs, and LeafPeek the other ends of the pipes.
fn connect(command: &mut Command, input: Input, output: Output, errors: Output) -> io::Result<Pipes> {
    let mut pipes = Pipes::default();
    command.stdin(match input {
        Input::Shared => Stdio::inherit(),
        Input::Nothing => Stdio::null(),
        Input::File(file) => file.into(),
        Input::Pipe => {
            let (reader, writer) = io::pipe()?;
            pipes.input = Some(OwnedHandle::from(writer).into());
            reader.into()
        }
    });
    let (output, for_errors) = match output {
        Output::Shared => (Stdio::inherit(), None),
        other => {
            let file = file_for(other, &mut pipes.output)?;
            (file.try_clone()?.into(), Some(file))
        }
    };
    command.stdout(output);
    command.stderr(match (errors, for_errors) {
        (Output::Shared, _) => Stdio::inherit(),
        (Output::WithOutput, Some(file)) => file.into(),
        (Output::WithOutput, None) => io::stdout().as_handle().try_clone_to_owned()?.into(),
        (other, _) => file_for(other, &mut pipes.errors)?.into(),
    });
    Ok(pipes)
}

/// The file that a program's output goes to. LeafPeek's end of a pipe is put into `end`.
fn file_for(output: Output, end: &mut Option<File>) -> io::Result<File> {
    match output {
        Output::File(file) => Ok(file),
        Output::Nothing => File::options().write(true).open("NUL"),
        Output::Pipe => {
            let (reader, writer) = io::pipe()?;
            *end = Some(OwnedHandle::from(reader).into());
            Ok(OwnedHandle::from(writer).into())
        }
        Output::Shared | Output::WithOutput => Err(wrong("only a program's errors can go where its output goes")),
    }
}

struct State {
    program: std::process::Child,
    /// The exit code, once collected.
    code: Option<i32>,
}

/// Dropped, it takes its job along: every program in it ends.
struct WinChild {
    id: u32,
    /// Of the program, as a number, since a pointer may not go to other threads.
    handle: usize,
    stoppable: bool,
    detached: bool,
    /// None for a detached program, and once it was ended.
    job: Mutex<Option<Job>>,
    state: Mutex<State>,
    pipes: Mutex<Pipes>,
}

impl WinChild {
    /// Waits so long for the program's end, and says whether it has ended. Nothing is locked meanwhile, so that other threads can ask.
    fn ended(&self, wait: Duration) -> bool {
        let milliseconds = wait.as_nanos().div_ceil(1_000_000).min(1_000_000_000) as u32;
        // SAFETY: the handle is Rust's own, and open as long as `state.program` lives, which goes with this value and not before.
        unsafe { WaitForSingleObject(HANDLE(self.handle as *mut c_void), milliseconds) == WAIT_OBJECT_0 }
    }
}

impl Child for WinChild {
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
        self.returncode().is_none() && !self.ended(Duration::ZERO)
    }

    fn wait(&self, timeout: Duration) -> io::Result<Option<i32>> {
        let began = Instant::now();
        loop {
            let left = timeout.saturating_sub(began.elapsed());
            if self.ended(left) {
                let mut state = held(&self.state);
                if state.code.is_none() {
                    state.code = Some(state.program.wait()?.code().unwrap_or_default());
                }
                return Ok(state.code);
            }
            if left.is_zero() {
                return Ok(None);
            }
        }
    }

    /// False when Windows refused; the job is closed all the same, which ends its programs too.
    fn end_all(&self) -> io::Result<bool> {
        if self.detached {
            return Err(wrong(DETACHED));
        }
        Ok(held(&self.job).take().is_none_or(|job| job.end().is_ok()))
    }

    fn ask_to_stop(&self) -> io::Result<()> {
        if self.detached {
            return Err(wrong(DETACHED));
        }
        if !self.stoppable {
            return Err(wrong("only a program started with stoppable=True can be asked to stop"));
        }
        if held(&self.state).code.is_some() {
            return Ok(());
        }
        // SAFETY: the call takes two numbers. The group is that of a program that LeafPeek started, whose number stays its own while its handle is open.
        Ok(unsafe { GenerateConsoleCtrlEvent(CTRL_BREAK_EVENT, self.id) }?)
    }
}

/// What is done with Ctrl+C and Ctrl+Break: what Windows always does, a note in `ASKED` for the first one, or nothing.
static ANSWER: AtomicU8 = AtomicU8::new(USUAL);
const USUAL: u8 = 0;
const NOTE: u8 = 1;
const NOTHING: u8 = 2;
/// Where a request is noted. Null when nobody waits for one.
static ASKED: AtomicPtr<AtomicBool> = AtomicPtr::new(ptr::null_mut());

/// Whether somebody waited for a request at some time, and has not left it to Windows again. Then LeafPeek stops in order when its console is closed.
static HEARD: AtomicBool = AtomicBool::new(false);
/// Its console was closed, or the player logs off: Windows ends LeafPeek about 5 seconds after that, or as soon as `asked` returns.
static CLOSED: AtomicBool = AtomicBool::new(false);

fn note() {
    // SAFETY: the address is null or that of an `AtomicBool` that lives as long as the program (`handle` takes no other).
    if let Some(flag) = unsafe { ASKED.load(Ordering::SeqCst).as_ref() } {
        flag.store(true, Ordering::SeqCst);
    }
}

/// The console is closed or the player leaves. LeafPeek is ended when the thread that Windows asks goes on, so it does not: LeafPeek stops meanwhile, and its end is
/// this thread's too. Windows waits no longer than its 5 seconds for either. A LeafPeek that was asked before is already stopping. It returns only where nobody
/// waits for a request.
fn ends_soon() {
    if HEARD.load(Ordering::SeqCst) {
        CLOSED.store(true, Ordering::SeqCst);
        note();
        loop {
            std::thread::park();
        }
    }
}

/// What the window that is never shown is told.
fn told(end: own::End) {
    match end {
        own::End::Leaving => ends_soon(),
        own::End::Asked if HEARD.load(Ordering::SeqCst) => note(),
        own::End::Asked => std::process::exit(1), // as `taskkill` ends a program without a window
    }
}

/// Windows calls it on a thread of its own. True: Windows does nothing more. After the first request it does what it always does, so that a second one ends
/// a LeafPeek that hangs.
unsafe extern "system" fn asked(what: u32) -> BOOL {
    if ![CTRL_C_EVENT, CTRL_BREAK_EVENT].contains(&what) {
        ends_soon();
        return false.into();
    }
    if ANSWER.load(Ordering::SeqCst) == NOTHING {
        return true.into();
    }
    if ANSWER.compare_exchange(NOTE, USUAL, Ordering::SeqCst, Ordering::SeqCst).is_err() {
        return false.into();
    }
    note();
    true.into()
}

pub struct WinStopRequests;

fn answer_with(what: u8) -> io::Result<()> {
    // Whether Windows asks `asked`. It is told so once, and never to stop: a request that came in between would end LeafPeek at once, with nothing saved
    static THERE: Mutex<bool> = Mutex::new(false);
    let mut there = held(&THERE);
    ANSWER.store(what, Ordering::SeqCst);
    if !*there {
        // SAFETY: `asked` has the form that Windows calls, and is there as long as the program.
        unsafe { SetConsoleCtrlHandler(Some(asked), true) }?;
        *there = true;
    }
    Ok(())
}

impl StopRequests for WinStopRequests {
    fn handle(&self, flag: &'static AtomicBool) -> io::Result<()> {
        ASKED.store(ptr::from_ref(flag).cast_mut(), Ordering::SeqCst);
        HEARD.store(true, Ordering::SeqCst);
        answer_with(NOTE)?;
        crate::scaling::prepare_process(); // after a program's first window it is too late for that
        own::hear_the_end(told).map_err(io::Error::other)
    }

    fn ignore(&self) -> io::Result<()> {
        answer_with(NOTHING)
    }

    fn soon(&self) -> bool {
        CLOSED.load(Ordering::SeqCst)
    }

    fn leave_ctrl_c(&self) -> io::Result<()> {
        answer_with(USUAL)
    }

    fn leave(&self) -> io::Result<()> {
        HEARD.store(false, Ordering::SeqCst);
        answer_with(USUAL)
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use std::io::Read;

    use super::*;

    const LONG: Duration = Duration::from_secs(20); // after which a wait fails its test
    const JOB_OBJECT_ASSIGN_PROCESS: u32 = 1;
    const JOB_OBJECT_TERMINATE: u32 = 8;

    /// Waits for a letter that never comes, and has another program do the same.
    fn waits() -> Program {
        Program { input: Input::Pipe, output: Output::Pipe, ..Program::new(CommandLine::words(["cmd.exe", "/d", "/c", "echo begun & cmd /d /c pause"])) }
    }

    #[test]
    fn a_program_that_windows_does_not_take_into_its_job_is_ended_and_the_error_told() {
        let (reader, writer) = io::pipe().unwrap();
        let program = Program { input: Input::File(OwnedHandle::from(reader).into()), output: Output::Nothing, ..waits() };
        let refused = start_in(|| Job::new()?.that_may_only(JOB_OBJECT_TERMINATE), program).err().unwrap();
        assert_eq!(refused.kind(), io::ErrorKind::PermissionDenied);
        // Nobody is left who could read, so the program has ended
        assert_eq!(io::Write::write(&mut File::from(OwnedHandle::from(writer)), b"x").unwrap_err().kind(), io::ErrorKind::BrokenPipe);
    }

    #[test]
    fn where_windows_does_not_end_a_job_that_is_said_and_its_programs_end_all_the_same() {
        let child = start_in(|| Job::new()?.that_may_only(JOB_OBJECT_ASSIGN_PROCESS), waits()).unwrap();
        let mut output = child.take_output().unwrap();
        output.read_exact(&mut [0; 5]).unwrap();
        assert!(child.running() && !child.end_all().unwrap());
        output.read_to_end(&mut Vec::new()).unwrap(); // both programs have ended
        assert!(child.wait(LONG).unwrap().is_some() && child.end_all().unwrap());
    }
}
