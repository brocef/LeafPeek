//! What needs Windows and shows nothing: programs, ports, files, and the questions about windows. Follows `tests/test_processes.py`, and more.

#![cfg(windows)]
#![allow(clippy::unwrap_used)]

use std::io::{ErrorKind, Read, Write};
use std::net::{Ipv4Addr, SocketAddrV4, TcpListener, TcpStream};
use std::os::windows::io::AsRawHandle;
use std::os::windows::process::CommandExt;
use std::path::PathBuf;
use std::process::Stdio;
use std::sync::Arc;
use std::time::{Duration, Instant};

use leafpeek_windows::disk::{free, names};
use leafpeek_windows::opener::WinOpener;
use leafpeek_windows::permissions::WinPermissions;
use leafpeek_windows::ports::listen_alone;
use leafpeek_windows::processes::WinProcesses;
use leafpeek_windows::scaling::PhysicalPixels;
use leafpeek_windows::{WinWindowFinder, frame_source};
use system::{Child, CommandLine, FrameSource, GameWindow, Input, OpenError, Opener, Output, Permissions, Place, Processes, Program, Rect, Size, WindowFinder};

const LONG: Duration = Duration::from_secs(20); // after which a wait fails its test

/// A folder that goes when the test ends.
struct Folder(PathBuf);

