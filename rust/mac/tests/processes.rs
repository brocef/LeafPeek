//! Programs and requests to stop, on the real system. The tests of `tests/test_processes.py` that concern macOS and Linux, written again.
//!
//! Nothing here waits a fixed time: a program tells by a line that it is ready, and the end of a pipe tells that every program holding it has ended.
#![cfg(unix)]

use std::error::Error;
use std::fs::File;
use std::io::{self, BufRead, BufReader, Read, Write};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::thread;
use std::time::{Duration, Instant};

use leafpeek_mac::posix::{PosixProcesses, PosixStopRequests, may_not_read, system_details};
use system::{Child, CommandLine, DETACHED, Input, Output, Processes, Program, StopRequests};

type Done = Result<(), Box<dyn Error>>;

/// Longer than anything here takes; a test that waits so long has failed.
const LIMIT: Duration = Duration::from_secs(15);

/// A program that is ended when the test is over, whatever happens.
struct Running(Box<dyn Child>);

impl Drop for Running {
    fn drop(&mut self) {
        let _ = self.0.end_all();
        let _ = self.0.wait(LIMIT);
    }
}

impl std::ops::Deref for Running {
    type Target = dyn Child;

    fn deref(&self) -> &Self::Target {
        &*self.0
    }
}

/// A script for the shell, with pipes for what it reads and prints.
fn script(text: &str) -> Program {
    Program { input: Input::Pipe, output: Output::Pipe, ..Program::new(CommandLine::words(["/bin/sh", "-c", text])) }
}

fn start(program: Program) -> io::Result<Running> {
    PosixProcesses.start(program).map(Running)
}

fn output(child: &Running) -> Result<BufReader<File>, &'static str> {
    child.take_output().map(BufReader::new).ok_or("the program has no output pipe")
}

fn line(from: &mut impl BufRead) -> io::Result<String> {
    let mut line = String::new();
    from.read_line(&mut line)?;
    Ok(line.trim_end().to_owned())
}

/// Looks again and again, since asking whether a program runs is the only way to know it without collecting its exit code.
fn until(mut condition: impl FnMut() -> bool) -> bool {
    let begun = Instant::now();
    while !condition() {
        if begun.elapsed() > LIMIT {
            return false;
        }
        thread::yield_now();
    }
    true
}

/// This test program started again, to play the part named; `a_part` below does it.
fn part(name: &str) -> io::Result<Program> {
    let mut environment: Vec<_> = std::env::vars_os().collect();
    environment.push(("LEAFPEEK_TEST_PART".into(), name.into()));
    let command = CommandLine::words([std::env::current_exe()?.into_os_string(), "--exact".into(), "a_part".into(), "--nocapture".into()]);
    Ok(Program { environment: Some(environment), input: Input::Pipe, output: Output::Pipe, ..Program::new(command) })
}

/// Reads up to a line that a part printed; the test runner prints lines of its own before it, and may leave its last one open.
fn told(from: &mut impl BufRead, words: &str) -> Result<String, Box<dyn Error>> {
    loop {
        let line = line(from)?;
        if let Some((_, rest)) = line.split_once(words) {
            return Ok(rest.to_owned());
        }
        if line.is_empty() && from.fill_buf()?.is_empty() {
            return Err(format!("the program ended without saying {words:?}").into());
        }
    }
}

/// No test by itself: what the program does that another test here started.
#[test]
fn a_part() -> Done {
    static ASKED: AtomicBool = AtomicBool::new(false);
    let Ok(part) = std::env::var("LEAFPEEK_TEST_PART") else { return Ok(()) };
    match part.as_str() {
        // Waits to be asked, says so, and then exits or hangs.
        "stops" | "hangs" => {
            PosixStopRequests.handle(&ASKED)?;
            println!("ready");
            until(|| ASKED.load(Ordering::SeqCst));
            println!("asked");
            if part == "stops" {
                std::process::exit(130);
            }
            io::stdin().read_line(&mut String::new())?;
        }
        "ignores" => {
            PosixStopRequests.handle(&ASKED)?;
            PosixStopRequests.ignore()?;
            println!("ready");
            io::stdin().read_line(&mut String::new())?;
            std::process::exit(if ASKED.load(Ordering::SeqCst) { 1 } else { 6 });
        }
        // Starts a program for the player, which holds this one's output open, and one of its own.
        "opens" => {
            let editor = Program { output: Output::Shared, detached: true, ..script("echo editor; read line; echo saved") };
            let editor = PosixProcesses.start(Program { input: Input::File(File::open(std::env::var("LEAFPEEK_TEST_FIFO")?)?), ..editor })?;
            println!("opened {}", editor.id());
            io::stdin().read_line(&mut String::new())?;
        }
        other => return Err(format!("no part {other}").into()),
    }
    Ok(())
}

