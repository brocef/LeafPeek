//! Requests to stop, and what is asked about files and the system, on the real system. The tests of `tests/test_processes.py` that concern macOS and Linux,
//! written again. `mac-dev/tests/processes.rs` has those on starting programs, and asks such a program to stop by LeafPeek's own way.
//!
//! Nothing here waits a fixed time: a program tells by a line that it is ready.
#![cfg(unix)]

use std::error::Error;
use std::io::{self, BufRead, BufReader, Write};
use std::os::unix::process::ExitStatusExt;
use std::process::{Child, ChildStdout, Command, ExitStatus, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;
use std::time::{Duration, Instant};

use leafpeek_mac::posix::{PosixStopRequests, may_not_read, system_details};
use system::StopRequests;

type Done = Result<(), Box<dyn Error>>;

/// Longer than anything here takes; a test that waits so long has failed.
const LIMIT: Duration = Duration::from_secs(15);

/// This test program started again, to play a part, which `a_part` below does. It is ended when the test is over, whatever happens.
struct Part {
    program: Child,
    output: BufReader<ChildStdout>,
}

impl Drop for Part {
    fn drop(&mut self) {
        let _ = self.program.kill();
        let _ = self.program.wait();
    }
}

impl Part {
    fn start(name: &str) -> Result<Self, Box<dyn Error>> {
        let mut command = Command::new(std::env::current_exe()?);
        command.args(["--exact", "a_part", "--nocapture"]).env("LEAFPEEK_TEST_PART", name).stdin(Stdio::piped()).stdout(Stdio::piped());
        let mut program = command.spawn()?;
        let output = BufReader::new(program.stdout.take().ok_or("the program has no output pipe")?);
        Ok(Self { program, output })
    }

    /// Reads up to a line that the part printed; the test runner prints lines of its own before it.
    fn says(&mut self, words: &str) -> Done {
        let mut line = String::new();
        while self.output.read_line(&mut line)? > 0 {
            if line.trim_end().ends_with(words) {
                return Ok(());
            }
            line.clear();
        }
        Err(format!("the program ended without saying {words:?}").into())
    }

    /// Asks it to stop, as the system does when the player logs off.
    fn ask(&self) {
        // SAFETY: the call takes two numbers and touches no memory. Nobody has collected the program's exit code yet, so the number is still its own.
        unsafe { libc::kill(self.program.id() as libc::pid_t, libc::SIGTERM) };
    }

    fn ended(&mut self) -> Result<ExitStatus, Box<dyn Error>> {
        let begun = Instant::now();
        while begun.elapsed() < LIMIT {
            if let Some(status) = self.program.try_wait()? {
                return Ok(status);
            }
            thread::yield_now();
        }
        Err("the program goes on".into())
    }
}

/// No test by itself: what the program does that another test here started.
#[test]
fn a_part() -> Done {
    static ASKED: AtomicBool = AtomicBool::new(false);
    let Ok(part) = std::env::var("LEAFPEEK_TEST_PART") else { return Ok(()) };
    PosixStopRequests.handle(&ASKED)?;
    match part.as_str() {
        // Waits to be asked, says so, and then exits or hangs.
        "stops" | "hangs" => {
            println!("ready");
            let begun = Instant::now();
            while !ASKED.load(Ordering::SeqCst) {
                if begun.elapsed() > LIMIT {
                    return Err("nobody asked".into());
                }
                thread::yield_now();
            }
            println!("asked");
            if part == "stops" {
                std::process::exit(130);
            }
            io::stdin().read_line(&mut String::new())?;
        }
        "ignores" => {
            PosixStopRequests.ignore()?;
            println!("ready");
            io::stdin().read_line(&mut String::new())?;
            std::process::exit(if ASKED.load(Ordering::SeqCst) { 1 } else { 6 });
        }
        other => return Err(format!("no part {other}").into()),
    }
    Ok(())
}

#[test]
fn a_request_to_stop_sets_the_flag_and_a_second_one_ends_a_program_that_hangs() -> Done {
    let mut stops = Part::start("stops")?;
    stops.says("ready")?;
    stops.ask();
    stops.says("asked")?;
    assert_eq!(stops.ended()?.code(), Some(130));

    let mut hangs = Part::start("hangs")?;
    hangs.says("ready")?;
    hangs.ask();
    hangs.says("asked")?;
    assert!(hangs.program.try_wait()?.is_none());
    hangs.ask();
    assert_eq!(hangs.ended()?.signal(), Some(libc::SIGTERM));
    Ok(())
}

#[test]
fn requests_can_be_ignored() -> Done {
    let mut ignores = Part::start("ignores")?;
    ignores.says("ready")?;
    ignores.ask();
    ignores.program.stdin.take().ok_or("no input pipe")?.write_all(b"go on\n")?;
    assert_eq!(ignores.ended()?.code(), Some(6));
    Ok(())
}

#[test]
fn a_file_that_is_gone_is_not_a_forbidden_one() -> Done {
    use std::os::unix::fs::PermissionsExt;
    let folder = std::env::temp_dir().join(format!("leafpeek-forbidden-{}", std::process::id()));
    std::fs::create_dir_all(&folder)?;
    let file = folder.join("file");
    std::fs::write(&file, "x")?;
    let allow = |path: &std::path::Path, mode| std::fs::set_permissions(path, std::fs::Permissions::from_mode(mode));
    let mut found = vec![may_not_read(&file), may_not_read(&folder.join("gone"))];
    allow(&file, 0o000)?;
    found.push(may_not_read(&file));
    allow(&folder, 0o000)?;
    found.push(may_not_read(&file));
    allow(&folder, 0o700)?;
    std::fs::remove_dir_all(&folder)?;
    // SAFETY: it only answers with a number.
    let everything_allowed = unsafe { libc::geteuid() } == 0;
    assert_eq!(found, [false, false, !everything_allowed, !everything_allowed]);
    Ok(())
}

#[test]
fn the_system_is_named_for_a_person() {
    let details = system_details();
    assert!(details.ends_with(')') && details.contains(" ("), "{details}");
    assert_eq!(details.starts_with("macOS "), cfg!(target_os = "macos"));
}