impl Folder {
    fn new(name: &str) -> Self {
        let folder = std::env::temp_dir().join(format!("leafpeek-windows-{}-{name}", std::process::id()));
        std::fs::create_dir_all(&folder).unwrap();
        Self(folder)
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

fn cmd(line: &str) -> Program {
    Program { input: Input::Nothing, output: Output::Pipe, ..Program::new(CommandLine::words(["cmd.exe", "/d", "/c", line])) }
}

fn start(program: Program) -> Box<dyn Child> {
    WinProcesses.start(program).unwrap()
}

fn said(child: &dyn Child) -> String {
    let mut text = String::new();
    child.take_output().unwrap().read_to_string(&mut text).unwrap();
    text
}

#[test]
fn a_program_s_folder_environment_pipes_and_exit_code() {
    let folder = Folder::new("programs");
    let environment = std::env::vars_os().chain([("SAID".into(), "hello \u{fc}".into())]).collect();
    let line = "cd & more & echo wrong 1>&2 & exit 7";
    let child = start(Program { folder: Some(folder.0.clone()), environment: Some(environment), input: Input::Pipe, errors: Output::WithOutput, ..cmd(line) });
    let mut input = child.take_input().unwrap();
    input.write_all(b"given\r\n").unwrap();
    drop(input);
    let text = said(&*child);
    assert!(text.contains(folder.0.file_name().unwrap().to_str().unwrap()) && text.contains("given") && text.contains("wrong"), "{text:?}");
    assert!(child.take_output().is_none() && child.take_errors().is_none());
    assert_eq!((child.wait(LONG).unwrap(), child.returncode(), child.running()), (Some(7), Some(7), false));
    assert!(child.end_all().unwrap() && child.end_all().unwrap());
    let own = start(cmd("echo %SystemRoot%")); // LeafPeek's own environment
    assert!(said(&*own).to_lowercase().contains("windows"));
}

#[test]
fn ending_a_program_ends_those_that_it_started() {
    let child = start(Program { input: Input::Pipe, ..cmd("echo begun & cmd /d /c pause") });
    let mut output = child.take_output().unwrap();
    let mut first = [0; 5];
    output.read_exact(&mut first).unwrap();
    assert_eq!((&first, child.running(), child.wait(Duration::from_millis(1)).unwrap()), (b"begun", true, None));
    assert!(child.end_all().unwrap());
    let began = Instant::now();
    output.read_to_end(&mut Vec::new()).unwrap(); // it ends only when no program holds the pipe any more, the inner one included
    assert!(began.elapsed() < LONG);
    assert_eq!(child.wait(LONG).unwrap(), Some(1));
}

/// Not a test: the programs of the tests below. The first starts the second, which says that it is there, and then answers each letter until nobody asks any more.
///
/// With `LEAFPEEK_FLAGS` the first starts it as a plugin does, by Rust's own library with these flags, says "went", and then ends, or stays when told so.
#[test]
#[ignore = "the other test starts it"]
#[allow(clippy::zombie_processes)] // it is to outlive this one
fn a_program_that_starts_another() {
    let port = std::env::var("LEAFPEEK_PORT").unwrap().parse().unwrap();
    if std::env::var_os("LEAFPEEK_WAITS").is_some() {
        std::io::stdin().read_line(&mut String::new()).unwrap();
    }
    if let Ok(flags) = std::env::var("LEAFPEEK_FLAGS") {
        let words = ["--exact", "a_program_that_starts_another", "--ignored"];
        let mut second = std::process::Command::new(std::env::current_exe().unwrap());
        second.args(words).env_remove("LEAFPEEK_FLAGS").stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null());
        second.creation_flags(flags.parse().unwrap()).spawn().unwrap();
        let mut told = TcpStream::connect(SocketAddrV4::new(Ipv4Addr::LOCALHOST, port)).unwrap();
        told.write_all(b"went").unwrap();
        if std::env::var_os("LEAFPEEK_STAYS").is_some() {
            told.set_read_timeout(Some(LONG)).unwrap();
            let _ = told.read(&mut [0]);
        }
        return;
    }
    if let Ok(detached) = std::env::var("LEAFPEEK_DETACHED") {
        let environment = std::env::vars_os().filter(|(name, _)| name != "LEAFPEEK_DETACHED").collect();
        let second = Program { environment: Some(environment), detached: detached == "yes", ..own("a_program_that_starts_another") };
        let child = start(second);
        child.wait(LONG).unwrap();
        return;
    }
    let mut asked = TcpStream::connect(SocketAddrV4::new(Ipv4Addr::LOCALHOST, port)).unwrap();
    asked.set_read_timeout(Some(LONG)).unwrap();
    asked.write_all(b"here").unwrap();
    let mut letter = [0];
    while asked.read_exact(&mut letter).is_ok() {
        asked.write_all(&letter).unwrap();
    }
}

fn own(test: &str) -> Program {
    let words = [std::env::current_exe().unwrap().into_os_string(), "--exact".into(), test.into(), "--ignored".into()];
    Program { input: Input::Nothing, output: Output::Nothing, ..Program::new(CommandLine::words(words)) }
}

#[test]
fn a_detached_program_outlives_the_one_that_started_it() {
    for (detached, answers) in [("yes", true), ("no", false)] {
        let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
        let port = listener.local_addr().unwrap().port().to_string();
        let environment = std::env::vars_os().chain([("LEAFPEEK_PORT".into(), port.into()), ("LEAFPEEK_DETACHED".into(), detached.into())]).collect();
        let first = start(Program { environment: Some(environment), ..own("a_program_that_starts_another") });
        let mut second = that_says(b"here", &listener, &mut Vec::new());
        assert!(first.end_all().unwrap());
        first.wait(LONG).unwrap();
        let mut letter = [0];
        let answered = second.write_all(b"x").and_then(|()| second.read_exact(&mut letter)).is_ok();
        assert_eq!((answered, letter[0] == b'x'), (answers, answers), "detached: {detached}");
    }
}

/// The program that says this, whatever else comes first. What said something else is kept for later.
fn that_says(word: &[u8; 4], listener: &TcpListener, others: &mut Vec<([u8; 4], TcpStream)>) -> TcpStream {
    loop {
        if let Some(at) = others.iter().position(|(said, _)| said == word) {
            return others.remove(at).1;
        }
        // Waited for on a thread of its own, since the program may never have started and `accept` waits for ever
        let (listener, (tell, told)) = (listener.try_clone().unwrap(), std::sync::mpsc::channel());
        std::thread::spawn(move || tell.send(listener.accept()));
        let (mut program, _) = told.recv_timeout(LONG).unwrap().unwrap();
        program.set_read_timeout(Some(LONG)).unwrap();
        let mut said = [0; 4];
        program.read_exact(&mut said).unwrap();
        others.push((said, program));
    }
}

fn answers(program: &mut TcpStream) -> bool {
    let mut letter = [0];
    program.write_all(b"x").and_then(|()| program.read_exact(&mut letter)).is_ok() && letter == *b"x"
}

/// A plugin that starts others by itself, with these flags.
fn plugin(port: u16, flags: u32, stays: bool) -> Box<dyn Child> {
    let own_words = [("LEAFPEEK_PORT", port.to_string()), ("LEAFPEEK_FLAGS", flags.to_string())];
    let own_words = own_words.into_iter().chain(stays.then(|| ("LEAFPEEK_STAYS", "1".to_owned())));
    let environment = std::env::vars_os().chain(own_words.map(|(name, value)| (name.into(), value.into()))).collect();
    start(Program { environment: Some(environment), ..own("a_program_that_starts_another") })
}

#[test]
fn what_a_program_started_is_ended_also_after_that_one_ended_by_itself() {
    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let first = plugin(listener.local_addr().unwrap().port(), 0, false);
    let mut second = that_says(b"here", &listener, &mut Vec::new());
    let began = Instant::now();
    while first.running() {
        assert!(began.elapsed() < LONG); // nothing tells of an end that nobody asked for
        std::thread::yield_now();
    }
    assert_eq!(first.returncode(), None);
    assert!(answers(&mut second), "what it started goes on");
    assert!(first.end_all().unwrap());
    assert!(!answers(&mut second) && first.wait(LONG).unwrap() == Some(0));
}

/// `docs/plugins.md` tells a plugin with which flags it starts a program that is to outlive it. With them it does so also when the plugin's programs are ended as soon as
/// it was started, before it has done anything. With the first flag alone it does when it runs already.
#[test]
fn a_program_that_a_plugin_started_to_outlive_it_does() {
    const CREATE_BREAKAWAY_FROM_JOB: u32 = 0x0100_0000;
    const CREATE_NO_WINDOW: u32 = 0x0800_0000;
    let guide = std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/../../docs/plugins.md")).unwrap();
    assert!(guide.contains("CREATE_BREAKAWAY_FROM_JOB | CREATE_NO_WINDOW"));
    let at_once = std::iter::repeat_n((CREATE_BREAKAWAY_FROM_JOB | CREATE_NO_WINDOW, b"went"), 5);
    for (flags, first_word) in at_once.chain([(CREATE_BREAKAWAY_FROM_JOB, b"here")]) {
        let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
        let (first, mut others) = (plugin(listener.local_addr().unwrap().port(), flags, true), Vec::new());
        let told = that_says(first_word, &listener, &mut others);
        others.push((*first_word, told));
        assert!(first.end_all().unwrap());
        assert!(first.wait(LONG).unwrap().is_some());
        assert!(answers(&mut that_says(b"here", &listener, &mut others)), "{flags:#x}");
    }
}

/// LeafPeek can itself be in a job that lets nothing out, as under some terminals. A detached program is then started within it.
#[test]
fn a_detached_program_starts_also_where_an_outer_job_lets_nothing_out() {
    use windows::Win32::Foundation::{CloseHandle, HANDLE};
    use windows::Win32::System::JobObjects::{AssignProcessToJobObject, CreateJobObjectW, TerminateJobObject};
    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let port = listener.local_addr().unwrap().port().to_string();
    let mut first = std::process::Command::new(std::env::current_exe().unwrap());
    first.args(["--exact", "a_program_that_starts_another", "--ignored"]).stdin(Stdio::piped()).stdout(Stdio::null());
    let mut first = first.envs([("LEAFPEEK_PORT", port.as_str()), ("LEAFPEEK_DETACHED", "yes"), ("LEAFPEEK_WAITS", "1")]).spawn().unwrap();
    // SAFETY: the job is made here and closed below, and the program's handle is open as long as `first`.
    let outer = unsafe { CreateJobObjectW(None, None) }.unwrap();
    // SAFETY: as above.
    unsafe { AssignProcessToJobObject(outer, HANDLE(first.as_raw_handle())) }.unwrap();
    first.stdin.take().unwrap().write_all(b"go\r\n").unwrap();
    let mut second = that_says(b"here", &listener, &mut Vec::new());
    assert!(answers(&mut second));
    // SAFETY: as above. In the job are only the two programs of this test.
    unsafe { TerminateJobObject(outer, 1) }.unwrap();
    assert!(!answers(&mut second), "it is in the outer job");
    first.wait().unwrap();
    // SAFETY: as above, and nobody uses it any more.
    unsafe { CloseHandle(outer) }.unwrap();
}

/// As when LeafPeek is ended in the task manager: its plugins do not stay behind.
#[test]
fn what_a_program_started_ends_when_that_one_is_ended_by_force() {
    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let port = listener.local_addr().unwrap().port().to_string();
    // Started by Rust's own library, and so in no job of ours
    let first = [std::env::current_exe().unwrap().into_os_string(), "--exact".into(), "a_program_that_starts_another".into(), "--ignored".into()];
    let mut first = std::process::Command::new(&first[0]).args(&first[1..]).envs([("LEAFPEEK_PORT", port.as_str()), ("LEAFPEEK_DETACHED", "no")]).spawn().unwrap();
    let mut second = that_says(b"here", &listener, &mut Vec::new());
    first.kill().unwrap();
    first.wait().unwrap();
    // Its end closes the connection, or breaks it
    match second.read(&mut [0]) {
        Ok(count) => assert_eq!(count, 0),
        Err(error) => assert_eq!(error.kind(), ErrorKind::ConnectionReset),
    }
}

#[test]
fn others_can_ask_while_somebody_waits() {
    let child = start(Program { input: Input::Pipe, ..cmd("pause") });
    std::thread::scope(|scope| {
        let waits = scope.spawn(|| child.wait(LONG).unwrap());
        let began = Instant::now();
        for _ in 0..1000 {
            assert!(child.running() && child.returncode().is_none());
        }
        assert!(began.elapsed() < LONG / 2); // nobody had to wait for the one that waits
        assert!(child.end_all().unwrap());
        assert_eq!(waits.join().unwrap(), Some(1));
    });
}

#[test]
fn a_program_that_nobody_holds_ends() {
    let child = start(Program { input: Input::Pipe, ..cmd("pause") });
    let (mut output, input) = (child.take_output().unwrap(), child.take_input());
    drop(child);
    output.read_to_end(&mut Vec::new()).unwrap();
    drop(input);
}

#[test]
fn what_cannot_be_started_or_asked() {
    let refused = |program: Program| WinProcesses.start(program).err().map(|error| error.kind());
    assert_eq!(refused(Program::new(CommandLine::words(["leafpeek-not-there"]))), Some(ErrorKind::NotFound));
    assert_eq!(refused(Program::new(CommandLine::Words(Vec::new()))), Some(ErrorKind::InvalidInput));
    assert_eq!(refused(Program::new(CommandLine::Line(" ".to_owned()))), Some(ErrorKind::InvalidInput));
    assert_eq!(refused(Program { detached: true, stoppable: true, ..cmd("exit") }), Some(ErrorKind::InvalidInput));
    let child = start(cmd("exit"));
    assert_eq!(child.ask_to_stop().unwrap_err().to_string(), "only a program started with stoppable=True can be asked to stop");
    let detached = start(Program { detached: true, ..cmd("exit 3") });
    let said = [detached.end_all().map(|_| ()), detached.ask_to_stop()].map(|told| told.unwrap_err().to_string());
    assert_eq!(said, [system::DETACHED; 2]);
    assert_eq!(detached.wait(LONG).unwrap(), Some(3));
}

/// As Explorer gets it: the line behind the program's name, letter by letter.
#[test]
fn a_whole_line_reaches_the_program_as_written() {
    for line in [r#"cmd.exe /d /c echo "a  b",c"#, r#""cmd.exe" /d /c echo "a  b",c"#] {
        let child = start(Program { input: Input::Nothing, output: Output::Pipe, ..Program::new(CommandLine::Line(line.to_owned())) });
        assert_eq!(said(&*child).trim_end(), r#""a  b",c"#);
    }
}

#[test]
fn a_port_is_taken_by_one_program_alone() {
    let own = |port| SocketAddrV4::new(Ipv4Addr::LOCALHOST, port);
    let first = listen_alone(own(0)).unwrap();
    let port = first.local_addr().unwrap().port();
    for address in [own(port), SocketAddrV4::new(Ipv4Addr::UNSPECIFIED, port)] {
        assert!(matches!(listen_alone(address).unwrap_err().kind(), ErrorKind::AddrInUse | ErrorKind::PermissionDenied), "{address}");
    }
    let mut asks = TcpStream::connect(own(port)).unwrap();
    let (mut answers, from) = first.accept().unwrap();
    assert_eq!(from, asks.local_addr().unwrap());
    answers.write_all(b"x").unwrap();
    drop((answers, first));
    asks.read_to_end(&mut Vec::new()).unwrap();
    listen_alone(own(port)).unwrap(); // at once, though the connection is only closing
    let plain = TcpListener::bind(own(0)).unwrap();
    assert_eq!(listen_alone(own(plain.local_addr().unwrap().port())).unwrap_err().kind(), ErrorKind::AddrInUse);
}

#[test]
fn how_many_names_a_file_has() {
    let folder = Folder::new("names");
    let (one, two) = (folder.0.join("one"), folder.0.join("two \u{fc}"));
    assert_eq!(names(&one).unwrap_err().kind(), ErrorKind::NotFound);
    std::fs::write(&one, "x").unwrap();
    assert_eq!(names(&one).unwrap(), 1);
    std::fs::hard_link(&one, &two).unwrap();
    let _open = std::fs::File::open(&one).unwrap(); // nobody is in the way
    assert_eq!((names(&one).unwrap(), names(&two).unwrap(), names(&folder.0).unwrap()), (2, 2, 1));
}

#[test]
fn a_folder_s_disk_has_some_room_and_a_missing_one_has_none() {
    let folder = Folder::new("room \u{fc}");
    assert!(free(&folder.0).is_some_and(|bytes| (1 << 20..1 << 60).contains(&bytes)));
    assert_eq!(free(&folder.0.join("no such folder")), None);
}

#[test]
fn a_place_is_opened_as_windows_has_it_set() {
    let opened = |works: bool, place: Place| {
        let mut lines = Vec::new();
        let opens = move |_: &str| if works { Ok(()) } else { Err(std::io::Error::from_raw_os_error(2)) };
        let told = WinOpener { opens }.open(place, r"C:\a b", &mut |line| {
            lines.push(line);
            Err(OpenError::CouldNotStart { name: "started".to_owned(), reason: "here".to_owned() })
        });
        let told = match told {
            Ok(started) => started.map_or("Windows itself".to_owned(), |_| "a program".to_owned()),
            Err(error) => error.to_string(),
        };
        (told, lines)
    };
    let started = "started could not be started: here".to_owned();
    assert_eq!(opened(true, Place::Show), (started.clone(), vec![CommandLine::Line(r#"explorer /select,"C:\a b""#.to_owned())]));
    for place in [Place::Folder, Place::Edit, Place::Web] {
        assert_eq!(opened(true, place), ("Windows itself".to_owned(), Vec::new()));
    }
    assert_eq!(opened(false, Place::Edit), (started, vec![CommandLine::words(["notepad.exe", r"C:\a b"])]));
    assert_eq!(opened(false, Place::Folder), ("The system cannot find the file specified.".to_owned(), Vec::new()));
}

#[test]
fn windows_answers_the_questions_about_windows() {
    let finder = WinWindowFinder { class: "LeafPeekHasNoSuchClass".to_owned() };
    assert_eq!(finder.find_game_window().unwrap(), None);
    let (screen, drawing) = (Rect { x: 0.0, y: 0.0, width: 800.0, height: 600.0 }, Size { width: 800, height: 600 });
    let gone = GameWindow { id: 1, owner: finder.class.clone(), title: String::new(), screen, drawing, frame: None };
    assert_eq!((finder.refresh(&gone).unwrap(), finder.backing_scale(&gone)), (None, Some(1.0)));
    drop((PhysicalPixels::new().unwrap(), PhysicalPixels::new().unwrap()));
    assert_eq!(WinPermissions.missing(), None);
    let source = frame_source(Arc::new(|| 0.0));
    assert_eq!(source.grab(&gone, LONG).unwrap_err().reason, system::CaptureReason::WindowGone);
    source.close();
}

/// Not a test: the program that `a_program_is_asked_to_stop` starts. It says when it is ready and when it was asked, and then waits for a second request.
#[test]
#[ignore = "the other test starts it"]
fn a_program_that_is_asked() {
    use leafpeek_windows::processes::WinStopRequests;
    use std::sync::atomic::{AtomicBool, Ordering};
    use system::StopRequests;
    static ASKED: AtomicBool = AtomicBool::new(false);
    if std::env::var_os("LEAFPEEK_IGNORES").is_some() {
        WinStopRequests.ignore().unwrap();
    } else {
        WinStopRequests.handle(&ASKED).unwrap();
    }
    match std::env::var("LEAFPEEK_LEAVES").as_deref() {
        Ok("ctrl_c") => WinStopRequests.leave_ctrl_c().unwrap(),
        Ok(_) => WinStopRequests.leave().unwrap(),
        Err(_) => {}
    }
    println!("ready");
    let began = Instant::now();
    while began.elapsed() < LONG {
        if ASKED.swap(false, Ordering::SeqCst) {
            println!("asked");
        }
        std::thread::sleep(Duration::from_millis(5)); // as LeafPeek's own waiting loop, which nothing else can wake
    }
}

fn that_is_asked(how: Option<(&str, &str)>) -> (Box<dyn Child>, impl FnMut(&str)) {
    let own = std::env::current_exe().unwrap().into_os_string();
    let words = [own, "--exact".into(), "a_program_that_is_asked".into(), "--ignored".into(), "--nocapture".into()];
    let environment = std::env::vars_os().chain(how.map(|(name, value)| (name.into(), value.into()))).collect();
    let child = start(Program { environment: Some(environment), output: Output::Pipe, stoppable: true, ..Program::new(CommandLine::words(words)) });
    let mut lines = std::io::BufRead::lines(std::io::BufReader::new(child.take_output().unwrap()));
    (child, move |line: &str| assert!(lines.by_ref().map_while(Result::ok).any(|said| said.contains(line)), "it never said {line}"))
}

#[test]
fn a_program_is_asked_to_stop_and_a_second_request_ends_it() {
    let (child, mut says) = that_is_asked(None);
    says("ready");
    child.ask_to_stop().unwrap();
    says("asked");
    assert!(child.running());
    child.ask_to_stop().unwrap();
    assert_eq!(child.wait(LONG).unwrap(), Some(0xC000_013A_u32 as i32)); // Windows' own end for Ctrl+C and Ctrl+Break
    child.ask_to_stop().unwrap(); // it has ended: nobody is asked
}

/// While LeafPeek stops and that takes long, Ctrl+C ends it at once, but what else asks it still waits for its end in order. Once all is done, that ends it too. Asked
/// by `taskkill` without `/F`, whose request goes the way of a player who logs off.
#[test]
fn ctrl_c_can_be_given_back_alone() {
    let taskkill = |child: &dyn Child| assert!(std::process::Command::new("taskkill.exe").args(["/PID", &child.id().to_string()]).output().unwrap().status.success());
    let (child, mut says) = that_is_asked(Some(("LEAFPEEK_LEAVES", "ctrl_c")));
    says("ready");
    taskkill(&*child);
    says("asked");
    assert!(child.running());
    child.ask_to_stop().unwrap();
    assert_eq!(child.wait(LONG).unwrap(), Some(0xC000_013A_u32 as i32));
    let (child, mut says) = that_is_asked(Some(("LEAFPEEK_LEAVES", "all")));
    says("ready");
    taskkill(&*child);
    assert_eq!(child.wait(LONG).unwrap(), Some(1));
}

#[test]
fn a_program_that_ignores_requests_goes_on() {
    let (child, mut says) = that_is_asked(Some(("LEAFPEEK_IGNORES", "1")));
    says("ready");
    child.ask_to_stop().unwrap();
    assert_eq!(child.wait(Duration::from_millis(300)).unwrap(), None);
    assert!(child.end_all().unwrap());
}