#[test]
fn ending_a_program_ends_what_it_started_and_may_be_repeated() -> Done {
    // Both hold the output, which therefore ends only when both have ended.
    let child = start(script("sleep 100 & echo started; wait"))?;
    let mut output = output(&child)?;
    assert_eq!(line(&mut output)?, "started");
    assert!(child.running());
    assert!(child.end_all()?);
    assert_eq!(output.read_to_end(&mut Vec::new())?, 0);
    assert_eq!(child.wait(LIMIT)?, Some(-9));
    assert_eq!((child.returncode(), child.running(), child.end_all()?), (Some(-9), false, true));
    Ok(())
}

/// One signal alone misses what is being started at that moment, in about one of eight of these rounds. What is missed holds the output open.
#[test]
fn ending_a_program_that_starts_others_again_and_again_leaves_none() -> Done {
    for round in 0..60 {
        let child = start(script("echo on; while :; do sleep 60 & kill -9 $!; done"))?;
        let mut output = output(&child)?;
        assert_eq!(line(&mut output)?, "on");
        assert!(child.end_all()?);
        let (sender, ended) = std::sync::mpsc::channel();
        thread::spawn(move || sender.send(output.read_to_end(&mut Vec::new()).is_ok()));
        assert_eq!(ended.recv_timeout(LIMIT), Ok(true), "round {round}: something still runs");
    }
    Ok(())
}

#[test]
fn a_program_that_ended_by_itself_keeps_its_exit_code_and_its_group_can_still_be_ended() -> Done {
    let child = start(script("sleep 100 & echo started; exit 3"))?;
    let mut output = output(&child)?;
    assert_eq!(line(&mut output)?, "started");
    assert!(until(|| !child.running()));
    assert_eq!(child.returncode(), None); // asking did not collect it
    assert!(child.end_all()?);
    assert_eq!(output.read_to_end(&mut Vec::new())?, 0); // the one it started has ended too
    assert_eq!(child.wait(LIMIT)?, Some(3));
    Ok(())
}

#[test]
fn waiting_gives_nothing_while_it_runs_and_the_exit_code_after() -> Done {
    let child = start(script("read line; exit 4"))?;
    assert_eq!(child.wait(Duration::from_millis(50))?, None);
    assert_eq!(child.wait(Duration::ZERO)?, None);
    assert!(child.running());
    drop(child.take_input());
    assert_eq!(child.wait(LIMIT)?, Some(4));
    assert!(!child.running());
    Ok(())
}

#[test]
fn a_program_whose_exit_code_something_else_collected_is_not_signalled() -> Done {
    let child = start(script("exit 5"))?;
    // SAFETY: the number is that of a program started just now, and without an address (null) the call writes nothing.
    let collected = unsafe { libc::waitpid(child.id() as libc::pid_t, std::ptr::null_mut(), 0) };
    assert_eq!(collected, child.id() as libc::pid_t);
    assert!(!child.running());
    assert!(!child.end_all()?);
    assert_eq!(child.wait(LIMIT)?, Some(0)); // nobody knows the code any more; Python says 0 too
    assert!(child.end_all()?);
    Ok(())
}

#[test]
fn a_request_to_stop_sets_the_flag_and_a_second_one_ends_a_program_that_hangs() -> Done {
    let child = start(Program { stoppable: true, ..part("stops")? })?;
    let mut output = output(&child)?;
    told(&mut output, "ready")?;
    child.ask_to_stop()?;
    told(&mut output, "asked")?;
    assert_eq!(child.wait(LIMIT)?, Some(130));
    child.ask_to_stop()?; // nothing is left to ask, which is no error

    let child = start(Program { stoppable: true, ..part("hangs")? })?;
    let mut output = self::output(&child)?;
    told(&mut output, "ready")?;
    child.ask_to_stop()?;
    told(&mut output, "asked")?;
    assert!(child.running());
    child.ask_to_stop()?;
    assert_eq!(child.wait(LIMIT)?, Some(-libc::SIGTERM));
    Ok(())
}

#[test]
fn requests_can_be_ignored() -> Done {
    let child = start(Program { stoppable: true, ..part("ignores")? })?;
    told(&mut output(&child)?, "ready")?;
    child.ask_to_stop()?;
    child.take_input().ok_or("no input pipe")?.write_all(b"go on\n")?;
    assert_eq!(child.wait(LIMIT)?, Some(6));
    Ok(())
}

#[test]
fn only_a_stoppable_program_can_be_asked_to_stop() -> Done {
    let child = start(script("read line"))?;
    assert_eq!(child.ask_to_stop().map_err(|error| error.kind()), Err(io::ErrorKind::InvalidInput));
    assert!(child.running());
    Ok(())
}

#[test]
fn a_detached_program_outlives_the_group_of_the_program_that_started_it() -> Done {
    let folder = std::env::temp_dir().join(format!("leafpeek-detached-{}", std::process::id()));
    std::fs::create_dir_all(&folder)?;
    let fifo = folder.join("fifo"); // what the detached program waits for, so that nothing of it is left behind
    assert!(std::process::Command::new("mkfifo").arg(&fifo).status()?.success());
    let mut program = part("opens")?;
    program.environment.get_or_insert_default().push(("LEAFPEEK_TEST_FIFO".into(), fifo.clone().into()));
    let child = start(program)?;
    let mut release = File::options().write(true).open(&fifo)?; // waits until the other end is open
    let mut output = output(&child)?;
    let (mut opened, mut started) = (false, false);
    while !(opened && started) {
        let line = line(&mut output)?;
        opened |= line.contains("opened ");
        started |= line.contains("editor");
        assert!(!line.is_empty() || !output.fill_buf()?.is_empty(), "the program ended too early");
    }
    assert!(child.end_all()?);
    assert_eq!(child.wait(LIMIT)?, Some(-9));
    release.write_all(b"\n")?;
    assert_eq!(line(&mut output)?, "saved"); // the detached one goes on
    assert_eq!(output.read_to_end(&mut Vec::new())?, 0); // and ends by itself
    std::fs::remove_dir_all(&folder)?;
    Ok(())
}

#[test]
fn leafpeek_never_ends_a_detached_program() -> Done {
    let child = PosixProcesses.start(Program { detached: true, errors: Output::WithOutput, ..script("read line; echo out; echo error >&2; exit 5") })?;
    for refused in [child.end_all().map(|_| ()), child.ask_to_stop()] {
        assert_eq!(refused.map_err(|error| error.to_string()), Err(DETACHED.to_owned()));
    }
    drop(child.take_input());
    let mut printed = String::new();
    child.take_output().ok_or("no output pipe")?.read_to_string(&mut printed)?;
    assert_eq!(printed, "out\nerror\n"); // both in one pipe
    assert_eq!((child.wait(LIMIT)?, child.returncode()), (Some(5), Some(5)));
    assert!(child.take_errors().is_none() && child.take_output().is_none());
    Ok(())
}

#[test]
fn what_cannot_be_started_is_an_error() {
    let refused = |program: Program| PosixProcesses.start(program).err().map(|error| error.kind());
    let nothing = || CommandLine::words(["/usr/bin/true"]);
    assert_eq!(refused(Program { detached: true, stoppable: true, ..Program::new(nothing()) }), Some(io::ErrorKind::InvalidInput));
    assert_eq!(refused(Program::new(CommandLine::Line("true".to_owned()))), Some(io::ErrorKind::InvalidInput));
    assert_eq!(refused(Program::new(CommandLine::Words(Vec::new()))), Some(io::ErrorKind::InvalidInput));
    assert_eq!(refused(Program { output: Output::WithOutput, ..Program::new(nothing()) }), Some(io::ErrorKind::InvalidInput));
    assert_eq!(refused(Program::new(CommandLine::words(["/no/such/program"]))), Some(io::ErrorKind::NotFound));
    assert_eq!(refused(Program { folder: Some("/no/such/folder".into()), ..Program::new(nothing()) }), Some(io::ErrorKind::NotFound));
}

#[test]
fn a_program_gets_the_folder_the_environment_and_the_pipes_that_were_asked_for() -> Done {
    let environment = Some(vec![("ONLY".into(), "this".into())]);
    let child = start(Program { folder: Some("/".into()), environment, errors: Output::Pipe, ..script("cat; pwd; echo \"$ONLY-$HOME\"; echo wrong >&2") })?;
    let mut input = child.take_input().ok_or("no input pipe")?;
    input.write_all("ü\n".as_bytes())?;
    drop(input);
    let (mut printed, mut errors) = (String::new(), String::new());
    output(&child)?.read_to_string(&mut printed)?;
    child.take_errors().ok_or("no pipe for errors")?.read_to_string(&mut errors)?;
    assert_eq!((printed.as_str(), errors.as_str()), ("ü\n/\nthis-\n", "wrong\n"));
    let quiet = start(Program { input: Input::Nothing, output: Output::Nothing, errors: Output::Nothing, ..script("read line && exit 1; echo x; exit 0") })?;
    assert_eq!(quiet.wait(LIMIT)?, Some(0));
    assert!(quiet.take_input().is_none() && quiet.take_output().is_none());
    Ok(())
}

#[test]
fn a_program_is_the_leader_of_a_group_of_its_own() -> Done {
    let child = start(script("read line"))?;
    let number = child.id() as libc::pid_t;
    // SAFETY: the call takes a number and only answers with one.
    assert_eq!(unsafe { libc::getpgid(number) }, number);
    Ok(())
}

/// How often this test program was copied, which `counted` below notes.
static COPIED: AtomicUsize = AtomicUsize::new(0);

extern "C" fn counted() {
    COPIED.fetch_add(1, Ordering::SeqCst);
}

/// Which of several files of one name is started, or the error, and what the system's own search (`execvp`) gives. A part of the test below, which counts the copies
/// that are made meanwhile.
fn which_program_is_started() -> Result<(Vec<String>, Vec<String>), Box<dyn Error>> {
    use std::os::unix::fs::PermissionsExt;
    let folder = std::env::temp_dir().join(format!("leafpeek-which-{}", std::process::id()));
    let place = |place: &str| folder.join(place).to_string_lossy().into_owned();
    // `others` may be run by everybody but its owner, who runs this test
    for (name, text, mode) in [
        ("good/tool", "#!/bin/sh\necho good\n", 0o755),
        ("second/tool", "#!/bin/sh\necho second\n", 0o755),
        ("others/tool", "#!/bin/sh\necho others\n", 0o011),
        ("plain/tool", "#!/bin/sh\necho plain\n", 0o644),
        ("lacking/tool", "#!/no/such/program\n", 0o755),
        ("bare/tool", "echo bare\n", 0o755), // no first line that names a program: the shell runs it
    ] {
        std::fs::create_dir_all(folder.join(name).parent().ok_or("no folder")?)?;
        std::fs::write(folder.join(name), text)?;
        std::fs::set_permissions(folder.join(name), std::fs::Permissions::from_mode(mode))?;
    }
    std::fs::create_dir_all(folder.join("folder/tool"))?;
    let (missing, denied) = ("No such file or directory (os error 2)", "Permission denied (os error 13)");
    let path = |places: &[&str]| vec![places.iter().map(|name| place(name)).collect::<Vec<_>>().join(":")];
    let cases: Vec<(String, Vec<String>, &str)> = vec![
        ("tool".into(), path(&["none", "good", "second"]), "good"),
        ("tool".into(), path(&["others", "good"]), "good"),
        ("tool".into(), path(&["plain", "good"]), "good"),
        ("tool".into(), path(&["folder", "good"]), "good"),
        ("tool".into(), path(&["lacking", "good"]), "good"),
        ("tool".into(), path(&["bare", "good"]), "bare"),
        ("tool".into(), [path(&["second"]), path(&["good"])].concat(), "good"), // the last `PATH` counts
        ("tool".into(), path(&["none"]), missing),
        ("tool".into(), path(&["lacking"]), missing),
        ("tool".into(), path(&["others", "none"]), denied),
        ("tool".into(), path(&["plain"]), denied),
        ("tool".into(), path(&["folder", "none"]), denied),
        (String::new(), path(&["good"]), missing),
        (place("none/tool"), path(&["good"]), missing),
        (place("plain/tool"), path(&["good"]), denied),
        ("plain/tool".into(), path(&["good"]), denied),
        ("to\0ol".into(), path(&["good"]), "nul byte found in provided data"),
        // Without a `PATH`: these are in the two places where the system then looks
        ("true".into(), Vec::new(), ""),
        ("sh".into(), Vec::new(), ""),
    ];
    let mut found = Vec::new();
    for (name, paths, _) in &cases {
        let environment = Some(paths.iter().map(|path| ("PATH".into(), path.into())).collect());
        let program = Program { folder: Some(folder.clone()), environment, input: Input::Nothing, output: Output::Pipe, ..Program::new(CommandLine::words([name])) };
        found.push(match start(program) {
            Ok(child) => line(&mut output(&child)?)?,
            Err(error) => error.to_string(),
        });
    }
    std::fs::remove_dir_all(&folder)?;
    let said = |(name, paths, _): &(String, Vec<String>, &str), said: &str| format!("{name:?} in {paths:?}: {said}");
    Ok((cases.iter().zip(&found).map(|(case, found)| said(case, found)).collect(), cases.iter().map(|case| said(case, case.2)).collect()))
}

/// A copy of a program with several threads can be ended by macOS before the new program begins (the top of `posix.rs`). The system calls `counted` before each.
/// Tried as plugins are started, with a folder and an environment of their own: a program by its whole path, by a path from its folder, and by its name alone.
#[test]
fn starting_a_program_never_copies_this_one() -> Done {
    use std::os::unix::fs::PermissionsExt;
    // SAFETY: `counted` may be called at any time and on any thread, since it only adds to a number; and it is there as long as the program.
    assert_eq!(unsafe { libc::pthread_atfork(Some(counted), None, None) }, 0);
    let folder = std::env::temp_dir().join(format!("leafpeek-uncopied-{}", std::process::id()));
    std::fs::create_dir_all(folder.join("programs"))?;
    let file = folder.join("programs/own");
    std::fs::write(&file, "#!/bin/sh\necho \"$1 $OWN\"; pwd -P\n")?;
    std::fs::set_permissions(&file, std::fs::Permissions::from_mode(0o755))?;
    let environment = |path: &str| Some(vec![("PATH".into(), path.into()), ("OWN".into(), "its own".into())]);
    let (whole, programs) = (file.to_string_lossy().into_owned(), folder.join("programs").to_string_lossy().into_owned());
    let mut told = Vec::new();
    for (name, path) in
        [(whole.as_str(), "/usr/bin:/bin"), ("programs/own", "/usr/bin:/bin"), ("./programs/own", "/usr/bin:/bin"), ("own", &format!("/nowhere:{programs}")), ("own", "programs")]
    {
        let command = CommandLine::words([name, "word"]);
        let child = start(Program { folder: Some(folder.clone()), environment: environment(path), output: Output::Pipe, ..Program::new(command) })?;
        let mut printed = String::new();
        output(&child)?.read_to_string(&mut printed)?;
        told.push((printed, child.wait(LIMIT)?));
    }
    // It sees the name that it was called by
    let named =
        Program { folder: Some(folder.clone()), environment: environment("/nowhere:/bin"), output: Output::Pipe, ..Program::new(CommandLine::words(["sh", "-c", "echo $0"])) };
    assert_eq!(line(&mut output(&start(named)?)?)?, "sh");
    let expected = (format!("word its own\n{}\n", folder.canonicalize()?.display()), Some(0));
    std::fs::remove_dir_all(&folder)?;
    assert_eq!(told, vec![expected; 5]);
    let (found, wanted) = which_program_is_started()?;
    assert_eq!(found, wanted);
    assert_eq!(COPIED.load(Ordering::SeqCst), 0);
    // The system does call it: a program with `pre_exec` is started by a copy
    let mut copied = std::process::Command::new("/usr/bin/true");
    // SAFETY: the function does nothing.
    unsafe { std::os::unix::process::CommandExt::pre_exec(&mut copied, || Ok(())) };
    assert!(copied.status()?.success());
    assert_eq!(COPIED.load(Ordering::SeqCst), 1);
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
